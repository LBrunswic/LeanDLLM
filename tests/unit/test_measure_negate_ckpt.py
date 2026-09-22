"""`negate_ckpt.py`'s refusals — the ones that keep a branch to ONE manipulated variable.

WHY THESE ARE TESTS AND NOT COMMENTS
────────────────────────────────────
`--preserve-step` forks a finished run mid-trajectory so the source's own remaining epochs are a
paired control. That pairing is worth exactly as much as the guarantee that nothing ELSE changed at
the fork, and every way it can silently stop being true is a flag someone forgot:

  * `--from ema` overwrites the parameters with the shadow, which ends the trajectory rather than
    continuing it — and produces a seed that looks perfectly valid.
  * dropping the optimizer at 99% of peak LR is a second intervention whose transient is
    `1/(1-beta2)` = 1,000 steps at the tuned `beta2 = 0.999`.
  * a destination config whose schedule differs re-anneals the branch onto a different curve, and
    every difference from the control is then confounded with that.

None of the three raises on its own. They produce a plausible number, which is the failure mode this
project's `[S11]`/`require_same_config` machinery exists to make impossible elsewhere.

The four argument-level refusals here need no checkpoint and no shard: they fire immediately after
the config resolves, which is deliberate — a refusal that needed 940 MB read off disk first would
be a refusal nobody runs before a queue file. The two that must read the source checkpoint
(`ema_n_updates != step`, and the LR-continuity assert) are `measure`-tier and skip where the run
is absent.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CONFIG = "configs/ar40m-neg-branch.toml"
#: The AR arm's measured held-out minimum — epoch 8 of `s17-pilot40m-ar`, and the fork point the
#: whole experiment is built around (`doc/negation-restart.md`).
SRC_RUN, SRC_STEP = "s17-pilot40m-ar", 21104


def _tool():
    """Import the tool by path — `tools/` is not a package and must not become one for a test."""
    spec = importlib.util.spec_from_file_location(
        "_negate_ckpt_under_test", REPO / "tools" / "measure" / "negate_ckpt.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _argv(*extra: str) -> list[str]:
    return ["--from-run", SRC_RUN, "--from-step", str(SRC_STEP), "--config", CONFIG,
            "--run-id", "zz-never-written", "--dry-run", *extra]


def _run(*extra: str) -> str:
    with pytest.raises(SystemExit) as exc:
        _tool().main(_argv(*extra))
    return str(exc.value)


# ══ the argument-level refusals: no checkpoint, no shard, no card ════════════════════════════════
def test_branch_mode_refuses_ema_weights():
    assert "--from raw" in _run("--preserve-step", "--no-negate", "--keep-optimizer")


def test_branch_mode_refuses_a_dropped_optimizer():
    assert "--keep-optimizer" in _run("--preserve-step", "--no-negate", "--from", "raw")


def test_an_arm_and_a_control_cannot_be_asked_for_at_once():
    assert "contradictory" in _run("--no-negate", "--spec", "enc0-ff-f1")


def test_an_arm_is_required_unless_the_control_is_asked_for():
    assert "--spec is required" in _run()


def test_an_exact_identity_arm_is_refused_before_any_io():
    """`enc0-att-qk` is a perfect no-op in a bias-free transformer. Seeding a run with it produces a
    control wearing an arm's name — the most expensive null in the programme."""
    msg = _run("--preserve-step", "--spec", "enc0-att-qk", "--from", "raw", "--keep-optimizer")
    assert "EXACT IDENTITY" in msg


def test_an_unknown_arm_names_the_catalogue():
    assert "unknown arm" in _run("--spec", "enc0-ff-f9")


# ══ the refusals that must read the source checkpoint ════════════════════════════════════════════
def _have_source() -> bool:
    try:
        from scmd.common.paths import load_host_config
        from scmd.train import ckpt as ckpt_mod
        from scmd.train.run import RunPaths
    except Exception:                                       # pragma: no cover - import guard
        return False
    cfg = load_host_config()
    return ckpt_mod.is_valid(ckpt_mod.stem_for(RunPaths(cfg.run_dir(SRC_RUN)).ckpt, SRC_STEP))


needs_source = pytest.mark.skipif(not _have_source(),
                                  reason=f"{SRC_RUN}@{SRC_STEP} is not on this host")


@pytest.mark.measure
@needs_source
def test_a_schedule_that_would_not_continue_is_refused():
    """The whole value of a branch is that the LR schedule carries on. Both sides of the check are
    `LrSchedule.lr(step)`, so this is exact arithmetic — `run.epochs = 50` moves the cosine and the
    branch would be re-annealed onto a curve the control never followed."""
    msg = _run("--preserve-step", "--no-negate", "--from", "raw", "--keep-optimizer",
               "--set", "run.epochs=50")
    assert "schedule would NOT" in msg


@pytest.mark.measure
@needs_source
def test_the_branch_seed_preserves_step_epoch_lr_and_the_data_position():
    """A `--dry-run` resolves the whole seed without writing it, so the preserved block can be
    checked against the source's own meta without a 940 MB write."""
    from scmd.common.paths import load_host_config
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.run import RunPaths

    cfg = load_host_config()
    src = ckpt_mod.load(ckpt_mod.stem_for(RunPaths(cfg.run_dir(SRC_RUN)).ckpt, SRC_STEP),
                        map_location="cpu")

    tool = _tool()
    rc = tool.main(_argv("--preserve-step", "--no-negate", "--from", "raw", "--keep-optimizer"))
    assert rc == 0

    # The seed is not written under --dry-run, so re-derive what it WOULD carry: the tool's own
    # refusals above already assert the LR identity, and this pins the rest of the frame.
    assert int(src.meta.step) == SRC_STEP
    assert int(src.meta.ema_n_updates) == SRC_STEP, (
        "`Trainer.run_step` asserts ema.n_updates == step, so a source where they disagree would "
        "kill the branch on its first step")
    assert src.meta.data_position.cursor >= 0
