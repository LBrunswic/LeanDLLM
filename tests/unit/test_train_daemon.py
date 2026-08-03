"""S12's supervision — the lock that survives `kill -9`, the poll that cannot stop the run, and the
`ExecStopPost` clause that makes a stale status mean something.

WHY THE LOCK TESTS SPAWN REAL PROCESSES
`flock` is per open-file-description and kernel-released on process death, and both of those are
properties of the *kernel*, not of this module. A mocked lock would test that the mock was written to
agree with the code under test. So the contended case is a real second interpreter holding the lock,
and the killed case is a real `SIGKILL` — which is also the case that matters, because a trainer
almost never exits politely.

WHY `finalize` IS TESTED ON ITS SECOND CALL
`Restart=on-failure` with `StartLimitBurst=3` means `ExecStopPost` can fire three times for one run
id. The FIRST verdict is the true one; a later clean shutdown must not rewrite `killed` as
`finished`. Idempotence here is not tidiness, it is the difference between "this run was OOM-killed"
and "this run completed".

The systemd units get structural tests rather than a lint, because two of the plan's caveats are
about a directive being in the wrong place: `AllowedCPUs=` silently does nothing where `cpuset` is
not delegated, and `StartLimitBurst=` in `[Service]` is parsed as an unknown key so the limit does
not exist. Both fail open — the unit starts, and the property is simply absent.
"""

from __future__ import annotations

import configparser
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Final

import pytest

from scmd.train import daemon as D
from scmd.train.metrics import MetricStore, RunProvenance

REPO: Final[Path] = Path(__file__).resolve().parent.parent.parent
UNITS: Final[Path] = REPO / "deploy" / "systemd"

#: A child that takes the lock, says so, and then blocks forever. `flock` is inherited by nothing
#: here and released by the kernel when the process dies, which is the whole property under test.
_HOLDER: Final[str] = """
import fcntl, os, sys, time
sys.path.insert(0, {repo!r})
from scmd.train.daemon import GpuLease
lease = GpuLease({lock!r}, run_id="squatter", arm="scmd", tier="pilot40m")
lease.acquire()
print("held", flush=True)
time.sleep(600)
"""


@pytest.fixture
def lock(tmp_path) -> Path:
    return tmp_path / "locks" / "gpu0.lock"


@pytest.fixture
def store(tmp_path):
    st = MetricStore(tmp_path / "metrics.sqlite3", runs_root=tmp_path / "runs")
    try:
        yield st
    finally:
        st.close()


def _prov(run_id: str = "pilot40m-scmd-t") -> RunProvenance:
    return RunProvenance(run_id=run_id, arm="scmd", tier="pilot40m", corpus_id="9831f3a0501bc66a",
                         config_hash="cfg0", tokenizer_id="ms16k", shard_manifest_sha="sha0",
                         git_sha="a" * 40, git_dirty=False, host="node1")


# ══ the lease ════════════════════════════════════════════════════════════════════════════════════
def test_the_lock_and_the_lease_are_two_files(lock):
    """The lock stays zero bytes. Writing the document into it would let a reader without the lock
    catch a truncated file mid-rewrite — and the reader is the dashboard."""
    with D.GpuLease(lock, run_id="r1", arm="scmd", tier="pilot40m"):
        assert lock.is_file() and lock.stat().st_size == 0
        doc = D.read_lease(lock)
        assert doc is not None and doc.run_id == "r1" and doc.pid == os.getpid()
        assert doc.released_at is None and doc.acquired_at
    assert D.read_lease(lock).released_at is not None


def test_lease_status_reports_free_then_held_then_free(lock):
    assert D.lease_status(lock)["state"] == "free"
    with D.GpuLease(lock, run_id="r1"):
        assert D.lease_status(lock)["state"] == "held"
    assert D.lease_status(lock)["state"] == "free"


def test_acquiring_twice_from_one_object_is_refused(lock):
    lease = D.GpuLease(lock, run_id="r1")
    lease.acquire()
    try:
        with pytest.raises(D.DaemonError, match="already held"):
            lease.acquire()
    finally:
        lease.release()


def test_releasing_a_lease_that_was_never_taken_is_a_no_op(lock):
    """The normal caller is a `finally` that cannot know whether `acquire` got that far."""
    D.GpuLease(lock, run_id="r1").release()
    assert not lock.exists()


