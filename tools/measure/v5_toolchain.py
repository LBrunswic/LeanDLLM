#!/usr/bin/env python3
"""Probe the v4.33.1 REPL, and write the payload `scmd.report.cli s40-gate` reads.

    python tools/measure/v5_toolchain.py --repl-dir /data/scmd/tools/repl-v4.33.1 \
                                         --workspace /data/scmd/lean/library-v4.33.1/flt

WHY A SEPARATE TOOL RATHER THAN A BRANCH IN THE EMITTER. `scmd/report/` is M6 and may not spawn
`lake`/`lean`/`repl` — M1 is the only module that talks to Lean, and `s40-gate` would be the first
report module to break that. `[S27]`'s eval rows already arrive as files from `tools/measure/` for
the same reason, so this is the established shape rather than a new one.

NOT A GATE (WR-45). Nothing under `tools/measure/` can satisfy a `required_measurement`. This tool
produces evidence; `scmd.report.cli s40-gate` is the pass that can emit a row from it.

THE THREE CONJUNCTS, AND WHY IT IS NOT ONE BOOLEAN. `toolchain.v5_repl_builds` is worthless as
"a binary exists": a REPL that cannot import Mathlib is useless to S42, and one that imports
Mathlib but not `P2M.Util` fails all 29,511 `P2M/Sol` files — caveats §2 measured that dependency
at 29,511 of 29,511, which makes it the row's business and not a detail. So the probe reports the
three separately and the emitter conjoins them, rather than collapsing them here where a later
reader could not see which one failed.

THE PIN IS A PAIR. leanprover-community/repl has NO v4.33.1 commit — it goes v4.33.0 (`bbeedf3`)
straight to v4.34.0-rc1 — so the v5 REPL is `bbeedf3` with its `lean-toolchain` bumped one line.
`repl_commit` alone would name a tree that does not reproduce this binary, so the local patch is
reported beside it and `[S40.thresholds]` pins both halves.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


def _git_short(repo: Path) -> str:
    try:
        out = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=30)
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def probe(repl_dir: Path, workspace: Path, toolchain_bin: Path, timeout_s: int) -> dict:
    """Send three commands to the REPL and report what each did, separately."""
    binary = repl_dir / ".lake" / "build" / "bin" / "repl"
    out: dict = {
        "repl_dir": str(repl_dir),
        "repl_commit": _git_short(repl_dir),
        "repl_toolchain": (repl_dir / "lean-toolchain").read_text(encoding="utf-8").strip()
        if (repl_dir / "lean-toolchain").is_file() else "",
        "workspace": str(workspace),
        "binary_exists": binary.is_file(),
        "answers": False,
        "imports_mathlib": False,
        "imports_p2m_util": False,
    }
    if not binary.is_file():
        return out

    env_path = f"{toolchain_bin}:{Path().resolve()}"
    # One session, three commands: a trivial elaboration, then the two imports. `lake env` is what
    # supplies LEAN_PATH — never assembled by hand (`scmd/lean/repl.py:270` makes the same point).
    script = (
        '{"cmd": "theorem scmd_s40_probe : 1 + 1 = 2 := rfl"}\n\n'
        '{"cmd": "import Mathlib"}\n\n'
        '{"cmd": "import Mathlib\\nimport P2M.Util"}\n\n'
    )
    t0 = time.time()
    try:
        res = subprocess.run(
            ["lake", "env", str(binary)], input=script, capture_output=True, text=True,
            cwd=str(workspace), timeout=timeout_s,
            env={**__import__("os").environ, "PATH": f"{toolchain_bin}:" + __import__("os").environ.get("PATH", "")},
        )
    except subprocess.TimeoutExpired:
        out["error"] = f"timeout after {timeout_s}s"
        return out
    out["wall_s"] = round(time.time() - t0, 1)
    out["returncode"] = res.returncode
    # Each reply is one JSON object. A reply carrying no `messages` of severity `error` is a
    # success; `env` alone is not enough, because an erroring command still returns an env.
    replies, buf = [], ""
    for line in res.stdout.splitlines():
        buf += line
        if not line.strip():
            continue
        try:
            replies.append(json.loads(buf)); buf = ""
        except json.JSONDecodeError:
            buf += "\n"
    def _clean(i: int) -> bool:
        if i >= len(replies):
            return False
        msgs = replies[i].get("messages") or []
        return not any(m.get("severity") == "error" for m in msgs)
    out["n_replies"] = len(replies)
    out["answers"] = _clean(0)
    out["imports_mathlib"] = _clean(1)
    out["imports_p2m_util"] = _clean(2)
    if res.returncode != 0:
        out["stderr_tail"] = res.stderr[-2000:]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repl-dir", required=True)
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--toolchain-bin", default="/home/maxbrain/.elan/bin")
    ap.add_argument("--timeout-s", type=int, default=1800)
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    payload = probe(Path(a.repl_dir), Path(a.workspace), Path(a.toolchain_bin), a.timeout_s)
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"wrote {a.out}", file=sys.stderr)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
