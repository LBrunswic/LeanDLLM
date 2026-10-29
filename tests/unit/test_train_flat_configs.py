"""Path B's configs (workload §4): the shared flat control X-066 and the arms read against it.

Each arm INCLUDES `pilot40m-v5e-ctl.toml` and differs from it in its own knob and its run tier
alone — checked on the RESOLVED configs, not on `matched_pair_diff`, because `objective.p_tac` is not
a `MATCHED_FIELDS` member (a pre-existing gap this file names rather than hides). The control
differs from [S43f]'s `none` in `run.tier` and `run.init_seed_from_run` alone.

`unit` tier: configs resolved, the ladder rungs built at a narrow width only.
"""
from __future__ import annotations

from dataclasses import replace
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


def _diff(a: str, b: str) -> dict[str, tuple[Any, Any]]:
    fa, fb = _flat(resolve(CONFIGS / f"{a}.toml")), _flat(resolve(CONFIGS / f"{b}.toml"))
    return {k: (fa.get(k), fb.get(k)) for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)}


def test_the_control_is_s43f_none_with_a_distinct_init_per_seed():
    assert _diff("pilot40m-v5e-none", "pilot40m-v5e-ctl") == {
        "run.tier": ("pilot40m-v5e-none", "pilot40m-v5e-ctl"),
        "run.init_seed_from_run": (None, True)}
    spec = R.RunSpec.load(CONFIGS / "pilot40m-v5e-ctl.toml", ["seed=2"])
    assert spec.init_seed_from_run and spec.seed == 2 and spec.model_tier == "pilot_v5e"
    assert (spec.eos_terminator, spec.pad_weight) == (True, 0.1), "[S43f]'s ruled objective"


ARMS = {
    "pilot40m-v5e-tac": {"objective.p_tac": (0.0, 0.3)},
    "pilot40m-v5e-blockar": {"objective.p_block": (None, 0.5)},
    "pilot40m-v5e-e4d7": {"run.model_tier": ("pilot_v5e", "pilot_v5e_e4d7")},
    "pilot40m-v5e-e3d4": {"run.model_tier": ("pilot_v5e", "pilot_v5e_e3d4")},
    "pilot40m-v5e-e6d5": {"run.model_tier": ("pilot_v5e", "pilot_v5e_e6d5")},
}


@pytest.mark.parametrize("arm", sorted(ARMS))
def test_each_arm_is_the_control_plus_its_one_knob(arm):
    assert _diff("pilot40m-v5e-ctl", arm) == {"run.tier": ("pilot40m-v5e-ctl", arm), **ARMS[arm]}
    spec = R.RunSpec.load(CONFIGS / f"{arm}.toml")
    assert spec.tier == arm and spec.init_seed_from_run


def test_the_block_arm_reaches_the_objective_and_its_matched_diff_is_the_knob():
    pytest.importorskip("torch")
    ctl, arm = (R.RunSpec.load(CONFIGS / f"{n}.toml") for n in ("pilot40m-v5e-ctl",
                                                               "pilot40m-v5e-blockar"))
    assert R.matched_pair_diff(ctl, arm) == {"p_block": (0.0, 0.5)}
    obj = R._objective_for(arm)
    assert (obj.p_block, obj.block_len, obj.block_unit, obj.eos_terminator) == (0.5, 32, "fixed", True)


def test_the_tac_arm_reaches_the_objective():
    pytest.importorskip("torch")
    obj = R._objective_for(R.RunSpec.load(CONFIGS / "pilot40m-v5e-tac.toml"))
    assert obj.p_tac == 0.3 and obj.p_block == 0.0


