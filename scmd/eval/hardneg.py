"""Stage B V-B1: the `share` distractor draw, and the probe that accepts or refuses it.

WHY A FOURTH DRAW (STAGE-B-SCOPE §1.4, measured over the 881 complement targets of test1000 at the
eval load). Within an example, a gold slot shares on average 2.33 of the target statement's
constants against 0.25 for a shipped (`F`) distractor — those constants are the INDEX TOKENS the
model reads on both sides — so "which slot mentions what the target mentions" separates gold from
distractor at AUC 0.825 without reading a single type. The retrieval-hard tier (`H_match`,
`H_top`, `scmd.data.view.distract`) scores KERNEL TYPE REFERENCES by BM25 and leaves that tell at
0.755 / 0.60. `share` scores the tell itself: each pool member's document is its slot's VIEW-HOLE
set (`Shard2.u("view_holes", c)`), the query is the target statement's (`ex("target_holes", row)`),
and a member's score is the idf-weighted size of the overlap with the member's own constant left out
— exactly the probe's "shared constants". Within the gold slot's (role, length) stratum, with the H
tier's fallback chain (the nearest length bucket of the role, ±1…8, then the F draw over the role,
then the pool), it takes the TOP-scoring member (§3 V-B1); a tie at the top is broken
popularity-weighted (the F draw's weighting, so a tie does not hand back the popularity tell a
uniform pick gives away, `distract`'s E3b note).

It is EVAL-SIDE ONLY: `SharePool` wraps the assembler's `DrawPool` (same members, strata, weights
and fallback counter) and answers `how = "share"`; every other draw goes to `DrawPool.draw`
unchanged, so installing it moves no F/U/H draw (`ensure_share_pool`; `scmd.eval.presentation`
installs it only when `--distractor-draw share` asks). `scmd/data/view/*` is untouched, so the view
`code_sha` does not move.

THE ACCEPTANCE RULE (doc/stage-b-prereg-2026-10-24.md, V-B1): `share` is used only if its
shared-constant within-example AUC (gold vs distractor slots, mean over examples) on the §1.4 probe
is <= 0.55 (`ACCEPT_AUC_MAX`), with the popularity tell reported; otherwise it is reported as not
built. `probe` computes the §1.4 columns for any set of draws, by the scope's own definitions
(`STAGE-B-SCOPE/probe_asm2.py`, `analyse_probe2.py`).
"""
from __future__ import annotations

import math
import random
from typing import Any, Collection, Iterable, Sequence

from scmd.data.view.distract import DrawPool, _cum, _pick_from

SHARE = "share"
#: the pre-registered bar: a shared-constant within-example AUC above this refuses `share`
ACCEPT_AUC_MAX = 0.55


