"""S12's supervision: one card, one trainer, and a dead unit that always says so.

WHAT THIS FILE IS DEFENDING, IN ONE SENTENCE
────────────────────────────────────────────
node1 has ONE RTX 4090 and R4 needs two ~2.4-day runs on it, so the only two ways this goes wrong
are *two trainers on one card* and *a run that stopped without anything recording that it stopped* —
and both are silent failures whose evidence is a throughput number that means nothing.

THE LOCK IS A LOCK; THE LEASE IS A DOCUMENT
───────────────────────────────────────────
`flock(LOCK_EX | LOCK_NB)` on a zero-byte file is the exclusion, and it is chosen for one property no
lockfile-with-a-pid-in-it has: **the kernel releases it on `kill -9`**. A `SIGKILL`ed trainer leaves
no stale lock, so nobody ever has to decide whether a lock file "looks abandoned" at 3 a.m. There is
deliberately no `LOCK_SH` path and no retry: a second trainer fails **immediately and loudly**, with
the holder's pid, run id and start time in the message, because the alternative — waiting, or
sharing — produces two runs whose ms/step are functions of each other.

The human-readable half is a sibling `<lock>.lease.json`, written atomically and never locked. It
exists because `flock` tells you *that* the card is taken and nothing about *by what*, and the
dashboard has to name the holder. Splitting them also gives stale detection for free: a lease
document with no `released_at` beside a **free** lock is exactly the signature of a killed holder,
and `lease_status` reports it as `stale` rather than as `held`.

`flock` CANNOT STOP A LAZY CONSUMER, SO DETECTION IS THE GOAL
────────────────────────────────────────────────────────────
`ollama` listens on `127.0.0.1:11434` and allocates several GB the instant anyone sends it a request.
It does not take the lock, it does not ask, and no amount of advisory locking prevents it. So the
achievable goal is that a degraded hour has an **explanation attached to it in the run's own record**
— `IntruderWatch` polls `nvidia-smi` every 60 s and reports a foreign pid the first time it sees one,
and again if that pid's VRAM later exceeds twice what it first held, because an idle 200 MB `ollama`
and an 8 GB one are two different events with one pid.

Deduplication is not an optimisation. One row per poll over 57 hours is 3,420 rows that bury the
handful that mean something.

THE POLL THREAD ENQUEUES; THE TRAINING LOOP WRITES
──────────────────────────────────────────────────
`MetricStore` holds ONE `sqlite3` connection and says in its own docstring that it is single-writer
per process, and `sqlite3.connect` enforces it with `check_same_thread=True`. So a poll thread that
called `record_intruder` would raise `ProgrammingError` — not at start-up, where it would be noticed,
but at the FIRST intruder, which is hour 40 of 57 and the exact event the poll exists to record.
`Supervisor.pump()` is therefore the only writer, called once per optimizer step (GAP-M5-010).

**The heartbeat moved with it, and is better for it.** On its own timer it keeps ticking while the
training loop is wedged, reporting a healthy run that is doing nothing. Emitted from `pump`,
`heartbeat_at` means "the loop completed a step", so a HUNG trainer goes stale exactly like a dead
one — which is what `MetricStore.stale_runs` was already built to report.

A SUPERVISOR THREAD MUST NEVER KILL THE RUN IT SUPERVISES
────────────────────────────────────────────────────────
The poll thread swallows its own exception, enqueues it as a run event, and stops. That is not
defensive sloppiness: the detection for "supervision stopped" already exists downstream, so the
thread's job is to fail in the direction the detector reads — never to take a 57-hour run down
because `nvidia-smi` was slow once.

`ExecStopPost=finalize` IS WHAT MAKES A STALE STATUS MEAN SOMETHING
──────────────────────────────────────────────────────────────────
Without it, `status='running'` on a dead unit is ambiguous — it could be a crash, or the row could
just be behind. With it, every stop of the unit writes a terminal status, so `running` on a dead unit
is **always** a real anomaly. `finalize` reads systemd's own `$SERVICE_RESULT` / `$EXIT_CODE` rather
than guessing: a signal is `killed`, a non-zero exit is `failed`, success is `finished`, and the
three are different facts. It is idempotent — a run that already reached a terminal status is left
alone, so a restart loop cannot rewrite `finished` as `killed`.

`cpuset` IS NOT DELEGATED ON node1
─────────────────────────────────
`cpu memory pids` are delegated to the user slice; `cpuset` is not, so `AllowedCPUs=` in a user unit
silently fails and the unit's throughput figures stop being reproducible. The trainer is therefore
pinned with `taskset` inside `ExecStart`, and `pin_cpus` returns the REALISED affinity rather than the
requested one so `run.py` can record a pin that did not take instead of assuming it did. The
dataloader half — workers systemd never sees, because they are forked after `ExecStart` — has its
hook here in `loader_worker_init` and no consumer yet (GAP-M5-011).

Nothing here imports torch: `finalize` runs from `ExecStopPost` on a dying unit, and paying a
two-second torch import to write one status row is two seconds spent in the least reliable moment of
the run.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import queue
import shutil
import socket
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Final, Iterable, Mapping, Sequence

from scmd.common.paths import HostConfig, load_host_config, repo_root
from scmd.train.metrics import MetricStore, RunHandle, utc_stamp

#: Where the shipped systemd units live, and what `units` prints install commands for.
UNIT_DIR: Final[str] = "deploy/systemd"

#: `nvidia-smi`'s per-process query. `nounits` because "512 MiB" has to be re-parsed otherwise, and a
#: locale that formats it differently would turn a number into a string nobody notices is a string.
_SMI_QUERY: Final[str] = "pid,process_name,used_gpu_memory"

#: A foreign process is re-reported when its VRAM passes this multiple of what it first held. An
#: `ollama` idling at 200 MB and the same `ollama` holding 8 GB are two different events.
INTRUDER_GROWTH_FACTOR: Final[float] = 2.0

#: Terminal run statuses, in the order `finalize` decides between them.
_SIGNAL_RESULTS: Final[frozenset[str]] = frozenset({"signal", "core-dump", "watchdog", "timeout"})


class DaemonError(RuntimeError):
    """Base for every refusal here. Always raised — a supervisor that warns is a supervisor that is
    ignored."""


class GpuBusy(DaemonError):
    """Another process holds the card. Raised immediately, never after a wait.

    The message names the holder because the only useful reaction is either "kill that run" or "wait
    for it", and both need to know which run it is.
    """


# ══ the lease document ═══════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class LeaseDoc:
    """The human-readable half of the lease. Written atomically, never locked, never authoritative.

    Authority is the `flock` — this file can be stale by construction (a `SIGKILL`ed holder cannot
    update it) and `lease_status` uses precisely that staleness as its signal.
    """

    gpu_key: str
    host: str
    pid: int
    run_id: str = ""
    arm: str = ""
    tier: str = ""
    unit: str = ""
    cmdline: str = ""
    acquired_at: str = ""
    released_at: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "gpu_key": self.gpu_key, "host": self.host, "pid": int(self.pid),
            "run_id": self.run_id, "arm": self.arm, "tier": self.tier, "unit": self.unit,
            "cmdline": self.cmdline, "acquired_at": self.acquired_at,
            "released_at": self.released_at,
        }

    @staticmethod
    def from_dict(d: Mapping[str, Any]) -> LeaseDoc:
        known = {"gpu_key", "host", "pid", "run_id", "arm", "tier", "unit", "cmdline",
                 "acquired_at", "released_at"}
        return LeaseDoc(**{k: v for k, v in d.items() if k in known})

    def describe(self) -> str:
        who = self.run_id or "<no run id>"
        return (f"{who} (arm={self.arm or '?'}, tier={self.tier or '?'}) on {self.host} "
                f"pid {self.pid}, since {self.acquired_at or '?'}"
                + (f", unit {self.unit}" if self.unit else ""))


def lease_path(lock_path: str | Path) -> Path:
    """`gpu0.lock` -> `gpu0.lease.json`. A sibling, so the lock file stays zero bytes.

    Writing the document INTO the locked file would work — `flock` is advisory and does not stop a
    read — but a reader without the lock could catch a truncated file mid-rewrite, and the reader is
    the dashboard, which must never have to distinguish "the holder is rewriting" from "the holder
    wrote garbage".
    """
    p = Path(lock_path)
    return p.with_name(p.stem + ".lease.json")


def read_lease(lock_path: str | Path) -> LeaseDoc | None:
    p = lease_path(lock_path)
    if not p.is_file():
        return None
    try:
        return LeaseDoc.from_dict(json.loads(p.read_text(encoding="utf-8")))
    except (ValueError, OSError):
        return None


def _write_lease(lock_path: str | Path, doc: LeaseDoc) -> Path:
    """Atomic: temp file in the same directory, then `os.replace`. A reader sees one version or the
    other and never a half-written one."""
    p = lease_path(lock_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".tmp.{os.getpid()}")
    tmp.write_text(json.dumps(doc.as_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    return p


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True                          # exists, owned by someone else
    return True


def lease_status(lock_path: str | Path) -> dict[str, Any]:
    """`held` / `free` / `stale`, plus whatever the document says.

    `stale` is the interesting one and it is only expressible because the lock and the document are
    two files: a document with no `released_at` beside a lock that opens `LOCK_EX | LOCK_NB` first
    try is a holder the kernel already cleaned up after — i.e. a `kill -9`, which is the normal way a
    trainer dies. Nothing here takes the lock for longer than the probe.
    """
    p = Path(lock_path)
    doc = read_lease(p)
    if not p.exists():
        return {"state": "free", "lease": None, "lock_path": str(p)}
    fd = os.open(str(p), os.O_RDWR | os.O_CREAT, 0o644)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return {"state": "held", "lease": None if doc is None else doc.as_dict(),
                    "lock_path": str(p)}
        fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)
    if doc is not None and doc.released_at is None:
        return {"state": "stale", "lease": doc.as_dict(), "lock_path": str(p),
                "holder_alive": _pid_alive(doc.pid),
                "note": "a lease with no released_at beside a free lock is a holder that was killed "
                        "— the kernel released the flock, nothing released the document"}
    return {"state": "free", "lease": None if doc is None else doc.as_dict(), "lock_path": str(p)}


# ══ the exclusion ════════════════════════════════════════════════════════════════════════════════
class GpuLease:
    """`flock(LOCK_EX | LOCK_NB)` on the host's lock path, plus the document and the store row.

    Use it as a context manager and nothing else:

        with GpuLease.for_host(cfg, run_id=..., arm=..., tier=..., store=store):
            ...

    There is no `blocking=` and no `timeout=` parameter, on purpose. Every argument for waiting is an
    argument for a queue, and a queue for a 2.4-day job is a person, not a flag.
    """

    def __init__(self, lock_path: str | Path, *, gpu_key: str = "gpu0", run_id: str = "",
                 arm: str = "", tier: str = "", unit: str = "",
                 store: MetricStore | None = None, host: str | None = None) -> None:
        self.lock_path = Path(lock_path)
        self.gpu_key = gpu_key
        self.run_id = run_id
        self.arm = arm
        self.tier = tier
        self.unit = unit or os.environ.get("INVOCATION_ID", "")
        self.store = store
        self.host = host or socket.gethostname()
        self._fd: int | None = None
        self.doc: LeaseDoc | None = None

    @classmethod
    def for_host(cls, cfg: HostConfig, **kw: Any) -> GpuLease:
        lock = cfg.gpu.lock_path
        if lock is None:
            raise DaemonError(
                f"{cfg.source} declares no `gpu.lock_path`. There is no default: a lease at a path "
                "this process invented would exclude nothing, because the other trainer would "
                "invent a different one.")
        return cls(lock, gpu_key=f"gpu{cfg.gpu.index}", host=cfg.name, **kw)

    # ── acquire / release ────────────────────────────────────────────────────────────────────────
    def acquire(self) -> LeaseDoc:
        if self._fd is not None:
            raise DaemonError("this lease is already held by this object")
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.lock_path), os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            os.close(fd)
            holder = read_lease(self.lock_path)
            raise GpuBusy(
                f"the GPU lease at {self.lock_path} is held"
                + (f" by {holder.describe()}" if holder else " (no lease document — an older or "
                                                             "hand-made holder)")
                + f". This is a refusal, not a wait: node1 has one card, the two R4 arms peak at "
                  f"~11.5 GB each, and two trainers sharing SMs make each other's ms/step "
                  f"meaningless — which is the one number the matched comparison needs. Stop the "
                  f"other run, or wait for it. ({exc})") from exc
        self._fd = fd
        self.doc = LeaseDoc(
            gpu_key=self.gpu_key, host=self.host, pid=os.getpid(), run_id=self.run_id,
            arm=self.arm, tier=self.tier, unit=self.unit,
            cmdline=" ".join(sys.argv)[:2000], acquired_at=utc_stamp())
        _write_lease(self.lock_path, self.doc)
        if self.store is not None:
            self.store.record_lease(self.gpu_key, run_id=self.run_id or None, host=self.host,
                                    pid=os.getpid(), note=self.tier)
        return self.doc

    def release(self) -> None:
        """Idempotent. Releasing a lease this object does not hold is a no-op, not an error — the
        normal caller is a `finally` that cannot know whether `acquire` got that far."""
        if self._fd is None:
            return
        if self.doc is not None:
            try:
                _write_lease(self.lock_path,
                             LeaseDoc(**{**self.doc.as_dict(), "released_at": utc_stamp()}))
            except OSError:
                pass                          # the flock is the authority; the document is a courtesy
        if self.store is not None:
            try:
                self.store.release_lease(self.gpu_key)
            except Exception:                 # noqa: BLE001 - a store failure must not leak the lock
                pass
        try:
            fcntl.flock(self._fd, fcntl.LOCK_UN)
        finally:
            os.close(self._fd)
            self._fd = None

    def attach_run(self, run_id: str) -> None:
        """Name the run in the document and in the store, after the id exists.

        The lease has to be taken BEFORE the model is built (allocating 11 GB and then discovering
        the card is busy costs the legitimate holder an OOM), and the run id is not minted until the
        parameter count is known — so for a few seconds the document says "someone". A lease that
        never learned the id would leave `GpuBusy` unable to name the holder, which is the one thing
        its message exists to do.
        """
        self.run_id = run_id
        if self.doc is not None:
            self.doc = LeaseDoc(**{**self.doc.as_dict(), "run_id": run_id})
            _write_lease(self.lock_path, self.doc)
        if self.store is not None:
            self.store.record_lease(self.gpu_key, run_id=run_id, host=self.host, pid=os.getpid(),
                                    note=self.tier)

    @property
    def held(self) -> bool:
        return self._fd is not None

    def __enter__(self) -> GpuLease:
        self.acquire()
        return self

    def __exit__(self, *exc: Any) -> None:
        self.release()


# ══ the intruder poll ════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class GpuProcess:
    pid: int
    name: str
    vram_mb: float


def compute_apps(index: int = 0, *, timeout_s: float = 10.0) -> list[GpuProcess] | None:
    """What `nvidia-smi` says is holding VRAM. `None` means it could not be asked.

    `None` and `[]` are different observations and are kept apart deliberately: an empty list says
    "the card is ours", and returning it when the tool is missing would report a clean card on a host
    that cannot see one.
    """
    exe = shutil.which("nvidia-smi")
    if exe is None:
        return None
    try:
        out = subprocess.run(
            [exe, f"--query-compute-apps={_SMI_QUERY}", "--format=csv,noheader,nounits",
             "-i", str(int(index))],
            capture_output=True, text=True, timeout=timeout_s)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    found: list[GpuProcess] = []
    for line in out.stdout.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3:
            continue
        try:
            found.append(GpuProcess(pid=int(parts[0]), name=parts[1], vram_mb=float(parts[2])))
        except ValueError:
            continue                          # `[N/A]` on a card with no accounting; not an error
    return found


def foreign(apps: Iterable[GpuProcess], *, own_pids: Iterable[int]) -> list[GpuProcess]:
    own = {int(p) for p in own_pids}
    return [a for a in apps if a.pid not in own]


class _Loop(threading.Thread):
    """A daemon thread that runs `tick()` every `interval_s` and never propagates an exception.

    `daemon=True` so an interpreter exit is not held up by a sleeping supervisor, and the stop event
    is waited on rather than slept through so a 60 s poll does not add 60 s to shutdown.
    """

    def __init__(self, name: str, interval_s: float, *,
                 on_error: Callable[[str, BaseException], None] | None = None) -> None:
        super().__init__(name=name, daemon=True)
        self.interval_s = float(interval_s)
        #: NOT `self._stop`: `threading.Thread` uses that name for an internal method, and
        #: shadowing it makes `is_alive()` raise `'Event' object is not callable` the
        #: first time a join is attempted — i.e. only at shutdown, only in production.
        self._halt = threading.Event()
        self._on_error = on_error
        self.error: BaseException | None = None
        self.ticks = 0

    def tick(self) -> None:                   # pragma: no cover - overridden
        raise NotImplementedError

    def run(self) -> None:
        while not self._halt.is_set():
            try:
                self.tick()
                self.ticks += 1
            except BaseException as exc:      # noqa: BLE001 - see the module docstring
                self.error = exc
                if self._on_error is not None:
                    try:
                        self._on_error(self.name, exc)
                    except Exception:         # noqa: BLE001
                        pass
                return
            self._halt.wait(self.interval_s)

    def stop(self, *, join_s: float = 5.0) -> None:
        self._halt.set()
        if self.is_alive():
            self.join(timeout=join_s)


class IntruderWatch(_Loop):
    """The 60 s poll. Reports a foreign pid ONCE, and again only if it grows past 2x.

    `nvidia-smi` missing is reported once and then the poll goes quiet: it is not going to appear
    halfway through a 57-hour run, and a "cannot see the card" event per minute is 3,420 rows that
    hide the one that matters.
    """

    def __init__(self, *, on_intruder: Callable[[GpuProcess], None],
                 own_pids: Callable[[], Iterable[int]] | None = None,
                 gpu_index: int = 0, interval_s: float = 60.0,
                 on_unavailable: Callable[[], None] | None = None,
                 on_error: Callable[[str, BaseException], None] | None = None) -> None:
        super().__init__("scmd-intruder", interval_s, on_error=on_error)
        self._on_intruder = on_intruder
        self._on_unavailable = on_unavailable
        self._own = own_pids or (lambda: (os.getpid(),))
        self.gpu_index = int(gpu_index)
        self.seen: dict[int, float] = {}
        self.unavailable = False
        self.n_reported = 0

    def sample(self) -> list[GpuProcess]:
        """One poll's worth of foreign processes, with the reporting decision applied."""
        apps = compute_apps(self.gpu_index)
        if apps is None:
            if not self.unavailable:
                self.unavailable = True
                if self._on_unavailable is not None:
                    self._on_unavailable()
            return []
        out: list[GpuProcess] = []
        for proc in foreign(apps, own_pids=self._own()):
            first = self.seen.get(proc.pid)
            if first is None:
                self.seen[proc.pid] = proc.vram_mb
                out.append(proc)
            elif proc.vram_mb > max(first, 1.0) * INTRUDER_GROWTH_FACTOR:
                self.seen[proc.pid] = proc.vram_mb
                out.append(proc)
        return out

    def tick(self) -> None:
        if self.unavailable:
            return
        for proc in self.sample():
            self._on_intruder(proc)
            self.n_reported += 1


