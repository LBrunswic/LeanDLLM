"""The pass@256 result, read against the prediction committed before it.

THE FAILURE BRANCH WAS WRITTEN FIRST. `tests/unit/test_passk_saturation_prereg.py` pinned two
intervals and a falsification clause on 2026-08-09 at 18:35Z, before the run that tests them was
armed. Both arms landed OUTSIDE. This file checks that the consequence the clause names was actually
taken — the C1 saturation reading WITHDRAWN, not restated with a caveat and not quietly re-derived
from the new draws to give it a second chance.

WHY THERE IS A SEPARATE DIAGNOSIS AND WHY IT DOES NOT UN-FIRE THE CLAUSE. The clause attributes a
miss to Chao1's independence assumption; the shards say something else. Recomputed from the p256
run's OWN first 64 draws the estimator returns 45.25 for baseline against a measured 45, while the
p64 run it was really computed from returns 38.67 — the two runs disagree on f1 (2 against 5) and
Chao1 squares f1. So the miss is explained by the draw stream, measured independently in
`tests/fixtures/sampler_draw_identity.json`. A better diagnosis is not an exemption: the clause
conditioned on the NUMBER landing outside the interval, and it did.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
RES = json.loads((REPO / "tests" / "fixtures" / "scmd_passk256.json").read_text(encoding="utf-8"))
PRE = json.loads(
    (REPO / "tests" / "fixtures" / "scmd_passk_saturation_prereg.json").read_text(encoding="utf-8"))
P64 = json.loads((REPO / "tests" / "fixtures" / "scmd_passk64.json").read_text(encoding="utf-8"))
GATES = (REPO / "config" / "gates.toml").read_text(encoding="utf-8")


def _chao1(s_obs: int, f1: int, f2: int) -> float:
    return s_obs + (f1 * f1) / (2 * f2)


def _chao1_bc(s_obs: int, f1: int, f2: int) -> float:
    return s_obs + f1 * (f1 - 1) / (2 * (f2 + 1))


def test_every_chao1_in_the_result_is_re_derivable_from_its_own_histogram():
    """The same rule the prediction had to satisfy, applied to the thing that tested it."""
    for name, row in RES["saturation"].items():
        for label, st in list(row["at_prefix"].items()) + [("full", row["at_full"])]:
            hist = {int(k): v for k, v in st["success_histogram"].items()}
            assert sum(hist.values()) == st["ever_solved"], f"{name}@{label}: histogram vs S_obs"
            assert hist.get(1, 0) == st["f1"] and hist.get(2, 0) == st["f2"]
            assert 0 not in hist, f"{name}@{label}: an unsolved target in the solved histogram"
            if st["f2"]:
                assert abs(_chao1(st["ever_solved"], st["f1"], st["f2"]) - st["chao1"]) < 1e-3
            else:
                assert st["chao1"] is None, "the classic form divides by zero at f2 = 0"
            assert abs(_chao1_bc(st["ever_solved"], st["f1"], st["f2"])
                       - st["chao1_bias_corrected"]) < 1e-3


def test_the_growth_curve_is_monotone_and_ends_at_the_reported_count():
    """Ever-solved cannot fall as draws are added; if it does, the prefix filter is wrong."""
    for name, row in RES["saturation"].items():
        pts = sorted(((int(k), v) for k, v in row["ever_solved_by_prefix"].items()))
        vals = [v for _, v in pts]
        assert vals == sorted(vals), f"{name}: ever-solved falls with more draws"
        assert vals[-1] == row["at_full"]["ever_solved"]
        assert vals[-1] == RES["pass_at_k"][name]["solved"], (
            f"{name}: the saturation count and score_passk's `solved` are the same quantity and "
            "must agree, or the two tools are reading different shards")


def test_both_arms_landed_outside_their_pre_registered_intervals():
    for name, cmp_ in RES["prereg_comparison"].items():
        lo, hi = cmp_["predicted_interval"]
        assert [lo, hi] == PRE["prediction"][name]["ever_solved_at_n256_in"], (
            f"{name}: the result fixture restates an interval the prediction does not carry")
        m = cmp_["measured_ever_solved_at_n256"]
        assert cmp_["inside"] is (lo <= m <= hi)
        assert cmp_["inside"] is False, (
            f"{name}: this test encodes the outcome that happened; if a re-measurement now lands "
            "inside, that is a new result and needs its own record rather than a green tick here")
        assert cmp_["miss_direction"] == "above"


def test_the_control_clause_fired_and_the_withdrawal_was_taken():
    """Baseline is the instrument control. Outside its interval, C1's reading is WITHDRAWN."""
    base = RES["prereg_comparison"]["baseline"]
    assert base["inside"] is False
    assert RES["clause"]["fired"] is True
    assert RES["clause"]["text"] == PRE["prediction"]["baseline"]["falsifies_if_outside"]
    assert "WITHDRAWN" in RES["clause"]["consequence"].upper()
    # and the withdrawal must not be undone by the diagnosis sitting beside it
    assert "does not un-fire" in RES["clause"]["but_the_named_mechanism_is_not_what_the_shards_show"]


