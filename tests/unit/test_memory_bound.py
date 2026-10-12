"""GAP-RUNS-014 — the verifier's memory bound, tested at every layer that carries it.

THE INCIDENT THESE TESTS PIN
────────────────────────────
One malformed candidate (`rw [<- Finset.mem_coe, Finset.filter_union, , , ]`) drove a single
verification worker 4.5 → 40 GB in 45 seconds; at 8 workers the same target peaked at 89.2 GB on a
93 GB box and the kernel OOM killer took node1 down twice. The pool's only RSS guard ran once per
JOB (`ReplPool._acquire`), and one verification job is a whole target group of 64 candidates, so
nothing could fire inside the window. A `--timeout-s` cannot substitute: 45 s against a 300 s
default.

THE CONTRACT, WHICH BOTH CALLERS MUST SHARE
───────────────────────────────────────────
An in-job RSS sample BETWEEN candidates (`scmd.lean.pool.guarded_candidates` — the one
implementation both `tools/measure/verify_pool.py` and `scmd.eval.gate.verify_throughput` consume,
so the semantics cannot drift): past the per-worker bound the session is retired and the in-flight
candidate is recorded UNVERIFIED — a VERDICT, not a crash and not a hole, because the estimator
wants a verdict row — while the un-attempted remainder re-runs on a fresh session (`map_rounds`).
Plus a pool-level total bound (`PoolConfig.max_total_rss_gb`) past which the pool refuses to admit
new jobs. And the bounds must be INERT when healthy: a normal run's verdicts are byte-identical
with the bounds on and off.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.lean.pool import (DEFAULT_POOL_TOTAL_RSS_GB, DEFAULT_WORKER_RSS_GB, Job, PoolConfig,
                            ReplPool, guarded_candidates, map_rounds)
from scmd.lean.repl import ReplOutcome, ReplResult
from tests.unit.test_lean_pool import MockSession

REPO = Path(__file__).resolve().parent.parent.parent


def _verify_pool_mod():
    """Import the tool by path — `tools/` is not a package and must not become one for a test."""
    spec = importlib.util.spec_from_file_location(
        "_verify_pool_under_test", REPO / "tools" / "measure" / "verify_pool.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(autouse=True)
def _reset_mock():
    MockSession.fail_plan = {}
    MockSession.created = []
    MockSession.closed = []
    yield
    MockSession.fail_plan = {}


def _verdict(**kw):
    base = dict(verified=True, admissible=True, correct=True, status="ok",
                decided_at="stage2", errors=(), outside_base=())
    base.update(kw)
    return SimpleNamespace(**base)


def inflating_verifier(session, *, runaway="boom", to_gb=40.0):
    """A fake M1 verifier that reproduces the incident's shape: one candidate whose elaboration
    balloons the SESSION. The verdict it returns for that candidate is deliberately `verified=True`
    so the tests can prove the guard REPLACES it rather than trusting a number computed by a worker
    past its bound."""
    def vf(src, spec):
        del spec
        if runaway in src:
            session._pss = to_gb
        return _verdict()
    return vf


def rows(n, *, runaway_at=None):
    out = []
    for i in range(n):
        src = "boom" if i == runaway_at else f"exact h{i}"
        out.append({"variant": "v", "decl": "Foo.bar", "draw": i,
                    "base_names": ["Nat.add_comm"], "source": src})
    return out


# ══ the in-job bound, at the shared implementation ═══════════════════════════════════════════════
def test_guarded_candidates_samples_between_candidates_and_stops_at_the_first_reading_past_bound():
    session = MockSession(pss_gb=2.0)
    seen = []

    def check(item):
        if item == "b":
            session._pss = 40.0
        seen.append(item)
        return f"ok-{item}"

    results, remaining, gb = guarded_candidates(session, ["a", "b", "c", "d"], check,
                                                lambda item, gb: f"bound-{item}")
    assert results == ["ok-a", "bound-b"], "the in-flight result must be REPLACED, not kept"
    assert remaining == ["c", "d"], "the un-attempted remainder comes back for a fresh session"
    assert seen == ["a", "b"], "candidates after the trip must not run on the poisoned-size session"
    assert gb == pytest.approx(40.0)
    assert session.spent, "the session must be RETIRED (deliberate), not crashed"


def test_a_healthy_run_never_trips_and_returns_no_remainder():
    session = MockSession(pss_gb=2.0)
    results, remaining, gb = guarded_candidates(session, list("abcd"), lambda it: it,
                                                lambda it, gb: "WRONG")
    assert results == list("abcd") and remaining == [] and gb is None
    assert not session.spent, "guarded_candidates itself must not retire a healthy session"


def test_resume_if_dead_hands_the_rest_to_a_fresh_session_and_keeps_the_timed_out_verdict():
    """X-055: a timeout poisons the session. With `resume_if_dead` the timed-out candidate keeps its
    own result and the remainder comes back un-attempted; without it (both existing callers) every
    later candidate runs against the dead session exactly as before."""
    def run(flag):
        session = MockSession(pss_gb=2.0)
        seen = []

        def check(item):
            seen.append(item)
            if item == "b":
                session.poisoned = "timed out after 60s"
            return f"v-{item}"

        out = guarded_candidates(session, list("abcd"), check, lambda it, gb: "WRONG",
                                 resume_if_dead=flag)
        return out, seen

    (results, remaining, gb), seen = run(True)
    assert results == ["v-a", "v-b"] and remaining == ["c", "d"] and gb is None
    assert seen == ["a", "b"]
    (results, remaining, gb), seen = run(False)
    assert results == ["v-a", "v-b", "v-c", "v-d"] and remaining == [] and seen == list("abcd")


# ══ verify_pool.py — the verdict-file caller ═════════════════════════════════════════════════════
def test_a_runaway_mid_job_retires_the_session_and_records_the_candidate_unverified():
    """The ledger's own sentence: retire the session, record the candidate as UNVERIFIED — a
    verdict the estimator can count, never a crash and never a hole. Uses `verify_group`'s DEFAULT
    bound, so mutating `DEFAULT_WORKER_RSS_GB` to infinity or deleting the in-job sample turns
    this test red."""
    vp = _verify_pool_mod()
    session = MockSession(pss_gb=2.0)
    group = rows(6, runaway_at=2)
    value = vp.verify_group(session, "Foo.bar", group, {}, verifier=inflating_verifier(session))

    recs = value["recs"]
    assert [r["draw"] for r in recs] == [0, 1, 2]
    assert recs[0]["verified"] and recs[1]["verified"], "verdicts before the trip are kept"
    bound_rec = recs[2]
    assert bound_rec["verified"] is False and bound_rec["admissible"] is False
    assert bound_rec["status"] == "memory-bound", "a verdict row, not a hole"
    assert "GAP-RUNS-014" in bound_rec["errors"][0]
    assert value["resume"] == ("Foo.bar", group[3:]), "the remainder re-runs on a fresh session"
    assert value["tripped_gb"] == pytest.approx(40.0)
    assert session.spent and session.poisoned == "closed", "retired deliberately, not crashed"


def test_the_jobs_other_candidates_still_verify_end_to_end_through_rounds():
    """The whole loop: a real `ReplPool` over mock sessions, `map_rounds` re-enqueuing the
    remainder. Every one of the 6 candidates ends with exactly one verdict row — the runaway one
    unverified, the other five verified — and no job result is a failure."""
    vp = _verify_pool_mod()
    group = rows(6, runaway_at=2)

    def make_job(round_no, gi, item):
        decl, grp = item

        def work(session, timeout_s):
            del timeout_s
            value = vp.verify_group(session, decl, grp, {},
                                    verifier=inflating_verifier(session))
            return (ReplResult(True, outcome=ReplOutcome.CLEAN, raw={"messages": []}), value)

        return Job(key=f"t-r{round_no}-{gi}", work=work)

    all_recs = []
    with ReplPool(PoolConfig(n_workers=1, warm="none"), session_factory=MockSession) as p:
        for res in map_rounds(p, [("Foo.bar", group)], make_job):
            assert res.ok, res.error
            all_recs.extend(res.value["recs"])

    assert sorted(r["draw"] for r in all_recs) == [0, 1, 2, 3, 4, 5], "no candidate lost"
    by_draw = {r["draw"]: r for r in all_recs}
    assert by_draw[2]["status"] == "memory-bound" and not by_draw[2]["verified"]
    assert all(by_draw[i]["verified"] for i in (0, 1, 3, 4, 5)), "the others still verify"
    assert len(MockSession.created) == 2, "the remainder must have run on a FRESH session"
    assert p.stats.restarts == 0, "a memory-bound retire is deliberate, never a failure restart"


def test_monotone_growth_across_candidates_trips_the_default_bound():
    """The accumulation shape (a verification worker retains every environment it elaborates),
    expressed through `MockSession.grow_gb_per_send`: 6 GB + 1.5 GB per served request crosses the
    8 GB default on the second candidate."""
    vp = _verify_pool_mod()
    session = MockSession(pss_gb=6.0, grow_gb_per_send=1.5)

    def sending_verifier(src, spec):
        del spec
        session.send({"key": src})
        return _verdict()

    value = vp.verify_group(session, "Foo.bar", rows(4), {}, verifier=sending_verifier)
    assert [r["status"] for r in value["recs"]] == ["ok", "memory-bound"]
    assert value["resume"] is not None and len(value["resume"][1]) == 2
    assert session.spent


# ══ gate.py — the lockstep caller ════════════════════════════════════════════════════════════════
def test_gate_run_candidates_counts_the_tripped_candidate_as_an_unverified_verdict():
    """`verify_throughput`'s job body: same trip, same retire, same remainder — the candidate is
    COUNTED (`n` up) and not verified (`n_verified` flat), because the rate wants a verdict row,
    not a hole. Uses the shared default bound, so the same mutations turn this red too."""
    import scmd.eval.gate as G

    session = MockSession(pss_gb=2.0)
    row = SimpleNamespace(spec=SimpleNamespace(decl="Foo.bar"))
    vf = inflating_verifier(session)
    todo = [(row, "exact h0"), (row, "boom"), (row, "exact h2"), (row, "exact h3")]
    out = G._run_candidates(session, todo, lambda cand, spec: vf(cand, spec), 8.0)
    assert out["n"] == 2, "attempted candidates only: the two before/at the trip"
    assert out["n_verified"] == 1, "the tripped candidate is counted and NOT verified"
    assert out["n_memory_bound"] == 1
    assert out["remaining"] == todo[2:]
    assert session.spent

    fresh = MockSession(pss_gb=2.0)
    vf2 = inflating_verifier(fresh, runaway="<never>")
    out2 = G._run_candidates(fresh, out["remaining"], lambda cand, spec: vf2(cand, spec), 8.0)
    assert out2["n"] == 2 and out2["n_verified"] == 2 and out2["remaining"] == []
    assert fresh.spent, "a completed job still retires its session (the S15 rule)"


# ══ the pool-level total bound ═══════════════════════════════════════════════════════════════════
def test_the_pool_refuses_admission_when_total_rss_exceeds_the_bound():
    """Past `max_total_rss_gb` no new job is admitted: the refusal is an infrastructure failure
    (`crashed`, never a verdict), counted in `stats.refusals`, and not retried."""
    def factory():
        return MockSession(pss_gb=4.0)

    cfg = PoolConfig(n_workers=1, warm="none", max_total_rss_gb=3.0)
    with ReplPool(cfg, session_factory=factory) as p:
        res = p.map_ordered([Job(key=f"j{i}", payload={"key": f"j{i}"}) for i in range(4)])
    assert res[0].ok, "the first job is admitted while no session exists yet"
    for r in res[1:]:
        assert not r.ok and r.crashed and not r.is_verdict
        assert "GAP-RUNS-014" in r.error and "refused" in r.error
    assert p.stats.refusals == 3


def test_the_pool_bound_is_off_by_default_for_the_pool_class_and_pinned_for_the_callers():
    """`PoolConfig`'s default stays `None` — the corpus pools' measured envelope (~36 GB at S2)
    sits above the verification recommendation, and this bound must not silently break a corpus
    re-run. The VERIFICATION defaults are the pinned pair: 8 GB per worker in-job (healthy 8-worker
    peak is 6 GB total), 32 GB at the pool (the runaway hit 89.2 GB on a 93 GB box). Mutating
    either constant upward is exactly the 'raise the bound to infinity' move, and it lands here."""
    assert PoolConfig().max_total_rss_gb is None
    assert DEFAULT_WORKER_RSS_GB == 8.0
    assert DEFAULT_POOL_TOTAL_RSS_GB == 32.0

    vp = _verify_pool_mod()
    args = vp._parser().parse_args(["--candidates", "x", "--out", "y"])
    assert args.worker_rss_gb == DEFAULT_WORKER_RSS_GB
    assert args.pool_rss_gb == DEFAULT_POOL_TOTAL_RSS_GB


def test_a_refused_job_is_never_resumed_by_map_rounds():
    """`map_rounds` re-enqueues only a successful job's remainder; an admission refusal is final
    for that job — resubmitting it would ask a saturated pool the same question forever."""
    def factory():
        return MockSession(pss_gb=4.0)

    def make_job(round_no, gi, item):
        return Job(key=f"r{round_no}-{gi}", payload={"key": item})

    cfg = PoolConfig(n_workers=1, warm="none", max_total_rss_gb=3.0)
    with ReplPool(cfg, session_factory=factory) as p:
        res = list(map_rounds(p, ["a", "b", "c"], make_job))
    assert len(res) == 3, "every job yields exactly one result; nothing loops"
    assert sum(1 for r in res if not r.ok) == 2


# ══ inertness — no committed measurement semantics change ════════════════════════════════════════
def test_a_normal_run_under_the_bounds_produces_byte_identical_verdicts():
    """Task rule 4: with RSS healthy, the guarded path must be a no-op. The verdict rows from a
    run at the default bounds are byte-for-byte the rows from a run with the bound disabled."""
    vp = _verify_pool_mod()

    def run(worker_rss_gb):
        session = MockSession(pss_gb=2.0)
        vf = inflating_verifier(session, runaway="<never>")
        return vp.verify_group(session, "Foo.bar", rows(6), {}, verifier=vf,
                               worker_rss_gb=worker_rss_gb)

    bounded, unbounded = run(DEFAULT_WORKER_RSS_GB), run(float("inf"))
    b = "\n".join(json.dumps(r, sort_keys=True) for r in bounded["recs"]).encode()
    u = "\n".join(json.dumps(r, sort_keys=True) for r in unbounded["recs"]).encode()
    assert b == u, "the bound changed a healthy run's verdict bytes"
    assert bounded["resume"] is None and unbounded["resume"] is None
    assert bounded["n_lean"] == unbounded["n_lean"]

    import scmd.eval.gate as G
    row = SimpleNamespace(spec=SimpleNamespace(decl="Foo.bar"))
    todo = [(row, f"exact h{i}") for i in range(5)]

    def run_gate(worker_rss_gb):
        session = MockSession(pss_gb=2.0)
        vf = inflating_verifier(session, runaway="<never>")
        return G._run_candidates(session, todo, lambda c, s: vf(c, s), worker_rss_gb)

    assert run_gate(DEFAULT_WORKER_RSS_GB) == run_gate(float("inf"))
