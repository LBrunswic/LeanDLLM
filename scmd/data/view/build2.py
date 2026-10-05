"""Build a v5e view (`scmd-view/2`): each served database row becomes an example of PRE-ASSEMBLY
streams, and every constant a slot may show becomes a universe entry (design §2–§4).

PER ROW, in database order, the first refusal that applies is counted and the row is never silently
dropped (Article 7: rows read = emitted + every refusal, `Stats2.identity`):
- `status:<s>`: the text row's status is not one the spec serves (`ok`);
- `no_statement`: the row has no statement render (never for an `ok` row of a valid database);
- `written_out_notation`: the proof writes a local notation out and a constant of its expansion has
  no reference span of its own (v5d's rule; scmdb/4's `row_refs` leave none on v5e-mathlibonly);
- `spelled_outside_reference`: the proof, or a print-family target, still spells a constant outside
  every reference span (NC-11), so the view would show a name;
- `w_over_k_max`: the write-set has more constants than the largest K bucket (Article 14 could not
  hold in the `none` arm);
- `target_term_too_large`, `target_header_unaligned`: a term-family target over the render budget, or
  whose print does not name its header binders one for one (the proof would then refer to header
  binders by names the term does not give them);
- `tokenizer:<reason>`: the tokenizer refused a stream (cst2k's `SymbolRefusal` and `EncodeRefusal`
  reasons; `term_family_unsupported` when it has no term entry; `holes_differ_from_spans` when its
  holes do not name the database's denoting spans);
- `duplicate`: the statement's ALPHA digest and the ENCODED proof (its ids and the constant each
  hole names) equal an earlier row's (`[filters] dedup = "alpha"`): what the model would see twice;
- `gold_unencodable`: a constant the proof writes has no view the tokenizer encodes, so it could
  not be a slot;
- `target_over_lt`, `proof_over_ly`: only when `[geometry] refuse` is set (the `encode` stage); with
  `proof_eos`, a proof is refused when it and the `<eos>` appended to it exceed Ly. The
  `symbols` stage measures lengths in base symbols and refuses none for length.

THE STREAMS. The target is the L0 print when its verdict is faithful (D10), with each `head`/
`head_abbrev` span a hole; otherwise the kernel statement (`term.term_view`, header split at
`after_colon`, header binders named as the print names them). The proof is the database's canonical
proof text with each DENOTING span (term, field notation, leading dot, alias: `source.DENOTING`, the
VIEW-19 classifier) a hole; nested denoting spans are written by the outermost (v5d's `_disjoint`).
W, the write-set, is the set of the proof's hole constants, the target itself aside (a recursive
proof's `⟨self⟩`).

THE UNIVERSE. Every constant that can be a slot: every W member of every emitted row (gold, and the
distractor pool), and every D1 row of every target and of every such W member (the context
`cutoff_v1` can deal). Each gets ONE slot stream, so a slot's content is a function of its constant
(row 12(ii)): a hole for its own handle, its view (print if its L0 `sig`/`stmt` print is faithful,
else its kernel type, the full telescope before `%colon`), then its companions (D4): a definition's
defining equations (`%eqn`, hole, view), an inductive's constructors (`%ctor`, hole, view; at most
`ctors_max`). Companions travel with every shown row alike, so they are no gold tell.
"""
from __future__ import annotations

import bisect
import collections
import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from scmd.data.view import roles as RL
from scmd.data.view import term as T
from scmd.data.view.build import _disjoint, written_span
from scmd.data.view.cutoff import d1_ranked
from scmd.data.view.encode import outermost
from scmd.data.view.shard2 import ExampleRec, ShardWriter, UniverseRec
from scmd.data.view.source2 import KINDS, Row5, Scmdb5Layer
from scmd.data.view.spec2 import ViewSpec2, view_id2
from scmd.data.view.standin import SymboliseError

TACTIC_CONTAINERS = frozenset({"Lean.Parser.Term.byTactic", "by", "Lean.Parser.Tactic.tacticSeq",
                               "Lean.Parser.Tactic.tacticSeq1Indented",
                               "Lean.Parser.Tactic.tacticSeqBracketed", "null"})
