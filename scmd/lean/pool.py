"""A pool of REPL sessions. The piece the whitepaper assumes and no existing code provides.

WHY A POOL AT ALL
─────────────────
`ReplSession` is explicitly single-threaded: the REPL speaks one JSON object at a time, so
concurrency has to come from N *processes*, not N threads on one. And the work is bulk:

  * §7 step 2, canonicalisation, touches ~182,250 proofs;
  * §9's pass@32 at n=64 over ~1,000 theorems is ~64,000 kernel checks, before repair rounds.

At ~0.08 s per reused command that is still hours, and the ~13.8 s `import Mathlib` must be paid once
per worker rather than once per job.

WHY THE POOL IS SIZED BY RAM AND NOT BY CORES
─────────────────────────────────────────────
mathlib's ~5.8 GB of oleans are mmapped and therefore SHARED across sessions, but each session's
private elaboration state is several GB. So the binding constraint is memory, and measuring it needs
`Pss` from `smaps_rollup` rather than `Rss` — Rss double-counts the shared pages and would make a
pool look 2-3x more expensive than it is, capping workers far below what 94 GB supports.
`ReplSession.rss_bytes()` reads Pss for this reason, and `probe_worker_pss()` below is what sets the
production default. Nothing here hardcodes a worker count from `nproc`.

WHY A TIMEOUT REPLACES THE WORKER
─────────────────────────────────
GAP-M1-001: a timed-out session's request→reply stream may be desynchronised, so `ReplSession`
poisons itself. The pool catches `ReplPoisoned`, discards the worker, starts a fresh one, and retries
the job **exactly once**. Bulk callers therefore pay a ~14 s restart instead of receiving one proof's
verdict attributed to another. The retry is capped at one because a job that reliably hangs would
otherwise consume the pool.

AN INFRASTRUCTURE FAILURE IS NEVER A MATHEMATICAL RESULT
────────────────────────────────────────────────────────
`JobResult.timed_out` / `.crashed` are kept distinct from a Lean verdict all the way out to the
caller. A machine that runs out of memory must not be recorded as a model that failed to find a
proof — that is how a flaky host becomes a claim about pass@1.
"""

from __future__ import annotations

import queue
import subprocess
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from scmd.common.log import get
from scmd.lean.repl import (DEFAULT_CMD_TIMEOUT_S, DEFAULT_IMPORT_TIMEOUT_S, LeanPaths,
                            ReplOutcome, ReplPoisoned, ReplResult, ReplSession)

log = get("scmd.lean.pool")

#: GAP-RUNS-014 — the two memory bounds every VERIFICATION caller shares, defined ONCE so
#: `tools/measure/verify_pool.py` and `scmd.eval.gate.verify_throughput` move in lockstep rather
#: than each carrying its own copy of a number the other can drift from. The per-worker figure is
#: `PoolConfig.recycle_after_rss_gb`'s default read as an IN-JOB bound: the healthy 8-worker
#: verification peak is 6 GB total (10 GB at S15), so 8 GB in ONE worker is already pathological.
#: The pool total is the maintainer-approved 32 GB: the runaway that motivated it reached 89.2 GB
#: across 8 workers on a 93 GB box and OOM-killed node1 twice, and a bound near RAM does not
#: protect the host.
DEFAULT_WORKER_RSS_GB: float = 8.0
DEFAULT_POOL_TOTAL_RSS_GB: float = 32.0