@dataclass
class Supervisor:
    """The intruder poll (a thread) and the heartbeat (not a thread), around the training loop.

    **THE STORE HAS ONE CONNECTION AND ONE WRITER, SO NO BACKGROUND THREAD MAY WRITE TO IT.**
    `MetricStore` says so in its own docstring — "single-writer per process by design: the trainer
    logs, the dataloader workers do not" — and `sqlite3.connect` enforces it with
    `check_same_thread=True`, so a supervisor that wrote from its own thread would raise
    `ProgrammingError` at the first intruder. Not at start-up: at the first intruder, which is hour
    40 of 57 and is the exact moment the record has to work.

    So the poll thread ENQUEUES and `pump()` — called from the training loop — is the only writer.

    **AND THE HEARTBEAT IS BETTER FOR IT.** A heartbeat on its own timer keeps ticking while the
    training loop is wedged, which reports a healthy run that is doing nothing. Emitted from
    `pump()`, `heartbeat_at` means "the loop completed a step", and a hung trainer goes stale exactly
    like a dead one — which is what `MetricStore.stale_runs` was already built to report.

    The lease is deliberately NOT here. It has a different lifetime: it must be taken before the
    model is built, because allocating 11 GB and then discovering the card is busy costs an OOM to
    the run that legitimately holds it.
    """

    handle: RunHandle
    heartbeat_s: float = 60.0
    intruder_poll_s: float = 60.0
    gpu_index: int = 0
    own_pids: Callable[[], Iterable[int]] | None = None
    watch: IntruderWatch | None = None
    #: `(event_kind, payload)` produced by the poll thread, drained by `pump`. Unbounded because the
    #: producers are rate-limited by construction (one row per intruder, one per probe failure, one
    #: per thread death) — a bound here could only ever drop the rows that matter.
    queue: "queue.Queue[tuple[str, dict[str, Any]]]" = field(default_factory=queue.Queue)
    last_beat_s: float = 0.0
    n_pumped: int = 0

    # ── the thread's side: enqueue only, never touch the store ───────────────────────────────────
    def _enqueue_intruder(self, proc: GpuProcess) -> None:
        self.queue.put(("intruder", {"pid": proc.pid, "name": proc.name,
                                     "vram_mb": proc.vram_mb}))

    def _enqueue_unavailable(self) -> None:
        self.queue.put(("gpu_probe_unavailable", {
            "detail": "nvidia-smi is not callable, so a foreign VRAM consumer would not be seen; "
                      "an OOM in this run would have no intruder record to exonerate or convict"}))

    def _enqueue_error(self, name: str, exc: BaseException) -> None:
        self.queue.put(("supervisor_error", {"thread": name, "type": type(exc).__name__,
                                             "message": str(exc)[:1000]}))

    # ── the loop's side: the only writer ─────────────────────────────────────────────────────────
    def pump(self, *, now: float | None = None) -> int:
        """Drain the queue and beat if it is time. Called once per optimizer step; costs a
        `Queue.empty()` and a clock read on all but one step in ~88."""
        t = time.time() if now is None else now
        n = 0
        while True:
            try:
                kind, payload = self.queue.get_nowait()
            except queue.Empty:
                break
            if kind == "intruder":
                self.handle.store.record_intruder(
                    self.handle.run_id, pid=int(payload["pid"]), name=str(payload["name"]),
                    vram_mb=float(payload["vram_mb"]))
            else:
                self.handle.event(kind, payload)
            n += 1
        if t - self.last_beat_s >= self.heartbeat_s:
            # The SAME clock reading stamps the row and makes the decision. Two readings would let
            # the recorded time and the interval drift apart, which is only visible as a heartbeat
            # age that disagrees with the poll it came from.
            self.handle.heartbeat(now=t)
            self.last_beat_s = t
        self.n_pumped += n
        return n

    # ── lifetime ─────────────────────────────────────────────────────────────────────────────────
    def start(self) -> Supervisor:
        self.watch = IntruderWatch(
            on_intruder=self._enqueue_intruder, own_pids=self.own_pids,
            gpu_index=self.gpu_index, interval_s=self.intruder_poll_s,
            on_unavailable=self._enqueue_unavailable, on_error=self._enqueue_error)
        self.watch.start()
        return self

    def stop(self) -> None:
        if self.watch is not None:
            self.watch.stop()
            self.watch = None
        self.pump(now=0.0)                    # `now=0.0` drains without forcing a final heartbeat

    def __enter__(self) -> Supervisor:
        return self.start()

    def __exit__(self, *exc: Any) -> None:
        self.stop()