def test_the_ladder_rungs_are_registered_v5e_tiers_of_the_none_arm():
    from scmd.model.scmd import PILOT_V5E, TIERS
    from scmd.train.v5e import ARM_OF_TIER

    for name, (e, d, params) in {"pilot_v5e_e4d7": (4, 7, 45_389_313),
                                 "pilot_v5e_e3d4": (3, 4, 29_649_409),
                                 "pilot_v5e_e6d5": (6, 5, 43_290_113)}.items():
        c = TIERS[name]
        assert (c.n_enc, c.n_dec) == (e, d)
        assert replace(c, n_enc=PILOT_V5E.n_enc, n_dec=PILOT_V5E.n_dec) == PILOT_V5E, \
            "a rung differs from 2+9 in its depth split alone"
        assert c.expected_params() == params, "proposal-arch §2's [d] figure"
        assert ARM_OF_TIER[name] == "none"


@pytest.mark.parametrize("name", ["pilot_v5e_e4d7", "pilot_v5e_e3d4", "pilot_v5e_e6d5"])
def test_a_ladder_rungs_depth_split_builds_to_the_count_the_formula_gives(name):
    """`expected_params()` is what the [d] figures above come from; built at a narrow width (the
    full rung takes ~40-50 s to construct on two cores) the realised count must equal it at the
    rung's own depth split, so the formula is checked at THESE layer counts."""
    pytest.importorskip("torch")
    from scmd.model.scmd import TIERS, Scmd

    c = replace(TIERS[name], d=64, h=4, r9_calibrate=False)
    assert Scmd(c).n_params() == c.expected_params()


def test_the_preflight_queue_runs_only_tiers_its_host_admits():
    """`plan/queue/2026-10-13-node1-flat-preflights.toml`: every config a job names resolves to a run
    tier the queue's host file admits, so `check_host_allows` cannot refuse a pre-flight at launch."""
    import tomllib

    q = CONFIGS.parent / "plan" / "queue" / "2026-10-13-node1-flat-preflights.toml"
    doc = tomllib.loads(q.read_text(encoding="utf-8"))
    host = CONFIGS.parent / "config" / "hosts" / f"{doc['host_id']}.toml"
    allowed = set(tomllib.loads(host.read_text(encoding="utf-8"))["gpu"]["tiers_allowed"])
    names = [a[a.index("configs/"):] for j in doc["job"] for a in j["argv"] if "configs/" in a]
    assert len(names) == len(doc["job"]) == 4
    tiers = {R.RunSpec.load(CONFIGS.parent / n).tier for n in names}
    assert tiers == {"pilot40m-v5e-e4d7", "pilot40m-v5e-e3d4", "pilot40m-v5e-e6d5", "ar40m-v5e"}
    assert tiers <= allowed, f"{host.name} does not admit {sorted(tiers - allowed)}"


@pytest.mark.parametrize("queue,tiers", [
    ("2026-10-13-ws4090-x066-tail-s2", {"pilot40m-v5e-ctl"}),
    ("2026-10-13-node1-x067-tail-s2", {"pilot40m-tree"}),
    ("2026-10-13-top-gpu1-x075-e6d5-s1", {"pilot40m-v5e-e6d5"}),
    ("2026-10-13-third-gpu0-x075-e4d7-s1", {"pilot40m-v5e-e4d7"}),
])
def test_each_post_thursday_queue_runs_only_tiers_its_host_admits(queue, tiers):
    """The windows the orchestrator gave on 2026-10-13: every config a job names resolves to a run tier
    its queue's host file admits, and the tree arms stay on 4090 hosts (the maintainer's priority)."""
    import tomllib

    q = CONFIGS.parent / "plan" / "queue" / f"{queue}.toml"
    doc = tomllib.loads(q.read_text(encoding="utf-8"))
    host = tomllib.loads((CONFIGS.parent / "config" / "hosts" / f"{doc['host_id']}.toml")
                         .read_text(encoding="utf-8"))
    names = [a[a.index("configs/"):] for j in doc["job"] for a in j["argv"] if "configs/" in a]
    got = {R.RunSpec.load(CONFIGS.parent / n).tier for n in names}
    assert got == tiers and got <= set(host["gpu"]["tiers_allowed"])
    if got & {"pilot40m-v5e-ctl", "pilot40m-tree"}:
        assert "4090" in host["gpu"]["name"]
