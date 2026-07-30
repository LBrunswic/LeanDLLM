"""M1 against a real Lean elaborator. Requires the pinned REPL and a built mathlib.

`import Mathlib` costs ~13.8 s, so the session-scoped `lean_session` fixture pays it once for the
whole tier. Tests that deliberately break a session create their own — a poisoned session is
unusable by design, and sharing one would cascade the failure into every later test.

The two tests worth reading first are `test_a_timeout_poisons_the_session` (the GAP-M1-001
regression guard, which measured 9.16 s of contamination before the fix) and
`test_a_false_goal_is_never_reported_clean` (the property on which every pass@k number rests).
"""

from __future__ import annotations

import time

import pytest

from scmd.lean.pool import Job, PoolConfig, ReplPool, probe_worker_pss, recommend_workers
from scmd.lean.repl import (LeanPaths, ReplOutcome, ReplPoisoned, ReplSession, lean_path,
                            verify_pins)

pytestmark = pytest.mark.lean


@pytest.fixture
def paths(host_cfg) -> LeanPaths:
    return LeanPaths.from_host(host_cfg)


@pytest.fixture
def fresh_session(paths):
    """An unshared session, for tests that poison or otherwise mutate it. ~14 s each — use sparingly."""
    with ReplSession(paths) as s:
        r = s.import_mathlib()
        assert r.ok and r.env is not None, f"import Mathlib failed: {r.error}"
        yield s


# ══ the pins ═════════════════════════════════════════════════════════════════════════════════════
def test_pins_verify_against_the_real_checkout(paths):
    """The frozen library must BE the revision every §3.2 [m] figure was measured against.

    On node1 this is the check that makes "frozen" verifiable: the copy exists precisely because
    `~/LeanAI/library` is another project's live tree and a `lake update` there would repoint mathlib
    underneath our corpus with no error anywhere.
    """
    assert verify_pins(paths) == []


def test_lean_path_comes_from_lake_and_points_at_the_pinned_library(paths):
    """Never hand-assembled. A hand-built LEAN_PATH is how you end up elaborating against a
    different mathlib than the one you think you pinned."""
    lp = lean_path(paths)
    assert str(paths.library) in lp
    assert "mathlib" in lp


# ══ verdict truthfulness ═════════════════════════════════════════════════════════════════════════
def test_a_true_theorem_is_clean(lean_session):
    r = lean_session.run("theorem _t_true (x : Real) : 0 <= |x| := by positivity")
    assert r.clean(), f"{r.outcome}: {r.errors or r.error}"
    assert r.outcome is ReplOutcome.CLEAN


def test_a_false_goal_is_never_reported_clean(lean_session):
    """The single property every pass@k number rests on.

    `0 < |x|` is false at x = 0. If this ever returned clean, the eval harness would be scoring
    unprovable statements as proved, and no other number in the project would mean anything.
    """
    r = lean_session.run("theorem _t_false (x : Real) : 0 < |x| := by positivity")
    assert r.ok, "the REPL should answer"
    assert not r.clean()
    assert r.outcome is ReplOutcome.ERROR and r.outcome.is_verdict
    assert len(r.errors) >= 1
    assert r.first_error_pos() is not None, "the repair loop needs a position"


def test_a_nonsense_proof_is_not_clean(lean_session):
    r = lean_session.run("theorem _t_junk (n : Nat) : n = n + 1 := by rfl")
    assert r.ok and not r.clean() and r.outcome is ReplOutcome.ERROR


def test_a_sorry_is_visible_as_a_hole(lean_session):
    """Not clean, and the hole carries a goal — the exact signal a repair loop looks for."""
    r = lean_session.run("theorem _t_sorry (x : Real) : 0 <= |x| := by sorry")
    assert r.ok and not r.clean()
    assert r.outcome is ReplOutcome.SORRY
    assert len(r.sorries) == 1
    assert "|x|" in r.sorries[0].get("goal", "")


def test_a_sorry_nested_inside_a_have_is_also_visible(lean_session):
    """Catches an implementation that only notices a top-level `sorry`.

    A proof whose *sub*-goal is stubbed would otherwise be accepted, which is the most convenient
    possible way for a prover to appear to work.
    """
    r = lean_session.run(
        "theorem _t_nested (x : Real) : 0 <= |x| ∧ 0 <= |x| := by\n"
        "  constructor\n"
        "  · sorry\n"
        "  · positivity")
    assert r.ok and not r.clean()
    assert len(r.sorries) >= 1


