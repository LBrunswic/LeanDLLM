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