def test_the_lease_registers_the_holder_in_the_store(lock, store):
    with D.GpuLease(lock, run_id="r1", arm="ar", tier="ar40m", store=store, host="node1"):
        row = store.lease("gpu0")
        assert row["run_id"] == "r1" and row["host"] == "node1" and row["released_at"] is None
        assert row["pid"] == os.getpid()
    assert store.lease("gpu0")["released_at"] is not None


def test_attach_run_names_the_holder_after_the_id_exists(lock, store):
    """The lease is taken before the model is built — so for a few seconds nobody knows the run id.

    A lease that never learned it leaves `GpuBusy` unable to name the holder, which is the only thing
    that message is for: the useful reactions are "kill that run" and "wait for it", and both need
    to know which run it is.
    """
    with D.GpuLease(lock, arm="scmd", tier="pilot40m", store=store, host="node1") as lease:
        assert D.read_lease(lock).run_id == ""
        lease.attach_run("pilot40m-scmd-20260803T000000Z-deadbeef-cafe1234")
        assert D.read_lease(lock).run_id.startswith("pilot40m-scmd-")
        assert store.lease("gpu0")["run_id"].startswith("pilot40m-scmd-")
        assert "pilot40m-scmd-" in D.read_lease(lock).describe()


def test_for_host_refuses_a_host_config_with_no_lock_path(tmp_path):
    """There is no default path: a lease at a path this process invented would exclude nothing,
    because the other trainer would invent a different one."""
    from scmd.common.paths import GpuConfig, HostConfig, LeanConfig

    cfg = HostConfig(name="x", role="dev", source=tmp_path / "x.toml", data_root=tmp_path,
                     lean=LeanConfig(False, None, None, None, None, None, None, None),
                     gpu=GpuConfig(lock_path=None))
    with pytest.raises(D.DaemonError, match="lock_path"):
        D.GpuLease.for_host(cfg)


@pytest.mark.cpu_int
def test_a_second_trainer_is_refused_immediately_and_the_holder_is_named(lock):
    """node1 has ONE card. The second trainer must fail fast and loudly, never share and never wait.

    The message has to name the holder, because the only useful reactions are "kill that run" and
    "wait for it" and both need to know which run it is.
    """
    lock.parent.mkdir(parents=True, exist_ok=True)
    child = subprocess.Popen([sys.executable, "-c",
                              _HOLDER.format(repo=str(REPO), lock=str(lock))],
                             stdout=subprocess.PIPE, text=True)
    try:
        assert child.stdout is not None and child.stdout.readline().strip() == "held"
        t0 = time.perf_counter()
        with pytest.raises(D.GpuBusy) as excinfo:
            D.GpuLease(lock, run_id="mine").acquire()
        assert time.perf_counter() - t0 < 2.0, "the refusal must be immediate, not a wait"
        assert "squatter" in str(excinfo.value) and "pilot40m" in str(excinfo.value)
        assert D.lease_status(lock)["state"] == "held"
    finally:
        child.kill()
        child.wait(timeout=30)


@pytest.mark.cpu_int
def test_the_kernel_releases_the_lock_when_the_holder_is_killed_and_the_lease_reads_stale(lock):
    """WHY `flock` AND NOT A PID FILE. A trainer almost never exits politely — it is OOM-killed, or
    `systemctl kill`ed, or dies with the machine. The kernel drops the lock either way, so nobody
    ever has to decide whether a lock file "looks abandoned". The document, which the dead process
    could not update, is what makes that visible as `stale` rather than as `free`."""
    lock.parent.mkdir(parents=True, exist_ok=True)
    child = subprocess.Popen([sys.executable, "-c",
                              _HOLDER.format(repo=str(REPO), lock=str(lock))],
                             stdout=subprocess.PIPE, text=True)
    assert child.stdout is not None and child.stdout.readline().strip() == "held"
    os.kill(child.pid, signal.SIGKILL)
    assert child.wait(timeout=30) == -signal.SIGKILL

    status = D.lease_status(lock)
    assert status["state"] == "stale", "a killed holder leaves a lease nothing released"
    assert status["lease"]["run_id"] == "squatter" and status["holder_alive"] is False
    with D.GpuLease(lock, run_id="next"):     # and the card is genuinely available again
        assert D.lease_status(lock)["state"] == "held"