class SharePool(DrawPool):
    """A `DrawPool` that also draws `how = "share"` (module docstring). Built by `wrap` from the
    assembler's own pool: it IS that pool for every other draw."""

    @classmethod
    def wrap(cls, pool: DrawPool, shard: Any) -> "SharePool":
        obj = cls.__new__(cls)
        obj.__dict__.update(pool.__dict__)
        obj._shard = shard
        obj._share = None
        obj._row_of: dict[int, int] | None = None
        obj._score_cache: dict[int, dict[int, float]] = {}
        return obj

    # ---- the index ------------------------------------------------------------------------------
    def _share_index(self) -> tuple[Any, dict[int, Any], dict[int, float], dict[int, int]]:
        """`(member array, posting index arrays, idf, member -> index)` over the members' view-hole
        SETS; idf as the H tier's BM25 (`log((N - df + .5)/(df + .5) + 1)`, N = the pool)."""
        if self._share is None:
            import numpy as np

            sh = self._shard
            mem = list(self.all)
            pos = {c: j for j, c in enumerate(mem)}
            post: dict[int, list[int]] = {}
            self._own = np.zeros(len(mem), dtype=bool)
            for j, c in enumerate(mem):
                vh = {int(x) for x in sh.u("view_holes", c)} if c in sh.u_pos else set()
                self._own[j] = c in vh
                for r in vh:
                    post.setdefault(r, []).append(j)
            n = float(len(mem))
            idf = {r: math.log((n - len(v) + 0.5) / (len(v) + 0.5) + 1.0) for r, v in post.items()}
            self._share = (np.asarray(mem, dtype=np.int64),
                           {r: np.asarray(v, dtype=np.int64) for r, v in post.items()}, idf, pos)
        return self._share

    def query(self, target: int) -> set[int]:
        """The target statement's constants: its view row's `target_holes`."""
        if self._row_of is None:
            self._row_of = {}
            for i, c in enumerate(self._shard.const.tolist()):
                self._row_of.setdefault(int(c), i)
        i = self._row_of.get(int(target))
        return set() if i is None else {int(x) for x in self._shard.ex("target_holes", i)}

    def share_scores(self, target: int) -> dict[int, float]:
        """member -> Σ idf(r) over r in (view_holes(member) ∩ target's constants) minus the member
        itself; members scoring 0 are absent. Cached per target (one load draws once per target)."""
        t = int(target)
        if t not in self._score_cache:
            import numpy as np

            mem, post, idf, pos = self._share_index()
            acc = np.zeros(len(mem), dtype=np.float64)
            for r in self.query(t):
                ix = post.get(r)
                if ix is None:
                    continue
                acc[ix] += idf[r]
                j = pos.get(r)
                if j is not None and self._own[j]:
                    acc[j] -= idf[r]           # the member's own constant is not "shared"
            nz = np.flatnonzero(acc > 1e-12)
            # the LAST target only: a load draws each target once, and the pool is shared by all
            self._score_cache = {t: {int(mem[j]): float(acc[j]) for j in nz}}
        return self._score_cache[t]

    # ---- the draw -------------------------------------------------------------------------------
    def draw(self, target: int, gold: Sequence[int], *, rng: random.Random, how: str = "F",
             exclude: Collection[int] = frozenset(), limit: int | None = None) -> list[int]:
        if how != SHARE:
            return super().draw(target, gold, rng=rng, how=how, exclude=exclude, limit=limit)
        excl = set(exclude) | set(gold) | {int(target)}
        strata = self.strata_for(gold, rng)
        if limit is not None:
            strata = strata[:max(0, limit)]
        sc = self.share_scores(target)
        out: list[int] = []
        for (role, b), _w in strata:
            x = None
            for bb in [b] + [y for d in range(1, 9) for y in (b - d, b + d)]:
                cands = [c for c in self.strata.get((role, bb), []) if c not in excl]
                if not cands:
                    continue
                top = max(sc.get(c, 0.0) for c in cands)
                tied = [c for c in cands if sc.get(c, 0.0) == top]
                x = tied[0] if len(tied) == 1 else _pick_from(tied, _cum(tied, self.weight), set(),
                                                             rng, True)
                if bb != b:
                    self.fallbacks["share:nearest_bucket"] += 1
                break
            if x is None:
                x = self._one(role, b, excl, rng, True, SHARE)
            if x is None:
                continue
            out.append(x)
            excl.add(x)
        return out


def ensure_share_pool(asm: Any) -> SharePool:
    """Install `SharePool` on an assembler (idempotent) and return it. Only `share` reads it."""
    if not isinstance(asm.pool, SharePool):
        asm.pool = SharePool.wrap(asm.pool, asm.s)
    return asm.pool


# ══ the acceptance probe (STAGE-B-SCOPE §1.4) ════════════════════════════════════════════════════
def within_auc(pos: Sequence[float], neg: Sequence[float]) -> float | None:
    """P(a gold value > a distractor value) + ½ P(tie), over all pairs; None without both."""
    if not pos or not neg:
        return None
    s = 0.0
    for p in pos:
        for q in neg:
            s += 1.0 if p > q else 0.5 if p == q else 0.0
    return s / (len(pos) * len(neg))


def mean_within_auc(examples: Iterable[tuple[Sequence[float], Sequence[float]]]) -> tuple[float | None, int]:
    """The mean of `within_auc` over the examples where it is defined, and how many there were."""
    vals = [a for a in (within_auc(p, n) for p, n in examples) if a is not None]
    return (sum(vals) / len(vals) if vals else None), len(vals)


def accepted(auc: float | None, bar: float = ACCEPT_AUC_MAX) -> bool:
    return auc is not None and auc <= bar


