"""Canonicalisation: what gets attempted, what Lean is asked, and what may be accepted.

`config/gates.toml` makes one of these a do-not-proceed condition — "a canonicalisation is accepted
without REPL confirmation" — so the tests that matter are the ones that show acceptance is never
decided here. The rest is about attempting the right things: §3.1's mitigation 1 only applies to
proofs carried by a tactic that can be asked what it used, and pretending otherwise would report a
yield over a denominator that includes goals no rewrite could ever fill.
"""

from __future__ import annotations

import pytest

from scmd.lean.ambient import NameUniverse
from scmd.lean.canon import (CANONICALISABLE, IRREDUCIBLE_AUTOMATION, CanonResult, CanonStats,
                             automation_call, canonicalise, suggestion_from)
from scmd.lean.env_cache import EnvCache
from scmd.lean.repl import ReplOutcome, ReplResult
from scmd.lean.verify import Target

ROWS = [
    ("Nat.add_zero", "Mathlib.Algebra.Nat.Basic", "t"),
    ("add_zero", "Mathlib.Algebra.Group.Defs", "t"),
    ("mul_one", "Mathlib.Algebra.Group.Defs", "t"),
]


@pytest.fixture
def u() -> NameUniverse:
    return NameUniverse.from_rows(ROWS)


@pytest.fixture
def target() -> Target:
    return Target(full_name="M.thm", source_name="thm", module="Mathlib.M",
                  stmt_source="theorem thm (n : Nat) : n + 0 = n", header="import Mathlib\n")


# ══ what is attempted ════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("proof,expected", [
    ("by simp", ("simp", "")),
    ("  by   simp  ", ("simp", "")),
    ("by simp [foo, bar]", ("simp", "[foo, bar]")),
    ("by aesop", ("aesop", "")),
    ("by omega", ("omega", "")),
])
def test_a_whole_proof_automation_call_is_recognised(proof, expected):
    assert automation_call(proof) == expected


@pytest.mark.parametrize("proof", [
    "by\n  intro h\n  simp",           # simp is not the whole proof
    "Nat.add_zero n",                  # term mode
    "by exact foo",                    # not automation
    "",
])
def test_anything_that_is_not_a_whole_proof_automation_call_is_left_alone(proof):
    assert automation_call(proof) is None


def test_a_tactic_in_the_middle_of_a_block_is_deliberately_out_of_scope(target, u):
    """Rewriting a mid-block `simp` needs the goal state at that point. Getting it wrong yields a
    proof that still elaborates while taking a different route, which is worse than not trying."""
    r = canonicalise("by\n  intro h\n  simp", target=target, session=None, cache=None, universe=u)
    assert not r.accepted and r.reason == "not-automation"


def test_decision_procedures_are_reported_irreducible_rather_than_attempted(target, u):
    """`omega`, `decide`, `norm_num` have no premise list to make explicit. §3.1's mitigation 1 does
    not apply to them — mitigation 2 (declare them part of `A`) does — and counting them as failed
    canonicalisations would depress `canon.yield` with goals that were never candidates."""
    for tac in ("omega", "decide", "norm_num", "ring", "linarith"):
        r = canonicalise(f"by {tac}", target=target, session=None, cache=None, universe=u)
        assert r.reason == "irreducible", tac
        assert tac in IRREDUCIBLE_AUTOMATION


def test_every_canonicalisable_tactic_has_a_reporting_form():
    """A tactic we cannot interrogate cannot be canonicalised, only counted."""
    for tac, probe in CANONICALISABLE.items():
        assert probe.endswith("?"), (tac, probe)


# ══ reading Lean's answer ════════════════════════════════════════════════════════════════════════
class Reply:
    def __init__(self, messages):
        self.messages = messages


def test_the_try_this_suggestion_is_read_from_the_reply():
    r = Reply([{"severity": "info", "data": "Try this: simp only [Nat.add_zero, mul_one]"}])
    assert suggestion_from(r) == "simp only [Nat.add_zero, mul_one]"


def test_a_multiline_suggestion_is_flattened():
    r = Reply([{"severity": "info", "data": "Try this: simp only [Nat.add_zero,\n  mul_one]"}])
    assert suggestion_from(r) == "simp only [Nat.add_zero,\nmul_one]"


def test_the_apply_widget_marker_is_not_lean():
    """Measured at this pin, the message is `Try this:\n  [apply] simp only [...]`. `[apply]` is a
    code-action marker; leaving it in makes every rewrite a proof Lean cannot parse."""
    r = Reply([{"severity": "info", "data": "Try this:\n  [apply] simp only [isUnit_one]"}])
    assert suggestion_from(r) == "simp only [isUnit_one]"


