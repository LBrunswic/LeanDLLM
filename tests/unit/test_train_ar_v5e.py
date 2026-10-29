"""X-074, `configs/ar40m-v5e.toml`: the matched flat AR arm at v5e geometry, under the maintainer's
2026-10-13 ruling — NATURAL AR (`objective.ar_scoring = "natural"`, proposal-arch §1 option (b)).

* the config resolves, and against its X-066 control (`pilot40m-v5e-ctl.toml`) it differs in the
  arm, the run tier, `ar_scoring`, and the two diffusion knobs the control inherits and the AR arm must
  restore — the ruling's documented cost, asserted exactly on the resolved configs AND on
  `matched_pair_diff`;
* `_objective_for` hands it `ArObjective(scoring="natural")` and the loop's config records it;
* `ar_scoring` is the AR arm's own knob: refused on the diffusion arm and on a tree tier, an unknown
  value refused, and the diffusion knobs still refused on the AR arm (natural AR implies `<eos>`);
* its default is inert: every pre-existing AR pair still diffs {} and resolves no objective.

`unit` tier: configs resolved, no model built beyond what `RunSpec.load` does.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from scmd.common.config import resolve
from scmd.train import run as R

CONFIGS = Path(__file__).resolve().parents[2] / "configs"


def _flat(d: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(_flat(v, f"{prefix}{k}."))
        else:
            out[f"{prefix}{k}"] = v
    return out


def _spec(name: str, *sets: str, **objective: Any) -> R.RunSpec:
    """`name` resolved with `--set`s, then `objective` written into `[objective]` directly — `--set`
    is strict and refuses a key the file does not declare, which an optional key usually is not."""
    cfg = resolve(CONFIGS / f"{name}.toml", list(sets))
    cfg["objective"] = {**cfg["objective"], **objective}
    return R.RunSpec.from_resolved(cfg)


def test_the_ar_arm_differs_from_its_control_in_exactly_the_ruled_fields():
    fa = _flat(resolve(CONFIGS / "pilot40m-v5e-ctl.toml"))
    fb = _flat(resolve(CONFIGS / "ar40m-v5e.toml"))
    diff = {k: (fa.get(k), fb.get(k)) for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)}
    assert diff == {
        "run.arm": ("scmd", "ar"),
        "run.tier": ("pilot40m-v5e-ctl", "ar40m-v5e"),
        "objective.ar_scoring": (None, "natural"),
        "objective.eos_terminator": (True, False),
        "objective.pad_weight": (0.1, 1.0),
    }


def test_matched_pair_diff_reads_the_ruling_and_nothing_else():
    ctl, ar = _spec("pilot40m-v5e-ctl"), _spec("ar40m-v5e")
    assert R.matched_pair_diff(ctl, ar) == {
        "pad_weight": (0.1, 1.0),
        "eos_terminator": (True, False),
        "ar_scoring": ("all", "natural"),
    }
    assert (ctl.arm, ar.arm) == ("scmd", "ar")
    assert ar.model_tier == ctl.model_tier == "pilot_v5e"
    assert ar.pad_norm == "base" and ar.objective_knobs() == {"ar_scoring": "natural"}


def test_the_loop_trains_natural_ar_and_records_it():
    from scmd.model.objective import ArObjective

    ar = _spec("ar40m-v5e")
    obj = R._objective_for(ar)
    assert isinstance(obj, ArObjective) and obj.scoring == "natural"
    r = ar.train_config(tokens_per_example=1, corpus_id="c").resolved()
    assert r["objective"] == {"ar_scoring": "natural"}, "a resume under 'all' is a config drift"


def test_every_pre_existing_ar_config_still_trains_the_shipped_objective():
    from scmd.model.objective import ArObjective

    for name in ("ar40m", "ar40m-neg-branch"):
        spec = _spec(name)
        assert spec.ar_scoring == "all" and spec.objective_knobs() == {}
        obj = R._objective_for(spec)
        assert isinstance(obj, ArObjective) and obj.scoring == "all"
        assert "objective" not in spec.train_config(tokens_per_example=1, corpus_id="c").resolved()
    assert R.matched_pair_diff(_spec("pilot40m"), _spec("ar40m")) == {}


def test_ar_scoring_is_the_ar_arms_own_knob():
    assert "ar_scoring" in R.OBJECTIVE_KNOBS and "ar_scoring" in R.MATCHED_FIELDS
    assert R._OPTIONAL_DEFAULTS["ar_scoring"] == "all"
    with pytest.raises(R.RunError, match="ar_scoring"):
        _spec("pilot40m-v5e-ctl", ar_scoring="natural")
    with pytest.raises(R.RunError, match="must be one of"):
        _spec("ar40m-v5e", ar_scoring="mirror")
    # an explicit default on the diffusion arm is the default, and is admitted
    assert _spec("pilot40m-v5e-ctl", ar_scoring="all").objective_knobs() == {
        "pad_weight": 0.1, "eos_terminator": True}


@pytest.mark.parametrize("knob", [{"eos_terminator": True}, {"pad_weight": 0.1},
                                  {"pad_norm": "weighted"}, {"pad_norm": "content"}])
def test_natural_ar_still_refuses_the_diffusion_knobs(knob):
    """Natural AR writes `<eos>` itself, so the diffusion arm's terminator and pad knobs mean
    nothing on the AR arm and stay refused."""
    with pytest.raises(R.RunError, match="AR arm"):
        _spec("ar40m-v5e", **knob)


def test_ar_scoring_on_a_tree_tier_is_refused():
    """The TreeAr control (`pilot40m-tree-ar.toml`) trains `TreeArObjective`, which reads no flat
    knob; `check_tree` refuses `ar_scoring` there as it refuses every other one."""
    assert _spec("pilot40m-tree-ar").ar_scoring == "all"
    with pytest.raises(R.RunError, match="ar_scoring"):
        _spec("pilot40m-tree-ar", ar_scoring="natural")
