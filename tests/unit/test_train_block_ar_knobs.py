"""X-071's `[objective] p_block / block_len / block_unit` reach the objective, and only the diffusion arm.

`unit` tier: configs resolved, no model built, no `$data_root`.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from scmd.train import run as R

CONFIGS = Path(__file__).resolve().parents[2] / "configs"


def _spec(*sets: str) -> R.RunSpec:
    return R.RunSpec.load(CONFIGS / "micro.toml", list(sets))


def test_the_knobs_default_to_off_and_leave_the_objective_fingerprint_empty():
    spec = _spec()
    assert (spec.p_block, spec.block_len, spec.block_unit) == (0.0, 32, "fixed")
    assert spec.objective_knobs() == {}


def test_a_block_arm_reaches_the_objective_and_the_resume_fingerprint():
    pytest.importorskip("torch")
    spec = _spec("objective.p_block=0.25", "objective.block_len=16")
    obj = R._objective_for(spec)
    assert (obj.p_block, obj.block_len, obj.block_unit) == (0.25, 16, "fixed")
    assert spec.objective_knobs() == {"p_block": 0.25, "block_len": 16}
    tc = spec.train_config(tokens_per_example=100, corpus_id="c")
    assert ("p_block", 0.25) in tc.objective


def test_a_block_arm_and_its_control_differ_in_exactly_the_knob():
    diff = R.matched_pair_diff(_spec(), _spec("objective.p_block=0.25"))
    assert diff == {"p_block": (0.0, 0.25)}


@pytest.mark.parametrize("sets,match", [
    (("objective.p_block=1.5",), "p_block"),
    (("objective.block_len=16",), "does nothing"),
    (("objective.block_unit=\"tactic\"",), "does nothing"),
    (("objective.p_block=0.3", "objective.block_unit=\"word\""), "block_unit"),
    (("objective.p_block=0.3", "objective.block_len=0"), "block_len"),
    (("objective.p_block=0.3", "objective.t_weight=\"cart\"", "objective.cart_p=0.1"), "cart"),
])
def test_what_the_run_refuses(sets, match):
    with pytest.raises(R.RunError, match=match):
        _spec(*sets)


def test_the_ar_arm_refuses_a_block_knob():
    with pytest.raises(R.RunError, match="AR arm"):
        _spec("run.arm=\"ar\"", "objective.p_block=0.25")
