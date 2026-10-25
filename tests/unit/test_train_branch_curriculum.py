"""`Runner.branch_from` off a heldout `[curriculum]` trunk — A8's 1x read at unit size (V08-01 / X3-01).

A8 is read at its 1x cooldown endpoint: the arm's own config with `optim.schedule_total_steps` set to
the 1x budget, branched off the 3x trunk. `Trainer.branch` restored everything `resume` does except
the curriculum plan, so the branch's trigger started empty: every checkpoint it wrote recorded the
CAPS (reason "cap") for boundaries the trunk had decided, and a branch before the last cap re-decided
the next boundary from an empty stall counter — other rows than the straight run of the branch
config. The real `build_runner`, `_maybe_eval` hook, `Trigger` and checkpoint path run here; only
the evaluator's numbers are a stub (`test_train_v5e._StubEval`, a constant loss).
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

# `runbox` and `_tiers` are fixtures (the toy view, and its two test tiers), used by name.
from tests.unit.test_train_v5e import (  # noqa: E402, F401
    REPO,
    TOY_FAMILIES,
    VID,
    _StubEval,
    _tiers,
    runbox,
)


def _spec(n: int, *, schedule_total_steps: int):
    """A 30-step heldout curriculum (floors 3 / 9, caps 6 / 15, patience 2) on a WSD schedule —
    the trunk at `schedule_total_steps = 30`, its cooldown branch at 20 (decay from step 19)."""
    from scmd.common import config as config_mod
    from scmd.train import run as R

    table = {"enabled": True, "total_steps": 30, "families": TOY_FAMILIES, "advance": "heldout",
             "patience": 2, "min_delta": 0.05,
             "phases": [{"name": "init", "add": ["init"]},
                        {"name": "plus_mathlib", "add": ["mathlib"], "floor_frac": 0.1,
                         "cap_frac": 0.2},
                        {"name": "plus_flt", "add": ["flt"], "floor_frac": 0.3, "cap_frac": 0.5}]}
    cfg = config_mod.resolve(REPO / "configs" / "tiny-v5e.toml")
    cfg["run"].update(model_tier="t_v5e_core", device="cpu", epochs=3)
    cfg["data"].update({"shard": "v5e_test", "view_id": VID, "n_examples": n,
                        "split": "file,novel_premises"})
    cfg["optim"].update(micro_batch=4, accum_steps=2, warmup_steps=2, peak_lr=3e-3,
                        schedule_shape="wsd", decay_frac=1 / 15,
                        schedule_total_steps=schedule_total_steps)
    cfg["ckpt"] = {**cfg["ckpt"], "every_steps": 2, "keep_all": True, "retain": 0, "pin_first": 0}
    cfg["eval"] = {"enabled": True, "every_steps": 1, "limit": 0, "draws": 1,
                   "micro_batch": 4, "at_step_zero": False}
    cfg["curriculum"] = table
    return R.RunSpec.from_resolved(cfg)


def test_a_heldout_branch_carries_the_trunks_plan_and_continues_its_trigger(runbox):
    """The trunk decides both boundaries by trigger (5, 11). Branched at 16 (past every cap: A8's
    shape) and at 10 (inside phase 2's window, one stall counted), each branch carries the trunk's
    trigger, its step-20 checkpoint records the trunk's decisions, and its weights are the straight
    run of the branch config's, bit for bit."""
    from scmd.train import ckpt as C
    from scmd.train import metrics as M

    cfg, R, n = runbox
    trunk_spec, branch_spec = _spec(n, schedule_total_steps=30), _spec(n, schedule_total_steps=20)
    cs = trunk_spec.curriculum_spec
    assert (cs.floor_steps(), cs.cap_steps()) == ((0, 3, 9), (0, 6, 15))
    store = M.MetricStore.for_host(cfg)
    try:
        t = R.build_runner(trunk_spec, cfg, store=store, take_lease=False, supervise=False,
                           run_id="trunk")
        t.evaluator = _StubEval()
        t.fit(16)
        assert t.trainer.stream.boundaries == (5, 11), "decided by the trigger, before each cap"
        straight = R.build_runner(branch_spec, cfg, store=store, take_lease=False,
                                  supervise=False, run_id="straight")
        straight.evaluator = _StubEval()
        straight.fit(20)
        assert straight.trainer.stream.boundaries == (5, 11)
        for at, run_id in ((16, "trunk-1x"), (10, "trunk-early")):
            stem = C.stem_for(t.paths.ckpt, at)
            b = R.build_runner(branch_spec, cfg, store=store, take_lease=False, supervise=False,
                               run_id=run_id, branch_from=str(stem))
            assert b.branch_from(stem) == at
            assert b.trainer.stream.trigger.as_dict() == C.read_meta(stem).curriculum["trigger"], \
                f"the branch at {at} carries the trunk's trigger"
            b.evaluator = _StubEval()
            b.fit(20 - at)
            b.checkpoint()
            plan = C.read_meta(C.stem_for(b.paths.ckpt, 20)).curriculum
            assert plan["boundaries"] == [5, 11], (run_id, plan)
            assert [d["reason"] for d in plan["trigger"]["decided"]] == ["trigger", "trigger"]
            assert b.trainer.state_summary() == straight.trainer.state_summary()
            for x, y in zip(b.trainer.model.parameters(), straight.trainer.model.parameters(),
                            strict=True):
                assert torch.equal(x, y), run_id
    finally:
        store.close()
