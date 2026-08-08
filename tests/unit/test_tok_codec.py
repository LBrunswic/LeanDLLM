"""The layout codec — the half of GAP-TOK-001's fix that owes a byte-exact round-trip.

The gap was not "the artifact has no decoder". It was that whitespace never survived encoding, so
no decoder could have existed. These tests assert the property that failure lacked: for real
mathlib source, `decode(encode(t)) is t`, byte for byte, with nothing normalised on the way.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.tok.codec import (ALLOWED_WHITESPACE, CODEC, LEAD, METASPACE, NEWLINE_MARK, CodecError,
                            LayoutCodec)

# Every shape the codec has to get right, each one a way a naive line-joiner breaks.
CASES = [
    ("", "empty"),
    ("x", "one line, no newline"),
    ("x\n", "trailing newline — the commonest file ending"),
    ("\nx", "leading newline"),
    ("\n", "a lone newline"),
    ("\n\n\n", "only blank lines"),
    ("a\n\nb", "a blank line between content — the case that costs a token if done naively"),
    ("  a", "line 0 is indented; there is no preceding newline to carry it"),
    ("a\n    b\n  c", "indent goes in and back out"),
    ("theorem t : True := by\n  constructor", "the shape every proof has"),
    ("a  b", "an internal run of spaces, preserved by Metaspace rather than normalised"),
    ("a   \n b", "trailing whitespace on a line — absent from mathlib, exact anyway"),
    ("∀ x, 𝕜 ≤ ℝ\n  ⟨h, h'⟩", "multi-byte codepoints; the codec is codepoint-indexed"),
    ("a\n" + " " * 40 + "b", "a 40-space indent, so the marker is multi-digit"),
    ("-- comment\n/-- doc -/\ntheorem", "comments are just text to the codec"),
]


@pytest.mark.parametrize("text,why", CASES, ids=[w for _, w in CASES])
def test_the_codec_round_trips_byte_for_byte(text, why):
    assert CODEC.decode(CODEC.encode(text)) == text, why


@pytest.mark.parametrize("text,why", CASES, ids=[w for _, w in CASES])
def test_the_codec_string_is_something_metaspace_can_carry(text, why):
    """The output feeds `pre_tokenizers.Metaspace`, which maps EVERY whitespace to one space.

    So the codec's contract with the tokenizer is that its output contains no whitespace but the
    space itself. A newline surviving into the codec string would decode back as a space, silently.
    """
    codec = CODEC.encode(text)
    assert set(c for c in codec if c.isspace()) <= {" "}, codec
    assert "\n" not in codec


def test_encode_refuses_the_marker_characters_rather_than_producing_an_ambiguous_string():
    for mark in (NEWLINE_MARK, METASPACE):
        with pytest.raises(CodecError, match="marker"):
            CODEC.encode(f"theorem t : {mark} := rfl")


@pytest.mark.parametrize("ws", ["\t", "\r", "\x0b", "\x0c", " ", " "])
def test_encode_refuses_whitespace_metaspace_would_silently_turn_into_a_space(ws):
    """GAP-TOK-001 one layer down: Metaspace decodes any whitespace it consumed back as ' '.

    A tab would round-trip to a space with nothing raised anywhere — which is exactly the class of
    silent corruption this stage exists to remove. mathlib contains none of these [m], so refusing
    them costs nothing and converts an invisible failure into an immediate one.
    """
    assert ws not in ALLOWED_WHITESPACE
    with pytest.raises(CodecError, match="whitespace"):
        CODEC.encode(f"a{ws}b")


def test_a_blank_line_does_not_pay_for_a_separator_it_has_no_content_to_separate():
    """Worth 2.3% of the corpus's tokens, so it is a measurement, not a tidiness preference.

    The separator space after a marker exists to stop Metaspace gluing the marker onto the word
    that follows. A blank line has no such word, and emitting the space anyway leaves a bare `▁`
    that costs one token on every blank line in mathlib — 4.144 chars/token instead of 4.233 [m].
    """
    assert CODEC.encode("a\n\nb") == f"{LEAD}a {NEWLINE_MARK}0 {NEWLINE_MARK}0 b"
    assert CODEC.encode("a\nb") == f"{LEAD}a {NEWLINE_MARK}0 b"
    assert CODEC.decode(CODEC.encode("a\n\nb")) == "a\n\nb"


def test_decode_is_total_on_malformed_input():
    """The sampler emits token sequences, not well-formed codec strings.

    `render_proof` has to hand the verifier *something* it can reject with a Lean error. A Python
    traceback at that point would be scored as a harness failure rather than a wrong proof.
    """
    for junk in [NEWLINE_MARK, f"{NEWLINE_MARK}x", f" {NEWLINE_MARK}", "", "   ",
                 f"a {NEWLINE_MARK}2", f"{NEWLINE_MARK}2 a"]:
        CODEC.decode(junk)  # must not raise


def test_a_custom_marker_pair_is_still_exact_but_the_shipped_one_is_a_singleton():
    """The markers are configurable so the choice is testable, not so a caller can vary it."""
    alt = LayoutCodec(newline_mark="§", metaspace="¤")
    assert alt.decode(alt.encode("a\n  b\n\nc")) == "a\n  b\n\nc"
    with pytest.raises(CodecError):
        LayoutCodec(newline_mark="ab")
    with pytest.raises(CodecError):
        LayoutCodec(newline_mark="§", metaspace="§")


# ── PosMap ───────────────────────────────────────────────────────────────────────────────────────

def test_the_position_map_places_every_content_character_exactly():
    text = "theorem t : True := by\n  constructor\n\n  · rfl\n"
    codec, pm = CODEC.encode_with_map(text)
    assert "".join(codec[c:c + n] for _, c, n in pm.segments) == \
        "".join(text[s:s + n] for s, _, n in pm.segments)
    for src_start, codec_start, n in pm.segments:
        for k in range(n):
            assert pm.to_codec(src_start + k) == codec_start + k
            assert pm.to_source(codec_start + k) == src_start + k


def test_the_map_carries_a_span_through_the_codec_and_back():
    """The property S5's `align_spans` needs: slice the codec by the mapped offsets, get the span."""
    text = "theorem t : True := by\n  constructor\n  · exact trivial\n"
    codec, pm = CODEC.encode_with_map(text)
    for needle in ("constructor", "· exact trivial", "theorem t", "exact trivial\n",
                   "constructor\n  · exact trivial"):
        start = text.index(needle)
        end = start + len(needle)
        lo, hi = pm.to_codec(start), pm.to_codec(end)
        assert CODEC.decode(codec[lo:hi]) == needle, needle


