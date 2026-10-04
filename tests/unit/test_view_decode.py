"""A view's reference tokens written back as Lean text (`scmd.data.view.decode`): the harness's half of
a view, and the text the `[S43d]` gold oracle hands Lean."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

from scmd.data.shard import ShardReader
from scmd.data.view.build import build_view, written_span
from scmd.data.view.decode import decode_stream, is_field_position, render_pointer, token_before_dot
from scmd.data.view.source import FixtureLayer
from scmd.tok.render import PointerError

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_view_build as T  # noqa: E402

V = 16384


class ExactCharTok:
    """One token per codec character, numbered as first seen: a decoded text is exactly the encoded
    one (`test_view_build.CharTok` folds code points modulo 1000, which no decoder can invert)."""

    vocab_size = V

    def __init__(self):
        self.ids: dict[str, int] = {}
        self.chars: dict[int, str] = {}

    def _id(self, c):
        if c not in self.ids:
            self.ids[c] = len(self.ids) + 10
            self.chars[self.ids[c]] = c
        return self.ids[c]

    def encode_codec_with_offsets(self, s):
        return [self._id(c) for c in s], [(i, i + 1) for i in range(len(s))]

    def decode_codec(self, ids):
        return "".join(self.chars[i] for i in ids)

    def token_to_id(self, t):
        return None


def parts(name: str) -> tuple:
    return tuple(("s", x) for x in name.split("."))


def test_a_reference_after_an_expression_dot_is_its_field_and_elsewhere_its_root_name():
    p = parts("Eq.symm")
    for prev in ("exact h.", "exact (f x).", "rw [h₀.", "x₁₈ h₁₅ h₃₁.", "foo |>.", "congrArg (·.",
                 "«x».", "‹h›."):
        assert is_field_position(prev) and render_pointer(p, prev) == "symm"
    for prev in ("", "exact ", "exact (", "⟨", "rw [", "f x .", "simp [h,", "∫ x in 0..", "x ∈ a.."):
        assert render_pointer(p, prev) == "_root_.Eq.symm"


#: VIEW-01 (the v5d-mathlibonly review, 2026-10-03): the decoder wrote a field pointer after a postfix
#: token as `._root_.<name>`, which Lean rejects ("Invalid field `_root_`"): 127 pointers in 102 rows,
#: all 102 rows rejected. One real context per character the review measured before the dot, as the
#: database text reads up to the pointer, with the field it must decode to.
VIEW01 = [
    ("refine ⟨⟨x₁.val 1, x₁⁻¹.", "Units.val", "val", "postfix", "⁻¹"),                 # ¹ 37
    ("intro ⟨h₃ : x₁ ∈ x₂, h₄ : x₂ᶜ.", "Set.Finite", "Finite", "postfix", "ᶜ"),          # ᶜ 31
    ("exact x₀⟮x₃.val⟯.", "IntermediateField.zero_mem", "zero_mem", "closer", "⟯"),     # ⟯ 19
    ("(x₂ᵀ.", "Matrix.toNormedAddCommGroup", "toNormedAddCommGroup", "postfix", "ᵀ"),   # ᵀ 13
    ("← x₃.directionᗮ.", "Submodule.add_mem_iff_left", "add_mem_iff_left", "postfix", "ᗮ"),
    ("obtain ⟨x₃, h₁⟩ := x₁✶.", "Matroid.exists_isBasis", "exists_isBasis", "postfix", "✶"),
    ("(x₀.map (⦋0⦌.", "SimplexCategory.const", "const", "closer", "⦌"),
    ("x₂ • x₁⌋.", "Int.natAbs", "natAbs", "closer", "⌋"),
    ("⁅x₂, x₁⁆.", "Subgroup.inv_mem_iff", "inv_mem_iff", "closer", "⁆"),
    ("simpa using x₃†.", "ContinuousLinearMap.adjoint_comp_self_injective_iff",
     "adjoint_comp_self_injective_iff", "postfix", "†"),
    ("h₀ x₅ (↑ⁿ.", "OrderMonoidIso.symm", "symm", "postfix", "ⁿ"),
    ("(h₁ ▸ h₀.ne : 0 ≠ ∞.", "ENNReal.toReal", "toReal", "postfix", "∞"),
    ("‖x₃ ↪ x₁‖ = ‖x₁‖.", "Nat.descFactorial", "descFactorial", "closer", "‖"),
    ("exact ⟨x₅, h₅, (x₁⁰.", "Submonoid.pow_mem", "pow_mem", "postfix", "⁰"),
    ("le_antisymm _ x₃₊.", "MeasureTheory.Filtration.le_rightCont", "le_rightCont", "postfix", "₊"),
]


@pytest.mark.parametrize("prev, name, field, cls, token", VIEW01, ids=[t for *_, t in VIEW01])
def test_a_field_after_a_postfix_or_nullary_notation_or_any_closing_bracket_is_its_field(
        prev, name, field, cls, token):
    """The class of the token before the dot decides, not a list of characters: a postfix or nullary
    notation and every closing bracket end a term, so a name right after their dot is a field."""
    assert token_before_dot(prev) == (cls, token)
    assert is_field_position(prev) and render_pointer(parts(name), prev) == field


def test_the_token_before_the_dot_is_classed_and_only_a_term_end_makes_a_field():
    """Each class `token_before_dot` names, on the shapes the decoder meets. The negative control:
    after whitespace, a range `..`, an opening bracket, an operator or a separator, a dot begins no
    field, and the name stays `_root_.` and its full name."""
    assert token_before_dot("exact h₀.") == ("identifier", "h₀")
    assert token_before_dot("exact «x».") == ("identifier", "«x»")
    assert token_before_dot("exact h.1.") == ("numeral", "1")
    assert token_before_dot("exact (f x).") == ("closer", ")")
    assert token_before_dot("congrArg (·.") == ("placeholder", "·")
    assert token_before_dot("foo |>.") == ("pipeline", "|>")
    assert token_before_dot("exact h₀") == ("none", "")
    p = parts("Eq.symm")
    for prev, cls in (("f x .", "space"), (".", "space"), ("∫ x in 0..", "range"),
                      ("exact (.", "other"), ("⟨.", "other"), ("rw [←.", "other"), ("a +.", "other"),
                      ("⟨x₀,.", "other")):
        assert token_before_dot(prev)[0] == cls, prev
        assert not is_field_position(prev) and render_pointer(p, prev) == "_root_.Eq.symm", prev


def test_a_private_name_is_written_as_its_author_wrote_it_and_a_strange_one_escaped():
    priv = (("s", "_private"), ("s", "Mini"), ("s", "Targets"), ("s", "A"), ("n", 0),
            ("s", "Mini"), ("s", "A"), ("s", "helper"))
    assert render_pointer(priv, "exact ") == "_root_.Mini.A.helper"
    assert render_pointer(priv, "x.") == "helper"
    assert render_pointer((("s", "Foo"), ("s", "term_+_")), "exact ") == "_root_.Foo.«term_+_»"


def _view(tmp_path, doc):
    layer = FixtureLayer(doc)
    tok = ExactCharTok()
    build_view(layer, T.spec(), tok, tmp_path, vocab_size=V, tokenizer_id="t" * 64)
    return layer, tok, ShardReader(tmp_path, check_geometry=False)


def test_a_decoded_stream_is_its_database_text_with_each_reference_written_back(tmp_path):
    """Decoding is the builder run backwards. The text is unchanged except where a denoting span was a
    reference token, and there it reads the name the token decodes to. A `.{levels}` suffix stays
    text, after the name."""
    doc = copy.deepcopy(T.FIX)
    st = "(x₀ : ℕ) : double.{u} (x₀ + 1) = 2 * x₀ + 2"
    doc["rows"][0]["statement"] = {"text": st, "refs": [[11, 22, 2, "term"]]}
    layer, tok, r = _view(tmp_path, doc)
    name = lambda c: parts(layer.constant(c).name)  # noqa: E731
    rows = {row.const_id: row for row in layer.rows()}
    for i, c in enumerate(r.const_ids().tolist()):
        ex = r.example(i)
        gold = [int(g) for g in ex["gold"]]
        row = rows[int(c)]
        for ids, part in ((ex["target"], row.statement), (ex["proof"], row.proof)):
            d = decode_stream(ids, gold, V, tok, name)
            want, last = "", 0
            for ref in sorted(part.refs, key=lambda x: x.start):
                if ref.denotes and ref.const_id in gold:
                    a, b = written_span(part.text, ref)
                    want += part.text[last:a]
                    want += render_pointer(name(ref.const_id), want)
                    last = b
            want += part.text[last:]
            assert d.text == want
            for a, b, g in d.pointers:
                assert d.text[a:b] == render_pointer(name(g), d.text[:a])
    first = decode_stream(r.example(0)["target"], [int(g) for g in r.example(0)["gold"]], V, tok, name)
    assert first.text == "(x₀ : ℕ) : _root_.Mini.double.{u} (x₀ + 1) = 2 * x₀ + 2"


def test_a_field_pointer_after_a_postfix_token_decodes_as_the_field_its_source_wrote(tmp_path):
    """VIEW-01, through the builder and back: `x₀⁻¹.val` (row 16942's shape) is a field-notation span
    on `val`, one pointer in the view. It decodes to `val`, as the database wrote it; the decoder used
    to write `x₀⁻¹._root_.Units.val`, which Lean rejects."""
    doc = copy.deepcopy(T.FIX)
    doc["constants"]["9"] = {"name": "Units.val", "role": "projection",
                             "sig": {"text": "(x₀ : Units ℕ) : ℕ", "refs": []}}
    text = ":= by\n  rw [double_eq]; exact x₀⁻¹.val"
    s = text.index("val")
    doc["rows"][0]["proof"] = {"text": text, "refs": [[12, 21, 1, "term"], [s, s + 3, 9, "field_notation"]]}
    doc["rows"][0].pop("tactics")
    layer, tok, r = _view(tmp_path, doc)
    name = lambda c: parts(layer.constant(c).name)  # noqa: E731
    i = r.const_ids().tolist().index(5)
    ex = r.example(i)
    d = decode_stream(ex["proof"], [int(g) for g in ex["gold"]], V, tok, name)
    assert d.text == ":= by\n  rw [_root_.Mini.double_eq]; exact x₀⁻¹.val"
    assert [d.text[a:b] for a, b, _ in d.pointers] == ["_root_.Mini.double_eq", "val"]


def test_a_reference_token_past_the_rows_gold_is_refused(tmp_path):
    with pytest.raises(PointerError):
        tok = ExactCharTok()
        decode_stream([tok._id("a"), V + 3], [7], V, tok, parts)
