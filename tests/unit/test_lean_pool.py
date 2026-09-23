"""The pool's failure handling, tested against a mock worker so it runs in the fast tier.

These are the invariants most worth testing and least worth paying ~14 s per session to test. The
mock returns each request's own key, so a crossed reply is *detectable* rather than merely
suspected — which is the whole point, since GAP-M1-001's real danger is one proof's verdict being
attributed to another.
"""

from __future__ import annotations

import itertools
import threading
import time

import pytest

from scmd.lean.pool import Job, PoolConfig, ReplPool, recommend_workers
from scmd.lean.repl import ReplOutcome, ReplPoisoned, ReplResult

_pid_counter = itertools.count(9000)


class MockSession:
    """Mimics `ReplSession` closely enough to exercise every pool path.

    A request echoes its own `key` back, so `test_a_replaced_worker_answers_the_next_job_correctly`
    can assert the reply belongs to the request rather than to its predecessor.
    """

    #: class-level so tests can script failures across worker restarts
    fail_plan: dict[str, str] = {}
    created: list["MockSession"] = []
    closed: list["MockSession"] = []

    def __init__(self, *, delay: float = 0.0, pss_gb: float = 4.0,
                 grow_gb_per_send: float = 0.0):
        self.poisoned: str | None = None
        self.jobs_served = 0
        self.delay = delay
        self._pss = pss_gb
        #: GAP-RUNS-014: a constant RSS cannot express a runaway, so the in-job bound would be
        #: untestable against it. Growth is MONOTONE per request served, which is the real
        #: session's shape — a verification worker retains every environment it elaborates.
        self.grow_gb_per_send = grow_gb_per_send
        self.spent = False
        self.pid = next(_pid_counter)
        self.seen: list[str] = []
        MockSession.created.append(self)

    @property
    def alive(self) -> bool:
        return self.poisoned is None

    def rss_bytes(self) -> int:
        return int(self._pss * 1e9)

    def import_mathlib(self, **_kw):
        return ReplResult(True, raw={"env": 0})

    def send(self, payload, *, timeout_s=300):
        if self.poisoned is not None:
            raise ReplPoisoned(f"poisoned: {self.poisoned}")
        self._pss += self.grow_gb_per_send
        key = payload.get("key", "?")
        self.seen.append(key)
        if self.delay:
            time.sleep(self.delay)
        mode = MockSession.fail_plan.pop(key, None)
        if mode == "timeout":
            self.poisoned = f"timed out after {timeout_s}s"
            return ReplResult(False, error=f"REPL timed out after {timeout_s}s",
                              outcome=ReplOutcome.TIMEOUT)
        if mode == "crash":
            self.poisoned = "process exited with code -9"
            return ReplResult(False, error="REPL exited with code -9",
                              outcome=ReplOutcome.CRASH)
        if mode == "error":
            raw = {"env": 1, "messages": [{"severity": "error", "data": f"bad {key}"}]}
            self.jobs_served += 1
            return ReplResult(True, raw=raw, outcome=ReplOutcome.ERROR)
        self.jobs_served += 1
        # The echo: `env` carries the key so a crossed reply is visible.
        return ReplResult(True, raw={"env": 1, "echo": key}, outcome=ReplOutcome.CLEAN)

    def retire(self):
        """Deliberate closure, as `ReplSession.retire` — `spent` is what the pool reads."""
        self.spent = True
        self.close()

    def close(self):
        self.poisoned = self.poisoned or "closed"
        MockSession.closed.append(self)


@pytest.fixture(autouse=True)
def _reset_mock():
    MockSession.fail_plan = {}
    MockSession.created = []
    MockSession.closed = []
    yield
    MockSession.fail_plan = {}


def jobs(n, prefix="j"):
    return [Job(key=f"{prefix}{i}", payload={"key": f"{prefix}{i}"}) for i in range(n)]


def pool(n_workers=4, **kw):
    cfg = PoolConfig(n_workers=n_workers, warm="none", **kw)
    return ReplPool(cfg, session_factory=MockSession)


