"""cst2k's symbols: every identifier classified by what the database says it is, names never
spelled, and the text recovered byte for byte (proposal §4.5-§4.8, design §3).

The round trip asked of every case is `render(sym.keys, sym.hole_text) == text`: the symbols, with
each hole written as the text it covered, give the text back exactly, every space and line break.
"""
from __future__ import annotations

import pytest

from scmd.tok.cst.lex import TokenTable
from scmd.tok.cst.symbols import (CASE, GLUE, HOLE, KEYWORD, LABEL, LOCAL, MISALIGNED, NAMED_ARG,
                                  NONCANONICAL, NOTATION, PATTERN, SPACE, SYNTAX, TACTIC, UNIVERSE,
                                  UNRESOLVED, LOCAL_OVERFLOW, SymbolRefusal, implied_space, render,
                                  symbolise)

GLOBAL = ["(", ")", "[", "]", "{", "}", ":", ":=", ".", "..", "|>.", ".{", "fun", "by", "at", "=>",
          "ℕ", "→", "+", "=", "_", "@", "·", "⟨", "⟩", ",", "|", "?", "with", "case", "Type", "Sort",
          "!", "<;>", ";", "^", "⊢", "←", "∀", "open", "in", "let", "-"]


@pytest.fixture(scope="module")
def m():
    return TokenTable(GLOBAL, {"Topology": ["𝓝"]}).matcher()


def at(text: str, sub: str, nth: int = 0) -> tuple[int, int]:
    """`[start, end)` of the `nth` occurrence of `sub` in `text`."""
    i = -1
    for _ in range(nth + 1):
        i = text.index(sub, i + 1)
    return i, i + len(sub)


def sym(text, refs=(), locals_=None, m=None, **kw):
    s = symbolise(text, refs, locals_, matcher=m, **kw)
    assert render(s.keys, s.hole_text) == text, "the round trip must be byte-exact"
    return s


# ── names are holes, locals are rows ──────────────────────────────────────────────────────────────

def test_a_reference_is_one_hole_carrying_its_constant(m):
    s = sym("Nat.succ_le x₀", [(0, 11, 42, "term")], ["x₀"], m)
    assert s.keys == [HOLE, LOCAL + "x₀"] and s.holes == [(0, 42)] and s.hole_text == ["Nat.succ_le"]


def test_a_field_suffix_is_a_hole_of_its_own_after_the_local(m):
    """Q2: `h₀.symm` writes a local, a dot and the constant Lean resolved `symm` to."""
    s = sym("h₀.symm", [(3, 7, 7, "field_notation")], [(0, 2, "h₀")], m)
    assert s.keys == [LOCAL + "h₀", SYNTAX + ".", HOLE] and s.holes == [(2, 7)]


def test_a_numeric_projection_denotes_and_is_a_hole(m):
    """`iff.2`: Lean records the projection `Iff.mpr` at the `2` (an `identProj` occurrence)."""
    s = sym("foo.2 x₀", [(0, 3, 1, "term"), (4, 5, 2, "field_notation")], ["x₀"], m)
    assert [k for k in s.keys] == [HOLE, SYNTAX + ".", HOLE, LOCAL + "x₀"]


def test_a_head_spans_universes_and_at_sign_stay_syntax(m):
    """A render's head span covers `Foo.{u}`; a proof's can cover `@foo`. The hole is the name only."""
    s = sym("@Foo.{u} x₀", [(0, 8, 5, "head")], ["x₀"], m)
    assert s.keys[:3] == [SYNTAX + "@", HOLE, SYNTAX + ".{"] and s.hole_text == ["Foo"]
    assert s.word_class[s.keys.index(SYNTAX + "u")] == UNIVERSE


def test_a_span_that_cuts_a_name_is_refused(m):
    with pytest.raises(SymbolRefusal) as e:
        sym("Nat.succ", [(1, 5, 3, "term")], None, m)
    assert e.value.reason == MISALIGNED


