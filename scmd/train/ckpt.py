"""The checkpoint: a tensors-only `.pt`, a sibling `.meta.json`, and a `.done` that means it.

WHAT A CHECKPOINT IS FOR HERE
─────────────────────────────
Not "somewhere to load weights from". A 57-hour run WILL be interrupted, and the only thing that
makes the loss curve either side of the interruption one curve is that the second half continued the
first bitwise. So a checkpoint has to carry every piece of state that a step reads: parameters,
optimizer moments, the EMA shadow, the step counter, the RNG of every stream the step draws from,
and — the one people forget — WHERE IN THE EPOCH the data was.

`[S11]`'s exit criterion is `torch.equal`, not `allclose`, on all of it. That is not fastidiousness:
`allclose` cannot distinguish "resumed correctly" from "resumed from a slightly different optimizer
state and will diverge over the next 200,000 steps", and the second is precisely the failure mode
that produces a plausible curve describing a trajectory that never happened.

THE TWO FILES, AND WHY THE SPLIT IS NOT COSMETIC
───────────────────────────────────────────────
**`<stem>.pt` is `dict[str, Tensor]` and nothing else**, so it loads under `weights_only=True`.
Stuffing the RNG state or the config into it forces `weights_only=False`, which on torch >= 2.6 is
an arbitrary-code-execution surface every time a checkpoint is read — including by a dashboard, a
forensic session, or whoever inherits this repo.

**`<stem>.meta.json` carries everything that is not a tensor**: RNG as hex, `data_position`
(`epoch_seed` and `sampler_index_sha256` among them), the optimizer's non-tensor state and param
groups, and `config_resolved` INLINE. Inline because reproduction must not require a checkout: the
config that produced this checkpoint is in the file, not in a path to a TOML that has since moved.

> `sampler_index_sha256` is the single most consequential field. The composition of epoch *N* is a
> function of the seed and the index; a resume that re-derives a different index continues on
> different data with no error anywhere, and §7.2's data-ceiling argument silently stops being about
> the run that was measured.

WHY `.done` EXISTS AND WHY IT IS LAST
─────────────────────────────────────
A file existing is not a file being complete. The write order is

    write `.pt.tmp` -> fsync it -> sha256 it -> write `.meta.json.tmp` -> fsync it
    -> os.replace both -> **fsync the directory** -> write `.done` (itself atomically)

and a checkpoint is valid IFF `.done` exists and its contents equal `sha256(<stem>.pt)`. The
directory fsync is the rung everybody skips: `os.replace` is atomic with respect to *readers*, but
the directory entry itself lives in the page cache until the directory is synced, so a power cut
between the replace and the sync can leave the old name pointing at nothing. It survives every test
that does not cut the power, which is why it is written down here rather than left to be discovered.

`.done` last means the failure mode is always the safe one: a crash anywhere leaves a `.pt` that no
`.done` vouches for, `validate()` refuses it, and `latest_valid()` falls back to the previous
checkpoint. The reverse order would let a truncated `.pt` be certified by a `.done` written before
the bytes landed.

SIZES, AND A SUPERSESSION
─────────────────────────
`plan/P5-train/objective.md` sizes this at 16 B/param — fp32 parameter + fp32 EMA + two fp32 Adam
moments — for **752 MB** at pilot-40M's 47.0M parameters and **2,317 MB** at main-150M's 144.8M.
The EMA shadow is float64 (`scmd.train.ema` carries the measurement that forced it: an fp32 shadow
misses `[S11].ema_rel_err_max` by 65× at steady state), so the real figure is **20 B/param**:

    pilot-40M   47.0M params -> 940 MB/checkpoint, 15.0 GB at a retention of 16
    main-150M  144.8M params -> 2,896 MB/checkpoint, 46.3 GB at a retention of 16

Both are inside `$data_root`'s 413 GB allocation against a ~272 GB budget, and both are stated here
rather than left to be discovered by a full disk at hour 40 of a 57-hour run.

WHAT THIS MODULE REFUSES TO DO
──────────────────────────────
It will not resume across a config change. `require_same_config` raises with a field-by-field diff,
because the alternative — continuing under the new value — makes one run's record describe two
experiments, and the diff is what turns "it crashed and I changed something" from a mystery into a
line of output. `scmd.train.metrics.IMMUTABLE_PROVENANCE` is the same check one layer up, on the
store side; these two are deliberately independent, so defeating one does not defeat both.
"""

from __future__ import annotations

import dataclasses
import json
import os
import struct
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

import torch
from torch import Tensor, nn

from scmd.common.ids import config_hash as _config_hash
from scmd.common.ids import sha256_file

