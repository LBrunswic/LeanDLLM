"""`scmd.data.compliance` — the constitution's checks, each shown firing and each shown quiet.

Article 10 in miniature: a check is only a guard if some input makes it fail, so every positive case
here has a negative twin that differs in exactly the property the Article governs.
"""
from __future__ import annotations

import json

from scmd.data.compliance import (RowView, ambient_constants, base_misses, comment_body,
                                  comment_spans, comment_text, missing_deps_record,
                                  noncanonical_locals, shown_source_comments, spelled_constants,
                                  strip_comments, summarise, tokenizer_fit_violation)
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
         name: str = "Foo.t", module: str = "Mathlib.Foo", slots=None) -> RowView:
    return RowView(row=0, name=name, module=module, source_name=name.rsplit(".", 1)[-1],
                   target=target, proof=proof, n_pointers=proof.count("⟪"), opens=tuple(opens),
                   deps=None if deps is None else tuple(deps),
                   slots=None if slots is None else tuple(slots))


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


# ── syntax a lexer reads as a name: each shape is quiet, and its twin still fires ───────────────
# The six shapes NC-11 met on the compliance subset's database (cdba51ab, 2026-10-01). `Foo.add` makes
# the aesop keyword `add` resolve in the row's namespace, as `SkewMonoidAlgebra.add` did there.

U2 = NameUniverse.from_rows(ROWS + [("Foo.add", "Mathlib.Foo", ".")], premise_prefixes=("Mathlib.",))


def hits(proof: str, target: str = "∀ (x₀ : ℕ), x₀ = x₀") -> list[str]:
    s = spelled_constants(view(proof, target=target), U2)
    return [t for t, _ in s.target + s.proof]


def test_syntax_a_hole_name_is_not_a_constant():
    assert hits("by refine Bar.mk _ ?add_comm") == []
    assert hits("by refine Bar.mk _ add_comm") == ["add_comm"]


def test_syntax_an_identifier_glued_to_a_paren_is_a_notation_token():
    # `C(X, Y)` is `ContinuousMap X Y`, and `f(x)` never parses as `f` applied
    assert hits("by ⟪·⟫", target="∀ (x₀ : add_comm(ℕ, ℕ)), x₀ = x₀") == []
    assert hits("by ⟪·⟫", target="∀ (x₀ : add_comm (ℕ, ℕ)), x₀ = x₀") == ["add_comm"]
    assert hits("by exact add_comm[0]") == ["add_comm"]       # `xs[i]` is index notation: a name


def test_syntax_the_first_token_after_by_is_a_tactic_keyword():
    # `(h : P := by cat_disch)`: the auto-parameter's tactic, whatever constant shares its name
    assert hits("by\n    add_comm") == []
    assert hits("by exact add_comm") == ["add_comm"]
    assert hits("by\n  simp\n  add_comm") == ["add_comm"]      # a later line may continue a term


def test_syntax_a_name_before_assign_is_a_parameter_or_a_field():
    assert hits("by exact Bar.mk (add_comm := 1)") == []
    assert hits("by exact { add_comm := 1,\n  symm := 2 }") == []
    assert hits("by\n  calc 1 = add_comm := by rfl") == ["add_comm"]


def test_syntax_an_induction_alternative_names_a_case_and_a_match_alternative_is_a_pattern():
    assert hits("by\n  induction x₀ using Bar.induction with\n  | zero => rfl\n"
                "  | add_comm x₁ h₀ => rfl") == []
    assert hits("match x₀ with\n  | add_comm x₁ => rfl") == ["add_comm"]
    nested = ("by\n  induction x₀ with\n  | zero =>\n    match x₁ with\n    | add_comm => rfl\n"
              "  | add_comm x₂ h₀ => rfl")
    assert hits(nested) == ["add_comm"]                       # the match's pattern, not the case


def test_syntax_aesop_clause_words_are_skipped_and_the_rules_they_name_still_fire():
    # Lean records no reference for an aesop rule name (GAP-M2-036): NC-11 is what sees one
    assert hits("by aesop (add simp add_comm) (add norm [Nat.le_add_right])") == \
        ["add_comm", "Nat.le_add_right"]
    assert hits("by exact (add 1 2)") == ["add"]