# ══ ordering and completeness ════════════════════════════════════════════════════════════════════
def test_map_ordered_returns_input_order_despite_completion_order():
    """A shard whose contents depend on which worker finished first is not reproducible, and §7.2's
    argument is that an epoch IS reproducible from (run_seed, epoch, example_id)."""
    delays = itertools.cycle([0.02, 0.0, 0.01, 0.0])

    def factory():
        return MockSession(delay=next(delays))

    with ReplPool(PoolConfig(n_workers=4, warm="none"), session_factory=factory) as p:
        js = jobs(24)
        res = p.map_ordered(js)
    assert [r.key for r in res] == [j.key for j in js]
    assert all(r.result.raw["echo"] == r.key for r in res), "a reply was matched to the wrong request"


def test_map_yields_every_job_exactly_once():
    with pool() as p:
        got = [r.key for r in p.map(jobs(50))]
    assert sorted(got) == sorted(j.key for j in jobs(50))
    assert len(got) == len(set(got))


def test_empty_job_list_is_a_no_op():
    with pool() as p:
        assert list(p.map([])) == []
        assert p.map_ordered([]) == []


def test_single_worker_is_equivalent_to_sequential():
    with pool(n_workers=1) as p:
        res = p.map_ordered(jobs(10))
    assert [r.key for r in res] == [f"j{i}" for i in range(10)]
    assert len({r.worker_id for r in res}) == 1


def test_more_workers_than_jobs_does_not_start_idle_sessions():
    """Starting a session costs ~14 s of `import Mathlib`; spawning 16 for 3 jobs wastes minutes."""
    with pool(n_workers=16) as p:
        p.map_ordered(jobs(3))
    assert len(MockSession.created) <= 3


# ══ crash recovery — M1-C-02 ═════════════════════════════════════════════════════════════════════
def test_a_crash_mid_queue_loses_no_work_and_retries_exactly_once():
    """The multiset of results must equal the multiset of jobs. A lost job would make a short list
    look complete, which is why `map_ordered` raises rather than returning one."""
    MockSession.fail_plan = {"j7": "crash"}
    with pool(n_workers=4) as p:
        res = p.map_ordered(jobs(20))
    assert [r.key for r in res] == [f"j{i}" for i in range(20)]
    j7 = next(r for r in res if r.key == "j7")
    assert j7.attempts == 2, "the job must be retried exactly once, not zero and not twice"
    assert j7.ok and j7.result.raw["echo"] == "j7"
    assert p.stats.crashes == 1 and p.stats.retries == 1


def test_a_timeout_is_retried_and_reported_as_a_timeout_when_it_persists():
    """A persistent timeout must surface as `timed_out`, never as a Lean verdict."""
    MockSession.fail_plan = {"j3": "timeout"}
    with pool(n_workers=2) as p:
        res = p.map_ordered(jobs(6))
    j3 = next(r for r in res if r.key == "j3")
    assert j3.ok and j3.attempts == 2, "one timeout should be survivable via the retry"
    assert p.stats.timeouts == 1


def test_a_job_that_always_times_out_is_reported_not_scored():
    """M1's central honesty property, at pool level: infrastructure is never a mathematical result."""
    class AlwaysTimeout(MockSession):
        def send(self, payload, *, timeout_s=300):
            if self.poisoned is not None:
                raise ReplPoisoned("poisoned")
            self.poisoned = "timed out"
            return ReplResult(False, error=f"REPL timed out after {timeout_s}s",
                              outcome=ReplOutcome.TIMEOUT)

    with ReplPool(PoolConfig(n_workers=1, warm="none"), session_factory=AlwaysTimeout) as p:
        res = p.map_ordered(jobs(1))
    r = res[0]
    assert not r.ok and r.timed_out
    assert r.outcome is ReplOutcome.TIMEOUT
    assert not r.is_verdict, "a timeout must never be counted as a failure to prove"


