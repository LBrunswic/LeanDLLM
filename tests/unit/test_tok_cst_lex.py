"""cst2k's lexer is Lean's (v4.33.1, `Lean/Parser/Basic.lean`), rule by rule.

Each test names the Lean definition it pins. A small hand-made token table stands in for Mathlib's:
the rules under test are the lexer's, and every one of them is a property of the table it is given.
"""
from __future__ import annotations

import pytest

from scmd.tok.cst.lex import (CHAR, COMMENT, FIELD_IDX, IDENT, LEX_ERROR, LITERAL, NUM, TOKEN,
                              WHITESPACE, LexRefusal, TokenTable, gaps, is_id_first, is_id_rest,
                              is_identifier_shaped, is_letter_like, is_sub_script_alnum, lex)

GLOBAL = ["(", ")", "[", "]", "{", "}", ":", ":=", ".", "..", "|>.", ".{", "fun", "by", "at", "=>",
          "ℕ", "ℕ+", "→", "''", "⁻¹'", "+", "=", "≥", "ℝ", "_", "@", "·", "⟨", "⟩", ",", "|", "?",
          "with", "case", "Type", "Sort", "!"]
SCOPED = {"Topology": ["𝓝", "𝓝["], "NNReal": ["ℝ≥0"], "Manifold": ["MDiffAt[", "MDiffAt"],
          "Real": ["π"]}


@pytest.fixture(scope="module")
def table() -> TokenTable:
    return TokenTable(GLOBAL, SCOPED)


def kinds(text: str, m) -> list[tuple[str, str]]:
    return [(lx.kind, text[lx.start:lx.end]) for lx in lex(text, m)]


# ── characters: Init/Meta/Defs.lean:97-142 ─────────────────────────────────────────────────────────

def test_letter_like_is_v4_33_1s_widened_range():
    """v4.33.1 added Latin-1 and Latin Extended-A letters; × and ÷ stay operators, λ Π Σ stay out."""
    assert is_letter_like("é") and is_letter_like("ą") and is_letter_like("α") and is_letter_like("ℕ")
    assert not any(is_letter_like(c) for c in "×÷λΠΣ")
    assert is_letter_like("𝓝") and is_letter_like("𝔼")


def test_identifier_characters():
    assert is_id_first("_") and not is_id_first("1") and not is_id_first("₀")
    assert all(is_id_rest(c) for c in "a1_'!?₀ₐ") and is_sub_script_alnum("ⱼ")
    assert not is_id_rest(".") and not is_id_rest("¹")
    assert is_identifier_shaped("fun") and is_identifier_shaped("ℕ") and not is_identifier_shaped("ℕ+")


# ── identifiers against tokens: Basic.lean:921-1013 ───────────────────────────────────────────────

def test_a_keyword_wins_a_tie_and_a_longer_identifier_wins_the_keyword(table):
    m = table.matcher()
    assert kinds("fun x", m) == [(TOKEN, "fun"), (IDENT, "x")]
    assert kinds("funx", m) == [(IDENT, "funx")]
    assert kinds("ℕ+ ℕ", m) == [(TOKEN, "ℕ+"), (TOKEN, "ℕ")]


def test_the_tie_is_measured_in_utf8_bytes_as_lean_measures_it(table):
    """`isToken` compares `utf8ByteSize` with `byteDistance`: `ℕx` (4 bytes of ident) beats `ℕ`
    (3 bytes), so it is one identifier."""
    assert kinds("ℕx", table.matcher()) == [(IDENT, "ℕx")]


def test_a_dotted_identifier_is_one_lexeme_with_its_pieces(table):
    lx = lex("Nat.succ_le.mp h₀", table.matcher())
    assert [x.kind for x in lx] == [IDENT, IDENT]
    assert lx[0].pieces == ((0, 3), (4, 11), (12, 14))


def test_an_escaped_part_is_read_to_its_guillemet(table):
    lx = lex("«a b».c x", table.matcher())
    assert lx[0].kind == IDENT and lx[0].pieces == ((0, 5), (6, 7))