def test_a_local_is_decided_by_the_binder_table_not_by_its_spelling(m):
    """Article 4: `x₇` with no binder is not a local; it is unresolved and the text is refused."""
    with pytest.raises(SymbolRefusal) as e:
        sym("x₇ = x₇", [], ["x₀"], m)
    assert e.value.reason == UNRESOLVED
    assert sym("x₇ = x₇", [], ["x₇"], m).keys[0] == LOCAL + "x₇"


def test_a_non_canonical_local_is_refused_and_this_has_a_row(m):
    with pytest.raises(SymbolRefusal) as e:
        sym("exact H", [], [(6, 7, "H")], m, tactics=[(0, 7, "Lean.Parser.Tactic.exact")])
    assert e.value.reason == NONCANONICAL
    s = sym("exact this", [], [(6, 10, "this")], m, tactics=[(0, 10, "Lean.Parser.Tactic.exact")])
    assert s.keys[-1] == LOCAL + "this"


def test_local_indices_are_capped_at_64(m):
    with pytest.raises(SymbolRefusal) as e:
        sym("x₆₄", [], ["x₆₄"], m)
    assert e.value.reason == LOCAL_OVERFLOW


# ── syntax words, by position ─────────────────────────────────────────────────────────────────────

def test_universe_levels(m):
    t = "Type u → Sort (max u v) → Foo.{w}"
    s = sym(t, [(*at(t, "Foo"), 1, "term")], None, m)
    words = {s.keys[i][1:]: c for i, c in s.word_class.items()}
    assert words == {"u": UNIVERSE, "max": UNIVERSE, "v": UNIVERSE, "w": UNIVERSE}


def test_named_arguments_and_field_labels(m):
    s = sym("f (α := x₀) { toFun := x₁ }", [(0, 1, 1, "term")], ["x₀", "x₁"], m)
    words = {s.keys[i][1:]: c for i, c in s.word_class.items()}
    assert words == {"α": NAMED_ARG, "toFun": LABEL}


def test_tactic_words_sit_at_the_tactic_records_starts(m):
    text = "by\n  simp only [foo] at h₀\n  rintro ⟨x₀, rfl⟩"
    simp, rintro = at(text, "simp only [foo] at h₀"), at(text, "rintro ⟨x₀, rfl⟩")
    tac = [(*simp, "Lean.Parser.Tactic.simp"), (*rintro, "Lean.Parser.Tactic.rintro")]
    s = sym(text, [(*at(text, "foo"), 9, "term")], [(*at(text, "h₀"), "h₀"), (*at(text, "x₀"), "x₀")],
            m, tactics=tac)
    words = {s.keys[i][1:]: c for i, c in s.word_class.items()}
    assert words == {"simp": TACTIC, "only": KEYWORD, "rintro": TACTIC, "rfl": PATTERN}


def test_a_tactic_word_away_from_a_head_is_not_syntax(m):
    """`simp` in a term, with no reference: unresolved, never taken for the tactic."""
    with pytest.raises(SymbolRefusal) as e:
        sym("f simp", [(0, 1, 1, "term")], None, m, tactics=[(0, 6, "Lean.Parser.Tactic.exact")])
    assert e.value.reason == UNRESOLVED


def test_case_tags_and_named_holes(m):
    s = sym("case inl => exact ?h", [], None, m, tactics=[(12, 20, "Lean.Parser.Tactic.exact")])
    words = {s.keys[i][1:]: c for i, c in s.word_class.items()}
    assert words == {"inl": CASE, "exact": TACTIC, "h": CASE}


def test_notation_words(m):
    """A notation span marks syntax the elaborator expanded; a print's scoped word is notation."""
    s = sym("𝓝 x₀", [(0, 1, 3, "notation")], ["x₀"], m)
    assert s.word_class == {0: NOTATION}
    s = sym("𝓝 x₀", [], ["x₀"], m, notation_words=frozenset({"𝓝"}))
    assert s.word_class == {0: NOTATION}


# ── whitespace ────────────────────────────────────────────────────────────────────────────────────