def test_a_replaced_worker_answers_the_next_job_correctly():
    """THE desync test, and the reason GAP-M1-001 matters.

    After a timeout the old session is discarded and a fresh one serves the following job. The mock
    echoes each request's key, so a reply served from the previous session's stream would show up
    here as a mismatch rather than as an unexplained slowdown.
    """
    MockSession.fail_plan = {"j2": "timeout"}
    with pool(n_workers=1) as p:
        res = p.map_ordered(jobs(6))
    assert all(r.ok for r in res)
    assert all(r.result.raw["echo"] == r.key for r in res)
    # The poisoned session must not have served anything after it was retired.
    poisoned = [s for s in MockSession.created if s.seen and s.seen[-1] == "j2"]
    assert poisoned, "expected a session that saw j2"
    assert poisoned[0].seen.count("j2") == 1


def test_one_failing_job_does_not_poison_its_neighbours():
    MockSession.fail_plan = {"j5": "crash"}
    with pool(n_workers=4) as p:
        res = p.map_ordered(jobs(20))
    assert sum(1 for r in res if r.ok) == 20
    assert sum(r.attempts for r in res) == 21, "exactly one extra attempt overall"


def test_a_lean_error_is_a_success_for_the_pool():
    """An `error` outcome is a genuine answer about the source, so the pool must not retry it.

    Retrying would double the cost of the ~half of eval samples that legitimately fail to compile.
    """
    MockSession.fail_plan = {"j1": "error"}
    with pool(n_workers=2) as p:
        res = p.map_ordered(jobs(4))
    j1 = next(r for r in res if r.key == "j1")
    assert j1.ok and j1.attempts == 1
    assert j1.outcome is ReplOutcome.ERROR and j1.is_verdict
    assert not j1.result.clean()
    assert p.stats.retries == 0


def test_restart_cap_stops_a_broken_environment_instead_of_thrashing():
    """A systematically broken environment must stop the pool, not consume it."""
    class AlwaysCrash(MockSession):
        def send(self, payload, *, timeout_s=300):
            self.poisoned = "dead"
            return ReplResult(False, error="dead", outcome=ReplOutcome.CRASH)

    cfg = PoolConfig(n_workers=1, warm="none", max_restarts_per_worker=3)
    with ReplPool(cfg, session_factory=AlwaysCrash) as p:
        res = p.map_ordered(jobs(10))
    assert all(not r.ok for r in res)
    assert len(MockSession.created) <= 4, "restarts must be capped, not unbounded"


# ══ recycling ════════════════════════════════════════════════════════════════════════════════════
def test_sessions_are_recycled_after_the_job_budget():
    """Elaborated environments accumulate; recycling bounds that at ~30 ms amortised per job."""
    with pool(n_workers=1, recycle_after_jobs=3) as p:
        p.map_ordered(jobs(10))
    assert p.stats.recycles >= 2
    assert len(MockSession.created) >= 3


def test_sessions_are_recycled_when_pss_grows_past_the_budget():
    def factory():
        return MockSession(pss_gb=9.0)
    cfg = PoolConfig(n_workers=1, warm="none", recycle_after_rss_gb=8.0)
    with ReplPool(cfg, session_factory=factory) as p:
        p.map_ordered(jobs(4))
    assert p.stats.recycles >= 1
    assert p.stats.rss_peak_gb == pytest.approx(9.0)


# ══ lifecycle ════════════════════════════════════════════════════════════════════════════════════
def test_exit_closes_every_session():
    """A leaked `repl` holds ~4 GB of Pss; one per test case exhausts 94 GB long before the suite
    finishes."""
    with pool(n_workers=3) as p:
        p.map_ordered(jobs(9))
    assert len(MockSession.closed) == len(MockSession.created) > 0


def test_close_is_idempotent():
    p = pool(n_workers=2)
    p.map_ordered(jobs(4))
    p.close()
    n = len(MockSession.closed)
    p.close()
    assert len(MockSession.closed) == n