#: Bumped when the on-disk layout changes in a way an older reader would misread. A checkpoint from
#: a future schema is refused rather than partially understood.
CKPT_SCHEMA: Final[int] = 1

#: The three suffixes. One definition, because `is_valid` and `save` disagreeing about the marker's
#: name is a bug that reads as "no checkpoint was ever written".
PT_SUFFIX: Final[str] = ".pt"
META_SUFFIX: Final[str] = ".meta.json"
DONE_SUFFIX: Final[str] = ".done"

#: Prefixes inside the flat tensor file. `opt/<param_index>/<key>` mirrors torch's own state_dict
#: keying, so a checkpoint can be inspected without this module.
_MODEL: Final[str] = "model/"
_EMA: Final[str] = "ema/"
_OPT: Final[str] = "opt/"

#: Phases `save()` announces to its fault hook. The hook is a TEST SEAM — `[S11]` requires that an
#: atomic write survive `kill -9`, and the only honest way to test that is to actually be killed at
#: a named point rather than to mock the file system and assert about the mock.
FAULT_PHASES: Final[tuple[str, ...]] = (
    "after_pt_fsync", "after_meta_fsync", "after_replace", "after_dir_fsync", "before_done",
    "after_done",
)


class CheckpointError(ValueError):
    """Base for everything in this module, so a caller can catch the family."""


class IncompleteCheckpoint(CheckpointError):
    """`.done` is missing — the write did not finish. The previous checkpoint is still good."""


class CorruptCheckpoint(CheckpointError):
    """`.done` exists and disagrees with the bytes, or the meta describes a different `.pt`."""


class ConfigDrift(CheckpointError):
    """A resume whose config differs from the one that produced the checkpoint."""


class NotBranchable(ConfigDrift):
    """A `--branch-from` whose config differs from the trunk's in something other than the LR
    schedule's tail, or whose schedule does not reproduce the trunk's LR up to the branch step."""


# ══ RNG ══════════════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class RngSnapshot:
    """Every random stream a training step draws from, as hex.

    Three streams, and all three are load-bearing:

      * **python `random`** — `scmd.common.rng.python_random` hands out isolated `Random` instances
        seeded from derived coordinates, so the data path does not need this one. It is captured
        anyway because a library the trainer imports may draw from the global instance, and the cost
        of being wrong is a resume that is bitwise in everything a test looked at.
      * **torch CPU** — the masking draws here. This is the stream that makes an in-process resume
        pass while a real one fails, because an object re-instantiated in the same interpreter
        inherits a generator that a fresh process does not.
      * **torch CUDA**, per device — dropout on the GPU. Restoring an N-device snapshot onto a
        different N is refused rather than truncated.

    numpy's global MT19937 rides along when numpy is importable: `scmd.data.collate` is numpy and
    the corpus pipeline is one `np.random` call away from being part of the trajectory.
    """

    python: str
    python_gauss: float | None
    torch_cpu: str
    torch_cuda: tuple[str, ...] = ()
    numpy: dict[str, Any] | None = None
    #: The OBJECTIVE's private corruption generator (`MdlmObjective.generator`, CF-18), as hex — the
    #: fourth stream, and the one the masks of a flat MDLM run are drawn from. It is not global, so
    #: `capture` cannot see it: `Trainer.save` adds it (`with_objective`) and `Trainer.resume` puts it
    #: back (`restore_objective`). `None` when the loss has no such generator (the tree objectives
    #: draw their states from `state_rng(seed, epoch, row)`) and in every checkpoint written before
    #: 2026-10-12, whose resume therefore restarts the masking stream exactly as it always did.
    objective: str | None = None

    @staticmethod
    def capture() -> RngSnapshot:
        import random

        version, keys, gauss = random.getstate()
        if version != 3:
            raise CheckpointError(f"unexpected python random state version {version}")
        return RngSnapshot(
            python=struct.pack(f"<{len(keys)}I", *keys).hex(),
            python_gauss=None if gauss is None else float(gauss),
            torch_cpu=_tensor_hex(torch.get_rng_state()),
            torch_cuda=tuple(_tensor_hex(s) for s in _cuda_states()),
            numpy=_numpy_state(),
        )

    def restore(self) -> None:
        import random

        keys = struct.unpack(f"<{len(self.python) // 8}I", bytes.fromhex(self.python))
        random.setstate((3, tuple(keys), self.python_gauss))
        torch.set_rng_state(_hex_tensor(self.torch_cpu))
        if self.torch_cuda:
            have = torch.cuda.device_count() if torch.cuda.is_available() else 0
            if have != len(self.torch_cuda):
                raise CheckpointError(
                    f"checkpoint holds CUDA RNG for {len(self.torch_cuda)} device(s), this host has "
                    f"{have}. Resuming would leave some devices on an unrelated stream, which is a "
                    "different run wearing the same run_id.")
            torch.cuda.set_rng_state_all([_hex_tensor(h) for h in self.torch_cuda])
        if self.numpy is not None:
            _restore_numpy(self.numpy)

    def with_objective(self, generator: torch.Generator | None) -> RngSnapshot:
        """This snapshot plus `generator`'s state (`objective`); unchanged for `None`."""
        if generator is None:
            return self
        return dataclasses.replace(self, objective=_tensor_hex(generator.get_state()))

    def restore_objective(self, generator: torch.Generator | None) -> bool | None:
        """Put the objective's generator back. `True` restored; `False` the loss has a generator and
        this snapshot carries none (a pre-CF-18 checkpoint: the masking stream restarts from its
        seed, as every resume did before); `None` the loss has no generator to restore."""
        if generator is None:
            return None
        if self.objective is None:
            return False
        generator.set_state(_hex_tensor(self.objective))
        return True

    def as_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        d["torch_cuda"] = list(self.torch_cuda)
        return d

    @staticmethod
    def from_dict(d: Mapping[str, Any]) -> RngSnapshot:
        return RngSnapshot(python=d["python"], python_gauss=d["python_gauss"],
                           torch_cpu=d["torch_cpu"],
                           torch_cuda=tuple(d.get("torch_cuda") or ()),
                           numpy=d.get("numpy"), objective=d.get("objective"))