def test_a_multi_tactic_suggestion_keeps_its_line_structure():
    """`aesop?` suggests a BLOCK. Lean is indentation-sensitive, so joining it onto one line is a
    different proof — measured, that plus the widget marker took `canon.yield` to 0.000."""
    data = ("Try this:\n\n  [apply]     ext x : 1\n    simp_all only [mem_mgraph]\n"
            "    obtain \u27e8fst, snd\u27e9 := x")
    assert suggestion_from(Reply([{"severity": "info", "data": data}])) == (
        "ext x : 1\nsimp_all only [mem_mgraph]\nobtain \u27e8fst, snd\u27e9 := x")


def test_relative_nesting_inside_a_suggested_block_survives():
    """A bullet nested under a tactic must stay nested; only the common margin comes off."""
    data = "Try this:\n  [apply] constructor\n    · simp\n    · rfl"
    assert suggestion_from(Reply([{"severity": "info", "data": data}])) == \
        "constructor\n\u00b7 simp\n\u00b7 rfl"


def test_no_suggestion_is_not_an_error():
    assert suggestion_from(Reply([{"severity": "info", "data": "nothing useful"}])) == ""
    assert suggestion_from(Reply([])) == ""


# ══ acceptance is the REPL's ═════════════════════════════════════════════════════════════════════
class ScriptedSession:
    """Answers the `simp?` probe with a suggestion, then fails or passes the verification run."""

    def __init__(self, suggestion: str, *, verify_ok: bool = True):
        self._suggestion = suggestion
        self._verify_ok = verify_ok
        self.n_runs = 0

    def run(self, code, *, env=None, infotree=None, timeout_s=None, **kw):
        self.n_runs += 1
        if "simp?" in code:
            msgs = ([{"severity": "info", "data": f"Try this: {self._suggestion}"}]
                    if self._suggestion else [])
            return ReplResult(ok=True, outcome=ReplOutcome.CLEAN,
                              raw={"env": 1, "messages": msgs, "sorries": [], "infotree": []})
        errs = [] if self._verify_ok else [{"severity": "error", "data": "unsolved goals"}]
        return ReplResult(ok=True,
                          outcome=ReplOutcome.CLEAN if self._verify_ok else ReplOutcome.ERROR,
                          raw={"env": 1, "messages": errs, "sorries": [], "infotree": []})

    def header_env(self, header, *, timeout_s=None):
        return ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"env": 3, "messages": []})


def test_a_rewrite_is_accepted_only_after_the_repl_confirms_it(target, u):
    s = ScriptedSession("simp only [add_zero]")
    r = canonicalise("by simp", target=target, session=s, cache=EnvCache(s), universe=u)
    assert r.accepted
    assert r.rewritten == "by simp only [add_zero]"
    assert r.new_premises == ("add_zero",)
    assert s.n_runs >= 2, "the probe and the confirmation are two separate REPL calls"


def test_a_rewrite_the_repl_rejects_is_not_adopted(target, u):
    """gates.toml: 'a canonicalisation is accepted without REPL confirmation' is do-not-proceed."""
    s = ScriptedSession("simp only [add_zero]", verify_ok=False)
    r = canonicalise("by simp", target=target, session=s, cache=EnvCache(s), universe=u)
    assert not r.accepted
    assert r.reason.startswith("repl-rejected")


def test_a_rewrite_that_names_no_premise_is_refused(target, u):
    """`simp only []` elaborates and teaches the model nothing that `simp` did not."""
    s = ScriptedSession("simp only []")
    r = canonicalise("by simp", target=target, session=s, cache=EnvCache(s), universe=u)
    assert not r.accepted and r.reason == "no-new-premises"


def test_no_suggestion_means_no_rewrite(target, u):
    s = ScriptedSession("")
    r = canonicalise("by simp", target=target, session=s, cache=EnvCache(s), universe=u)
    assert not r.accepted and r.reason == "no-suggestion"


def test_canonicalisation_never_touches_the_statement(target, u):
    """A silently reworded TARGET would change the task while appearing to clean the data."""
    s = ScriptedSession("simp only [add_zero]")
    r = canonicalise("by simp", target=target, session=s, cache=EnvCache(s), universe=u)
    assert r.accepted
    for code in (target.render("by simp"), target.render(r.rewritten)):
        assert code.split(" := ")[0] == target.stmt_source.replace("thm", "scmd_target")


def test_canonicalisation_is_idempotent(target, u):
    """Re-canonicalising an already-canonical proof must return it unchanged. Without that a corpus
    pass is not a function of its input and re-running it drifts."""
    s = ScriptedSession("simp only [add_zero]")
    first = canonicalise("by simp", target=target, session=s, cache=EnvCache(s), universe=u)
    second = canonicalise(first.rewritten, target=target, session=s, cache=EnvCache(s), universe=u)
    # `simp only [...]` is not a bare automation call, so there is nothing left to make explicit.
    assert not second.accepted
    assert second.reason == "not-automation"


