"""M5's measurement command, and the two things that make it evidence rather than a transcript.

`[S11]` declares three `required_measurements` and `tools/scoreboard.py` refuses `green` when one is
absent, so S11 was suite-green and un-emittable until `scmd/train/cli.py` existed (GAP-M5-003). The
gap that asked for the file called the work "transcription", and the risk in that word is the whole
subject of this suite: a command that PRINTS numbers a test once computed makes the committed report
a record of a past run, not a statement about the code. Every figure is therefore recomputed from
`scmd.train.{loop,ema}` at call time, and the tests below pin the two properties that follow.

The expensive third measurement — `resume_bitwise`, which spawns three interpreters — is exercised by
`tests/unit/test_train_loop.py` and by the command itself. Duplicating it here would put minutes into
the `unit` tier's 90-second budget to re-check a subprocess harness that already has a test.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.train.cli import (  # noqa: E402
    ACCUM_SPLIT,
    EMA_STEPS,
    accum_rel_l2,
    ema_rel_err,
    s11_measurements,
)

GATE = {"accum_rel_l2_max_fp32": 1e-5, "ema_rel_err_max": 1e-6, "resume_bitwise": True}


def test_the_accumulation_figure_is_computed_and_not_a_stored_constant():
    """Two calls at different seeds must differ, and both must clear the bound.

    A transcribed constant passes every assertion about its value and none about its provenance.
    Changing the seed is the cheapest input the figure must actually respond to.
    """
    a, b = accum_rel_l2(seed=0), accum_rel_l2(seed=1)
    assert a["rel_l2"] != b["rel_l2"], "the figure does not depend on its input — it is a constant"
    assert max(a["rel_l2"], b["rel_l2"]) <= GATE["accum_rel_l2_max_fp32"]
    assert a["split"] == list(ACCUM_SPLIT) == [10, 90], "the gate names these counts by number"


def test_the_accumulation_split_is_unequal_because_equal_counts_certify_the_bug():
    """`[S11]`'s `do_not_proceed_if` names 10 vs 90, and the reason is that `loss / accum_steps` is
    a mean of means: exact when the denominators match, off by O(1) when they do not. A 50/50
    default here would make the command green against a broken accumulator."""
    assert ACCUM_SPLIT[0] != ACCUM_SPLIT[1]


def test_the_ema_figure_reports_both_regimes():
    """One `n` would hide which regime was measured. An fp32 shadow's error GROWS with `n` — it
    decays only by `d` and plateaus near `eps/(1-d)` — so a small-`n` figure alone would have made
    fp32 look adequate, which is exactly the reading `ema.SHADOW_DTYPE = float64` exists to refuse."""
    out = ema_rel_err()
    assert sorted(int(k) for k in out["by_n"]) == sorted(EMA_STEPS)
    assert len(EMA_STEPS) >= 2 and max(EMA_STEPS) >= 20 * min(EMA_STEPS)
    assert out["worst"] == max(out["by_n"].values())
    assert out["worst"] <= GATE["ema_rel_err_max"]


def test_a_missing_measurement_produces_no_row_rather_than_a_passing_one():
    """`--skip-resume` must yield an INCOMPLETE report, never a green one.

    `scoreboard.py` computes `green` from the declared measurements being PRESENT, so a row emitted
    with a default value would turn a stage that measured nothing into a stage that passed. The
    command drops the row instead, and this is what keeps that true.
    """
    rows = s11_measurements({"host": "h", "accum": accum_rel_l2(), "ema": ema_rel_err()}, GATE)
    keys = {r["key"] for r in rows}
    assert "train.resume_bitwise" not in keys
    assert keys == {"train.accum_rel_l2", "train.ema_rel_err"}


def test_a_failing_row_is_reported_as_failing():
    """The rows carry a verdict computed against the gate, so a tightened bound turns them red —
    the command must not be able to report a pass it did not earn."""
    strict = {**GATE, "accum_rel_l2_max_fp32": 1e-30, "ema_rel_err_max": 1e-30}
    rows = s11_measurements({"host": "h", "accum": accum_rel_l2(), "ema": ema_rel_err()}, strict)
    assert all(r["verdict"] == "fail" for r in rows), [r["verdict"] for r in rows]


def test_every_row_names_the_gate_key_it_is_judged_against():
    """A row whose prose does not say what it is compared to is a number a later reader has to
    re-derive. Both rows quote their own bound's reasoning, and the resume row names its mechanism."""
    rows = s11_measurements({"host": "node1", "accum": accum_rel_l2(), "ema": ema_rel_err()}, GATE)
    by_key = {r["key"]: r for r in rows}
    assert "10 against 90" in by_key["train.accum_rel_l2"]["source"]
    assert "float64" in by_key["train.ema_rel_err"]["source"]
    assert all("[node1]" in r["source"] for r in rows), "the host must travel with the figure"