# ══ the intruder poll ════════════════════════════════════════════════════════════════════════════
def test_compute_apps_parses_the_csv_and_skips_rows_with_no_accounting(monkeypatch):
    """`[N/A]` appears on cards without per-process accounting. Dropping the row is right; letting a
    `ValueError` out of a 60 s poll would take down a 57-hour run for a formatting quirk."""
    out = subprocess.CompletedProcess(
        [], 0, stdout="1234, ollama, 8192\n77, python, 11450\n99, weird, [N/A]\n", stderr="")
    monkeypatch.setattr(D.shutil, "which", lambda n: "/usr/bin/nvidia-smi")
    monkeypatch.setattr(D.subprocess, "run", lambda *a, **k: out)
    apps = D.compute_apps(0)
    assert [a.pid for a in apps] == [1234, 77]
    assert apps[0].vram_mb == 8192.0 and apps[0].name == "ollama"


def test_nvidia_smi_absent_is_none_and_not_an_empty_list(monkeypatch):
    """`None` and `[]` are different observations. Returning `[]` when the tool is missing reports a
    clean card on a host that cannot see one."""
    monkeypatch.setattr(D.shutil, "which", lambda n: None)
    assert D.compute_apps(0) is None


def test_foreign_excludes_our_own_pids():
    apps = [D.GpuProcess(1, "python", 100.0), D.GpuProcess(2, "ollama", 8000.0)]
    assert [p.pid for p in D.foreign(apps, own_pids=[1])] == [2]
    assert D.foreign(apps, own_pids=[1, 2]) == []


def test_a_foreign_pid_is_reported_once_and_again_only_when_it_doubles(monkeypatch):
    """Deduplication is not an optimisation. One row per poll over 57 hours is 3,420 rows that bury
    the handful that mean something — and an `ollama` idling at 200 MB then holding 8 GB is two
    different events with one pid, so growth past 2x has to re-report."""
    seq: list[list[D.GpuProcess]] = [
        [D.GpuProcess(4242, "ollama", 200.0)],
        [D.GpuProcess(4242, "ollama", 210.0)],
        [D.GpuProcess(4242, "ollama", 8192.0)],
        [D.GpuProcess(4242, "ollama", 8192.0)],
    ]
    monkeypatch.setattr(D, "compute_apps", lambda idx, **kw: seq.pop(0))
    seen: list[D.GpuProcess] = []
    watch = D.IntruderWatch(on_intruder=seen.append, own_pids=lambda: (os.getpid(),))
    for _ in range(4):
        watch.tick()
    assert [round(p.vram_mb) for p in seen] == [200, 8192]
    assert watch.n_reported == 2


def test_the_poll_reports_an_unavailable_probe_once_and_then_goes_quiet(monkeypatch):
    monkeypatch.setattr(D, "compute_apps", lambda idx, **kw: None)
    notices: list[int] = []
    watch = D.IntruderWatch(on_intruder=lambda p: None, on_unavailable=lambda: notices.append(1))
    for _ in range(5):
        watch.tick()
    assert notices == [1], "a 'cannot see the card' event per minute hides the one that matters"


def test_a_poll_thread_that_raises_enqueues_and_stops_rather_than_killing_the_run(monkeypatch):
    """A supervisor thread must never take down the run it supervises, and must never touch the
    store: `MetricStore` has one connection and `sqlite3` enforces `check_same_thread=True`, so a
    write from here would raise at the FIRST intruder — hour 40 of 57, the exact moment the record
    has to work. The thread enqueues; `pump` writes."""
    def explode(idx, **kw):
        raise RuntimeError("nvidia-smi went away")

    monkeypatch.setattr(D, "compute_apps", explode)
    errors: list[tuple[str, BaseException]] = []
    watch = D.IntruderWatch(on_intruder=lambda p: None, interval_s=0.01,
                            on_error=lambda n, e: errors.append((n, e)))
    watch.start()
    watch.join(timeout=5)
    assert not watch.is_alive() and isinstance(watch.error, RuntimeError)
    assert [n for n, _ in errors] == ["scmd-intruder"]


