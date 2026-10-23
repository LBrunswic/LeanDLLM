"""BASE's distractors, drawn per load (design §2, "BASE"; Q6; ancestor study E3b).

A distractor is matched to a gold slot on ROLE and LENGTH: each gold constant opens a stratum
`(role, ⌊log₂ slot length⌋)` (the length of its slot view, companions included, which is what the
model reads), and one distractor is drawn per stratum. A row with fewer than 8 gold slots draws extra
strata from uniformly chosen gold slots up to 8; a row with none draws 8 strata from the pool's gold
occurrences. So `|D| = max(8, |G|)`, E3b's draw.

THE DRAWS (`draw`):
- `F` (the default): within the stratum, a constant with probability proportional to how many TRAIN
  rows it is gold for, so distractors are as popular as gold is. E3b: the only draw whose
  length-and-role baseline is clean (within-example AUC 0.499), and with SYM-total@64 the only
  variant under the 0.55 tell bound (0.522) E3b selected against; the signed gate is 0.60 since
  2026-10-05 (`surface_probe_auc_folded_max`). Uniform draws give popularity away (AUC 0.777).
- `U`: uniform within the stratum (E3's draw), kept for comparison.
- `H_match` / `H_top`, the RETRIEVAL-HARD tier: the pool's constants scored by BM25 over kernel type
  references against the target's (documents are type-reference SETS, idf over the pool, k1 = 1.2,
  b = 0.75), drawn within the same strata: `H_top` the best-scoring, `H_match` the one whose score is
  nearest the gold member's. Built and REPORTED, never the default: E3b found it keeps a popularity
  tell (≈0.73 within-example) until it is popularity-weighted.

A stratum with no candidate falls back to the nearest length bucket of the role (±1…8), then the
role, then the whole pool, and each fallback is counted. The target, the gold slots, the arm's core and
every distractor already drawn are excluded.
"""
from __future__ import annotations

import bisect
import math
import random
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Collection, Mapping, Sequence

DRAWS = ("F", "U", "H_match", "H_top")


def length_bucket(n: int) -> int:
    return int(math.log2(max(1, int(n))))


