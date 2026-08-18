"""The parts of the REPL driver that are decidable without a REPL.

The classification test is the load-bearing one. M1's only product is a verdict, and the way a
verdict lies is by conflating "the proof is wrong" with "our machine gave up" — so the outcome
enum must be total, disjoint, and must keep those two families apart all the way to the caller.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.common.schemas import PINNED_LEAN_TOOLCHAIN, PINNED_MATHLIB_REV, PINNED_REPL_COMMIT
from scmd.lean.repl import LeanPaths, ReplOutcome, ReplResult, ReplUnavailable, available


# ══ outcome classification ═══════════════════════════════════════════════════════════════════════
def test_classification_is_total_and_disjoint():
    """Six cases, hand-built, sub-millisecond. Extends the vendored `_self_check` into real tests."""
    assert ReplResult.classify({"env": 0}) is ReplOutcome.CLEAN
    assert ReplResult.classify({"env": 0, "messages": []}) is ReplOutcome.CLEAN
    assert ReplResult.classify(
        {"env": 0, "messages": [{"severity": "error", "data": "boom"}]}) is ReplOutcome.ERROR
    assert ReplResult.classify({"env": 0, "sorries": [{"goal": "?"}]}) is ReplOutcome.SORRY
    # An error AND a sorry is ERROR: the stronger signal wins, since a proof that fails to elaborate
    # is not merely incomplete.
    assert ReplResult.classify(
        {"env": 0, "messages": [{"severity": "error", "data": "b"}],
         "sorries": [{"goal": "?"}]}) is ReplOutcome.ERROR


def test_warnings_and_infos_do_not_make_a_result_dirty():
    """mathlib emits `info` and `warning` constantly; treating either as failure would reject
    essentially every real proof."""
    raw = {"env": 0, "messages": [{"severity": "warning", "data": "unused variable"},
                                  {"severity": "info", "data": "Try this: simp only [h]"}]}
    r = ReplResult(True, raw=raw, outcome=ReplResult.classify(raw))
    assert r.clean() and r.outcome is ReplOutcome.CLEAN
    assert len(r.infos) == 1 and "Try this" in r.infos[0]["data"]


def test_infra_outcomes_are_not_verdicts():
    """The distinction the whole module exists to preserve.

    A timeout or an OOM is a statement about our machine. Scoring it as "the model did not prove it"
    is how a flaky host becomes a claim about pass@1.
    """
    for o in (ReplOutcome.CLEAN, ReplOutcome.ERROR, ReplOutcome.SORRY):
        assert o.is_verdict
    for o in (ReplOutcome.TIMEOUT, ReplOutcome.CRASH, ReplOutcome.UNPARSEABLE):
        assert not o.is_verdict


def test_clean_is_stricter_than_ok():
    """`ok` means the REPL answered; `clean` means the elaborator was happy — and a `sorry` is not
    happy, it is exactly what a repair loop goes looking for."""
    err = ReplResult(True, raw={"env": 0, "messages": [{"severity": "error", "data": "x"}]},
                     outcome=ReplOutcome.ERROR)
    assert err.ok and not err.clean() and len(err.errors) == 1
    sry = ReplResult(True, raw={"env": 1, "sorries": [{"goal": "g"}]}, outcome=ReplOutcome.SORRY)
    assert sry.ok and not sry.clean() and len(sry.sorries) == 1
    assert ReplResult(True, raw={"env": 2}).clean()


def test_a_timeout_is_not_clean_but_is_distinguishable():
    """M1-L-06. `not clean()` is true for a timeout, which is correct but insufficient on its own —
    the caller must be able to tell it from a disproof, and `outcome` is how."""
    t = ReplResult(False, error="REPL timed out after 30s", outcome=ReplOutcome.TIMEOUT)
    assert not t.clean() and not t.ok
    assert t.outcome is ReplOutcome.TIMEOUT and not t.outcome.is_verdict
    assert "timed out" in t.error


def test_first_error_pos_feeds_the_repair_loop():
    """The repair loop's precondition: an error must yield a position to map to a tactic span."""
    r = ReplResult(True, raw={"env": 0, "messages": [
        {"severity": "warning", "data": "w"},
        {"severity": "error", "pos": {"line": 3, "column": 2}, "data": "unknown identifier"},
        {"severity": "error", "pos": {"line": 9, "column": 0}, "data": "later"}]})
    assert r.first_error_pos() == (3, 2), "must be the FIRST error, not the last"
    assert ReplResult(True, raw={"env": 0}).first_error_pos() is None


