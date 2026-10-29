"""Build a v5d view: database rows become shard examples, one reference span one token, BASE by id.

Per database row, in order; the first refusal that applies is counted, and the row is never
silently dropped (`ViewStats.identity`: rows read = emitted + every refusal, Article 7):
- `status:<s>`: its text status is not one the spec keeps (default `ok`);
- `filtered_module`: its module is under a prefix the spec drops (the `Theorems.*` shims, ruling
  A3);
- `written_out_notation`: its proof writes a local notation out as `(rhs)`, and the rhs spells a
  constant that has no reference span of its own, so no reference token can stand for the spelled
  name (`source.ScmdbTextLayer._written_out`). A database whose rows carry their row check's
  references (`row_refs`, scmd-bench 6810eb9) gives each such constant its span, and refuses none;
  one built before places the constant over the whole expansion only;
- `spelled_outside_reference`: its statement or proof still SPELLS a constant outside every reference
  span (NC-11's check, `scmd.data.compliance.unreferenced_occurrences`), so the view would show the
  model a name. Lean records no reference at some positions (an `aesop` rule, a `simp` discharger's
  argument, the type of `(by tac : T)`: GAP-M2-036) and the render pass leaves an auto-parameter's
  tactic unspanned (GAP-M2-038). Each refused occurrence's gap shape is counted in `spelled_shapes`;
- `gold_over_k_max`: it denotes more constants than the largest `K` (`[S43d].unassemblable_rows`);
- `gold_unrenderable`: a constant it denotes has no accepted signature render, so it cannot be a slot;
- `target_over_lt`, `proof_over_ly`: a stream exceeds the geometry;
- `unk`: a stream holds the tokenizer's `<unk>` (`[S43d].unk_rows_max = 0`);
- `encode_error`: the layout codec refused the text (a tab, a marker character);
- `duplicate`: its canonical statement and proof text, AND the constant each of their spans names,
  equal an earlier row's (`[filters] dedup = "text"`, the default). The database's locals are
  canonical, so this is equality up to binder names. That is what `[S43d]`'s exact-duplicate rows
  need. It catches a helper copied between solution files, which kernel digests miss because each
  copy's proof cites its own auxiliaries. And it keeps two same-named helpers whose text is equal
  but whose identifiers name different constants.

GOLD is the row's depth-1 set: every constant a DENOTING span of its statement or proof names, the
target itself excepted, in order of first appearance (statement, then proof). Each is one BASE slot,
whether the view writes its spans as pointers or as text: a text-written span (field notation, by
default) still names a constant the row needs, and leaving it out of BASE would make
`depth1_in_base_frac` fail by construction. A pointer is `V + j`, `j` indexing GOLD
(`scmd.data.shard`'s dep-index convention). Assembly re-points it to the epoch's slot.

A SLOT's rest is its constant's signature render, encoded as a continuation of the slot name. A
reference inside it is written by the spec's `depth2` policy: `anonymous` writes the one anonymous
constant token; `name` keeps the text (a declared control arm only). `handle` needs per-epoch
substitution in assembly and is refused here until assembly carries it.
"""
from __future__ import annotations

import collections
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

from scmd.data.compliance import RowView, Unreferenced, unreferenced_occurrences
from scmd.data.shard import Example, Manifest
from scmd.data.view.encode import EncodeError, encode, outermost, token_spans
from scmd.data.view.source import DbRow, Ref, TextLayer, TextWithRefs
from scmd.data.view.spec import ViewSpec
from scmd.data.view.universe import Entry
from scmd.lean.ambient import NameUniverse

#: The anonymous constant (amendment row 7's draft, Definitions): one token for "a constant that is
#: not in BASE", inside a slot's text.
ANON = "⟨c⟩"

#: Tactic records that are containers of tactics, not tactic steps: a masked span is a step.
TACTIC_CONTAINERS = frozenset({
    "Lean.Parser.Term.byTactic", "by", "Lean.Parser.Tactic.tacticSeq",
    "Lean.Parser.Tactic.tacticSeq1Indented", "Lean.Parser.Tactic.tacticSeqBracketed", "null",
})

