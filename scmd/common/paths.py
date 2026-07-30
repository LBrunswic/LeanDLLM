"""Host-selected path resolution. Nothing about the *environment* is derived from `__file__`.

THE BUG THIS FILE EXISTS TO PREVENT
───────────────────────────────────
The driver we vendor (`scmd/lean/repl.py`, from `LeanAI/benchmark/lean_repl.py`) derived every
path from `Path(__file__).resolve().parent.parent`:

    _REPO = _HERE.parent ;  _LIBRARY = _REPO / "library" ;  REPL_DIR = _REPO / "deps/tools/repl"

That works in exactly one repo layout. In LeanDLLM there is no sibling `library/` — mathlib lives
in another project's tree on the laptop and in a frozen copy on `/data` on node1, and the two hosts
disagree about every one of these paths. The sibling measurement scripts had the same problem in a
worse form: `final_budget.py` and `train_tok2.py` hardcode an absolute `ROOT` plus an `OUT` pointing
at a scratch directory that no longer exists.

THE PRINCIPLE
─────────────
*Anything that can change a measurement is a committed file whose sha256 is recorded in the run
row. Environment variables may only select which file.* So there are exactly two env vars in the
whole repo — `SCMD_HOST` and `SCMD_CONFIG_DIR` — and both only choose a TOML to read.

Resolution order, with NO silent default. An unknown host is a hard error that lists what it looked
for, because the alternative is a fallback that quietly points at the wrong mathlib:

    $SCMD_CONFIG_DIR/hosts/$SCMD_HOST.toml
    <repo>/config/hosts/$SCMD_HOST.toml
    <repo>/config/hosts/$(socket.gethostname()).toml
    -> HostConfigMissing

Note the one legitimate use of `__file__`: locating the *repo* (this module is in it, so that is
sound and host-independent). Locating the *data* is what must never work that way.

Validation reports EVERY failure at once. Being told "mathlib_root does not exist" three times in
a row, once per fix-and-rerun cycle, is the standard way a first-run setup wastes an afternoon.
"""

from __future__ import annotations

import os
import socket
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Mapping

ENV_HOST: Final[str] = "SCMD_HOST"
ENV_CONFIG_DIR: Final[str] = "SCMD_CONFIG_DIR"


class HostConfigMissing(FileNotFoundError):
    """No host TOML for this machine. Lists every path tried, so the fix is obvious."""


class PathValidationError(RuntimeError):
    """One or more configured paths are absent, of the wrong kind, or not writable.

    Aggregates every failure into one message on purpose — see the module docstring.
    """


def repo_root() -> Path:
    """The repository root. `__file__`-derived, which is sound: this module lives in the repo."""
    return Path(__file__).resolve().parent.parent.parent


def host_name() -> str:
    """`$SCMD_HOST` if set, else the machine's hostname.

    The override exists for tests (which point at `tests/fixtures/config`) and for running node1's
    configuration on another box deliberately. It is never used to paper over a missing TOML.
    """
    return os.environ.get(ENV_HOST) or socket.gethostname()


def _config_dirs() -> list[Path]:
    dirs: list[Path] = []
    if (override := os.environ.get(ENV_CONFIG_DIR)):
        dirs.append(Path(override))
    dirs.append(repo_root() / "config")
    return dirs


@dataclass(frozen=True)
class LeanConfig:
    """Where Lean, mathlib and the pinned REPL live on this host.

    `enabled=False` means the host genuinely cannot run the Lean tier. That is a *tier-selection*
    fact consumed by `conftest.py`, and it must never silently downgrade a Lean test to a pass —
    see the tier contract in `conftest.py`.
    """

    enabled: bool
    toolchain_bin: Path | None       # ~/.elan/bin — NOT on node1's non-interactive PATH
    library_root: Path | None        # the lake project holding lean-toolchain + lake-manifest.json
    mathlib_root: Path | None        # .../.lake/packages/mathlib
    mathlib_rev: str | None
    toolchain: str | None
    repl_dir: Path | None
    repl_commit: str | None
    repl_import_timeout_s: int = 900
    repl_cmd_timeout_s: int = 300
    repl_pool_train: int = 4
    repl_pool_solo: int = 8

    @property
    def repl_bin(self) -> Path | None:
        return None if self.repl_dir is None else self.repl_dir / ".lake" / "build" / "bin" / "repl"


