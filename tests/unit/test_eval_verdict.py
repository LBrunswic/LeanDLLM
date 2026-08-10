"""R4's verdict arithmetic — the six `gate.*` rows, and the refusals that keep them honest.

WHY THIS FILE IS THE POINT OF THE WHOLE COMMIT. WR-79 filed a BLOCKER because `[S17]`'s six
`required_measurements` had no producer, and the absence was held by prose in three documents and by
no test. A producer with no test would be the same defect one layer along: the rows would exist, the
suite would stay green whatever they computed, and the first time anyone checked would be the day
the gate decided the project.

THE REFUSALS ARE TESTED HARDER THAN THE HAPPY PATH, deliberately. Every one of them is a way the
gate could return a plausible number that means something other than what it says — an unpaired
McNemar, a name-keyed join over duplicate decls, a ratio against a zero headline, a verdict written
from absent rows. A wrong number here is more expensive than a crash, because a crash gets fixed.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from scmd.eval import verdict as V

REPO = Path(__file__).resolve().parent.parent.parent
PILOT = json.loads(
    (REPO / "tests" / "fixtures" / "r4_pilot_arm_comparison.json").read_text(encoding="utf-8"))


def _payload(flags: list[bool], pass1: float | None = None, decls: list[str] | None = None):
    names = decls or [f"T{i}" for i in range(len(flags))]
    return {"pass_at_1": (sum(flags) / len(flags)) if pass1 is None else pass1,
            "per_target": [[n, 4, (1 if f else 0)] for n, f in zip(names, flags)]}


# ── the estimator, against the number the committed pilot fixture already carries ────────────────

def test_mcnemar_reproduces_the_committed_pilot_p_value():
    """The pilot's b = 6, c = 17 -> 0.034690. This module and that fixture must not drift."""
    assert abs(V.mcnemar_exact(6, 17) - 0.034690) < 1e-5


def test_mcnemar_is_one_when_there_is_no_discordance_and_symmetric_in_its_arguments():
    assert V.mcnemar_exact(0, 0) == 1.0
    for b, c in ((3, 9), (1, 20), (17, 6)):
        assert V.mcnemar_exact(b, c) == V.mcnemar_exact(c, b)
    assert V.mcnemar_exact(0, 12) < V.mcnemar_exact(4, 12) < V.mcnemar_exact(11, 12)


def test_mcnemar_never_exceeds_one_at_a_balanced_split():
    """The doubled one-tailed sum can exceed 1 without the clamp; b = c is where it happens."""
    for n in range(1, 30):
        assert V.mcnemar_exact(n, n) <= 1.0


# ── the pairing, which is where a silent wrong answer would come from ────────────────────────────

def test_a_paired_test_over_different_target_sets_is_refused():
    a, b = _payload([True, False], decls=["x", "y"]), _payload([True, False], decls=["p", "q"])
    with pytest.raises(V.GateError, match="different targets"):
        V.paired_indicators(a, b)


def test_a_paired_test_over_differently_ordered_targets_is_refused():
    """Position is the join key, so a re-ordered payload must not silently pair off-by-one."""
    a = _payload([True, False, True], decls=["x", "y", "z"])
    b = _payload([True, False, True], decls=["y", "x", "z"])
    with pytest.raises(V.GateError, match="different order|different targets"):
        V.paired_indicators(a, b)


def test_a_paired_test_over_different_target_counts_is_refused():
    with pytest.raises(V.GateError, match="pairs BY TARGET"):
        V.paired_indicators(_payload([True] * 5), _payload([True] * 4))


def test_duplicate_decl_names_stay_two_targets_rather_than_merging():
    """corpus_v2 has 9 duplicate decl names. A name-keyed join would merge them into one pair and
    fabricate an agreement; `per_target` is a LIST for exactly this reason."""
    a = _payload([True, False], decls=["dup", "dup"])
    b = _payload([False, False], decls=["dup", "dup"])
    xs, ys, names = V.paired_indicators(a, b)
    assert len(xs) == len(ys) == 2, "the duplicate name collapsed into one target"
    assert names == ["dup", "dup"]
    row = V.mcnemar_p(a, b)
    assert row["b_scmd_only"] == 1 and row["c_ar_only"] == 0