def test_a_worker_that_dies_holding_a_job_still_produces_a_result():
    """Otherwise the queue silently loses it and `map_ordered` returns a short list."""
    class Exploding(MockSession):
        def send(self, payload, *, timeout_s=300):
            raise MemoryError("cgroup limit")

    with ReplPool(PoolConfig(n_workers=2, warm="none"), session_factory=Exploding) as p:
        res = p.map_ordered(jobs(6))
    assert len(res) == 6
    assert all(not r.ok and r.crashed for r in res)


def test_pool_requires_paths_or_a_factory():
    with pytest.raises(ValueError, match="either `paths` or a `session_factory`"):
        ReplPool(PoolConfig())


def test_stats_are_reported_as_a_dict_for_the_module_report():
    with pool(n_workers=2) as p:
        p.map_ordered(jobs(8))
    d = p.stats.as_dict()
    assert d["jobs"] == 8 and d["timeouts"] == 0
    assert d["jobs_per_s"] > 0 and d["wall_s"] >= 0


def test_concurrency_is_real():
    """If the pool serialised, 8 jobs at 40 ms would take ~320 ms rather than ~80 ms."""
    def factory():
        return MockSession(delay=0.04)
    with ReplPool(PoolConfig(n_workers=4, warm="none"), session_factory=factory) as p:
        t0 = time.perf_counter()
        p.map_ordered(jobs(8))
        wall = time.perf_counter() - t0
    assert wall < 0.22, f"8 jobs x 40 ms on 4 workers took {wall:.3f}s — not running concurrently"


def test_map_is_thread_safe_under_a_shared_pool():
    """Two callers sharing a pool must not interleave results onto each other's keys."""
    out: dict[str, list[str]] = {}
    with pool(n_workers=4) as p:
        def run(tag):
            out[tag] = [r.key for r in p.map_ordered(jobs(10, prefix=tag))]
        ts = [threading.Thread(target=run, args=(t,)) for t in ("a", "b")]
        for t in ts:
            t.start()
        for t in ts:
            t.join(timeout=30)
    assert out["a"] == [f"a{i}" for i in range(10)]
    assert out["b"] == [f"b{i}" for i in range(10)]


# ══ sizing ═══════════════════════════════════════════════════════════════════════════════════════
def test_recommend_workers_uses_the_marginal_cost_of_a_worker():
    """The argument is MARGINAL Pss, and passing a single-session reading under-provisions by ~10x.

    Measured on node1 (warmed pool, total Pss): 6.85 GB at n=1 falling to 0.74 GB per worker at
    n=24, because Pss divides the shared mmapped oleans among their sharers. So 24 workers cost
    17.79 GB of 94 — RAM is not the binding constraint, CPU is, and §9's eval budget is limited by
    the throughput curve rather than by memory.
    """
    # node1 with the measured marginal figure: comfortably at the cap.
    assert recommend_workers(0.74, 94.0) == 24
    # The old mistake, for contrast: feeding a single-session Pss gives a far smaller pool. It must
    # still be >= 1 and must NOT silently exceed the budget.
    assert 1 <= recommend_workers(6.86, 94.0) < 24
    # The laptop: 45 GB, same marginal cost. (45 - 7 first worker - 24 reserve) / 0.74 = 18.9 -> 18,
    # plus the first worker = 19.
    assert recommend_workers(0.74, 45.0) == 19
    # A trainer already holding most of RAM must still leave one worker rather than zero.
    assert recommend_workers(0.74, 26.0) >= 1
    assert recommend_workers(0.0, 94.0) == 1           # unmeasured: do not guess high
    # Monotone in the budget, which a boundary error would break.
    assert recommend_workers(0.74, 40.0) <= recommend_workers(0.74, 94.0)


