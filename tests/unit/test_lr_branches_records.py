"""`lr_branches.py`'s record layer: what counts as a finished branch, and what gets re-run.

Both wrong answers here are SILENT. Trusting a half-written record drops a measurement from the
grid while the readout looks complete; re-running a finished one burns a GPU-hour. The reducer's
own tests cover the statistics — these cover the bookkeeping that decides which records exist.

Imported by path, and deliberately without `torch`: everything under test is pure stdlib, so this
runs in the `unit` tier on any host.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("lrb_run", REPO / "tools" / "measure" / "lr_branches.py")
lrb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lrb)


def test_a_finished_branch_is_complete_and_a_missing_one_is_absent(tmp_path):
    lrb._write_json(tmp_path / "m1_r0.json", {"mult": 1.0, "replica": 0, "diverged": None})
    assert lrb.branch_state(tmp_path, 1.0, 0) == "complete"
    assert lrb.branch_state(tmp_path, 1.0, 1) == "absent"


def test_branch_eval_spec_inherits_the_runs_own_micro_batch_not_the_cli_training_flag():
    """The regression this is written against: `EvalSpec(..., micro_batch=args.micro_batch)`

    built a FRESH design keyed on the CLI's training-side `--micro-batch` (16, for
    `pilot40m-tuned.toml`'s accumulation split) instead of the run's own `[eval].micro_batch`
    (32, the `EvalSpec` default). `design_sha` folds in chunking, so a branch scored this way
    could never match the run's own in-loop curve — found live on 2026-09-20 when a P17 Phase-2
    branch's `design_sha` (0b40dca2…) disagreed with `s37-tuned-pilot`'s in-loop design
    (1db264d1…) at otherwise-identical `limit`/`draws`/`epoch`/`run_seed`.

    `branch_eval_spec`'s signature has no `micro_batch` parameter at all — the regression class,
    not just this instance of it, is closed by construction. What survives is exercised here:
    every OTHER field of `spec.eval_spec` (a value this test sets far from any real config's, so a
    silent fallback to a default would fail loudly) passes through untouched, and only `enabled`,
    `every_steps`, `limit`, `draws` move.
    """
    from scmd.train.evalspec import EvalSpec

    class FakeSpec:
        eval_spec = EvalSpec(enabled=False, every_steps=999, limit=1, draws=1,
                             limit_seed=7777, micro_batch=32, at_step_zero=False)

    got = lrb.branch_eval_spec(FakeSpec(), limit=2048, draws=2)
    assert got.enabled is True
    assert got.every_steps == 1
    assert got.limit == 2048
    assert got.draws == 2
    # the fields a branch pass must NOT move, because moving them is exactly last time's bug
    assert got.micro_batch == 32
    assert got.limit_seed == 7777
    assert got.at_step_zero is False
    assert "micro_batch" not in lrb.branch_eval_spec.__code__.co_varnames[
        :lrb.branch_eval_spec.__code__.co_argcount]


def test_a_diverged_branch_is_its_own_state_not_complete_and_not_absent(tmp_path):
    """It must not be re-run by default (divergence is deterministic in the seed, so the re-run
    reproduces it and costs the same GPU time twice) and must not read as a clean branch either."""
    lrb._write_json(tmp_path / "m30_r0.json",
                    {"mult": 30.0, "replica": 0,
                     "diverged": {"at_attempt": 118, "reason": "6 consecutive non-finite steps"}})
    assert lrb.branch_state(tmp_path, 30.0, 0) == "diverged"


def test_a_truncated_record_counts_absent_rather_than_finished(tmp_path):
    """The failure this replaced: skip-if-present keyed on `is_file()`, so a write interrupted by a
    reboot left a fragment that every later run treated as a finished branch, forever."""
    (tmp_path / "m1_r0.json").write_text('{"mult": 1.0, "points": {"100": ', encoding="utf-8")
    assert lrb.branch_state(tmp_path, 1.0, 0) == "absent"


def test_the_writer_leaves_no_partial_file_under_its_own_name(tmp_path):
    """`_write_json` stages to a temp path and renames, so a reader never sees half a record."""
    payload = {"mult": 1.0, "points": {str(n): {"heldout_loss": 0.25} for n in (100, 300, 1000)}}
    lrb._write_json(tmp_path / "m1_r0.json", payload)
    assert json.loads((tmp_path / "m1_r0.json").read_text(encoding="utf-8")) == payload
    assert not list(tmp_path.glob("*.tmp")), "the staging file must not survive the write"


def test_the_multiplier_in_a_filename_round_trips_through_the_state_check(tmp_path):
    """`%g` formatting is the filename contract shared with the reducer's cell keys: 0.03 and 30
    must not collide, and 1.0 must write `m1`, not `m1.0`."""
    for m in (0.01, 0.03, 0.1, 1.0, 3.0, 10.0, 30.0):
        lrb._write_json(tmp_path / f"m{m:g}_r0.json", {"mult": m, "diverged": None})
    assert (tmp_path / "m1_r0.json").is_file() and (tmp_path / "m30_r0.json").is_file()
    assert all(lrb.branch_state(tmp_path, m, 0) == "complete"
               for m in (0.01, 0.03, 0.1, 1.0, 3.0, 10.0, 30.0))


# ── the per-step update norm ─────────────────────────────────────────────────────────────────────
# This is the measurement that decides whether AdamW can reach a divergent phase at all, so its
# arithmetic is checked here rather than first exercised on a remote overnight run. A GPU is not
# needed: the risky parts are dtype handling and the in-place refresh of the previous-parameter
# buffer, and both show up on two-element tensors.

torch = pytest.importorskip("torch")


def _named(*vals):
    return [(f"p{i}", torch.tensor(v, dtype=torch.float32)) for i, v in enumerate(vals)]


def test_the_update_norm_is_the_euclidean_norm_over_every_parameter_group():
    named = _named([3.0, 0.0], [0.0, 4.0])          # moves 3 and 4 in orthogonal groups -> 5
    prev = [torch.zeros(2), torch.zeros(2)]
    assert lrb.step_update_norm(named, prev) == pytest.approx(5.0)


def test_the_update_norm_refreshes_its_buffer_so_the_next_step_measures_one_step():
    """The bug this catches is a norm that silently reports displacement from the BRANCH START
    rather than from the previous step — which would look like a catapult at every multiplier."""
    p = torch.tensor([0.0, 0.0])
    named = [("p", p)]
    prev = [torch.zeros(2)]
    p.copy_(torch.tensor([3.0, 4.0]))
    assert lrb.step_update_norm(named, prev) == pytest.approx(5.0)
    p.copy_(torch.tensor([3.0, 4.0 + 12.0]))         # a further 12, not 13 from the origin
    assert lrb.step_update_norm(named, prev) == pytest.approx(12.0)


def test_a_step_that_moved_nothing_reads_zero_not_noise():
    named = _named([1.5, -2.5])
    prev = [named[0][1].detach().float().clone()]
    assert lrb.step_update_norm(named, prev) == pytest.approx(0.0)


def test_the_update_norm_survives_a_half_precision_parameter():
    """Autocast leaves some parameters in a reduced dtype; the buffer is float32, and subtracting
    across dtypes must not raise or silently truncate."""
    named = [("p", torch.tensor([1.0, 0.0], dtype=torch.bfloat16))]
    prev = [torch.zeros(2, dtype=torch.float32)]
    assert lrb.step_update_norm(named, prev) == pytest.approx(1.0)


def test_a_length_mismatch_is_refused_rather_than_silently_truncated():
    """`strict=True` on the zip: a buffer built from a different parameter list would otherwise
    measure a prefix and report a plausible-looking number."""
    with pytest.raises(ValueError):
        lrb.step_update_norm(_named([1.0], [2.0]), [torch.zeros(1)])


# ── Phase 0k: which weights a held-out number is a property of ───────────────────────────────────

def test_a_record_says_which_weights_its_loss_belongs_to():
    """Raw and EMA weights differ by 0.0163 nats at @131900, so a held-out number without this
    field cannot be compared to a checkpoint — which is exactly the confound Phase 0k exists to
    remove. `--score-ema` is off by default so every pre-0k record stays reproducible, and the
    stamp is what lets a reader tell the two populations apart afterwards."""
    src = (REPO / "tools" / "measure" / "lr_branches.py").read_text(encoding="utf-8")
    assert '"scored": "ema" if ema0 is not None else "raw"' in src
    assert 'ap.add_argument("--score-ema"' in src


def test_every_replica_restarts_from_the_same_ema_state():
    """The loop re-restores `theta0` and `opt0` per replica; the EMA must be reset the same way.
    Without it replica r inherits replica r-1's averaging and the branches stop being independent
    draws from the checkpoint — the same defect as a shared optimizer moment, one object along.

    The counter is reset to ZERO rather than to the checkpoint's own count, and that is not a
    detail: `loop.py` asserts `ema.n_updates == trainer.step` after every optimizer step, and a
    branch builds a fresh `Trainer` starting at step 0. The behavioural half of this is
    `test_train_loop.py::test_a_restored_ema_counter_would_trip_the_loops_own_step_invariant`,
    which runs the assertion rather than reading the source for it."""
    src = (REPO / "tools" / "measure" / "lr_branches.py").read_text(encoding="utf-8")
    assert "ema0.load_tensors(ema_tensors0)" in src
    assert "ema0.n_updates = 0" in src
    assert "ema0.n_updates = ema_n0" not in src


def test_the_checkpoints_ema_state_is_restored_rather_than_started_fresh():
    """A fresh EMA would average only the branch's own 1000 steps, against a checkpoint whose EMA
    carries 131,900 steps of history. Restoring it is what makes the branch a CONTINUATION of the
    run rather than a new short run that happens to start at the same weights."""
    src = (REPO / "tools" / "measure" / "lr_branches.py").read_text(encoding="utf-8")
    assert "ckpt_mod.restore(loaded, model=model, optimizer=opt, ema=ema0, rng=False)" in src