@dataclass(frozen=True)
class PoolConfig:
    n_workers: int = 4
    #: "import" pays `import Mathlib` per worker at startup; "none" leaves each session bare, which
    #: is what a worker doing `run_file` wants since a file brings its own imports.
    warm: Literal["import", "none"] = "import"
    cmd_timeout_s: int = DEFAULT_CMD_TIMEOUT_S
    import_timeout_s: int = DEFAULT_IMPORT_TIMEOUT_S
    #: Elaborated environments accumulate in a long-lived session. Recycling bounds that: ~30 ms
    #: amortised per job at 500, i.e. under 1% of a check, against unbounded growth otherwise.
    recycle_after_jobs: int = 500
    recycle_after_rss_gb: float = 8.0
    #: One retry per job (see the module docstring). Per-worker **failure** restarts are capped so a
    #: systematically broken environment stops the pool instead of thrashing it. Scheduled recycles
    #: (`recycle_after_*`, and a job marking its session spent) do NOT count against this — see
    #: `ReplPool._DELIBERATE` for the measurement that forced the distinction.
    max_restarts_per_worker: int = 10
    retries_per_job: int = 1
    #: TIMEOUT POLICY, for pools whose per-job budget is sized to the job (the corpus passes). With
    #: `retry_timeouts=False` a timed-out job is reported, not re-run at the identical budget; with
    #: `timeouts_count_as_failures=False` the replacement session it forces does not count against
    #: `max_restarts_per_worker`. Measured on corpus_v5's GCP run (v5x, 2026-09-13): 241 timeouts,
    #: 133 of them retries, 231 "failure" restarts — enough to cap workers on a population whose
    #: timeouts were a node1-sized budget on a slower CPU, after which 14,951 of 29,306 files failed
    #: in minutes as "worker N unavailable". Both default to the old behaviour.
    retry_timeouts: bool = True
    timeouts_count_as_failures: bool = True
    #: GAP-RUNS-014: total RSS across every LIVE session above which the pool STOPS ADMITTING new
    #: jobs — a refused job is an infrastructure failure (`crashed=True`, never a verdict), the
    #: same honesty rule as a timeout. `None` disables the bound, and `None` is the default HERE
    #: because this class also serves the corpus pools, whose measured envelope (~36 GB for the S2
    #: extraction at 16 workers) sits above the verification recommendation; the verification
    #: callers pass `DEFAULT_POOL_TOTAL_RSS_GB` explicitly.
    max_total_rss_gb: float | None = None


@dataclass(frozen=True)
class Job:
    key: str
    payload: dict[str, Any] = field(default_factory=dict)
    timeout_s: int | None = None
    #: A MULTI-ROUND-TRIP body, run on the worker's live session: `work(session, timeout_s)` returns
    #: `(ReplResult, value)`. Set this instead of `payload` when one unit of work is more than one
    #: request.
    #:
    #: Declaration extraction is exactly that shape and it is not decomposable into two independent
    #: jobs: `run_file` establishes an environment id, and the `#eval` that lists the module's
    #: declarations must run *in that id, in that session*. Splitting them across pool jobs would let
    #: another job's recycle or restart invalidate the env between the two halves — which is the same
    #: class of bug as attributing one proof's verdict to another.
    #:
    #: The returned `ReplResult` is what the pool classifies, so timeout poisoning, worker
    #: replacement and the one retry all behave exactly as for a plain payload. `value` is opaque and
    #: travels to `JobResult.value` untouched.
    work: Callable[[Any, int], tuple[ReplResult, Any]] | None = None
    #: Jobs sharing an `affinity` run on ONE worker, one after another, in input order. `None` (the
    #: default, and every caller before X-055) is a bundle of one, so scheduling is unchanged.
    #:
    #: WHY IT EXISTS. A verification worker's header environment is the expensive thing it holds,
    #: and `EnvCache` keeps two. A target split into several jobs — `partial_verify.py`'s frame
    #: chunks — must land on the worker that already elaborated its header, or two targets
    #: interleaving on one worker evict each other and the ~64x amortisation that makes
    #: verification affordable is gone. A static `hash % n` assignment would do it too, but loads
    #: unevenly and has no answer when its worker hits the restart cap; a bundle is simply handed
    #: back, remainder and all, like any other job.
    affinity: str | None = None


@dataclass
class JobResult:
    key: str
    ok: bool
    result: ReplResult | None = None
    error: str = ""
    worker_id: int = -1
    attempts: int = 1
    elapsed_s: float = 0.0
    timed_out: bool = False
    crashed: bool = False
    #: Whatever `Job.work` returned alongside its `ReplResult`. `None` for payload jobs.
    value: Any = None

    @property
    def outcome(self) -> ReplOutcome:
        if self.timed_out:
            return ReplOutcome.TIMEOUT
        if self.crashed or self.result is None:
            return ReplOutcome.CRASH
        return self.result.outcome

    @property
    def is_verdict(self) -> bool:
        """True only if this says something about the Lean source rather than about our machine."""
        return self.outcome.is_verdict


