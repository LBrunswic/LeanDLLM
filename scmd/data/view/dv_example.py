"""THE CONTRACT between A6's data half and its model half (X-083 phase 2; rulings R5–R7, R13–R15).

This module is the INTERFACE the trainer consumes for the dynamic-vocabulary arm A6: one served
example, D8-serialised and numbered by `scmd.data.view.allocate`. It is written first so that the
model package (`noise`, encoder input, pointer output, sampler) builds against it while the data
package fills it in. It holds no numpy and imports nothing of the view: `import scmd` stays cheap,
and a test can build a `DvExample` by hand.

WHAT ONE EXAMPLE IS (positions are global over the serialisation, `0 … n−1`)
──────────────────────────────────────────────────────────────────────────
The serialisation is D8's: the SHOWN ENTRIES (slots, context rows, their `%eqn`/`%ctor` companions,
and R13's STUBS), each beginning with its head, in dependency order; then the TARGET; then the PROOF.
`segments[j] = (label, start, end)` gives each run; `entries` repeats the shown ones with their tier.

Per position `p` (every list has length `n`):

| field | type | meaning |
|---|---|---|
| `tok[p]` | int | the tokenizer id at `p`. At an ENTITY occurrence it is the stream's placeholder (`HOLE_ID` = -1 for a constant; a local's placeholder row, which under the A6 tokenizer `cst2k_v6dv` is one of three kind rows) and carries no identity: the identity is `dyn`/`decl_of`. |
| `dyn[p]` | int | the D-id (`0 … k−1`), or -1 for a syntax token or `⟨self⟩`. A LABEL only (R6): the number never enters the model's input or output; it is what the dump and the decoder use. |
| `is_decl[p]` | bool | `p` declares its entity (an entry's head, a binder, a stub's one token). |
| `decl_of[p]` | int | the position of the declaration of `dyn[p]` (-1 for a syntax token). R6's input: an occurrence reads its declaration's anchor; R6's output: a proof use is "point at declaration `decl_of[p]`", a proof declaration is "allocate". |
| `kind[p]` | int | `KIND_CODE[...]`: plain 0, term 1, hyp 2, constant 3, type 4 (D1: the entity's attribute). |
| `seg[p]` | int | index into `segments`. |
| `rank[p]` | int | D8's segment rank: 0 a shown entry, 1 the target, 2 the proof (`RANK_*`). |

Per D-id `d` (lists of length `k`):

| field | meaning |
|---|---|
| `anchors[d]` | a `DvAnchor`: WHERE the model reads `d` from (R6 / P-5). `source = "entry"`: a shown entry's head (`entry` its index in `entries`, `decl_pos` its head position; the anchor is the entry's pooled encoding). `"local"`: a binder (`decl_pos` the binder position; the anchor is that position's state). `"stub"`: an R13 stub (`entry` its one-token entry); `mentions` its USE positions in the shown entries and the target, never the proof (P-5 pools over them; empty only when nothing outside the proof names it, which a stub never is). |
| `entity_kind[d]` | `"term" | "hyp" | "constant" | "type"` |
| `entity_const[d]` | the constant id of a constant entity, -1 for a local. DECODER-ONLY (the decoder writes names); never an input. |

Whole-example fields: `k` (ids used), `k_pre` (ids declared before the proof; D5/DV4: the proof's
own ids are exactly `k_pre … k−1`), `proof_spans` (tactic units as `[a, b)` GLOBAL positions, the
`[S10]` atomic units before R14's merge), `couple` (R14 below), `refusals` (empty for a served
example; a refused one is never handed to the trainer), and `i/seed/epoch` (the load).

R14 (Q9 (c), couple at draw time): `couple` lists, for every D-id the PROOF declares and the proof
uses, `(decl_pos, use_positions)` with every position global and inside the proof. The noise process
merges the atomic unit holding `decl_pos` with each unit holding a use (union-find), draws one coin
per merged unit, and keeps the `1/t` weight. Statement binders and entry heads are never noised, so
they couple nothing. `coupled_units(spans, couple)` is the reference merge (pure Python) the model
package may use or test against.

INVARIANTS (`DvExample.check()` raises on any, the tests assert them on every served example):
DV1 (ids dense in first-occurrence order), DV2 (the first occurrence is the declaration; every shown
entry begins with a declaration of kind constant/type), DV3 (`decl_of` is consistent and kinds agree
with `entity_kind`), D8 SegOrder (ranks never decrease), DV4 (proof ids `k_pre … k−1`), the anchors
agree with the declarations, and every `couple` position lies in the proof.

FORMAT is bumped when a field changes meaning; adding an optional field does not bump it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

FORMAT = "scmd-dv-example/1"
#: D8's segment ranks
RANK_ENTRY, RANK_TARGET, RANK_PROOF = 0, 1, 2
#: the entity kinds (D1) and syntax, as small ints for the batch
KIND_CODE: Mapping[str, int] = {"plain": 0, "term": 1, "hyp": 2, "constant": 3, "type": 4}
KIND_NAME: tuple[str, ...] = ("plain", "term", "hyp", "constant", "type")
#: where a D-id's anchor comes from (R6, R13/P-5)
ANCHOR_SOURCES = ("entry", "local", "stub")
#: an entry's tier: the plan's (`gold`, `distractor`, `replacement`, `context`), Q5's `closure`, R13's `stub`
TIERS = ("gold", "distractor", "replacement", "context", "closure", "stub")
HOLE_ID = -1


def label_rank(label: str) -> int:
    """D8's rank of a segment label: `slot:j`/`context:j` 0, `target` 1, `proof` 2."""
    if label == "target":
        return RANK_TARGET
    if label == "proof":
        return RANK_PROOF
    if label.startswith(("slot:", "context:")):
        return RANK_ENTRY
    raise ContractError(f"segment label {label!r}")