REFUSALS = ("status", "filtered_module", "written_out_notation", "spelled_outside_reference",
            "duplicate", "gold_over_k_max",
            "gold_unrenderable",
            "target_over_lt", "proof_over_ly", "unk", "encode_error")


@dataclass
class ViewStats:
    n_rows: int = 0
    n_emitted: int = 0
    refusals: collections.Counter = field(default_factory=collections.Counter)
    #: denoting spans by kind, and how each was written
    written: collections.Counter = field(default_factory=collections.Counter)
    n_slot_truncated: int = 0
    n_tactic_spans: int = 0
    n_tactic_inexact: int = 0
    n_anon_refs: int = 0
    #: an anonymous reference written as TEXT because the tokenizer has no `ANON` token: each is a
    #: `[S43d].reference_token_violations` count, by construction
    n_anon_as_text: int = 0
    #: the recorded gap shape (`scmd.data.compliance.UNRECORDED_SHAPES`) of each constant a
    #: `spelled_outside_reference` row spells; `unrecorded` is a shape no gap records
    spelled_shapes: collections.Counter = field(default_factory=collections.Counter)

    def identity(self) -> bool:
        return self.n_rows == self.n_emitted + sum(self.refusals.values())

    def as_dict(self) -> dict[str, Any]:
        return {"n_rows": self.n_rows, "n_emitted": self.n_emitted,
                "refusals": dict(sorted(self.refusals.items())), "identity": self.identity(),
                "written": dict(sorted(self.written.items())), "n_slot_truncated": self.n_slot_truncated,
                "n_tactic_spans": self.n_tactic_spans, "n_tactic_inexact": self.n_tactic_inexact,
                "n_anon_refs": self.n_anon_refs, "n_anon_as_text": self.n_anon_as_text,
                "spelled_shapes": dict(sorted(self.spelled_shapes.items()))}


def written_span(text: str, r: Ref) -> tuple[int, int]:
    """The part of reference span `r` that its token replaces: the NAME. An explicit universe
    instantiation after it (`AddOpposite.{u_2}`, which the explicit render rungs print) stays text,
    because the levels are not a reference. Dropping them would make a statement that needs them
    unreadable to Lean: 4,533 of the v5d pilot's statement spans carry one. A `.{` inside a «»-escaped
    name component is part of the name."""
    seg = text[r.start:r.end]
    esc = False
    for i, ch in enumerate(seg):
        if ch == "«":
            esc = True
        elif ch == "»":
            esc = False
        elif not esc and ch == "." and seg[i + 1:i + 2] == "{" and i > 0:
            return r.start, r.start + i
    return r.start, r.end


def gold_of(row: DbRow) -> list[int]:
    """The row's depth-1 constants in order of first appearance (statement, then proof)."""
    out: list[int] = []
    seen = {row.const_id}
    for t in (row.statement, row.proof):
        if t is None:
            continue
        for r in sorted(t.refs, key=lambda r: (r.start, -r.end)):
            if r.denotes and r.const_id not in seen:
                seen.add(r.const_id)
                out.append(r.const_id)
    return out