def test_tactics_and_infotree_default_to_empty():
    """A reply without `allTactics` must yield an empty list, never None — callers iterate."""
    r = ReplResult(True, raw={"env": 0})
    assert r.tactics == [] and r.infotree == [] and r.messages == []


def test_tactics_expose_spans_and_used_constants():
    """The shape `scmd.lean.tactics` and the dependency extractor both code against.

    `usedConstants` is what makes the Appendix-A over-count mechanically detectable: the real lemma
    appears, the local hypotheses do not.
    """
    r = ReplResult(True, raw={"env": 0, "tactics": [{
        "pos": {"line": 3, "column": 2}, "endPos": {"line": 3, "column": 45},
        "goals": "n k : Nat ⊢ n ≤ n + k",
        "tactic": "have h2 : n ≤ n + k := Nat.le_add_right n k",
        "usedConstants": ["Nat.le_add_right", "Nat.le"]}]})
    t = r.tactics[0]
    assert t["pos"]["line"] == 3 and t["endPos"]["column"] == 45
    assert "Nat.le_add_right" in t["usedConstants"]
    assert "h2" not in t["usedConstants"] and "n" not in t["usedConstants"]


# ══ LeanPaths ════════════════════════════════════════════════════════════════════════════════════
def test_repl_bin_is_derived_from_repl_dir(tmp_path):
    p = LeanPaths(library=tmp_path / "lib", repl_dir=tmp_path / "repl")
    assert p.repl_bin == tmp_path / "repl" / ".lake" / "build" / "bin" / "repl"


def test_env_prepends_the_toolchain_bin(tmp_path):
    """elan is absent from node1's non-interactive PATH, so this is the difference between `lake`
    resolving and `lake` not existing."""
    p = LeanPaths(library=tmp_path, repl_dir=tmp_path, toolchain_bin=tmp_path / "elan" / "bin")
    assert p.env()["PATH"].startswith(str(tmp_path / "elan" / "bin"))
    bare = LeanPaths(library=tmp_path, repl_dir=tmp_path)
    import os
    assert bare.env()["PATH"] == os.environ.get("PATH", "")


def test_from_host_refuses_a_lean_disabled_host(tmp_path):
    """A host that cannot run Lean must produce a loud error, not a half-built session."""
    class _Lean:
        enabled = False
        library_root = None
        repl_dir = None
    class _Cfg:
        name = "laptop-without-lean"
        source = tmp_path / "x.toml"
        lean = _Lean()
    with pytest.raises(ReplUnavailable, match="DESELECTED by tier"):
        LeanPaths.from_host(_Cfg())


def test_from_host_carries_the_pins_through(host_cfg):
    """Whatever the host config says, the session must know the revision it is asserting against."""
    if not host_cfg.lean.enabled:
        pytest.skip("this host does not configure Lean")
    p = LeanPaths.from_host(host_cfg)
    assert p.mathlib_rev == PINNED_MATHLIB_REV
    assert p.library.is_absolute() and p.repl_dir.is_absolute()


# ══ availability ═════════════════════════════════════════════════════════════════════════════════
def test_available_reports_a_missing_binary_with_the_build_recipe(tmp_path):
    ok, detail = available(LeanPaths(library=tmp_path, repl_dir=tmp_path / "absent"))
    assert not ok
    assert "lake build" in detail and PINNED_REPL_COMMIT in detail


