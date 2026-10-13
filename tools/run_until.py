"""Run a command until it ends, a wall-clock deadline passes, or a STOP file appears.

    python tools/run_until.py --deadline 2026-10-15T14:30:00Z --stop-file /data/scmd/pm/x.STOP \
        --rss-log /data/scmd/pm/x.rss.json -- python -m scmd.train.run --config … --resume

WHY. `scmd.pm.supervisor` has `until` (no NEW job starts after it) and a per-job `timeout_s`, but
nothing that stops a RUNNING job at a horizon someone else needs the card for, and no STOP file an
operator can touch. A 100-epoch run checkpoints at every epoch end (`ckpt.every_steps = 0`), so
stopping it loses at most one epoch and `--resume` continues from the last one: this wrapper turns
that into a clean, bounded handover. It also records the job's peak host RSS (the process tree's
summed VmRSS), which the orchestrator needs to place a GPU job beside node1's CPU tenants.

On a deadline or STOP it sends SIGTERM to the child's process group, waits `--grace-s`, then
SIGKILL. Exit codes: the child's own on a natural end; 75 (EX_TEMPFAIL, "resume later") when it was
stopped. Stdlib only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

EX_STOPPED = 75


def _utc(s: str) -> float:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def _tree_pss_kb(root: int) -> int:
    """Summed Pss (kB) of `root` and every descendant (`smaps_rollup`): shared pages counted once,
    in proportion. This is the figure to place a job by. Summed VmRSS over-counts a compiled run's
    ~33 inductor workers, which share their libraries: on 2026-10-13 the tree smoke read 19.22 GB
    summed RSS against 5.23 GB PSS and 5.92 GB cgroup memory (tt-diag-smoke)."""
    total = 0
    for pid in _tree_pids(root):
        try:
            for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
                if line.startswith("Pss:"):
                    total += int(line.split()[1])
                    break
        except OSError:
            pass
    return total


def _tree_pids(root: int) -> list[int]:
    kids: dict[int, list[int]] = {}
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            ppid = int((p / "stat").read_text().rsplit(")", 1)[1].split()[1])
        except (OSError, IndexError, ValueError):
            continue
        kids.setdefault(ppid, []).append(int(p.name))
    out, todo = [], [root]
    while todo:
        pid = todo.pop()
        out.append(pid)
        todo.extend(kids.get(pid, []))
    return out


def _tree_rss_kb(root: int) -> int:
    """Summed VmRSS (kB) of `root` and every descendant, from /proc. Over-counts shared pages; kept
    for continuity with the first logs, read `peak_pss_gb` instead."""
    kids: dict[int, list[int]] = {}
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            ppid = int((p / "stat").read_text().rsplit(")", 1)[1].split()[1])
        except (OSError, IndexError, ValueError):
            continue
        kids.setdefault(ppid, []).append(int(p.name))
    total, todo = 0, [root]
    while todo:
        pid = todo.pop()
        todo.extend(kids.get(pid, []))
        try:
            for line in Path(f"/proc/{pid}/status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    total += int(line.split()[1])
                    break
        except OSError:
            pass
    return total


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--deadline", required=True, help="UTC stamp, e.g. 2026-10-15T14:30:00Z")
    ap.add_argument("--stop-file", required=True)
    ap.add_argument("--rss-log", default="")
    ap.add_argument("--poll-s", type=float, default=30.0)
    ap.add_argument("--grace-s", type=float, default=120.0)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        ap.error("no command after --")
    deadline = _utc(a.deadline)
    stop = Path(a.stop_file)
    if time.time() >= deadline or stop.exists():
        print(f"run_until: not starting — deadline passed or {stop} exists", flush=True)
        return EX_STOPPED
    child = subprocess.Popen(cmd, start_new_session=True)
    try:
        return _guard(child, a, deadline, stop)
    except BaseException:
        # Whatever ends the guard ends the child: an unguarded trainer is the one outcome this
        # wrapper exists to prevent.
        if child.poll() is None:
            os.killpg(child.pid, signal.SIGKILL)
        raise


def _guard(child: subprocess.Popen, a: argparse.Namespace, deadline: float, stop: Path) -> int:
    peak, peak_pss, why = 0, 0, ""
    while True:
        try:
            rc = child.wait(timeout=a.poll_s)
            break
        except subprocess.TimeoutExpired:
            pass
        peak = max(peak, _tree_rss_kb(child.pid))
        peak_pss = max(peak_pss, _tree_pss_kb(child.pid))
        if a.rss_log:
            # A log that cannot be written must never take the guard down with it: an exception here
            # would end this process and leave the child running unguarded past the deadline (the
            # 2026-10-13 ws-rtx4090 queue pointed at a directory that host does not have).
            try:
                Path(a.rss_log).parent.mkdir(parents=True, exist_ok=True)
                Path(a.rss_log).write_text(json.dumps({
                    "peak_pss_gb": round(peak_pss / 1048576, 3),
                    "peak_rss_gb": round(peak / 1048576, 3),
                    "note": "read peak_pss_gb; summed RSS over-counts shared pages",
                    "pid": child.pid, "at": time.time()}))
            except OSError as exc:
                print(f"run_until: rss log not written ({exc}); the guard keeps running", flush=True)
        why = "deadline" if time.time() >= deadline else ("stop_file" if stop.exists() else "")
        if why:
            print(f"run_until: {why} — SIGTERM to process group {child.pid}", flush=True)
            os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=a.grace_s)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
            rc = EX_STOPPED
            break
    print(f"run_until: exit {rc} ({why or 'natural end'}); peak host PSS "
          f"{peak_pss / 1048576:.2f} GB (summed RSS {peak / 1048576:.2f} GB)", flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