def _tensor_hex(t: Tensor) -> str:
    return bytes(t.contiguous().view(torch.uint8).tolist()).hex()


def _hex_tensor(h: str) -> Tensor:
    return torch.frombuffer(bytearray(bytes.fromhex(h)), dtype=torch.uint8).clone()


def _cuda_states() -> list[Tensor]:
    # `is_initialized` and not just `is_available`: asking for the state INITIALISES the context,
    # which on a CPU-only run would allocate ~300 MB of VRAM per save for state nothing draws from.
    if torch.cuda.is_available() and torch.cuda.is_initialized():
        return list(torch.cuda.get_rng_state_all())
    return []


def _numpy_state() -> dict[str, Any] | None:
    try:
        import numpy as np
    except ImportError:
        return None
    alg, keys, pos, has_gauss, cached = np.random.get_state()
    return {"alg": alg, "keys": keys.astype("<u4").tobytes().hex(),
            "pos": int(pos), "has_gauss": int(has_gauss), "cached": float(cached)}


def _restore_numpy(state: Mapping[str, Any]) -> None:
    try:
        import numpy as np
    except ImportError as exc:
        raise CheckpointError(
            "checkpoint carries a numpy RNG state and numpy is not importable here. Ignoring it "
            "would make the resume non-bitwise in a stream the writer was drawing from."
        ) from exc
    keys = np.frombuffer(bytes.fromhex(state["keys"]), dtype="<u4").copy()
    np.random.set_state((state["alg"], keys, int(state["pos"]),
                         int(state["has_gauss"]), float(state["cached"])))


# ══ where in the data ════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class DataPosition:
    """Where the run was in the stream — the half of resume that is not tensors.

    `sampler_index_sha256` pins the epoch's COMPOSITION, `cursor` pins the position inside it, and
    `epoch_seed` is what both are derived from. Storing the cursor without the index digest would
    let a resume restart at example 41,000 of a *differently ordered* epoch, which is worse than
    restarting the epoch: it is undetectable.
    """

    epoch: int
    epoch_seed: int
    sampler_index_sha256: str
    cursor: int = 0
    examples_seen: int = 0
    #: V6 `[curriculum]`: which phase's universe `sampler_index_sha256` is a permutation of
    #: (`scmd.train.loop.PhasedIndexStream`). `None` for a plain stream, and OMITTED from
    #: `as_dict` then, so every checkpoint without a curriculum is byte-identical to before.
    phase: int | None = None

    def as_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        if self.phase is None:
            d.pop("phase")
        return d

    @staticmethod
    def from_dict(d: Mapping[str, Any]) -> DataPosition:
        phase = d.get("phase")
        return DataPosition(epoch=int(d["epoch"]), epoch_seed=int(d["epoch_seed"]),
                            sampler_index_sha256=str(d["sampler_index_sha256"]),
                            cursor=int(d.get("cursor", 0)),
                            examples_seen=int(d.get("examples_seen", 0)),
                            phase=None if phase is None else int(phase))


