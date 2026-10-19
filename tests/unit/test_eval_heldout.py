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

from scmd.common.schemas import V6_SLICES
from scmd.eval.heldout import (UNION, Chunk, EvalDesign, HeldoutError, Scored, aggregate,
                               heldout_design, paired, stratified_limits, t_midpoints, trend)

SPLITS = ("file", "temporal", "novel_premises")


def _v6_assignment(n: int) -> tuple[list[str], dict[str, dict[str, str]]]:
    """n rows, row `i` in slice `V6_SLICES[i % 5]`, held out there iff `i % 8` is 5 or 6 — the
    `test_train_v5e.build_view(v6_slices=True)` rule, so the two fixtures agree."""
    decls = [str(1000 + i) for i in range(n)]
    a = {}
    for i, d in enumerate(decls):
        own = V6_SLICES[i % 5]
        a[d] = {s: ("test" if (s == own and i % 8 in (5, 6)) else "train") for s in V6_SLICES}
    return decls, a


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


# ══ corpus v6 (WP-C): five slices, a stratified limit, and the sha that tells them apart ═════════
def test_a_pre_v6_design_keeps_its_v1_sha_and_a_v6_design_is_v2():
    """THE PIN. These three shas were computed at b6b8779, before `limit_per_split` and the v=2
    payload existed: a v5e-style design (two splits, keyed by const id), the same with a uniform
    `limit`, and a corpus_v2-style three-split design. Every committed curve's identity is one of
    these shapes, so none may move. A design that holds out a v6 slice is v=2 by construction."""
    decls = [str(1000 + i) for i in range(48)]
    a = {str(1000 + i): {"file": "test" if i % 8 == 5 else "train",
                         "novel_premises": "test" if i % 12 == 7 else "train"} for i in range(48)}
    d = heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                       shard="v5e_test", corpus_id="vid", splits=("file", "novel_premises"))
    assert d.sha_version == 1
    assert d.design_sha == "b2de5c0c4068c49d1efda3a4090e28b1aebd8ac7701355893c2f18227121e502"
    d2 = heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                        limit=5, limit_seed=3, splits=("file", "novel_premises"))
    assert d2.rows == (13, 19, 21, 37, 43) and d2.limit_per_split == ()
    assert d2.design_sha == "a27b7c30169373f310b7d4047a0b7d07e39c37021d1b19b388dd2bf1a9760d80"
    assert _design().design_sha == "429a72e40f8ab7cc30fc9fddc1d3baa19c6fc1d81699fb0c6dc2d01f99e83dcb"
    assert "limit_per_split" not in __import__("json").dumps(d.as_dict()) or \
        d.as_dict()["limit_per_split"] == {}
    # a design over the v6 slices is v=2, and the slice names are in its payload
    decls6, a6 = _v6_assignment(48)
    d6 = heldout_design(decls6, a6, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                        splits=V6_SLICES)
    assert d6.sha_version == 2 and d6.as_dict()["sha_version"] == 2
    assert d6.splits == V6_SLICES and len(d6.rows) == 12
    fewer = heldout_design(decls6, a6, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                           splits=V6_SLICES[:4])
    assert fewer.design_sha != d6.design_sha


def test_a_five_slice_design_has_one_population_per_slice_each_an_exact_sum_over_whole_chunks():
    decls, a = _v6_assignment(48)
    d = heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                       splits=V6_SLICES)
    assert set(d.populations) == {UNION, *V6_SLICES}
    assert all(d.populations[s] >= 2 for s in V6_SLICES)
    assert sum(d.populations[s] for s in V6_SLICES) == d.populations[UNION]   # disjoint slices
    for s in V6_SLICES:
        rows_via_chunks = {r for i in d.chunks_in(s) for r in d.chunks[i].rows}
        assert rows_via_chunks == set(d.population(s))
        assert all(d.chunks[i].splits == (s,) for i in d.chunks_in(s))


