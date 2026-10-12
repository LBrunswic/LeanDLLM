"""The v5d gold oracle's Lean half: `scmdb rowcheck`, scmd-bench's check of a text as a database row.

LeanDLLM's own Lean tooling (the REPL, `scmd.lean.verify`) is pinned at the corpus_v2 toolchain.
corpus_v5d is pinned at v4.33.1, with mathlib `db584cd6` and FLT `aa2d8b34`. The only tool that
elaborates at that pin, and in each declaration's own scope, is the scmd-bench checkout that built
the database. So this module spawns that checkout's `python -m scmdb rowcheck <spec>`, which builds
`lean/scmd-oracle` against the same Lean and runs one worker per module, as its `elab` stage does
(capped scopes, one user slice of its own). The checkout and its spec are ARGUMENTS, never guessed.
A check against a different pin is a different measurement, and the result records which ran.

Nothing here decides a verdict: `scmd.data.view.oracle.judge` reads what this returns.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Sequence


class OracleError(RuntimeError):
    pass


def scmd_bench_commit(scmd_bench: str | Path) -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(scmd_bench), capture_output=True, text=True,
                       timeout=60)
    if r.returncode != 0:
        raise OracleError(f"{scmd_bench}: not a git checkout ({r.stderr.strip()[:200]})")
    return r.stdout.strip()


def rowcheck(requests: Sequence[dict], *, scmd_bench: str | Path, spec: str | Path, jobs: int = 4,
             cap_gb: int | None = None, heavy_cap_gb: int | None = None, slice_cap_gb: int | None = None,
             reserve_gb: int = 12, python: str | None = None,
             timeout_s: float | None = None,
             slice_name: str | None = None, request_timeout_s: float | None = None,
             max_respawns: int | None = None) -> tuple[list[dict], dict[str, Any]]:
    """Every request's `scmdb rowcheck` result, in request order, and the run's summary (with the
    checkout's commit and the spec it ran under). A cap left None is the spec's own elab cap, so a
    module that needed the heavy cap to build gets it here too. `slice_name` names the user slice
    every worker joins (scmd-bench's default, `scmdoracle.slice`, when None), so a caller can read
    its workers' CPU from that slice's own cgroup. `request_timeout_s` is scmd-bench's per-request
    wall-clock limit (K10, `--request-timeout-s`, branch exp/tree-print): a request with no verdict
    after that long is answered `timeout` and its module's other requests keep theirs. None (the
    default) passes no flag, so the command line is exactly what it was before the flag existed."""
    scmd_bench = Path(scmd_bench)
    if not (scmd_bench / "scmdb" / "rowcheck.py").exists():
        raise OracleError(f"{scmd_bench}: no scmdb/rowcheck.py (an scmd-bench checkout with the oracle)")
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH",)}
    env["PYTHONNOUSERSITE"] = "1"
    with tempfile.TemporaryDirectory(prefix="v5d-oracle-") as d:
        req, out = Path(d) / "requests.jsonl", Path(d) / "results.jsonl"
        req.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in requests), encoding="utf-8")
        argv = [python or sys.executable, "-m", "scmdb", "rowcheck", str(Path(spec).resolve()),
                "--requests", str(req), "--out", str(out), "--jobs", str(jobs), "--reserve-gb", str(reserve_gb)]
        for flag, v in (("--cap-gb", cap_gb), ("--heavy-cap-gb", heavy_cap_gb), ("--slice-cap-gb", slice_cap_gb),
                        ("--slice", slice_name), ("--request-timeout-s", request_timeout_s),
                        ("--max-respawns", max_respawns)):
            if v is not None:
                argv += [flag, str(v)]
        p = subprocess.run(argv, cwd=str(scmd_bench), env=env, capture_output=True, text=True,
                           timeout=timeout_s)
        if p.returncode != 0 or not out.exists():
            raise OracleError(f"scmdb rowcheck exited {p.returncode}:\n{p.stdout[-2000:]}\n{p.stderr[-3000:]}")
        results = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line.strip()]
        try:
            summary = json.loads(p.stdout[p.stdout.index("{"):])
        except ValueError:
            summary = {}
    if len(results) != len(requests):
        raise OracleError(f"{len(requests)} requests, {len(results)} results")
    summary.update({"scmd_bench": str(scmd_bench), "scmd_bench_commit": scmd_bench_commit(scmd_bench),
                    "spec": str(Path(spec).resolve())})
    return results, summary
