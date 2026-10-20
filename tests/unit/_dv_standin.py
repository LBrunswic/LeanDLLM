"""The model package's STAND-IN for the A6 example contract, and the examples its tests read.

`scmd.data.view.dv_example` (`scmd-dv-example/1`) is WP-E2-data's, committed on `v6/wp-e2-data`
(65d677b) and not on this branch. This file mirrors its three dataclasses FIELD FOR FIELD — the
names `scmd.train.dv.collate_dv` reads — and builds them from `scmd.data.view.allocate.allocate`'s
own output (the reference, not edited here), so a test exercises the real numbering. When the
contract lands, the integrator replaces `DvEntry` / `DvAnchor` / `DvExample` here by imports of the
real ones; `from_allocation` is then the producer's job and this file shrinks to `example_*`.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Sequence

from scmd.common.schemas import EOS_ID, N_SPECIAL
from scmd.data.view.allocate import LocalOcc, Segment, allocate, rank_of

KIND_CODE = {"plain": 0, "term": 1, "hyp": 2, "constant": 3, "type": 4}
HOLE_ID = -1


@dataclass(frozen=True)
class DvEntry:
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
    diag: dict[str, int] = field(default_factory=dict)


def from_allocation(segments: Sequence[Segment], toks: Sequence[Sequence[int]],
                    tiers: Sequence[str], *, kind_of: Any = lambda c: "constant",
                    proof_spans: Sequence[tuple[int, int]] = (), i: int = 0) -> DvExample:
    """`allocate(segments)` -> the contract's `DvExample`. `toks[s]` is segment `s`'s token ids
    (`HOLE_ID` at a constant, any placeholder at a local); `tiers` one per shown entry."""
    a = allocate(segments, kind_of=kind_of)
    if a.refused:
        raise ValueError(f"the allocator refused the example: {dict(a.refusals)}")
    tok = [int(x) for t in toks for x in t]
    n = len(a.dyn)
    assert len(tok) == n
    ranks = [rank_of(a.labels[a.seg[p]]) for p in range(n)]
    segs = []
    for j, lab in enumerate(a.labels):
        s0 = a.seg_start[j]
        s1 = a.seg_start[j + 1] if j + 1 < len(a.seg_start) else n
        segs.append((lab, s0, s1))
    entries, it = [], iter(tiers)
    for lab, s0, s1 in segs:
        if rank_of(lab) == 0:
            entries.append(DvEntry(lab, s0, s1, next(it), a.dyn[s0]))
    entry_at = {e.start: j for j, e in enumerate(entries)}
    anchors = []
    for d in range(a.k):
        p0 = next(p for p in range(n) if a.dyn[p] == d)
        if p0 in entry_at:
            j = entry_at[p0]
            stub = entries[j].stub
            ment = tuple(p for p in range(n) if a.dyn[p] == d and not a.is_decl[p] and ranks[p] < 2)
            anchors.append(DvAnchor(d, "stub" if stub else "entry", p0, j, ment if stub else ()))
        else:
            anchors.append(DvAnchor(d, "local", p0))
    const = [int(e[1]) if isinstance(e, tuple) and e[0] == "c" else -1 for e in a.entity]
    couple = []
    for p in range(n):
        if ranks[p] == 2 and a.is_decl[p]:
            uses = tuple(u for u in range(n) if a.decl_of[u] == p and not a.is_decl[u])
            if uses:
                couple.append((p, uses))
    return DvExample(i=i, seed=0, epoch=0, tok=tok, dyn=list(a.dyn), is_decl=list(a.is_decl),
                     decl_of=list(a.decl_of), kind=[KIND_CODE[x] for x in a.kind],
                     seg=list(a.seg), rank=ranks, segments=segs, entries=entries, anchors=anchors,
                     entity_kind=list(a.entity_kind), entity_const=const, k=a.k, k_pre=a.k_pre,
                     proof_spans=list(proof_spans), couple=couple)


def example_hand(*, i: int = 0) -> DvExample:
    """One hand-made A6 example: a stub (200), two entries (100, a constant; 300, a type) with a
    local binder in an entry body, a target with a hypothesis binder, a proof that allocates a term
    binder and points at an entry, at its own binder and at the target's binder.

        context:0  ⟨200⟩                               (R13 stub)
        slot:1     ⟨100⟩ 20 x₀ 21 x₀ ⟨200⟩              (x₀ an entry-body local)
        slot:2     ⟨300⟩ 22 ⟨100⟩ 23
        target     24 h 25 ⟨300⟩ h ⟨200⟩                (h a statement binder)
        proof      26 y 27 y ⟨100⟩ h <eos>              (y a proof binder)
    """
    s = N_SPECIAL
    segs = [Segment("context:0", 1, {0: 200}, (), head=200),
            Segment("slot:1", 6, {0: 100, 5: 200},
                    [LocalOcc(2, ("e1", "x"), True, "term"), LocalOcc(4, ("e1", "x"), False, "term")],
                    head=100),
            Segment("slot:2", 4, {0: 300, 2: 100}, (), head=300),
            Segment("target", 6, {3: 300, 5: 200},
                    [LocalOcc(1, ("t", "h"), True, "hyp"), LocalOcc(4, ("t", "h"), False, "hyp")]),
            Segment("proof", 7, {4: 100},
                    [LocalOcc(1, ("p", "y"), True, "term"), LocalOcc(3, ("p", "y"), False, "term"),
                     LocalOcc(5, ("t", "h"), False, "hyp")])]
    H = HOLE_ID
    toks = [[H], [H, s + 10, H, s + 11, H, H], [H, s + 12, H, s + 13],
            [s + 14, H, s + 15, H, H, H], [s + 16, H, s + 17, H, H, H, EOS_ID]]
    return from_allocation(segs, toks, ["stub", "gold", "distractor"],
                           kind_of=lambda c: "type" if c == 300 else "constant",
                           proof_spans=[(17, 19), (19, 23)], i=i)


def example_random(rng: random.Random, *, k: int = 6, body: int = 5, n_tok: int = 24,
                   i: int = 0) -> DvExample:
    """A random, LEARNABLE A6 example for the smoke: `k` entries with random bodies (each mentioning
    an earlier entry now and then), a target that mentions ONE entry (the gold) and binds `h`, and
    the proof `A ⟨gold⟩ y B y h <eos>` — position 1 must point at the entry the target names, the
    use of `y` at the proof's own binder and the use of `h` at the target's binder."""
    s = N_SPECIAL
    consts = list(range(1000, 1000 + k))
    segs, toks = [], []
    for j, c in enumerate(consts):
        cs, tk = {0: c}, [HOLE_ID]
        for q in range(1, body):
            if j and rng.random() < 0.2:
                cs[q] = consts[rng.randrange(j)]
                tk.append(HOLE_ID)
            else:
                tk.append(s + rng.randrange(n_tok))
        segs.append(Segment(f"slot:{j}", body, cs, (), head=c))
        toks.append(tk)
    g = rng.randrange(k)
    segs.append(Segment("target", 5, {2: consts[g]},
                        [LocalOcc(1, ("t", "h"), True, "hyp"), LocalOcc(3, ("t", "h"), False, "hyp")]))
    toks.append([s + n_tok, HOLE_ID, HOLE_ID, HOLE_ID, s + n_tok + 1])
    segs.append(Segment("proof", 7, {1: consts[g]},
                        [LocalOcc(2, ("p", "y"), True, "term"), LocalOcc(4, ("p", "y"), False, "term"),
                         LocalOcc(5, ("t", "h"), False, "hyp")]))
    toks.append([s + n_tok + 2, HOLE_ID, HOLE_ID, s + n_tok + 3, HOLE_ID, HOLE_ID, EOS_ID])
    return from_allocation(segs, toks, ["gold"] * k, i=i)
