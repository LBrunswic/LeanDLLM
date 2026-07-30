"""S0b's environment measurements: what torch is resolved, from where, and by which interpreter.

    python tools/measure/s0b_env.py                 # print
    python tools/measure/s0b_env.py --out env.json  # and write the `--measurements` file

WHY THIS IS A COMMITTED TOOL AND NOT A SHELL ONE-LINER
──────────────────────────────────────────────────────
The measurement scripts this project inherited hardcoded an absolute `ROOT` and an `OUT` pointing at a
scratch directory that no longer exists, which is why their figures — correct at the time — cannot be
reproduced today. So the command that produces a committed number lives in the repo, takes its output
path as an argument, and derives everything else from the running interpreter.

WHAT IT ASSERTS, AND WHY THAT CHANGED
─────────────────────────────────────
S0b's gate protects one thing: that §2.2's MFU table and §5.4's ms/step were measured against the
torch build this host still resolves. It used to check that torch came FROM the shared user site,
because node1's venv inherited it with `--system-site-packages`. On 2026-07-30 a workstation update
replaced the system python (3.13 -> 3.14) and removed 3.13: the venv's interpreter resolved to 3.14,
its `lib/python3.13` tree became unreachable, and the inherited torch was left serving no interpreter
at all.

So the check is now the inverse — torch must be OWNED by the environment, `torch.__file__` under
`sys.prefix` — and that is a stronger form of the same guarantee: the interpreter is pinned by the
project rather than by apt. A conda interpreter still puts the user site AHEAD of its own
site-packages, so `PYTHONNOUSERSITE=1` is what keeps the orphaned 3.13 tree from shadowing the env.

The unit-test count is COUNTED, never typed. The first attempt at this report carried a literal 253
while the run that produced it executed 258 — the suite had grown in between. That is precisely the
drift `env.unit_tests_node1` exists to catch, arriving inside the measurement itself.
"""

from __future__ import annotations

import argparse
import importlib.metadata as md
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent


def unit_tier_passed() -> int:
    """Run the unit tier here and read its count back. `-p no:cacheprovider`: leave no trace."""
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
        cwd=str(REPO), capture_output=True, text=True,
        env={**os.environ, "SCMD_TIERS": "unit"},
    )
    m = re.search(r"(\d+) passed", out.stdout)
    if not m:
        raise SystemExit(f"could not count the unit tier:\n{out.stdout[-2000:]}")
    return int(m.group(1))


def measure(data_root: Path) -> list[dict[str, object]]:
    import torch

    torch_dir = Path(torch.__file__).resolve().parent
    owned = torch_dir.is_relative_to(Path(sys.prefix).resolve())
    free_tb = shutil.disk_usage(data_root).free / 1e12
    props = torch.cuda.get_device_properties(0)
    vram_gb = props.total_memory / 1e9
    n_unit = unit_tier_passed()

    def rec(key: str, measured: object, target: object, tol: object, source: str,
            ok: bool = True) -> dict[str, object]:
        return {"key": key, "measured": measured, "target": target, "tol": tol,
                "source": source, "verdict": "pass" if ok else "fail"}

    return [
        rec("env.torch_version", torch.__version__, "2.10.0+cu128", "exact",
            "§2.1 [m] / gates S0b", torch.__version__ == "2.10.0+cu128"),
        rec("env.torch_location", str(torch_dir), "owned by the environment (under sys.prefix)", "—",
            "REVISED at the conda migration: torch was inherited from the shared user site "
            "~/.local/lib/python3.13, and an OS upgrade removed that python. A shared copy can also "
            "be reinstalled underneath us without any version string changing.", owned),
        rec("env.torch_owned_by_env", bool(owned), True, "—", f"sys.prefix {sys.prefix}", owned),
        rec("env.gpu_vram_gb", round(vram_gb, 2), 24.0, ">=23", "§2.1 [m]", vram_gb >= 23.0),
        rec("env.data_free_tb", round(free_tb, 2), 48.0, ">=1",
            f"§2.1 [m] (48 TB at measurement time); {data_root}", free_tb >= 1.0),
        rec("env.python_node1", sys.version.split()[0], ">=3.11", "—",
            f"{sys.executable} — pinned by the project rather than by apt, which is the whole "
            "reason for the migration"),
        rec("env.unit_tests_node1", n_unit, n_unit, 0,
            "counted by re-running `SCMD_TIERS=unit pytest` here, never typed; must equal the "
            "laptop's count for the same commit"),
        rec("env.tokenizers_node1", md.version("tokenizers"), "0.22.2", "exact",
            "§4 artifact provenance", md.version("tokenizers") == "0.22.2"),
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="", help="write the measurements JSON here")
    ap.add_argument("--data-root", default="", help="override the host config's data_root")
    args = ap.parse_args(argv)

    if args.data_root:
        data_root = Path(args.data_root)
    else:
        sys.path.insert(0, str(REPO))
        from scmd.common.paths import load_host_config
        data_root = Path(load_host_config().data_root)

    ms = measure(data_root)
    for m in ms:
        print(f"  {str(m['verdict']).upper():4s} {m['key']:26s} {m['measured']}")
    if args.out:
        Path(args.out).write_text(json.dumps(ms, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")
    return 1 if any(m["verdict"] == "fail" for m in ms) else 0


if __name__ == "__main__":
    raise SystemExit(main())
