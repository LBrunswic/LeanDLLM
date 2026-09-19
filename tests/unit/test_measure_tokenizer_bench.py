"""`tokenizer_bench`'s two scoring rules, each pinned by the defect it was caught making.

Both defects produced plausible numbers, which is why each has a test rather than a comment:
  * an ASYMMETRIC boundary rule read 0.695232 span-exact for cl100k, o200k, Llama-3 and Qwen2.5 —
    identical to six decimals across four vocabularies — because whitespace glued to a token's END
    counted as a straddle while whitespace at its START did not;
  * an UNCLAMPED codec-to-raw offset mapped the codec's prepended space to raw position -1, which a
    slice reads from the END of the string, so SCMD's identifier-cleanliness read 0.470 instead of
    0.689 on the same 300 blocks.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "measure"))
import tokenizer_bench as tb  # noqa: E402


def test_whitespace_glued_to_either_end_of_a_token_does_not_break_a_boundary():
    text = "exact h)\n  simp"
    # cl100k-style: `)\n  ` is one token (punctuation run + trailing newline/indent)
    offs = [(0, 5), (5, 7), (7, 11), (11, 15)]
    is_b = tb.raw_boundaries(text, offs)
    assert is_b(8), "the newline after `)` is layout, not content: a span ending at `)` is exact"
    assert is_b(11) and is_b(7)


def test_a_token_with_content_on_both_sides_of_x_does_break_it():
    text = "[Set.mem_setOf]"
    offs = [(0, 8), (8, 15)]           # `[Set.mem` + `_setOf]` — S4's documented example
    is_b = tb.raw_boundaries(text, offs)
    assert not is_b(1), "the identifier starts inside `[Set.mem`, so its start is not a boundary"
    assert not is_b(14)
    assert is_b(8)


def test_leading_whitespace_is_still_allowed():
    text = "a  foo"
    is_b = tb.raw_boundaries(text, [(0, 1), (1, 6)])     # `  foo`
    assert is_b(3), "Metaspace / GPT-2 put the space before the word; that must not count"


def test_positions_outside_the_text_are_never_boundaries():
    is_b = tb.raw_boundaries("ab", [(0, 2)])
    assert not is_b(-1) and not is_b(3)


def test_a_repinned_external_tokenizer_is_refused_rather_than_measured(tmp_path, monkeypatch):
    ext = tmp_path / "external" / "gpt2"
    ext.mkdir(parents=True)
    (ext / "tokenizer.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(tb, "EXTERNAL", {"gpt2": ("openai-community/gpt2", "x" * 40, "0" * 16)})
    monkeypatch.setattr(tb, "_ours", lambda key: None)
    with pytest.raises(SystemExit, match="re-pin deliberately"):
        tb.load_all(tmp_path)


@pytest.mark.parametrize("name", sorted(tb.STANDS_FOR))
def test_every_system_attribution_names_a_pinned_tokenizer(name):
    assert name in tb.EXTERNAL, f"STANDS_FOR names {name!r}, which is not pinned in EXTERNAL"


def test_scmd_offsets_are_clamped_so_a_fragments_first_token_is_not_read_from_the_end():
    pytest.importorskip("tokenizers")
    tok = tb._ours("ms16k")
    text = "uniformContinuous_id.mul"
    offs = tok.offsets(text)
    assert all(0 <= a <= b <= len(text) for a, b in offs), offs
    assert text[offs[0][0]:offs[0][1]].strip(), \
        "the first token maps to an empty slice — the -1 offset is back"
    is_b = tb.raw_boundaries(text, offs)
    assert is_b(0), "an identifier at the very start of a fragment starts on a boundary"
