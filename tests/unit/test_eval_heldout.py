"""The held-out design, and the properties a comparison across checkpoints rests on.

`scmd.eval.heldout` exists because `eval_metric` has zero rows across every run this project has
made: every loss figure in the repo is training loss on data seen 100 times. What makes a held-out
number USEFUL is not that it exists but that two of them are comparable, and comparability is a
property of the DESIGN rather than of the loss. These tests are that property, asserted.

CPU only, no shard, no checkpoint — everything here is arithmetic over a hand-built design.
"""

from __future__ import annotations

import math

import pytest

from scmd.eval.heldout import (UNION, Chunk, EvalDesign, HeldoutError, Scored, aggregate,
                               heldout_design, paired, t_midpoints, trend)

SPLITS = ("file", "temporal", "novel_premises")


def _assignment(n: int) -> tuple[list[str], dict[str, dict[str, str]]]:
    """n declarations: every 5th is `file`-test, every 7th `temporal`-test, every 11th `novel`."""
    decls = [f"D{i}" for i in range(n)]
    a = {}
    for i, d in enumerate(decls):
        a[d] = {"file": "test" if i % 5 == 0 else "train",
                "temporal": "test" if i % 7 == 0 else "train",
                "novel_premises": "test" if i % 11 == 0 else "train"}
    return decls, a


def _design(**kw):
    decls, a = _assignment(200)
    return heldout_design(decls, a, arm=kw.pop("arm", "scmd"), m=kw.pop("m", 4),
                          epoch=kw.pop("epoch", 99), run_seed=kw.pop("run_seed", 0), **kw)


def _scored(design: EvalDesign, *, base: float, drift: float = 0.0) -> Scored:
    """A deterministic fake: chunk `c`, draw `j` gets a loss the tests can predict exactly."""
    s = Scored(step=1)
    s.ensure(len(design.chunks), design.m)
    for c in range(len(design.chunks)):
        for j in range(design.m):
            den = 100.0 + c
            s.add(c, j, loss_sum=(base + drift * c) * den, denom=den, n_masked=int(den))
    return s


# ══ the design is an identity, and the identity is what makes two numbers comparable ═════════════
def test_the_design_sha_is_a_pure_function_of_its_coordinates():
    """Two designs built from the same coordinates are the same measurement; one coordinate apart
    they are two measurements, and a difference between them is not a difference between models.

    This is the gold-oracle lesson applied to a loss. That draw was regenerated from a seed after an
    extractor change and produced 200 declarations sharing ZERO rows with the committed set, which
    silently voided every test keyed to names. A `design_sha` is what stops the same thing happening
    to a curve.
    """
    assert _design().design_sha == _design().design_sha
    assert _design().design_sha != _design(run_seed=1).design_sha
    assert _design().design_sha != _design(epoch=98).design_sha
    assert _design().design_sha != _design(m=8).design_sha
    # The chunking is part of the estimator, so it is part of the identity.
    assert _design(micro_batch=8).design_sha != _design(micro_batch=32).design_sha


def test_the_held_out_population_is_disjoint_from_what_the_arm_trained_on():
    """The one property the whole exercise depends on, asserted rather than assumed.

    `ShardSource` trains on the three-way train intersection, so a row that is test-side of ANY
    split was not trained on. `heldout_design` refuses the impossible case outright; this checks the
    ordinary one, over a hand-built assignment where the answer can be counted by hand.
    """
    from scmd.data.splits import split_indices

    decls, a = _assignment(200)
    d = heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0)
    train = set(split_indices(decls, a, side="train", splits=SPLITS))
    assert set(d.rows) & train == set()
    assert len(d.rows) + len(train) == len(decls)


