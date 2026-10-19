"""Held-out loss: the measurement this project has never had.

THE DEFECT THIS EXISTS FOR
──────────────────────────
`eval_metric` in `$data_root/metrics.sqlite3` has **zero rows across every run this project has ever
made**, and `scmd.train.run.Runner.fit` has no eval branch. So every loss figure in the repo —
`SCOREBOARD.md`'s, the S16 report's, the S17 pilot arm's 100-epoch curve — is TRAINING loss on
168,807 examples the model has now seen 100 times. `MetricStore.log_eval` was written, tested, and
never called.

That matters because of what the pilot arm's curve does: at epoch 99 it is still falling, at
−6.02e-04/epoch (t = −11.55), over a window where the LR is pinned at its 3e-05 floor so the decline
is not an anneal artefact. Read as training loss that says "under-trained"; read as *anything* it
says nothing, because a monotone train-loss decline over 100 repeats of a fixed corpus cannot
distinguish continued generalisation from memorisation. This module is what makes the distinction.

COMMON RANDOM NUMBERS, NOT MORE SAMPLES
───────────────────────────────────────
The naive design — evaluate each checkpoint on a fresh draw — **cannot resolve a 1% change at any
number of samples**. Its floor is the BETWEEN-EXAMPLE variance, which shrinks only with the number
of held-out rows and that is capped at 24,029: even at a generous per-example sd of 0.15 the level
SE is 0.88% of L and a difference of two levels is 1.25%. More `t` draws do not touch it.

So every nuisance is pinned identically across checkpoints and cancels in every difference:

  * **the assembled example** — `ScmdDataset.__getitem__` is pure in `(run_seed, epoch, example_id)`
    and re-rolls the distractor slate and the randomised slot names per epoch, so the epoch is fixed
    and DECLARED (`EpochSpec.epoch`). The choice confounds the early checkpoints, which had not been
    curriculum'd to that slate, and not the late ones, where the question lives;
  * **the corruption** — drawn ONCE and reused. Not re-derived per checkpoint from a seed, *reused*:
    the same `Corruption` object, so the mask and the noisy proof are identical by construction
    rather than by an argument about determinism;
  * **`t`** — a deterministic stratified grid of midpoints rather than a draw, so there is no seed to
    get wrong. At `M = 10` it coincides with `loss_by_t`'s ten buckets.

A note on why `t` is the SMALLEST of the three, because the obvious design pins only it. The `1/t`
weight **cancels** between numerator and denominator of the self-normalised ratio the loss curve
actually plots — verified against the run: epoch 99's ten bucket means average to 0.11061 against
the logged aggregate 0.10983, a 0.7% difference, where a surviving `1/t` would have put the
aggregate near bucket 0's 0.035. Measured, the between-`t` share of the per-example variance is
**6.2%**. Pinning `t` alone leaves 94% of the nuisance free.

The grid is a midpoint quadrature of `E_t[·]`, so it carries an O(1/M²) offset in the LEVEL — and
the same offset at every checkpoint, so it is exactly zero in every difference and in every slope.

WHAT IS NOT PINNED, DELIBERATELY
────────────────────────────────
Nothing about the model. `score_design` takes the model as an argument and touches no global state,
so two checkpoints scored through it see literally the same tensors.

ARM-AGNOSTIC, WITH ONE EXPLICIT BRANCH
──────────────────────────────────────
The arm is read from the checkpoint, never from a flag, and `objective.require_arm` then makes a
mismatch a hard error rather than a plausible number. `ArObjective`'s loss is DETERMINISTIC given
the batch — no `t`, no mask — so `M` is forced to 1 on that arm. Running M draws would repeat one
number M times and report `n = rows × M`, which is fabricated precision. The two arms' levels are
different estimands and must never share an axis; `ESTIMATOR` is what carries that.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Sequence

__all__ = [
    "EvalDesign",
    "ESTIMATOR",
    "HeldoutError",
    "Scored",
    "aggregate",
    "heldout_design",
    "paired",
    "stratified_limits",
    "trend",
]


class HeldoutError(ValueError):
    """A held-out design or scoring pass that cannot be trusted, refused rather than defaulted."""


#: The estimand, per arm. Carried into every artifact and every `log_eval` row, because the two are
#: NOT comparable in level: `MdlmObjective` reports a `1/t`-weighted mean over MASKED positions,
#: `ArObjective` an unweighted mean over all `Ly` positions including the `<pad>` tail. A reader who
#: puts them on one axis is reading two quantities as one, and only this string stops them.
ESTIMATOR: dict[str, str] = {
    "scmd": "mdlm_selfnorm_tgrid_v1",
    "ar": "ar_nll_allpos_v1",
}

#: The three splits R4 scores on, plus the union. `""` is the union's key because `EvalKey` validates
#: `split` against `schemas.SPLITS` and the union is not one of them — the empty string is the
#: grammar's own way of saying "not split-specific".
UNION = ""


@dataclass(frozen=True)
class Chunk:
    """One collated batch, and the splits every one of its rows is held out by.

    **HOMOGENEOUS IN MEMBERSHIP, AND THAT IS THE WHOLE REASON THIS TYPE EXISTS.** `LossTerms`
    aggregates over a batch and cannot say which row contributed what, so a chunk mixing a
    `file`-only row with a `temporal`-only one could not be attributed to either population without
    a SECOND gather — a second definition of "which positions count", which
    `objective._terms_from_positions` refuses on exactly these grounds. Grouping rows by their
    membership class first makes every per-split aggregate an exact sum over whole chunks instead.

    Seven classes are possible over three splits; corpus_v2 realises all of them, with 22,985 rows
    in a single-split class, 1,020 in a two-split class and 24 in all three.
    """

    rows: tuple[int, ...]
    splits: tuple[str, ...]


@dataclass(frozen=True)
class EvalDesign:
    """Everything held constant across checkpoints. The identity of a held-out measurement.

    `design_sha` is what makes two numbers comparable: same sha, same rows, same chunking, same
    epoch, same `t` grid, so a difference is a difference between models. The gold-oracle draw
    taught this project that a population regenerated from a seed after a code change silently
    becomes a different population — `design_sha` is that lesson applied to a loss.

    The chunking is part of the identity because it is part of the estimator: the RATIO over a
    population is invariant to it, but the per-chunk spread the paired statistics are built from is
    not, so two passes at different `micro_batch` are not the same measurement.
    """

    rows: tuple[int, ...]
    #: row -> the splits it is test-side of. A row is in the union exactly once and in 1-3 subsets.
    membership: Mapping[int, tuple[str, ...]]
    chunks: tuple[Chunk, ...]
    t_grid: tuple[float, ...]
    epoch: int
    run_seed: int
    arm: str
    #: `m` as ASKED for, kept beside `len(t_grid)` so a forced AR reduction is visible, not silent.
    m_requested: int = 1
    micro_batch: int = 32
    shard: str = ""
    corpus_id: str = ""
    #: The splits whose test sides make up the population. `schemas.SPLITS` for every pre-v5e shard;
    #: a corpus v5e view's own (`file`, `novel_premises`: it has no temporal side). Not in
    #: `design_sha`, which the rows and chunks already determine, so no pre-v5e design moves.
    splits: tuple[str, ...] = ()
    #: Corpus v6 (WP-C): the per-split row quota a STRATIFIED `limit` drew, `(split, n)` pairs in
    #: `splits` order — empty for a union-level `limit` (every design before 2026-10-19). Part of
    #: `design_sha` v=2, below, so a stratified pilot number can never be mistaken for a uniform one.
    limit_per_split: tuple[tuple[str, int], ...] = ()

    def __post_init__(self) -> None:
        if not self.splits:
            from scmd.common.schemas import SPLITS

            object.__setattr__(self, "splits", tuple(SPLITS))
        if self.arm not in ESTIMATOR:
            raise HeldoutError(f"unknown arm {self.arm!r}; known: {sorted(ESTIMATOR)}")
        if not self.rows:
            raise HeldoutError("a held-out design with no rows measures nothing")
        if len(set(self.rows)) != len(self.rows):
            raise HeldoutError("duplicate rows would double-count an example in the ratio")
        if tuple(sorted(self.rows)) != self.rows:
            raise HeldoutError("rows must be sorted, so the design is a set and not an order")
        if not self.t_grid:
            raise HeldoutError("t_grid must have at least one point")
        if self.arm == "ar" and len(self.t_grid) != 1:
            raise HeldoutError(
                f"the AR arm's loss has no `t` and is deterministic given the batch, so "
                f"{len(self.t_grid)} draws would repeat one number and report n = rows x "
                f"{len(self.t_grid)}. `heldout_design` forces m=1 for arm='ar'.")

    @property
    def m(self) -> int:
        return len(self.t_grid)

    @property
    def estimator(self) -> str:
        return ESTIMATOR[self.arm]

    def population(self, split: str) -> tuple[int, ...]:
        """The rows in one population. `UNION` is everything; a split name is its test side."""
        if split == UNION:
            return self.rows
        return tuple(r for r in self.rows if split in self.membership[r])

    def chunks_in(self, split: str) -> tuple[int, ...]:
        """Chunk INDICES belonging to one population. Exact because chunks are membership-uniform.

        `UNION` is every chunk. For a named split it is the chunks whose class contains it — and
        because the class is uniform within a chunk, "contains it" is a property of the chunk and
        not of some of its rows, which is what makes the per-split ratio a sum rather than an
        approximation.
        """
        if split == UNION:
            return tuple(range(len(self.chunks)))
        return tuple(i for i, c in enumerate(self.chunks) if split in c.splits)

    @property
    def populations(self) -> dict[str, int]:
        return {UNION: len(self.rows), **{s: len(self.population(s)) for s in self.splits}}

    @property
    def sha_version(self) -> int:
        """1 for every design a pre-v6 shard or a v5e view can produce (their shas are the
        committed curves' identities and must not move); 2 — the slice names and the per-split
        quotas folded in — once a design holds out a v6 slice (`schemas.V6_SLICES`) or was drawn
        with a stratified limit. The rule is a property of the design, not a flag, so an old
        design cannot be re-labelled and a new one cannot be mistaken for an old one."""
        from scmd.common.schemas import SPLITS

        if self.limit_per_split or set(self.splits) - set(SPLITS):
            return 2
        return 1

    @property
    def design_sha(self) -> str:
        from scmd.common.ids import sha256_obj

        payload: dict[str, Any] = {
            "rows": list(self.rows),
            "chunks": [list(c.rows) for c in self.chunks],
            "t_grid": [float(t) for t in self.t_grid],
            "epoch": int(self.epoch),
            "run_seed": int(self.run_seed),
            "arm": self.arm,
            "shard": self.shard,
            "corpus_id": self.corpus_id,
            "v": self.sha_version,
        }
        if payload["v"] >= 2:
            payload["splits"] = list(self.splits)
            payload["limit_per_split"] = [[str(k), int(v)] for k, v in self.limit_per_split]
        return sha256_obj(payload)

    def as_dict(self) -> dict[str, Any]:
        return {
            "design_sha": self.design_sha,
            "n_rows": len(self.rows),
            "n_chunks": len(self.chunks),
            "micro_batch": self.micro_batch,
            "m": self.m,
            "m_requested": self.m_requested,
            "t_grid": [float(t) for t in self.t_grid],
            "epoch": self.epoch,
            "run_seed": self.run_seed,
            "arm": self.arm,
            "estimator": self.estimator,
            "shard": self.shard,
            "corpus_id": self.corpus_id,
            "populations": self.populations,
            "splits": list(self.splits),
            "sha_version": self.sha_version,
            "limit_per_split": {k: int(v) for k, v in self.limit_per_split},
        }


def t_midpoints(m: int, *, t_min: float, t_max: float) -> tuple[float, ...]:
    """`m` stratified midpoints of `[t_min, t_max]`. Deterministic — there is no seed to record.

    Midpoints rather than endpoints because `t -> 0` is where the `1/t` weight and the masking rate
    both blow up, and a grid that included `t_min` would put one stratum's whole mass at the worst
    conditioned point of the schedule.
    """
    if m < 1:
        raise HeldoutError(f"m must be >= 1, got {m}")
    if not 0.0 < t_min < t_max < 1.0:
        raise HeldoutError(f"need 0 < t_min < t_max < 1, got ({t_min}, {t_max})")
    w = (t_max - t_min) / m
    return tuple(t_min + w * (i + 0.5) for i in range(m))


def stratified_limits(limit: int, pools: Mapping[str, int], *, min_per_split: int = 1) -> dict[str, int]:
    """`limit` rows spread over the splits' pools by LARGEST REMAINDER, at least `min_per_split`
    from every non-empty pool, never more than a pool holds. The v6 held-out trigger
    (`[curriculum] advance = "heldout"`) reads ONE slice's loss, so a limit that left that slice
    empty would be a trigger that can never fire — refused here, at design time, where the error
    names the slice, rather than at `aggregate`, where it reads as "population empty".

    `pools` is `split -> test-side row count` in the splits' order; a split with an empty pool is
    refused. Deterministic in its arguments: no seed enters."""
    order = list(pools)
    empty = [s for s in order if int(pools[s]) <= 0]
    if empty:
        raise HeldoutError(
            f"split(s) {empty} have NO test-side rows in this assignment; a stratified limit cannot "
            "draw from an empty slice, and a slice with no held-out row can neither be scored nor "
            "trigger anything. Hold out the slice in splits.json, or drop it from `[eval].splits`.")
    total = sum(int(pools[s]) for s in order)
    if limit <= 0 or limit >= total:
        return {s: int(pools[s]) for s in order}
    if limit < min_per_split * len(order):
        raise HeldoutError(
            f"limit {limit} cannot give at least {min_per_split} row(s) to each of the "
            f"{len(order)} splits {order}; raise `limit` or name fewer splits")
    exact = {s: limit * int(pools[s]) / total for s in order}
    q = {s: max(min_per_split, min(int(pools[s]), int(exact[s]))) for s in order}
    rest = limit - sum(q.values())
    if rest > 0:
        # largest remainder first, ties to the earlier split; a pool at its cap takes nothing
        by_rem = sorted(order, key=lambda s: (-(exact[s] - int(exact[s])), order.index(s)))
        i = 0
        while rest > 0 and any(q[s] < int(pools[s]) for s in order):
            s = by_rem[i % len(by_rem)]
            if q[s] < int(pools[s]):
                q[s] += 1
                rest -= 1
            i += 1
    elif rest < 0:
        # the floors overshot (a tiny limit against many splits): take back from the largest quotas
        for s in sorted(order, key=lambda s: (-q[s], order.index(s))):
            while rest < 0 and q[s] > min_per_split:
                q[s] -= 1
                rest += 1
    assert sum(q.values()) == limit, (q, limit)
    return q


def heldout_design(decls: Sequence[str], assignment: Mapping[str, Mapping[str, str]], *,
                   arm: str, m: int, epoch: int, run_seed: int,
                   t_min: float | None = None, t_max: float | None = None,
                   limit: int = 0, limit_seed: int = 0, micro_batch: int = 32,
                   shard: str = "", corpus_id: str = "",
                   splits: Sequence[str] | None = None,
                   stratified: bool = False,
                   limit_per_split: Mapping[str, int] | None = None) -> EvalDesign:
    """The held-out population and everything held constant over it.

    THE POPULATION IS THE COMPLEMENT OF WHAT THE ARM TRAINED ON, and that is not the same as any one
    split's test side. `ShardSource` trains on `split_indices(side="train")` over all three splits —
    the three-way INTERSECTION, 168,807 of corpus_v2's 192,836 rows — so the complement is 24,029.
    Measured on corpus_v2, the union of the three per-split test sides is exactly that complement
    with no unassigned residue; that is a property of this `splits.json` rather than a guarantee of
    `split_indices` (which skips any decl absent from `assignment`), so `heldout_loss` checks it and
    this function does not assume it.

    `limit` subsamples for a pilot pass. It draws with `python_random(limit_seed)` and the drawn set
    goes into `design_sha`, so a pilot number can never be mistaken for a full one. By default the
    draw is UNIFORM OVER THE UNION (every design before 2026-10-19, whose shas must not move);
    `stratified=True` spreads `limit` over the splits by largest remainder with at least one row
    per split (`stratified_limits`), and `limit_per_split` names the quota per split outright —
    either refuses an empty slice at design time. A row test-side in several splits is drawn once,
    for the first split in `splits` order that reaches it. The quotas go into `design_sha` (v=2).

    `splits` (corpus v5e): the splits the population is the complement of, `schemas.SPLITS` by
    default. A v5e view has `file` and `novel_premises` and no temporal side, and its rows are keyed
    by const id: pass `decls` as the shard's const ids, as strings, and `assignment` as the view's
    `assignment_by_id` — `split_indices` is positional over `decls`, so the keying is the caller's.
    """
    from scmd.common.rng import python_random
    from scmd.common.schemas import SPLITS as _ALL
    from scmd.data.splits import split_indices

    SPLITS = tuple(splits) if splits is not None else tuple(_ALL)

    if arm not in ESTIMATOR:
        raise HeldoutError(f"unknown arm {arm!r}; known: {sorted(ESTIMATOR)}")
    train = set(split_indices(decls, assignment, side="train", splits=SPLITS))
    per_split = {s: set(split_indices(decls, assignment, side="test", splits=(s,))) for s in SPLITS}
    rows = sorted(set().union(*per_split.values()))
    leak = [r for r in rows if r in train]
    if leak:
        raise HeldoutError(
            f"{len(leak)} rows are BOTH train-side of every split and test-side of one, which is "
            "arithmetically impossible and means `split_indices` or `splits.json` changed under "
            f"this pass. First few: {leak[:5]}")
    quotas: dict[str, int] = {}
    if limit_per_split is not None:
        unknown = sorted(set(limit_per_split) - set(SPLITS))
        if unknown:
            raise HeldoutError(f"limit_per_split names split(s) {unknown} the design does not hold "
                               f"out ({list(SPLITS)})")
        pools = {s: len(per_split[s]) for s in SPLITS}
        stratified_limits(0, pools)                       # refuses an empty slice, names it
        quotas = {s: int(limit_per_split.get(s, pools[s])) for s in SPLITS}
        bad = [s for s in SPLITS if quotas[s] <= 0 or quotas[s] > pools[s]]
        if bad:
            raise HeldoutError(f"limit_per_split asks {[(s, quotas[s]) for s in bad]} of pools "
                               f"{[(s, pools[s]) for s in bad]}: each quota must be in [1, pool]")
    elif stratified:
        quotas = stratified_limits(int(limit), {s: len(per_split[s]) for s in SPLITS})
    if quotas:
        rng = python_random(limit_seed)
        drawn: set[int] = set()
        for s in SPLITS:
            pool = sorted(per_split[s] - drawn)
            take = min(quotas[s], len(pool))
            drawn |= set(rng.sample(pool, take))
        rows = sorted(drawn)
    elif limit and limit < len(rows):
        rows = sorted(python_random(limit_seed).sample(rows, limit))

    # Group by membership class BEFORE chunking, so every chunk is uniform and every per-split
    # aggregate is an exact sum over whole chunks. See `Chunk`.
    by_class: dict[tuple[str, ...], list[int]] = {}
    for r in rows:
        cls = tuple(s for s in SPLITS if r in per_split[s])
        by_class.setdefault(cls, []).append(r)
    chunks = tuple(
        Chunk(rows=tuple(members[i:i + micro_batch]), splits=cls)
        for cls, members in sorted(by_class.items())
        for i in range(0, len(members), micro_batch))

    # `LINEAR`'s own support, so the grid cannot describe a schedule the objective does not use.
    from scmd.model.noise import LINEAR

    lo = LINEAR.t_min if t_min is None else t_min
    hi = LINEAR.t_max if t_max is None else t_max
    m_eff = 1 if arm == "ar" else max(1, int(m))
    return EvalDesign(
        rows=tuple(rows),
        membership={r: tuple(s for s in SPLITS if r in per_split[s]) for r in rows},
        chunks=chunks,
        t_grid=t_midpoints(m_eff, t_min=lo, t_max=hi),
        epoch=int(epoch), run_seed=int(run_seed), arm=arm, m_requested=int(m),
        micro_batch=int(micro_batch), shard=shard, corpus_id=corpus_id, splits=tuple(SPLITS),
        limit_per_split=tuple((s, int(quotas[s])) for s in SPLITS) if quotas else ())


@dataclass
class Scored:
    """One checkpoint's per-`(chunk, draw)` numerator and denominator, before aggregation.

    RAW SUMS, NOT A MEAN. The loss is a RATIO of sums, and `mean(per-chunk means)` is a different
    number whenever chunks differ in masked-position count — which they always do, because the mask
    size is `~Ly * t`. Keeping the two vectors is what lets any population be re-aggregated exactly,
    and what makes a paired comparison possible at all.

    The unit is the CHUNK rather than the row because `LossTerms` aggregates over a batch. That
    costs nothing statistically — the sd of a chunk mean is `sigma/sqrt(B)` over `n/B` chunks, so
    `SE = sigma/sqrt(n)` either way — and it is exact for every population because `Chunk` is
    membership-uniform.
    """

    step: int
    loss_sum: list[list[float]] = field(default_factory=list)
    denom: list[list[float]] = field(default_factory=list)
    n_masked: list[list[int]] = field(default_factory=list)

    def ensure(self, n_chunks: int, m: int) -> None:
        if not self.loss_sum:
            self.loss_sum = [[0.0] * m for _ in range(n_chunks)]
            self.denom = [[0.0] * m for _ in range(n_chunks)]
            self.n_masked = [[0] * m for _ in range(n_chunks)]

    def add(self, chunk: int, draw: int, *, loss_sum: float, denom: float, n_masked: int) -> None:
        self.loss_sum[chunk][draw] = float(loss_sum)
        self.denom[chunk][draw] = float(denom)
        self.n_masked[chunk][draw] = int(n_masked)

    def per_chunk(self, chunks: Iterable[int]) -> list[float]:
        """One ratio per chunk — the unit a paired comparison differences."""
        out = []
        for c in chunks:
            num, den = sum(self.loss_sum[c]), sum(self.denom[c])
            out.append(num / den if den else float("nan"))
        return out


def _spread(values: Sequence[float]) -> tuple[float, float]:
    n = len(values)
    if n == 0:
        return float("nan"), float("nan")
    mean = sum(values) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in values) / (n - 1)) if n > 1 else 0.0
    return sd, (sd / math.sqrt(n) if n else float("nan"))


def aggregate(scored: Scored, design: EvalDesign, split: str = UNION) -> dict[str, Any]:
    """The ratio over one population, with the raw sums kept so it can be re-derived exactly."""
    cs = design.chunks_in(split)
    if not cs:
        raise HeldoutError(f"population {split!r} is empty in this design")
    num = sum(sum(scored.loss_sum[c]) for c in cs)
    den = sum(sum(scored.denom[c]) for c in cs)
    if den <= 0.0:
        raise HeldoutError(f"population {split!r} scored zero masked positions")
    sd, se = _spread(scored.per_chunk(cs))
    by_t = []
    for j in range(design.m):
        jn = sum(scored.loss_sum[c][j] for c in cs)
        jd = sum(scored.denom[c][j] for c in cs)
        by_t.append(jn / jd if jd else float("nan"))
    return {
        "n_rows": len(design.population(split)),
        "n_chunks": len(cs),
        "n_draws": len(design.population(split)) * design.m,
        "loss": num / den,
        "loss_sum": num,
        "denom": den,
        "n_masked": sum(sum(scored.n_masked[c]) for c in cs),
        "sd_per_chunk": sd,
        "se_unpaired": se,
        "by_t": by_t,
    }


def paired(a: Scored, b: Scored, design: EvalDesign, split: str = UNION) -> dict[str, Any]:
    """`b - a` on the SAME chunks and the SAME draws. The comparison the design exists to license.

    The between-example term — this theorem is harder than that one — is common to both and cancels
    exactly. What is left is the sd of the per-chunk difference, which is what actually bounds how
    small a change can be resolved. The unpaired SE is reported beside it deliberately: it is what
    the naive design would have got, and the ratio of the two is this design's whole value.
    """
    cs = design.chunks_in(split)
    pa, pb = a.per_chunk(cs), b.per_chunk(cs)
    d = [y - x for x, y in zip(pa, pb)]
    sd, se = _spread(d)
    mean = sum(d) / len(d) if d else float("nan")
    sd_b, se_b = _spread(pb)
    return {"n_chunks": len(cs), "delta": mean, "sd_delta": sd, "se_delta": se,
            "z": mean / se if se else float("nan"),
            "se_unpaired_for_scale": se_b,
            "pairing_gain": (se_b / se) if se else float("nan")}


def trend(points: Sequence[tuple[float, float]]) -> dict[str, float]:
    """OLS slope of `y` on `x` with its SE and t. Plain arithmetic — this repo has no scipy.

    The headline question is a SLOPE, not a single difference: "is the held-out loss still falling
    at the end of the run". A slope over k checkpoints divides the noise by `sqrt(sum (x - xbar)^2)`,
    which over 16 evenly spaced epochs is 18.4 — so the trend is resolvable at draw counts where no
    single pair is.
    """
    n = len(points)
    if n < 3:
        raise HeldoutError(f"a slope needs at least 3 points, got {n}")
    xs = [float(x) for x, _ in points]
    ys = [float(y) for _, y in points]
    xb, yb = sum(xs) / n, sum(ys) / n
    sxx = sum((x - xb) ** 2 for x in xs)
    if sxx <= 0.0:
        raise HeldoutError("every point has the same x; the slope is undefined")
    slope = sum((x - xb) * (y - yb) for x, y in zip(xs, ys)) / sxx
    intercept = yb - slope * xb
    resid = [y - (intercept + slope * x) for x, y in zip(xs, ys)]
    sse = sum(r * r for r in resid)
    sigma2 = sse / (n - 2)
    se = math.sqrt(sigma2 / sxx) if sxx > 0 else float("nan")
    sst = sum((y - yb) ** 2 for y in ys)
    return {
        "n": float(n), "slope": slope, "intercept": intercept, "se": se,
        "t": slope / se if se else float("nan"),
        "r2": 1.0 - sse / sst if sst > 0 else float("nan"),
        "rel_pct_per_x": 100.0 * slope / yb if yb else float("nan"),
    }