# ══ CPU pinning ══════════════════════════════════════════════════════════════════════════════════
def parse_cpu_list(spec: str) -> tuple[int, ...]:
    """`"0-3,8"` -> `(0, 1, 2, 3, 8)`. Empty means "do not pin", which is a valid answer."""
    out: list[int] = []
    for part in str(spec or "").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, _, hi = part.partition("-")
            a, b = int(lo), int(hi)
            if b < a:
                raise DaemonError(f"cpu range {part!r} runs backwards")
            out.extend(range(a, b + 1))
        else:
            out.append(int(part))
    return tuple(sorted(set(out)))


def pin_cpus(spec: str) -> tuple[int, ...]:
    """Pin THIS process (or worker) to `spec`. Returns the realised affinity, never the requested.

    Returning what was realised rather than what was asked is the whole point: `cpuset` is not
    delegated to node1's user slice, a container may have narrowed the affinity already, and a unit
    that silently fails to pin is a unit whose throughput figures are not reproducible. `run.py`
    records the returned set in the run's own record.
    """
    want = parse_cpu_list(spec)
    if want:
        try:
            os.sched_setaffinity(0, set(want))
        except (OSError, AttributeError):
            pass                              # reported by the return value, not by an exception
    return current_cpus()


def current_cpus() -> tuple[int, ...]:
    try:
        return tuple(sorted(os.sched_getaffinity(0)))
    except (OSError, AttributeError):         # pragma: no cover - not Linux
        return ()