def test_the_supervisor_writes_only_from_pump(store, monkeypatch):
    """The design's load-bearing property, asserted on the ordering: nothing reaches the store until
    the training loop calls `pump()`.

    `tick()` is called directly rather than waiting out the poll interval — a test whose runtime is a
    function of the scheduler is a test that passes on a quiet box and hangs on a busy one, and the
    wiring under test is exercised identically either way.
    """
    monkeypatch.setattr(D, "compute_apps",
                        lambda idx, **kw: [D.GpuProcess(999999, "ollama", 8192.0)])
    handle = store.open_run(_prov())
    sup = D.Supervisor(handle, heartbeat_s=1e9, intruder_poll_s=1e9)
    with sup:
        assert sup.watch is not None
        sup.watch.tick()
        assert not sup.queue.empty(), "the poll produced nothing to drain"
        assert store.events(handle.run_id, kind="intruder") == [], "the thread must not write"
        assert sup.pump() == 1
    events = store.events(handle.run_id, kind="intruder")
    assert len(events) == 1, "one row per intruder, not one per poll"
    assert json.loads(events[0]["payload_json"])["name"] == "ollama"


def test_the_heartbeat_rides_the_loop_so_a_wedged_trainer_goes_stale(store):
    """A heartbeat on its own timer keeps ticking while the training loop is wedged, which reports a
    healthy run that is doing nothing. Emitted from `pump`, `heartbeat_at` means "the loop completed
    a step" — and a hung trainer goes stale exactly like a dead one, which is what `stale_runs` was
    already built to report."""
    handle = store.open_run(_prov())
    sup = D.Supervisor(handle, heartbeat_s=60.0)
    assert store.run(handle.run_id).heartbeat_at is None

    sup.pump(now=1_000.0)
    first = store.run(handle.run_id).heartbeat_at
    assert first is not None
    sup.pump(now=1_030.0)                      # inside the interval: no new beat
    assert store.run(handle.run_id).heartbeat_at == first
    sup.pump(now=1_061.0)
    assert store.run(handle.run_id).heartbeat_at != first

    # The loop stops calling `pump`; the run goes stale, which is the detection.
    assert store.stale_runs(max_age_s=1.0, now=time.time() + 3600) == [store.run(handle.run_id)]


def test_an_unavailable_probe_is_enqueued_once_and_written_once(store, monkeypatch):
    monkeypatch.setattr(D, "compute_apps", lambda idx, **kw: None)
    handle = store.open_run(_prov())
    sup = D.Supervisor(handle, heartbeat_s=1e9, intruder_poll_s=0.01)
    if sup.watch is None:
        sup.watch = D.IntruderWatch(on_intruder=sup._enqueue_intruder,
                                    on_unavailable=sup._enqueue_unavailable)
    for _ in range(5):
        sup.watch.tick()
    sup.pump(now=0.0)
    assert len(store.events(handle.run_id, kind="gpu_probe_unavailable")) == 1


# ══ CPU pinning ══════════════════════════════════════════════════════════════════════════════════
def test_parse_cpu_list_expands_ranges_and_rejects_a_backwards_one():
    assert D.parse_cpu_list("0-3,8") == (0, 1, 2, 3, 8)
    assert D.parse_cpu_list("") == ()
    assert D.parse_cpu_list(" 16-31 ") == tuple(range(16, 32))
    with pytest.raises(D.DaemonError, match="backwards"):
        D.parse_cpu_list("8-4")


def test_pin_cpus_returns_what_was_realised_not_what_was_asked():
    """`cpuset` is not delegated to node1's user slice, so a pin can fail with no exception at all.
    Returning the realised set is what lets `run.py` record the failure instead of assuming success.
    """
    before = D.current_cpus()
    assert D.pin_cpus("") == before, "no request means no change, and the answer is still the truth"
    got = D.pin_cpus("0")
    try:
        assert got == D.current_cpus()
        # 4096 cannot exist; the request fails and the REALISED affinity is reported unchanged.
        assert D.pin_cpus("4096") == D.current_cpus()
    finally:
        os.sched_setaffinity(0, set(before))


