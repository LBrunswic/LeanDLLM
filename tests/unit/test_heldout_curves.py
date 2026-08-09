"""The two held-out loss curves — the first measurement in this project that bears on C2.

`tools/measure/heldout_loss.py` scored all 32 surviving checkpoints of both S17 pilot arms over the
same 24,029 held-out rows under common random numbers. The fixture beside this file is the full
per-split series; `doc/heldout-curves.md` is the reading. This file asserts the claims that document
makes, re-fitting them from the series rather than reading a stored slope — a fixture that stored
the slope would let the test and the claim share an implementation.

WHY THESE CURVES EXIST AT ALL. `eval_metric` had ZERO rows across all eight runs this project has
ever made, and `Runner.fit` has no eval branch. Every loss figure in every report before 2026-08-09
is training loss on the 168,807 rows the arms saw 100 times — a quantity that cannot distinguish
continued generalisation from memorisation, which is exactly the distinction C2 is a claim about.

THE ONE RULE THIS FILE ENFORCES ABOVE ALL OTHERS. The two arms use DIFFERENT ESTIMATORS —
`mdlm_selfnorm_tgrid_v1` is a 1/t-weighted mean over masked positions, `ar_nll_allpos_v1` an
unweighted mean over all `Ly` including the `<pad>` tail. They are different estimands. Every
assertion below is WITHIN one arm, over epochs; `test_the_two_estimators_are_never_compared_in_level`
is the guard that keeps it that way.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIXTURE = REPO / "tests" / "fixtures" / "heldout_curves.json"
DOC = json.loads(FIXTURE.read_text(encoding="utf-8"))

#: Training loss at epoch 99, per arm, from node1's `metrics.sqlite3` `step_metric.loss` averaged
#: over the epoch. Quoted rather than re-read because the store is at `$data_root` and this is a
#: `unit`-tier test.
TRAIN_LOSS_EP99 = {"scmd": 0.109827, "ar": 0.001332}

#: `muennighoff2023scaling` puts AR's useful-repetition ceiling near 4 epochs. This is the number
#: that prediction is checked against, and being ABOVE it is the prediction being conservative.
MUENNIGHOFF_AR_CEILING_EPOCHS = 4


def series(arm: str, pop: str = "union") -> list[tuple[int, float]]:
    a = DOC["arms"][arm]
    return list(zip(a["epochs"], a["series"][pop]))


def ols(pts: list[tuple[int, float]]) -> tuple[float, float, float]:
    """Slope, t-statistic, R². Plain OLS — the fits in `doc/heldout-curves.md` are this function."""
    n = len(pts)
    xb = sum(x for x, _ in pts) / n
    yb = sum(y for _, y in pts) / n
    sxx = sum((x - xb) ** 2 for x, _ in pts)
    b = sum((x - xb) * (y - yb) for x, y in pts) / sxx
    sse = sum((y - (yb + b * (x - xb))) ** 2 for x, y in pts)
    se = math.sqrt((sse / (n - 2)) / sxx)
    sst = sum((y - yb) ** 2 for _, y in pts)
    return b, b / se, 1 - sse / sst


def window(arm: str, lo: int, hi: int, pop: str = "union") -> list[tuple[int, float]]:
    return [(e, v) for e, v in series(arm, pop) if lo <= e <= hi]


# ══ the design ═══════════════════════════════════════════════════════════════════════════════════
def test_both_arms_were_scored_over_the_same_rows_under_common_random_numbers():
    """The comparison is only within-arm across epochs, so what has to hold is that ONE arm's 32
    checkpoints share a design — otherwise its own trend is confounded by the evaluation moving."""
    for arm in ("scmd", "ar"):
        a = DOC["arms"][arm]
        assert a["n_rows"] == 24029
        assert a["host"] == "node1"
        assert a["autocast"] == "bf16"
        assert len(a["epochs"]) == 32
        for pop, vals in a["series"].items():
            assert len(vals) == 32, pop
    # The two designs necessarily differ (different estimator, different M), and that is the reason
    # no level is ever compared across them.
    assert DOC["arms"]["scmd"]["design_sha"] != DOC["arms"]["ar"]["design_sha"]
    assert DOC["arms"]["scmd"]["corpus_id"] == DOC["arms"]["ar"]["corpus_id"]


def test_the_ar_arms_second_draw_was_refused_by_the_design_not_by_the_queue():
    """`ArObjective`'s loss has no `t` and is deterministic given the batch, so a second draw would
    repeat one number and inflate the reported `n`. Both arms REQUESTED 2; the AR design took 1."""
    assert DOC["arms"]["ar"]["m_requested"] == 2
    assert DOC["arms"]["ar"]["m_draws"] == 1
    assert DOC["arms"]["scmd"]["m_requested"] == 2
    assert DOC["arms"]["scmd"]["m_draws"] == 2


def test_epochs_17_to_84_do_not_exist_on_either_arm():
    """`ckpt.retain = 16` deleted them as the runs advanced. This is asserted rather than noted
    because it is what makes the SCMD arm's true minimum unobservable — GAP-RUNS-012."""
    for arm in ("scmd", "ar"):
        eps = DOC["arms"][arm]["epochs"]
        assert eps == list(range(1, 17)) + list(range(85, 101)), arm


def test_the_two_estimators_are_never_compared_in_level():
    """The guard on this whole file. If a future edit makes the two arms share an estimator this
    test fails and every within-arm framing below can be revisited — but until then, an assertion
    of the form `scmd_loss < ar_loss` is meaningless and must not appear."""
    assert DOC["arms"]["scmd"]["estimator"] == "mdlm_selfnorm_tgrid_v1"
    assert DOC["arms"]["ar"]["estimator"] == "ar_nll_allpos_v1"
    assert DOC["arms"]["scmd"]["estimator"] != DOC["arms"]["ar"]["estimator"]
    assert "must never share an axis" in DOC["note"]