# ══ the meta half ════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class CheckpointMeta:
    """Everything in `<stem>.meta.json`. Frozen: a meta object is a record, not a scratchpad."""

    schema: int
    step: int
    epoch: int
    lr: float
    pt_sha256: str
    data_position: DataPosition
    rng: RngSnapshot
    config_resolved: dict[str, Any]
    config_hash: str
    ema_decay: float | None = None
    ema_n_updates: int | None = None
    opt_scalars: dict[str, Any] = field(default_factory=dict)
    opt_param_groups: list[dict[str, Any]] = field(default_factory=list)
    run_id: str = ""
    git_sha: str = ""
    git_dirty: bool = False
    host: str = ""
    torch_version: str = ""
    n_params: int = 0
    created_at: str = ""
    notes: str = ""
    #: V6 `[curriculum]`: `{mode, phase, boundaries, trigger}` as `PhasedIndexStream.plan()` wrote
    #: it, restored by `Trainer.resume` and never re-decided. `None` for a plain stream, and
    #: OMITTED from `as_dict` then; `from_dict` tolerates its absence, so `CKPT_SCHEMA` stays 1
    #: and every older meta still loads.
    curriculum: dict[str, Any] | None = None
    #: V6 generation 1 (`--branch-from`): what this run was branched FROM, or None for a run that
    #: started from step 0. `{parent_run_id, parent_step, parent_stem, parent_pt_sha256,
    #: parent_config_hash, diff, parent_lineage}` — the last one carries the parent's own record, so
    #: a branch of a branch is a chain and not a single hop. Every checkpoint a branched run writes
    #: carries it, which is what makes "which trunk did this cooldown come from" a field rather than
    #: a directory name. `CKPT_SCHEMA` does not move: `from_dict` already ignores unknown keys and
    #: a meta written before the field existed reads `None`.
    lineage: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        d["data_position"] = self.data_position.as_dict()
        d["rng"] = self.rng.as_dict()
        if self.curriculum is None:
            d.pop("curriculum")
        return d

    @staticmethod
    def from_dict(d: Mapping[str, Any]) -> CheckpointMeta:
        known = {f.name for f in dataclasses.fields(CheckpointMeta)}
        kw = {k: v for k, v in d.items() if k in known}
        kw["data_position"] = DataPosition.from_dict(d["data_position"])
        kw["rng"] = RngSnapshot.from_dict(d["rng"])
        return CheckpointMeta(**kw)


@dataclass(frozen=True)
class Loaded:
    """A validated checkpoint: the tensors and the meta, not yet applied to anything."""

    stem: Path
    tensors: dict[str, Tensor]
    meta: CheckpointMeta

    @property
    def step(self) -> int:
        return self.meta.step


# ══ paths ════════════════════════════════════════════════════════════════════════════════════════
def stem_for(directory: str | Path, step: int) -> Path:
    """`<dir>/step_00000020`. Zero-padded to 8 so lexical order IS step order.

    284,800 steps needs 6 digits; 8 leaves room for a schedule that grows without the sort silently
    putting `step_1000000` before `step_999999`.
    """
    return Path(directory) / f"step_{int(step):08d}"


def list_checkpoints(directory: str | Path) -> list[Path]:
    """Every stem in the directory that has a `.pt`, in step order. Validity is not checked."""
    d = Path(directory)
    if not d.is_dir():
        return []
    return sorted(p.with_suffix("") for p in d.glob(f"*{PT_SUFFIX}"))


# ══ validity ═════════════════════════════════════════════════════════════════════════════════════
def validate(stem: str | Path) -> str:
    """Return the checkpoint's sha256, or raise saying exactly which rung failed.

    Reads and hashes the whole `.pt` — 752 MB at pilot tier, ~1 s. That is paid once per resume and
    it is the only thing standing between a truncated file and 200,000 steps of nonsense.
    """
    stem = Path(stem)
    pt, meta_path, done = _paths(stem)
    if not pt.exists():
        raise IncompleteCheckpoint(f"{pt} does not exist")
    if not done.exists():
        raise IncompleteCheckpoint(
            f"{done} is missing: the write was interrupted after the tensors landed and before the "
            "marker. The bytes may even be complete — but nothing vouches for them, so this "
            "checkpoint is not usable and an earlier one must be.")
    if not meta_path.exists():
        raise IncompleteCheckpoint(f"{meta_path} is missing; the `.pt` alone cannot resume a run")
    want = done.read_text(encoding="utf-8").strip()
    got = sha256_file(pt)
    if want != got:
        raise CorruptCheckpoint(
            f"{pt} hashes to {got} but {done.name} says {want}. The file was truncated or "
            "rewritten after the marker.")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("pt_sha256") != got:
        raise CorruptCheckpoint(
            f"{meta_path.name} describes a `.pt` with sha {meta.get('pt_sha256')}, but the file on "
            f"disk hashes to {got}. The meta and the tensors are from different saves.")
    if int(meta.get("schema", -1)) > CKPT_SCHEMA:
        raise CorruptCheckpoint(
            f"checkpoint schema {meta.get('schema')} is newer than this reader's {CKPT_SCHEMA}")
    return got