@dataclass
class PoolStats:
    jobs: int = 0
    timeouts: int = 0
    crashes: int = 0
    restarts: int = 0
    retries: int = 0
    recycles: int = 0
    #: jobs refused at admission because the pool's total RSS exceeded `max_total_rss_gb`
    refusals: int = 0
    rss_peak_gb: float = 0.0
    worker_busy_s: dict[int, float] = field(default_factory=dict)
    wall_s: float = 0.0

    @property
    def throughput(self) -> float:
        return self.jobs / self.wall_s if self.wall_s > 0 else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {"jobs": self.jobs, "timeouts": self.timeouts, "crashes": self.crashes,
                "restarts": self.restarts, "retries": self.retries, "recycles": self.recycles,
                "refusals": self.refusals,
                "rss_peak_gb": round(self.rss_peak_gb, 2), "wall_s": round(self.wall_s, 2),
                "jobs_per_s": round(self.throughput, 2)}


#: A factory returning something with `send`, `import_mathlib`, `close`, `poisoned`, `jobs_served`,
#: `rss_bytes` and `pid`. Injected so crash-recovery and ordering can be tested in the fast tier
#: against a mock worker — those are the invariants most worth testing and least worth paying 14 s
#: per session to test.
SessionFactory = Callable[[], Any]