@dataclass(frozen=True)
class GpuConfig:
    index: int = 0
    name: str = ""
    vram_gb: float = 0.0
    tiers_allowed: tuple[str, ...] = ()
    lock_path: Path | None = None
    intruder_poll_s: int = 60


@dataclass(frozen=True)
class HostConfig:
    """The resolved, validated view of one host. Frozen — nothing mutates it after load."""

    name: str
    role: str                        # "train" | "dev"
    source: Path                     # which TOML this came from; goes into every report
    data_root: Path
    lean: LeanConfig
    gpu: GpuConfig
    cpu_p_cores: str = ""
    cpu_e_cores: str = ""
    ram_gb: float = 0.0
    dashboard_bind: str = "127.0.0.1"
    dashboard_port: int = 8787
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False)

    # ── derived data locations. All under `data_root`, which is OUTSIDE the repo tree on both
    # hosts. That is structural, not conventional: `.gitignore` can be bypassed with `git add -f`,
    # a path that is not under the repo root cannot be committed at all.
    @property
    def corpus_root(self) -> Path:
        return self.data_root / "corpus"

    @property
    def shard_root(self) -> Path:
        return self.data_root / "shards"

    @property
    def cache_root(self) -> Path:
        return self.data_root / "cache"

    @property
    def runs_root(self) -> Path:
        return self.data_root / "runs"

    @property
    def metrics_db(self) -> Path:
        return self.data_root / "metrics.sqlite3"

    @property
    def locks_root(self) -> Path:
        return self.data_root / "locks"

    def run_dir(self, run_id: str) -> Path:
        return self.runs_root / run_id

    def is_train_host(self) -> bool:
        return self.role == "train"


def _as_path(v: Any, base: Path) -> Path:
    p = Path(str(v)).expanduser()
    return p if p.is_absolute() else (base / p)


def load_host_config(name: str | None = None) -> HostConfig:
    """Read, parse and shallow-validate this host's TOML. Does NOT touch the filesystem paths.

    Separated from `validate()` deliberately: a report generator or a `--help` needs the resolved
    table without requiring that `/data` be mounted.
    """
    host = name or host_name()
    tried: list[Path] = []
    for d in _config_dirs():
        candidate = d / "hosts" / f"{host}.toml"
        tried.append(candidate)
        if candidate.is_file():
            return _parse(candidate, host)
    raise HostConfigMissing(
        f"no host config for {host!r}. Tried:\n" + "\n".join(f"  {p}" for p in tried)
        + f"\nSet ${ENV_HOST} to an existing host, or add config/hosts/{host}.toml. "
        "There is no default on purpose: a fallback would silently point at the wrong mathlib."
    )