class ViewBuilder:
    def __init__(self, layer: TextLayer, spec: ViewSpec, tok: Any, *, vocab_size: int,
                 drop_module_prefixes: tuple[str, ...] = ()):
        if layer.database_id != spec.database_id:
            raise ValueError(f"the view pins database {spec.database_id[:16]} and was handed "
                             f"{layer.database_id[:16]} (NC-14: a view refuses every other database)")
        if spec.depth2 == "handle":
            raise NotImplementedError("depth2 = 'handle' substitutes slot names per epoch, in assembly")
        self.layer, self.spec, self.tok, self.v = layer, spec, tok, vocab_size
        self.drop = drop_module_prefixes
        self.anon_id = tok.token_to_id(ANON)
        self.unk_id = tok.token_to_id("<unk>")
        self.stats = ViewStats()
        self._rest: dict[int, list[int] | None] = {}
        self._gold_seen: set[int] = set()
        self._targets: set[int] = set()
        self._texts: dict[bytes, int] = {}
        self._universe: NameUniverse | None = None

    def _spelled(self, row: DbRow) -> list[Unreferenced]:
        """The constants `row` spells outside every reference span, resolved in its own scope against
        the database's whole name table."""
        if self._universe is None:
            self._universe = NameUniverse(modules=dict(self.layer.name_table()), protected=frozenset(),
                                          private_modules={})
            self._ambient = self.layer.declared_ambient()
        name = self.layer.constant(row.const_id).name
        v = RowView(row=row.row, name=name, module=row.module, source_name=name.rpartition(".")[2],
                    target=row.statement.text, proof=row.proof.text, n_pointers=0,
                    target_refs=row.statement.refs, proof_refs=row.proof.refs)
        return unreferenced_occurrences(v, self._universe, self._ambient)

    # ---- slots ------------------------------------------------------------------------------
    def slot_rest(self, c: int) -> list[int] | None:
        """Constant `c`'s slot rest, encoded once (gold and distractor slots share it), or None when
        it has no accepted signature render."""
        if c in self._rest:
            return self._rest[c]
        sig = self.layer.signature(c)
        if sig is None:
            self._rest[c] = None
            return None
        text = " " + sig.text
        cuts = []
        if self.spec.depth2 == "anonymous":
            for r in sig.refs:
                if r.denotes:
                    self.stats.n_anon_refs += 1
                    if self.anon_id is not None:
                        a, b = written_span(sig.text, r)
                        cuts.append((a + 1, b + 1, self.anon_id))
                    else:
                        self.stats.n_anon_as_text += 1
        cuts = _disjoint(cuts)
        ids = encode(text, cuts, self.tok, continuation=True).ids
        budget = self.spec.geometry.lp - _name_lp()
        if len(ids) > budget:
            self.stats.n_slot_truncated += 1
            ids = ids[:budget]
        self._rest[c] = ids
        return ids

    # ---- one row ----------------------------------------------------------------------------
    def _stream(self, t: TextWithRefs, gold_ix: dict[int, int]):
        cuts = []
        for r in t.refs:
            if not r.denotes:
                continue
            how = self.spec.references[r.kind]
            self.stats.written[f"{r.kind}:{how}"] += 1
            if how == "pointer" and r.const_id in gold_ix:
                cuts.append((*written_span(t.text, r), self.v + gold_ix[r.const_id]))
        return encode(t.text, _disjoint(cuts), self.tok)

    def example(self, row: DbRow) -> Example | None:
        st = self.stats
        st.n_rows += 1
        if row.status not in self.spec.statuses or row.statement is None or row.proof is None:
            st.refusals[f"status:{row.status}"] += 1
            return None
        if self.drop and row.module.startswith(self.drop):
            st.refusals["filtered_module"] += 1
            return None
        if row.written_out:
            st.refusals["written_out_notation"] += 1
            return None
        spelled = self._spelled(row)
        if spelled:
            st.refusals["spelled_outside_reference"] += 1
            st.spelled_shapes.update(h.shape or "unrecorded" for h in spelled)
            return None
        if self.spec.dedup == "text":
            import hashlib
            # the TEXT and what each span names: equal text naming different constants (same-named
            # helpers in two solution files) is two theorems, not a copy
            h = hashlib.blake2b(digest_size=16)
            for t in (row.statement, row.proof):
                h.update(t.text.encode() + b"\0")
                h.update(repr([(r.start, r.end, r.const_id) for r in t.refs]).encode() + b"\0")
            key = h.digest()
            if key in self._texts:
                st.refusals["duplicate"] += 1
                return None
            self._texts[key] = row.const_id
        gold = gold_of(row)
        g = self.spec.geometry
        if len(gold) > max(g.k_choices):
            st.refusals["gold_over_k_max"] += 1
            return None
        rests = [self.slot_rest(c) for c in gold]
        if any(r is None for r in rests):
            st.refusals["gold_unrenderable"] += 1
            return None
        ix = {c: j for j, c in enumerate(gold)}
        try:
            tgt = self._stream(row.statement, ix)
            prf = self._stream(row.proof, ix)
            steps = outermost([(a, b) for a, b, k in row.tactics if k not in TACTIC_CONTAINERS])
            spans, inexact = token_spans(prf, steps) if steps else ([], 0)
        except EncodeError:
            st.refusals["encode_error"] += 1
            return None
        if len(tgt.ids) > g.lt:
            st.refusals["target_over_lt"] += 1
            return None
        if len(prf.ids) > g.ly:
            st.refusals["proof_over_ly"] += 1
            return None
        if self.unk_id is not None and any(self.unk_id in s for s in (tgt.ids, prf.ids, *rests)):
            st.refusals["unk"] += 1
            return None
        st.n_emitted += 1
        self._gold_seen.update(gold)
        self._targets.add(row.const_id)
        st.n_tactic_spans += len(spans)
        st.n_tactic_inexact += inexact
        c = row.const_id
        return Example(decl=self.layer.constant(c).name, target=tgt.ids, proof=prf.ids,
                       premises=rests, deps=[str(x) for x in gold], spans=spans,
                       prov=(c >> 16, c & 0xFFFF),
                       gold=[v for x in gold for v in (x >> 16, x & 0xFFFF)])

    def examples(self) -> Iterator[Example]:
        for row in self.layer.rows():
            ex = self.example(row)
            if ex is not None:
                yield ex

    def universe(self) -> list[Entry]:
        """Every constant an emitted row holds as gold (drawable, with the rest its gold slots were
        built from) and every emitted target (for the sibling tier's module lookup)."""
        out = []
        for c in sorted(self._gold_seen | self._targets):
            k = self.layer.constant(c)
            rest = self._rest.get(c) if c in self._gold_seen else None
            out.append(Entry(c, rest or (), k.name, k.module, k.role, drawable=rest is not None))
        return out


