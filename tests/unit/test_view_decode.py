"""A view's reference tokens written back as Lean text (`scmd.data.view.decode`): the harness's half of
a view, and the text the `[S43d]` gold oracle hands Lean."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

from scmd.data.shard import ShardReader
from scmd.data.view.build import build_view, written_span
from scmd.data.view.decode import decode_stream, is_field_position, render_pointer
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


def test_a_reference_token_past_the_rows_gold_is_refused(tmp_path):
    with pytest.raises(PointerError):
        tok = ExactCharTok()
        decode_stream([tok._id("a"), V + 3], [7], V, tok, parts)