class ContractError(ValueError):
    """A `DvExample` that breaks the contract (a producer's bug)."""


@dataclass(frozen=True)
class DvEntry:
    """One shown entry: its run `[start, end)` (its head at `start`), its tier, its head's D-id."""

    label: str
    start: int
    end: int
    tier: str
    head_dyn: int

    @property
    def stub(self) -> bool:
        return self.tier == "stub"


@dataclass(frozen=True)
class DvAnchor:
    """Where D-id `dyn` is read from (module docstring)."""

    dyn: int
    source: str
    decl_pos: int
    entry: int = -1
    mentions: tuple[int, ...] = ()


@dataclass
class DvExample:
    i: int
    seed: Any
    epoch: int
    tok: list[int]
    dyn: list[int]
    is_decl: list[bool]
    decl_of: list[int]
    kind: list[int]
    seg: list[int]
    rank: list[int]
    segments: list[tuple[str, int, int]]
    entries: list[DvEntry]
    anchors: list[DvAnchor]
    entity_kind: list[str]
    entity_const: list[int]
    k: int
    k_pre: int
    proof_spans: list[tuple[int, int]] = field(default_factory=list)
    couple: list[tuple[int, tuple[int, ...]]] = field(default_factory=list)
    refusals: dict[str, int] = field(default_factory=dict)
    #: counts the producer measured (stubs, cuts, …); diagnostics, never an input
    diag: dict[str, int] = field(default_factory=dict)
    format: str = FORMAT

    def __len__(self) -> int:
        return len(self.dyn)

    @property
    def n(self) -> int:
        return len(self.dyn)

    def span(self, rank: int) -> tuple[int, int]:
        """`[start, end)` of the positions of a rank (the target: `span(RANK_TARGET)`)."""
        ps = [p for p, r in enumerate(self.rank) if r == rank]
        return (ps[0], ps[-1] + 1) if ps else (self.n, self.n)

    def ids(self, base: int) -> list[int]:
        """One stream for a dump or a debugging view: `tok` where `dyn < 0`, else `base + dyn`. NOT an
        input under R6 (no id number reaches the model)."""
        return [t if d < 0 else base + d for t, d in zip(self.tok, self.dyn)]

    def check(self) -> None:
        """The contract's invariants (module docstring); raises `ContractError`."""
        n = self.n
        for name in ("tok", "is_decl", "decl_of", "kind", "seg", "rank"):
            if len(getattr(self, name)) != n:
                raise ContractError(f"{name} has {len(getattr(self, name))} positions, dyn has {n}")
        if not (len(self.anchors) == len(self.entity_kind) == len(self.entity_const) == self.k):
            raise ContractError("anchors / entity_kind / entity_const must have k entries")
        last = -1
        for p, r in enumerate(self.rank):
            if r < last:
                raise ContractError(f"D8 SegOrder: rank {r} at {p} after {last}")
            last = r
            lab, a, b = self.segments[self.seg[p]]
            if a > p or b <= p:
                raise ContractError(f"position {p} outside its segment {self.segments[self.seg[p]]}")
            if r != label_rank(lab):
                raise ContractError(f"D8 SegOrder: rank {r} at {p} in segment {lab!r}")
        first: dict[int, int] = {}
        for p, d in enumerate(self.dyn):
            if d < 0:
                if self.is_decl[p] or self.decl_of[p] != -1 or self.kind[p] != 0:
                    raise ContractError(f"syntax token at {p} carries an entity field")
                continue
            if d not in first:
                if d != len(first):
                    raise ContractError(f"DV1: id {d} first at {p}, expected {len(first)}")
                if not self.is_decl[p]:
                    raise ContractError(f"DV2: first occurrence of {d} at {p} is not its declaration")
                first[d] = p
            elif self.is_decl[p]:
                raise ContractError(f"DV2: {d} declared twice ({first[d]}, {p})")
            if self.decl_of[p] != first[d]:
                raise ContractError(f"DV3: decl_of[{p}] = {self.decl_of[p]}, {d} is declared at {first[d]}")
            if KIND_NAME[self.kind[p]] != self.entity_kind[d]:
                raise ContractError(f"DV3: kind at {p} is {KIND_NAME[self.kind[p]]}, {d} is {self.entity_kind[d]}")
        if len(first) != self.k:
            raise ContractError(f"k = {self.k}, {len(first)} ids occur")
        pre = sum(1 for p in first.values() if self.rank[p] < RANK_PROOF)
        if pre != self.k_pre:
            raise ContractError(f"DV4: {pre} ids are declared before the proof, k_pre is {self.k_pre}")
        for j, e in enumerate(self.entries):
            if not self.is_decl[e.start] or self.dyn[e.start] != e.head_dyn \
                    or self.entity_kind[e.head_dyn] not in ("constant", "type"):
                raise ContractError(f"DV2: entry {j} does not begin with a constant's declaration")
        for d, a in enumerate(self.anchors):
            if a.dyn != d or a.source not in ANCHOR_SOURCES or first.get(d) != a.decl_pos:
                raise ContractError(f"anchor {d} is not at its declaration: {a}")
            if a.source in ("entry", "stub") and (a.entry < 0 or self.entries[a.entry].head_dyn != d
                                                   or self.entries[a.entry].stub != (a.source == "stub")):
                raise ContractError(f"anchor {d} names the wrong entry: {a}")
            if any(self.dyn[m] != d or self.is_decl[m] or self.rank[m] == RANK_PROOF for m in a.mentions):
                raise ContractError(f"anchor {d}: a mention is not a non-proof use of it")
        ps, pe = self.span(RANK_PROOF)
        for dp, uses in self.couple:
            if not (ps <= dp < pe and self.is_decl[dp] and self.dyn[dp] >= self.k_pre):
                raise ContractError(f"couple: {dp} is not a proof declaration")
            if any(not (ps <= u < pe) or self.decl_of[u] != dp or self.is_decl[u] for u in uses):
                raise ContractError(f"couple: a use of {dp} is not a proof use of it")

    def as_dict(self) -> dict[str, Any]:
        """A JSON-able record (tuples as lists)."""
        from dataclasses import asdict
        return asdict(self)


