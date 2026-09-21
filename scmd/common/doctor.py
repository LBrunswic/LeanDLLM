"""`python -m scmd.common.doctor` — the resolved environment, in one screen.

This is the first thing any bug report should include. Every field here has, at least once, been the
actual cause of a wrong number rather than a crash: which host TOML was selected, which torch was
resolved and from where, whether the REPL binary exists at the pinned revision, and which test tiers
this machine is allowed to attest.

It never raises on a missing dependency — the point is to REPORT the environment, including a broken
one. Exit code is non-zero if anything required is missing, so it is usable as a preflight check.
"""

from __future__ import annotations

import os
import platform
import shutil
import socket
import subprocess
import sys
from pathlib import Path

from scmd.common import schemas
from scmd.common.paths import (ENV_CONFIG_DIR, ENV_HOST, HostConfigMissing, load_host_config,
                               repo_root)

OK, BAD, WARN = "  ok ", " FAIL", " warn"


def _line(status: str, label: str, value: object = "") -> None:
    print(f"[{status}] {label:<26} {value}")


def _probe_torch() -> tuple[bool, str]:
    """Version, device, and — as important — WHERE torch was resolved from.

    The location is not a curiosity. node1's torch used to be inherited from the shared user site
    (`~/.local/lib/python3.13/site-packages`), which two other projects also consume; an in-place
    reinstall there is invisible to a version string and would silently invalidate every throughput
    figure in whitepaper §2.2/§5.4. It is now owned by the project's conda env, and this reports which
    of the two actually won — a conda interpreter puts the user site AHEAD of its own site-packages,
    so the old copy can still shadow the new one whenever `PYTHONNOUSERSITE` is unset.
    """
    try:
        import torch
    except ImportError as exc:
        return False, f"not importable ({exc})"
    bits = [torch.__version__]
    if torch.version.cuda:
        bits.append(f"cuda {torch.version.cuda}")
    try:
        if torch.cuda.is_available():
            p = torch.cuda.get_device_properties(0)
            bits.append(f"{p.name} {p.total_memory / 1e9:.1f} GB sm_{p.major}{p.minor}")
        else:
            bits.append("cuda unavailable")
    except Exception as exc:  # noqa: BLE001 — a doctor must survive a broken driver
        bits.append(f"cuda probe failed: {exc}")
    owned = Path(torch.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    bits.append(f"from {torch.__file__}")
    if not owned:
        bits.append(f"NOT owned by this environment ({sys.prefix}) — a shared copy can be "
                    "reinstalled underneath us without any version changing")
    return owned, " · ".join(bits)


def main(argv: list[str] | None = None) -> int:
    problems = 0
    repo = repo_root()

    print("── scmd doctor ─────────────────────────────────────────────────────────────────")
    _line(OK, "hostname", socket.gethostname())
    _line(OK, "python", f"{platform.python_version()} @ {sys.executable}")
    _line(OK, "repo", repo)
    _line(OK, f"${ENV_HOST}", os.environ.get(ENV_HOST, "(unset — using hostname)"))
    _line(OK, f"${ENV_CONFIG_DIR}", os.environ.get(ENV_CONFIG_DIR, "(unset)"))
    _line(OK, "$SCMD_TIERS", os.environ.get("SCMD_TIERS", "(unset — defaults to unit,cpu)"))
    # Unset PYTHONHASHSEED means `set` iteration order varies run to run and host to host. Nothing
    # in the data path may iterate a set: §7.2's claim is that the per-epoch instance is
    # reproducible, and a set iteration in distractor assembly silently makes it not.
    hs = os.environ.get("PYTHONHASHSEED")
    _line(OK if hs == "0" else WARN, "$PYTHONHASHSEED",
          hs or "(unset — set it to 0 for reproducible set order)")
    # POLARITY REVERSED 2026-07-30, and the reason is worth keeping. This used to be BAD-if-set,
    # because node1's venv was built with `--system-site-packages` and inherited torch from
    # `~/.local/lib/python3.13`; setting it made torch vanish. node1 now runs a conda env that owns
    # its torch, and a conda interpreter puts the user site AHEAD of the env's own site-packages —
    # so leaving it unset lets the ORPHANED 3.13 user site (left behind when the system python moved
    # to 3.14) shadow the env. The invariant was never about the variable; it is about which torch
    # wins, which `_probe_torch` now checks directly.
    nus = os.environ.get("PYTHONNOUSERSITE")
    in_conda = os.environ.get("CONDA_PREFIX") or "conda" in sys.prefix
    _line(WARN if (in_conda and not nus) else OK, "$PYTHONNOUSERSITE",
          (nus or "(unset)") + ("  — set it to 1 in a conda env, or the user site shadows it"
                                if in_conda and not nus else ""))

    print()
    try:
        cfg = load_host_config()
    except HostConfigMissing as exc:
        _line(BAD, "host config", str(exc).splitlines()[0])
        print(f"\n{exc}")
        return 1
    _line(OK, "host config", cfg.source)
    _line(OK, "role", cfg.role)
    _line(OK, "cpu p/e cores", f"{cfg.cpu_p_cores or '?'} / {cfg.cpu_e_cores or '?'}")
    _line(OK, "ram_gb", cfg.ram_gb)

    d_ok = cfg.data_root.is_dir() and os.access(cfg.data_root, os.W_OK)
    _line(OK if d_ok else BAD, "data_root", f"{cfg.data_root}"
          + ("" if d_ok else "  (missing or not writable)"))
    problems += 0 if d_ok else 1
    if d_ok:
        du = shutil.disk_usage(cfg.data_root)
        _line(OK, "data_root free", f"{du.free / 1e12:.2f} TB of {du.total / 1e12:.2f} TB")
    for label, p in (("corpus", cfg.corpus_root), ("shards", cfg.shard_root),
                     ("runs", cfg.runs_root), ("metrics db", cfg.metrics_db)):
        _line(OK if p.exists() else WARN, f"  {label}",
              f"{p}{'' if p.exists() else '  (not created yet)'}")

    # ── the two checks a TRAINING host must pass, and they were a warning and an absence ────────
    # A host whose `tiers_allowed` names a tier may run a training arm, and an arm on a host
    # missing either of these dies in about fifteen SECONDS. Measured on `ws-rtx5080-top`,
    # 2026-09-06: twelve arms lost to `tokenizers` (which `doctor` reported as `warn`) and twelve
    # more to `env_names_v1.tsv` (which `doctor` did not look at), across two launch cycles.
    # `doctor` exiting 0 was the reason both were read past.
    trains = bool(cfg.gpu.tiers_allowed)
    names_tsv = cfg.data_root / "lean" / "env_names_v1.tsv"
    has_names = names_tsv.is_file()
    # `lean/`-PREFIXED BUT NOT THE LEAN TOOLCHAIN: a 37 MB TSV of names, no oleans, no REPL. A
    # Lean-DISABLED host still needs it, because `scmd.data.cli._name_pool` checks the randomised
    # slot names against the whole public name table and a pool built against nothing would
    # collide silently. `ws-rtx4090` has `lean.enabled = false` and this file, necessarily.
    _line(OK if has_names else (BAD if trains else WARN), "  env_names_v1.tsv",
          f"{names_tsv}" + ("" if has_names else
                            "  (ABSENT — every training arm on this host dies at the name pool)"))
    if trains and not has_names:
        problems += 1

    print()
    ln = cfg.lean
    _line(OK if ln.enabled else WARN, "lean.enabled", ln.enabled)
    if ln.enabled:
        for label, p, kind in (("toolchain_bin", ln.toolchain_bin, "dir"),
                               ("library_root", ln.library_root, "dir"),
                               ("mathlib_root", ln.mathlib_root, "dir"),
                               ("repl_dir", ln.repl_dir, "dir"),
                               ("repl_bin", ln.repl_bin, "file")):
            good = p is not None and (p.is_dir() if kind == "dir" else p.is_file())
            _line(OK if good else BAD, f"lean.{label}", p or "(unset)")
            problems += 0 if good else 1
        _line(OK, "lean.mathlib_rev", ln.mathlib_rev)
        if ln.mathlib_rev != schemas.PINNED_MATHLIB_REV:
            _line(BAD, "  vs PINNED_MATHLIB_REV", schemas.PINNED_MATHLIB_REV)
            problems += 1
        # The pinned revision is asserted rather than documented: `master` targets v4.33.0-rc1 and
        # does not compile at v4.31.0, so a silent drift shows up as a confusing Lean error.
        if ln.repl_dir and ln.repl_dir.is_dir():
            try:
                rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                                     cwd=str(ln.repl_dir), capture_output=True,
                                     text=True, timeout=30).stdout.strip()
            except (OSError, subprocess.TimeoutExpired):
                rev = "?"
            match = bool(rev) and (schemas.PINNED_REPL_COMMIT.startswith(rev)
                                   or rev.startswith(schemas.PINNED_REPL_COMMIT))
            _line(OK if match else BAD, "repl revision",
                  f"{rev} (pinned {schemas.PINNED_REPL_COMMIT})")
            problems += 0 if match else 1
        if ln.mathlib_root and ln.mathlib_root.is_dir():
            build = ln.mathlib_root / ".lake" / "build" / "lib"
            n = sum(1 for _ in build.rglob("*.olean")) if build.is_dir() else 0
            _line(OK if n > 8000 else BAD, "mathlib oleans", f"{n} (expect ~8176)")
            problems += 0 if n > 8000 else 1
        _line(OK, "repl pool train/solo", f"{ln.repl_pool_train} / {ln.repl_pool_solo}")

    print()
    ok, detail = _probe_torch()
    _line(OK if ok else WARN, "torch", detail)
    for mod in ("numpy", "tokenizers", "pytest"):
        try:
            m = __import__(mod)
            _line(OK, mod, getattr(m, "__version__", "?"))
        except ImportError:
            # `tokenizers` IS A HARD REQUIREMENT ON A TRAINING HOST, not a nice-to-have.
            # `ShardSource.from_host` calls `LeanTokenizer.from_artifact` before the first step, so
            # a host that declares a tier and cannot import it has arms that die at start-up. The
            # other two stay warnings: `numpy` has a pure fallback path and `pytest` is not needed
            # to run an arm at all.
            fatal = trains and mod == "tokenizers"
            _line(BAD if fatal else WARN, mod,
                  "not importable" + ("  (REQUIRED: this host declares training tiers)"
                                      if fatal else ""))
            if fatal:
                problems += 1

    print()
    g = cfg.gpu
    _line(OK, "gpu", f"{g.name or '?'} · {g.vram_gb} GB · index {g.index}")
    # Keeping this list short is what stops a well-meaning `--tier pilot40m` on the laptop from
    # producing a throughput number that looks comparable to node1's.
    _line(OK, "tiers_allowed", ", ".join(g.tiers_allowed) or "(none)")
    _line(OK, "dashboard", f"{cfg.dashboard_bind}:{cfg.dashboard_port}")

    print()
    _line(OK, "schema versions",
          f"shard {schemas.SHARD_SCHEMA} · config {schemas.CONFIG_SCHEMA} · "
          f"metric {schemas.METRIC_SCHEMA} · ckpt {schemas.CKPT_SCHEMA}")
    _line(OK, "budget", f"K={schemas.K_MAX} Lp={schemas.LP} Lt={schemas.LT} Ly={schemas.LY}")

    print("────────────────────────────────────────────────────────────────────────────────")
    if problems:
        print(f"{problems} problem(s). A stage that needs one of these tiers will ERROR rather "
              "than skip — that is deliberate.")
        if trains:
            print("This host declares training tiers "
                  f"({', '.join(cfg.gpu.tiers_allowed)}), so a problem above is not advisory: an "
                  "arm launched here dies in seconds and takes its queue slot with it.")
    else:
        print("no problems.")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
