"""The checkpoint format — the properties that make a resumed run one run.

Four of these are `[S11]` exit criteria and each is asserted on what the code DOES:

  * the `.pt` is tensors-only, so it loads under `weights_only=True` — checked by loading it that
    way, not by reading the call site;
  * the meta carries the RNG hex, `data_position` (`epoch_seed` and `sampler_index_sha256`) and
    `config_resolved` inline — checked by reproducing a random draw from the file alone;
  * the atomic write survives `kill -9` — checked with a real `SIGKILL` at a real point in the
    sequence, in a real subprocess, because a mocked filesystem tears the line the test author
    chose to tear;
  * a config-drift resume is a hard error WITH A DIFF — checked on the message, since a hard error
    that does not say what moved sends the reader to the wrong file.

The negative cases are the point of the format. A `.pt` with no `.done`, a `.done` that disagrees
with the bytes, and a meta from a different save are three different corruptions with three
different messages, and `latest_valid` has to walk past all of them to the last good checkpoint.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Final

import pytest
import torch
from torch import nn

from scmd.train import ckpt as C
from scmd.train.ckpt import (
    CorruptCheckpoint,
    DataPosition,
    IncompleteCheckpoint,
    RngSnapshot,
    config_diff,
    is_valid,
    latest_valid,
    load,
    require_same_config,
    save,
    stem_for,
    validate,
)
from scmd.train.ema import Ema

REPO: Final[Path] = Path(__file__).resolve().parent.parent.parent

CONFIG: Final[dict] = {"micro_batch": 32, "accum_steps": 2, "lr": {"peak": 3e-4, "floor": 3e-5},
                       "betas": [0.9, 0.95]}


def _pieces(seed: int = 0):
    torch.manual_seed(seed)
    model = nn.Sequential(nn.Linear(4, 6), nn.LayerNorm(6), nn.Linear(6, 3))
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, betas=(0.9, 0.95))
    ema = Ema(model, decay=0.99)
    # Two real steps, so the optimizer state is populated: an optimizer with an EMPTY state
    # round-trips trivially and would let a broken moment save pass.
    for _ in range(2):
        model(torch.randn(5, 4)).pow(2).sum().backward()
        opt.step()
        opt.zero_grad(set_to_none=True)
        ema.update(model)
    return model, opt, ema


def _position(epoch: int = 3) -> DataPosition:
    return DataPosition(epoch=epoch, epoch_seed=123456789, sampler_index_sha256="ab" * 32,
                        cursor=640, examples_seen=192_836 * epoch + 640)


def _save(tmp: Path, step: int = 20, seed: int = 0, **kw) -> Path:
    model, opt, ema = _pieces(seed)
    return save(stem_for(tmp, step), model=model, optimizer=opt, ema=ema, step=step, epoch=3,
                lr=2.5e-4, data_position=_position(), config_resolved=CONFIG, **kw)


# ══ the two halves ═══════════════════════════════════════════════════════════════════════════════
def test_the_pt_is_tensors_only_and_loads_under_weights_only(tmp_path):
    """`weights_only=False` on torch >= 2.6 is an arbitrary-code-execution surface per read."""
    stem = _save(tmp_path)
    raw = torch.load(stem.with_suffix(".pt"), map_location="cpu", weights_only=True)
    assert isinstance(raw, dict)
    offenders = {k: type(v).__name__ for k, v in raw.items() if not isinstance(v, torch.Tensor)}
    assert not offenders, f"non-tensor entries in the .pt: {offenders}"
    assert {k.split("/")[0] for k in raw} == {"model", "ema", "opt"}


def test_the_meta_carries_rng_data_position_and_the_config_inline(tmp_path):
    """Reproduction must not need a checkout: the config is IN the file, not a path to one."""
    stem = _save(tmp_path)
    meta = json.loads(stem.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert meta["config_resolved"] == json.loads(json.dumps(CONFIG))
    assert meta["data_position"]["epoch_seed"] == 123456789
    assert meta["data_position"]["sampler_index_sha256"] == "ab" * 32
    assert meta["data_position"]["cursor"] == 640
    assert meta["rng"]["torch_cpu"] and meta["rng"]["python"]
    assert meta["step"] == 20 and meta["epoch"] == 3
    assert meta["torch_version"] == torch.__version__


def test_the_done_marker_is_the_sha256_of_the_pt(tmp_path):
    stem = _save(tmp_path)
    from scmd.common.ids import sha256_file
    assert stem.with_suffix(".done").read_text().strip() == sha256_file(stem.with_suffix(".pt"))
    assert validate(stem) == sha256_file(stem.with_suffix(".pt"))


# ══ the negative cases ═══════════════════════════════════════════════════════════════════════════
def test_a_pt_without_its_done_marker_is_refused(tmp_path):
    """A file existing is not a file being complete — the whole reason `.done` is written last."""
    stem = _save(tmp_path)
    stem.with_suffix(".done").unlink()
    assert not is_valid(stem)
    with pytest.raises(IncompleteCheckpoint, match="marker"):
        validate(stem)


def test_a_truncated_pt_is_caught_by_the_marker(tmp_path):
    stem = _save(tmp_path)
    pt = stem.with_suffix(".pt")
    pt.write_bytes(pt.read_bytes()[: len(pt.read_bytes()) // 2])
    with pytest.raises(CorruptCheckpoint, match="hashes to"):
        validate(stem)


def test_a_meta_from_a_different_save_is_refused(tmp_path):
    """The meta carries the `.pt`'s sha, so a mismatched PAIR is detectable — not just a bad file.

    The two saves are seeded differently on purpose: `_pieces` is deterministic, so two saves of the
    same seed produce byte-identical `.pt` files whose metas are interchangeable, and the test would
    pass while asserting nothing.
    """
    a = _save(tmp_path, step=10, seed=0)
    b = _save(tmp_path, step=20, seed=1)
    a.with_suffix(".meta.json").write_bytes(b.with_suffix(".meta.json").read_bytes())
    with pytest.raises(CorruptCheckpoint, match="different saves"):
        validate(a)


def test_a_newer_schema_is_refused_rather_than_partly_understood(tmp_path):
    stem = _save(tmp_path)
    meta = json.loads(stem.with_suffix(".meta.json").read_text())
    meta["schema"] = C.CKPT_SCHEMA + 1
    stem.with_suffix(".meta.json").write_text(json.dumps(meta))
    with pytest.raises(CorruptCheckpoint, match="newer than"):
        validate(stem)


def test_latest_valid_walks_back_past_the_interrupted_write(tmp_path):
    """The newest stem is the one that was being written when the power went. Answer with the one
    before it, automatically — nobody should be deleting files by hand at hour 40."""
    good = _save(tmp_path, step=10)
    torn = _save(tmp_path, step=20)
    torn.with_suffix(".done").unlink()
    assert latest_valid(tmp_path) == good


# ══ RNG ══════════════════════════════════════════════════════════════════════════════════════════
def test_rng_snapshot_reproduces_python_and_torch_draws():
    """Captured, drawn from, restored, drawn again — the same numbers, or resume is not bitwise."""
    import random

    snap = RngSnapshot.capture()
    first = (random.random(), torch.randn(4).tolist())
    _ = (random.random(), torch.randn(4))                      # move both streams on
    snap.restore()
    assert (random.random(), torch.randn(4).tolist()) == first


def test_rng_snapshot_reproduces_numpy_draws():
    """numpy's global MT19937 rides along: `scmd.data.collate` is numpy and the pipeline is one
    `np.random` call away from being part of the trajectory."""
    # numpy's presence is a platform fact and not this test's subject — `RngSnapshot` records
    # `numpy: None` when it is absent, by design, and that path is what the other tests exercise.
    np = pytest.importorskip("numpy", reason="numpy is a platform fact, not this test's subject")
    snap = RngSnapshot.capture()
    assert snap.numpy is not None
    first = np.random.random(3).tolist()
    np.random.random(3)
    snap.restore()
    assert np.random.random(3).tolist() == first


def test_a_cuda_snapshot_is_not_restored_onto_a_different_device_count():
    """Truncating an N-device state onto one device leaves the rest on an unrelated stream."""
    snap = RngSnapshot(python=RngSnapshot.capture().python, python_gauss=None,
                       torch_cpu=RngSnapshot.capture().torch_cpu,
                       torch_cuda=("00" * 16, "00" * 16, "00" * 16, "00" * 16))
    with pytest.raises(C.CheckpointError, match="CUDA RNG"):
        snap.restore()


# ══ restore ══════════════════════════════════════════════════════════════════════════════════════
def test_restore_returns_the_optimizer_moments_bitwise(tmp_path):
    """`torch.equal`, not `allclose`: a moment that is close continues a different trajectory."""
    model, opt, ema = _pieces()
    stem = save(stem_for(tmp_path, 7), model=model, optimizer=opt, ema=ema, step=7, epoch=0,
                lr=1e-4, data_position=_position(0), config_resolved=CONFIG)
    want = {i: {k: (v.clone() if isinstance(v, torch.Tensor) else v) for k, v in s.items()}
            for i, s in opt.state_dict()["state"].items()}

    fresh_model, fresh_opt, fresh_ema = _pieces(seed=1)         # different weights AND moments
    meta = C.restore(load(stem), model=fresh_model, optimizer=fresh_opt, ema=fresh_ema)

    assert meta.step == 7
    for name, p in model.named_parameters():
        assert torch.equal(dict(fresh_model.named_parameters())[name], p)
    got = fresh_opt.state_dict()["state"]
    assert set(got) == set(want)
    for i, entries in want.items():
        for k, v in entries.items():
            if isinstance(v, torch.Tensor):
                assert torch.equal(got[i][k], v), f"optimizer state {i}/{k} is not bitwise equal"
            else:
                assert got[i][k] == v
    for k, v in ema.shadow.items():
        assert torch.equal(fresh_ema.shadow[k], v)
    assert fresh_ema.n_updates == ema.n_updates


def test_restore_refuses_a_model_the_checkpoint_is_not_of(tmp_path):
    stem = _save(tmp_path)
    with pytest.raises(RuntimeError, match="state_dict"):
        C.restore(load(stem), model=nn.Sequential(nn.Linear(4, 6)))


def test_betas_survive_the_json_round_trip_as_a_tuple(tmp_path):
    """JSON has no tuples, and a `param_groups` entry that changes type across a resume surfaces
    three modules away from where it happened."""
    stem = _save(tmp_path)
    model, opt, _ = _pieces(seed=2)
    C.restore(load(stem), model=model, optimizer=opt)
    assert opt.param_groups[0]["betas"] == (0.9, 0.95)


# ══ config drift ═════════════════════════════════════════════════════════════════════════════════
def test_config_drift_is_a_hard_error_that_names_the_field():
    old = {"micro_batch": 32, "lr": {"peak": 3e-4}}
    new = {"micro_batch": 16, "lr": {"peak": 3e-4}}
    with pytest.raises(C.ConfigDrift) as exc:
        require_same_config(old, new)
    assert "micro_batch: 32 -> 16" in str(exc.value)
    assert "lr.peak" not in str(exc.value), "unchanged keys must not be in the diff"


def test_config_drift_reports_added_and_removed_keys():
    lines = config_diff({"a": 1}, {"b": 2})
    assert any("a: 1 -> '<absent>'" in ln for ln in lines)
    assert any("b: '<absent>' -> 2" in ln for ln in lines)


def test_an_identical_config_round_tripped_through_json_does_not_drift(tmp_path):
    """The tuple/list asymmetry would otherwise make every resume a false positive."""
    stem = _save(tmp_path)
    meta = load(stem).meta
    require_same_config(meta.config_resolved, CONFIG)


# ══ V6 [curriculum]: the two optional fields ═════════════════════════════════════════════════════
_PLAN: Final[dict] = {"mode": "heldout", "phase": 1, "boundaries": [5, 11],
                      "trigger": {"decided": [{"phase": 1, "boundary": 5, "reason": "trigger",
                                               "metric": "heldout_content_loss/init",
                                               "value": 1.0, "best": 1.0}],
                                  "best": None, "stall": 0, "n_missing": 0}}


def test_a_checkpoint_without_a_curriculum_carries_neither_new_key(tmp_path):
    """Absent, not null: the meta of a run without `[curriculum]` is byte-for-byte what it was
    before the fields existed, so nothing that reads or diffs it can tell the difference."""
    stem = _save(tmp_path)
    raw = json.loads(stem.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert "curriculum" not in raw and "phase" not in raw["data_position"]
    meta = load(stem).meta
    assert meta.curriculum is None and meta.data_position.phase is None
    assert "curriculum" not in meta.as_dict() and "phase" not in meta.as_dict()["data_position"]
    assert meta.schema == C.CKPT_SCHEMA == 1


def test_the_curriculum_plan_and_the_phase_round_trip_through_the_meta(tmp_path):
    model, opt, ema = _pieces()
    pos = DataPosition(epoch=9, epoch_seed=42, sampler_index_sha256="cd" * 32, cursor=4,
                       examples_seen=150, phase=1)
    stem = save(stem_for(tmp_path, 7), model=model, optimizer=opt, ema=ema, step=7, epoch=9,
                lr=1e-4, data_position=pos, config_resolved=CONFIG, curriculum=_PLAN)
    raw = json.loads(stem.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert raw["curriculum"] == _PLAN and raw["data_position"]["phase"] == 1
    meta = load(stem).meta
    assert meta.curriculum == _PLAN and meta.data_position == pos
    assert C.CheckpointMeta.from_dict(meta.as_dict()) == meta


def test_an_older_meta_without_the_fields_still_loads_and_a_null_reads_as_absent(tmp_path):
    """`from_dict` ignores unknown keys and defaults missing ones, which is what keeps
    `CKPT_SCHEMA` at 1: an older reader skips `curriculum`, an older WRITER never emits it."""
    d = load(_save(tmp_path)).meta.as_dict()
    assert "curriculum" not in d
    old = C.CheckpointMeta.from_dict(d)
    assert old.curriculum is None and old.data_position.phase is None
    nulled = {**d, "curriculum": None, "data_position": {**d["data_position"], "phase": None}}
    assert C.CheckpointMeta.from_dict(nulled) == old
    assert DataPosition.from_dict({**d["data_position"], "phase": 2}).phase == 2


# ══ branching (V6 generation 1, `--branch-from`) ═════════════════════════════════════════════════
def _train_resolved(**kw):
    from scmd.train.loop import TrainConfig

    base = {"n_examples": 100_000, "warmup_steps": 100}
    base.update(kw)
    return TrainConfig(**base).resolved()


def test_require_branchable_admits_the_schedule_tail_and_refuses_everything_else():
    """A cooldown branch moves `schedule_total_steps` (and the derived `schedule_steps`), the WSD
    shape keys, `cooldown_beta2`, `floor_lr` and the nominal length — and NOTHING that produced the
    trunk's trajectory up to the branch step. `peak_lr`, `seed` and `micro_batch` each refuse, by
    name, with the diff."""
    trunk = _train_resolved(schedule_shape="wsd", decay_frac=0.2)
    branch = _train_resolved(schedule_shape="wsd", decay_frac=0.25, decay_shape="sqrt",
                             schedule_total_steps=1_200, cooldown_beta2=0.99, floor_lr=1e-6,
                             epochs=101)
    admitted = C.require_branchable(trunk, branch)
    moved = {ln.strip().split(":")[0] for ln in admitted}
    assert moved == {"schedule_total_steps", "derived.schedule_steps", "decay_frac", "decay_shape",
                     "cooldown_beta2", "floor_lr", "epochs", "derived.total_steps"}
    assert moved <= set(C.BRANCH_ALLOWED)
    assert C.require_branchable(trunk, dict(trunk)) == [], "an identical config is trivially branchable"
    for key, value in (("peak_lr", 6e-4), ("seed", 1), ("micro_batch", 16)):
        with pytest.raises(C.NotBranchable) as exc:
            C.require_branchable(trunk, _train_resolved(schedule_shape="wsd", decay_frac=0.2,
                                                        schedule_total_steps=1_200, **{key: value}))
        msg = str(exc.value)
        assert f"  {key}: " in msg, "the refusal must name the key that moved"
        assert "schedule_total_steps" in msg, "the admitted part of the diff is still disclosed"
    # `allowed` is a parameter, not a constant: a narrower whitelist refuses what the default admits.
    with pytest.raises(C.NotBranchable, match="cooldown_beta2"):
        C.require_branchable(trunk, branch, allowed=set(C.BRANCH_ALLOWED) - {"cooldown_beta2"})


def test_lineage_round_trips_through_the_meta_and_an_old_meta_loads_without_it(tmp_path):
    lineage = {"parent_run_id": "trunk", "parent_step": 20, "parent_stem": "/x/step_00000020",
               "parent_pt_sha256": "ab" * 32, "parent_config_hash": "cd" * 8,
               "diff": ["  schedule_total_steps: '<absent>' -> 30"], "parent_lineage": None}
    stem = _save(tmp_path, step=30, lineage=lineage)
    assert load(stem).meta.lineage == lineage
    assert C.read_meta(stem).lineage == lineage
    assert C.read_meta(stem) == load(stem).meta, "read_meta is load's meta half, tensors untouched"
    assert C.CKPT_SCHEMA == 1, "the field is additive; an old reader still accepts the file"
    # A checkpoint written before the field existed has no `lineage` key at all.
    raw = json.loads(C._paths(stem)[1].read_text(encoding="utf-8"))
    raw.pop("lineage")
    assert C.CheckpointMeta.from_dict(raw).lineage is None
    plain = _save(tmp_path, step=40)
    assert load(plain).meta.lineage is None
    assert "lineage" in json.loads(C._paths(plain)[1].read_text(encoding="utf-8"))


def test_read_meta_refuses_what_validate_refuses(tmp_path):
    stem = _save(tmp_path)
    C._paths(stem)[2].unlink()
    with pytest.raises(IncompleteCheckpoint):
        C.read_meta(stem)


# ══ retention ════════════════════════════════════════════════════════════════════════════════════
def test_prune_keeps_the_last_n_and_any_pinned_step(tmp_path):
    """§9 wants the epoch-100 checkpoint AND `muennighoff2023scaling`'s best-epoch one for the AR
    arm — and the best epoch is not known until it has been passed."""
    for step in (10, 20, 30, 40):
        _save(tmp_path, step=step)
    gone = C.prune(tmp_path, keep_last=2, keep_steps=(10,))
    assert [s.name for s in gone] == ["step_00000020"]
    assert [s.name for s in C.list_checkpoints(tmp_path)] == [
        "step_00000010", "step_00000030", "step_00000040"]
    for suffix in (".pt", ".meta.json", ".done"):
        assert not (tmp_path / f"step_00000020{suffix}").exists()


def test_pin_first_survives_a_hundred_prunes_because_the_prefix_never_moves(tmp_path):
    """`pin_first` names its checkpoints by POSITION, not by step, and that only works if the
    positions are stable — which they are precisely because the prefix is exempt.

    The failure this rules out is subtle and would be invisible in a short test: if any pinned
    checkpoint were ever dropped, the next call's "earliest 2" would slide forward onto a LATER
    pair, pinning a moving target and eventually letting the true earliest go. Simulated over the
    real cadence — one checkpoint per epoch for 100 epochs, `retain = 3` compressed from 16 — so the
    window passes the pinned prefix many times rather than once.
    """
    kept_each_round = []
    for epoch in range(1, 101):
        _save(tmp_path, step=epoch * 10)
        C.prune(tmp_path, keep_last=3, pin_first=2)
        kept_each_round.append([s.name for s in C.list_checkpoints(tmp_path)])
    assert kept_each_round[-1] == ["step_00000010", "step_00000020",
                                   "step_00000980", "step_00000990", "step_00001000"]
    # THE INVARIANT, not just the endpoint: the two earliest are the same two at every single round
    # after they exist. A prefix that ever moved would show up here and nowhere else.
    assert {tuple(r[:2]) for r in kept_each_round[1:]} == {
        ("step_00000010", "step_00000020")}


def test_pin_first_is_off_by_default_so_no_committed_run_changes_size(tmp_path):
    """Every tier below the 100-epoch ones sets `pin_first = 0`, and S11's resume fixtures and
    S12's runs were all written under a plain sliding window. The default must reproduce it."""
    for step in (10, 20, 30, 40):
        _save(tmp_path, step=step)
    assert [s.name for s in C.prune(tmp_path, keep_last=2)] == [
        "step_00000010", "step_00000020"], "the default must be the pre-`pin_first` behaviour"