def coupled_units(spans: Sequence[tuple[int, int]], couple: Sequence[tuple[int, Sequence[int]]],
                  proof: tuple[int, int]) -> list[list[int]]:
    """R14's reference merge: the proof's atomic units (`spans`, each `[a, b)`; a proof position no
    span covers is a unit of its own), unioned so that a declaration's unit and every unit holding one
    of its uses are ONE unit. Returns the merged units as sorted position lists, ordered by their
    first position. Pure; the model package's noise may use it or test against it."""
    ps, pe = proof
    unit_of: dict[int, int] = {}
    units: list[list[int]] = []
    for a, b in sorted(spans):
        if a >= b:
            continue
        units.append(list(range(a, b)))
        for p in range(a, b):
            unit_of[p] = len(units) - 1
    for p in range(ps, pe):
        if p not in unit_of:
            unit_of[p] = len(units)
            units.append([p])
    parent = list(range(len(units)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for dp, uses in couple:
        for u in uses:
            a, b = find(unit_of[dp]), find(unit_of[u])
            if a != b:
                parent[max(a, b)] = min(a, b)
    groups: dict[int, list[int]] = {}
    for j, us in enumerate(units):
        groups.setdefault(find(j), []).extend(us)
    return sorted((sorted(g) for g in groups.values()), key=lambda g: g[0])


__all__ = ["FORMAT", "RANK_ENTRY", "RANK_TARGET", "RANK_PROOF", "KIND_CODE", "KIND_NAME", "ANCHOR_SOURCES",
           "TIERS", "HOLE_ID", "label_rank", "ContractError", "DvEntry", "DvAnchor", "DvExample", "coupled_units"]