class ReplPool:
    """N REPL sessions, a work queue, and honest accounting of infrastructure failures."""

    def __init__(self, cfg: PoolConfig | None = None, paths: LeanPaths | None = None, *,
                 session_factory: SessionFactory | None = None):
        if session_factory is None and paths is None:
            raise ValueError("ReplPool needs either `paths` or a `session_factory`")
        self.cfg = cfg or PoolConfig()
        self.paths = paths
        self._factory = session_factory or self._default_factory
        self.stats = PoolStats()
        self._sessions: dict[int, Any] = {}
        self._restarts: dict[int, int] = {}
        #: why worker N's session was last retired, pending consumption by `_acquire`
        self._pending_reason: dict[int, str] = {}
        self._pids: set[int] = set()
        self._lock = threading.Lock()
        self._closed = False

    def _default_factory(self) -> Any:
        assert self.paths is not None
        s = ReplSession(self.paths)
        if self.cfg.warm == "import":
            r = s.import_mathlib(timeout_s=self.cfg.import_timeout_s)
            if not r.ok or r.env is None:
                s.close()
                raise RuntimeError(f"worker failed to import Mathlib: {r.error or r.errors}")
        return s

    #: Replacement reasons that are DELIBERATE health management rather than failure. They must not
    #: count against `max_restarts_per_worker`, and the reason is a measured one: at
    #: `recycle_after_jobs=20` an 8,169-file corpus pass recycles each worker ~25 times, so a cap of 10
    #: killed every worker a third of the way through and **7,674 of 8,100 files failed** with "worker
    #: N unavailable". The cap exists to stop a systematically broken environment from consuming the
    #: pool; a scheduled recycle is the opposite of that and was only ever conflated with it because
    #: both go through the same code path.
    _DELIBERATE: frozenset[str] = frozenset({"recycle-jobs", "recycle-rss", "spent"})

    # ── worker lifecycle ─────────────────────────────────────────────────────────────────────────
    def _acquire(self, wid: int) -> Any:
        # A failure inside `_run_one` retires the session THERE, so by the time this runs the slot is
        # already empty and the reason would be lost — which is how the first version of this
        # distinction let a crash loop look like a first start and never hit the cap at all.
        # `_retire` records why, and this consumes it.
        reason = self._pending_reason.pop(wid, None)
        s = self._sessions.get(wid)
        if s is not None:
            live = self._replace_reason(s)
            if live is None:
                return s
            reason = live
            self._retire(wid, s, live)
            self._pending_reason.pop(wid, None)
        # `reason is None` means there was no previous session at all: a first start is neither a
        # restart nor a recycle.
        deliberate = (reason is None or reason in self._DELIBERATE
                      or (reason == "timeout" and not self.cfg.timeouts_count_as_failures))
        if reason is not None and deliberate:
            self.stats.recycles += 1
        # The cap is CHECKED unconditionally and INCREMENTED only on failures. Checking it only on the
        # failure path would let the cap fire once and then reset, because the reason is consumed by
        # the raise: the next job would see no pending reason, call itself a first start, and start
        # another doomed session. Ten genuine failures mean the environment is broken, and then no
        # further session is warranted whatever the immediate reason for wanting one.
        n = self._restarts.get(wid, 0)
        if n >= self.cfg.max_restarts_per_worker:
            raise RuntimeError(
                f"worker {wid} exceeded {self.cfg.max_restarts_per_worker} FAILURE restarts. This is "
                "a broken environment, not a flaky job — stopping rather than thrashing. (Scheduled "
                "recycles are counted separately and are not capped.)"
            )
        s = self._factory()
        with self._lock:
            self._sessions[wid] = s
            if not deliberate:
                self._restarts[wid] = n + 1
                self.stats.restarts += 1
            if (pid := getattr(s, "pid", None)) is not None:
                self._pids.add(pid)
        return s

    def _replace_reason(self, s: Any) -> str | None:
        """Why this session must be replaced, or `None` if it is fine to reuse.

        Returning a REASON rather than a bool is the whole point: `_acquire` has to know whether the
        replacement was our decision or the session's failure, and a bool cannot say.
        """
        if getattr(s, "spent", False):
            # The job declared this session done with — e.g. after a 75 KB module whose 2-3 GB
            # environment it will never reuse. Deliberate, and freed at once rather than at the next
            # health check.
            return "spent"
        if getattr(s, "poisoned", None) is not None:
            return "poisoned"
        if not getattr(s, "alive", True):
            return "dead"
        if s.jobs_served >= self.cfg.recycle_after_jobs:
            return "recycle-jobs"
        rss = getattr(s, "rss_bytes", lambda: 0)()
        if rss:
            gb = rss / 1e9
            self.stats.rss_peak_gb = max(self.stats.rss_peak_gb, gb)
            if gb > self.cfg.recycle_after_rss_gb:
                return "recycle-rss"
        return None

    def _healthy(self, s: Any) -> bool:
        """Kept as the readable predicate. `_acquire` needs the reason, not the bool."""
        return self._replace_reason(s) is None

    def total_rss_gb(self) -> float:
        """Total RSS across every live session, in GB — what `max_total_rss_gb` is compared to.

        Sampled at JOB ADMISSION (`_run_one`), which is the only point the pool controls: inside a
        job the session belongs to the job's `work` body, and the in-job defence lives there
        (`guarded_candidates`). A dead session's read failing must not fail the sample — the
        refusal exists to protect the host, not to be precise.
        """
        with self._lock:
            sessions = list(self._sessions.values())
        total = 0
        for s in sessions:
            try:
                total += getattr(s, "rss_bytes", lambda: 0)() or 0
            except Exception:  # noqa: BLE001 — a dying session must not break admission control
                continue
        return total / 1e9

    def _retire(self, wid: int, s: Any, reason: str = "failure") -> None:
        """Close a session and REMEMBER why, so `_acquire` can tell a recycle from a failure."""
        if s is not None:
            try:
                s.close()
            except Exception:  # noqa: BLE001 — retiring must never mask the reason we are retiring
                pass
        with self._lock:
            if self._sessions.get(wid) is s:
                del self._sessions[wid]
            self._pending_reason[wid] = reason

    # ── the work loop ────────────────────────────────────────────────────────────────────────────
    def _run_one(self, wid: int, job: Job) -> JobResult:
        t0 = time.perf_counter()
        # GAP-RUNS-014: the pool-level bound. Checked at ADMISSION, before this worker acquires a
        # session, because admission is the only moment the pool sees between one job and the
        # next. A refusal is an infrastructure failure and never a verdict — the same rule as a
        # timeout — and it is NOT retried: memory does not free because we asked twice.
        if self.cfg.max_total_rss_gb is not None:
            total = self.total_rss_gb()
            if total > self.cfg.max_total_rss_gb:
                self.stats.refusals += 1
                return JobResult(
                    job.key, False, None,
                    f"job refused at admission: pool RSS {total:.2f} GB exceeds "
                    f"max_total_rss_gb={self.cfg.max_total_rss_gb} (GAP-RUNS-014). Protecting the "
                    "host, not judging the Lean source.",
                    wid, 0, time.perf_counter() - t0, crashed=True)
        timeout = job.timeout_s if job.timeout_s is not None else self.cfg.cmd_timeout_s
        attempts = 0
        last_err = ""
        while attempts <= self.cfg.retries_per_job:
            attempts += 1
            value: Any = None
            try:
                s = self._acquire(wid)
            except Exception as exc:  # noqa: BLE001 — a factory failure is infra, not a verdict
                last_err = f"worker {wid} unavailable: {exc}"
                break
            try:
                if job.work is not None:
                    r, value = job.work(s, timeout)
                else:
                    r = s.send(job.payload, timeout_s=timeout)
            except ReplPoisoned as exc:
                # Raced with another failure on this worker: drop it and retry.
                last_err = str(exc)
                self._retire(wid, self._sessions.get(wid), "poisoned")
                continue
            except Exception as exc:  # noqa: BLE001
                # A `work` body that raises is OUR bug, not the machine's, and it is deterministic.
                # Retrying it on a fresh worker would pay a ~14 s restart to reproduce the same
                # exception and would dress a code defect up as an infrastructure flake. Reported
                # immediately, and still not a verdict: it says nothing about the Lean source.
                return JobResult(job.key, False, None,
                                 f"job body raised {type(exc).__name__}: {exc}",
                                 wid, attempts, time.perf_counter() - t0, crashed=True)

            if r.outcome is ReplOutcome.TIMEOUT:
                self.stats.timeouts += 1
                self._retire(wid, s, "timeout")   # poisoned by ReplSession; replace it
                last_err = r.error
                if self.cfg.retry_timeouts and attempts <= self.cfg.retries_per_job:
                    self.stats.retries += 1
                    continue
                return JobResult(job.key, False, r, r.error, wid, attempts,
                                 time.perf_counter() - t0, timed_out=True)
            if r.outcome is ReplOutcome.CRASH:
                self.stats.crashes += 1
                self._retire(wid, s, "crash")
                last_err = r.error
                if attempts <= self.cfg.retries_per_job:
                    self.stats.retries += 1
                    continue
                return JobResult(job.key, False, r, r.error, wid, attempts,
                                 time.perf_counter() - t0, crashed=True)
            # Any other outcome — including ERROR and SORRY — is a genuine answer about the source.
            return JobResult(job.key, True, r, "", wid, attempts, time.perf_counter() - t0,
                             value=value)

        return JobResult(job.key, False, None, last_err or "unknown failure", wid, attempts,
                         time.perf_counter() - t0, crashed=True)

    def warmup(self, n: int | None = None) -> dict[str, float]:
        """Start every session eagerly, in parallel, before any job is timed.

        WHY THIS EXISTS
        ───────────────
        Sessions are otherwise created lazily on a worker's first job, which puts `n × import Mathlib`
        inside whatever region the caller is measuring. That produced two contradictory throughput
        numbers from the same pool during S1 — 67 jobs/s over 600 jobs and 38 jobs/s over 200 — for no
        reason other than how much of the run the startup cost was amortised over. A benchmark that
        depends on its own job count is not measuring throughput.

        It also matters in production: the canonicalisation pass over ~182k proofs and the eval
        campaign both want workers hot before the clock starts, and both report a rate.

        Returns the measured startup cost and TOTAL Pss across the warmed pool. Total, because Pss is
        *proportional* set size: mathlib's mmapped oleans are divided among their sharers, so a single
        session reports ~6.9 GB while sixteen sharing sessions report ~0.9 GB each. Sizing a pool from
        a one-session reading therefore over-estimates the marginal cost of a worker by an order of
        magnitude — measured here rather than extrapolated.
        """
        target = n if n is not None else self.cfg.n_workers
        t0 = time.perf_counter()
        errors: list[str] = []

        def start(wid: int) -> None:
            try:
                self._acquire(wid)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"worker {wid}: {exc}")

        threads = [threading.Thread(target=start, args=(i,), daemon=True) for i in range(target)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=self.cfg.import_timeout_s + 60)
        wall = time.perf_counter() - t0
        if errors:
            raise RuntimeError(f"{len(errors)} worker(s) failed to warm up: {errors[0]}")

        total_pss = sum(getattr(s, "rss_bytes", lambda: 0)() for s in self._sessions.values())
        return {
            "workers": float(len(self._sessions)),
            "warmup_wall_s": round(wall, 2),
            "total_pss_gb": round(total_pss / 1e9, 2),
            "pss_per_worker_gb": round(total_pss / 1e9 / max(1, len(self._sessions)), 2),
        }

    def map(self, jobs: Iterable[Job]) -> Iterator[JobResult]:
        """Run jobs, yielding results in COMPLETION order. Never raises for a single job's failure."""
        job_list = list(jobs)
        if not job_list:
            return
        t0 = time.perf_counter()
        # BUNDLES: jobs sharing an `affinity` travel together, in input order, first occurrence
        # first; a job without one is a bundle of one — exactly the pre-affinity queue.
        bundles: list[list[tuple[int, Job]]] = []
        by_affinity: dict[str, list[tuple[int, Job]]] = {}
        for i, j in enumerate(job_list):
            if j.affinity is None:
                bundles.append([(i, j)])
            elif j.affinity in by_affinity:
                by_affinity[j.affinity].append((i, j))
            else:
                by_affinity[j.affinity] = [(i, j)]
                bundles.append(by_affinity[j.affinity])
        inbox: queue.Queue[list[tuple[int, Job]] | None] = queue.Queue()
        outbox: queue.Queue[JobResult] = queue.Queue()
        for b in bundles:
            inbox.put(b)

        n = min(self.cfg.n_workers, len(bundles))
        fatal: list[BaseException] = []
        alive = [n]
        alive_lock = threading.Lock()

        def worker(wid: int) -> None:
            busy = 0.0
            leaving = False
            while not leaving:
                try:
                    bundle = inbox.get_nowait()
                except queue.Empty:
                    # Leaving on an empty queue is decided UNDER `alive_lock`, the same lock a capped
                    # worker holds while handing a job back: otherwise the last healthy worker could
                    # see an empty queue, a capped one could then requeue, and nobody would take it.
                    with alive_lock:
                        if inbox.empty():
                            alive[0] -= 1
                            break
                    continue
                if bundle is None:
                    break
                for pos, (_, job) in enumerate(bundle):
                    t = time.perf_counter()
                    try:
                        res = self._run_one(wid, job)
                        # A worker past its restart cap answers "unavailable" INSTANTLY, so left in
                        # the loop it drains the whole queue as failures while its healthy siblings
                        # are mid-file — v5x lost 14,951 of 29,306 files that way in minutes. It
                        # hands the job back — with the rest of its bundle, so the affinity holds on
                        # whichever worker takes it — and leaves, unless it is the last worker
                        # standing, in which case the remaining jobs must still be answered or `map`
                        # would block forever.
                        if (not res.ok and res.error.startswith(f"worker {wid} unavailable")):
                            with alive_lock:
                                if alive[0] > 1:
                                    alive[0] -= 1
                                    inbox.put(bundle[pos:])
                                    busy += time.perf_counter() - t
                                    leaving = True
                                    break
                        outbox.put(res)
                    except BaseException as exc:  # noqa: BLE001
                        # A worker must never die holding a job: the queue would silently lose it
                        # and `map_ordered` would return a short list that looks complete.
                        fatal.append(exc)
                        outbox.put(JobResult(job.key, False, None, f"worker {wid} died: {exc}",
                                             wid, 1, 0.0, crashed=True))
                    busy += time.perf_counter() - t
            self.stats.worker_busy_s[wid] = self.stats.worker_busy_s.get(wid, 0.0) + busy

        threads = [threading.Thread(target=worker, args=(i,), daemon=True,
                                    name=f"repl-worker-{i}") for i in range(n)]
        for t in threads:
            t.start()

        for _ in range(len(job_list)):
            res = outbox.get()
            self.stats.jobs += 1
            yield res

        for t in threads:
            t.join(timeout=30)
        self.stats.wall_s += time.perf_counter() - t0
        if fatal:
            log.error("%d worker(s) died during map(): %s", len(fatal), fatal[0])

    def map_ordered(self, jobs: Sequence[Job]) -> list[JobResult]:
        """Run jobs and return results in INPUT order.

        Determinism matters more than latency for corpus builds: a shard whose contents depend on
        which worker happened to finish first is not reproducible, and §7.2's whole argument is that
        an epoch is reproducible from `(run_seed, epoch, example_id)`.
        """
        job_list = list(jobs)
        by_key: dict[str, JobResult] = {}
        for res in self.map(job_list):
            by_key[res.key] = res
        missing = [j.key for j in job_list if j.key not in by_key]
        if missing:
            raise RuntimeError(
                f"{len(missing)} job(s) produced no result, e.g. {missing[:3]}. A lost job would "
                "make a short list look complete, so this is an error rather than a gap."
            )
        return [by_key[j.key] for j in job_list]

    # ── lifecycle ────────────────────────────────────────────────────────────────────────────────
    def close(self) -> None:
        """Close every session. `__exit__` must leave zero `repl` processes behind."""
        if self._closed:
            return
        self._closed = True
        for wid, s in list(self._sessions.items()):
            self._retire(wid, s, "pool-closed")

    def orphan_pids(self) -> list[int]:
        """PIDs this pool started that are still RUNNING — the assertion behind the no-orphans test.

        A leaked `repl` holds several GB of Pss, so a suite that leaks one per case exhausts a 94 GB
        machine long before it reports anything useful.

        Zombies are excluded, and that exclusion is a real distinction rather than a convenience: a
        zombie has already released all its memory and merely awaits reaping, so counting it as a
        leak would report a resource problem that does not exist. `ReplSession.close()` reaps
        properly; this filter is defence in depth for the window between `kill()` and `wait()`.
        """
        alive: list[int] = []
        for pid in sorted(self._pids):
            try:
                out = subprocess.run(["ps", "-o", "pid=,stat=", "-p", str(pid)],
                                     capture_output=True, text=True, timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                continue
            if out.returncode != 0 or not out.stdout.strip():
                continue
            fields = out.stdout.split()
            state = fields[1] if len(fields) > 1 else ""
            if state.startswith("Z"):
                continue
            alive.append(pid)
        return alive

    def __enter__(self) -> ReplPool:
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def probe_worker_pss(paths: LeanPaths, *, warm: bool = True) -> dict[str, float]:
    """Measure one warmed session's Pss and command latency. Sets the production pool size.

    This is the first real measurement of the project and it re-scopes §9's eval budget: the pool
    caps at whatever `(ram_budget - olean_cache) / pss` allows, which on 94 GB is ~8 rather than the
    24 that `nproc` would suggest. §9's "1-2 hours across 24 cores" assumed the larger number.
    """
    out: dict[str, float] = {}
    t0 = time.perf_counter()
    with ReplSession(paths) as s:
        if warm:
            r = s.import_mathlib()
            out["import_wall_s"] = round(time.perf_counter() - t0, 2)
            if not r.ok:
                raise RuntimeError(f"import Mathlib failed: {r.error or r.errors}")
        t1 = time.perf_counter()
        probe = s.run("theorem _pss_probe (n : Nat) : n + 0 = n := by simp")
        out["reused_cmd_s"] = round(time.perf_counter() - t1, 3)
        out["reused_cmd_clean"] = float(probe.clean())
        out["pss_gb"] = round(s.rss_bytes() / 1e9, 2)
    return out


def recommend_workers(marginal_pss_gb: float, ram_gb: float, *, first_worker_gb: float = 7.0,
                      reserve_gb: float = 24.0, hard_cap: int = 24) -> int:
    """Workers that fit in RAM, given the MARGINAL cost of a worker.

    THE MEASUREMENT THAT CHANGED THIS FUNCTION
    ──────────────────────────────────────────
    An earlier version divided the budget by a *single session's* Pss (measured 6.86 GB on node1) and
    concluded ~10 workers. That is wrong by more than an order of magnitude, because Pss is
    **proportional** set size: mathlib's ~5.8 GB of mmapped oleans are divided among their sharers, so
    the same pages that cost one session 5.8 GB cost sixteen sessions 0.36 GB each. Measured total Pss
    across a warmed pool on node1:

        1 worker  →  6.85 GB total  (6.85 per worker)
        8 workers → 10.19 GB total  (1.27 per worker)
       16 workers → 13.98 GB total  (0.87 per worker)
       24 workers → 17.79 GB total  (0.74 per worker)

    So the marginal cost of a worker is ~0.7 GB, not ~7, and **RAM is not the binding constraint** —
    24 workers cost 18 GB of 94. The constraint is CPU, and the throughput curve says so: speedup is
    11.56x at 16 workers and 15.09x at 24, i.e. efficiency falling from 87% at 4 workers to 63% at 24.

    That is the favourable direction for whitepaper §9's eval budget, which assumed the pool would cap
    around 8. Use `ReplPool.warmup()["pss_per_worker_gb"]` at the target size to get the marginal
    figure; passing a single-session reading here will silently under-provision.
    """
    if marginal_pss_gb <= 0:
        return 1
    budget = max(0.0, ram_gb - first_worker_gb - reserve_gb)
    return max(1, min(hard_cap, 1 + int(budget // marginal_pss_gb)))


# ══ GAP-RUNS-014 — the in-job memory bound ═══════════════════════════════════════════════════════
def guarded_candidates(session: Any, items: Iterable[Any], check: Callable[[Any], Any],
                       mark_unverified: Callable[[Any, float], Any], *,
                       limit_gb: float | None = DEFAULT_WORKER_RSS_GB,
                       resume_if_dead: bool = False
                       ) -> tuple[list[Any], list[Any], float | None]:
    """Run `check(item)` per candidate with an RSS sample BETWEEN candidates. GAP-RUNS-014's fix.

    WHY THIS EXISTS
    ───────────────
    `ReplPool`'s `recycle_after_rss_gb` guard runs only in `_acquire`, i.e. once per JOB — and one
    verification job is a whole target group of 64 candidates, so a runaway elaboration inside a
    job was invisible to it. Measured: one malformed `rw` chain drove a single worker 4.5 → 40 GB
    in 45 seconds, and at 8 workers the same target peaked at 89.2 GB on a 93 GB box and OOM-killed
    node1 twice. A `--timeout-s` cannot substitute (45 s against a 300 s default), so the sample
    has to live INSIDE the job.

    THE SAMPLING POINT, AND ITS HONEST LIMIT
    ────────────────────────────────────────
    After each candidate's `check` returns — the finest granularity the session API affords from
    the job's own thread, because `ReplSession` is strictly one-request-one-reply and the thread is
    blocked inside `send` while Lean elaborates. `rss_bytes()` is one `/proc` read (~µs against a
    ~1 s Lean check), so per-candidate sampling costs nothing. The residual window is a SINGLE
    candidate's elaboration, bounded by that candidate's timeout; the pool-level
    `max_total_rss_gb` and the 8-worker envelope are what stand in that window.

    THE SEMANTICS, WHICH BOTH CALLERS MUST SHARE
    ────────────────────────────────────────────
    On the first sample past `limit_gb`, the IN-FLIGHT candidate's result is REPLACED by
    `mark_unverified(item, gb)` — a VERDICT (unverified), not a crash and not a hole, because the
    pass@k estimator wants a verdict row — the session is retired (deliberate, so it never spends
    the worker's failure budget), and the un-attempted remainder is returned for the caller to
    re-enqueue on a fresh session (`map_rounds`). The in-flight result is replaced rather than
    kept because a verdict computed by a worker past its memory bound is exactly what the ledger
    refuses to trust — and the candidate that drove the worker there is unverified by decision.

    Returns `(results, remaining, tripped_gb)`; `remaining` is empty and `tripped_gb` is `None`
    when nothing tripped. STRICT PROGRESS: `remaining` is always at least one item shorter than
    `items`, which is what makes `map_rounds` terminate.

    `resume_if_dead` (off by default, so both existing callers are unchanged) stops at the first
    candidate after which the session is no longer `alive` — a timeout poisons it — keeps that
    candidate's own result, and returns the rest as `remaining` with `tripped_gb` still `None`.
    Without it every later candidate on a dead session fails instantly into its caller's exception
    branch; with it they run on a fresh session next round. `partial_verify.py` turns it on, because
    a timeout there is a 60 s label on one frame and must not cost the chunk behind it.
    """
    todo = list(items)
    results: list[Any] = []
    for i, item in enumerate(todo):
        results.append(check(item))
        rss = getattr(session, "rss_bytes", lambda: 0)()
        gb = rss / 1e9 if rss else 0.0
        if limit_gb is not None and gb > limit_gb:
            results[-1] = mark_unverified(item, gb)
            retire = getattr(session, "retire", None)
            if retire is not None:
                retire()
            else:  # a session without `retire` still must not be handed back holding the memory
                session.close()
            return results, todo[i + 1:], gb
        if resume_if_dead and not getattr(session, "alive", True) and i + 1 < len(todo):
            return results, todo[i + 1:], None
    return results, [], None


def map_rounds(pool: ReplPool, items: Sequence[Any],
               make_job: Callable[[int, int, Any], Job]) -> Iterator[JobResult]:
    """`pool.map` in ROUNDS: a result whose `value["resume"]` is not `None` re-enqueues that item.

    The companion to `guarded_candidates`: a job that tripped the in-job RSS bound returns its
    un-attempted remainder as `resume`, and the next round runs it on a FRESH session — which is
    how "the job's other candidates still verify" is true even though a `work` body holds exactly
    one session. Terminates because `guarded_candidates` consumes at least one candidate per trip,
    so every resumed item is strictly smaller than its parent. Yields every `JobResult` (a resumed
    job yields once per round); a failed job (timeout, crash, admission refusal) is yielded and
    NOT resumed — the pool already classified it as infrastructure.
    """
    pending = list(items)
    round_no = 0
    while pending:
        jobs = [make_job(round_no, i, it) for i, it in enumerate(pending)]
        nxt: list[Any] = []
        for res in pool.map(jobs):
            if res.ok and isinstance(res.value, dict) and res.value.get("resume") is not None:
                nxt.append(res.value["resume"])
            yield res
        pending = nxt
        round_no += 1