# ══ the write order ══════════════════════════════════════════════════════════════════════════════
def test_the_directory_is_fsynced_before_the_done_marker_is_written(tmp_path, monkeypatch):
    """`os.replace` is atomic for readers; the directory ENTRY still lives in the page cache.

    Skipping the directory fsync survives every test that does not cut the power, which is exactly
    why the order is asserted here rather than trusted to the comment beside it.
    """
    seen: list[str] = []
    real = C._fsync_dir
    monkeypatch.setattr(C, "_fsync_dir", lambda d: (seen.append("fsync_dir"), real(d))[1])
    stem = stem_for(tmp_path, 5)
    model, opt, ema = _pieces()

    def hook(phase: str) -> None:
        seen.append(phase)
        if phase == "before_done":
            assert stem.with_suffix(".pt").exists(), "the tensors must land before the marker"
            assert not stem.with_suffix(".done").exists()

    save(stem, model=model, optimizer=opt, ema=ema, step=5, epoch=0, lr=1e-4,
         data_position=_position(0), config_resolved=CONFIG, _fault_hook=hook)
    assert seen.index("fsync_dir") < seen.index("before_done")
    assert seen.index("after_pt_fsync") < seen.index("after_replace") < seen.index("after_done")


@pytest.mark.cpu_int
@pytest.mark.parametrize("phase,expect_pt", [("after_pt_fsync", False), ("after_replace", True)])
def test_an_atomic_write_survives_kill_9(tmp_path, phase, expect_pt):
    """A real `SIGKILL` at a real point. Two points, because they fail differently.

    Killed before `os.replace`, the final `.pt` never appears at all. Killed after it, the `.pt` is
    there and even complete — and it is still not a checkpoint, because nothing vouches for it. Both
    must leave the PREVIOUS checkpoint as `latest_valid`, which is the property a resume depends on.
    """
    script = tmp_path / "kill_at.py"
    script.write_text(_KILL_SCRIPT, encoding="utf-8")
    _save(tmp_path, step=10)                                    # the good one to fall back to

    # PYTHONPATH rather than `cwd`: a script run by path puts the SCRIPT's directory on `sys.path`,
    # not the working directory, so `cwd=REPO` alone leaves `scmd` unimportable.
    env = {**os.environ, "PYTHONPATH": str(REPO)}
    proc = subprocess.run([sys.executable, str(script), str(tmp_path), phase],
                          cwd=str(REPO), env=env, capture_output=True, text=True, timeout=180)
    assert proc.returncode == -9, f"expected SIGKILL, got {proc.returncode}: {proc.stderr[-2000:]}"

    torn = stem_for(tmp_path, 20)
    assert torn.with_suffix(".pt").exists() is expect_pt
    assert not torn.with_suffix(".done").exists()
    assert not is_valid(torn)
    assert latest_valid(tmp_path) == stem_for(tmp_path, 10)