def loader_worker_init(cpus: str) -> Callable[[int], None]:
    """A `DataLoader(worker_init_fn=...)` that pins each worker to the loader's cores.

    systemd cannot reach a dataloader worker — it is forked after `ExecStart` — so the split the plan
    specifies (trainer 0-3, loader 4-11, index builder 12-15, REPL pool 16-31) can only be half done
    by `taskset`. This is the other half.

    **IT HAS NO CONSUMER YET, AND THAT IS RECORDED RATHER THAN HIDDEN.** `run.py` assembles batches
    synchronously inside the training step; there is no `DataLoader`, so `supervise.loader_cpus` and
    `loader_workers` are carried in the config and not yet acted on (GAP-M5-011). This function is
    the seam that closes it, kept here so the pinning rule lives beside the other one instead of
    being reinvented next to whatever prefetcher lands.
    """
    def _init(worker_id: int) -> None:
        pin_cpus(cpus)
    return _init


# ══ finalize — what `ExecStopPost` calls ═════════════════════════════════════════════════════════
def status_from_service_env(env: Mapping[str, str] | None = None) -> tuple[str, dict[str, Any]]:
    """systemd's own verdict, translated. `(status, detail)`.

    `$SERVICE_RESULT` is set for `ExecStopPost=` and is the only place the distinction survives:
    `killed` (a signal — OOM killer, `systemctl kill`, a `kill -9`), `failed` (the process decided to
    exit non-zero) and `finished` are three different facts about a run, and collapsing them would
    make the dashboard unable to tell an OOM from a divergence.

    Called with no systemd in the environment it answers `finished`, which is what a hand-run
    `finalize` after a clean run means.
    """
    e = dict(os.environ if env is None else env)
    result = (e.get("SERVICE_RESULT") or "").strip().lower()
    code = (e.get("EXIT_CODE") or "").strip().lower()
    status_txt = (e.get("EXIT_STATUS") or "").strip()
    detail = {"service_result": result, "exit_code": code, "exit_status": status_txt}
    if code == "killed" or result in _SIGNAL_RESULTS:
        return "killed", detail
    if result in ("", "success"):
        return "finished", detail
    return "failed", detail


