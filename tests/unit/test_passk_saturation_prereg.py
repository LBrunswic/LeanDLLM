"""A prediction, written down before the run that tests it — and the arithmetic behind it.

WHY PREDICT AT ALL, RATHER THAN JUST RUNNING IT. The pass@256 run costs ~3.4 h of node1's GPU and
answers one question: where does each arm's ever-solved count stop rising. That question already has
an estimate in the pass@64 data, and an estimate written down beforehand is worth far more than the
same estimate reconstructed afterwards — it converts the run from a measurement into a TEST of a
model of the sampler. If the measurement lands inside the interval, the binomial-with-heterogeneity
picture of "some targets are reachable and most are not" holds. If it lands outside, that picture is
wrong, and knowing which way is a bigger finding than the saturation point itself.

THE ESTIMATOR IS CHAO1, AND ITS ASSUMPTION IS THE THING UNDER TEST. Chao1 estimates asymptotic
richness from the singletons and doubletons: a population with many targets solved exactly once has
mass still unseen, one with none is exhausted. It assumes draws are independent given the target.
That assumption is exactly what the BASELINE arm tests — baseline is predicted already saturated
(Chao1 38.7 against 38 observed), so it has a known answer, and an arm with a known answer is a
control on the instrument rather than a second result.

WHY THE INTERVALS ARE NARROW. The per-target success distribution is strongly bimodal: for C1, 29 of
50 solved targets succeed on MORE than half of 64 draws and only 6 are singletons. Mass sits at
p ~ 1 and p ~ 0, so quadrupling the draws reaches only targets with per-draw success between 1/256
and 1/64 — which is precisely what f1 and f2 measure.

THIS FILE PINS THE PREDICTION, NOT THE RESULT. `tests/unit/test_passk256.py` will read the two
against each other, and its failure branch is written before the result is looked at.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIX = json.loads(
    (REPO / "tests" / "fixtures" / "scmd_passk_saturation_prereg.json").read_text(encoding="utf-8"))
PASSK64 = json.loads(
    (REPO / "tests" / "fixtures" / "scmd_passk64.json").read_text(encoding="utf-8"))
GATES = (REPO / "config" / "gates.toml").read_text(encoding="utf-8")


def _chao1(s_obs: int, f1: int, f2: int) -> float:
    return s_obs + (f1 * f1) / (2 * f2)


def _chao1_bc(s_obs: int, f1: int, f2: int) -> float:
    return s_obs + f1 * (f1 - 1) / (2 * (f2 + 1))


def test_the_estimator_is_re_derivable_from_the_histogram_it_ships_with():
    """A prediction whose arithmetic cannot be checked is an assertion.

    The histogram is committed alongside the point estimate precisely so that a later reader can
    recompute Chao1 without the verdict shards, which live on node1 and are not in git.
    """
    for name, row in FIX["variants"].items():
        hist = {int(k): v for k, v in row["success_histogram"].items()}
        assert sum(hist.values()) == row["S_obs"], f"{name}: histogram does not sum to S_obs"
        assert hist.get(1, 0) == row["f1"] and hist.get(2, 0) == row["f2"]
        assert 0 not in hist, f"{name}: unsolved targets must not appear in the solved histogram"
        # the fixture rounds to 4 dp, so the tolerance is the rounding and not a fudge factor
        if row["f2"]:
            assert abs(_chao1(row["S_obs"], row["f1"], row["f2"]) - row["chao1"]) < 1e-4
        assert abs(_chao1_bc(row["S_obs"], row["f1"], row["f2"])
                   - row["chao1_bias_corrected"]) < 1e-4


def test_the_histogram_agrees_with_the_committed_pass_at_64_solved_counts():
    """The two fixtures must describe the same run, or one of them is about something else."""
    for name, row in FIX["variants"].items():
        assert row["S_obs"] == PASSK64["pass_at_k"][name]["solved"], f"{name}: S_obs disagrees"
        assert row["n_draws"] == PASSK64["draws"]
        assert row["n_targets"] == PASSK64["n_targets"]


def test_every_predicted_interval_contains_its_own_point_estimate_and_starts_at_the_observed():
    """A saturation interval below the count already observed would be arithmetically impossible."""
    for name, pred in FIX["prediction"].items():
        lo, hi = pred["ever_solved_at_n256_in"]
        assert lo <= hi
        assert lo >= FIX["variants"][name]["S_obs"], (
            f"{name}: predicts fewer targets at 256 draws than were solved at 64")
        if "point_estimate" in pred:
            assert lo <= pred["point_estimate"] <= hi


def test_the_control_arm_is_named_as_one_and_carries_a_falsification_clause():
    """Baseline earns its 1.7 h by having a KNOWN answer. Without the clause it is a spare arm."""
    base = FIX["prediction"]["baseline"]
    assert "CONTROL" in base["role"].upper()
    assert "WITHDRAWN" in base["falsifies_if_outside"].upper(), (
        "the control must say what it invalidates, or a miss becomes a caveat instead of a stop")
    # and its interval must be tight, or it controls nothing
    lo, hi = base["ever_solved_at_n256_in"]
    assert hi - lo <= 3, "a control arm with a wide interval cannot fail"


def test_both_directions_of_a_miss_are_given_a_reading_in_advance():
    """Deciding afterwards what a surprising number MEANS is the same move WR-20 refuses."""
    c1 = FIX["prediction"]["C1_quota_over_eligible"]
    assert c1["reading_if_50_or_51"]
    assert c1["reading_if_above_59"]


def test_the_prediction_precedes_the_artifact_it_predicts():
    """It may not be written after the thing it forecasts exists — the whole point of the file.

    AMENDED 2026-08-10, WHEN THE RESULT LANDED. This read `assert not (REPO /
    FIX["predicts"]).exists()`, which is the strongest available check right up until the run
    finishes and then becomes a check that the work was never done. The successor is the ordering
    the absence was standing in for: the prediction's `declared_at` must precede the stamp the run
    was armed under. That stamp is `--measured-at`, taken from
    `plan/queue/2026-08-09-node1-p256.toml`'s own `created_at` and therefore fixed before the first
    slice drew anything — so it bounds the result from below, which is the direction that matters.

    The amendment WEAKENS the test and says so rather than pretending otherwise: a non-existent file
    cannot be a postdiction, and two timestamps in two files can both be written by the same hand.
    What still holds it up is that `scmd_passk_saturation_prereg.json` was committed at `10194eb`,
    before any 256-draw candidate existed, and git is the record that check defers to.
    """
    assert FIX["predicts"] == "tests/fixtures/scmd_passk256.json"
    result = REPO / FIX["predicts"]
    if not result.exists():
        return                                  # the pre-result state: nothing to order against
    measured_at = json.loads(result.read_text(encoding="utf-8"))["measured_at"]
    assert FIX["declared_at"] < measured_at, (
        f"the prediction is stamped {FIX['declared_at']} and the run it predicts is stamped "
        f"{measured_at}; a prediction declared after its own run was armed is a postdiction")


def test_this_prediction_keys_no_gate():
    for name in FIX["variants"]:
        if name != "baseline":
            assert name not in GATES
    assert "NOT A GATED MEASUREMENT" in FIX["_doc"]