def _parse(path: Path, host: str) -> HostConfig:
    with path.open("rb") as fh:
        raw = tomllib.load(fh)

    home = Path.home()
    h = raw.get("host", {})
    paths = raw.get("paths", {})
    ln = raw.get("lean", {})
    gp = raw.get("gpu", {})
    dash = raw.get("dashboard", {})

    declared = h.get("name", host)
    if declared != host:
        raise ValueError(
            f"{path}: [host].name is {declared!r} but it was loaded as {host!r}. "
            "The file name and the declared name must agree, or a report will attribute "
            "measurements to the wrong machine."
        )

    if "data_root" not in paths:
        raise ValueError(f"{path}: [paths].data_root is required")

    lean = LeanConfig(
        enabled=bool(ln.get("enabled", False)),
        toolchain_bin=_as_path(ln["toolchain_bin"], home) if "toolchain_bin" in ln else None,
        library_root=_as_path(ln["library_root"], home) if "library_root" in ln else None,
        mathlib_root=_as_path(ln["mathlib_root"], home) if "mathlib_root" in ln else None,
        mathlib_rev=ln.get("mathlib_rev"),
        toolchain=ln.get("toolchain"),
        repl_dir=_as_path(ln["repl_dir"], home) if "repl_dir" in ln else None,
        repl_commit=ln.get("repl_commit"),
        repl_import_timeout_s=int(ln.get("repl_import_timeout_s", 900)),
        repl_cmd_timeout_s=int(ln.get("repl_cmd_timeout_s", 300)),
        repl_pool_train=int(ln.get("repl_pool_train", 4)),
        repl_pool_solo=int(ln.get("repl_pool_solo", 8)),
    )
    gpu = GpuConfig(
        index=int(gp.get("index", 0)),
        name=str(gp.get("name", "")),
        vram_gb=float(gp.get("vram_gb", 0.0)),
        tiers_allowed=tuple(gp.get("tiers_allowed", ())),
        lock_path=_as_path(gp["lock_path"], home) if "lock_path" in gp else None,
        intruder_poll_s=int(gp.get("intruder_poll_s", 60)),
    )
    return HostConfig(
        name=host,
        role=str(h.get("role", "dev")),
        source=path,
        data_root=_as_path(paths["data_root"], home),
        lean=lean,
        gpu=gpu,
        cpu_p_cores=str(h.get("cpu_p_cores", "")),
        cpu_e_cores=str(h.get("cpu_e_cores", "")),
        ram_gb=float(h.get("ram_gb", 0.0)),
        dashboard_bind=str(dash.get("bind", "127.0.0.1")),
        dashboard_port=int(dash.get("port", 8787)),
        raw=raw,
    )


def validate(cfg: HostConfig, *, require_lean: bool = False, require_data: bool = True) -> None:
    """Check the filesystem, reporting EVERY failure at once rather than the first.

    `require_lean` is passed by the Lean tier's session fixture: on a host whose config says
    `lean.enabled = true`, a missing REPL binary is an ERROR, not a skip. That asymmetry is the
    heart of the tier contract — a declared capability that is absent must fail loudly, because a
    skipped Lean test is exactly the evidence a commit claims to carry.
    """
    problems: list[str] = []

    if require_data:
        if not cfg.data_root.exists():
            problems.append(
                f"data_root {cfg.data_root} does not exist "
                f"(create it: mkdir -p {cfg.data_root})"
            )
        elif not cfg.data_root.is_dir():
            problems.append(f"data_root {cfg.data_root} is not a directory")
        elif not os.access(cfg.data_root, os.W_OK):
            problems.append(f"data_root {cfg.data_root} is not writable")

    if require_lean:
        ln = cfg.lean
        if not ln.enabled:
            problems.append(
                f"lean.enabled is false in {cfg.source} — this host is not configured to run the "
                "Lean tier, so a Lean test must be DESELECTED by tier, never skipped at runtime"
            )
        else:
            for label, p, kind in (
                ("lean.toolchain_bin", ln.toolchain_bin, "dir"),
                ("lean.library_root", ln.library_root, "dir"),
                ("lean.mathlib_root", ln.mathlib_root, "dir"),
                ("lean.repl_dir", ln.repl_dir, "dir"),
                ("lean.repl_bin", ln.repl_bin, "file"),
            ):
                if p is None:
                    problems.append(f"{label} is not set in {cfg.source}")
                elif kind == "dir" and not p.is_dir():
                    problems.append(f"{label} {p} is not a directory")
                elif kind == "file" and not p.is_file():
                    problems.append(
                        f"{label} {p} is missing. Build it:\n"
                        f"    git clone https://github.com/leanprover-community/repl "
                        f"{ln.repl_dir}\n"
                        f"    cd {ln.repl_dir} && git checkout {ln.repl_commit} && lake build\n"
                        f"  (master targets v4.33.0-rc1 and does NOT compile at v4.31.0)"
                    )

    if problems:
        raise PathValidationError(
            f"{len(problems)} path problem(s) for host {cfg.name!r} (config {cfg.source}):\n"
            + "\n".join(f"  - {p}" for p in problems)
        )


def ensure_data_layout(cfg: HostConfig) -> list[Path]:
    """Create the `/data` subtree. Returns what it made, for the bootstrap report."""
    made: list[Path] = []
    for p in (cfg.corpus_root, cfg.shard_root, cfg.cache_root,
              cfg.runs_root, cfg.locks_root):
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            made.append(p)
    return made