def test_syntax_inferInstanceAs_is_a_keyword_and_inferInstance_is_a_constant():
    """`inferInstanceAs` is builtin term syntax (`Lean/Parser/Term.lean:848`; the constant is
    `«inferInstanceAs»`). `inferInstance` is an ordinary constant, spelled."""
    u = NameUniverse.from_rows(ROWS + [("inferInstanceAs", "Init.Prelude", "."),
                                       ("inferInstance", "Init.Prelude", ".")],
                               premise_prefixes=("Mathlib.",))
    assert spelled_constants(view("inferInstanceAs (add_comm x₀)"), u).proof == [("add_comm", "add_comm")]
    assert spelled_constants(view("by exact inferInstance"), u).proof == [("inferInstance", "inferInstance")]


def test_syntax_shapes_read_the_text_as_written_when_a_span_covers_the_bracket():
    """scmd-bench puts a notation's span on its shortest token, which for a structure instance can be
    the `{`: the field label after it is judged against the `{`, not the sentinel that replaced it."""
    from dataclasses import replace

    from scmd.data.compliance import Ref, unreferenced_constants
    v = replace(view("by ⟪·⟫", target="x₀ = { add_comm := 1 }"),
                target_refs=(Ref(5, 6, 7, "notation"),), proof_refs=())
    assert unreferenced_constants(v, U2).n == 0
    w = replace(v, target="x₀ = { add_comm }")
    assert unreferenced_constants(w, U2).target == [("add_comm", "add_comm")]


def test_each_recorded_gap_shape_is_recognised_and_a_plain_spelled_name_is_in_none():
    """`unrecorded_shape` classifies NC-11's hits by the gap that explains them. A name spelled where
    Lean DOES record references is in no shape, so a database that lost a span fails the suite."""
    from scmd.data.compliance import UNRECORDED_SHAPES, unrecorded_shape
    cases = {
        "aesop_rule": "by aesop (add norm [foo, bar])",
        "discharger_arg": "by simp (disch := grind [foo]) [h₀]",
        "by_ascription": "by rw [lem (by positivity : 0 < foo x₀)]",
        "assumption_type": "by induction ‹foo _ _›",
        "pattern_ascription": "have ⟨x₀, (_ : foo x₀), h₀⟩ := h₁",
        "notation_front": "∀ x₀, foo[x₀] x₁ = x₀",
        "autoparam_tactic": "(h₀ : x₀ = x₁ := by apply foo)",
        "unrun_alternative": "by\n  first\n    | rfl\n    | (ext x₀; simp [foo])",
        None: "by exact (foo x₀ : x₀ = x₀)",
    }
    assert set(cases) - {None} == set(UNRECORDED_SHAPES)
    for shape, text in cases.items():
        s = text.index("foo")
        assert unrecorded_shape(text, s, s + 3) == shape, (shape, text)
    # the FIRST alternative always runs, and a `first` that has ended no longer covers what follows
    for text in ("by first | simp [foo] | rfl", "by\n  first\n    | rfl\n    | simp\n  exact foo"):
        s = text.index("foo")
        assert unrecorded_shape(text, s, s + 3) is None, text


# ── A-14: the shapes NC-11 met on v5d-mathlibonly (the review of 2026-10-03, REFS-06) ──────────────
# 703 of NC-11's 1,164 unrecorded hits there were these shapes, and the view refused 129 `ok` rows
# whose only hits they were. Each constant below is what the token resolved to in the row's
# namespace (`Foo` here, as `WeierstrassCurve.VariableChange.u` there).

U3 = NameUniverse.from_rows(ROWS + [(n, "Mathlib.Foo", ".") for n in (
    "Foo.add", "Foo.u", "Foo.w", "Foo.max", "Foo.Type", "Foo.cons", "Foo.next", "Foo.iterate")]
    + [("Fin", "Init.Prelude", "."), ("aux", "Mathlib.Other", "."), ("Sym2", "Mathlib.Data.Sym.Sym2", ".")],
    premise_prefixes=("Mathlib.",))