# ══ finalize ═════════════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("env,want", [
    ({}, "finished"),
    ({"SERVICE_RESULT": "success", "EXIT_CODE": "exited", "EXIT_STATUS": "0"}, "finished"),
    ({"SERVICE_RESULT": "exit-code", "EXIT_CODE": "exited", "EXIT_STATUS": "1"}, "failed"),
    ({"SERVICE_RESULT": "signal", "EXIT_CODE": "killed", "EXIT_STATUS": "KILL"}, "killed"),
    ({"SERVICE_RESULT": "timeout", "EXIT_CODE": "killed", "EXIT_STATUS": "TERM"}, "killed"),
    ({"SERVICE_RESULT": "core-dump", "EXIT_CODE": "dumped", "EXIT_STATUS": "SEGV"}, "killed"),
    ({"SERVICE_RESULT": "watchdog", "EXIT_CODE": "killed", "EXIT_STATUS": "ABRT"}, "killed"),
])
def test_systemds_own_verdict_keeps_killed_failed_and_finished_apart(env, want):
    """Three different facts about a run. Collapsing them would make the dashboard unable to tell an
    OOM kill from a divergence, which are the two things a 57-hour run actually dies of."""
    got, detail = D.status_from_service_env(env)
    assert got == want
    assert detail["service_result"] == env.get("SERVICE_RESULT", "")


def test_finalize_writes_the_terminal_status_and_the_first_verdict_wins(store):
    """`ExecStopPost` can fire three times under `Restart=on-failure` + `StartLimitBurst=3`."""
    handle = store.open_run(_prov("run-a"))
    assert store.run("run-a").status == "running"

    first = D.finalize(store, "run-a", env={"SERVICE_RESULT": "signal", "EXIT_CODE": "killed"})
    assert first["status"] == "killed" and first["already"] is False
    assert store.run("run-a").status == "killed"

    second = D.finalize(store, "run-a", env={"SERVICE_RESULT": "success"})
    assert second["already"] is True and second["prior"] == "killed"
    assert store.run("run-a").status == "killed", "a later clean stop must not rewrite the verdict"
    assert len(store.events("run-a", kind="finalize")) == 1
    assert handle.run_id == "run-a"


def test_finalize_refuses_a_run_the_store_never_saw(store):
    """`ExecStopPost` firing for an unknown run means the trainer died before `open_run` — which is a
    real diagnosis (check the unit's journal), not a row to invent."""
    with pytest.raises(D.DaemonError, match="died before"):
        D.finalize(store, "never-existed")


def test_finalize_clears_a_stale_lease_and_never_a_held_one(store, lock):
    """Clearing a HELD lease would hand the card to a second trainer while the first still has 11 GB
    allocated — the one outcome the lock exists to prevent. So the cleanup fires only when the lock
    itself is already free, i.e. only after the kernel released it."""
    store.open_run(_prov("run-a"))
    lease = D.GpuLease(lock, run_id="run-a", store=store, host="node1")
    lease.acquire()
    out = D.finalize(store, "run-a", status="killed", release_lock_path=lock)
    assert "lease_cleared" not in out
    assert D.read_lease(lock).released_at is None, "the holder is alive; the lease stays"

    lease._fd, fd = None, lease._fd            # simulate the kernel releasing it on kill -9
    import fcntl
    fcntl.flock(fd, fcntl.LOCK_UN)
    os.close(fd)
    store.open_run(_prov("run-b"))
    D.finalize(store, "run-b", status="killed", release_lock_path=lock)
    assert D.read_lease(lock).released_at is None, "a lease belonging to another run is not ours"

    out = D.finalize(store, "run-a", status="killed", release_lock_path=lock)
    assert out["lease_cleared"] is True and D.read_lease(lock).released_at is not None