def test_available_refuses_a_wrong_revision(tmp_path, monkeypatch):
    """A wrong revision is UNUSABLE, not a warning.

    `master` does not compile at v4.31.0, so a binary at another revision was built against a
    different toolchain and its behaviour is not the behaviour under test. Degrading to "use it
    anyway" would produce results attributable to nothing.
    """
    bin_path = tmp_path / "repl" / ".lake" / "build" / "bin" / "repl"
    bin_path.parent.mkdir(parents=True)
    bin_path.write_text("#!/bin/true\n")
    import scmd.lean.repl as mod
    monkeypatch.setattr(mod, "repl_revision", lambda _p: "deadbee")
    ok, detail = available(LeanPaths(library=tmp_path, repl_dir=tmp_path / "repl"))
    assert not ok
    assert "deadbee" in detail and PINNED_REPL_COMMIT in detail
    assert PINNED_LEAN_TOOLCHAIN in detail


def test_available_accepts_the_pinned_revision(tmp_path, monkeypatch):
    bin_path = tmp_path / "repl" / ".lake" / "build" / "bin" / "repl"
    bin_path.parent.mkdir(parents=True)
    bin_path.write_text("#!/bin/true\n")
    import scmd.lean.repl as mod
    monkeypatch.setattr(mod, "repl_revision", lambda _p: PINNED_REPL_COMMIT)
    ok, detail = available(LeanPaths(library=tmp_path, repl_dir=tmp_path / "repl"))
    assert ok and PINNED_REPL_COMMIT in detail


def test_pinned_commit_is_exactly_the_one_that_compiles(monkeypatch):
    """A drift back to `master` fails with "cannot lift (<- ...) over a binder", which is a very
    confusing error to meet without knowing why the pin exists."""
    assert PINNED_REPL_COMMIT == "0cc6026"


def test_verify_pins_flags_a_wrong_toolchain(tmp_path, monkeypatch):
    from scmd.lean.repl import verify_pins
    (tmp_path / "lean-toolchain").write_text("leanprover/lean4:v4.33.0-rc1\n")
    import scmd.lean.repl as mod
    monkeypatch.setattr(mod, "available", lambda _p: (True, "repl @ 0cc6026"))
    problems = verify_pins(LeanPaths(library=tmp_path, repl_dir=tmp_path))
    assert any("lean-toolchain" in p and "v4.33.0-rc1" in p for p in problems)


def test_this_repo_is_wired_to_a_real_repl(host_cfg):
    """A cheap sanity check that the committed host config points at something that exists.

    Deliberately NOT gated on the `lean` tier: it needs no session, and knowing early that the
    config is wrong is worth more than a tidy tier boundary.
    """
    if not host_cfg.lean.enabled:
        pytest.skip("this host does not configure Lean")
    p = LeanPaths.from_host(host_cfg)
    ok, detail = available(p)
    assert ok, detail
    assert Path(p.repl_bin).stat().st_size > 1_000_000, "the repl binary looks truncated"


# ══ the stderr drain ═════════════════════════════════════════════════════════════════════════════
def test_stream_drain_consumes_far_more_than_a_pipe_buffer():
    """The regression test for an unread `stderr=PIPE`: 200 KB through a 64 KiB pipe.

    Without a reader the child blocks on its 64 KiB-full pipe and never exits, so `wait()` times out.
    This is the shape of the bug in `ReplSession`, reproduced where the volume can be produced on
    demand — the pinned REPL writes 0 B to stderr in normal operation, so it cannot be provoked
    through Lean.
    """
    import subprocess
    import sys

    from scmd.lean.repl import StreamDrain

    line = "x" * 199 + "\n"
    n_lines = 1000                                  # ~200 KB, over 3x the 64 KiB pipe buffer
    proc = subprocess.Popen(
        [sys.executable, "-c",
         f"import sys\nfor _ in range({n_lines}): sys.stderr.write({line!r})\n"],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, bufsize=1)
    drain = StreamDrain(proc.stderr, maxlines=10)
    assert proc.wait(timeout=30) == 0, "the child never exited — its stderr pipe was not drained"
    drain.join(timeout=10)
    assert drain.n_bytes == n_lines * len(line)
    # Bounded: a session lives for thousands of commands, so the drain must not accumulate.
    assert len(drain.tail) == 10
    assert drain.text().count("\n") == 9


