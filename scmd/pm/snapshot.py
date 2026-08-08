"""One line an hour, so that "what changed this week" becomes a query instead of an archaeology.

WHY A SERIES AT ALL, WHEN EVERYTHING HERE IS ALREADY DERIVABLE
─────────────────────────────────────────────────────────────
It is derivable, and only in principle. The metric store holds every step but nothing about the
*management* state; `reports/` holds the management state but only at the instants a stage was
emitted; git holds both but reconstructing "what was the ETA at 03:00" means checking out a commit
and re-running a query against a store that has since moved on. None of that happens at 09:00.

So this appends a small, flat record every hour. It is the cheapest thing that makes the fourth
slice — evolution — a lookup: two lines an hour apart answer "did the ETA slip", two lines a week
apart answer "what went red".

APPEND-ONLY JSONL, FOR `metrics.jsonl`'S REASON
──────────────────────────────────────────────
One JSON object per line, flushed and fsync'd, never rewritten. The failure mode being defended
against is the one that already happened on this box: the machine goes down mid-write, and the
record of the hours before it is what says whether anything was wrong. A rewritten file loses that;
an appended one loses at most its last line, and `read_history` skips a torn line rather than
refusing the file.

WHAT IT DELIBERATELY DOES NOT RECORD
────────────────────────────────────
No loss curves, no per-step anything, no thresholds. The metric store is already the authority for
the first two and `gates.toml` for the third, and a snapshot that copied them would be a second
place for them to be wrong. What is here is exactly what has no other home: the derived operational
state (liveness, ETA) and the derived management counts.

Roughly 1 KB an hour — 9 MB a year — which is why the cadence is hourly and not per-minute.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

from scmd.common.paths import load_host_config
from scmd.pm import jobs as jobs_mod
from scmd.pm.registers import Portfolio
from scmd.train.metrics import utc_stamp

#: Bumped when a field changes meaning, so a reader that spans a change can tell which shape it has
#: rather than silently averaging two of them.
SNAPSHOT_SCHEMA: Final[int] = 1


def _git(root: Path, *args: str) -> str:
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                             timeout=15, check=False)
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def build(*, host_name: str = "", root: Path | None = None,
          db_path: Path | None = None, same_host: bool = True) -> dict[str, Any]:
    """The record. Pure enough to test: every input is a path or a flag."""
    cfg = load_host_config(host_name or None)
    repo = root or Path(__file__).resolve().parents[2]
    db = db_path or cfg.metrics_db

    runs: list[dict[str, Any]] = []
    comps: list[dict[str, Any]] = []
    store_error = ""
    try:
        with jobs_mod.store(db) as conn:
            for v in jobs_mod.job_views(conn, same_host=same_host, host=cfg.name):
                runs.append({
                    "run_id": v.run_id, "arm": v.arm, "tier": v.tier, "state": v.state.value,
                    "basis": v.basis.value, "step": v.step, "target": v.target_steps,
                    "epoch": v.epoch, "heartbeat_age_s": (round(v.heartbeat_age_s, 1)
                                                          if v.heartbeat_age_s is not None else None),
                    "step_ms": (round(v.eta.step_ms, 2) if v.eta.step_ms else None),
                    "eta_finish_at": v.eta.finish_at,
                    "eta_s": (round(v.eta.seconds_remaining) if v.eta.seconds_remaining else None),
                    "loss": v.last_loss, "vram_peak_gb": v.vram_peak_gb,
                })
            comps = [{"name": c["name"], "verdict": c["verdict"]}
                     for c in jobs_mod.comparisons(conn)]
    except FileNotFoundError as exc:
        # A host with no store is a fact worth recording, not a reason to write nothing: the
        # snapshot for the hour the disk was unmounted is exactly the row a later reader wants.
        store_error = str(exc)

    p = Portfolio.load(repo)
    return {
        "schema": SNAPSHOT_SCHEMA,
        "at": utc_stamp(),
        "host": cfg.name,
        "git_head": _git(repo, "rev-parse", "HEAD"),
        "git_branch": _git(repo, "rev-parse", "--abbrev-ref", "HEAD"),
        "git_dirty": bool(_git(repo, "status", "--porcelain")),
        "store_error": store_error,
        "runs": runs,
        "comparisons": comps,
        "portfolio": {
            "stages": len(p.stages),
            "green": sum(1 for s in p.stages if s.status.lower() == "green"),
            "red": len(p.red_stages),
            "failing_rows": len(p.failing_measurements),
            "issues": len(p.issues),
            "live_issues": len(p.live_issues),
            "findings": len(p.findings),
            "open_findings": len(p.open_findings),
            "unreported_stages": [c.stage for c in p.unreported],
        },
    }


def append(path: Path | str, record: dict[str, Any]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, sort_keys=True, ensure_ascii=False)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def read_history(path: Path | str) -> tuple[dict[str, Any], ...]:
    """Oldest first. A torn last line is skipped, not raised on — see the module docstring."""
    p = Path(path)
    if not p.exists():
        return ()
    out: list[dict[str, Any]] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return tuple(out)


def cmd_snapshot(args: argparse.Namespace) -> int:
    cfg = load_host_config(args.host or None)
    rec = build(host_name=args.host, same_host=not args.off_host)
    out = Path(args.out) if args.out else cfg.data_root / "pm" / "history.jsonl"
    if args.stdout:
        print(json.dumps(rec, indent=2, sort_keys=True))
        return 0
    append(out, rec)
    live = [r["run_id"] for r in rec["runs"] if r["state"] in ("running", "stalled")]
    print(f"{rec['at']} -> {out} ({len(rec['runs'])} run(s), "
          f"live: {', '.join(live) or 'none'})", file=sys.stderr)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m scmd.pm.snapshot", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="", help="host config name; default: this machine")
    ap.add_argument("--out", default="", help="default: $data_root/pm/history.jsonl")
    ap.add_argument("--stdout", action="store_true", help="print the record, append nothing")
    ap.add_argument("--off-host", action="store_true",
                    help="do not check PIDs — set when snapshotting another host's store")
    ap.set_defaults(fn=cmd_snapshot)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