def finalize(store: MetricStore, run_id: str, *, status: str | None = None,
             env: Mapping[str, str] | None = None,
             release_lock_path: str | Path | None = None) -> dict[str, Any]:
    """Write the terminal status for `run_id`, once.

    Idempotent by design: a run that already has a terminal status is left alone and reported as
    `already`. `Restart=on-failure` means this can fire three times for one run id, and the FIRST
    verdict is the true one — a later `finalize` seeing a clean shutdown must not rewrite `killed`
    as `finished`.
    """
    row = store.run(run_id)
    if row is None:
        raise DaemonError(
            f"no run {run_id!r} in {store.db_path}. `ExecStopPost` fired for a run the store never "
            "saw, which means the trainer died before `open_run` — check the unit's own journal, "
            "because nothing was recorded here at all.")
    verdict, detail = (status, {"explicit": True}) if status else status_from_service_env(env)
    out: dict[str, Any] = {"run_id": run_id, "status": verdict, "detail": detail,
                           "already": row.status != "running", "prior": row.status}
    if row.status == "running":
        store.event(run_id, "finalize", detail)
        store.finish_run(run_id, verdict)
    if release_lock_path is not None:
        doc = read_lease(release_lock_path)
        state = lease_status(release_lock_path)
        # Only clean up a lease this run left behind, and only when the lock itself is already free.
        # Clearing a HELD lease would hand the card to a second trainer while the first still has
        # 11 GB allocated, which is the one outcome the lock exists to prevent.
        if doc is not None and doc.run_id == run_id and state["state"] == "stale":
            _write_lease(release_lock_path,
                         LeaseDoc(**{**doc.as_dict(), "released_at": utc_stamp()}))
            store.release_lease(doc.gpu_key)
            out["lease_cleared"] = True
    return out