def test_warmup_starts_every_worker_and_reports_total_pss():
    """Warmup exists because lazy start put `n x import Mathlib` inside the timed region.

    That produced 67 jobs/s and 38 jobs/s from the same 16-worker pool depending only on the job
    count — a benchmark that measures its own amortisation, not throughput.
    """
    def factory():
        return MockSession(pss_gb=0.8)

    with ReplPool(PoolConfig(n_workers=6, warm="none"), session_factory=factory) as p:
        m = p.warmup()
        assert m["workers"] == 6
        assert len(MockSession.created) == 6, "every worker must be started, not just the first"
        assert m["total_pss_gb"] == pytest.approx(4.8, abs=0.01)
        assert m["pss_per_worker_gb"] == pytest.approx(0.8, abs=0.01)
        # A warmed pool must not re-create sessions on the first job.
        p.map_ordered(jobs(6))
        assert len(MockSession.created) == 6


def test_warmup_failure_is_loud():
    """A pool that silently comes up short would report a throughput per worker that is wrong by
    exactly the number of workers that failed to start."""
    class Broken(MockSession):
        def __init__(self):
            raise RuntimeError("worker failed to import Mathlib")

    with ReplPool(PoolConfig(n_workers=4, warm="none"), session_factory=Broken) as p:
        with pytest.raises(RuntimeError, match="failed to warm up"):
            p.warmup()


# ══ multi-round-trip jobs ════════════════════════════════════════════════════════════════════════
# `Job.work` exists because declaration extraction is TWO requests that must land in the same
# session: `run_file` establishes an environment id, and the `#eval` that lists the module's
# declarations must run in that id. Two independent pool jobs could not express it — a recycle or a
# restart between them would invalidate the env.
def test_a_work_job_runs_on_the_live_session_and_returns_its_value():
    def work(session, timeout_s):
        first = session.send({"key": "step1"}, timeout_s=timeout_s)
        second = session.send({"key": "step2"}, timeout_s=timeout_s)
        return second, {"steps": [first.raw["echo"], second.raw["echo"]]}

    with pool(n_workers=1) as p:
        res = p.map_ordered([Job(key="two-step", work=work)])
    assert res[0].ok and res[0].value == {"steps": ["step1", "step2"]}
    assert MockSession.created[0].seen == ["step1", "step2"], "both requests hit ONE session"


def test_a_timeout_inside_a_work_job_is_still_a_timeout_with_one_retry():
    """The pool must classify a `work` job exactly as it classifies a payload job.

    If the second request times out, the session is poisoned, the worker is replaced and the WHOLE
    job is retried — re-elaborating the file, because a fresh env is the only correct starting point.
    """
    MockSession.fail_plan = {"b1": "timeout"}
    calls = []

    def work(session, timeout_s):
        calls.append(1)
        session.send({"key": "a"}, timeout_s=timeout_s)
        r = session.send({"key": f"b{len(calls)}"}, timeout_s=timeout_s)
        return r, ("retried" if len(calls) > 1 else "first")

    with pool(n_workers=1) as p:
        res = p.map_ordered([Job(key="t", work=work)])
    assert res[0].ok and res[0].attempts == 2 and res[0].value == "retried"
    assert p.stats.timeouts == 1 and p.stats.retries == 1
    assert len(MockSession.created) == 2, "the poisoned worker must be replaced, not reused"


def test_a_work_job_that_raises_is_reported_as_our_bug_and_not_retried():
    """A `work` body raising is deterministic — retrying it buys a ~14 s restart and the same crash.

    It is still not a verdict: `is_verdict` stays False, because a Python exception says nothing
    about the Lean source. That distinction is what stops a code defect from being recorded as a
    proof that failed to close.
    """
    calls = []

    def work(session, timeout_s):
        calls.append(1)
        raise ValueError("offset arithmetic went wrong")

    with pool(n_workers=1) as p:
        res = p.map_ordered([Job(key="boom", work=work)])
    assert calls == [1], "a deterministic bug must not be retried"
    assert not res[0].ok and not res[0].is_verdict
    assert "job body raised ValueError" in res[0].error
    assert "offset arithmetic" in res[0].error


def test_a_payload_job_still_carries_no_value():
    with pool(n_workers=1) as p:
        res = p.map_ordered(jobs(1))
    assert res[0].ok and res[0].value is None