def test_an_offset_inside_an_indent_maps_forward_to_the_content_it_precedes():
    text = "a\n    b"
    _, pm = CODEC.encode_with_map(text)
    b_at = text.index("b")
    for off in range(2, b_at):          # the four indent spaces
        assert pm.to_source(pm.to_codec(off)) == b_at
    assert pm.to_codec(1) == len(LEAD) + 1, \
        "the newline is the exclusive end of line 0, not the start of line 1"


def test_the_map_rejects_an_offset_outside_the_text():
    _, pm = CODEC.encode_with_map("abc")
    for bad in (-1, 4):
        with pytest.raises(CodecError):
            pm.to_codec(bad)


# ── real source ──────────────────────────────────────────────────────────────────────────────────

def _mini_sources(repo: Path) -> list[Path]:
    return sorted((repo / "tests" / "fixtures" / "corpus_mini" / "sources").glob("*.lean"))


def test_every_committed_mathlib_source_round_trips_byte_for_byte(repo, fixture_sha):
    """Seven real files, ~200 KB, no Lean needed — the hermetic half of the corpus claim.

    The other half is the `measure` tier's pass over all 8,169 files and all 182,250 statements and
    proofs. This one runs in the fast tier on every commit, which is where a regression gets caught.
    """
    files = _mini_sources(repo)
    assert len(files) == 7, "corpus_mini ships 7 source files"
    for p in files:
        fixture_sha(p)
        text = p.read_text(encoding="utf-8")
        assert CODEC.decode(CODEC.encode(text)) == text, p.name