def is_valid(stem: str | Path) -> bool:
    try:
        validate(stem)
        return True
    except CheckpointError:
        return False


def latest_valid(directory: str | Path) -> Path | None:
    """The newest checkpoint that passes `validate`, scanning backwards.

    Backwards because the interesting case is the crash: the newest stem is the one that was being
    written when the power went, and the answer must be the one before it — automatically, without
    anybody deleting a file by hand at 3 a.m.
    """
    for stem in reversed(list_checkpoints(directory)):
        if is_valid(stem):
            return stem
    return None


# ══ save ═════════════════════════════════════════════════════════════════════════════════════════
def save(stem: str | Path, *, model: nn.Module, step: int, epoch: int, lr: float,
         data_position: DataPosition, config_resolved: Mapping[str, Any],
         optimizer: torch.optim.Optimizer | None = None, ema: Any | None = None,
         rng: RngSnapshot | None = None, run_id: str = "", git_sha: str = "",
         git_dirty: bool = False, host: str = "", notes: str = "",
         curriculum: Mapping[str, Any] | None = None,
         lineage: Mapping[str, Any] | None = None,
         _fault_hook: Callable[[str], None] | None = None) -> Path:
    """Write `<stem>.pt`, `<stem>.meta.json`, `<stem>.done` atomically. Returns the stem.

    `_fault_hook(phase)` is called at each of `FAULT_PHASES` and exists so the `kill -9` test can be
    a real kill at a real point. Production passes `None`; nothing else may pass anything else.
    """
    stem = Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    pt, meta_path, done = _paths(stem)

    tensors: dict[str, Tensor] = {}
    for name, t in model.state_dict().items():
        if not isinstance(t, Tensor):
            raise CheckpointError(
                f"model.state_dict()[{name!r}] is a {type(t).__name__}, not a Tensor. The `.pt` is "
                "tensors-only so it can be read with weights_only=True; a non-tensor entry has to "
                "go in the meta instead.")
        tensors[_MODEL + name] = t.detach().cpu()
    if ema is not None:
        for name, t in ema.tensors().items():
            tensors[_EMA + name] = t.detach().cpu()
    opt_scalars: dict[str, Any] = {}
    opt_groups: list[dict[str, Any]] = []
    if optimizer is not None:
        opt_scalars, opt_groups = _flatten_optimizer(optimizer, tensors)

    meta = CheckpointMeta(
        schema=CKPT_SCHEMA, step=int(step), epoch=int(epoch), lr=float(lr),
        pt_sha256="",                                   # filled once the bytes exist
        data_position=data_position,
        rng=rng if rng is not None else RngSnapshot.capture(),
        config_resolved=json.loads(json.dumps(dict(config_resolved), sort_keys=True)),
        config_hash=_config_hash(dict(config_resolved)),
        ema_decay=None if ema is None else float(ema.decay),
        ema_n_updates=None if ema is None else int(ema.n_updates),
        opt_scalars=opt_scalars, opt_param_groups=opt_groups,
        run_id=run_id, git_sha=git_sha, git_dirty=bool(git_dirty), host=host,
        torch_version=torch.__version__,
        n_params=sum(p.numel() for p in model.parameters()),
        created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), notes=notes,
        curriculum=(None if curriculum is None
                    else json.loads(json.dumps(dict(curriculum), sort_keys=True))),
        lineage=None if lineage is None else json.loads(json.dumps(dict(lineage), sort_keys=True)))

    pt_tmp = pt.with_name(pt.name + ".tmp")
    meta_tmp = meta_path.with_name(meta_path.name + ".tmp")
    with open(pt_tmp, "wb") as fh:
        torch.save(tensors, fh)
        fh.flush()
        os.fsync(fh.fileno())
    _fire(_fault_hook, "after_pt_fsync")

    digest = sha256_file(pt_tmp)
    meta = dataclasses.replace(meta, pt_sha256=digest)
    _write_bytes(meta_tmp, (json.dumps(meta.as_dict(), indent=2, sort_keys=True) + "\n").encode())
    _fire(_fault_hook, "after_meta_fsync")

    os.replace(pt_tmp, pt)
    os.replace(meta_tmp, meta_path)
    _fire(_fault_hook, "after_replace")
    _fsync_dir(stem.parent)
    _fire(_fault_hook, "after_dir_fsync")

    _fire(_fault_hook, "before_done")
    # The marker goes through the same tmp+replace+fsync dance: a half-written `.done` whose 64 hex
    # characters got truncated to 40 would fail the comparison and condemn a good checkpoint.
    done_tmp = done.with_name(done.name + ".tmp")
    _write_bytes(done_tmp, (digest + "\n").encode())
    os.replace(done_tmp, done)
    _fsync_dir(stem.parent)
    _fire(_fault_hook, "after_done")
    return stem