EQN, CTOR = "%eqn", "%ctor"


@dataclass
class Stats2:
    n_rows: int = 0
    n_emitted: int = 0
    refusals: collections.Counter = field(default_factory=collections.Counter)
    families: collections.Counter = field(default_factory=collections.Counter)
    #: denoting proof spans dropped because an outer denoting span covers them
    n_nested_denoting: int = 0
    n_self_holes: int = 0
    n_tactic_spans: int = 0
    term: collections.Counter = field(default_factory=collections.Counter)
    universe: collections.Counter = field(default_factory=collections.Counter)
    spelled_shapes: collections.Counter = field(default_factory=collections.Counter)
    seconds: dict = field(default_factory=dict)
    #: per target family (the family the row's statement takes: `print` when its L0 print is
    #: faithful), the rows emitted and the rows cut by each reason
    by_family: dict = field(default_factory=lambda: collections.defaultdict(collections.Counter))

    def identity(self) -> bool:
        return (self.n_rows == self.n_emitted + sum(self.refusals.values())
                and sum(sum(c.values()) for c in self.by_family.values()) == self.n_rows)

    def as_dict(self) -> dict[str, Any]:
        return {"n_rows": self.n_rows, "n_emitted": self.n_emitted,
                "refusals": dict(sorted(self.refusals.items())), "identity": self.identity(),
                "families": dict(self.families), "n_nested_denoting": self.n_nested_denoting,
                "n_self_holes": self.n_self_holes, "n_tactic_spans": self.n_tactic_spans,
                "term": dict(sorted(self.term.items())), "universe": dict(sorted(self.universe.items())),
                "spelled_shapes": dict(sorted(self.spelled_shapes.items())), "seconds": self.seconds,
                "by_family": {f: dict(sorted(c.items(), key=lambda x: -x[1]))
                              for f, c in sorted(self.by_family.items())}}