def test_the_diagnosis_is_backed_by_the_two_f1_values_it_rests_on():
    """'The estimator was fine, the draw stream differed' is an arithmetic claim. Check it."""
    for name, cmp_ in RES["prereg_comparison"].items():
        f1_p64, f2_p64 = cmp_["f1_f2_in_the_p64_run"]
        assert [f1_p64, f2_p64] == [PRE["variants"][name]["f1"], PRE["variants"][name]["f2"]]
        assert abs(_chao1(PRE["variants"][name]["S_obs"], f1_p64, f2_p64)
                   - cmp_["prereg_chao1_from_the_p64_run"]) < 1e-3
        own = RES["saturation"][name]["at_prefix"]["64"]
        assert [own["f1"], own["f2"]] == cmp_["f1_f2_in_this_run_first_64"]
        assert cmp_["chao1_from_this_run_own_first_64"] == own["chao1"]
    # the claim only reads for baseline, and the fixture must not overstate it for C1
    assert abs(RES["prereg_comparison"]["baseline"]["chao1_from_this_run_own_first_64"]
               - RES["prereg_comparison"]["baseline"]["measured_ever_solved_at_n256"]) < 0.5
    assert (RES["prereg_comparison"]["C1_quota_over_eligible"]["measured_ever_solved_at_n256"]
            > RES["prereg_comparison"]["C1_quota_over_eligible"]["chao1_from_this_run_own_first_64"])


def test_the_prefix_instability_of_chao1_is_recorded_rather_than_the_one_hit_quoted():
    """45.25 at prefix 64 is a hit and 65.25 at prefix 128 is not. Both must be on the page."""
    base = RES["saturation"]["baseline"]["at_prefix"]
    assert set(base) >= {"64", "128", "256"}, "the unstable prefix must not be omitted"
    assert base["128"]["chao1"] > 60, (
        "if this stops being an overestimate the disclosure below is no longer honest")
    # the prose must quote all three, not just the one that flatters the diagnosis
    prose = RES["clause"]["and_chao1_is_unstable_on_this_data"]
    for p in ("64", "128", "256"):
        assert str(base[p]["chao1"]) in prose, (
            f"the prefix-{p} Chao1 ({base[p]['chao1']}) is not in the disclosure that claims to "
            "report the instability")


def test_the_two_runs_disagree_at_64_draws_and_the_fixture_says_so():
    """The p256 run's own first 64 draws are not the committed p64 run's. That is the mechanism."""
    for name, row in RES["growth_at_64_against_the_committed_p64_run"].items():
        assert row["committed_p64_run"] == P64["pass_at_k"][name]["solved"]
        assert row["this_run_first_64"] != row["committed_p64_run"], (
            f"{name}: if these agree, the draw-stream explanation of the miss is withdrawn")


def test_baseline_has_saturated_and_c1_has_not():
    """The one thing the run did settle, and the one it did not."""
    base = RES["saturation"]["baseline"]["ever_solved_by_prefix"]
    assert base["128"] == base["192"] == base["256"], "baseline is flat over the last 128 draws"
    assert RES["saturation"]["baseline"]["at_full"]["f1"] <= 1
    c1 = RES["saturation"]["C1_quota_over_eligible"]["ever_solved_by_prefix"]
    assert c1["128"] < c1["192"] < c1["256"], "C1 is still rising at 256"


def test_the_headline_is_read_against_the_ambient_floor_and_not_against_zero():
    """GAP-M7-007. A count of targets solved means nothing beside a floor nobody quotes."""
    floor = RES["ambient_floor_same_targets"]
    assert floor == P64["ambient_floor_same_targets"], "one floor, one definition, one number"
    assert floor["n_targets"] == RES["n_targets"]


def test_this_result_keys_no_gate():
    for name in RES["pass_at_k"]:
        if name != "baseline":
            assert name not in GATES
    assert "NOT A GATED MEASUREMENT" in RES["_doc"]