def test_a_stratified_limit_leaves_no_slice_empty_and_refuses_what_it_cannot_fill():
    """`[curriculum] advance = "heldout"` reads ONE slice's loss; a limit that left it empty would
    be a trigger that never fires. Stratified: largest remainder, at least one per slice."""
    assert stratified_limits(10, {"a": 100, "b": 1, "c": 5}) == {"a": 8, "b": 1, "c": 1}
    assert stratified_limits(7, {"a": 3, "b": 3, "c": 3}) == {"a": 3, "b": 2, "c": 2}
    assert stratified_limits(0, {"a": 3, "b": 2}) == {"a": 3, "b": 2}       # 0 = everything
    assert stratified_limits(99, {"a": 3, "b": 2}) == {"a": 3, "b": 2}      # a cap, not a promise
    assert stratified_limits(2, {"a": 1000, "b": 1}) == {"a": 1, "b": 1}
    with pytest.raises(HeldoutError, match="NO test-side rows"):
        stratified_limits(5, {"a": 3, "b": 0})
    with pytest.raises(HeldoutError, match="at least 1"):
        stratified_limits(2, {"a": 3, "b": 3, "c": 3})
    decls, a = _v6_assignment(48)
    d = heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                       splits=V6_SLICES, limit=6, limit_seed=1, stratified=True)
    assert d.populations[UNION] == 6 and all(d.populations[s] >= 1 for s in V6_SLICES)
    assert dict(d.limit_per_split) == {s: d.populations[s] for s in V6_SLICES}
    assert d.sha_version == 2
    # the uniform draw of the same limit is a different design and need not cover every slice
    u = heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                       splits=V6_SLICES, limit=6, limit_seed=1)
    assert u.design_sha != d.design_sha and u.limit_per_split == ()
    assert d == heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                               splits=V6_SLICES, limit=6, limit_seed=1, stratified=True)
    # an empty slice is refused AT DESIGN TIME, naming the slice
    for k, v in a.items():
        v["std"] = "train"
    with pytest.raises(HeldoutError, match=r"\['std'\] have NO test-side rows"):
        heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                       splits=V6_SLICES, limit=6, stratified=True)
    with pytest.raises(HeldoutError, match="at least 1"):
        heldout_design(*_v6_assignment(48), arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                       splits=V6_SLICES, limit=3, stratified=True)


def test_limit_per_split_is_an_explicit_quota_that_enters_the_sha():
    decls, a = _v6_assignment(48)
    d = heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                       splits=V6_SLICES, limit_per_split={"mathlib": 1, "init": 1})
    assert d.populations["mathlib"] == 1 and d.populations["init"] == 1
    assert d.populations["p2m"] == 3 and d.populations["std"] == 2        # unnamed: all rows
    assert dict(d.limit_per_split) == {"mathlib": 1, "p2m": 3, "ns_euler": 2, "init": 1, "std": 2}
    other = heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                           splits=V6_SLICES, limit_per_split={"mathlib": 2, "init": 1})
    assert other.design_sha != d.design_sha
    with pytest.raises(HeldoutError, match="does not hold out"):
        heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                       splits=V6_SLICES, limit_per_split={"file": 1})
    with pytest.raises(HeldoutError, match=r"\[1, pool\]"):
        heldout_design(decls, a, arm="scmd", m=2, epoch=0, run_seed=0, micro_batch=4,
                       splits=V6_SLICES, limit_per_split={"mathlib": 99})


def test_per_population_class_losses_are_exact_sums_over_whole_chunks():
    """`inloop._sum_over` + `_class_rows`: the slice's content loss is Σ m / Σ w over exactly the
    chunks `chunks_in(slice)` names — never a mean of chunk means, never a share of the union."""
    from scmd.eval.inloop import _class_rows, _sum_over

    decls, a = _v6_assignment(48)
    d = heldout_design(decls, a, arm="scmd", m=1, epoch=0, run_seed=0, micro_batch=2,
                       splits=V6_SLICES)
    assert len(d.chunks) > len(V6_SLICES)          # at least one slice spans two chunks
    cls_by_chunk, ptr_by_chunk = [], []
    for ci, ch in enumerate(d.chunks):
        w = 10.0 + ci
        val = {s: 0.1 * (k + 1) for k, s in enumerate(V6_SLICES)}[ch.splits[0]] + 0.001 * ci
        cls_by_chunk.append({"content_m": val * w, "content_w": w, "tail_m": 0.0, "tail_w": 0.0,
                             "contentonly_m": 2 * val * w, "contentonly_w": w})
        ptr_by_chunk.append({"n": 4.0, "top1": 1.0 * (ci % 2), "slot_top1": 2.0, "isgold": 3.0})
    for s in V6_SLICES:
        cs = d.chunks_in(s)
        rows = _class_rows(*_sum_over(cls_by_chunk, ptr_by_chunk, cs))
        num = sum(cls_by_chunk[c]["content_m"] for c in cs)
        den = sum(cls_by_chunk[c]["content_w"] for c in cs)
        assert rows["heldout_content_loss"] == pytest.approx(num / den, rel=1e-12)
        assert rows["heldout_contentonly_loss"] == pytest.approx(2 * num / den, rel=1e-12)
        assert rows["heldout_tail_loss"] is None and rows["heldout_eos_loss"] is None
        assert rows["heldout_ptr_top1_t1"] == pytest.approx(
            sum(cls_by_chunk and ptr_by_chunk[c]["top1"] for c in cs) / (4.0 * len(cs)))
        if len(cs) > 1:
            assert rows["heldout_content_loss"] != pytest.approx(
                sum(cls_by_chunk[c]["content_m"] / cls_by_chunk[c]["content_w"] for c in cs) / len(cs),
                rel=1e-9)
    union = _class_rows(*_sum_over(cls_by_chunk, ptr_by_chunk, d.chunks_in(UNION)))
    per = [_class_rows(*_sum_over(cls_by_chunk, ptr_by_chunk, d.chunks_in(s)))["heldout_content_loss"]
           for s in V6_SLICES]
    assert min(per) < union["heldout_content_loss"] < max(per)