def test_stream_drain_tolerates_a_stream_closed_under_it():
    """`close()` kills the process while the drain is mid-read; that must not raise into a thread."""
    import subprocess
    import sys

    from scmd.lean.repl import StreamDrain

    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    drain = StreamDrain(proc.stderr)
    proc.kill()
    proc.wait(timeout=10)
    assert proc.stderr is not None
    proc.stderr.close()
    drain.join(timeout=10)
    assert not drain.thread.is_alive()
    assert drain.n_bytes == 0


def test_stream_drain_accepts_no_stream_at_all():
    """`Popen(stderr=None)` inherits the parent's stderr, so there is nothing to drain."""
    from scmd.lean.repl import StreamDrain

    drain = StreamDrain(None)
    drain.join(timeout=5)
    assert drain.n_bytes == 0 and drain.text() == ""


# ══ GAP-M1-013: a fatal child carries its last words ═════════════════════════════════════════════
def _dead_session(stderr_text: str):
    """A `ReplSession` whose process is alive, whose reply stream returns nothing, and whose stderr
    holds `stderr_text`. Built by hand rather than started, because the condition under test is a
    SIGABRT and there is no way to ask a healthy REPL for one."""
    import queue as _q

    from scmd.lean.repl import ReplSession

    import threading as _t

    s = object.__new__(ReplSession)
    s._lock = _t.Lock()
    s._poisoned = None
    s._replies = _q.Queue()
    s._replies.put("")                      # the empty reply a dead child leaves behind
    s.jobs_served = 0
    s._stderr = type("_D", (), {"text": staticmethod(lambda: stderr_text), "n_bytes": 0})()
    s._proc = type("_P", (), {"poll": staticmethod(lambda: None),
                              "stdin": type("_I", (), {
                                  "write": staticmethod(lambda _b: None),
                                  "flush": staticmethod(lambda: None)})()})()
    return s


def test_a_crash_carries_the_childs_stderr_so_the_reason_survives():
    """The regression that made GAP-M1-013's repair INERT for three days.

    A SIGABRT writes its reason to stderr and NOTHING to stdout, so this branch saw an empty reply
    and reported `REPL returned nothing (stream closed)` for every fatal cause alike. GAP-M1-013's
    recovery keys on the exception TEXT — deliberately, so that an OOM or a supervisor kill cannot
    take a path that costs a mathlib import — and that text was being dropped one layer below it.
    The pass landed, the ledger read LANDED, and `Mathlib.Data.Prod.Basic` stayed missing from
    `records.jsonl`, because the trigger could never match.

    Mutated back to `error="REPL returned nothing (stream closed)"` alone: red here, and
    `test_the_init_abort_trigger_matches_the_toolchains_real_message` still passes — which is the
    point. Two tests, because the failure needed BOTH the message to be produced and the message to
    be carried, and either one alone reads green while the module goes missing.
    """
    from scmd.lean.repl import ReplOutcome

    abort = ("libc++abi: terminating due to uncaught exception of type lean::exception: "
             "cannot evaluate `[init]` declaration 'Prod.instDecidableEq' in the same module")
    r = _dead_session(abort).send({"path": "x.lean", "infotree": "full"})
    assert not r.ok and r.outcome is ReplOutcome.CRASH
    assert "stream closed" in r.error, "the outcome is unchanged; only the reason is added"
    assert abort[-60:] in r.error, "the child's last words must reach the caller"


def test_the_init_abort_trigger_matches_the_toolchains_real_message():
    """`INIT_ABORT` is a substring of what v4.31.0 actually prints, BACKTICKS INCLUDED.

    The constant reads ``cannot evaluate `[init]` declaration`` and GAP-M1-013's own prose quotes
    the message without them. One of the two had to be wrong; the toolchain settled it — captured
    verbatim from a `Mathlib.Data.Prod.Basic` abort on node1, 2026-08-18, and pinned here so a
    future toolchain that drops the backticks fails this rather than silently losing a module.
    """
    from scmd.lean.corpus import INIT_ABORT

    measured = ("libc++abi: terminating due to uncaught exception of type lean::exception: "
                "cannot evaluate `[init]` declaration 'Prod.instDecidableEq' in the same module")
    assert INIT_ABORT in measured