def test_the_map_survives_real_source_at_every_content_offset(repo):
    for p in _mini_sources(repo):
        text = p.read_text(encoding="utf-8")
        codec, pm = CODEC.encode_with_map(text)
        for src_start, codec_start, n in pm.segments:
            assert codec[codec_start:codec_start + n] == text[src_start:src_start + n], p.name


def test_the_markers_are_absent_from_every_committed_source(repo):
    """The codec is exact only because these two characters cannot occur. Asserted, not assumed."""
    for p in _mini_sources(repo):
        text = p.read_text(encoding="utf-8")
        assert NEWLINE_MARK not in text and METASPACE not in text, p.name
        CODEC.check(text)


def test_the_codec_string_always_opens_with_the_lead_space(repo):
    """Worth 2.74% of the corpus's statement and proof tokens, and an exact invariance besides.

    Every statement and proof is a fragment starting at position 0. Without the lead, Metaspace
    hands BPE a bare `theorem` — a different symbol from the `▁theorem` the corpus trained — and
    each fragment pays the unmerged form of its first word (5.767% at 32k, measured on the pre-lead
    artifact). HF's `prepend_scheme="always"` does this conditionally and strips unconditionally,
    which loses a space on an indented fragment; doing it here is exact both ways, including for a
    text that starts with a space.

    The 408-file holdout could not have caught this: one file is one fragment, so the cost there is
    one token in ~2,600 and whole-file compression is 4.2326 either way.
    """
    for text, _ in CASES:
        codec = CODEC.encode(text)
        assert codec.startswith(LEAD)
        assert CODEC.decode(codec) == text
    assert CODEC.decode(CODEC.encode(" indented")) == " indented"
    assert CODEC.encode(" x") == LEAD + " x", "the lead is added, never merged into the text's own"


def test_a_sampled_indent_marker_cannot_allocate_the_machine_out_of_memory():
    """The defect that killed S17's pass@1 probe on node1, 2026-08-09.

    `decode`'s docstring promises it is total on garbage: at sampling time the model emits
    sequences that need not be well-formed, and `render_proof` must produce *something* the
    verifier rejects with a real Lean error rather than a Python traceback. The implementation kept
    the "does not raise" half and broke the "produces something" half — `" " * int(parts[i])` on a
    marker whose digits the model invented allocated that many bytes and died with a `MemoryError`
    on a 94 GB machine, taking the whole probe with it. Nothing catches `MemoryError`: `_score`
    handles `PointerError` only, so one bad candidate ended the run.

    The bound cannot change any real decode. The deepest leading indent over 400 sampled mathlib
    files is 51 spaces and a proof is at most `Ly = 384` tokens, against a 4096 clamp.
    """
    from scmd.tok.codec import MAX_INDENT, LayoutCodec

    c = LayoutCodec()
    # The shape the model actually emitted: a marker with far more digits than any real indent.
    # A marker is ` <mark><digits>` MID-STRING: `decode` strips one leading space as `LEAD`, so a
    # marker at position 0 is not one. This is the shape a sampled proof actually carries.
    for digits in ("999999999999", "1" + "0" * 30, str(MAX_INDENT + 1)):
        out = c.decode(f"a {NEWLINE_MARK}{digits} x")
        assert len(out) <= MAX_INDENT + 8, f"{digits!r} allocated {len(out)} chars"
        assert out.startswith("a\n") and out.endswith("x")
    # And it is still exact below the bound, so the clamp is invisible to every genuine round-trip.
    assert c.decode(f"a {NEWLINE_MARK}51 y") == "a\n" + " " * 51 + "y"
    assert c.decode(f"a {NEWLINE_MARK}0 z") == "a\nz"