# ══ CLI ══════════════════════════════════════════════════════════════════════════════════════════
def _store_for(args: argparse.Namespace) -> tuple[MetricStore, HostConfig]:
    cfg = load_host_config(args.host or None)
    return MetricStore.for_host(cfg), cfg


def _run_id_from(args: argparse.Namespace) -> str:
    if args.run_id:
        return str(args.run_id)
    if args.run_id_file:
        p = Path(args.run_id_file)
        if not p.is_file():
            raise DaemonError(
                f"{p} does not exist. The unit writes it in `ExecStart` and reads it in "
                "`ExecStopPost`; if it is missing the trainer died before it minted a run id.")
        return p.read_text(encoding="utf-8").strip()
    raise DaemonError("pass --run-id or --run-id-file")


def cmd_finalize(args: argparse.Namespace) -> int:
    store, cfg = _store_for(args)
    try:
        out = finalize(store, _run_id_from(args), status=args.status or None,
                       release_lock_path=cfg.gpu.lock_path)
    finally:
        store.close()
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


def cmd_lease_status(args: argparse.Namespace) -> int:
    cfg = load_host_config(args.host or None)
    if cfg.gpu.lock_path is None:
        raise DaemonError(f"{cfg.source} declares no `gpu.lock_path`")
    print(json.dumps(lease_status(cfg.gpu.lock_path), indent=2, sort_keys=True))
    return 0