def test_an_unknown_identifier_is_an_error_with_a_position(lean_session):
    """The hallucinated-lemma case, which is what a generative prover produces most often."""
    r = lean_session.run(
        "theorem _t_bogus (n : Nat) : n + 0 = n := by exact Nat.totally_made_up_xyzzy n")
    assert r.ok and not r.clean() and r.outcome is ReplOutcome.ERROR
    line, col = r.first_error_pos()
    assert line >= 1 and col >= 0


# ══ GAP-M1-001 ═══════════════════════════════════════════════════════════════════════════════════
def test_a_timeout_is_classified_as_a_timeout(fresh_session):
    """`not clean()` is true for a timeout, but insufficient: the caller must be able to tell a
    timeout from a disproof, or a slow machine becomes a claim about the model."""
    r = fresh_session.run("#eval (IO.sleep 12000 : IO Unit)", timeout_s=3)
    assert not r.ok
    assert r.outcome is ReplOutcome.TIMEOUT
    assert not r.outcome.is_verdict, "a timeout must never count as a mathematical result"
    assert "timed out" in r.error


def test_a_timeout_poisons_the_session(fresh_session):
    """THE GAP-M1-001 regression guard.

    Before the fix, the session survived a timeout with an abandoned reader thread still consuming
    stdout: the next command returned the correct answer but took **9.16 s instead of 0.08 s**,
    because it was served the tail of the previous reply. With two abandoned readers the
    reply/request pairing can cross outright — one proof's verdict attributed to another.

    The fix makes the session refuse to continue at all. That is deliberately unforgiving: "hung"
    and "merely slow" are indistinguishable from here, and a reply in flight for an abandoned request
    is indistinguishable on the wire from the next request's reply.
    """
    r = fresh_session.run("#eval (IO.sleep 12000 : IO Unit)", timeout_s=3)
    assert r.outcome is ReplOutcome.TIMEOUT
    assert fresh_session.poisoned is not None
    assert not fresh_session.alive
    with pytest.raises(ReplPoisoned, match="desynchronised"):
        fresh_session.run("theorem _t_after (n : Nat) : n = n := rfl")


def test_the_pool_transparently_replaces_a_timed_out_worker(paths):
    """Bulk callers must pay a restart, not a wrong answer.

    The job after the timeout has to be both CORRECT and FAST — a correct-but-slow answer is the
    exact symptom of the abandoned-reader bug, so latency is asserted, not just the verdict.
    """
    cfg = PoolConfig(n_workers=1, warm="import", cmd_timeout_s=120)
    with ReplPool(cfg, paths) as p:
        res = p.map_ordered([
            Job("a", {"cmd": "theorem _p_a (n : Nat) : n = n := rfl", "env": 0}),
            Job("hang", {"cmd": "#eval (IO.sleep 12000 : IO Unit)", "env": 0}, timeout_s=3),
            Job("b", {"cmd": "theorem _p_b (n : Nat) : n + 0 = n := by simp", "env": 0}),
        ])
        assert p.stats.timeouts >= 1
        # The pool started two sessions here (the original plus its replacement) and exactly one is
        # still serving. Checking for orphans INSIDE the block would flag that live worker, so the
        # meaningful assertion is that the RETIRED one is gone.
        assert len(p.orphan_pids()) == 1, (
            f"expected exactly the live replacement worker, got {p.orphan_pids()}")
    assert p.orphan_pids() == [], "__exit__ must leave zero repl processes"
    by_key = {r.key: r for r in res}
    assert by_key["a"].ok and by_key["a"].result.clean()
    assert by_key["b"].ok and by_key["b"].result.clean(), "the job after a timeout must be correct"
    assert by_key["b"].result.elapsed_s < 2.0, (
        f"the job after a timeout took {by_key['b'].result.elapsed_s:.2f}s — that is the "
        "abandoned-reader signature (measured 9.16 s before the fix)"
    )