def _paths(stem: Path) -> tuple[Path, Path, Path]:
    return (stem.with_name(stem.name + PT_SUFFIX),
            stem.with_name(stem.name + META_SUFFIX),
            stem.with_name(stem.name + DONE_SUFFIX))


def _fire(hook: Callable[[str], None] | None, phase: str) -> None:
    if hook is not None:
        hook(phase)


def _write_bytes(path: Path, data: bytes) -> None:
    with open(path, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())


def _fsync_dir(directory: Path) -> None:
    """The rung that survives every test and fails the power cut, so it is never optional."""
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _flatten_optimizer(opt: torch.optim.Optimizer,
                       tensors: dict[str, Tensor]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Split `opt.state_dict()` into tensors (into `tensors`) and JSON-able scalars.

    AdamW's per-parameter `step` is a 0-dim tensor on modern torch and a python float on older ones;
    both land somewhere sensible here, which is why the split is by `isinstance` rather than by a
    list of key names that would rot the first time torch changes a default.
    """
    sd = opt.state_dict()
    scalars: dict[str, Any] = {}
    for idx, entries in sd["state"].items():
        for key, value in entries.items():
            flat = f"{_OPT}{idx}/{key}"
            if isinstance(value, Tensor):
                tensors[flat] = value.detach().cpu()
            else:
                scalars[flat] = value
    groups: list[dict[str, Any]] = []
    for g in sd["param_groups"]:
        clean: dict[str, Any] = {}
        for k, v in g.items():
            if isinstance(v, Tensor):
                raise CheckpointError(
                    f"optimizer param group holds a tensor at {k!r} (torch's `capturable` mode does "
                    "this). It cannot go in the meta, and the meta is where param groups live.")
            clean[k] = list(v) if isinstance(v, tuple) else v
        groups.append(clean)
    return scalars, groups


# ══ load ═════════════════════════════════════════════════════════════════════════════════════════
def load(stem: str | Path, *, map_location: Any = "cpu") -> Loaded:
    """Validate, then read both halves. Never returns a checkpoint it could not vouch for."""
    stem = Path(stem)
    validate(stem)
    pt, meta_path, _ = _paths(stem)
    # `weights_only=True` is the whole reason the file is tensors-only. It is passed explicitly
    # rather than relied upon as a version default, because the default is what changed.
    tensors = torch.load(pt, map_location=map_location, weights_only=True)
    if not isinstance(tensors, dict) or not all(isinstance(v, Tensor) for v in tensors.values()):
        raise CorruptCheckpoint(f"{pt} is not a flat dict of tensors")
    meta = CheckpointMeta.from_dict(json.loads(meta_path.read_text(encoding="utf-8")))
    return Loaded(stem=stem, tensors=tensors, meta=meta)


def read_meta(stem: str | Path) -> CheckpointMeta:
    """Validate, then read the META half only — no tensors. For a refusal that must happen before
    752 MB is read (`--branch-from` under the parent's own run id), and for lineage lookups."""
    stem = Path(stem)
    validate(stem)
    _, meta_path, _ = _paths(stem)
    return CheckpointMeta.from_dict(json.loads(meta_path.read_text(encoding="utf-8")))


def restore(loaded: Loaded, *, model: nn.Module,
            optimizer: torch.optim.Optimizer | None = None, ema: Any | None = None,
            rng: bool = True) -> CheckpointMeta:
    """Apply a loaded checkpoint in place. Returns the meta so the caller can read `step`.

    Strict on the model's `state_dict` (`strict=True`) because a resumed run that quietly ignored an
    unexpected key would be training a different architecture from the one that produced the
    moments now sitting in the optimizer.
    """
    model.load_state_dict(_subset(loaded.tensors, _MODEL), strict=True)
    if ema is not None:
        ema.load_tensors(_subset(loaded.tensors, _EMA))
        if loaded.meta.ema_n_updates is not None:
            ema.n_updates = int(loaded.meta.ema_n_updates)
        if loaded.meta.ema_decay is not None and float(loaded.meta.ema_decay) != float(ema.decay):
            raise CheckpointError(
                f"EMA decay drift: checkpoint {loaded.meta.ema_decay}, configured {ema.decay}")
    if optimizer is not None:
        optimizer.load_state_dict(_unflatten_optimizer(loaded))
    if rng:
        loaded.meta.rng.restore()
    return loaded.meta


def _subset(tensors: Mapping[str, Tensor], prefix: str) -> dict[str, Tensor]:
    return {k[len(prefix):]: v for k, v in tensors.items() if k.startswith(prefix)}


def _unflatten_optimizer(loaded: Loaded) -> dict[str, Any]:
    state: dict[int, dict[str, Any]] = {}
    for flat, value in loaded.tensors.items():
        if not flat.startswith(_OPT):
            continue
        idx, key = flat[len(_OPT):].split("/", 1)
        state.setdefault(int(idx), {})[key] = value
    for flat, value in loaded.meta.opt_scalars.items():
        idx, key = flat[len(_OPT):].split("/", 1)
        state.setdefault(int(idx), {})[key] = value
    groups = []
    for g in loaded.meta.opt_param_groups:
        g = dict(g)
        # JSON has no tuples. AdamW unpacks `betas` positionally so a list would work, but a
        # `param_groups` that changes type across a resume is the kind of difference that surfaces
        # three modules away.
        if "betas" in g and isinstance(g["betas"], list):
            g["betas"] = tuple(g["betas"])
        groups.append(g)
    return {"state": state, "param_groups": groups}


# ══ config drift ═════════════════════════════════════════════════════════════════════════════════
def config_diff(old: Mapping[str, Any], new: Mapping[str, Any]) -> list[str]:
    """Human-readable `key: old -> new` lines over the two resolved configs, nested keys flattened."""
    flat_old, flat_new = _flatten(old), _flatten(new)
    lines: list[str] = []
    for key in sorted(set(flat_old) | set(flat_new)):
        a = flat_old.get(key, "<absent>")
        b = flat_new.get(key, "<absent>")
        if a != b:
            lines.append(f"  {key}: {a!r} -> {b!r}")
    return lines


def require_same_config(old: Mapping[str, Any], new: Mapping[str, Any]) -> None:
    """Raise `ConfigDrift` WITH THE DIFF if the resumed config is not the saved one.

    A hard error and not a warning. The whole value of a resumed run is that its two halves are one
    experiment; continuing under a changed `micro_batch` or a changed schedule produces a curve
    nobody can attribute, and a warning in a log nobody reads is how that happens.
    """
    lines = config_diff(old, new)
    if lines:
        raise ConfigDrift(
            "cannot resume: the config differs from the one that wrote this checkpoint.\n"
            + "\n".join(lines)
            + "\nStart a new run_id, or restore the config. Continuing would make one loss curve "
              "describe two experiments.")


#: The keys a `--branch-from` config may differ from its trunk in: the LR schedule's TAIL and the
#: run's length, and nothing else. `schedule_total_steps` / `derived.schedule_steps` is what a
#: cooldown re-targets (`T' = s + D`); `schedule_shape` / `decay_frac` / `decay_shape` turn a held
#: peak into a decay; `cooldown_beta2` is the decay's own beta2; `floor_lr` is where the decay
#: lands; `epochs` / `derived.total_steps` let a branch declare a different nominal length. The LR
#: PREFIX is checked separately (`scmd.train.loop.require_lr_prefix`), which is what makes changing
#: these admissible at all: a branch that reproduced the trunk's `lr(k)` for every k <= s differs
#: from a straight run of its own config only in which process computed the first s steps.
#: `peak_lr`, `warmup_steps`, `seed`, the batch, the data and the objective stay refused, because
#: the branch inherits a trajectory those produced.
BRANCH_ALLOWED: Final[tuple[str, ...]] = (
    "schedule_total_steps", "derived.schedule_steps", "schedule_shape", "decay_frac",
    "decay_shape", "cooldown_beta2", "floor_lr", "epochs", "derived.total_steps",
)


def require_branchable(old: Mapping[str, Any], new: Mapping[str, Any], *,
                       allowed: Iterable[str] = BRANCH_ALLOWED) -> list[str]:
    """`require_same_config` with a whitelist. Returns the (admitted) diff lines for the lineage.

    Raises `NotBranchable` WITH THE DIFF if any key outside `allowed` moved. `allowed` is a set of
    FLATTENED keys (`derived.schedule_steps`), the same spelling `config_diff` prints, so the
    refusal and the whitelist read in one vocabulary.
    """
    flat_old, flat_new = _flatten(old), _flatten(new)
    ok = set(allowed)
    admitted: list[str] = []
    refused: list[str] = []
    for key in sorted(set(flat_old) | set(flat_new)):
        a = flat_old.get(key, "<absent>")
        b = flat_new.get(key, "<absent>")
        if a == b:
            continue
        line = f"  {key}: {a!r} -> {b!r}"
        (admitted if key in ok else refused).append(line)
    if refused:
        raise NotBranchable(
            "cannot branch: the config differs from the trunk's in key(s) a branch may not move.\n"
            + "\n".join(refused)
            + ("\n(admitted, schedule-tail keys:\n" + "\n".join(admitted) + ")" if admitted else "")
            + f"\nA branch may differ only in {sorted(ok)}: it inherits the trunk's trajectory, "
              "so everything that produced that trajectory must be the same. Start a fresh run "
              "for anything else.")
    return admitted


def _flatten(obj: Mapping[str, Any], prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in obj.items():
        key = f"{prefix}{k}"
        if isinstance(v, Mapping):
            out.update(_flatten(v, key + "."))
        elif isinstance(v, (list, tuple)):
            out[key] = list(v)                      # JSON round-trips tuples to lists; normalise
        else:
            out[key] = v
    return out


# ══ retention ════════════════════════════════════════════════════════════════════════════════════
def prune(directory: str | Path, *, keep_last: int = 16, keep_steps: Sequence[int] = (),
          pin_first: int = 0, keep_all: bool = False) -> list[Path]:
    """Delete all but the newest `keep_last` checkpoints (plus any pinned steps). Returns what went.

    16 × 752 MB is the 12.3 GB the pilot tier is budgeted for. Pinned steps exist because §9's
    comparison wants the epoch-100 checkpoint AND `muennighoff2023scaling`'s best-epoch one for the
    AR arm, and the best epoch is not known until after it has been passed.

    `pin_first` is that requirement made unconditional: the earliest `n` checkpoints are exempt, so
    a best epoch chosen in hindsight is still on disk. Naming them by STEP would need the cadence,
    which `ckpt.every_steps = 0` resolves against a realised epoch count — so they are read off
    disk, and that is well-defined precisely BECAUSE they are exempt: the prefix never changes, at
    every call and across every resume. `keep_steps` still names steps explicitly and the two union.

    `keep_all` (V6, `ckpt.keep_all`) keeps EVERY checkpoint and is the only way to: `keep_last = 0`
    used to mean the same thing by the accident of an empty slice, undocumented and unvalidated, so
    a config that typo'd `retain = 0` kept 300 checkpoints without saying so. Now "keep everything"
    is a declared intent — `keep_last = 0` without `keep_all` is refused here, and `RunSpec.check`
    refuses the contradictory mixes (`keep_all` beside `keep_epochs` / `pin_first` / `retain > 0`)
    before a run starts. Step-keyed, so it is well-defined under `[curriculum]`, where "epoch" is not.
    """
    if keep_all:
        if keep_steps or pin_first:
            raise CheckpointError("prune(keep_all=True) beside keep_steps / pin_first: the pins are "
                                  "redundant under keep-all and a mix reads as two policies")
        return []
    if int(keep_last) <= 0:
        raise CheckpointError(
            f"prune(keep_last={keep_last}): zero would keep every checkpoint by the accident of an "
            "empty slice. Say so — keep_all=True (ckpt.keep_all = true) — or keep at least one.")
    stems = list_checkpoints(directory)
    keep_pinned = {int(s) for s in keep_steps}
    keep_pinned |= {_step_of(s) for s in stems[:max(int(pin_first), 0)]}
    doomed = [s for s in stems[:-keep_last] if _step_of(s) not in keep_pinned]
    for stem in doomed:
        for path in _paths(stem):
            path.unlink(missing_ok=True)
    return doomed


def _step_of(stem: Path) -> int:
    try:
        return int(stem.name.rsplit("_", 1)[1])
    except (IndexError, ValueError):
        return -1


__all__ = [
    "CKPT_SCHEMA",
    "DONE_SUFFIX",
    "FAULT_PHASES",
    "META_SUFFIX",
    "PT_SUFFIX",
    "CheckpointError",
    "BRANCH_ALLOWED",
    "CheckpointMeta",
    "ConfigDrift",
    "CorruptCheckpoint",
    "DataPosition",
    "IncompleteCheckpoint",
    "Loaded",
    "NotBranchable",
    "RngSnapshot",
    "config_diff",
    "is_valid",
    "latest_valid",
    "list_checkpoints",
    "load",
    "prune",
    "read_meta",
    "require_branchable",
    "require_same_config",
    "restore",
    "save",
    "stem_for",
    "validate",
]