def hits3(proof: str, target: str = "∀ (x₀ : ℕ), x₀ = x₀") -> list[str]:
    s = spelled_constants(view(proof, target=target), U3)
    return [t for t, _ in s.target + s.proof]


def test_a14_a_universe_level_names_no_constant_and_the_same_name_as_a_term_does():
    assert hits3("by ⟪·⟫", target="{x₀ : Type u} (x₁ : Sort (max 1 w)) : x₀ = x₀") == []
    assert hits3("by ⟪·⟫", target="(x₀ : Type (max (u + 1) w)) : ULift.{max u w} x₀ = x₀") == []
    assert hits3("by exact (isSheaf_iff.{w} x₀).mp h₀") == []
    assert hits3("by exact u") == ["u"]                       # written as a term, it is `Foo.u`
    assert hits3("by exact (f (g u))") == ["u"]               # parentheses that open no level


def test_a14_a_bare_sort_is_a_keyword_and_a_dotted_one_is_spelled():
    assert hits3("by ⟪·⟫", target="(x₀ : Type u) (x₁ : Prop) : x₀ = x₀") == []
    assert hits3("by ⟪·⟫", target="(x₀ : Type u) : Foo.Type x₀ = x₀") == ["Foo.Type"]


def test_a14_a_case_tag_names_a_goal_and_a_case_alternative_may_carry_an_at():
    assert hits3("by\n  constructor\n  case cons.left => exact h₀\n  case cons.right x₄ h₁ => exact h₁") == []
    assert hits3("by\n  cases x₀\n  case nil.nil | cons.nil | think => simp at h₀") == []
    assert hits3("by\n  exact cons.left") == ["cons.left"]   # the same name in a term is spelled
    assert hits3("by\n  induction x₀ using Bar.induction with\n  | nil => simp\n"
                 "  | @cons x₁ x₂ h₀ => simp") == []
    assert hits3("by\n  match x₀ with\n  | @cons x₁ x₂ h₀ => simp") == ["cons"]   # a pattern


def test_a14_an_alternative_list_whose_with_continues_its_tactics_line_is_still_the_cases():
    """Row 136290's shape: `induction x₆, h₀\\n    using … with`, the bars at the tactic's column."""
    proof = ("by\n  induction x₀, h₀\n    using Bar.induction_on_inter Bar.symm with\n"
             "  | cons => simp\n  | basic x₁ h₁ => simp")
    assert hits3(proof) == []
    assert hits3("by\n  exact match x₀,\n      x₁ with\n  | cons => rfl") == ["cons"]   # a `match`


def test_a14_next_and_iterate_head_a_tactic_and_are_constants_in_a_term():
    assert hits3("by\n  induction x₀\n  next => rfl\n  next x₁ h₀ =>\n    · next h₁ _ => rfl") == []
    assert hits3("by\n  · iterate 2 rw [h₀]\n  iterate 4 exact h₀") == []
    assert hits3("by exact next x₀") == ["next"]
    assert hits3("by exact iterate x₀ 2") == ["iterate"]


def test_a14_an_open_names_namespaces_and_what_follows_its_in_is_checked():
    assert hits3("by\n  open scoped Fin.CommRing in\n  simp only [h₀]") == []
    assert hits3("by\n  open Fin in\n  exact Fin") == ["Fin"]
    assert hits3("by\n  open Fin in exact Fin") == ["Fin"]


def test_a14_a_where_helpers_definition_is_no_reference_and_its_use_without_a_span_is():
    assert hits3(":= h₀ (by simp)\n  where aux {x₁} (x₂ : ℕ) : x₂ = x₂ := rfl") == []
    assert hits3(":= h₀ (by simp)\nwhere\n  aux : ∀ x₃ : ℕ, x₃ = x₃ := by\n    intro x₃") == []
    assert hits3(":= aux x₀\n  where aux (x₂ : ℕ) : x₂ = x₂ := rfl") == ["aux"]