# ══ session economics ════════════════════════════════════════════════════════════════════════════
def test_env_reuse_actually_skips_the_import(paths):
    """Assert WALL CLOCK, not just correctness.

    A silent regression to one-shot `lake env lean` still produces right answers — it just costs
    ~15 s per command instead of ~0.08 s, which turns a 64,000-check eval campaign from hours into
    weeks. Correctness alone cannot detect that.
    """
    t0 = time.perf_counter()
    with ReplSession(paths) as s:
        r = s.import_mathlib()
        t_import = time.perf_counter() - t0
        assert r.ok and r.env is not None
        t1 = time.perf_counter()
        q = s.run("theorem _t_reuse (n : Nat) : n + 0 = n := by simp")
        t_reuse = time.perf_counter() - t1
    assert q.clean()
    # The RATIO is the invariant, not an absolute import floor. `import Mathlib` measured 13.78 s on
    # a cold page cache and **2.12 s warm** — the oleans are mmapped, so once they are resident the
    # import is six times cheaper. An absolute `t_import > 5.0` therefore fails on a warm machine for
    # a reason that has nothing to do with the property under test. What a regression to one-shot
    # `lake env lean` would actually look like is `t_reuse` climbing to `t_import`, so:
    assert t_reuse < 2.0, f"reused command took {t_reuse:.2f}s — the environment is not being reused"
    assert t_import > 8 * t_reuse, (
        f"import {t_import:.2f}s vs reuse {t_reuse:.3f}s — too close together. Either the import "
        "did not elaborate anything, or every command is paying one."
    )


def test_declarations_do_not_leak_between_sibling_environments(fresh_session):
    """Hermeticity. A declaration made while checking theorem i must be invisible when checking j.

    Without this, an eval batch could have one sample's `have` become another sample's premise, and
    §3's "every reference drawn from BASE ∪ A" would be unenforceable.
    """
    base = fresh_session.base_env
    made = fresh_session.run("theorem _t_leak : True := trivial", env=base)
    assert made.clean() and made.env is not None and made.env != base
    # Ask the ORIGINAL environment, not the one the declaration created.
    probe = fresh_session.run("#check _t_leak", env=base)
    assert not probe.clean(), "a declaration leaked into a sibling environment"
    # ...and it IS visible in the environment that created it, so the test is not vacuous.
    assert fresh_session.run("#check _t_leak", env=made.env).clean()


def test_pss_is_measured_and_is_not_absurd(fresh_session):
    """Pss, not Rss. mathlib's ~5.8 GB of oleans are mmapped and SHARED across sessions; Rss
    double-counts them, which would cap the pool at half what 94 GB actually supports."""
    pss = fresh_session.rss_bytes()
    assert pss > 100_000_000, f"Pss of {pss} B is implausibly small for a mathlib session"
    assert pss < 40_000_000_000, f"Pss of {pss/1e9:.1f} GB is implausibly large"


# ══ allTactics — the flag S2/S3 are built on ═════════════════════════════════════════════════════
def test_all_tactics_returns_spans_and_used_constants(lean_session):
    """One flag supplies three things §6/§3.1 need: masking spans, the repair span map, and a
    mechanical over-count detector."""
    r = lean_session.run(
        "theorem _t_tac (n k : Nat) : n <= n + k := by\n"
        "  have h : n <= n + k := Nat.le_add_right n k\n"
        "  exact h",
        all_tactics=True)
    assert r.clean(), r.errors
    assert r.tactics, "allTactics returned nothing"
    for t in r.tactics:
        assert "pos" in t and "endPos" in t and "tactic" in t
        assert t["pos"]["line"] >= 1
    joined = " ".join(t["tactic"] for t in r.tactics)
    assert "Nat.le_add_right" in joined
    # The over-count detector: the real lemma appears in usedConstants, the local hypothesis does not.
    used = {c for t in r.tactics for c in t.get("usedConstants", [])}
    assert any("le_add_right" in c for c in used)
    assert "h" not in used and "n" not in used and "k" not in used


