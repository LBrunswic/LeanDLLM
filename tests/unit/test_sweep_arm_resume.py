"""GAP-RUNS-022: an arm interrupted mid-training must finish at EXACTLY its budget, not past it.

`tools/sweep.py --resume` skips arms already in the artifact. It did not resume an arm that was
itself interrupted: `_train` passed neither `--resume` nor an adjusted budget, so the trainer
restarted at step 1 and the append-only store refused it. The arm's run id was poisoned.

WHY THE ONE-WORD FIX IS THE WRONG FIX, which is what these tests are really pinning.
`scmd/train/run.py` reads `--steps N` as "N MORE steps" and `Runner.fit` does
`target = trainer.step + N`. So `--resume` on its own would have trained a resumed arm to
`4000 + 5276`, handing it 1.76x the compute of every arm it is ranked against — a broken comparison
instead of a broken arm. Equal compute is the only reason a sweep can rank at all, so the budget
arithmetic is the property under test, not the presence of a flag.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def _sweep():
    spec = importlib.util.spec_from_file_location("_sweep_res", REPO / "tools" / "sweep.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def cmds(monkeypatch):
    """Capture the argv `_train` would run, without running anything."""
    mod = _sweep()
    seen: list[list[str]] = []
    monkeypatch.setattr(mod.subprocess, "run",
                        lambda cmd, **kw: seen.append(list(cmd)) or type("R", (), {"returncode": 0})())
    return mod, seen


def _job(steps=5276, run_id="sweep-arch-x"):
    return {"arm": "x", "run_id": run_id, "sets": {}, "config": "configs/micro.toml", "steps": steps}


def _steps_of(cmd):
    return int(cmd[cmd.index("--steps") + 1])


def test_a_fresh_arm_gets_its_whole_budget_and_no_resume_flag(cmds, monkeypatch):
    mod, seen = cmds
    monkeypatch.setattr(mod, "_steps_done", lambda r: 0)
    mod._train(_job(), extra=[])
    assert _steps_of(seen[0]) == 5276
    assert "--resume" not in seen[0], "a fresh arm has nothing to resume and must not claim to"


def test_an_interrupted_arm_is_resumed_and_asked_only_for_the_REMAINDER(cmds, monkeypatch):
    """The whole point. 4,000 done of 5,276 means 1,276 more — never 5,276 more."""
    mod, seen = cmds
    monkeypatch.setattr(mod, "_steps_done", lambda r: 4000)
    mod._train(_job(), extra=[])
    assert "--resume" in seen[0]
    assert _steps_of(seen[0]) == 1276


def test_every_partial_start_lands_on_the_same_total(cmds, monkeypatch):
    """Equal compute is the invariant, so assert it across the range rather than at one point."""
    mod, seen = cmds
    for done in (0, 1, 500, 2638, 5275):
        seen.clear()
        monkeypatch.setattr(mod, "_steps_done", lambda r, d=done: d)
        mod._train(_job(), extra=[])
        assert done + _steps_of(seen[0]) == 5276, done


def test_an_arm_already_at_budget_is_not_retrained(cmds, monkeypatch):
    mod, seen = cmds
    monkeypatch.setattr(mod, "_steps_done", lambda r: 5276)
    assert mod._train(_job(), extra=[]) == 0
    assert seen == [], "training was launched for an arm that is already finished"


def test_an_arm_past_budget_is_not_asked_for_negative_steps(cmds, monkeypatch):
    """A budget lowered between runs must not produce `--steps -N`."""
    mod, seen = cmds
    monkeypatch.setattr(mod, "_steps_done", lambda r: 9000)
    assert mod._train(_job(), extra=[]) == 0
    assert seen == []


def test_the_resume_point_comes_from_the_checkpoint_not_the_store(monkeypatch):
    """The second bug found while fixing the first. The store's max step runs AHEAD of the newest
    checkpoint by up to `ckpt.every_steps`; `--resume` restores the CHECKPOINT. Budgeting off the
    store would finish a resumed arm short — the same equal-compute violation, quieter."""
    mod = _sweep()
    src = (REPO / "tools" / "sweep.py").read_text(encoding="utf-8")
    body = src.split("def _steps_done", 1)[1].split("\ndef ", 1)[0]
    assert "latest_valid" in body, "the resume point must be read from the checkpoint directory"
    assert "step_metric" not in body, "reading the store here reintroduces the off-by-cadence bug"


def test_the_schedule_length_is_not_rescaled_by_a_resume(cmds, monkeypatch):
    """`optim.schedule_total_steps` describes the FULL budget and must not shrink to the remainder,
    or a resumed arm would anneal to its floor early and be ranked against arms that did not."""
    mod, seen = cmds
    monkeypatch.setattr(mod, "_steps_done", lambda r: 4000)
    job = _job()
    job["sets"] = {"optim.schedule_total_steps": "5276"}
    mod._train(job, extra=[])
    assert "optim.schedule_total_steps=5276" in seen[0]
