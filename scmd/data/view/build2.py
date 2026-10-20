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
- `filter:family:<root>`, `filter:private`, `filter:uncertified`, `filter:unjudged` (v6, option C,
  `[filters]`): the row is kept out before any of its text is read (`Scmdb5Layer.rows(filters=…)`
  yields a stub), and counted here first of all, so the identity closes over every database row;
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

ARM 3 (`[S43h]` none_deep; every switch off by default, and with all of them off the build is the
one above, byte for byte but for the manifest's code sha and view_id):
- `[companions] fields`: a structure or class carries, behind the width-0 line break (`FIELD`),
  its parent projections (subobject parents first, then the others) and then its fields in
  declaration order, at most `fields_max`, before its constructor when `fields_first`;
- `[companions] owner`: a projection carries its structure's own view behind `%proj` (`OWNER`);
- `[companions] instance_equations`: an instance carries its equation lemmas (`%eqn`), as a
  definition does, where Lean gave it any;
- `[universe] depth2 / parents / instances = "referenced"`: one round each of every universe row's
  D1 rows, every universe structure's parent structures, and the instances and projections the
  targets and the universe rows' own views reference (D1 leaves both out). Each is counted for
  Article 7 (`stats.extensions`: candidates = already in + new, new = emitted + unencodable);
- `[universe] late`: each row's `late` list (`shard2` `deep/`), the instances, projections and
  parent structures its OWN stream references (an example's from its target stream only, NC-20),
  ranked as D1 is; `cutoff.sym_deep` deals it in its phase 2. `deep/len0` keeps each slot's length
  without the new companions, which the distractor strata match on, so no draw moves.
"""
from __future__ import annotations

import bisect
import collections
import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator, Mapping

from scmd.data.view import roles as RL
from scmd.data.view import term as T
from scmd.data.view.build import _disjoint, written_span
from scmd.data.view.cutoff import d1_ranked
from scmd.data.view.encode import outermost
from scmd.data.view.shard2 import ExampleRec, ShardWriter, UniverseRec
from scmd.data.view.source2 import KINDS, FeatureError, Row5, RowFilters, Scmdb5Layer
from scmd.data.view.spec2 import ViewSpec2, view_id2
from scmd.data.view.standin import SymboliseError

TACTIC_CONTAINERS = frozenset({"Lean.Parser.Term.byTactic", "by", "Lean.Parser.Tactic.tacticSeq",
                               "Lean.Parser.Tactic.tacticSeq1Indented",
                               "Lean.Parser.Tactic.tacticSeqBracketed", "null"})
EQN, CTOR = "%eqn", "%ctor"
#: arm 3's companion markers: a field or parent projection behind the width-0 line break, a
#: projection's owner structure behind the term family's `%proj` (each checked to be ONE id)
FIELD, OWNER = "%field", "%proj"
#: the `comp` bits: what a slot carries
COMP_BIT = {EQN: 1, CTOR: 2, FIELD: 4, OWNER: 8}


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
    #: arm 3's universe extensions, each `{candidates, already, new, emitted, unencodable}`; empty
    #: (and absent from the manifest) for a view built without them
    extensions: dict = field(default_factory=dict)
    #: arm 3's companion counters; empty (and absent) without them
    deep: collections.Counter = field(default_factory=collections.Counter)

    def identity(self) -> bool:
        return (self.n_rows == self.n_emitted + sum(self.refusals.values())
                and sum(sum(c.values()) for c in self.by_family.values()) == self.n_rows
                and all(e["candidates"] == e["already"] + e["new"] and e["new"] == e["emitted"] + e["unencodable"]
                        for e in self.extensions.values()))

    def as_dict(self) -> dict[str, Any]:
        return {"n_rows": self.n_rows, "n_emitted": self.n_emitted,
                "refusals": dict(sorted(self.refusals.items())), "identity": self.identity(),
                "families": dict(self.families), "n_nested_denoting": self.n_nested_denoting,
                "n_self_holes": self.n_self_holes, "n_tactic_spans": self.n_tactic_spans,
                "term": dict(sorted(self.term.items())), "universe": dict(sorted(self.universe.items())),
                "spelled_shapes": dict(sorted(self.spelled_shapes.items())), "seconds": self.seconds,
                "by_family": {f: dict(sorted(c.items(), key=lambda x: -x[1]))
                              for f, c in sorted(self.by_family.items())},
                **({"extensions": {k: dict(v) for k, v in sorted(self.extensions.items())}}
                   if self.extensions else {}),
                **({"deep": dict(sorted(self.deep.items()))} if self.deep else {})}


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


def token_range(offsets: list[tuple[int, int]], s: int, t: int) -> tuple[int, int] | None:
    """One text span `[s, t)` as the token range `[first, last)` covering it (`token_ranges`' rule
    for a single span, kept one for one rather than sorted and de-duplicated)."""
    if not offsets:
        return None
    starts = [a for a, _ in offsets]
    ends = [b for _, b in offsets]
    first = bisect.bisect_right(ends, s)
    last = bisect.bisect_left(starts, t)
    if last <= first:
        last = min(first + 1, len(offsets))
    return (first, last) if first < last else None


def link_ranges(offsets: list[tuple[int, int]], links) -> list[int]:
    """The v6 binder links `[s, e, binder_idx, name, is_binder]` of a text as flattened quadruples
    `[first, last, binder_idx, is_binder]` over its tokens (`offsets`, the tokens' code-point ranges,
    in order). A link no token covers is left out; the caller counts the difference."""
    starts = [a for a, _ in offsets]
    ends = [b for _, b in offsets]
    out: list[int] = []
    for s, e, idx, _name, is_b in links:
        s, e = int(s), int(e)
        first = bisect.bisect_right(ends, s)
        last = bisect.bisect_left(starts, e)
        if last <= first:
            last = min(first + 1, len(offsets))
        if first < last:
            out += [first, last, int(idx), int(bool(is_b))]
    return out


def _link_name(nm: Any) -> str:
    """A link's name field: a string, or a render's parts `[[kind, part], …]`."""
    return nm if isinstance(nm, str) else "".join(str(p) for _k, p in nm)


def load_local_links(ref: Mapping[str, str], *, repo_root: Path) -> tuple[dict[tuple[int, int], dict], dict[str, Any]]:
    """scmd-bench's V-3/V-4 sidecar (`links.jsonl`: one line per affected row, `{"c", "row", "this":
    [{"binder", "kind", "anchor", "uses"}], "aux": [{"name", "const", "decl", "uses"}],
    "unlinked_uses"?}` in the served proof text's code points), its sha256 checked against the spec's.
    Returns `{(c, row): line}` and the record the manifest keeps."""
    path = Path(ref["path"])
    if not path.is_absolute():
        path = repo_root / path
    data = path.read_bytes()
    got = hashlib.sha256(data).hexdigest()
    if got != ref["sha256"]:
        raise ValueError(f"[fields] local_links {path}: sha256 {got[:16]} is not the spec's {ref['sha256'][:16]}")
    out: dict[tuple[int, int], dict] = {}
    n_this = n_aux = 0
    for line in data.decode("utf-8").splitlines():
        if not line.strip():
            continue
        o = json.loads(line)
        key = (int(o["c"]), int(o["row"]))
        if key in out:
            raise ValueError(f"[fields] local_links {path}: row {key} appears twice")
        out[key] = o
        n_this += len(o.get("this") or ())
        n_aux += len(o.get("aux") or ())
    return out, {"path": str(path), "sha256": got, "rows": len(out), "this": n_this, "aux": n_aux}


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
        # ---- v6 (option C): the row filters, and the binder links ----
        self.filters = RowFilters.from_spec(spec, repo_root=Path(__file__).resolve().parents[3])
        self.links = bool(spec.binder_links)
        if self.links and "binder_links" not in layer.features:
            raise FeatureError(f"[fields] binder_links needs the database feature 'binder_links', which "
                               f"release {layer.database_id[:16]} does not carry")
        # ---- A6 (X-083 phase 2, R15): V-1 slot-body links, V-2 term-target links, V-3/V-4 sidecar ----
        #: the tokenizer encodes every local as its kind's placeholder (`cst2k_v6dv`): every link is
        #: then mapped onto the local's own id (`dvlinks.symbol_links`), never by a char range
        self.dyn = bool(getattr(tok, "dynamic_locals", False))
        self.view_links = bool(spec.view_links)
        self.term_links = bool(spec.stmt_term_links)
        if (self.view_links or self.term_links or self.dyn) and not hasattr(tok, "name_positions"):
            raise ValueError("A6's links (view_links, stmt_term_links, dynamic locals) need cst2k's "
                             "`name_positions`")
        self.sidecar: dict[tuple[int, int], dict] | None = None
        self.sidecar_record: dict[str, Any] | None = None
        if spec.local_links is not None:
            if not self.dyn:
                raise ValueError("[fields] local_links (V-3/V-4) inserts declaration tokens and links helper "
                                 "names: it needs A6's tokenizer (dynamic locals)")
            self.sidecar, self.sidecar_record = load_local_links(
                spec.local_links, repo_root=Path(__file__).resolve().parents[3])
        #: cst2k has no entry for the term family yet (its O1): a term stream is then refused
        self.term_ok = hasattr(tok, "symbolise_term")
        self._newline: list[int] | None = None
        #: constant -> its own packed view `(ids, holes, family)`, or None when no view encodes
        self.views: dict[int, Any] = {}
        # ---- arm 3 (all off unless the spec turns them on) ----
        self.deep = bool(spec.extensions)
        self._struct: dict[int, dict] = {}
        self._owner: dict[int, int] = {}
        if spec.fields or spec.owner or spec.parents:
            self._struct = layer.structures()
            if not self._struct:
                raise ValueError("arm 3's fields / owner / parents read relations/structures.jsonl, "
                                 "which this release does not have")
            for s_, o in sorted(self._struct.items()):
                for f in o.get("fields") or ():
                    self._owner.setdefault(int(f), int(s_))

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
        # A6's dynamic locals have no per-text cap: nothing to fold, the binder names stay the kernel's
        folded = list(symbols) if getattr(self.tok, "dynamic_locals", False) else fold_binders(symbols)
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
                    sym = self.print_symbols(r)
                    ids, holes = self.tok.encode(sym)
                    st["view_print"] += 1
                    return ids, [h for _, h in holes], 0, self._print_links(sym, r)
                except self.refusals as ex:
                    st[f"view_print_refused:{getattr(ex, 'reason', type(ex).__name__)}"] += 1
        try:
            tv = self.term_symbols(c)
            tsym = self.term_stream(tv.symbols)
            ids, holes = self.tok.encode(tsym)
        except T.TooLarge:
            st["view_term_too_large"] += 1
            return None
        except self.refusals as ex:
            st[f"view_term_refused:{getattr(ex, 'reason', type(ex).__name__)}"] += 1
            return None
        st["view_term"] += 1
        st["term_mdata_stripped"] += tv.n_mdata
        st["term_autoparam_dropped"] += tv.n_autoparam
        return ids, [h for _, h in holes], 1, self._term_view_links(tsym)

    # ---- A6's links (R15) ------------------------------------------------------------------------
    def _print_links(self, sym, r) -> list[tuple[int, int, int]] | None:
        """V-1 for a print view: its render's `locals` (`dvlinks.render_links`) as `(id position,
        binder_idx, is_binder)`; None when the spec keeps no view links."""
        if not self.view_links:
            return None
        from scmd.data.view.dvlinks import print_view_links
        got, cnt = print_view_links(sym, r)
        for k_, v in cnt.items():
            self.stats.universe[f"view_links_{k_}"] += v
        pos = self.tok.name_positions(sym)
        return [(pos[i], idx, isb) for i, idx, isb in got]

    def _term_view_links(self, tsym) -> list[tuple[int, int, int]] | None:
        """V-1 for a term view: structural (`dvlinks.term_links`), keyed by binder ordinal."""
        if not self.view_links:
            return None
        from scmd.data.view.dvlinks import term_links
        got, cnt = term_links(tsym.keys)
        self.stats.universe["view_links_term_unbound"] += cnt["unbound"]
        pos = self.tok.name_positions(tsym)
        return [(pos[i], idx, isb) for i, idx, isb in got]

    def _sidecar_inputs(self, c: int, row_i: int):
        """V-3/V-4 for one row, from scmd-bench's sidecar (`[fields] local_links`; `scmd-links/1`, the
        release's `-links/README.md`): the symbols to insert, the extra local spans (`this` tokens) and
        `auxlocal` refs (a helper's declaration and uses), and their text links `(s, e, binder_idx,
        is_binder)` (`this` j is `-(1 + j)`, helper j `dvlinks.AUX_BASE - j`).

        A `this` binder whose `anchor` is ZERO-WIDTH (an anonymous `have`/`haveI`/`let`/`letI`/
        `replace`/`suffices`, typed, untyped or with binders) gets an inserted declaration token there
        (`xthis`; the decoder writes a fresh name), followed by a `:` for a colon-less `suffices P by …`
        (`suffices`, `term_suffices`: the anchor is the type, so the declaration must read `⟨d⟩ :`). A
        NAMED binder's anchor is its own `this` token, linked in place. A row whose sidecar counts
        `unlinked_uses` gets no `this` link at all: the allocator refuses it (`unlinked_local`), never
        links by name or by the nearest binder."""
        from scmd.data.view.dvlinks import AUX_BASE
        side = self.sidecar.get((int(c), int(row_i))) if self.sidecar else None
        if not side:
            return [], [], [], []
        st = self.stats.term
        this = list(side.get("this") or ())
        if int(side.get("unlinked_uses") or 0):
            # every `this` occurrence of the row becomes an UNLINKED local, so the allocator refuses
            # the row (`unlinked_local`) — a `this` that lexes as Lean's keyword must not stay syntax
            st["local_links_rows_unlinked_uses"] += 1
            spans = [(int(u[0]), int(u[1])) for b in this for u in b.get("uses") or ()]
            spans += [(int(a), int(b)) for a, b, *_why in side.get("unlinked") or ()]
            this = []
            locs_unl = [(a, b, "this") for a, b in sorted(set(spans))]
        else:
            locs_unl = []
        inserts, locs, refs, links = [], list(locs_unl), [], []
        for j, b in enumerate(this):
            a0, a1 = (int(x) for x in b["anchor"])
            kind = str((b.get("binder") or [0, 0, ""])[2])
            idx = -(1 + j)
            if a0 == a1:
                inserts.append((a0, "xthis"))
                if kind in ("suffices", "term_suffices"):
                    inserts.append((a0, "s:"))
                    st["local_links_this_suffices_colon"] += 1
                links.append((a0, a0, idx, 1))
            else:
                locs.append((a0, a1, "this"))
                links.append((a0, a1, idx, 1))
                st["local_links_this_named"] += 1
            for us, ue in b.get("uses") or ():
                locs.append((int(us), int(ue), "this"))
                links.append((int(us), int(ue), idx, 0))
            st["local_links_this"] += 1
        for j, h in enumerate(side.get("aux") or ()):
            idx = AUX_BASE - j
            ds, de = h["decl"]
            refs.append((int(ds), int(de), -1, "auxlocal"))
            links.append((int(ds), int(de), idx, 1))
            for us, ue in h.get("uses") or ():
                refs.append((int(us), int(ue), -1, "auxlocal"))
                links.append((int(us), int(ue), idx, 0))
            st["local_links_aux"] += 1
        st["local_links_rows"] += 1
        return inserts, locs, refs, links

    def _aux_used_before_decl(self, c: int, row_i: int) -> bool:
        """A `where` helper used ABOVE its declaration (60 of the release's 85 helpers): D3 cannot
        hold for it in proof order, so the row is refused (`aux_used_before_decl`; the
        integrator's ruling, 2026-10-20, ≤ 81 rows)."""
        side = self.sidecar.get((int(c), int(row_i))) if self.sidecar else None
        return any(int(u[0]) < int(h["decl"][0]) for h in (side or {}).get("aux") or () for u in h.get("uses") or ())

    def own_view(self, c: int):
        """`view(c)`, packed and cached (gold views are made during the row pass, the rest after)."""
        if c not in self.views:
            v = self.view(c)
            self.views[c] = None if v is None else self._packed(v)
        return self.views[c]

    @staticmethod
    def _packed(v):
        from array import array
        return array("i", v[0]), array("i", v[1]), v[2], (None if v[3] is None else tuple(v[3]))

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
        if m == FIELD:
            return self._line_break()
        if m == OWNER:
            # the term family's `%proj`, which must be ONE id of the tokenizer as it is (no new row)
            if not self.term_ok:
                return None
            ids, holes = self.tok.encode(self.tok.symbolise_term([OWNER]))
            if holes or len(ids) != 1:
                raise RuntimeError(f"{OWNER} encodes as {ids}: one id is expected (no tokenizer change)")
            return list(ids)
        how = self.spec.companion_marker
        if how == "term" or (how == "auto" and self.term_ok):
            if not self.term_ok:
                return None
            return self.tok.encode(self.tok.symbolise_term([m]))[0]
        return self._line_break()

    def _line_break(self) -> list[int]:
        if self._newline is None:
            ids, holes = self.tok.encode(self.tok.symbolise("\n", (), None, kind="print"))
            if holes or len(ids) != 1:
                raise RuntimeError(f"a line break encodes as {ids}: one layout symbol is expected")
            self._newline = list(ids)
        return self._newline

    def field_companions(self, c: int) -> list[int]:
        """A structure's (or class's) arm-3 companions: its parent projections (subobject parents
        first, then the others), then its fields in declaration order, each once, at most
        `fields_max` (the rest cut and counted). [] for a constant that is no structure."""
        o = self._struct.get(int(c))
        if o is None:
            return []
        par = o.get("parents") or []
        seq: list[int] = []
        for x in ([int(p[1]) for p in par if p[2]] + [int(p[1]) for p in par if not p[2]]
                  + [int(f) for f in o.get("fields") or ()]):
            if x != c and x not in seq:
                seq.append(x)
        n = self.spec.fields_max
        if len(seq) > n:
            self.stats.deep["fields_cut"] += len(seq) - n
            self.stats.deep["structures_with_fields_cut"] += 1
        return seq[:n]

    def late_list(self, c: int, holes) -> list[int]:
        """`late(c)`: the instances and projections `holes` (the row's OWN stream: a target's target
        stream, a universe row's own view) name, `c` aside, and with `[universe] parents` a
        structure's parent structures; ranked as D1 is (fewest constants whose type mentions it,
        then id), so the most specific is dealt first."""
        xs = {int(h) for h in holes if int(h) != c and self.ip[int(h)]}
        if self.spec.parents and int(c) in self._struct:
            xs |= {int(p[0]) for p in self._struct[int(c)].get("parents") or () if int(p[0]) != c}
        return sorted(xs, key=lambda x: (int(self.deg[x]), x))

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
        vlinks: list[int] | None = None
        if self.view_links:
            vlinks = [v for p, idx, isb in own[3] for v in (1 + p, 2 + p, idx, isb)]
        comp, ncomp = 0, 0
        comp0 = 0                             # the bits the pre-arm-3 companions alone set
        len0 = len(stream)                    # the length without arm 3's companions
        kind = self.k.kind_of(c)
        sp, dp = self.spec, self.stats.deep
        # (marker, constant, is an arm-3 companion)
        comps: list[tuple[str, int, bool]] = []
        if sp.equations and role == RL.DEFINITION:
            eqs = self.layer.defining_equations(c)
            st["definitions"] += 1
            if not eqs and "eqns" not in self.layer.features:
                self.fallbacks.use("eqns")
            comps += [(EQN, e, False) for e in eqs]
        if sp.instance_equations and role == RL.INSTANCE:
            eqs = self.layer.defining_equations(c)
            dp["instances"] += 1
            dp["instances_with_lemmas"] += bool(eqs)
            comps += [(EQN, e, True) for e in eqs]
        ctors: list[tuple[str, int, bool]] = []
        if kind == "induct":
            cs = self.layer.ctors(c)
            st["inductives"] += 1
            if not self.layer.consts.has_ctors_field:
                self.fallbacks.use("structures")
            if len(cs) > sp.ctors_max:
                st["ctors_cut"] += len(cs) - sp.ctors_max
            ctors = [(CTOR, e, False) for e in cs[:sp.ctors_max]]
        fields: list[tuple[str, int, bool]] = []
        if sp.fields and int(c) in self._struct:
            dp["structures"] += 1
            fields = [(FIELD, e, True) for e in self.field_companions(c)]
        comps += (fields + ctors) if sp.fields_first else (ctors + fields)
        if sp.owner and self.k.is_projection(c):
            dp["projections"] += 1
            o = self._owner.get(int(c))
            if o is None or o == c:
                dp["projections_without_owner"] += 1
            else:
                comps.append((OWNER, o, True))
        for marker, e, new in comps:
            mk = self.marker(marker)
            if mk is None:
                st["companions_without_marker_row"] += 1
                continue
            v = self.own_view(e)
            if v is None:
                if new:
                    dp[f"companions_unencodable:{marker}"] += 1
                else:
                    st["companions_unencodable"] += 1
                continue
            stream += mk + [HOLE_ID]
            start = len(stream)
            stream += list(v[0])
            if vlinks is not None:
                vlinks += [x for p, idx, isb in v[3] for x in (start + p, start + p + 1, idx, isb)]
            segs += [start, len(stream), v[2], e]
            hole_c += [e] + list(v[1])
            ncomp += 1
            comp |= COMP_BIT[marker]
            if new:
                dp[f"companions:{marker}"] += 1
            else:
                comp0 |= COMP_BIT[marker]
                len0 += len(mk) + 1 + len(v[0])
        # what the slot CARRIES (bit 0 equations, bit 1 constructors), not what the database holds;
        # the pre-arm-3 counters read the pre-arm-3 companions only
        st["definitions_with_equations"] += bool(comp0 & 1)
        if self.k.asks_equations(c):          # D4's population (the reader's equations check)
            st["definitions_asked"] += 1
            st["definitions_asked_with_equations"] += bool(comp0 & 1)
        st["inductives_with_ctors"] += bool(comp0 & 2)
        if self.deep:
            dp["instances_with_equations"] += bool(role == RL.INSTANCE and comp & 1)
            dp["structures_with_fields"] += bool(comp & 4)
            dp["projections_with_owner"] += bool(comp & 8)
        late = self.late_list(c, own[1]) if sp.late else None
        return UniverseRec(c, array("i", stream), array("i", hole_c), role, own[2], ncomp, comp,
                           array("i", self.d1(c)), array("i", self.k.type_refs(c).tolist()),
                           array("i", segs), late=None if late is None else array("i", late),
                           len0=len0 if self.deep else None,
                           view_links=None if vlinks is None else array("i", vlinks))

    # ---- one row -------------------------------------------------------------------------------
    def example(self, row: Row5) -> ExampleRec | None:
        st = self.stats
        st.n_rows += 1
        sp = self.spec
        if row.filtered is not None:
            # v6: a row the spec's `[filters]` keep out; the layer read no text for it
            st.refusals[row.filtered] += 1
            return None
        if row.status not in sp.statuses or row.proof is None:
            st.refusals[f"status:{row.status}"] += 1
            return None
        if row.render is None or row.statement is None:
            st.refusals["no_statement"] += 1
            return None
        if row.written_out:
            st.refusals["written_out_notation"] += 1
            return None
        if self.sidecar and self._aux_used_before_decl(row.const_id, row.row):
            st.refusals["aux_used_before_decl"] += 1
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
            ins, xlocs, xrefs, xlinks = self._sidecar_inputs(c, row.row) if self.sidecar else ([], [], [], [])
            if ins or xlocs or xrefs:
                psym = self.tok.symbolise(row.proof.text, list(row.proof.refs) + xrefs,
                                          list(row.proof_locals or ()) + xlocs or None, scopes=row.scopes,
                                          tactics=list(row.tactics), kind="proof", inserts=ins)
            else:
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
        plinks = slinks = tlinks = None
        if self.term_links:
            # V-2: a term target's links, its spine binders keyed by the database's statement ids
            tlinks = []
            if family == "term":
                from scmd.data.view.dvlinks import TERM_INNER_BASE, quads, term_links
                names: dict[str, int] = {}
                for _s, _e, idx, nm, isb in row.stmt_links:
                    if isb:
                        k_ = _link_name(nm)
                        if k_ in names and names[k_] != int(idx):
                            st.term["stmt_term_names_ambiguous"] += 1
                        names[k_] = int(idx)
                got, cnt = term_links(tsym.keys, spine_ids=names, inner_base=TERM_INNER_BASE)
                tlinks = quads(got, self.tok.name_positions(tsym))
                for k_, v in cnt.items():
                    st.term[f"stmt_term_links_{k_}"] += v
        if self.links and self.dyn:
            # A6: every link onto the local's own id (a local is a filler; no char-range snapping)
            from scmd.data.view.dvlinks import quads, symbol_links
            raw = [(s_, e_, idx, isb) for s_, e_, idx, _nm, isb in row.proof_links] + list(xlinks)
            got, miss = symbol_links(psym, raw)
            plinks = quads(got, self.tok.name_positions(psym))
            st.term["proof_links_unmapped"] += miss
            if family == "print":
                got, miss = symbol_links(tsym, [(s_, e_, idx, isb) for s_, e_, idx, _nm, isb in row.stmt_links])
                slinks = quads(got, self.tok.name_positions(tsym))
                st.term["stmt_links_unmapped"] += miss
            else:
                slinks = []
                st.term["stmt_links_term_family_skipped"] += len(row.stmt_links)
        elif self.links:
            # v6 `[fields] binder_links`: the text row's links as token ranges. The proof's over the
            # proof's own ids; a PRINT target's over the target's (its render is the text the links
            # index); a term target has no text, so its links are counted as skipped, never guessed
            plinks = link_ranges(offs, row.proof_links) if len(offs) == len(p_ids) else []
            st.term["proof_links_unmapped"] += len(row.proof_links) - len(plinks) // 4
            if family == "print":
                if hasattr(self.tok, "id_offsets"):
                    toffs = self.tok.id_offsets(tsym)
                else:
                    toffs = getattr(tsym, "offsets", None) or getattr(tsym, "offs", None) or []
                slinks = link_ranges(toffs, row.stmt_links) if len(toffs) == len(t_ids) else []
                st.term["stmt_links_unmapped"] += len(row.stmt_links) - len(slinks) // 4
            else:
                slinks = []
                st.term["stmt_links_term_family_skipped"] += len(row.stmt_links)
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
                          trefs=self.k.type_refs(c).tolist(),
                          # NC-20: from the TARGET stream only, never the proof
                          late=self.late_list(c, [x for _, x in t_holes]) if sp.late else None,
                          proof_links=plinks, stmt_links=slinks, stmt_term_links=tlinks)

    # ---- the whole view ------------------------------------------------------------------------
    def build(self, out_dir: str | Path, *, limit: int | None = None, rows: Iterator[Row5] | None = None,
              every: int = 10000) -> dict[str, Any]:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        w = ShardWriter(out, deep=self.deep, links=self.links, term_links=self.term_links,
                        view_links=self.view_links)
        t0 = time.time()
        gold: set[int] = set()
        targets: list[int] = []
        holes_seen: set[int] = set()
        target_holes_seen: set[int] = set()
        table = getattr(self.tok, "table", None)
        it = rows if rows is not None else self.layer.rows(
            cst_inputs=table is not None, scoped_known=None if table is None else frozenset(table.scoped),
            filters=self.filters, links=self.links)
        for n, row in enumerate(it):
            if limit is not None and n >= limit:
                break
            before = self.stats.refusals.copy()
            ex = self.example(row)
            # a filtered stub has no statement, so no target family: it is accounted under `filtered`
            fam = self.stats.by_family["filtered" if row.filtered is not None
                                       else row.family if "print" in self.spec.families else "term"]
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
                target_holes_seen.update(ex.target_holes)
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
        source = self.extend_universe(uni_ids, target_holes_seen) if self.deep else {}
        universe = []
        for j, c in enumerate(sorted(uni_ids)):
            u = self.slot(c)
            ext = source.get(c)
            if u is None:
                self.stats.universe["universe_unencodable"] += 1
                if ext is not None:
                    self.stats.extensions[ext]["unencodable"] += 1
                continue
            if ext is not None:
                self.stats.extensions[ext]["emitted"] += 1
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
        if self.deep:
            man["extensions"] = self.spec.extensions
            man["companions"]["marker_ids"].update({m: self.marker(m) for m in (FIELD, OWNER)})
        if self.filters is not None:
            man["filters"] = {**self.filters.as_dict(), "unjudged": dict(self.layer.unjudged_record) or None}
        if self.links:
            man["fields"] = {"binder_links": True}
        if self.view_links or self.term_links or self.sidecar_record is not None or self.dyn:
            man.setdefault("fields", {}).update({"view_links": self.view_links, "stmt_term_links": self.term_links,
                                                 "local_links": self.sidecar_record,
                                                 "dynamic_locals": self.dyn})
        return w.finish(universe, consts, self.k.modules, man)

    def extend_universe(self, uni_ids: set[int], target_holes: set[int]) -> dict[int, str]:
        """Arm 3's universe extensions, ONE round each, in place on `uni_ids`; returns, for each
        constant an extension added, the extension that added it (for Article 7's
        new = emitted + unencodable). `depth2`: every universe row's D1 rows. `parents`: every
        universe structure's parent structures. `instances = "referenced"`: the instances and
        projections the targets' streams and the universe rows' OWN views name (never the reverse
        relation, which E1 measured blowing up). Views made here are cached for `slot`."""
        sp = self.spec
        added: dict[int, str] = {}

        def add(name: str, cands) -> None:
            cands = set(int(x) for x in cands)
            new = cands - uni_ids
            self.stats.extensions[name] = {"candidates": len(cands), "already": len(cands) - len(new),
                                           "new": len(new), "emitted": 0, "unencodable": 0}
            for x in new:
                added[x] = name
            uni_ids.update(new)
            self.log(f"universe extension {name}: {len(cands)} candidates, {len(new)} new")
        if sp.depth2:
            cands: set[int] = set()
            for c in sorted(uni_ids):
                cands.update(self.d1(c))
            add("depth2", cands)
        if sp.parents:
            cands = set()
            for c in sorted(uni_ids):
                o = self._struct.get(int(c))
                if o is not None:
                    cands.update(int(p[0]) for p in o.get("parents") or () if int(p[0]) != c)
            add("parents", cands)
        if sp.instances == "referenced":
            t0 = time.time()
            cands = {int(h) for h in target_holes if self.ip[int(h)]}
            for j, c in enumerate(sorted(uni_ids)):
                v = self.own_view(c)
                if v is not None:
                    cands.update(int(h) for h in v[1] if self.ip[int(h)])
                if (j + 1) % 50000 == 0:
                    self.log(f"referenced instances: {j + 1}/{len(uni_ids)} views {time.time() - t0:.0f}s")
            add("instances", cands)
        return added
