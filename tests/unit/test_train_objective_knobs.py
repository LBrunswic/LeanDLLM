"""P17's `[objective]` optional keys, end to end from a TOML to the objective the loop trains on.

Mirrors `test_train_k_choices.py`: inert when absent, refused when meaningless, recorded where resume
can see it, and matched between the arms of a pair.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.train.loop import TrainConfig
from scmd.train.run import (
    _OPTIONAL_DEFAULTS,
    MATCHED_FIELDS,
    OBJECTIVE_KNOBS,
    RunError,
    RunSpec,
    matched_pair_diff,
)

REPO = Path(__file__).resolve().parent.parent.parent
SHIPPED = ("configs/pilot40m.toml", "configs/ar40m.toml", "configs/main150m.toml",
           "configs/pilot40m-round.toml", "configs/pilot40m-tuned.toml",
           "configs/pilot40m-v3-round.toml", "configs/pilot40m-k16.toml",
           "configs/pilot40m-screen.toml")


def micro(*sets: str) -> RunSpec:
    return RunSpec.load(REPO / "configs/micro.toml", list(sets))


@pytest.mark.parametrize("rel", SHIPPED)
def test_every_shipped_config_resolves_to_the_shipped_objective(rel):
    spec = RunSpec.load(REPO / rel)
    assert spec.objective_knobs() == {}
    assert {k: getattr(spec, k) for k in OBJECTIVE_KNOBS} == {
        k: _OPTIONAL_DEFAULTS[k] for k in OBJECTIVE_KNOBS}


@pytest.mark.parametrize("rel", SHIPPED)
def test_no_shipped_train_config_records_an_objective(rel):
    """`resolved()` must stay byte-identical for every checkpoint written before P17."""
    tc = RunSpec.load(REPO / rel).train_config(tokens_per_example=5632, corpus_id="c")
    assert "objective" not in tc.resolved()


def test_the_matched_pairs_still_match():
    assert matched_pair_diff(RunSpec.load(REPO / "configs/pilot40m.toml"),
                             RunSpec.load(REPO / "configs/ar40m.toml")) == {}
    for k in OBJECTIVE_KNOBS:
        assert k in MATCHED_FIELDS


def test_a_set_knob_reaches_the_spec_the_train_config_and_the_pair_diff():
    base = micro()
    arm = micro("objective.pad_weight=0.1", "objective.eos_terminator=true")
    assert (arm.pad_weight, arm.eos_terminator) == (0.1, True)
    r = arm.train_config(tokens_per_example=1, corpus_id="c").resolved()
    assert r["objective"] == {"eos_terminator": True, "pad_weight": 0.1}
    diff = matched_pair_diff(base, arm)
    assert set(diff) == {"pad_weight", "eos_terminator"}
    assert base.config_hash() != arm.config_hash()


def test_a_changed_objective_is_a_config_drift_on_resume():
    from scmd.train.ckpt import config_diff

    a = TrainConfig(n_examples=1000).resolved()
    b = TrainConfig(n_examples=1000, objective=(("pad_weight", 0.1),)).resolved()
    assert config_diff(a, b), "resuming a default checkpoint under a pad weight must be refused"
    assert not config_diff(a, TrainConfig(n_examples=1000).resolved())


def test_the_objective_the_loop_builds_carries_the_knobs():
    from scmd.train.run import _objective_for

    spec = micro("objective.t_weight=cart", "objective.cart_p=0.2", "objective.pad_norm=weighted",
                 "objective.pad_weight=0.3")
    obj = _objective_for(spec)
    assert (obj.t_weight, obj.cart_p, obj.pad_norm, obj.pad_weight) == ("cart", 0.2, "weighted",
                                                                        0.3)
    assert obj.reweighted


@pytest.mark.parametrize("sets, match", [
    (("objective.pad_weight=0.0",), "pad_weight"),
    (("objective.pad_norm=mean",), "pad_norm"),
    (("objective.t_weight=linear",), "t_weight"),
    (("objective.t_weight=cart",), "cart_p"),
    (("objective.cart_p=0.2",), "cart_p"),
])
def test_meaningless_knob_values_are_refused_at_parse_time(sets, match):
    with pytest.raises(RunError, match=match):
        micro(*sets)


def test_the_ar_arm_refuses_a_diffusion_objective_knob():
    with pytest.raises(RunError, match="AR arm"):
        micro("run.arm=ar", "objective.pad_weight=0.1")
    with pytest.raises(RunError, match="AR arm"):
        micro("run.arm=ar", "objective.pad_norm=content")


def test_the_content_norm_reaches_the_objective_and_is_recorded_for_resume():
    """V6 generation 1 (A2): admitted at parse time, carried by the objective the loop builds,
    a config drift against a `base` checkpoint, and a matched-pair difference."""
    from scmd.train.ckpt import config_diff
    from scmd.train.run import _objective_for

    spec = micro("objective.pad_norm=content", "objective.pad_weight=0.1")
    obj = _objective_for(spec)
    assert (obj.pad_norm, obj.pad_weight, obj.reweighted) == ("content", 0.1, True)
    r = spec.train_config(tokens_per_example=1, corpus_id="c").resolved()
    assert r["objective"] == {"pad_norm": "content", "pad_weight": 0.1}
    assert config_diff(micro("objective.pad_weight=0.1").train_config(
        tokens_per_example=1, corpus_id="c").resolved(), r)
    assert set(matched_pair_diff(micro(), spec)) == {"pad_norm", "pad_weight"}