def test_a_payload_without_per_target_counts_cannot_be_paired():
    with pytest.raises(V.GateError, match="per_target"):
        V.paired_indicators({"pass_at_1": 0.1}, {"pass_at_1": 0.2})


# ── the six rows ─────────────────────────────────────────────────────────────────────────────────

def test_the_headline_gap_sign_is_scmd_favourable_positive():
    """`pass1_gap_pp_min = 2.0` reads as 'SCMD beats AR by 2 pp', so the sign must not invert."""
    scmd, ar = _payload([True] * 3 + [False] * 7), _payload([True] * 1 + [False] * 9)
    row = V.pass1_gap_pp(scmd, ar)
    assert row["value"] > 0 and row["sign"] == "SCMD ahead"
    flipped = V.pass1_gap_pp(ar, scmd)
    assert flipped["value"] == -row["value"] and flipped["sign"] == "AR ahead"


def test_the_discordant_counts_are_the_two_off_diagonal_cells_and_nothing_else():
    scmd = _payload([True, True, False, False])
    ar = _payload([True, False, True, False])
    row = V.pass1_gap_pp(scmd, ar)
    assert (row["b_scmd_only"], row["c_ar_only"]) == (1, 1)
    assert row["discordant_frac"] == 0.5


def test_deps_removed_reports_the_ratio_and_the_absolute_because_the_gate_needs_both():
    row = V.deps_removed_ratio({"pass_at_1": 0.10}, {"pass_at_1": 0.015})
    assert abs(row["value"] - 0.15) < 1e-9
    assert abs(row["abs_pp"] - 1.5) < 1e-9


def test_a_zero_headline_makes_r1_undefined_rather_than_zero():
    """A ratio of 0/0 reported as 0.0 would PASS condition 1 while the splits were broken."""
    with pytest.raises(V.GateError, match="undefined"):
        V.deps_removed_ratio({"pass_at_1": 0.0}, {"pass_at_1": 0.0})
    with pytest.raises(V.GateError, match="undefined"):
        V.opaque_rel_drop({"pass_at_1": 0.0}, {"pass_at_1": 0.0})


def test_the_opaque_drop_is_relative_and_a_gain_is_negative():
    assert abs(V.opaque_rel_drop({"pass_at_1": 0.2}, {"pass_at_1": 0.15})["value"] - 0.25) < 1e-9
    assert V.opaque_rel_drop({"pass_at_1": 0.2}, {"pass_at_1": 0.25})["value"] < 0


def test_shuffle_reports_the_complement_and_names_the_differing_declarations():
    row = V.shuffle_identical_frac({"n_targets": 1000, "n_identical": 994,
                                    "differing_decls": ["a", "b"]})
    assert row["value"] == 0.994 and row["n_differing"] == 6
    assert row["differing_decls"] == ["a", "b"]


# ── the MDE, which is what makes a non-significant p readable ────────────────────────────────────

def test_the_mde_falls_as_the_target_count_rises_and_is_none_when_too_few_pairs():
    at200 = V.mde_pp(6, 17, 200, alpha=0.01, power=0.80)
    at1000 = V.mde_pp(6, 17, 1000, alpha=0.01, power=0.80)
    assert at200 > at1000 > 0
    assert abs(at200 / at1000 - 5.0) < 1e-6, "the MDE scales as 1/n_targets"
    assert V.mde_pp(1, 2, 200, alpha=0.01, power=0.80) is None


def test_the_pilot_could_not_have_detected_the_effect_its_own_gate_requires():
    """The finding this row exists to surface: at 200 targets and the realised discordance the MDE
    is 8.19 pp against a `pass1_gap_pp_min` of 2.0. `n_theorems_min = 1000` is why R4 is bigger."""
    assert V.mde_pp(6, 17, 200, alpha=0.01, power=0.80) > 2.0
    assert V.mde_pp(6, 17, 1000, alpha=0.01, power=0.80) < 2.0


# ── the verdict ──────────────────────────────────────────────────────────────────────────────────

TH = {"deps_removed_ratio_max": 0.20, "deps_removed_abs_pp_max": 5.0, "mcnemar_p_max": 0.01,
      "pass1_gap_pp_min": 2.0, "novel_premises_gap_pp_min": 0.0,
      "shuffle_identical_frac_min": 0.995, "opaque_rel_drop_max": 0.25}