#: Run in a fresh interpreter so the kill is a real process death, not an exception someone caught.
_KILL_SCRIPT: Final[str] = '''
import os, signal, sys
import torch
from torch import nn
from scmd.train.ckpt import DataPosition, save, stem_for
from scmd.train.ema import Ema

out, phase = sys.argv[1], sys.argv[2]
model = nn.Sequential(nn.Linear(4, 6), nn.LayerNorm(6), nn.Linear(6, 3))
opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
model(torch.randn(5, 4)).pow(2).sum().backward()
opt.step()

def hook(seen):
    if seen == phase:
        os.kill(os.getpid(), signal.SIGKILL)

save(stem_for(out, 20), model=model, optimizer=opt, ema=Ema(model), step=20, epoch=3, lr=1e-4,
     data_position=DataPosition(epoch=3, epoch_seed=1, sampler_index_sha256="cd" * 32),
     config_resolved={"k": 1}, _fault_hook=hook)
raise SystemExit("the fault hook did not fire at " + phase)
'''


def test_keep_all_keeps_every_checkpoint_and_keep_last_zero_is_refused_without_it(tmp_path):
    """V6 (review F7, `ckpt.keep_all`): the v6 arms are read at a 1x endpoint (step 252,300) and at
    3x, and `keep_epochs` cannot name a step under `[curriculum]`. `keep_last = 0` used to keep
    everything by the accident of an empty slice — undocumented, unvalidated, and indistinguishable
    from a typo. Keeping everything is now a DECLARED intent: `keep_all=True` keeps every stem,
    `keep_last=0` alone is refused, and `keep_all` beside a pin is refused as two policies."""
    for step in (10, 20, 30, 40):
        _save(tmp_path, step=step)
    assert C.prune(tmp_path, keep_last=1, keep_all=True) == []
    assert [s.name for s in C.list_checkpoints(tmp_path)] == [
        "step_00000010", "step_00000020", "step_00000030", "step_00000040"]
    with pytest.raises(C.CheckpointError, match="keep_all"):
        C.prune(tmp_path, keep_last=0)
    with pytest.raises(C.CheckpointError, match="two policies"):
        C.prune(tmp_path, keep_all=True, pin_first=2)
    with pytest.raises(C.CheckpointError, match="two policies"):
        C.prune(tmp_path, keep_all=True, keep_steps=(10,))
    # nothing was deleted by any of the refusals
    assert len(C.list_checkpoints(tmp_path)) == 4
    # the default is the sliding window it always was
    assert [s.name for s in C.prune(tmp_path, keep_last=2)] == ["step_00000010", "step_00000020"]
