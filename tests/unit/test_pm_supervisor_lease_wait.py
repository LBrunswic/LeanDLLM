"""A held GPU lease is "not yet", never "failed" — the defect that idled node1 for six hours.

2026-09-13: a `run_complete` guard cleared the instant the trainer logged its final step, while the
trainer was still alive writing its terminal checkpoint and holding the card. Eleven queued eval
jobs each tried the lease inside that window, each was recorded FAILED in ~0.3 s, and the supervisor
exited with nothing left to run. The trainer's own supervisor logged `ok` eight seconds later.

These tests hold a real `flock` on a real lock file — the same primitive `GpuLease` uses — rather
than mocking the lease, because what was wrong was the supervisor's reading of a real refusal.
"""
from __future__ import annotations

import contextlib
import fcntl
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.pm import supervisor as sup
from scmd.pm.queue import JobStatus, parse_queue


def _queue(marker: Path) -> str:
    return f'''schema = 2
name = "lease-wait"
created_at = "2026-09-13T00:00:00.000Z"
until = "2099-01-01T00:00:00.000Z"

[[job]]
id = "draw"
title = "a GPU job that must wait for the card"
needs_gpu = true
timeout_s = 60
expected_minutes = 0.5
expected_minutes_source = "test fixture: a one-line python -c, no card"
on_fail = "continue"
argv = ["{sys.executable}", "-c", "open({str(marker)!r}, 'w').write('ran')"]
'''


@pytest.fixture
def env(tmp_path, monkeypatch):
    lock = tmp_path / "gpu0.lock"
    cfg = SimpleNamespace(name="testhost", metrics_db=tmp_path / "m.sqlite3", source="test",
                          gpu=SimpleNamespace(lock_path=lock, index=0), data_root=tmp_path)
    monkeypatch.setattr(sup.jobs_mod, "store", lambda _db: contextlib.nullcontext(None))
    monkeypatch.setattr(sup.jobs_mod, "job_views", lambda *_a, **_k: ())
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
    marker = tmp_path / "ran"
    q = parse_queue(_queue(marker), source="test")
    log = tmp_path / "log.jsonl"
    return SimpleNamespace(cfg=cfg, lock=lock, marker=marker, q=q, log=log, tmp=tmp_path)


def _hold(lock: Path) -> int:
    lock.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock), os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return fd


def _drain(e):
    return sup.drain(e.q, cfg=e.cfg, repo_root=e.tmp, log_file=e.log, log_dir=e.tmp,
                     poll_s=0.0, once=True)


def _events(log: Path):
    return [json.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()]


def test_a_held_lease_leaves_the_job_pending_rather_than_failed(env):
    fd = _hold(env.lock)
    try:
        results = _drain(env)
    finally:
        os.close(fd)
    assert "draw" not in results, f"a held lease was recorded as terminal: {results}"
    assert not env.marker.exists()
    ev = [e for e in _events(env.log) if e.get("job") == "draw"]
    assert [e["status"] for e in ev] == ["blocked"], ev
    assert "GPU lease held" in ev[0]["reason"]


def test_the_job_runs_on_the_next_pass_once_the_lease_is_free(env):
    fd = _hold(env.lock)
    try:
        _drain(env)
    finally:
        os.close(fd)                           # the trainer exits
    results = _drain(env)
    assert results.get("draw") is JobStatus.OK
    assert env.marker.read_text() == "ran"


def test_a_long_hold_logs_one_blocked_line_and_no_running_lines(env):
    """Probed before the `running` event, so a card held for hours is one line, not one per poll."""
    fd = _hold(env.lock)
    try:
        for _ in range(3):
            _drain(env)
    finally:
        os.close(fd)
    statuses = [e["status"] for e in _events(env.log) if e.get("job") == "draw"]
    assert "running" not in statuses
    assert "failed" not in statuses


def test_a_restarted_supervisor_does_not_read_the_wait_as_a_terminal_result(env):
    fd = _hold(env.lock)
    try:
        _drain(env)
    finally:
        os.close(fd)
    # `results_from_log` is what a relaunch resumes from; `blocked` must not be terminal there.
    assert "draw" not in sup.results_from_log(env.log, queue_name=env.q.name)
