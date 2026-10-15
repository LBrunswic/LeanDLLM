"""The pure pieces of `tools/measure/nameless_types.py`: ranks, schemes, binder parsing, flags.

The measurement reads multi-GB corpora on node1 and is not run here; what is pinned is every rule
whose error would move a reported number without raising — tie handling, the lemma/vocabulary
split's scores, which binders a slot type is said to omit, which constructs a rename must refuse.
"""

from __future__ import annotations

import importlib.util
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("nameless_types",
                                               ROOT / "tools/measure/nameless_types.py")
nt = importlib.util.module_from_spec(_spec)
sys.modules["nameless_types"] = nt
_spec.loader.exec_module(nt)


def test_raise_k_is_assembles_sufficiency_rule():
    assert nt.raise_k(8, 3) == 8
    assert nt.raise_k(8, 9) == 16
    assert nt.raise_k(16, 40) == 64
    # corpus_v5c's geometry allows more gold than any K choice; scored with no distractors.
    assert nt.raise_k(64, 100) == 100


def test_ties_are_averaged_not_won():
    assert nt.mean_ranks([3.0, 1.0, 3.0, 0.0]) == [1.5, 3.0, 1.5, 4.0]
    # A constant score gives every slot the middle rank — no scheme wins by tie order.
    assert nt.mean_ranks([0.0] * 4) == [2.5] * 4


def test_gold_rr_ranks_each_gold_among_all_slots():
    rr = nt.gold_rr([5.0, 1.0, 3.0], [True, False, True])
    assert rr == [1.0, 0.5]


def test_identity_scores_use_only_what_the_row_can_see():
    T = {"Finset.sum", "Finset.range"}
    slots = ["Finset.sum", "sum_range_succ", "Nat.le_refl"]
    C = [{"AddCommMonoid", "Finset"}, {"Finset.sum", "Finset.range", "HAdd.hAdd"}, None]
    base = set(slots)
    vocab_types = C[0]
    sc = nt.scheme_scores(T, slots, C, vocab_types=vocab_types, base=base)
    assert sc["ptr"] == [1.0, 0.0, 0.0]
    assert sc["id"] == [0.0, 2.0, 0.0]          # an unknown type scores 0, not "no overlap" noise
    # id2 adds half a point per non-BASE constant shared with the vocabulary slots' types.
    assert sc["id2"] == [1.0, 2.0, 0.0]


def test_syntax_symbols_ignore_names_and_brackets():
    c = nt.syntax_symbols("theorem foo (a b : ℕ) : a + b ≤ b + a ∧ 2 ∣ n")
    assert c["+"] == 2 and c["≤"] == 1 and c["∣"] == 1 and c["2"] == 1
    assert "a" not in c and "(" not in c and ":" not in c
    assert nt.symbol_overlap(Counter({"+": 2, "≤": 1}), Counter({"+": 1, "∣": 1})) == 1.0


def test_top_level_groups_and_their_binders():
    g = nt.top_groups("{α : Type*} [Group α] (a b : α) (h : a = b)")
    assert [op for op, _ in g] == ["{", "[", "(", "("]
    assert nt.group_binders("(", "a b : α") == (["a", "b"], False)
    assert nt.group_binders("[", "Group α") == (["_inst"], True)
    assert nt.group_binders("[", "inst : Group α") == (["inst"], True)


def test_signature_region_stops_at_the_type_colon():
    assert nt.signature_region("theorem foo {α : Type*} (a : α) : a = a") == " {α : Type*} (a : α) "
    assert nt.signature_region("instance : AddCommMonoid (fixedPoints G A)").strip() == ""
    names, n_inst = nt.source_binders("lemma bar [Group G] (x y : G) : x * y = y * x")
    assert names == ["_inst", "x", "y"] and n_inst == 1


def test_pp_telescope_reads_both_printed_forms():
    arrow = ("{G : Type u_1} →\n  [inst : Group G] →\n    {A : Type u_2} → [inst_1 : AddCommMonoid A] "
             "→ AddCommMonoid ↑(fixedPoints G A)")
    names, n_inst, texts = nt.pp_telescope(arrow)
    assert names == ["G", "inst", "A", "inst_1"] and n_inst == 2 and len(texts) == 4
    forall = "∀ {G : Type u_1} [inst : Group G] (a b : G), a * b = b * a"
    names, n_inst, _ = nt.pp_telescope(forall)
    assert names == ["G", "inst", "a", "b"] and n_inst == 1
    # A non-dependent arrow is not a binder group; the telescope stops there.
    assert nt.pp_telescope("p → q")[0] == []


def test_construct_flags_see_what_a_rename_must_handle():
    f = nt.construct_flags("by\n  obtain ⟨x, hx⟩ := h\n  exact foo (n := x) hx\n  case succ => simp")
    assert f["rcases_pattern"] and f["named_arg"] and f["case_tag"]
    assert not nt.construct_flags("by simp")["named_arg"]


def test_universe_params():
    assert nt.universe_params("{α : Type u_1} → {β : Sort (max u v)} → Foo.{w} α") == \
        {"u_1", "u", "v", "w"}
    assert nt.universe_params("Type → Prop") == set()


def test_quantiles_and_bootstrap_are_stable():
    q = nt.quantiles([1, 2, 3, 4])
    assert q["p50"] == 2.5 and q["pmax"] == 4.0 and q["n"] == 4
    b = nt.bootstrap_diff([1.0, 1.0, 1.0], [0.0, 0.0, 0.0], n=50)
    assert b["delta"] == 1.0 and b["lo"] == 1.0 and b["hi"] == 1.0
    assert nt.bootstrap_diff([], []) == {}


@pytest.mark.parametrize("stmt", ["example : True", "theorem t : True"])
def test_no_binders_is_an_empty_list(stmt):
    assert nt.source_binders(stmt) == ([], 0)


def test_a_types_leading_forall_binds_like_the_signature():
    # The printer folds `∀ n, …` after the colon into the same telescope as `(n : ℕ)` before it,
    # so such a name must not be reported as a missing section variable.
    names, _ = nt.source_binders("theorem foo : ∀ (n : ℕ) m, n + m = m + n")
    assert names == ["n", "m"]
    assert nt.leading_forall_binders(" P → Q") == []
    assert nt._type_part("def f (x : ℕ) : ℕ := x") == " ℕ := x"