def build_view(layer: TextLayer, spec: ViewSpec, tok: Any, out_dir: str | Path, *, vocab_size: int,
               tokenizer_id: str, split_spec_sha: str = "",
               drop_module_prefixes: tuple[str, ...] = ()) -> tuple[Manifest, ViewStats]:
    """Write one view: the shard (`scmd.data.shard`, `prov` = target const_ids, `gold.u16`), its
    universe sidecar, and `extra.view` naming the database, the view_id and the accounting."""
    from scmd.data.shard import PROV_CONST_ID, SHARD_SCHEMA, ShardGeometry, write_shard
    from scmd.data.view import universe as U
    from scmd.data.view.spec import view_id

    b = ViewBuilder(layer, spec, tok, vocab_size=vocab_size, drop_module_prefixes=drop_module_prefixes)
    g = spec.geometry
    geom = ShardGeometry(vocab_size=vocab_size, lp=g.lp, lt=g.lt, ly=g.ly, k_max=g.k_max)
    vid = view_id(spec, tokenizer_id, split_spec_sha)
    man = Manifest(schema=SHARD_SCHEMA, corpus_id=vid[:16], tokenizer_id=tokenizer_id, geometry=geom,
                   n_examples=0, split="all", seed=0,
                   extra={"view": {"format": "scmd-view/1", "name": spec.name, "view_id": vid,
                                   "database_id": layer.database_id, "spec": dict(spec.raw),
                                   "pointer_kinds": sorted(k for k, p in spec.references.items()
                                                           if p == "pointer")},
                          "target_pointers": True})
    out = Path(out_dir)
    man = write_shard(out, b.examples(), manifest=man, geom=geom, provenance_format=PROV_CONST_ID)
    umap = U.write(out, b.universe(), database_id=layer.database_id, all_names=layer.all_names())
    man.extra["view"].update({"universe_sha": U.manifest_sha(out), "universe_n": umap["n"],
                              "universe_drawable": umap["n_drawable"], "stats": b.stats.as_dict()})
    (out / "manifest.json").write_text(json.dumps(man.as_dict(), indent=2, sort_keys=True) + "\n",
                                       encoding="utf-8")
    if not b.stats.identity():
        raise RuntimeError(f"the view's accounting does not close: {b.stats.as_dict()}")
    return man, b.stats


def _disjoint(cuts):
    """Written spans, outermost first: a span inside another written span is dropped (the outer
    token already covers it). Sorted by start."""
    out, reach = [], -1
    for s, e, t in sorted(cuts, key=lambda x: (x[0], -x[1])):
        if s < reach:
            continue
        out.append((s, e, t))
        reach = e
    return out


def _name_lp() -> int:
    from scmd.common.schemas import NAME_LP
    return NAME_LP
