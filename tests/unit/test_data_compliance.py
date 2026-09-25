"""`scmd.data.compliance` — the constitution's checks, each shown firing and each shown quiet.

Article 10 in miniature: a check is only a guard if some input makes it fail, so every positive case
here has a negative twin that differs in exactly the property the Article governs.
"""
from __future__ import annotations

from scmd.data.compliance import (RowView, ambient_constants, base_misses, missing_deps_record,
                                  noncanonical_locals, spelled_constants, summarise)
from scmd.lean.ambient import NameUniverse

#: A toy environment: one mathlib lemma, one Init lemma, a protected name, a private helper.
ROWS = [
    ("add_comm", "Mathlib.Algebra.Group.Defs", "."),
    ("Nat.add_comm", "Init.Data.Nat.Basic", "P"),
    ("Nat.le_add_right", "Init.Data.Nat.Basic", "."),
    ("Finset.sum_comm", "Mathlib.Algebra.BigOperators.Basic", "."),
    ("Foo.helper", "Mathlib.Foo", "p"),
    ("symm", "Mathlib.Order.Defs.Unbundled", "."),
]
U = NameUniverse.from_rows(ROWS, premise_prefixes=("Mathlib.",))


def view(proof: str, *, target: str = "∀ (x₀ : ℕ), x₀ = x₀", deps=(), opens=(),
         name: str = "Foo.t", module: str = "Mathlib.Foo") -> RowView:
    return RowView(row=0, name=name, module=module, source_name=name.rsplit(".", 1)[-1],
                   target=target, proof=proof, n_pointers=proof.count("⟪"), opens=tuple(opens),
                   deps=None if deps is None else tuple(deps))


def test_article1_a_pointer_is_not_a_spelled_constant():
    assert spelled_constants(view("by rw [ ⟪·⟫ ]"), U).n == 0


def test_article1_a_written_mathlib_name_is_spelled():
    s = spelled_constants(view("by rw [add_comm]"), U)
    assert s.proof == [("add_comm", "add_comm")]


def test_article2_an_init_constant_is_spelled_too():
    # Under the old rules `Nat.le_add_right` was ambient and free. Under Article 2 no constant is.
    s = spelled_constants(view("by exact Nat.le_add_right _ _"), U)
    assert ("Nat.le_add_right", "Nat.le_add_right") in s.proof


def test_article2_a_declared_ambient_constant_is_not_a_violation():
    # Amendment row 3: a corpus may declare exact constants ambient; only those are exempt.
    v = view("by exact Nat.le_add_right _ _ ▸ add_comm _ _")
    s = spelled_constants(v, U, frozenset({"Nat.le_add_right"}))
    assert ("Nat.le_add_right", "Nat.le_add_right") not in s.proof
    assert any(c == "add_comm" for _, c in s.proof), "an undeclared constant is still a violation"
    assert base_misses(v, U, frozenset({"Nat.le_add_right"})) == ["add_comm"]


def test_article1_the_target_statement_is_checked():
    s = spelled_constants(view("by ⟪·⟫", target="∀ (x₀ : ℕ), Finset.sum_comm = x₀"), U)
    assert s.target and not s.proof


def test_article1_a_tactic_word_at_a_tactic_head_is_syntax():
    assert spelled_constants(view("by\n  symm\n  exact ⟪·⟫"), U).n == 0
    # ... and the same word in term position is the constant.
    assert spelled_constants(view("by exact symm ⟪·⟫"), U).n == 1


def test_article1_a_local_is_not_a_constant():
    # A binder named like a constant is a local (Appendix A4's `sq`/`abs` shape).
    assert spelled_constants(view("fun add_comm => add_comm"), U).n == 0


def test_article3_private_helper_of_the_same_module_is_spelled():
    assert spelled_constants(view("by exact helper"), U).proof == [("helper", "Foo.helper")]


def test_article3_base_miss_distinguishes_unlabelled_from_absent():
    v = view("by rw [add_comm]", deps=("add_comm",))
    assert spelled_constants(v, U).n == 1 and base_misses(v, U) == []   # a label-builder miss
    assert base_misses(view("by rw [add_comm]", deps=()), U) == ["add_comm"]


def test_article4_locals_must_be_canonical():
    assert noncanonical_locals(view("fun x₀ h₀ => h₀")) == []
    assert noncanonical_locals(view("fun n hn => hn")) == ["hn", "n"]


def test_article6_missing_record_is_detected_not_defaulted():
    assert missing_deps_record(view("by simp", deps=None))
    assert not missing_deps_record(view("by simp", deps=()))


def test_article2_ambient_count():
    assert ambient_constants(U, ("",)) == 0                     # the constitution's boundary
    assert ambient_constants(U, ("Mathlib.",)) == 2             # the old rule: both Init names free


def test_summary_counts_each_article():
    s = summarise([view("by rw [add_comm]", deps=None), view("by ⟪·⟫")], U)
    assert s["art1_rows_spelling_in_proof"] == 1 and s["art6_rows_without_deps_record"] == 1
    assert s["art5_rows_without_boundary_digest"] == 2


def test_article1_the_target_naming_itself_is_counted_apart():
    s = spelled_constants(view("by ⟪·⟫", target="Foo.t (x₀ : ℕ) : x₀ = x₀"), U)
    assert s.self_name and s.target == []


def test_article1_an_anonymous_instance_binder_class_is_not_a_local():
    # `[Finset.sum_comm x₀]` binds no name: the class is a constant the statement spells.
    s = spelled_constants(view("by ⟪·⟫", target="∀ (x₀ : ℕ) [Finset.sum_comm x₀], x₀ = x₀"), U)
    assert ("Finset.sum_comm", "Finset.sum_comm") in s.target