def test_a14_an_aesop_rule_set_is_no_constant_and_an_aesop_rule_still_fires():
    assert hits3("by\n  aesop (rule_sets := [Sym2, -Foo.add])") == []
    assert hits3("by\n  aesop (add simp Sym2) (rule_sets := [Sym2])") == ["Sym2"]


def test_a14_a_name_literal_is_data_and_a_double_quoted_name_refers():
    assert hits3("by ⟪·⟫", target="x₀ = Lean.Expr.const `Fin []") == []
    assert hits3("by ⟪·⟫", target="x₀ = Lean.Expr.const ``Fin []") == ["Fin"]


def test_a14_a_percent_notation_front_is_gap_m2_037_and_modulo_is_no_shape():
    """`mfderiv% f x` is Mathlib's manifold notation, whose constant is hidden (GAP-M2-037). NC-11
    used to file these 196 hits as unrecorded."""
    from scmd.data.compliance import unrecorded_shape
    for text in ("(x₁ : mfderiv% x₀ x₂ = 0)", "HasMFDerivAt% x₀ x₁ x₂", "TangentSpace%\n  x₀"):
        e = text.index("%")
        s = e - len(text[:e].split()[-1].lstrip("("))
        assert unrecorded_shape(text, s, e) == "notation_front", text
    for text in ("x₀ = foo % 2", "x₀ = foo%2"):
        s = text.index("foo")
        assert unrecorded_shape(text, s, s + 3) is None, text


def test_a14_the_reviews_own_rows_lose_their_false_hits_and_keep_their_real_ones():
    """Real texts of v5d-mathlibonly, with the constants their tokens resolved to. In row 163533 the
    statement's `Type` is a keyword and its `PSet.Type` a real spelled constant."""
    u = NameUniverse.from_rows(ROWS + [("WeierstrassCurve.VariableChange.u", "Mathlib.X", "."),
                                       ("PSet.Type", "Mathlib.SetTheory.ZFC.PSet", "."),
                                       ("PSet.mk", "Mathlib.SetTheory.ZFC.PSet", "."),
                                       ("PSet", "Mathlib.SetTheory.ZFC.PSet", "."),
                                       ("Stream'.WSeq.nil", "Mathlib.Data.WSeq.Basic", ".")],
                               premise_prefixes=("Mathlib.",))
    v = view("by ⟪·⟫", target="{x₀ : Type u} [CommRing x₀] (x₁ : x₀) : x₁ = x₁",
             name="WeierstrassCurve.VariableChange.t")
    assert spelled_constants(v, u).n == 0                                    # row 218979
    v = view("by ⟪·⟫", target="(x₀ : Type u_1) (x₁ : x₀ → PSet) : PSet.Type (PSet.mk x₀ x₁) = x₀",
             name="PSet.t")
    assert [t for t, _ in spelled_constants(v, u).target] == ["PSet", "PSet.Type", "PSet.mk"]
    proof = ("by\n  have := congr_arg Seq.destruct h₂\n"
             "    case nil.nil | nil.cons | nil.think | think => simp at this")   # row 201362
    assert spelled_constants(view(proof, name="Stream'.WSeq.t"), u).n == 0


# ── Article 13 (amendment row 5): comments are not data ─────────────────────────────────────────

def kinds(text: str) -> list[tuple[str, str]]:
    return [(s.kind, text[s.start:s.end]) for s in comment_spans(text)]


def test_article13_each_comment_kind_is_found():
    assert kinds("by\n  simp -- why") == [("line", "-- why")]
    assert kinds("a /- c -/ b") == [("block", "/- c -/")]
    assert kinds("#adaptation_note /-- was `grind` -/\n  simp") == [("doc", "/-- was `grind` -/")]
    assert kinds("/-! ## Notes -/\nx") == [("moddoc", "/-! ## Notes -/")]


def test_article13_block_comments_nest():
    # Lean's `finishCommentBlock` counts `/-` and `-/`; a non-nesting scan stops at the inner close.
    assert kinds("a /- x /- y -/ z -/ b") == [("block", "/- x /- y -/ z -/")]
    assert kinds("x /- never closed") == [("block", "/- never closed")]