# ══ recycling is not failing ══════════════════════════════════════════════════════════════════════
# The distinction cost 7,674 of 8,100 files in the first full corpus run. `max_restarts_per_worker`
# exists to stop a systematically broken environment from consuming the pool; a SCHEDULED recycle is
# the opposite of that, and both went through the same counter. At `recycle_after_jobs=20` an
# 8,169-file pass recycles each worker ~25 times, so a cap of 10 killed every worker a third of the
# way in and every remaining job returned "worker N unavailable".
def test_scheduled_recycling_does_not_consume_the_failure_budget():
    """500 jobs at a 5-job recycle budget is 100 recycles — none may count as a failure restart."""
    cfg = PoolConfig(n_workers=1, warm="none", recycle_after_jobs=5, max_restarts_per_worker=3)
    with ReplPool(cfg, session_factory=MockSession) as p:
        res = p.map_ordered(jobs(60))
    assert all(r.ok for r in res), [r.error for r in res if not r.ok][:2]
    assert p.stats.recycles >= 11, p.stats.as_dict()
    assert p.stats.restarts == 0, "a scheduled recycle is not a restart"


def test_a_session_the_job_retires_is_a_recycle_not_a_restart():
    """A job that frees its own memory must not spend the worker's failure budget.

    The corpus pass retires a session after every heavy file, because it holds a 2-3 GB environment it
    will never reuse. At 282 heavy files over 16 workers that is ~18 deliberate replacements per
    worker, against a cap of 10.
    """
    class Retirable(MockSession):
        def __init__(self, **kw):
            super().__init__(**kw)
            self.spent = False

        def retire(self):
            self.spent = True
            self.close()

    def work(session, timeout_s):
        r = session.send({"key": "one"}, timeout_s=timeout_s)
        session.retire()
        return r, session.pid

    cfg = PoolConfig(n_workers=1, warm="none", max_restarts_per_worker=2)
    with ReplPool(cfg, session_factory=Retirable) as p:
        res = p.map_ordered([Job(key=f"j{i}", work=work) for i in range(8)])
    assert all(r.ok for r in res), [r.error for r in res if not r.ok][:2]
    assert len({r.value for r in res}) == 8, "each job must have run on a fresh session"
    assert p.stats.restarts == 0
    assert p.stats.recycles == 7, p.stats.as_dict()


def test_a_failing_worker_still_hits_the_cap():
    """The relaxation must not remove the protection it was relaxing."""
    class AlwaysCrash(MockSession):
        def send(self, payload, *, timeout_s=300):
            self.poisoned = "dead"
            return ReplResult(False, error="dead", outcome=ReplOutcome.CRASH)

    cfg = PoolConfig(n_workers=1, warm="none", max_restarts_per_worker=3, recycle_after_jobs=10 ** 9)
    with ReplPool(cfg, session_factory=AlwaysCrash) as p:
        res = p.map_ordered(jobs(10))
    assert all(not r.ok for r in res)
    assert any("FAILURE restarts" in r.error for r in res), [r.error for r in res][:2]
    assert len(MockSession.created) <= 4


# ══ timeout policy + a capped worker must not drain the queue (v5x, 2026-09-13) ════════════════════
def test_a_capped_worker_hands_its_jobs_back_instead_of_failing_them():
    """One broken worker answered "unavailable" instantly and drained 14,951 files as failures."""
    cfg = PoolConfig(n_workers=3, warm="none", max_restarts_per_worker=1)
    with ReplPool(cfg, session_factory=MockSession) as p:
        p._restarts[0] = 1          # worker 0 has spent its failure budget
        res = p.map_ordered(jobs(30))
    assert all(r.ok for r in res), [r.error for r in res if not r.ok][:3]
    assert all(r.worker_id != 0 for r in res)


def test_when_every_worker_is_capped_the_jobs_still_return():
    cfg = PoolConfig(n_workers=3, warm="none", max_restarts_per_worker=1)
    with ReplPool(cfg, session_factory=MockSession) as p:
        for w in range(3):
            p._restarts[w] = 1
        res = p.map_ordered(jobs(12))
    assert len(res) == 12 and all(not r.ok for r in res)