def cmd_intruders(args: argparse.Namespace) -> int:
    cfg = load_host_config(args.host or None)
    apps = compute_apps(cfg.gpu.index)
    if apps is None:
        print(json.dumps({"available": False, "note": "nvidia-smi is not callable here"}, indent=2))
        return 1
    own = {os.getpid()}
    print(json.dumps({"available": True,
                      "processes": [p.__dict__ for p in apps],
                      "foreign": [p.__dict__ for p in foreign(apps, own_pids=own)]},
                     indent=2, sort_keys=True))
    return 0


def cmd_units(args: argparse.Namespace) -> int:
    """Where the shipped units go. Printed rather than installed: writing into `~/.config/systemd`
    from a training tool is the kind of helpfulness that surprises someone at 3 a.m."""
    src = repo_root() / UNIT_DIR
    dst = Path.home() / ".config" / "systemd" / "user"
    names = sorted(p.name for p in src.glob("*") if p.suffix in (".service", ".slice"))
    print(f"# units shipped in {src}")
    for n in names:
        print(f"#   {n}")
    print(f"mkdir -p {dst}")
    for n in names:
        print(f"cp {src / n} {dst / n}")
    print("systemctl --user daemon-reload")
    print("loginctl enable-linger $USER      # so the run survives logout — node1 has it already")
    print("systemctl --user start scmd-train@pilot40m.service")
    print("journalctl --user -u scmd-train@pilot40m.service -f")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m scmd.train.daemon", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="")
    sub = ap.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("finalize", help="ExecStopPost: write the run's terminal status, once")
    f.add_argument("--run-id", default="")
    f.add_argument("--run-id-file", default="")
    f.add_argument("--status", default="", choices=["", "finished", "failed", "killed"],
                   help="override systemd's verdict; normally unset")
    f.set_defaults(func=cmd_finalize)

    ls = sub.add_parser("lease-status", help="free / held / stale, and who holds the card")
    ls.set_defaults(func=cmd_lease_status)

    it = sub.add_parser("intruders", help="what nvidia-smi says is holding VRAM right now")
    it.set_defaults(func=cmd_intruders)

    un = sub.add_parser("units", help="print the systemd install commands")
    un.set_defaults(func=cmd_units)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    return int(args.func(args))


__all__ = [
    "DaemonError",
    "GpuBusy",
    "GpuLease",
    "GpuProcess",
    "IntruderWatch",
    "LeaseDoc",
    "Supervisor",
    "compute_apps",
    "current_cpus",
    "finalize",
    "foreign",
    "lease_path",
    "lease_status",
    "loader_worker_init",
    "parse_cpu_list",
    "pin_cpus",
    "read_lease",
    "status_from_service_env",
]


if __name__ == "__main__":
    raise SystemExit(main())