def test_article13_literals_and_operators_are_not_comments():
    assert kinds('by exact "--" ++ "/-"') == []                     # string literals
    assert kinds("by exact ['\"', '-'] -- real") == [("line", "-- real")]   # char literals
    assert kinds('r#"-- raw "# ++ r"/-"') == []                    # raw strings
    assert kinds("«term_--_» x") == []                             # a «name» literal
    assert kinds("simp [-foo]; rcases h with ⟨x, -⟩; exact a - -b") == []
    assert kinds("fun h' h'' => h'.trans h''") == []                # primes are not char literals


def test_article13_comment_text_reads_every_stream():
    c = comment_text(view("by simp -- p", target="T -- t",
                          slots=("(α : Type) : Prop where /-- a field -/ f : True",)))
    assert [k for k, _ in c.target] == ["line"] and [k for k, _ in c.proof] == ["line"]
    assert [k for k, _ in c.slots] == ["doc"] and c.n == 3
    assert comment_text(view("by simp", slots=("(a : ℕ) : a = a",))).n == 0


def test_article13_unread_slots_are_none_not_clean():
    s = summarise([view("by simp")], U)
    assert s["art13_rows_comment_in_slot"] is None
    s = summarise([view("by simp", slots=("x -- c",)), view("by simp", slots=())], U)
    assert s["art13_rows_comment_in_slot"] == 1 and s["art13_rows_comment_in_proof"] == 0


def test_article13_strip_is_complete_and_idempotent():
    for t in ("by\n  -- note\n  simp -- trailing\n  exact h", "a /- x /- y -/ z -/ b",
              "#adaptation_note /-- d -/\n  simp_all", 'by exact "--" -- c'):
        s = strip_comments(t)
        assert comment_spans(s) == [] and strip_comments(s) == s
    assert strip_comments("by\n  -- note\n  simp -- trailing\n  exact h") == "by\n  simp\n  exact h"
    assert strip_comments('by exact "--" -- c') == 'by exact "--"'


def test_article13_strip_keeps_every_column():
    # Cutting the comment out would move `simp` from column 14 to column 3 and change the parse.
    t = "by\n  /- first -/ simp\n  exact h"
    s = strip_comments(t)
    assert s.split("\n")[1].index("simp") == t.split("\n")[1].index("simp")
    assert strip_comments("a\n\n  b") == "a\n\n  b"                 # an untouched blank line stays


def test_article13_the_tokenizer_card_must_certify_a_stripped_fit():
    from scmd.tok.artifacts import artifact
    ms16k = json.loads(artifact("ms16k").card_path.read_text(encoding="utf-8"))
    assert "no fit_text" in tokenizer_fit_violation(ms16k)          # fit to whole mathlib files
    ok = {"fit_text": {"comments": "stripped", "stripper": "scmd.data.compliance.strip_comments",
                       "sha256": "0" * 64}}
    assert tokenizer_fit_violation(ok) is None
    assert "not 'stripped'" in tokenizer_fit_violation(
        {"fit_text": dict(ok["fit_text"], comments="kept")})
    assert "no sha256" in tokenizer_fit_violation({"fit_text": dict(ok["fit_text"], sha256="")})
    assert "no stripper" in tokenizer_fit_violation({"fit_text": dict(ok["fit_text"], stripper="")})


# --- amendment row 6: the comments whose MARKER the source renderer ate -------------------------

EATEN_SRC = "@[simp high] -- High priority shortcut lemma\nlemma map_mem_nonunits_iff [Monoid α] : x = y"


def test_article13_the_renderer_eats_a_marker_the_lexer_needs():
    # The mechanism, through the real renderer: `strip_attributes` stops at `--`, and `_from_source`
    # drops that `--` as the declaration's written name. The prose ships; the lexer sees nothing.
    from scmd.data.premise import _from_source
    shown = _from_source("map_mem_nonunits_iff", EATEN_SRC)
    assert "High priority shortcut lemma" in shown
    assert comment_spans(shown) == []                               # the blind spot row 6 fixes
    assert [s.kind for s in shown_source_comments(EATEN_SRC, shown)] == ["line"]