def _rows(**over):
    base = {"gate.deps_removed_ratio": {"value": 0.10, "abs_pp": 1.0},
            "gate.mcnemar_p": {"value": 0.001},
            "gate.pass1_gap_pp": {"value": 3.0},
            "gate.novel_premises_gap_pp": {"value": 0.5},
            "gate.shuffle_identical_frac": {"value": 1.0},
            "gate.opaque_rel_drop": {"value": 0.10}}
    base.update(over)
    return base


def test_all_four_conditions_met_is_a_pass():
    v = V.verdict(_rows(), TH)
    assert v["verdict"] == "pass"
    assert all(c["pass"] for c in v["conditions"].values())


def test_a_missing_row_is_undecided_and_not_a_fail():
    """`undecided` and `inconclusive` are different facts — the metric store's own docstring says
    so, and WR-79's whole subject is rows that were never computed."""
    rows = _rows()
    del rows["gate.mcnemar_p"]
    v = V.verdict(rows, TH)
    assert v["verdict"] == "undecided"
    assert "gate.mcnemar_p" in v["why"]


def test_condition_one_failing_short_circuits_the_reading_but_still_reports_the_rest():
    """R1's action is 'stop; fix splits'. The other rows are computed over a corpus whose held-out
    side is not held out, so they are REPORTED and they do not carry a reading."""
    v = V.verdict(_rows(**{"gate.deps_removed_ratio": {"value": 0.9, "abs_pp": 9.0}}), TH)
    assert v["verdict"] == "fail"
    assert "condition 1" in v["why"] and "splits" in v["why"]
    assert v["conditions"]["2_headline"]["pass"] is True, "the others are still reported"


def test_the_headline_needs_both_the_p_value_and_the_gap():
    assert V.verdict(_rows(**{"gate.mcnemar_p": {"value": 0.05}}), TH)["verdict"] == "fail"
    assert V.verdict(_rows(**{"gate.pass1_gap_pp": {"value": 1.0}}), TH)["verdict"] == "fail"


def test_the_novel_premises_bound_is_not_worse_rather_than_beat_by_two():
    """0.0 there against 2.0 on the headline — a gap of exactly zero passes condition 3."""
    assert V.verdict(_rows(**{"gate.novel_premises_gap_pp": {"value": 0.0}}), TH)["verdict"] == \
        "pass"
    assert V.verdict(_rows(**{"gate.novel_premises_gap_pp": {"value": -0.1}}), TH)["verdict"] == \
        "fail"


def test_the_verdict_carries_the_weaker_test_disclosure_the_clause_requires():
    """`[S17].do_not_proceed_if`: a PASS is against the weaker of the two available tests, and the
    report must say so rather than let a green badge overstate it."""
    v = V.verdict(_rows(), TH)
    text = v["read_this_against"]
    assert "weaker" in text.lower() and "du2026a3" in text


def test_the_six_required_rows_are_exactly_the_ones_gates_toml_names():
    gates = (REPO / "config" / "gates.toml").read_text(encoding="utf-8")
    for row in V.REQUIRED_ROWS:
        assert f'"{row}"' in gates, f"{row} is not in [S17].required_measurements"
    assert len(V.REQUIRED_ROWS) == 6


def test_the_pilot_fixtures_own_counts_flow_through_this_module_unchanged():
    """An end-to-end check against a committed measurement rather than a synthetic one."""
    pt = PILOT["per_target"]
    scmd = {"pass_at_1": PILOT["arms"]["scmd"]["pass_at_1"],
            "per_target": [[k, 4, v["scmd_ok"]] for k, v in pt.items()]}
    ar = {"pass_at_1": PILOT["arms"]["ar"]["pass_at_1"],
          "per_target": [[k, 4, v["ar_ok"]] for k, v in pt.items()]}
    row = V.mcnemar_p(scmd, ar)
    assert (row["b_scmd_only"], row["c_ar_only"]) == (6, 17)
    assert abs(row["value"] - 0.034690) < 1e-5
    gap = V.pass1_gap_pp(scmd, ar)
    assert abs(gap["value"] - (0.10750 - 0.18125) * 100) < 1e-6
    assert gap["sign"] == "AR ahead"
