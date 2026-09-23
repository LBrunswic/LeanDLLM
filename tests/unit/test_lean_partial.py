"""The doom predicate, decided against hand-built verdicts. Pure — no REPL, no artifact.

WHAT IS BEING TESTED IS A REFUSAL, NOT A CAPABILITY
───────────────────────────────────────────────────
Almost every test here asserts that the predicate DECLINES to claim something. That is the point:
a partial state produces Lean output constantly, and the whole value of the label is that it fires
only where the absorbing property makes it sound. A predicate that labelled generously would be
trivially easy to write and would poison every downstream number in a way nobody could subtract
back out afterwards.

The families and their arguments are pre-registered at `tests/fixtures/doom_predicate_prereg.json`,
written before `scmd/lean/partial.py` existed. `test_the_predicate_matches_its_pre_registration`
checks this file has not quietly grown a fourth one.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.lean.partial import (
    ELAB_IN_RESOLVED_TACTIC, INADMISSIBLE_PREFIX, KIND_ELAB, KIND_NONE, KIND_PARSE, NO_REASON,
    classify, enclosing_resolved_tactic, error_kind,
)
from scmd.lean.verify import LeanDiagnostic, LeanHole, Verdict

pytestmark = pytest.mark.cpu_int

PREREG = Path(__file__).resolve().parent.parent / "fixtures" / "doom_predicate_prereg.json"


def _err(char: int, severity: str = "error") -> LeanDiagnostic:
    return LeanDiagnostic(severity=severity, line=1, column=0, end_line=-1, end_column=-1,
                          char=char, data="boom")


def _hole(char: int = 50) -> LeanHole:
    return LeanHole(line=1, column=0, end_line=1, end_column=5, char=char,
                    goal="⊢ True", proof_state=3)


def _v(*, diagnostics=(), holes=(), spans=(), **kw) -> Verdict:
    return Verdict(status="incorrect", admissible=kw.pop("admissible", True),
                   correct=kw.pop("correct", False), diagnostics=tuple(diagnostics),
                   holes=tuple(holes), tactic_char_spans=tuple(spans), **kw)


# ── family A (AMENDED): the error sits in a tactic whose own text is fully resolved ─────────────

def test_an_elab_error_inside_a_RESOLVED_tactic_is_doom():
    """The tactic's text is identical in every completion, and every tactic before it is resolved
    too, so the goal it runs on is fixed by the prefix."""
    v = _v(diagnostics=[_err(10)], holes=[_hole()], spans=[(3, 20)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert lab.doomed and lab.feedback_valid and lab.doom_reason == ELAB_IN_RESOLVED_TACTIC


def test_an_error_in_a_tactic_that_RUNS_INTO_THE_HOLE_claims_nothing():
    """AMENDMENT 1, and the reason for it. Lean reports an error at the START of the construct that
    failed, and that construct can extend past the hole: `induction hx using closure<HOLE>` errors
    at `induction`. The control found three shapes of this on GOLD proofs, whose completions verify
    by construction."""
    v = _v(diagnostics=[_err(10)], holes=[_hole()], spans=[(3, 45)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert not lab.doomed and not lab.feedback_valid


def test_an_error_left_of_the_hole_with_NO_span_around_it_claims_nothing():
    """The pre-amendment rule labelled exactly this case doomed. An error position alone bounds
    nothing."""
    v = _v(diagnostics=[_err(10)], holes=[_hole()], spans=[(40, 60)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert not lab.doomed


def test_a_CONTAINER_that_reaches_into_the_hole_vetoes_its_resolved_child():
    """`any` would be wrong and this is why. The REPL reports containers as well as children, and a
    container can RECOVER from its child's failure: inside `first | rfl | <HOLE>` the `rfl` span
    ends early and fails while the `first` span reaches into the hole and may succeed once it is
    filled. EVERY enclosing span must end before the hole."""
    v = _v(diagnostics=[_err(10)], holes=[_hole()], spans=[(0, 90), (3, 20)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert not lab.doomed


def test_nested_spans_that_ALL_end_before_the_hole_are_doom():
    v = _v(diagnostics=[_err(10)], holes=[_hole()], spans=[(0, 25), (3, 20)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert lab.doomed and lab.doom_reason == ELAB_IN_RESOLVED_TACTIC


def test_the_same_error_in_TERM_mode_claims_nothing():
    """Term elaboration is bidirectional: `f x sorry` can report AT `x` because the hole's
    metavariable left the unifier under-determined."""
    v = _v(diagnostics=[_err(10)], holes=[_hole()], spans=[(3, 20)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=False)
    assert not lab.doomed and lab.doom_reason == NO_REASON


def test_a_tactic_that_ABORTED_the_block_before_the_hole_is_the_strongest_doom():
    """AMENDMENT 3, and the measurement behind it. `by rfl <HOLE>` on a goal `rfl` cannot close
    reports ZERO holes — the failing tactic aborts the block before the `sorry` is reached. The
    pre-registered `n_sorries >= 1` conjunct read that as a parse failure and threw away the
    clearest evidence the instrument can produce: a fully-committed tactic that definitively
    failed. Spans, not sorries, are what distinguish a parse failure."""
    v = _v(diagnostics=[_err(10)], holes=[], spans=[(3, 20)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert lab.error_kind == KIND_ELAB
    assert lab.doomed and lab.doom_reason == ELAB_IN_RESOLVED_TACTIC


# ── family B is WITHDRAWN ────────────────────────────────────────────────────────────────────────

def test_a_parse_error_is_NEVER_doom_however_early_it_sits():
    """`by simp [in<HOLE>` is a prefix of a valid proof and is itself a syntax error: the bracket
    list closes after the hole. A parse failure also produces no tactic spans, so there is nothing
    to localise it against — the information is not merely hard to extract, the reply lacks it."""
    for tactic_mode in (True, False):
        v = _v(diagnostics=[_err(1)], holes=[], spans=[])
        lab = classify(v, prefix_end=30, n_holes_injected=2, tactic_mode=tactic_mode)
        assert not lab.doomed and lab.error_kind == KIND_PARSE


def test_enclosing_resolved_tactic_is_the_boundary_and_is_exported():
    """It is a separate function because it IS the amendment, and a reader checking the fixture
    against the code should find one place to look."""
    v = _v(diagnostics=[_err(10)], holes=[_hole()], spans=[(3, 20)])
    assert enclosing_resolved_tactic(v, 30) == (3, 20)
    assert enclosing_resolved_tactic(v, 15) is None      # the span itself reaches past the hole
    assert enclosing_resolved_tactic(_v(), 30) is None   # no error at all


# ── family C: inadmissible prefix ────────────────────────────────────────────────────────────────

def test_an_inadmissible_prefix_is_doom_with_no_lean_evidence_at_all():
    """A library name in a RESOLVED position is written in every completion. This family needs no
    error, no hole and no REPL — it is the cheapest sound label available."""
    lab = classify(_v(), prefix_end=30, n_holes_injected=1, tactic_mode=True,
                   prefix_outside_base=["Nat.bogus_lemma"])
    assert lab.doomed and lab.feedback_valid and lab.doom_reason == INADMISSIBLE_PREFIX
    assert lab.outside_base_prefix == ("Nat.bogus_lemma",)


def test_an_inadmissible_prefix_wins_over_a_positional_family():
    """Not a preference — it is the family that holds independently of where the error is, so it
    is the one worth recording when both apply."""
    v = _v(diagnostics=[_err(10)], holes=[_hole()], spans=[(3, 20)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True,
                   prefix_outside_base=["X.y"])
    assert lab.doom_reason == INADMISSIBLE_PREFIX


# ── the refusals ─────────────────────────────────────────────────────────────────────────────────

def test_an_error_AT_the_first_hole_claims_nothing():
    """In tactic mode a `sorry` CLOSES the goal, so everything from the hole on runs on a different
    goal than any completion would — a structurally different script, not a weaker one."""
    v = _v(diagnostics=[_err(30)], holes=[_hole()], spans=[(3, 45)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert not lab.doomed and not lab.feedback_valid


def test_an_error_right_of_the_first_hole_claims_nothing():
    v = _v(diagnostics=[_err(99)], holes=[_hole()], spans=[(90, 110)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert not lab.doomed and not lab.feedback_valid
    assert lab.error_kind == KIND_ELAB  # recorded as advisory, not discarded


def test_an_unplaceable_error_claims_nothing_rather_than_reading_as_offset_zero():
    """-1 means Lean gave a position the rendered source could not resolve. Passing it through as a
    number would make it compare LESS THAN every `prefix_end` and label the row doomed."""
    v = _v(diagnostics=[_err(-1)], holes=[_hole()], spans=[(3, 20)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert lab.first_error_char is None and not lab.doomed


def test_a_clean_elaboration_is_not_an_ALIVE_label():
    """`doomed = False` never means "this will complete": the tail is still masked and may resolve
    to content that breaks it. So the row is not valid evidence either."""
    lab = classify(_v(correct=True), prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert not lab.doomed and not lab.feedback_valid


def test_a_warning_left_of_the_hole_is_not_an_error():
    v = _v(diagnostics=[_err(10, severity="warning")], holes=[_hole()], spans=[(3, 20)])
    lab = classify(v, prefix_end=30, n_holes_injected=1, tactic_mode=True)
    assert lab.error_kind == KIND_NONE and not lab.doomed


def test_a_warning_is_still_KEPT_because_it_is_informative():
    """An unused-variable warning is how a slot the proof ignored announces itself. `_diagnostics`
    collects every message rather than `reply.errors`, so it survives to the database."""
    v = _v(diagnostics=[_err(10, severity="warning")], holes=[_hole()])
    assert v.diagnostics[0].severity == "warning" and v.n_errors == 0


# ── the truncation route ─────────────────────────────────────────────────────────────────────────

def test_fewer_holes_reported_than_injected_routes_to_the_truncation_fallback():
    """Either the block failed to parse, or a hole was a type-less term `sorry` the REPL drops. The
    RATE is a measurement worth reporting, not a failure."""
    v = _v(diagnostics=[_err(10)], holes=[_hole()], spans=[(3, 20)])
    lab = classify(v, prefix_end=30, n_holes_injected=3, tactic_mode=True)
    assert lab.needs_truncation_fallback and lab.n_holes_reported == 1


def test_a_frame_with_every_hole_reported_needs_no_fallback():
    v = _v(diagnostics=[_err(10)], holes=[_hole(), _hole()], spans=[(3, 20)])
    lab = classify(v, prefix_end=30, n_holes_injected=2, tactic_mode=True)
    assert not lab.needs_truncation_fallback


# ── error_kind is structural ─────────────────────────────────────────────────────────────────────

def test_error_kind_never_reads_the_message_text():
    """Lean's prose changes between toolchains. The discriminator is that a parse failure never
    reaches a hole, so it reports none however many were injected."""
    parse = _v(diagnostics=[_err(1)], holes=[], spans=[])
    elab = _v(diagnostics=[_err(1)], holes=[_hole()], spans=[(0, 5)])
    assert error_kind(parse, 2) == KIND_PARSE
    assert error_kind(elab, 2) == KIND_ELAB
    assert error_kind(_v(), 2) == KIND_NONE


def test_nothing_elaborated_is_what_parse_means():
    """Not "no hole was reported". Either a span or a hole means Lean got in."""
    assert error_kind(_v(diagnostics=[_err(1)], holes=[], spans=[]), 2) == KIND_PARSE
    assert error_kind(_v(diagnostics=[_err(1)], holes=[], spans=[(0, 5)]), 2) == KIND_ELAB
    assert error_kind(_v(diagnostics=[_err(1)], holes=[_hole()], spans=[]), 2) == KIND_ELAB


# ── the pre-registration ─────────────────────────────────────────────────────────────────────────

def test_the_predicate_matches_its_pre_registration():
    """The fixture is the rule and the module is the implementation. A fourth family appearing in
    code without appearing here is the failure this catches."""
    doc = json.loads(PREREG.read_text())
    assert set(doc["sound_families"]) == {
        "A_elab_error_left_of_the_first_hole",
        "B_parse_error_left_of_the_first_hole",
        "C_inadmissible_prefix",
    }
    # Amendment 1 withdrew B and re-based A. Both are recorded IN the family entries rather than
    # by deleting them, because a pre-registration that quietly loses a refuted family stops being
    # a record of what was believed.
    assert "WITHDRAWN" in doc["sound_families"]["B_parse_error_left_of_the_first_hole"]
    assert "AMENDED" in doc["sound_families"]["A_elab_error_left_of_the_first_hole"]
    am = doc["_amendment_1_2026_09_22"]
    assert len(am["the_six_false_positives"]) == 6
    assert am["stop_rule_unchanged"] is True
    assert "cannot be claimed" in am["the_objection_to_amending_after_seeing_data"]
    # Amendment 2: the prefix itself. Recorded because it and amendment 1 share one root cause,
    # and that shared statement is the thing a later family must be checked against.
    am2 = doc["_amendment_2_2026_09_22"]
    assert "AMENDED" in doc["sound_families"]["C_inadmissible_prefix"]
    assert len(am2["the_four_false_positives"]) == 4
    assert "NOT A VALID LEAN PROOF" in am2["the_general_lesson_both_amendments_share"]
    assert doc["the_object"]["decidable"] is False
    assert doc["falsification"]["n_min"] >= 200
    # The fixture must still say `verify_partial` did not exist when it was written, or it is no
    # longer a record of a pre-registration.
    assert "verify_partial" in doc["code_state_when_written"]["does_not_exist"]