def test_every_population_is_an_exact_sum_over_whole_chunks():
    """`Chunk`'s reason for existing. A chunk mixing two membership classes could not be attributed.

    `LossTerms` aggregates over a batch and cannot say which row contributed what, so if a chunk
    held a `file`-only row beside a `temporal`-only one, neither per-split ratio could be computed
    without a second gather. Grouping by class first makes each per-split aggregate a sum over whole
    chunks — which is what `chunks_in` returns, and what this asserts.
    """
    d = _design(micro_batch=8)
    for c in d.chunks:
        classes = {d.membership[r] for r in c.rows}
        assert len(classes) == 1, f"chunk spans {classes}"
        assert c.splits == next(iter(classes))
    # every row appears in exactly one chunk, and the chunks partition the population
    seen = [r for c in d.chunks for r in c.rows]
    assert sorted(seen) == sorted(d.rows) and len(seen) == len(set(seen))
    for s in SPLITS:
        rows_via_chunks = {r for i in d.chunks_in(s) for r in d.chunks[i].rows}
        assert rows_via_chunks == set(d.population(s))


def test_the_t_grid_is_deterministic_stratified_midpoints_inside_the_schedules_support():
    """No seed, so there is nothing to record and nothing to get wrong.

    Midpoints rather than endpoints because `t -> t_min` is where the `1/t` weight and the masking
    rate are both worst conditioned, and a grid including `t_min` would put a whole stratum's mass
    there.
    """
    from scmd.model.noise import LINEAR

    g = t_midpoints(4, t_min=0.0, t_max=1.0) if False else t_midpoints(4, t_min=0.2, t_max=0.6)
    assert g == (0.25, 0.35, 0.44999999999999996, 0.55)
    d = _design(m=10)
    assert len(d.t_grid) == 10
    assert all(LINEAR.t_min < t < LINEAR.t_max for t in d.t_grid)
    assert d.t_grid == _design(m=10).t_grid
    with pytest.raises(HeldoutError):
        t_midpoints(0, t_min=0.1, t_max=0.9)
    with pytest.raises(HeldoutError):
        t_midpoints(4, t_min=0.9, t_max=0.1)


def test_the_ar_arm_is_forced_to_one_draw_and_the_reduction_is_visible():
    """The one place this is not literally arm-agnostic, and it is an explicit branch.

    `ArObjective`'s loss has no `t` and no mask: it is deterministic given the batch. M draws would
    repeat one number M times and report `n = rows x M`, which is fabricated precision. `m_requested`
    is kept beside `m` so the reduction is on the record rather than silent.
    """
    ar = _design(arm="ar", m=8)
    assert ar.m == 1 and ar.m_requested == 8
    assert ar.estimator == "ar_nll_allpos_v1"
    assert _design(arm="scmd", m=8).estimator == "mdlm_selfnorm_tgrid_v1"
    assert ar.estimator != _design(arm="scmd").estimator
    # constructing one by hand with a multi-point grid is refused, so the branch cannot be bypassed
    with pytest.raises(HeldoutError, match="AR arm"):
        EvalDesign(rows=(0, 1), membership={0: ("file",), 1: ("file",)},
                   chunks=(Chunk(rows=(0, 1), splits=("file",)),),
                   t_grid=(0.25, 0.75), epoch=0, run_seed=0, arm="ar")


def test_a_design_that_cannot_be_trusted_is_refused_rather_than_defaulted():
    kw = dict(membership={0: ("file",)}, chunks=(Chunk(rows=(0,), splits=("file",)),),
              t_grid=(0.5,), epoch=0, run_seed=0)
    with pytest.raises(HeldoutError, match="unknown arm"):
        EvalDesign(rows=(0,), arm="mdlm", **kw)
    with pytest.raises(HeldoutError, match="no rows"):
        EvalDesign(rows=(), arm="scmd", **{**kw, "membership": {}, "chunks": ()})
    with pytest.raises(HeldoutError, match="duplicate rows"):
        EvalDesign(rows=(0, 0), arm="scmd", **kw)
    with pytest.raises(HeldoutError, match="sorted"):
        EvalDesign(rows=(1, 0), arm="scmd", **{**kw, "membership": {0: (), 1: ()}})