@dataclass
class DrawPool:
    """The constants a distractor may be: every constant that is gold (W minus the arm's core) in some
    training row, with its stratum and its popularity (that row count)."""

    members: list[int]
    weight: dict[int, int]
    stratum_of: Callable[[int], tuple[int, int]]
    #: for the H tier: each member's type references, and the target's
    type_refs: Callable[[int], Sequence[int]] | None = None
    fallbacks: Counter = field(default_factory=Counter)

    def __post_init__(self):
        self.strata: dict[tuple[int, int], list[int]] = {}
        self.by_role: dict[int, list[int]] = {}
        for c in sorted(self.members):
            s = self.stratum_of(c)
            self.strata.setdefault(s, []).append(c)
            self.by_role.setdefault(s[0], []).append(c)
        self.cum = {k: _cum(v, self.weight) for k, v in self.strata.items()}
        self.cum_role = {k: _cum(v, self.weight) for k, v in self.by_role.items()}
        self.all = sorted(self.members)
        self.cum_all = _cum(self.all, self.weight)
        occ: list[tuple[int, int]] = []
        for c in self.all:
            occ.extend([self.stratum_of(c)] * int(self.weight.get(c, 0)))
        self.gold_occ = occ
        self._bm25 = None

    # ---- strata ---------------------------------------------------------------------------------
    def strata_for(self, gold: Sequence[int], rng: random.Random) -> list[tuple[tuple[int, int], int | None]]:
        g = sorted(gold)
        if g:
            st = [(self.stratum_of(x), x) for x in g]
            st += [(self.stratum_of(x), x) for x in (g[rng.randrange(len(g))] for _ in range(max(0, 8 - len(g))))]
            return st
        if not self.gold_occ:
            return []
        return [(self.gold_occ[rng.randrange(len(self.gold_occ))], None) for _ in range(8)]

    # ---- draws ----------------------------------------------------------------------------------
    def draw(self, target: int, gold: Sequence[int], *, rng: random.Random, how: str = "F",
             exclude: Collection[int] = frozenset(), limit: int | None = None) -> list[int]:
        if how not in DRAWS:
            raise ValueError(f"unknown draw {how!r}; one of {DRAWS}")
        excl = set(exclude) | set(gold) | {int(target)}
        strata = self.strata_for(gold, rng)
        if limit is not None:
            strata = strata[:max(0, limit)]
        if how.startswith("H"):
            return self._draw_h(target, strata, excl, rng, top=(how == "H_top"))
        weighted = how == "F"
        out = []
        for (role, b), _w in strata:
            x = self._one(role, b, excl, rng, weighted, how)
            if x is None:
                continue
            out.append(x)
            excl.add(x)
        return out

    def _one(self, role: int, b: int, excl: set, rng: random.Random, weighted: bool, how: str) -> int | None:
        x = self._pick((role, b), excl, rng, weighted)
        if x is not None:
            return x
        for d in range(1, 9):
            for bb in (b - d, b + d):
                if (role, bb) in self.strata:
                    x = self._pick((role, bb), excl, rng, weighted)
                    if x is not None:
                        self.fallbacks[f"{how}:nearest_bucket"] += 1
                        return x
        x = _pick_from(self.by_role.get(role, []), self.cum_role.get(role, []), excl, rng, weighted)
        if x is not None:
            self.fallbacks[f"{how}:role"] += 1
            return x
        x = _pick_from(self.all, self.cum_all, excl, rng, weighted)
        self.fallbacks[f"{how}:universe" if x is not None else f"{how}:none"] += 1
        return x

    def _pick(self, key, excl, rng, weighted):
        pool = self.strata.get(key)
        if not pool:
            return None
        return _pick_from(pool, self.cum[key], excl, rng, weighted)

    # ---- the retrieval-hard tier -------------------------------------------------------------------
    def _bm25_index(self):
        if self._bm25 is None:
            if self.type_refs is None:
                raise ValueError("the H tier needs the members' type references")
            post: dict[int, list[int]] = {}
            dl: dict[int, int] = {}
            for c in self.all:
                refs = set(int(x) for x in self.type_refs(c))
                dl[c] = len(refs)
                for r in refs:
                    post.setdefault(r, []).append(c)
            n = float(len(self.all))
            idf = {r: math.log((n - len(v) + 0.5) / (len(v) + 0.5) + 1.0) for r, v in post.items()}
            avg = sum(dl.values()) / max(1, len(dl))
            k1, bb = 1.2, 0.75
            wdl = {c: (k1 + 1.0) / (1.0 + k1 * (1.0 - bb + bb * dl[c] / max(avg, 1e-9))) for c in self.all}
            self._bm25 = (post, idf, wdl)
        return self._bm25

    def scores(self, target_refs: Collection[int]) -> dict[int, float]:
        post, idf, wdl = self._bm25_index()
        acc: dict[int, float] = {}
        for r in set(int(x) for x in target_refs):
            w = idf.get(r)
            if w is None:
                continue
            for c in post[r]:
                acc[c] = acc.get(c, 0.0) + w
        return {c: s * wdl[c] for c, s in acc.items()}

    def _draw_h(self, target, strata, excl, rng, *, top: bool) -> list[int]:
        sc = self.scores(self.type_refs(target) if self.type_refs else ())
        out = []
        for (role, b), w in strata:
            ref = sc.get(w, 0.0) if w is not None else None
            x = None
            for bb in [b] + [y for d in range(1, 9) for y in (b - d, b + d)]:
                cands = [c for c in self.strata.get((role, bb), []) if c not in excl]
                if not cands:
                    continue
                if top or ref is None:
                    x = max(cands, key=lambda c: (sc.get(c, 0.0), -c))
                else:
                    x = min(cands, key=lambda c: (abs(sc.get(c, 0.0) - ref), c))
                if bb != b:
                    self.fallbacks["H:nearest_bucket"] += 1
                break
            if x is None:
                x = self._one(role, b, excl, rng, True, "H")
            if x is None:
                continue
            out.append(x)
            excl.add(x)
        return out


def _cum(pool: Sequence[int], weight: Mapping[int, int]) -> list[int]:
    acc, out = 0, []
    for x in pool:
        acc += max(1, int(weight.get(x, 0)))
        out.append(acc)
    return out


def _pick_from(pool: Sequence[int], cum: Sequence[int], excl: set, rng: random.Random, weighted: bool) -> int | None:
    if not pool:
        return None
    for _ in range(16):
        x = pool[bisect.bisect_right(cum, rng.random() * cum[-1])] if weighted else pool[rng.randrange(len(pool))]
        if x not in excl:
            return x
    cand = [x for x in pool if x not in excl]
    if not cand:
        return None
    if not weighted:
        return cand[rng.randrange(len(cand))]
    c2 = []
    acc = 0
    w = dict(zip(pool, [cum[0]] + [cum[i] - cum[i - 1] for i in range(1, len(cum))]))
    for x in cand:
        acc += w[x]
        c2.append(acc)
    return cand[bisect.bisect_right(c2, rng.random() * c2[-1])]
