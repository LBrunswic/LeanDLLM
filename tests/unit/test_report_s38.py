"""`[S38]`'s emitter, fed a synthetic campaign — because the real one is 500k verdict rows on node1.

The four things worth asserting are the four the stanza rests on: that the complement split is the
ambient battery's own reach and nothing else, that the paired test pairs at the TARGET (the only
honest pairing when two arms see different BASE sets), that a validity bound FAILS when it should
rather than passing on an empty campaign, and that a quantity the campaign did not produce yields
no row at all — which is what makes `tools/scoreboard.py` say INCOMPLETE and name the key instead
of a stage going green with a measurement missing.
"""
from __future__ import annotations

import pytest

from scmd.report.s38 import complement_of, paired_ever_solved, s38_measurements

GATE = {"ablation_arms": 3, "dose_arms": 4, "verdict_conflicts_max": 0, "draws_min": 33}


def _arm(solved: set[str], names: list[str], n_draws: int = 40) -> dict[str, list[bool]]:
    """One draw in `n_draws` verifies for a solved target, none for the rest."""
    return {d: [i == 0 and d in solved for i in range(n_draws)] for d in names}


def _campaign(names: list[str], reachable: list[str], **over):
    comp = complement_of(names, reachable)
    detail = {
        "reachable": reachable, "complement": comp, "conflicts": {"a": 0},
        "populations": {"heldout600": {"population_sha": "324b6804645fed23"}},
        "ablation": {
            "headline": {"h600": _arm(set(comp[:4]), names)},
            "gold_only": {"h600": _arm(set(comp[:9]), names)},
            "deps_removed": {"h600": _arm(set(), names)},
        },
        "dose": {"pilot": {k: _arm(set(comp[:3]), names) for k in (8, 16, 32, 64)}, "main": {}},
    }
    detail.update(over)
    return detail


NAMES = [f"T{i:03d}" for i in range(60)]
REACH = NAMES[:10]


def _keyed(rows):
    return {r["key"]: r for r in rows}


def test_the_complement_is_the_ambient_reach_removed_and_nothing_else():
    comp = complement_of(NAMES, REACH)
    assert len(comp) == 50
    assert not set(comp) & set(REACH)
    # order preserved: the complement is a filtered population, not a re-draw
    assert comp == [n for n in NAMES if n not in set(REACH)]


def test_a_name_the_battery_reaches_that_is_not_in_the_population_changes_nothing():
    """The ambient pass and the population draw are separate artifacts; an extra name in one of
    them must not silently shrink the other."""
    assert complement_of(NAMES, REACH + ["NOT_IN_POPULATION"]) == complement_of(NAMES, REACH)


def test_the_paired_test_pairs_at_the_target_and_reports_both_discordant_cells():
    arm = _arm({"a", "b", "c"}, ["a", "b", "c", "d"])
    ctl = _arm({"a", "d"}, ["a", "b", "c", "d"])
    got = paired_ever_solved(arm, ctl, ["a", "b", "c", "d"])
    assert got["n_paired"] == 4
    assert got["b_arm_only"] == 2      # b, c
    assert got["c_control_only"] == 1  # d
    assert 0.0 < got["p_exact"] <= 1.0


def test_the_paired_test_scores_only_targets_BOTH_arms_drew():
    arm = _arm({"a"}, ["a", "b"])
    ctl = _arm({"a"}, ["a"])
    assert paired_ever_solved(arm, ctl, ["a", "b"])["n_paired"] == 1


def test_a_complete_campaign_emits_every_gated_row_passing():
    rows = _keyed(s38_measurements(_campaign(NAMES, REACH), GATE))
    for key in ("eval.s38_ablation_arms_complete", "eval.s38b_dose_arms_complete",
                "eval.s38_verdict_conflicts", "eval.s38_draws_min"):
        assert rows[key]["verdict"] == "pass", key
    assert rows["eval.ambient_floor_heldout600"]["measured"] == pytest.approx(10 / 60, abs=1e-6)
    assert rows["eval.pass32_heldout600_complement_gold_only"]["measured"] > \
        rows["eval.pass32_heldout600_complement_headline"]["measured"]
    assert rows["eval.pass32_heldout600_complement_delta_deps_removed"]["measured"] < 0


def test_every_science_row_declares_itself_retrospective_in_its_own_source_string():
    """The stanza postdates the runs. A reader who sees only the rendered report must still see it,
    which is why the word is in the row rather than only in the stanza's prose."""
    for r in s38_measurements(_campaign(NAMES, REACH), GATE):
        if r["tol"] == "report-only" and r["key"] != "eval.ambient_floor_heldout600":
            assert "RETROSPECTIVE" in r["source"], r["key"]


def test_a_missing_arm_FAILS_the_count_rather_than_emitting_a_delta_against_nothing():
    d = _campaign(NAMES, REACH)
    del d["ablation"]["deps_removed"]
    rows = _keyed(s38_measurements(d, GATE))
    assert rows["eval.s38_ablation_arms_complete"]["verdict"] == "fail"
    assert "eval.pass32_heldout600_complement_deps_removed" not in rows
    assert "eval.pass32_heldout600_complement_delta_deps_removed" not in rows
    # and the arms that DID run are still scored: a missing arm is not a reason to report nothing
    assert "eval.pass32_heldout600_complement_delta_gold_only" in rows


def test_a_short_campaign_FAILS_the_draw_floor_rather_than_scoring_fewer_targets_quietly():
    """`pass_at_k` refuses n <= k, so at 32 draws every target is dropped and the mean would be
    over a population nobody chose — the row must say so."""
    d = _campaign(NAMES, REACH)
    d["ablation"]["headline"]["h600"] = _arm(set(), NAMES, n_draws=32)
    rows = _keyed(s38_measurements(d, GATE))
    assert rows["eval.s38_draws_min"]["verdict"] == "fail"
    assert rows["eval.s38_draws_min"]["measured"] == 32


def test_a_verdict_conflict_FAILS_rather_than_being_averaged_away():
    d = _campaign(NAMES, REACH, conflicts={"headline-h600": 1, "gold_only-h600": 0})
    rows = _keyed(s38_measurements(d, GATE))
    assert rows["eval.s38_verdict_conflicts"]["verdict"] == "fail"
    assert rows["eval.s38_verdict_conflicts"]["measured"] == 1


def test_an_empty_campaign_does_not_pass_by_vacuity():
    rows = _keyed(s38_measurements({"ablation": {}, "dose": {"pilot": {}}, "conflicts": {},
                                    "complement": [], "reachable": [], "populations": {}}, GATE))
    assert rows["eval.s38_ablation_arms_complete"]["verdict"] == "fail"
    assert rows["eval.s38b_dose_arms_complete"]["verdict"] == "fail"
    # and no draw-floor row at all, rather than a row claiming a floor it never measured
    assert "eval.s38_draws_min" not in rows