def test_timeout_policy_no_retry_and_not_a_failure_restart():
    MockSession.fail_plan = {"j1": "timeout", "j2": "timeout", "j3": "timeout"}
    cfg = PoolConfig(n_workers=1, warm="none", max_restarts_per_worker=1,
                     retry_timeouts=False, timeouts_count_as_failures=False)
    with ReplPool(cfg, session_factory=MockSession) as p:
        res = p.map_ordered(jobs(6))
    by = {r.key: r for r in res}
    assert all(by[k].timed_out and by[k].attempts == 1 for k in ("j1", "j2", "j3"))
    assert all(by[k].ok for k in ("j0", "j4", "j5")), "timeouts must not cap the worker"
    assert p.stats.retries == 0


def test_the_default_timeout_policy_is_unchanged():
    MockSession.fail_plan = {"j1": "timeout"}
    with pool(n_workers=1) as p:
        res = p.map_ordered(jobs(3))
    assert next(r for r in res if r.key == "j1").attempts == 2
    assert p.stats.retries == 1


# ══ affinity (X-055): one target's chunks on the worker that holds its header ════════════════════
def _affine(n_targets, chunks, prefix="a"):
    return [Job(key=f"{prefix}{t}.{c}", payload={"key": f"{prefix}{t}.{c}"}, affinity=f"t{t}")
            for c in range(chunks) for t in range(n_targets)]


def test_jobs_sharing_an_affinity_run_on_one_worker_in_input_order():
    """Chunks of one target interleaved in the INPUT still land together, in order — the input here
    is deliberately round-robin across targets, which is the order that would evict headers."""
    delays = itertools.cycle([0.003, 0.0, 0.001])

    def factory():
        return MockSession(delay=next(delays))

    cfg = PoolConfig(n_workers=4, warm="none")
    with ReplPool(cfg, session_factory=factory) as p:
        res = p.map_ordered(_affine(6, 5))
    assert all(r.ok for r in res)
    by_target: dict[str, set[int]] = {}
    for r in res:
        by_target.setdefault(r.key.split(".")[0], set()).add(r.worker_id)
    assert all(len(w) == 1 for w in by_target.values()), by_target
    for s in MockSession.created:
        for t in {k.split(".")[0] for k in s.seen}:
            mine = [k for k in s.seen if k.split(".")[0] == t]
            assert mine == sorted(mine, key=lambda k: int(k.split(".")[1])), mine


def test_no_affinity_schedules_exactly_as_before():
    """`affinity=None` is a bundle of one: every job is its own unit, as every existing caller
    (corpus, gate, goldhyp, nearmiss, the v5 bank) was written against."""
    cfg = PoolConfig(n_workers=3, warm="none")
    with ReplPool(cfg, session_factory=lambda: MockSession(delay=0.005)) as p:
        res = p.map_ordered(jobs(12))
    assert [r.key for r in res] == [f"j{i}" for i in range(12)] and all(r.ok for r in res)
    # With a job that takes real time, three single-job units spread over the workers; a bundle
    # would have pinned them to one.
    assert len({r.worker_id for r in res}) > 1


def test_a_capped_worker_hands_back_the_REST_of_its_bundle():
    """The hand-back must carry the remainder together, or the affinity silently breaks exactly
    when a worker is lost."""
    cfg = PoolConfig(n_workers=3, warm="none", max_restarts_per_worker=1)
    with ReplPool(cfg, session_factory=MockSession) as p:
        p._restarts[0] = 1          # worker 0 has spent its failure budget
        res = p.map_ordered(_affine(4, 6))
    assert all(r.ok for r in res), [r.error for r in res if not r.ok][:3]
    by_target: dict[str, set[int]] = {}
    for r in res:
        by_target.setdefault(r.key.split(".")[0], set()).add(r.worker_id)
    assert all(len(w) == 1 and 0 not in w for w in by_target.values()), by_target