# ══ the systemd units ════════════════════════════════════════════════════════════════════════════
def _directives(name: str) -> list[str]:
    """The unit's non-comment lines. The `AllowedCPUs` checks below are about a DIRECTIVE, and the
    files explain in prose why they do not use it — so a naive substring search finds its own
    documentation."""
    return [ln.strip() for ln in (UNITS / name).read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")]


def _unit(name: str) -> configparser.ConfigParser:
    """Parsed as INI. systemd allows duplicate keys, which `configparser` does not, so `strict=False`
    — the point here is the presence and the SECTION of a directive, not its multiplicity."""
    cp = configparser.ConfigParser(strict=False, interpolation=None)
    cp.optionxform = str
    cp.read_string((UNITS / name).read_text(encoding="utf-8"))
    return cp


def test_the_shipped_units_exist_and_parse():
    assert {p.name for p in UNITS.iterdir()} == {"scmd-train@.service", "scmd-lean.slice"}
    for name in ("scmd-train@.service", "scmd-lean.slice"):
        assert _unit(name).sections()


def test_the_trainer_unit_pins_with_taskset_and_never_with_allowedcpus():
    """`cpu memory pids` are delegated to node1's user slice and `cpuset` is NOT, so `AllowedCPUs=`
    in a user unit fails silently — and a unit that silently does not pin is a unit whose throughput
    figures are not reproducible. This is `plan/P5-train/caveats.md` §10 as a test."""
    unit = _unit("scmd-train@.service")
    directives = _directives("scmd-train@.service")
    assert not [d for d in directives if d.startswith(("AllowedCPUs", "AllowedMemoryNodes"))]
    assert "/usr/bin/taskset -c 0-3" in unit["Service"]["ExecStart"]
    assert "-m scmd.train.run" in unit["Service"]["ExecStart"]


def test_the_trainer_unit_finalizes_on_every_stop():
    """Without `ExecStopPost=finalize`, `status='running'` on a dead unit is ambiguous. With it, it
    is ALWAYS a real anomaly — which is what makes the dashboard's heartbeat panel readable."""
    post = _unit("scmd-train@.service")["Service"]["ExecStopPost"]
    assert "-m scmd.train.daemon finalize" in post
    assert post.startswith("-"), ("the `-` prefix: a finalize that itself fails must not turn a "
                                  "clean stop into a failed one")
    assert "--run-id-file" in post, "the terminal status must land on the run that actually died"


def test_the_start_limit_is_in_the_unit_section_where_systemd_reads_it():
    """`StartLimitIntervalSec`/`StartLimitBurst` moved to `[Unit]` in systemd v229. Left in
    `[Service]` they are parsed as unknown keys and the limit silently does not exist — an unbounded
    restart loop writing one `run` row per attempt while burning the card."""
    unit = _unit("scmd-train@.service")
    assert unit["Unit"]["StartLimitBurst"] == "3"
    assert int(unit["Unit"]["StartLimitIntervalSec"]) >= 60
    assert "StartLimitBurst" not in unit["Service"]
    assert unit["Service"]["Restart"] == "on-failure"


def test_the_trainer_unit_sets_pythonnousersite():
    """MANDATORY on node1: a conda interpreter puts the user site directory AHEAD of its own
    site-packages, and the orphaned `~/.local/lib/python3.13` tree from the pre-2026-07-30 venv is
    still on disk. Without this the run can import a torch that belongs to no interpreter."""
    text = (UNITS / "scmd-train@.service").read_text(encoding="utf-8")
    assert "Environment=PYTHONNOUSERSITE=1" in text


def test_the_lean_slice_throttles_rather_than_kills_and_does_not_try_to_pin():
    """`MemoryHigh` reclaims; `MemoryMax` kills. A REPL pass that starts leaking must be slowed
    inside its own cgroup rather than evict a trainer 40 hours into a 57-hour run — S2 measured what
    the alternative looks like at 71 GB of 94."""
    slice_ = _unit("scmd-lean.slice")
    assert slice_["Slice"]["MemoryHigh"] == "32G"
    assert "MemoryMax" not in slice_["Slice"]
    assert not [d for d in _directives("scmd-lean.slice") if d.startswith("AllowedCPUs")]


def test_the_units_name_only_entrypoints_that_exist():
    """A unit whose `ExecStart` names no program is a unit that cannot be started, which is why the
    REPL pool ships as a slice rather than as a service."""
    text = (UNITS / "scmd-train@.service").read_text(encoding="utf-8")
    for module in ("scmd.train.run", "scmd.train.daemon"):
        assert f"-m {module}" in text
        assert (REPO / (module.replace(".", "/") + ".py")).is_file()
        assert "__main__" in (REPO / (module.replace(".", "/") + ".py")).read_text(encoding="utf-8")