# ══ the aggregate is a ratio, and the pairing is what buys the resolution ════════════════════════
def test_aggregate_is_a_ratio_of_sums_not_a_mean_of_means():
    """The defect `LossTerms`' own docstring names, at the level above it.

    Chunks differ in masked-position count — the mask size is `~Ly * t` — so `mean(per-chunk means)`
    is a different number from `sum(numerators)/sum(denominators)`. The second is the loss; the
    first is a quantity nothing defines.
    """
    d = _design(m=1, micro_batch=8)
    s = _scored(d, base=0.2, drift=0.01)
    agg = aggregate(s, d, UNION)
    num = sum(sum(s.loss_sum[c]) for c in range(len(d.chunks)))
    den = sum(sum(s.denom[c]) for c in range(len(d.chunks)))
    assert agg["loss"] == pytest.approx(num / den, rel=1e-12)
    mean_of_means = sum(s.per_chunk(range(len(d.chunks)))) / len(d.chunks)
    assert agg["loss"] != pytest.approx(mean_of_means, rel=1e-9)


def test_the_split_ratios_are_computed_over_their_own_rows_only():
    """A per-split number that quietly averaged the union would be the same number three times."""
    d = _design(m=2, micro_batch=8)
    s = Scored(step=1)
    s.ensure(len(d.chunks), d.m)
    for c, ch in enumerate(d.chunks):
        val = 0.5 if "temporal" in ch.splits else 0.1
        for j in range(d.m):
            s.add(c, j, loss_sum=val * 10.0, denom=10.0, n_masked=10)
    assert aggregate(s, d, "temporal")["loss"] == pytest.approx(0.5)
    assert 0.1 < aggregate(s, d, UNION)["loss"] < 0.5
    assert aggregate(s, d, UNION)["n_rows"] == len(d.rows)
    assert aggregate(s, d, "file")["n_rows"] == len(d.population("file"))


def test_pairing_beats_the_unpaired_estimate_on_correlated_checkpoints():
    """The design's whole value, in one assertion.

    Two checkpoints differ by a small common shift plus noise. Unpaired, the between-chunk spread
    dominates and the difference is invisible; paired, it cancels exactly. `pairing_gain` is the
    ratio, and it is reported in the artifact so a reader can see how much the design bought.
    """
    d = _design(m=1, micro_batch=8)
    a = _scored(d, base=0.20, drift=0.02)           # wide spread across chunks
    b = Scored(step=2)
    b.ensure(len(d.chunks), d.m)
    for c in range(len(d.chunks)):
        for j in range(d.m):
            den = a.denom[c][j]
            b.add(c, j, loss_sum=(a.loss_sum[c][j] / den - 0.001) * den, denom=den, n_masked=1)
    p = paired(a, b, d, UNION)
    assert p["delta"] == pytest.approx(-0.001, abs=1e-9)
    assert p["sd_delta"] == pytest.approx(0.0, abs=1e-9)     # the shift is exactly common
    assert p["pairing_gain"] > 100.0


def test_trend_is_ols_with_a_standard_error_and_refuses_a_degenerate_fit():
    """The headline question is a SLOPE. Two points have no residual and no SE."""
    exact = trend([(1.0, 2.0), (2.0, 4.0), (3.0, 6.0), (4.0, 8.0)])
    assert exact["slope"] == pytest.approx(2.0)
    assert exact["r2"] == pytest.approx(1.0)
    assert exact["se"] == pytest.approx(0.0, abs=1e-12)
    noisy = trend([(1.0, 2.1), (2.0, 3.9), (3.0, 6.2), (4.0, 7.8), (5.0, 10.1)])
    assert noisy["slope"] == pytest.approx(1.99, abs=0.05)
    assert noisy["se"] > 0 and abs(noisy["t"]) > 20
    with pytest.raises(HeldoutError, match="at least 3"):
        trend([(1.0, 1.0), (2.0, 2.0)])
    with pytest.raises(HeldoutError, match="same x"):
        trend([(1.0, 1.0), (1.0, 2.0), (1.0, 3.0)])


def test_a_slope_divides_the_noise_by_more_than_a_single_pair_does():
    """Why the pass is affordable: the trend is resolvable where no single pair is.

    Over k evenly spaced points the slope's SE carries a `1/sqrt(sum (x - xbar)^2)`, which for 16
    consecutive epochs is 1/18.4. That is the arithmetic that lets a modest draw count answer "is it
    still falling" even when it cannot answer "is epoch 98 below epoch 97".
    """
    xs = list(range(16))
    sxx = sum((x - sum(xs) / len(xs)) ** 2 for x in xs)
    assert math.sqrt(sxx) == pytest.approx(18.439, abs=0.01)
