"""R19 (the maintainer, 2026-10-25): v6 reads move to WHOLE EPOCHS.

The scorer selects a headline checkpoint only at a whole epoch equal to the run's configured epoch
count (WP-M V12-01, the whole-epoch rule), and the S50 stop clause reads "epoch 16" (V12-07). Under
the r4 schedule (756,900-step trunk, 1x branch from 235,480 to 252,300, a checkpoint every 8,410
steps) no v6 read was a whole epoch at 8,629 steps/epoch. `epoch_schedule` is the one place the
epoch-aligned numbers are derived; the configs carry them as literals and a config test holds the
literals to this function.
"""

from __future__ import annotations

import math

import pytest

from scmd.train.ckpt import stem_for
from scmd.train.loop import EpochSchedule, LrSchedule, cooldown_recipe, epoch_schedule


def test_the_v6a_encode_view_s_schedule():
    """The encode view's 552,219 trainable rows at batch 64 (8 x 8): 8,629 steps/epoch; the v5e
    `none` 100-epoch budget (252,300 steps) is 29.24 epochs, so the 1x read is epoch 29 (250,241
    steps, -0.82%), the 3x read epoch 87, the cooldown two epochs (1/15 of 29 rounds to 2)."""
    s = epoch_schedule(552_219, 64)
    assert isinstance(s, EpochSchedule)
    assert (s.spe, s.e1, s.e3, s.c1) == (8_629, 29, 87, 2)
    assert (s.read_1x, s.read_3x, s.branch_source, s.stop16) == (250_241, 750_723, 232_983, 138_064)
    assert s.ckpt_every == 8_629 and s.decay_frac == 2 / 29
    assert s.trunk_decay_start == 81 * 8_629


def test_the_v6b_encode_view_s_schedule():
    """The v6b view's 529,986 trainable rows (design-A held-out; WP-P7) at batch 64: 529,986 =
    8,281 x 64 + 2, so 8,282 steps/epoch (the last batch holds 2 rows); 252,300 / 8,282 = 30.46, so
    the 1x read is epoch 30 (248,460 steps, -1.52% against v5e's budget), the 3x read epoch 90
    (745,380), the cooldown two epochs (1/15 of 30 is exactly 2), `decay_frac` 1/15; the trunk decays
    from epoch 84 (695,688) and the 1x branch leaves it at epoch 28 (231,896); epoch 16 = 132,512."""
    s = epoch_schedule(529_986, 64)
    assert (s.spe, s.e1, s.e3, s.c1) == (8_282, 30, 90, 2)
    assert (s.read_1x, s.read_3x, s.branch_source, s.stop16) == (248_460, 745_380, 231_896, 132_512)
    assert s.ckpt_every == 8_282 and s.decay_frac == 2 / 30
    assert s.trunk_decay_start == 84 * 8_282 == 695_688
    assert s.branch_overrides() == ["run.epochs=30", "optim.schedule_total_steps=248460"]
    assert str(s.branch_source_stem("/r/ckpt")).endswith("step_00231896")


@pytest.mark.parametrize("n", [552_219, 529_986, 540_000, 600_001, 161_472, 217_878, 201_912, 1_000_003])
def test_every_read_is_a_whole_epoch_checkpoint_and_the_schedules_round_back(n):
    s = epoch_schedule(n, 64)
    assert s.spe == math.ceil(n / 64)
    for step in (s.read_1x, s.read_3x, s.branch_source, s.stop16, s.trunk_decay_start):
        assert step % s.spe == 0 and step % s.ckpt_every == 0, step
    trunk = LrSchedule(peak=3e-4, floor=3e-5, warmup_steps=2000, total_steps=s.read_3x,
                       shape="wsd", decay_frac=s.decay_frac)
    branch = LrSchedule(peak=3e-4, floor=3e-5, warmup_steps=2000, total_steps=s.read_1x,
                        shape="wsd", decay_frac=s.decay_frac)
    assert trunk.decay_start == s.trunk_decay_start == (s.e3 - 3 * s.c1) * s.spe
    assert branch.decay_start == s.branch_source == (s.e1 - s.c1) * s.spe
    # the same branch through `cooldown_recipe`: the arm's own decay_frac IS the recipe's
    rec = cooldown_recipe(s.branch_source, s.c1 * s.spe)
    assert rec["schedule_total_steps"] == s.read_1x
    assert math.isclose(rec["decay_frac"], s.decay_frac, rel_tol=1e-15)


def test_the_1x_branch_overrides_and_its_source_stem():
    """The 1x branch is the arm's own config with `run.epochs` and `optim.schedule_total_steps`
    moved (both in `ckpt.BRANCH_ALLOWED`), so its last checkpoint records `epochs_completed ==
    run_epochs == E1`, the whole-epoch rule's headline. The source stem is `step_%08d`."""
    s = epoch_schedule(552_219, 64)
    assert s.branch_overrides() == ["run.epochs=29", "optim.schedule_total_steps=250241"]
    assert s.branch_source_stem("/r/ckpt") == stem_for("/r/ckpt", 232_983)
    assert str(s.branch_source_stem("/r/ckpt")).endswith("step_00232983")


def test_the_rule_refuses_what_it_cannot_place():
    with pytest.raises(ValueError, match="n_examples"):
        epoch_schedule(0, 64)
    with pytest.raises(ValueError, match="batch"):
        epoch_schedule(1000, 0)
    with pytest.raises(ValueError, match="cooldown"):
        # one epoch is the whole 1x budget: no stable phase is left before the cooldown
        epoch_schedule(252_300 * 64, 64)
