"""Drains a `WorkQueue` on the host that owns the card. One job at a time, and it says what it did.

ONE AT A TIME, WITH NO CONCURRENCY KNOB
───────────────────────────────────────
node1 has one 4090 and the two R4 arms cannot co-reside (`configs/ar40m.toml` says so and
`GpuLease` enforces it). A parallel supervisor would therefore be a supervisor that is wrong about
the only resource that matters, and a `--jobs N` flag would be an invitation to make it wrong.
CPU-only work could in principle overlap, and deliberately does not: the Lean tier alone reached
71 GB of 94 at sixteen concurrent heavy files (S2), so "it's only CPU" is not a safety argument on
this box.

WHAT IT REFUSES
───────────────
  * A queue whose schema it does not know (`parse_queue`).
  * A job whose `timeout_s` is below 2x its declared `expected_minutes`, or (schema 2) a job that
    declares no duration or no source for it (`parse_queue`, X-043). `check` prints each job's
    timeout/expected ratio.
  * A GPU job when the lease is held — immediately, via `LOCK_EX | LOCK_NB`, never by waiting. The
    queue's waiting lives in the guard layer; see `queue.py`'s docstring for why that distinction
    is the one that keeps `GpuLease`'s design intact.
  * Starting any NEW job past the queue's horizon.
  * Continuing after a `on_fail = "stop"` job fails. The 2026-08-07 `Xid 79` is the case this is
    aimed at: relaunching onto a card that has fallen off the bus produces a second corpse and
    destroys the evidence of the first.

WHAT IT DOES NOT DO
───────────────────
It does not kill a running job at the horizon, it does not retry, and it does not decide anything
about R4. Retry is absent because every job here is either idempotent (an eval, a report) or a
multi-hour GPU run, and the second must never be restarted by a machine that cannot tell a crash
from a `--steps` cap. A morning human decides that, which is the whole shape of the hand-off.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import warnings
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from scmd.common.paths import HostConfig, load_host_config
from scmd.pm import jobs as jobs_mod
from scmd.pm.queue import (
    Decision,
    GuardContext,
    Job,
    JobStatus,
    OnFail,
    QueueDurationWarning,
    QueueError,
    WorkQueue,
    append_log,
    load_queue,
    next_runnable,
    results_from_log,
)
from scmd.train.metrics import utc_stamp

#: How often the guard layer is re-evaluated while nothing is runnable. 60 s against a night: the
#: cost is 600 store reads, and the benefit is that "the AR arm finished" is acted on within a
#: minute rather than within an hour of idle card.
POLL_S: Final[float] = 60.0


def resolve_argv(argv: Sequence[str]) -> list[str]:
    """A leading bare `python`/`python3` becomes THIS interpreter.

    node1 runs a conda env and a bare `python` resolves through whatever `PATH` the supervisor was
    started with — which, from a systemd unit or a detached `ssh` command, is not the env at all.
    The failure is silent and expensive: `scmd.eval` would import a torch that serves no
    interpreter, or none. The supervisor already IS running under the right python, so it hands its
    children the same one instead of asking them to find it.

    A queue may still name an absolute interpreter explicitly; only the bare word is rewritten.
    """
    out = list(argv)
    if out and out[0] in ("python", "python3"):
        out[0] = sys.executable
    return out


@dataclass(frozen=True)
class JobResult:
    job_id: str
    status: JobStatus
    returncode: int | None
    started_at: str
    ended_at: str
    duration_s: float
    log_path: str
    detail: str = ""


def _run_one(job: Job, *, repo_root: Path, log_dir: Path, cfg: HostConfig,
             dry_run: bool = False) -> JobResult:
    """Run one job to completion, capturing its output to a file rather than to this process.

    A file rather than a pipe read into memory: a `make` over mathlib emits hundreds of MB, and a
    supervisor that buffers its child's output is a supervisor that dies of it at 04:00.
    """
    started = time.time()
    log_path = log_dir / f"{job.id}.log"
    log_dir.mkdir(parents=True, exist_ok=True)
    cwd = Path(job.cwd) if job.cwd else repo_root

    if dry_run:
        return JobResult(job.id, JobStatus.OK, 0, utc_stamp(started), utc_stamp(),
                         0.0, str(log_path), detail="dry-run: not executed")

    env = dict(os.environ)
    # The one environment fact this box cannot be run without: a conda interpreter puts the user
    # site AHEAD of its own site-packages, and node1 still has an orphaned python3.13 tree there.
    env["PYTHONNOUSERSITE"] = "1"

    lease = None
    if job.needs_gpu:
        from scmd.train.daemon import GpuBusy, GpuLease
        lease = GpuLease.for_host(cfg, run_id=job.id, tier="pm-queue")
        try:
            lease.acquire()
        except GpuBusy as exc:
            # A HELD LEASE IS "NOT YET", NEVER "FAILED". Returned as BLOCKED — not terminal — so
            # `drain` leaves the job pending and retries it next poll. The lease itself still
            # REFUSES rather than waits (LOCK_NB); the waiting stays in the scheduler loop, which is
            # the layer this module's docstring says it belongs in.
            #
            # THIS WAS FAILED UNTIL 2026-09-13 AND IT COST NODE1 SIX HOURS. A `run_complete` guard
            # clears the moment the store logs the final step, but the trainer is still alive for
            # a few seconds writing its terminal checkpoint and holding the card. Eleven queued
            # eval jobs each tried the lease inside that window, each was refused, each was
            # recorded FAILED in ~0.3 s, and the supervisor exited with the card free and nothing
            # left to run. The trainer's own supervisor logged `ok` eight seconds later.
            return JobResult(job.id, JobStatus.BLOCKED, None, utc_stamp(started), utc_stamp(),
                             time.time() - started, str(log_path),
                             detail=f"GPU lease held: {exc}")
    try:
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(f"\n===== {job.id} @ {utc_stamp(started)} =====\n{job.shell_preview}\n\n")
            fh.flush()
            try:
                proc = subprocess.run(resolve_argv(job.argv), cwd=str(cwd), env=env, stdout=fh,
                                      stderr=subprocess.STDOUT, timeout=job.timeout_s,
                                      check=False)
                rc: int | None = proc.returncode
                status = JobStatus.OK if rc == 0 else JobStatus.FAILED
                detail = "" if rc == 0 else f"exit {rc}"
            except subprocess.TimeoutExpired:
                rc, status = None, JobStatus.TIMEOUT
                detail = f"exceeded timeout_s = {job.timeout_s:.0f}"
            except (OSError, ValueError) as exc:
                rc, status = None, JobStatus.FAILED
                detail = f"could not start: {exc}"
    finally:
        if lease is not None:
            lease.release()

    ended = time.time()
    return JobResult(job.id, status, rc, utc_stamp(started), utc_stamp(ended),
                     ended - started, str(log_path), detail=detail)


def _log_decisions(log_file: Path, queue: WorkQueue, decisions: Sequence[Decision],
                   seen: dict[str, str]) -> None:
    """Blocked-ness is logged on CHANGE only. A 60-second poll over a 12-hour night would otherwise
    write 720 identical `blocked` records per job, and the morning report would be unreadable at
    exactly the moment it matters most."""
    for d in decisions:
        key = f"{d.status.value}|{d.reason}"
        if seen.get(d.job_id) == key:
            continue
        seen[d.job_id] = key
        append_log(log_file, {"queue": queue.name, "job": d.job_id, "status": d.status.value,
                              "reason": d.reason})


class PlacementError(RuntimeError):
    """A queue was launched on a card it does not name. Raised before any job starts."""


def check_placement(queue: Any, cfg: Any, env: Mapping[str, str] | None = None) -> None:
    """Refuse a queue launched on the wrong card. Raises `PlacementError`; silent when undeclared.

    A card is selected by TWO environment variables and until now nothing checked either. Queue
    files are named for their card — `2026-08-31-ws5080-gpu1-telebag.toml` — and the launch line
    is a comment in the header that a human retypes:

        SCMD_HOST=ws-rtx5080-gpu1 CUDA_VISIBLE_DEVICES=1 python -m scmd.pm.supervisor run --queue ...

    Drop the second variable and every job in that file runs on card 0, takes card 0's lease, and
    records `ws-rtx5080-gpu1` as its host. The run does not fail; it succeeds against the wrong
    silicon and every artifact names a card the work did not touch. GAP-M7-008 is what makes that
    more than a labelling error — a contrast whose arms were supposed to share a card silently did
    not, and its delta is void without anything saying so.

    Seven cards is seven chances to mistype it, and it is silent in both directions.

    OPTIONAL, so the forty committed queue files are unaffected: a queue that declares neither
    field is not checked, exactly as before.
    """
    host_id = getattr(queue, "host_id", "")
    if host_id and host_id != cfg.name:
        raise PlacementError(
            f"{queue.source or queue.name}: declares host_id = {host_id!r} but this supervisor "
            f"resolved SCMD_HOST to {cfg.name!r}. Relaunch with SCMD_HOST={host_id}, or delete the "
            "declaration if this queue really is host-agnostic. Refusing rather than running: the "
            "jobs would succeed on the wrong card and every artifact would name this one.")
    want = getattr(queue, "cuda_visible_devices", "")
    if want:
        env = os.environ if env is None else env
        got = env.get("CUDA_VISIBLE_DEVICES")
        if got != want:
            raise PlacementError(
                f"{queue.source or queue.name}: declares cuda_visible_devices = {want!r} but the "
                f"environment has {got!r}. Relaunch with CUDA_VISIBLE_DEVICES={want}. Without the "
                "mask torch numbers the FIRST visible card 0, so this queue would run on a "
                "different GPU than the one it names while recording the one it names.")


def _lease_holder(cfg: HostConfig, job_id: str) -> str | None:
    """`None` when the card's lease is free, else the refusal text naming who holds it.

    A PROBE, not a wait: acquire under LOCK_NB and release at once. It exists so `drain` can tell
    "the card is still held" apart from "the job failed" before it logs anything — see `_run_one`'s
    BLOCKED branch for the six hours the conflation cost.
    """
    from scmd.train.daemon import GpuBusy, GpuLease
    probe = GpuLease.for_host(cfg, run_id=f"{job_id}-probe", tier="pm-queue-probe")
    try:
        probe.acquire()
    except GpuBusy as exc:
        return f"GPU lease held: {exc}"
    probe.release()
    return None


def drain(queue: WorkQueue, *, cfg: HostConfig, repo_root: Path, log_file: Path, log_dir: Path,
          poll_s: float = POLL_S, dry_run: bool = False,
          once: bool = False) -> dict[str, JobStatus]:
    """The loop. Returns the final `{job_id: status}` map."""
    # BEFORE the log line, before the lease, before anything is attempted: a queue on the wrong
    # card must not even record that it started there.
    check_placement(queue, cfg)
    results = results_from_log(log_file, queue_name=queue.name)
    if results:
        print(f"resuming: {len(results)} job(s) already terminal in the log", file=sys.stderr)
    seen_reasons: dict[str, str] = {}
    append_log(log_file, {"queue": queue.name, "event": "supervisor-start",
                          "host": cfg.name, "pid": os.getpid(), "until": queue.until,
                          "n_jobs": len(queue.jobs), "dry_run": dry_run})
    stopped = False
    while not stopped:
        with jobs_mod.store(cfg.metrics_db) as conn:
            views = jobs_mod.job_views(conn, same_host=True, host=cfg.name)
        ctx = GuardContext.from_jobs(time.time(), views)
        job, decisions = next_runnable(queue, results, ctx)
        for d in decisions:
            if d.status is JobStatus.SKIPPED:
                results[d.job_id] = JobStatus.SKIPPED
        _log_decisions(log_file, queue, decisions, seen_reasons)

        if job is None:
            outstanding = [j.id for j in queue.jobs
                           if not results.get(j.id, JobStatus.PENDING).is_terminal]
            if not outstanding or once:
                break
            time.sleep(poll_s)
            continue

        held = None if (dry_run or not job.needs_gpu) else _lease_holder(cfg, job.id)
        if held is not None:
            # Probed BEFORE the `running` line, so a card held for hours does not write a `running`
            # event every poll. `_run_one` keeps its own BLOCKED return as the backstop for the
            # few-millisecond window between this probe and its acquire.
            if seen_reasons.get(job.id) != held:
                seen_reasons[job.id] = held
                append_log(log_file, {"queue": queue.name, "job": job.id,
                                      "status": JobStatus.BLOCKED.value, "reason": held})
                print(f"[{utc_stamp()}] {job.id}: waiting — {held}", file=sys.stderr)
            if once:
                break
            time.sleep(poll_s)
            continue

        print(f"[{utc_stamp()}] {job.id}: {job.title}", file=sys.stderr)
        append_log(log_file, {"queue": queue.name, "job": job.id, "status": "running",
                              "title": job.title, "argv": list(job.argv),
                              "needs_gpu": job.needs_gpu})
        res = _run_one(job, repo_root=repo_root, log_dir=log_dir, cfg=cfg, dry_run=dry_run)
        if res.status is JobStatus.BLOCKED:
            # Not recorded in `results`: the job stays pending and `next_runnable` offers it again.
            # Logged on CHANGE only, like every other blocked reason, so a card held for twelve
            # hours is one log line and not 720.
            if seen_reasons.get(job.id) != res.detail:
                seen_reasons[job.id] = res.detail
                append_log(log_file, {"queue": queue.name, "job": job.id,
                                      "status": JobStatus.BLOCKED.value, "reason": res.detail})
                print(f"[{utc_stamp()}] {job.id}: waiting — {res.detail}", file=sys.stderr)
            if once:
                break
            time.sleep(poll_s)
            continue
        results[job.id] = res.status
        seen_reasons.pop(job.id, None)
        append_log(log_file, {"queue": queue.name, "job": job.id, "status": res.status.value,
                              "returncode": res.returncode, "duration_s": round(res.duration_s, 3),
                              "started_at": res.started_at, "ended_at": res.ended_at,
                              "log": res.log_path, "detail": res.detail})
        print(f"[{utc_stamp()}] {job.id}: {res.status.value}"
              + (f" — {res.detail}" if res.detail else ""), file=sys.stderr)
        if not res.status.is_success and job.on_fail is OnFail.STOP:
            for j in queue.jobs:
                if not results.get(j.id, JobStatus.PENDING).is_terminal:
                    results[j.id] = JobStatus.CANCELLED
                    append_log(log_file, {"queue": queue.name, "job": j.id,
                                          "status": JobStatus.CANCELLED.value,
                                          "reason": f"{job.id} failed with on_fail=stop"})
            stopped = True
        if once:
            break
    append_log(log_file, {"queue": queue.name, "event": "supervisor-stop",
                          "results": {k: v.value for k, v in sorted(results.items())}})
    return results


def cmd_run(args: argparse.Namespace) -> int:
    cfg = load_host_config(args.host or None)
    queue = load_queue(args.queue)
    repo_root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[2]
    pm_root = cfg.data_root / "pm"
    log_file = Path(args.log) if args.log else pm_root / "queue-log.jsonl"
    log_dir = Path(args.log_dir) if args.log_dir else pm_root / "logs"
    results = drain(queue, cfg=cfg, repo_root=repo_root, log_file=log_file, log_dir=log_dir,
                    poll_s=args.poll_s, dry_run=args.dry_run, once=args.once)
    bad = sorted(k for k, v in results.items()
                 if v in (JobStatus.FAILED, JobStatus.TIMEOUT))
    print(f"\n{len(results)} job(s): "
          + ", ".join(f"{k}={v.value}" for k, v in sorted(results.items())), file=sys.stderr)
    return 1 if bad else 0


def cmd_check(args: argparse.Namespace) -> int:
    """Parse and schedule-dry-run without executing anything. This is what a 22:00 hand-off runs
    before walking away, and it is the difference between a bad queue costing ten seconds and
    costing a night."""
    # X-043's legacy warnings are printed below, beside the job they name; Python's own copy of the
    # same line would only print it twice.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", QueueDurationWarning)
        queue = load_queue(args.queue)
    print(f"{queue.source}: schema {queue.schema}, {len(queue.jobs)} job(s), "
          f"horizon {queue.until}")
    ctx = GuardContext(now=time.time())
    if queue.host_id or queue.cuda_visible_devices:
        print(f"  placement: host_id={queue.host_id or '(any)'} "
              f"cuda_visible_devices={queue.cuda_visible_devices or '(unchecked)'}")
    if args.live:
        cfg = load_host_config(args.host or None)
        # THE 22:00 CHECK IS WHERE A PLACEMENT MISTAKE IS CHEAP. Refusing here costs ten seconds;
        # the same refusal at `run` costs whatever the queue was going to do overnight, and NOT
        # refusing at all costs the attribution of every artifact it writes.
        check_placement(queue, cfg)
        with jobs_mod.store(cfg.metrics_db) as conn:
            ctx = GuardContext.from_jobs(time.time(),
                                         jobs_mod.job_views(conn, same_host=True, host=cfg.name))
    # A job whose guard is satisfied but whose dependencies have not run is NOT ready, and printing
    # it as READY is how a 22:00 check reads as "four jobs will start" when one will. `next_runnable`
    # is the authority on what may start; this replays it against an empty result set so `check`
    # and `run` can never disagree about the order.
    runnable, _ = next_runnable(queue, {}, ctx)
    for j in queue.jobs:
        ok, why = j.guard.evaluate(ctx)
        gpu = " [gpu]" if j.needs_gpu else ""
        dep = f" after={list(j.after)}" if j.after else ""
        if j.id == (runnable.id if runnable else None):
            mark = "FIRST"
        elif ok and not j.after:
            mark = "READY"
        else:
            mark = "BLOCK"
        print(f"  {mark}  {j.id}{gpu}{dep}  {j.title}")
        print(f"         guard: {why}")
        if j.after:
            print(f"         deps : {list(j.after)} — none has run in this dry check")
        print(f"         argv : {j.shell_preview}")
        # X-043: the margin is printed at 22:00 so nobody has to form the product at 03:00.
        if j.expected_minutes:
            print(f"         time : expected {j.expected_minutes:g} min, timeout {j.timeout_s:g} s "
                  f"= {j.timeout_ratio:.2f}x  (source: {j.expected_minutes_source})")
        else:
            print(f"         time : timeout {j.timeout_s:g} s, NO declared duration "
                  f"(legacy schema {queue.schema})")
    for w in queue.warnings:
        print(f"WARNING: {w}")
    if runnable is None:
        print("\nnothing would start right now.")
    else:
        print(f"\nfirst to start: {runnable.id}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m scmd.pm.supervisor", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="", help="host config name; default: this machine")
    sub = ap.add_subparsers(dest="cmd", required=True)

    rn = sub.add_parser("run", help="drain the queue")
    rn.add_argument("--queue", required=True)
    rn.add_argument("--log", default="", help="default: $data_root/pm/queue-log.jsonl")
    rn.add_argument("--log-dir", default="", help="default: $data_root/pm/logs")
    rn.add_argument("--repo-root", default="")
    rn.add_argument("--poll-s", type=float, default=POLL_S)
    rn.add_argument("--dry-run", action="store_true",
                    help="schedule and log, execute nothing")
    rn.add_argument("--once", action="store_true",
                    help="one pass, no polling — for a cron-driven cadence")
    rn.set_defaults(fn=cmd_run)

    ck = sub.add_parser("check", help="parse + evaluate guards, execute nothing")
    ck.add_argument("--queue", required=True)
    ck.add_argument("--live", action="store_true", help="evaluate guards against the real store")
    ck.set_defaults(fn=cmd_check)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    try:
        return int(args.fn(args))
    except QueueError as exc:
        print(f"queue refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