def token_ranges(offsets: list[tuple[int, int]], spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Each text span as the token range `[first, last)` covering it (a boundary inside a token snaps
    outward, S25's rule). `offsets` are the tokens' code-point ranges, in order."""
    starts = [a for a, _ in offsets]
    ends = [b for _, b in offsets]
    out = []
    for s, t in spans:
        first = bisect.bisect_right(ends, s)
        last = bisect.bisect_left(starts, t)
        if last <= first:
            last = min(first + 1, len(offsets))
        if first < last:
            out.append((first, last))
    return sorted(out)


def vocab_size(tok: Any) -> int:
    """V: the stand-in's `vocab_size`, cst2k's `V`."""
    v = getattr(tok, "vocab_size", None)
    return int(v if v is not None else tok.V)


class ViewBuilder2:
    def __init__(self, layer: Scmdb5Layer, spec: ViewSpec2, tok: Any, *, log=print):
        if layer.database_id != spec.database_id:
            raise ValueError(f"the view pins database {spec.database_id[:16]} and was handed "
                             f"{layer.database_id[:16]} (NC-14)")
        self.fallbacks = layer.require(spec.needs, spec.fallbacks)
        self.layer, self.spec, self.tok, self.log = layer, spec, tok, log
        self.k = layer.consts
        self.dag = layer.dag
        self.stats = Stats2()
        self._seen_keys: set[bytes] = set()
        self._universe_ns = None
        import numpy as np
        k = self.k
        self.deg = np.bincount(k.tflat, minlength=k.n)
        self.ip = ((k.flags & 0b11) != 0)              # instance or projection
        self._auto = [n for n in (self._name_id("autoParam"),) if n is not None] if spec.drop_autoparam else []
        self.types = T.TypeCache(self.dag, lambda name_id: self._type_of_name(name_id))
        # the view code as it is when the build STARTS: the view_id folds the code that ran
        from scmd.data.view.spec import code_sha
        self.code_sha = code_sha()
        # the tokenizer's refusals (the stand-in's, and cst2k's symbol and base refusals), each with a
        # `reason`; a refused text is a cut row or an absent view, counted by reason, never served
        refusals: list[type] = [SymboliseError]
        try:
            from scmd.tok.cst.encode import EncodeRefusal
            from scmd.tok.cst.symbols import SymbolRefusal
            refusals += [SymbolRefusal, EncodeRefusal]
        except ImportError:
            pass
        self.refusals = tuple(refusals)
        #: cst2k has no entry for the term family yet (its O1): a term stream is then refused
        self.term_ok = hasattr(tok, "symbolise_term")
        self._newline: list[int] | None = None
        #: constant -> its own packed view `(ids, holes, family)`, or None when no view encodes
        self.views: dict[int, Any] = {}

    # ---- helpers -------------------------------------------------------------------------------
    def _name_id(self, s: str) -> int | None:
        c = self.layer.by_display().get(s)
        return None if c is None else int(self.k.name[c])

    def _type_of_name(self, name_id: int) -> int | None:
        try:
            c = self.layer.const_of_name(name_id)
        except KeyError:
            return None
        r = int(self.k.type_root[c])
        return None if r < 0 else r

    def hole_of(self, name_id: int) -> int:
        return self.layer.const_of_name(name_id)

    def role(self, c: int) -> int:
        k = self.k
        return RL.role_of(k.kind_of(c), k.db_role(c), is_instance=k.is_instance(c),
                          is_projection=k.is_projection(c), is_class=k.is_class(c))

    def d1(self, c: int) -> list[int]:
        return d1_ranked(c, self.k.type_refs(c).tolist(), excluded=lambda x: bool(self.ip[x]),
                         deg=lambda x: int(self.deg[x]))

    def _spelled(self, row: Row5):
        from scmd.data.compliance import RowView, unreferenced_occurrences
        self._ensure_universe_ns()
        name = self.layer.name(row.const_id)
        v = RowView(row=row.row, name=name, module=row.module, source_name=name.rpartition(".")[2],
                    target=row.statement.text, proof=row.proof.text, n_pointers=0,
                    target_refs=row.statement.refs, proof_refs=row.proof.refs)
        return unreferenced_occurrences(v, self._universe_ns, self._ambient)

    def _spelled_print(self, c: int, r: dict):
        """NC-11 over a slot's print: a constant the print spells outside every span. Such a print is
        not served (the slot falls back to its kernel term, which spells nothing)."""
        from scmd.data.compliance import RowView, unreferenced_occurrences
        from scmd.data.view.source import _render_refs
        self._ensure_universe_ns()
        tw = _render_refs(r)
        name = self.layer.name(c)
        v = RowView(row=-1, name=name, module=self.layer.module_of(c), source_name=name.rpartition(".")[2],
                    target=tw.text, proof="", n_pointers=0, target_refs=tw.refs, proof_refs=())
        return unreferenced_occurrences(v, self._universe_ns, self._ambient)

    def _ensure_universe_ns(self):
        from scmd.lean.ambient import NameUniverse
        if self._universe_ns is None:
            t0 = time.time()
            self._universe_ns = NameUniverse(modules=dict(self.layer.name_table()), protected=frozenset(),
                                             private_modules={})
            self._ambient = self.layer.declared_ambient()
            self.log(f"name universe: {len(self._universe_ns.modules)} names in {time.time() - t0:.0f}s")

    # ---- views ---------------------------------------------------------------------------------
    def term_symbols(self, c: int, *, after_colon: int | None = None, header=None, binders=None) -> T.TermView:
        k = self.k
        return T.term_view(self.dag, int(k.type_root[c]), hole_of=self.hole_of, types=self.types,
                           lparams=k.lparams[c], after_colon=after_colon, header=header, binders=binders,
                           autoparam_names=self._auto, strip=self.spec.strip_mdata,
                           drop_auto=self.spec.drop_autoparam, budget=self.spec.term_budget)

    def print_symbols(self, r: dict):
        """A render as the tokenizer reads it (cst2k's note §6): every span with a constant and its raw
        kind (`head`/`head_abbrev` denote; `notation`, `label` are read as positions), the binder
        table's `(start, end, name)` occurrences, and `kind="print"` (the root scope)."""
        refs = [(int(s), int(e), int(c), str(kind)) for s, e, kind, c, _p in r["spans"] if c is not None]
        locs = [(int(s), int(e), "".join(str(p) for _k, p in name))
                for s, e, _i, name, _pr in r.get("locals") or ()]
        return self.tok.symbolise(r["text"], refs, locs, kind="print")

    def term_stream(self, symbols):
        """A term-family stream through the tokenizer's term entry, or a refusal when it has none
        (cst2k's O1: the s-expression symbols are not rows of its base yet)."""
        if not self.term_ok:
            raise SymboliseError("term_family_unsupported", "the tokenizer has no term-family entry")
        # per-scope binder numbering (ruling A, 2026-10-05): a binder past the 64-row cap takes the
        # smallest index free in its scope; the kernel term (its alpha digest) does not move
        from scmd.tok.cst.term import fold_binders
        folded = fold_binders(symbols)
        if folded != list(symbols):
            self.stats.term["streams_binders_folded"] += 1
        return self.tok.symbolise_term(folded)

    def view(self, c: int) -> tuple[list[int], list[int], int] | None:
        """`(ids, hole consts, family)` of constant `c`'s own view (no handle, no companions): its
        print when faithful, spelling no name and accepted by the tokenizer, else its kernel term;
        None when neither encodes (counted)."""
        r = self.layer.render(c)
        st = self.stats.universe
        if self.layer.faithful(r) and "print" in self.spec.families:
            spelled = self._spelled_print(c, r)
            if spelled:
                st["view_print_spells_a_name"] += 1
                st.update(f"view_print_spelled_shape:{h.shape or 'unrecorded'}" for h in spelled)
            else:
                try:
                    ids, holes = self.tok.encode(self.print_symbols(r))
                    st["view_print"] += 1
                    return ids, [h for _, h in holes], 0
                except self.refusals as ex:
                    st[f"view_print_refused:{getattr(ex, 'reason', type(ex).__name__)}"] += 1
        try:
            tv = self.term_symbols(c)
            ids, holes = self.tok.encode(self.term_stream(tv.symbols))
        except T.TooLarge:
            st["view_term_too_large"] += 1
            return None
        except self.refusals as ex:
            st[f"view_term_refused:{getattr(ex, 'reason', type(ex).__name__)}"] += 1
            return None
        st["view_term"] += 1
        st["term_mdata_stripped"] += tv.n_mdata
        st["term_autoparam_dropped"] += tv.n_autoparam
        return ids, [h for _, h in holes], 1

    def own_view(self, c: int):
        """`view(c)`, packed and cached (gold views are made during the row pass, the rest after)."""
        if c not in self.views:
            v = self.view(c)
            self.views[c] = None if v is None else self._packed(v)
        return self.views[c]

    @staticmethod
    def _packed(v):
        from array import array
        return array("i", v[0]), array("i", v[1]), v[2]

    def marker(self, m: str) -> list[int] | None:
        """What opens a companion segment in a slot stream (`[companions] marker`):
        - `term`: the term family's `%eqn` / `%ctor`, which needs the tokenizer's term entry; without
          one (cst2k's base, before its O1) a slot carries no companion, and each one left out is
          counted (`companions_without_marker_row`);
        - `newline`: a line break at width 0, one layout symbol in both tokenizers. No faithful print
          holds one (every continuation line of Lean's printer is indented: 0 of build 5's 268,397
          faithful prints) and no term stream holds a line break, so it is unambiguous. It needs no
          marker of its kind either: a definition's companions are its equations and an inductive's
          its constructors, never both;
        - `auto` (the default): `term` when the tokenizer has a term entry, else `newline`."""
        how = self.spec.companion_marker
        if how == "term" or (how == "auto" and self.term_ok):
            if not self.term_ok:
                return None
            return self.tok.encode(self.tok.symbolise_term([m]))[0]
        if self._newline is None:
            ids, holes = self.tok.encode(self.tok.symbolise("\n", (), None, kind="print"))
            if holes or len(ids) != 1:
                raise RuntimeError(f"a line break encodes as {ids}: one layout symbol is expected")
            self._newline = list(ids)
        return self._newline

    def slot(self, c: int, cache: dict | None = None) -> UniverseRec | None:
        """Constant `c`'s ONE slot stream (a function of the constant: row 12(ii)): its own handle,
        its view, then its companions, each `marker, handle, view`. None when its own view does not
        encode; a companion that does not encode is left out and counted."""
        from array import array
        from scmd.data.view.shard2 import HOLE_ID
        st = self.stats.universe
        role = self.role(c)
        own = self.own_view(c)
        if own is None:
            return None
        stream = [HOLE_ID] + list(own[0])
        hole_c = [c] + list(own[1])
        segs = [1, len(stream), own[2], c]
        comp, ncomp = 0, 0
        kind = self.k.kind_of(c)
        comps: list[tuple[str, int]] = []
        if self.spec.equations and role == RL.DEFINITION:
            eqs = self.layer.defining_equations(c)
            st["definitions"] += 1
            if not eqs and "eqns" not in self.layer.features:
                self.fallbacks.use("eqns")
            comps += [(EQN, e) for e in eqs]
        if kind == "induct":
            cs = self.layer.ctors(c)
            st["inductives"] += 1
            if not self.layer.consts.has_ctors_field:
                self.fallbacks.use("structures")
            if len(cs) > self.spec.ctors_max:
                st["ctors_cut"] += len(cs) - self.spec.ctors_max
            comps += [(CTOR, e) for e in cs[:self.spec.ctors_max]]
        for marker, e in comps:
            mk = self.marker(marker)
            if mk is None:
                st["companions_without_marker_row"] += 1
                continue
            v = self.own_view(e)
            if v is None:
                st["companions_unencodable"] += 1
                continue
            stream += mk + [HOLE_ID]
            start = len(stream)
            stream += list(v[0])
            segs += [start, len(stream), v[2], e]
            hole_c += [e] + list(v[1])
            ncomp += 1
            comp |= 1 if marker == EQN else 2
        # what the slot CARRIES (bit 0 equations, bit 1 constructors), not what the database holds
        st["definitions_with_equations"] += bool(comp & 1)
        if self.k.asks_equations(c):          # D4's population (the reader's equations check)
            st["definitions_asked"] += 1
            st["definitions_asked_with_equations"] += bool(comp & 1)
        st["inductives_with_ctors"] += bool(comp & 2)
        return UniverseRec(c, array("i", stream), array("i", hole_c), role, own[2], ncomp, comp,
                           array("i", self.d1(c)), array("i", self.k.type_refs(c).tolist()),
                           array("i", segs))

    # ---- one row -------------------------------------------------------------------------------
    def example(self, row: Row5) -> ExampleRec | None:
        st = self.stats
        st.n_rows += 1
        sp = self.spec
        if row.status not in sp.statuses or row.proof is None:
            st.refusals[f"status:{row.status}"] += 1
            return None
        if row.render is None or row.statement is None:
            st.refusals["no_statement"] += 1
            return None
        if row.written_out:
            st.refusals["written_out_notation"] += 1
            return None
        family = row.family if "print" in sp.families else "term"
        spelled = [h for h in self._spelled(row) if h.part == "proof" or family == "print"]
        if spelled:
            st.refusals["spelled_outside_reference"] += 1
            st.spelled_shapes.update(h.shape or "unrecorded" for h in spelled)
            return None
        c = row.const_id
        alpha = self.dag.alpha_of(int(self.k.type_root[c]))
        den = [r for r in row.proof.refs if r.denotes]
        cuts = _disjoint([(*written_span(row.proof.text, r), r.const_id) for r in den])
        st_nested = len(den) - len(cuts)
        if len({x for _, _, x in cuts} - {c}) > sp.k_max:
            st.refusals["w_over_k_max"] += 1
            return None
        try:
            if family == "print":
                tsym = self.print_symbols(row.render)
            else:
                txt, locs = row.render.get("text"), row.render.get("locals") or ()
                header = T.header_names_from_render(txt, locs) if txt else None
                binders = T.header_binders_from_render(txt, locs) if txt else None
                try:
                    tv = self.term_symbols(c, after_colon=row.after_colon, header=header, binders=binders)
                except T.TooLarge:
                    st.refusals["target_term_too_large"] += 1
                    return None
                if tv.header_mismatch:
                    st.refusals["target_header_unaligned"] += 1
                    return None
                st.term["targets_mdata_stripped"] += bool(tv.n_mdata)
                st.term["targets_autoparam_dropped"] += bool(tv.n_autoparam)
                st.term["targets_binders_numbered_here"] += tv.n_approx
                tsym = self.term_stream(tv.symbols)
            # the proof as the tokenizer reads it: every reference with its kind (the denoting ones
            # become holes), the binder table, the declaration's scopes and its tactic records
            psym = self.tok.symbolise(row.proof.text, row.proof.refs, row.proof_locals or None,
                                      scopes=row.scopes, tactics=list(row.tactics), kind="proof")
            t_ids, t_holes = self.tok.encode(tsym)
            p_ids, p_holes = self.tok.encode(psym)
        except self.refusals as ex:
            st.refusals[f"tokenizer:{getattr(ex, 'reason', type(ex).__name__)}"] += 1
            return None
        # W, the write-set: the constants the proof's holes name (the tokenizer's own reading of its
        # denoting spans), the target itself aside (`⟨self⟩`)
        w = sorted({x for _, x in p_holes} - {c})
        if sorted({x for _, _, x in cuts} - {c}) != w:
            st.refusals["tokenizer:holes_differ_from_spans"] += 1
            return None
        if sp.dedup == "alpha":
            # a duplicate is what the MODEL would see twice: the statement up to binder names (its
            # alpha digest) and the encoded proof, ids and hole constants. A key over the proof's text
            # and every span (labels and notation included) let two such rows through on 4A (the
            # audit's `v5e.alpha_dups_within_train` found 2)
            h = hashlib.blake2b(alpha, digest_size=16)
            h.update(repr(list(p_ids)).encode() + b"\0" + repr([x for _, x in p_holes]).encode())
            key = h.digest()
            if key in self._seen_keys:
                st.refusals["duplicate"] += 1
                return None
            self._seen_keys.add(key)
        if any(self.own_view(x) is None for x in w):
            st.refusals["gold_unencodable"] += 1
            return None
        if sp.refuse_geometry and len(t_ids) > sp.lt:
            st.refusals["target_over_lt"] += 1
            return None
        if sp.refuse_geometry and len(p_ids) + (1 if sp.proof_eos else 0) > sp.ly:
            st.refusals["proof_over_ly"] += 1
            return None
        steps = outermost([(a, b) for a, b, kd in row.tactics if kd not in TACTIC_CONTAINERS])
        if hasattr(self.tok, "id_offsets"):
            # cst2k: its own per-id ranges (a merged token covers its symbols; a template's names
            # belong to it), so a fitted encoding maps tactic spans as a base one does
            offs = self.tok.id_offsets(psym)
        else:
            offs = getattr(psym, "offsets", None) or getattr(psym, "offs", None) or []
        if steps and len(offs) == len(p_ids):
            spans = token_ranges(offs, steps)
        else:
            spans = []
            st.term["tactic_spans_unmapped"] += len(steps) if steps else 0
        if family == "term" and "row_check_kernel" not in self.layer.features:
            self.fallbacks.use("row_check_kernel")
        st.n_emitted += 1
        st.families[family] += 1
        st.n_nested_denoting += st_nested
        st.n_self_holes += sum(1 for _, x in p_holes if x == c)
        st.n_tactic_spans += len(spans)
        return ExampleRec(const_id=c, row=row.row, module=int(self.k.module[c]),
                          family=0 if family == "print" else 1, alpha=alpha,
                          target=t_ids, target_holes=[x for _, x in t_holes],
                          proof=p_ids, proof_holes=[x for _, x in p_holes], w=w,
                          spans=[v for s in spans for v in s], d1=self.d1(c),
                          trefs=self.k.type_refs(c).tolist())

    # ---- the whole view ------------------------------------------------------------------------
    def build(self, out_dir: str | Path, *, limit: int | None = None, rows: Iterator[Row5] | None = None,
              every: int = 10000) -> dict[str, Any]:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        w = ShardWriter(out)
        t0 = time.time()
        gold: set[int] = set()
        targets: list[int] = []
        holes_seen: set[int] = set()
        table = getattr(self.tok, "table", None)
        it = rows if rows is not None else self.layer.rows(
            cst_inputs=table is not None, scoped_known=None if table is None else frozenset(table.scoped))
        for n, row in enumerate(it):
            if limit is not None and n >= limit:
                break
            before = self.stats.refusals.copy()
            ex = self.example(row)
            fam = self.stats.by_family[row.family if "print" in self.spec.families else "term"]
            if ex is None:
                for k, v in self.stats.refusals.items():
                    if v != before.get(k, 0):
                        fam[k] += v - before.get(k, 0)
            else:
                fam["emitted"] += 1
            if ex is not None:
                w.add(ex)
                gold.update(ex.w)
                targets.append(ex.const_id)
                holes_seen.update(ex.target_holes)
                holes_seen.update(ex.proof_holes)
            if (n + 1) % every == 0:
                self.log(f"rows {n + 1}: emitted {self.stats.n_emitted} "
                         f"refused {dict(self.stats.refusals)} {time.time() - t0:.0f}s")
        self.stats.seconds["rows"] = round(time.time() - t0, 1)
        t1 = time.time()
        uni_ids = set(gold)
        for c in targets:
            uni_ids.update(self.d1(c))
        for c in sorted(gold):
            uni_ids.update(self.d1(c))
        universe = []
        for j, c in enumerate(sorted(uni_ids)):
            u = self.slot(c)
            if u is None:
                self.stats.universe["universe_unencodable"] += 1
                continue
            universe.append(u)
            holes_seen.update(u.view_holes)
            if (j + 1) % 20000 == 0:
                self.log(f"universe {j + 1}/{len(uni_ids)} {time.time() - t1:.0f}s")
        self.stats.seconds["universe"] = round(time.time() - t1, 1)
        self.stats.universe["n"] = len(universe)
        self.stats.universe["gold_pool"] = len(gold)
        consts = {}
        k = self.k
        for c in sorted(holes_seen | uni_ids | set(targets)):
            consts[c] = {"name": self.layer.name(c), "uid": bytes(k.decl_uid[c]).hex(),
                         "module": self.layer.module_of(c), "package": self.layer.package_of(c),
                         "role": self.role(c), "kind": k.kind_of(c)}
        if hasattr(self.tok, "save"):
            self.tok.freeze()
            self.tok.save(out / "tokenizer")
        if not self.stats.identity():
            raise RuntimeError(f"the view's accounting does not close: {self.stats.as_dict()}")
        man = {"view": {"name": self.spec.name,
                        "view_id": view_id2(self.spec, self.tok.tokenizer_id, code=self.code_sha),
                        "code_sha": self.code_sha, "database_id": self.layer.database_id,
                        "spec": self.spec.raw},
               "tokenizer": {"name": getattr(self.tok, "name", "?"), "tokenizer_id": self.tok.tokenizer_id,
                             "vocab_size": vocab_size(self.tok),
                             "artifact": str(getattr(self.tok, "artifact_dir", "")) or None,
                             "stage": (getattr(self.tok, "card", None) or {}).get("stage"),
                             "self_id": getattr(self.tok, "self_id", None)},
               "stage": self.spec.stage, "features": sorted(self.layer.features),
               "fallbacks": self.fallbacks.as_dict(), "stats": self.stats.as_dict(),
               "companions": {"marker": ("term" if self.spec.companion_marker == "term"
                                         or (self.spec.companion_marker == "auto" and self.term_ok)
                                         else "newline"),
                              "marker_ids": {m: self.marker(m) for m in (EQN, CTOR)}}}
        return w.finish(universe, consts, self.k.modules, man)