def test_the_space_lean_needs_between_two_names_is_implied(m):
    s = sym("f x₀ x₁", [(0, 1, 1, "term")], ["x₀", "x₁"], m)
    assert SPACE not in s.keys
    s = sym("f  x₀", [(0, 1, 1, "term")], ["x₀"], m)
    assert s.keys.count(SPACE) == 1                     # the second space is written


def test_spaces_lean_does_not_need_are_written(m):
    s = sym("x₀ = x₁", [], ["x₀", "x₁"], m)
    assert s.keys == [LOCAL + "x₀", SPACE, SYNTAX + "=", SPACE, LOCAL + "x₁"]
    s = sym("(x₀)", [], ["x₀"], m)
    assert SPACE not in s.keys


def test_a_name_and_a_numeral_need_their_space_too(m):
    s = sym("x₀ ^ 2 + f 2", [(9, 10, 1, "term")], ["x₀"], m)
    assert s.keys.count(SPACE) == 4


def test_an_escaped_name_needs_no_space_and_gets_a_glue_when_it_has_none(m):
    s = sym("«a»x₀", [(0, 3, 1, "term")], ["x₀"], m)
    assert s.keys == [HOLE, GLUE, LOCAL + "x₀"]


def test_layout_trailing_spaces_blank_lines_and_wide_indents_round_trip(m):
    for text in [":= by\n  x₀  \n\n    \n  x₁", "x₀\n" + " " * 70 + "x₁", "\n x₀ ", "x₀\n"]:
        sym(text, [], ["x₀", "x₁"], m)


def test_the_implied_space_is_a_function_of_classes_alone():
    assert implied_space(HOLE, LOCAL + "x₀") and implied_space(SYNTAX + "fun", LOCAL + "x₀")
    assert implied_space(LOCAL + "x₀", "n2") and not implied_space("n2", "n3")
    assert not implied_space(SYNTAX + "(", HOLE) and not implied_space(HOLE, SYNTAX + ")")
    assert not implied_space(SYNTAX + "ℕ+", LOCAL + "x₀")


def test_without_the_implied_space_the_round_trip_would_fail(m):
    """Negative control: the decoder must write the space the encoder dropped."""
    s = symbolise("f x₀", [(0, 1, 1, "term")], ["x₀"], matcher=m)
    assert "".join(k[1:] if k != HOLE else "f" for k in s.keys) == "fx₀"
    assert render(s.keys, s.hole_text) == "f x₀"


def test_open_namespaces_glued_options_dischargers_and_bare_alternatives(m):
    """Four positions found on the release's proofs (`open scoped Classical in`, `let +nondep`,
    `simp (disch := positivity)`, `induction x with | mk x₁`): syntax, each with its class."""
    from scmd.tok.cst.symbols import NAMESPACE, OPTION
    t = "open Classical in f x₀"
    s = sym(t, [(*at(t, "f"), 1, "term")], ["x₀"], m)
    assert {s.keys[i][1:]: c for i, c in s.word_class.items()} == {"Classical": NAMESPACE}
    t = "let +nondep x₀ := f"
    s = sym(t, [(*at(t, "f"), 1, "term")], ["x₀"], m)
    assert {s.keys[i][1:]: c for i, c in s.word_class.items()} == {"nondep": OPTION}
    t = "simp (disch := positivity) [f]"
    s = sym(t, [(*at(t, "f"), 1, "term")], None, m, tactics=[(0, len(t), "Lean.Parser.Tactic.simp")])
    assert {s.keys[i][1:]: c for i, c in s.word_class.items()} == {
        "simp": TACTIC, "disch": NAMED_ARG, "positivity": TACTIC}
    t = "induction x₀ with | mk x₁"
    s = sym(t, [], ["x₀", "x₁"], m, tactics=[(0, len(t), "Lean.Parser.Tactic.induction")])
    assert {s.keys[i][1:]: c for i, c in s.word_class.items()} == {"induction": TACTIC, "mk": CASE}