def test_article13_source_side_finds_each_eaten_shape():
    # `/- -/` at the head: the `/-` is eaten and a lone `-/` is not an opener.
    blk = "/- a block note here -/\ntheorem t : True"
    assert comment_spans("a block note here -/ theorem t : True") == []
    assert [s.kind for s in shown_source_comments(blk, "a block note here -/ theorem t : True")] \
        == ["block"]
    # `--@[simps]`: the name drop stops at `[`, so the slot begins `[simps]`, not `@[simps]`.
    assert len(shown_source_comments("--@[simps]\ndef foo : Nat", "[simps] def foo : Nat")) == 1
    # A comment the slot budget cut part-way is still found: its first 40 characters are shown.
    long_src = "-- a long comment explaining the reason for this lemma in detail\ntheorem t : True"
    assert len(shown_source_comments(long_src, "a long comment explaining the reason for thi")) == 1


def test_article13_source_side_is_quiet_on_what_the_renderer_strips():
    # A leading doc comment, and a docstring inside a leading attribute, never reach the model.
    doc = "/-- The doc of the plain premise. -/\ntheorem p (a : ℕ) : a = a"
    assert shown_source_comments(doc, "(a : ℕ) : a = a") == []
    attr = "@[to_additive /-- the additive version of it -/]\ntheorem q : x = x"
    assert shown_source_comments(attr, ": x = x") == []
    # A comment too short to judge is never matched, even where its text happens to occur.
    assert shown_source_comments("-- ok\ntheorem t : ok = ok", "theorem t : ok = ok") == []
    assert shown_source_comments("theorem t : True", "theorem t : True") == []


def test_article13_comment_body_drops_the_markers_of_every_kind():
    for text, body in (("-- a  b", "a b"), ("/- a\n b -/", "a b"), ("/-- a b -/", "a b"),
                       ("/-! a b -/", "a b"), ("/- never closed", "never closed")):
        assert comment_body(text, comment_spans(text)[0]) == body


# ── v5e view rows: the tokenizer's syntax spans, and goal tags (2026-10-06) ──────────────────────

def test_a_name_inside_a_syntax_span_the_view_records_is_not_spelled_and_its_twin_is():
    """`RowView.syntax_spans`: a v5e view's tokenizer (cst2k) read `[add_comm]` here as one token of
    Lean's table, so the name inside is syntax. Without the span it is a spelled constant."""
    proof = "by exact x₀[add_comm]"
    at = proof.index("[add_comm]")
    spans = ((), ((at, at + len("[add_comm]")),))
    from dataclasses import replace
    v = view(proof)
    assert spelled_constants(v, U).proof == [("add_comm", "add_comm")]
    assert spelled_constants(replace(v, syntax_spans=spans), U).proof == []
    elsewhere = ((), ((0, 2),))
    assert spelled_constants(replace(v, syntax_spans=elsewhere), U).proof == [("add_comm", "add_comm")]


def test_a_goal_tag_is_no_local_and_the_locals_it_binds_still_are():
    from scmd.data.compliance import binder_names
    assert binder_names("  case neg h₀ =>\n  simp") == {"h₀"}
    assert noncanonical_locals(view("by\n  case neg h₀ =>\n  simp")) == []
    assert noncanonical_locals(view("by\n  case neg h =>\n  simp")) == ["h"]      # its twin
    assert binder_names("induction l with\n  | nil => rfl") == frozenset()
    assert binder_names("rcases h with h₀ | h'") == {"h₀", "h'"}               # a pattern, no `=>`
    assert binder_names("(h₁ : ∀ᶠ (x₃ : ℕ) in f, p x₃)") == {"h₁", "x₃"}
    assert noncanonical_locals(view("by\n  filter_upwards [h₀] with x hx", target="∀ᶠ (x₀ : ℕ) in f, p x₀")) == ["hx", "x"]