def test_a_header_only_environment_does_not_contain_the_target(paths):
    """The leak-free eval substrate.

    Elaborating only a file's import/open prefix yields an environment in which the target theorem
    does not exist — strictly better than "import Mathlib and rename the target", where a sampled
    proof could cite the target itself and score.
    """
    with ReplSession(paths) as s:
        r = s.header_env("import Mathlib.Order.Basic\nopen Nat")
        assert r.ok and r.env is not None
        # A lemma from a module the header did NOT import must be unavailable.
        probe = s.run("#check MeasureTheory.integral_smul", env=r.env)
        assert not probe.clean(), "the header environment is not actually restricted"


# ══ the pool, for real ═══════════════════════════════════════════════════════════════════════════
def test_pool_speedup_and_no_orphans(paths, host_cfg):
    """Throughput must beat a single session, and nothing may be left running.

    A leaked `repl` holds several GB of Pss; leaking one per test would exhaust the machine long
    before the suite finished.
    """
    n = min(4, host_cfg.lean.repl_pool_solo)
    js = [Job(f"j{i}", {"cmd": f"theorem _pl_{i} (n : Nat) : n + 0 = n := by simp", "env": 0})
          for i in range(4 * n)]
    with ReplPool(PoolConfig(n_workers=n, warm="import"), paths) as p:
        res = p.map_ordered(js)
        stats = p.stats.as_dict()
        assert len(p.orphan_pids()) == n, "every worker should be alive while the pool is open"
    # THE no-orphans assertion, after __exit__. A leaked repl holds several GB of Pss, so one per
    # test case would exhaust the machine long before the suite finished. This is also what caught
    # the zombie bug: kill() without a matching wait() left the pid in the process table.
    assert p.orphan_pids() == [], "__exit__ must leave zero repl processes"
    assert all(r.ok and r.result.clean() for r in res), [r.error for r in res if not r.ok]
    assert [r.key for r in res] == [j.key for j in js]
    assert stats["jobs"] == len(js)
    # Every worker did work — otherwise "n workers" is a claim about configuration, not behaviour.
    assert len({r.worker_id for r in res}) == n


def test_probe_worker_pss_reports_the_numbers_that_size_the_pool(paths, host_cfg):
    """The first real measurement of the project, and it re-scopes §9's eval budget.

    §9 assumed "1-2 hours across 24 cores". The pool is RAM-bound, not core-bound, so the achievable
    worker count is what Pss allows — and that is the number the eval campaign has to be planned
    against.
    """
    m = probe_worker_pss(paths)
    # No absolute import floor: warm page cache makes it ~2.1 s against ~13.8 s cold (see
    # test_env_reuse_actually_skips_the_import). The reuse cost is the number that matters for
    # planning, because it multiplies by 64,000 checks.
    assert m["import_wall_s"] > 1.0
    assert m["reused_cmd_s"] < 2.0
    assert m["import_wall_s"] > 8 * m["reused_cmd_s"]
    assert m["reused_cmd_clean"] == 1.0
    assert 0.1 < m["pss_gb"] < 40.0
    rec = recommend_workers(m["pss_gb"], host_cfg.ram_gb)
    assert rec >= 1
    print(f"\n  MEASURED  import {m['import_wall_s']}s · reused {m['reused_cmd_s']}s · "
          f"Pss {m['pss_gb']} GB · recommend {rec} workers on {host_cfg.ram_gb} GB")


# ══ stderr ═══════════════════════════════════════════════════════════════════════════════════════
def test_the_session_drains_stderr_and_exposes_it(paths):
    """An unread `stderr=PIPE` is a 64 KiB deadlock. The drain must be running for every session.

    Measured over the corpus pass: the pinned REPL writes **0 bytes** to stderr in normal operation,
    because Lean captures `#eval` output and reports it as a message instead. So this asserts the
    guard is in place rather than that it fires — a panic or a toolchain change is what would fill the
    pipe, and the failure mode then is a silent timeout, not an error. The flood itself is exercised
    against `StreamDrain` directly in `tests/unit/test_lean_repl.py`, where 200 KB can be produced on
    demand.
    """
    with ReplSession(paths) as s:
        assert s._stderr.thread.is_alive(), "nothing is reading stderr; the pipe can fill and block"
        r = s.run("theorem _drain_ok (n : Nat) : n + 0 = n := by simp")
        assert r.clean(), r.error
        assert s.stderr_bytes == 0, (
            f"the REPL wrote {s.stderr_bytes} B to stderr on a trivial command: {s.stderr_tail[:300]}"
        )