# ══ the AR arm: an observed minimum at epoch 8 ═══════════════════════════════════════════════════
def test_the_ar_arm_turns_at_epoch_8_and_the_minimum_is_observed_not_extrapolated():
    """Epoch 8 is lower than both its neighbours and is the global minimum of the measured series.

    This is the load-bearing fact for R4's best-epoch obligation: it does not need the missing
    epochs 17-84, because the turn happens inside the surviving early block.
    """
    pts = series("ar")
    best_e, best_v = min(pts, key=lambda t: t[1])
    assert best_e == 8
    assert abs(best_v - 0.202621) < 5e-6
    by = dict(pts)
    assert by[7] > by[8] < by[9]
    assert best_e > MUENNIGHOFF_AR_CEILING_EPOCHS  # the prediction was conservative, not wrong


def test_every_observed_ar_transition_after_the_turn_rises():
    """23 of 23 adjacent pairs — 8 in the early block, 15 in the late one. A monotone rise over
    every pair the run left behind is not a noisy plateau being read as a trend."""
    rises = 0
    for lo, hi in ((8, 16), (85, 100)):
        w = window("ar", lo, hi)
        for (_, a), (_, b) in zip(w, w[1:]):
            assert b > a
            rises += 1
    assert rises == 23


def test_the_ar_arm_ends_at_more_than_twice_its_own_best():
    pts = dict(series("ar"))
    assert pts[100] / pts[8] - 1 > 1.08              # +108.49%
    assert pts[16] / pts[8] - 1 > 0.087              # already +8.80% by the end of the early block
    assert pts[85] / pts[8] - 1 > 0.94               # +95.0% by the time checkpoints resume


def test_the_ar_arm_memorised_and_the_two_sides_share_a_normalisation_exactly():
    """`ArObjective` scores every `Ly` position including the `<pad>` tail with denominator `Ly`
    (`scmd/model/objective.py:330`), which is exactly what `ar_nll_allpos_v1` computes. So the
    train/held-out ratio is a legitimate within-arm quantity here and needs no caveat."""
    held = dict(series("ar"))[100]
    assert held / TRAIN_LOSS_EP99["ar"] > 300        # 317x


# ══ the SCMD arm: flat, and past its optimum ═════════════════════════════════════════════════════
def test_the_scmd_late_window_slope_is_positive_and_significant_on_all_three_splits():
    """The measurement the curve was built to make. Training loss falls over these same epochs at
    t = -24.38, so the two sides move in OPPOSITE directions with both significant."""
    for pop in ("union", "file", "temporal", "novel_premises"):
        b, t, r2 = ols(window("scmd", 85, 100, pop))
        assert b > 0, pop
        assert t > 10.0, (pop, t)
        assert r2 > 0.88, (pop, r2)
    b, t, _ = ols(window("scmd", 85, 100))
    assert abs(b - 1.2447e-04) < 1e-7
    assert abs(t - 12.86) < 0.05


def test_the_scmd_arm_is_past_its_optimum_but_only_just():
    """+0.71% off its own best. The claim `doc/heldout-curves.md` refuses to make is that the
    minimum is AT epoch 88 — 88 beats 85 by 5.4e-05, which is inside anything one would call
    resolution. What is safe is the sign of the slope over the whole block."""
    pts = dict(series("scmd"))
    best = min(v for _, v in series("scmd"))
    assert 0.005 < pts[100] / best - 1 < 0.010
    assert abs(pts[85] - min(pts[e] for e in range(85, 101))) < 1e-4


def test_the_scmd_minimum_lies_inside_the_hole_that_retain_16_destroyed():
    """14.2% of the total descent happened between epochs 16 and 85 with no witness, and the curve
    is already flat when checkpoints resume. No amount of re-analysis recovers it."""
    pts = dict(series("scmd"))
    total = pts[1] - min(pts.values())
    in_hole = pts[16] - pts[85]
    assert 0.13 < in_hole / total < 0.15
    early_b, early_t, _ = ols(window("scmd", 1, 16))
    assert early_b < 0 and early_t < -4          # still falling hard when the witnesses stop
    late_b, _, _ = ols(window("scmd", 85, 100))
    assert late_b > 0                            # and rising when they resume


# ══ C2, and what it does to R4 ═══════════════════════════════════════════════════════════════════
def test_the_degradation_rates_differ_by_more_than_ten_times():
    """C2 as a number. Both slopes are over the SAME epochs (85-100) and each is a within-arm rate,
    so their RATIO is meaningful even though their levels are not comparable."""
    scmd_b, _, _ = ols(window("scmd", 85, 100))
    ar_b, _, _ = ols(window("ar", 85, 100))
    assert ar_b / scmd_b > 10.0                  # 14.7x
    assert scmd_b > 0 and ar_b > 0               # both past their optimum; only the rate differs


def test_the_best_epoch_obligation_in_the_plan_has_fired():
    """`plan/P8-gate/objective.md` pre-registered this before either arm ran. The contingency it
    anticipated is now measured, at the far end of what it anticipated — so the text has to still
    be there, or the obligation is being quietly dropped."""
    text = (REPO / "plan" / "P8-gate" / "objective.md").read_text(encoding="utf-8")
    assert "best-epoch checkpoint is reported beside its epoch-100 one" in text
    assert "handicapped baseline without saying so" in text
    ar = dict(series("ar"))
    best_e = min(series("ar"), key=lambda t: t[1])[0]
    assert ar[100] / ar[best_e] > 2.0            # what "handicapped" turned out to mean: 2.08x
