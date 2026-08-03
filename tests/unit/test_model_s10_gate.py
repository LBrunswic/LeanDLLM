"""`[S10]`'s measurement pass, and the properties that make its rows evidence.

The same rule `tests/unit/test_train_cli.py` states for M5's command: a pass that PRINTS numbers a
test once produced turns the committed report into a record of a past pytest run. Every figure in
`scmd/model/s10_gate.py` is recomputed from `scmd.model.{objective,noise,sample,repair}` at call
time, and the tests below pin the three things that could quietly stop being true.

The expensive figures — the 1e5-sample Monte Carlo and the 400-step overfit — are exercised by
`test_model_objective.py` and `test_model_sample.py` and by the command itself. Re-running them here
would put minutes into the `unit` tier's 90-second budget to re-check arithmetic that already has a
test.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.model.s10_gate import (  # noqa: E402
    repair_locality,
    s10_measurements,
    tactic_atomic,
)

GATE = {"nelbo_rel_err_max": 0.02, "tactic_atomic_frac": 1.0,
        "overfit_loss_max": 0.05, "repair_locality_exact": 1.0, "repair_rounds_max": 4}


def test_tactic_atomicity_reports_the_WORST_draw_and_not_the_mean():
    """A partial mask is a per-draw event, so a mean would let one violating draw hide under eleven
    clean ones. §6 quotes `leang2026pythagoras`: a whole tactic is masked in full or kept intact."""
    out = tactic_atomic(draws=4)
    assert out["worst"] == min(out["per_draw"])
    assert len(out["per_draw"]) == out["draws"] == 4
    assert out["worst"] >= GATE["tactic_atomic_frac"]


def test_the_repair_probe_uses_a_stub_that_disagrees_outside_the_hole():
    """The locality figure is only meaningful against a model that WANTS to change resolved
    positions. A stub agreeing with the surviving proof would satisfy "all else bitwise unchanged"
    without carry-over doing anything, and a real `Scmd` at random init would make a pass luck."""
    out = repair_locality()
    assert out["locality_exact"] >= GATE["repair_locality_exact"]
    assert out["max_rounds"] <= GATE["repair_rounds_max"]
    assert out["n_rounds"] > 0, (
        "a locality fraction over zero rounds is 1.0 having re-masked nothing — the probe must "
        "hand the loop a candidate that actually needs repairing")


def test_a_missing_measurement_produces_no_row_rather_than_a_passing_one():
    """`scoreboard.py` computes `green` from the declared measurements being PRESENT, so a row
    emitted with a default would turn a stage that measured nothing into a stage that passed."""
    rows = s10_measurements({"host": "h", "tactic": tactic_atomic(draws=2)}, GATE)
    assert {r["key"] for r in rows} == {"noise.tactic_atomic_frac"}


def test_a_failing_row_is_reported_as_failing():
    """A tightened bound must turn the row red — the pass must not be able to report a verdict it
    did not earn."""
    rows = s10_measurements({"host": "h", "tactic": tactic_atomic(draws=2),
                             "repair": repair_locality()},
                            {**GATE, "tactic_atomic_frac": 1.1, "repair_locality_exact": 1.1})
    assert all(r["verdict"] == "fail" for r in rows), [(r["key"], r["verdict"]) for r in rows]


def test_every_row_carries_the_host_and_names_its_own_reasoning():
    rows = s10_measurements({"host": "node1", "tactic": tactic_atomic(draws=2),
                             "repair": repair_locality()}, GATE)
    assert all("[node1]" in r["source"] for r in rows), "the host must travel with the figure"
    by_key = {r["key"]: r["source"] for r in rows}
    assert "leang2026pythagoras" in by_key["noise.tactic_atomic_frac"], "the source of the rule"
    assert "injected" in by_key["repair.locality_exact"], (
        "the row must say the verifier is injected — that is what makes `scmd.model` never "
        "importing `scmd.lean` a checkable property of the measurement and not just of the module")