# ══ the yield measurement ════════════════════════════════════════════════════════════════════════
def test_the_yield_denominator_excludes_proofs_that_were_never_candidates():
    st = CanonStats()
    st.observe(CanonResult(full_name="a", reason="not-automation"))
    st.observe(CanonResult(full_name="b", tactic="simp", accepted=True, new_premises=("x", "y")))
    st.observe(CanonResult(full_name="c", tactic="simp", reason="repl-rejected: incorrect"))
    assert st.attempted == 2
    assert st.accepted == 1
    assert st.yield_frac == 0.5
    assert st.new_premises_total == 2


def test_yield_is_reported_per_tactic_so_one_bad_tactic_cannot_hide_in_the_mean():
    st = CanonStats()
    for _ in range(4):
        st.observe(CanonResult(full_name="s", tactic="simp", accepted=True, new_premises=("x",)))
    for _ in range(4):
        st.observe(CanonResult(full_name="a", tactic="aesop", reason="no-suggestion"))
    d = st.as_dict()
    assert d["yield"] == 0.5
    assert d["by_tactic"]["simp"]["yield"] == 1.0
    assert d["by_tactic"]["aesop"]["yield"] == 0.0


def test_reasons_are_counted_so_a_low_yield_is_explainable():
    st = CanonStats()
    st.observe(CanonResult(full_name="a", tactic="simp", reason="no-suggestion"))
    st.observe(CanonResult(full_name="b", tactic="simp", reason="repl-rejected: incorrect"))
    st.observe(CanonResult(full_name="c", tactic="simp", accepted=True, new_premises=("x",)))
    assert st.as_dict()["by_reason"] == {"accepted": 1, "no-suggestion": 1, "repl-rejected": 1}


# ══ two populations, both reported ═══════════════════════════════════════════════════════════════


def _stats(attempted: int, accepted: int) -> "CanonStats":
    from scmd.lean.canon import CanonStats

    s = CanonStats(attempted=attempted, accepted=accepted,
                   by_reason={"accepted": accepted, "repl-rejected": attempted - accepted},
                   by_tactic={"simp": [attempted, accepted]},
                   new_premises_total=2 * accepted,
                   deps_before=attempted, deps_after=attempted + 2 * accepted,
                   zero_before=attempted // 2, zero_after=0)
    return s


def test_the_fixture_sample_is_reported_beside_the_corpus_pass_and_never_instead_of_it():
    """`canon.yield` is the CORPUS number; the 120-proof draw is a report-only row next to it.

    The two disagree — sample 0.9333, corpus 0.8649 — and the gap is the point. If the sample kept
    the gated key, whichever command ran last would decide what the report claimed about a corpus
    property, and the two editions would differ with nothing in the report to say why.
    """
    from scmd.lean.canon import canon_measurements

    th = {"canon_yield_min": 0.50, "canon_zero_frac_delta_max": 0.0, "canon_mean_delta_min": 0.0}
    corpus = canon_measurements(_stats(10846, 9381), th)
    sample = canon_measurements(_stats(120, 112), th, key_suffix="_sample", gated=False)

    assert [m["key"] for m in corpus] == ["canon.yield", "canon.zero_frac_delta", "canon.mean_delta"]
    assert [m["key"] for m in sample] == ["canon.yield_sample", "canon.zero_frac_delta_sample",
                                          "canon.mean_delta_sample"]
    # No key collides, so `merge-measurements` has nothing to override and prints no override line.
    assert not ({m["key"] for m in corpus} & {m["key"] for m in sample})

    # The gated rows carry their thresholds; the sample rows carry none, so a reader cannot mistake
    # a report-only figure for a gate that was cleared.
    assert corpus[0]["target"] == 0.50 and corpus[0]["tol"] == ">="
    assert all(m["target"] == "—" and m["tol"] == "—" for m in sample)
    assert all(m["verdict"] == "pass" for m in corpus + sample)


def test_a_failing_corpus_yield_still_fails_with_the_sample_rows_present():
    """The sample being unjudged must not make the gate unfailable."""
    from scmd.lean.canon import canon_measurements

    th = {"canon_yield_min": 0.50}
    bad = canon_measurements(_stats(1000, 100), th)
    assert bad[0]["key"] == "canon.yield" and bad[0]["verdict"] == "fail"
    good_sample = canon_measurements(_stats(120, 119), th, key_suffix="_sample", gated=False)
    assert all(m["verdict"] == "pass" for m in good_sample), "report-only rows never fail"