FEATURES = ("shared_constants", "shared_constants_idf", "popularity", "bm25_typerefs")


def probe(src: Any, rows: Sequence[int], *, draws: Sequence[str] = ("F", "H_match", "H_top", SHARE),
          load_seed: int = 20261004, load_epoch: int = 0) -> dict[str, Any]:
    """The §1.4 table for `draws` over `rows` (view rows), at the eval load: per draw, the
    within-example AUC of gold vs distractor slots and the two means, for the four features the
    scope reads — `shared_constants` (|view_holes(c) ∩ target_holes| minus c itself, the tell the
    acceptance rule reads), the same weighted by the H tier's BM25 idf over type references
    (`shared_constants_idf`), `popularity` (the pool's train-row count) and `bm25_typerefs` (the H
    tier's own score) — plus `gold_same` (rows whose gold set equals the shipped draw's) and
    `accepted` (`shared_constants` AUC <= `ACCEPT_AUC_MAX`). `F` is the view's own draw."""
    sh, asm = src.shard, src.asm
    if SHARE in draws:
        ensure_share_pool(asm)
    pool = asm.pool
    _post, idf_t, _w = pool._bm25_index()

    def trefs(c: int):
        return sh.u("trefs", c) if c in sh.u_pos else ()

    def gold(a: Any) -> list[int]:
        return sorted(c for c, t in zip(a.slot_consts, a.tiers) if t == "gold")

    shipped = {int(r): gold(asm.assemble(int(r), seed=load_seed, epoch=load_epoch)) for r in rows}
    bm_of: dict[int, dict[int, float]] = {}
    out: dict[str, Any] = {"n_rows": len(rows), "load": [load_seed, load_epoch], "draws": {}}
    for how in draws:
        per = {f: [] for f in FEATURES}
        sums = {f: [0.0, 0, 0.0, 0] for f in FEATURES}
        same = 0
        for row in rows:
            a = asm.assemble(int(row), seed=load_seed, epoch=load_epoch,
                             draw=None if how == "F" else how)
            same += gold(a) == shipped[int(row)]
            th = {int(x) for x in sh.ex("target_holes", int(row))}
            if int(a.const_id) not in bm_of:
                bm_of[int(a.const_id)] = pool.scores(trefs(int(a.const_id)))
            bm = bm_of[int(a.const_id)]
            vals: dict[str, tuple[list, list]] = {f: ([], []) for f in FEATURES}
            for c, t in zip(a.slot_consts, a.tiers):
                if t not in ("gold", "distractor"):
                    continue
                vh = {int(x) for x in sh.u("view_holes", int(c))} if int(c) in sh.u_pos else set()
                shared = (vh & th) - {int(c)}
                f = {"shared_constants": len(shared),
                     "shared_constants_idf": sum(idf_t.get(x, 0.0) for x in shared),
                     "popularity": int(pool.weight.get(int(c), 0)),
                     "bm25_typerefs": bm.get(int(c), 0.0)}
                k = 0 if t == "gold" else 1
                for name, v in f.items():
                    vals[name][k].append(v)
                    sums[name][2 * k] += v
                    sums[name][2 * k + 1] += 1
            for name in FEATURES:
                per[name].append(vals[name])
        d: dict[str, Any] = {"gold_same": same}
        for name in FEATURES:
            auc, n_ex = mean_within_auc(per[name])
            gs, gn, ds, dn = sums[name]
            d[name] = {"auc": auc, "gold_mean": gs / gn if gn else None,
                       "distractor_mean": ds / dn if dn else None}
            d["n_examples"] = n_ex             # the same for every feature: rows with gold and distractors
        d["accepted"] = accepted(d["shared_constants"]["auc"])
        out["draws"][how] = d
    out["fallbacks"] = dict(pool.fallbacks)
    out["rule"] = (f"share is used only if its shared_constants within-example AUC <= {ACCEPT_AUC_MAX} "
                   "(doc/stage-b-prereg-2026-10-24.md, V-B1); the popularity tell is reported beside it")
    return out


__all__ = ["ACCEPT_AUC_MAX", "FEATURES", "SHARE", "SharePool", "accepted", "ensure_share_pool",
           "mean_within_auc", "probe", "within_auc"]