def test_a_dot_before_a_digit_ends_the_identifier(table):
    """`isIdCont` needs an identifier start after the dot; `fieldIdx` then reads digits only."""
    assert kinds("h.2.1", table.matcher()) == [(IDENT, "h"), (TOKEN, "."), (FIELD_IDX, "2"),
                                               (TOKEN, "."), (FIELD_IDX, "1")]


def test_the_pipeline_projection_reads_a_field_index(table):
    assert kinds("e |>.2.symm", table.matcher()) == [(IDENT, "e"), (TOKEN, "|>."), (FIELD_IDX, "2"),
                                                     (TOKEN, "."), (IDENT, "symm")]


# ── numbers: Basic.lean:817-919 ───────────────────────────────────────────────────────────────────

def test_numerals(table):
    m = table.matcher()
    assert kinds("2.5e-3", m) == [(NUM, "2.5e-3")]
    assert kinds("0x1F", m) == [(NUM, "0x1F")]
    assert kinds("1_000", m) == [(NUM, "1_000")]
    assert kinds("2..5", m) == [(NUM, "2"), (TOKEN, ".."), (NUM, "5")]
    assert kinds("2x", m) == [(NUM, "2"), (IDENT, "x")]


def test_a_numeral_lean_rejects_is_refused(table):
    with pytest.raises(LexRefusal) as e:
        lex("1e", table.matcher())
    assert e.value.reason == LEX_ERROR


# ── what the corpus must not hold ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("text,reason", [
    ("a -- note", COMMENT), ("a /- note -/ b", COMMENT), ("/-- doc -/ a", COMMENT),
    ('a "s"', LITERAL), ("a 'c'", LITERAL), ("a `Nat", LITERAL), ('a r"x"', LITERAL),
    ("a\tb", WHITESPACE), ("a\r\nb", WHITESPACE)])
def test_comments_literals_tabs_and_carriage_returns_are_refused(table, text, reason):
    with pytest.raises(LexRefusal) as e:
        lex(text, table.matcher())
    assert e.value.reason == reason


def test_two_quotes_are_a_token_not_a_character_literal(table):
    assert kinds("f '' s", table.matcher()) == [(IDENT, "f"), (TOKEN, "''"), (IDENT, "s")]


def test_a_character_no_token_starts_is_one_char_lexeme(table):
    assert kinds("a ∞ b", table.matcher()) == [(IDENT, "a"), (CHAR, "∞"), (IDENT, "b")]


# ── scopes ────────────────────────────────────────────────────────────────────────────────────────

def test_a_scoped_token_lexes_only_when_its_namespace_is_open(table):
    assert kinds("𝓝 x", table.matcher()) == [(IDENT, "𝓝"), (IDENT, "x")]
    assert kinds("𝓝 x", table.matcher(["Topology"])) == [(TOKEN, "𝓝"), (IDENT, "x")]
    assert kinds("ℝ≥0 x", table.matcher(["NNReal"])) == [(TOKEN, "ℝ≥0"), (IDENT, "x")]


def test_a_notation_front_is_on_in_every_scope(table):
    """`MDiffAt[` begins like an identifier and is not one: no identifier can be read as it, and a
    print uses it in the root scope (GAP-M2-037)."""
    assert "MDiffAt[" in table.notation_fronts() and "𝓝[" in table.notation_fronts()
    assert kinds("MDiffAt[s] f", table.matcher()) == [(TOKEN, "MDiffAt["), (IDENT, "s"),
                                                      (TOKEN, "]"), (IDENT, "f")]
    assert "𝓝" in table.scoped_words() and "π" in table.scoped_words()


def test_gaps_interleave_back_to_the_text(table):
    text = "  fun x =>\n    x  "
    lx = lex(text, table.matcher())
    g = gaps(text, lx)
    assert "".join(a + text[b.start:b.end] for a, b in zip(g, lx)) + g[-1] == text
