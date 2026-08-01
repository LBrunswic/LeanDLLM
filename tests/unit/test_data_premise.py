"""How a `BASE` slot is written — and the one style that refuses to write a slot it cannot verify.

`HYP` carries a binder type that `scmd.lean.hypo` has already had Lean confirm, so by the time a
string reaches `render_premise` the hard question is answered. What is left is the cheap guard, and
it is worth keeping precisely because it should never fire: a `⋯` reaching a slot would fail at
VERIFICATION time, thousands of examples after it was introduced. That is GAP-TOK-001's shape — a
lossy transform that stays silent until something downstream needs what it dropped.
"""

from __future__ import annotations

import pytest

from scmd.data.premise import FLAT, HYP, RAW, SEP, SOURCE, STYLES, render_premise

HYPTY = "∀ {ι : Type u_1} {M : Type u_2} [AddCommMonoid M] {f : ι → M},\n  f = f"


def test_hyp_is_a_style_and_flattens_the_printers_wrapping():
    assert HYP in STYLES
    out = render_premise("Finset.sum_congr", HYPTY, style=HYP)
    assert out.startswith("Finset.sum_congr" + SEP)
    assert "\n" not in out


def test_hyp_refuses_an_elision_marker():
    """`⋯` is what `pp.proofs`/`pp.deepTerms` print when they give up, and it does not parse back."""
    with pytest.raises(ValueError, match="cannot be parsed back"):
        render_premise("Foo.bar", "∀ (h : ⋯), True", style=HYP)


def test_hyp_refuses_an_inaccessible_name():
    """`✝` marks a name Lean will not accept as an identifier — `_proof_101✝`, `inst✝`."""
    with pytest.raises(ValueError, match="cannot be parsed back"):
        render_premise("Foo.bar", "∀ (h : _proof_101✝), True", style=HYP)


def test_hyp_refuses_an_empty_type():
    with pytest.raises(ValueError, match="empty hypothesis type"):
        render_premise("Foo.bar", "   ", style=HYP)


def test_the_guard_does_not_fire_on_ordinary_mathlib_notation():
    """The markers are Lean's own, not characters mathlib uses. `∀ ⦃x⦄` and `⟨a, b⟩` must pass."""
    for ty in ("∀ ⦃x : α⦄, p x", "∃ a b, ⟨a, b⟩ = c", "s ⊆ t → s ∪ t = t", "x ∣ y ↔ y % x = 0"):
        assert render_premise("Foo.bar", ty, style=HYP).endswith(ty)


def test_an_unknown_style_is_a_hard_error_not_a_fallback():
    with pytest.raises(ValueError, match="unknown premise style"):
        render_premise("Foo.bar", "ℕ", style="binder")


def test_the_other_styles_are_untouched_by_the_new_one():
    """`SOURCE` deletes a leading token and `FLAT` does not — the distinction GAP-M2-001 turns on."""
    assert render_premise("A.b", "x", style=FLAT) == "A.b : x"
    assert render_premise("A.b", "x\n  y", style=RAW) == "A.b : x\n  y"
    assert render_premise("A.b", "", style=SOURCE,
                          stmt_source="theorem c (n : ℕ) : n = n") == "A.b (n : ℕ) : n = n"
