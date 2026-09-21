"""The decision rule both [S31] and [S33] turn on, as arithmetic.

`tools/measure/pointer_mrr.py` produces one arm's number; this is the paired delta WR-121 records
as having had no instrument on the day the campaign it decides was authorised. What is unit-
testable is everything except the GPU pass: the pairing, the bootstrap's determinism, and the three
refusals — each of which exists because reporting a plausible number instead would be worse than
reporting none.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "pointer_mrr_delta", REPO / "tools" / "measure" / "pointer_mrr_delta.py")
pmd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pmd)


def _doc(run, per_decl, *, sha="abc123", host="node1", mrr=0.5):
    return {"run": run, "design_sha": sha, "host": host, "mrr": mrr, "step": 1000,
            "zero_gold_frac": 0.315, "per_decl": per_decl}


def test_the_delta_is_paired_over_the_intersection_not_over_two_means():
    """The failure this refuses: an arm that scored an easier subset looking better for it.

    Arm and control each carry a declaration the other does not, and those two are the extreme
    values. An unpaired difference of means would read +0.30; the paired delta over the two
    declarations both scored is +0.10.
    """
    arm = _doc("arm", {"A": 0.5, "B": 0.7, "OnlyArm": 1.0})
    ctl = _doc("ctl", {"A": 0.4, "B": 0.6, "OnlyCtl": 0.05})
    got = pmd.compare(arm, ctl, resamples=200)
    assert got["n_paired"] == 2
    assert got["n_arm_only"] == 1 and got["n_control_only"] == 1
    assert got["delta"] == pytest.approx(0.1, abs=1e-9)


def test_the_bootstrap_is_seeded_so_two_readings_of_one_artifact_agree():
    arm = _doc("arm", {f"d{i}": 0.5 + i * 0.001 for i in range(50)})
    ctl = _doc("ctl", {f"d{i}": 0.4 + i * 0.001 for i in range(50)})
    a = pmd.compare(arm, ctl, resamples=500)
    b = pmd.compare(arm, ctl, resamples=500)
    assert a["ci95"] == b["ci95"]
    assert a["ci95"][0] <= a["delta"] <= a["ci95"][1]


def test_a_constant_positive_delta_has_an_interval_that_excludes_zero():
    arm = _doc("arm", {f"d{i}": 0.6 for i in range(300)})
    ctl = _doc("ctl", {f"d{i}": 0.5 for i in range(300)})
    got = pmd.compare(arm, ctl, resamples=500)
    assert got["excludes_zero"] is True
    assert got["underpowered"] is False


def test_a_null_delta_does_not_claim_a_difference():
    arm = _doc("arm", {f"d{i}": 0.5 + (i % 2) * 0.2 for i in range(300)})
    ctl = _doc("ctl", {f"d{i}": 0.5 + ((i + 1) % 2) * 0.2 for i in range(300)})
    got = pmd.compare(arm, ctl, resamples=500)
    assert got["excludes_zero"] is False


def test_a_thin_pairing_is_marked_underpowered_rather_than_dropped():
    """[S31]/[S33] bar on the CI, never on n — so a small comparison is reported, and labelled."""
    arm = _doc("arm", {f"d{i}": 0.6 for i in range(10)})
    ctl = _doc("ctl", {f"d{i}": 0.5 for i in range(10)})
    got = pmd.compare(arm, ctl, resamples=200)
    assert got["underpowered"] is True
    assert got["n_paired"] == 10


def test_two_different_heldout_designs_are_refused_not_averaged():
    arm = _doc("arm", {"A": 0.6}, sha="design-one")
    ctl = _doc("ctl", {"A": 0.5}, sha="design-two")
    with pytest.raises(ValueError, match="designs differ"):
        pmd.compare(arm, ctl)


def test_a_cross_host_delta_is_refused_because_gap_m7_008_measured_the_flip_rate():
    arm = _doc("arm", {"A": 0.6}, host="jiaming-US-Desktop-Infinite-RS")
    ctl = _doc("ctl", {"A": 0.5}, host="node1")
    with pytest.raises(ValueError, match="GAP-M7-008"):
        pmd.compare(arm, ctl)


def test_an_empty_intersection_names_the_per_decl_defect_rather_than_dividing_by_zero():
    """Until 2026-08-22 `per_decl` was empty for every run — the likeliest cause of this state."""
    with pytest.raises(ValueError, match="per_decl"):
        pmd.compare(_doc("arm", {}), _doc("ctl", {}))


def test_the_bootstrap_of_nothing_is_nan_not_zero():
    lo, hi = pmd.bootstrap_ci([])
    assert lo != lo and hi != hi          # NaN: no interval, rather than a confident [0, 0]
