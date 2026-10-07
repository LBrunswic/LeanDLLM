"""`render_partial` — a partial denoising state, shown to Lean with `sorry` at every hole.

WHY THIS IS A SEPARATE FUNCTION AND NOT A FLAG
──────────────────────────────────────────────
`render_proof` deletes masked positions, and that is correct for what it renders: a finalised
sequence carrying a mask is a sampler failure, and spelling it out would charge the model a parse
error it did not earn. Rendering a mask as a HOLE is a different job with a different consumer, so
it is a different function — a call site cannot reach the hole behaviour by passing a keyword.

WHAT THE TESTS HERE ARE FOR
───────────────────────────
One of them is load-bearing and the rest are hygiene.
`test_the_partial_prefix_is_a_prefix_of_every_completion` is the foundation of the doom predicate:
the reverse process is absorbing, so every completion of a frame agrees with it on every resolved
position — and IF the render is prefix-compositional, every completion's source begins with
`render_partial(frame).prefix`. That is what makes a Lean error left of the first hole evidence
about all completions rather than about one rendering. It is asserted here over real proofs and
random masks because the alternative is believing it.
"""

from __future__ import annotations

import random

import pytest

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID
from scmd.tok.codec import CODEC
from scmd.tok.hf import LeanTokenizer
from scmd.tok.render import (
    HOLE_TEXT, EmptyFrame, MaskMismatch, PartialRender, render_partial, render_proof,
)

pytestmark = pytest.mark.cpu_int

V = 32768
NAMES = ["Nat.add_comm", "Nat.mul_comm", "Nat.succ_le_iff"]

#: Real proof shapes: term mode, a tactic block, a nested block with a focus dot, a blank line.
PROOFS = [
    "by\n  constructor\n  · exact trivial",
    "by\n  simp only [Nat.add_comm]\n  omega",
    "Nat.le_of_lt h",
    "by\n  induction n with\n  | zero => rfl\n  | succ k ih =>\n    rw [ih]\n    ring",
    "by\n  have h : 1 = 1 := rfl\n\n  exact h",
]


@pytest.fixture(scope="module")
def tok():
    return LeanTokenizer.from_artifact("ms32k")


def _frame(ids, masked):
    """A frame: `ids` with `masked` positions replaced by `<mask>`, plus the matching `mask_at`."""
    out = [MASK_ID if i in masked else t for i, t in enumerate(ids)]
    return out, [i in masked for i in range(len(ids))]


# ── the load-bearing one ─────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("text", PROOFS)
def test_the_partial_prefix_is_a_prefix_of_every_completion(tok, text):
    """THE claim the doom predicate rests on, over real proofs and 200 random masks each.

    A completion agrees with the frame on every resolved position, so the frame's own proof IS a
    completion of it. If the prefix is not a prefix of that, no soundness argument survives.
    """
    ids = tok.encode(text)
    full = render_proof(ids, NAMES, V, tokenizer=tok)
    rng = random.Random(0)
    for _ in range(200):
        k = rng.randint(1, max(1, len(ids) - 1))
        masked = set(rng.sample(range(len(ids)), k))
        frame, mask_at = _frame(ids, masked)
        try:
            r = render_partial(frame, NAMES, V, mask_at=mask_at, tokenizer=tok)
        except EmptyFrame:
            continue
        assert full.startswith(r.prefix), (
            f"prefix {r.prefix!r} is not a prefix of {full!r} (masked {sorted(masked)})")


@pytest.mark.parametrize("text", PROOFS)
def test_the_prefix_survives_ARBITRARY_completions_not_just_the_gold_one(tok, text):
    """The claim quantifies over EVERY completion, and the gold proof is only one of them.

    A model fills a hole with whatever it likes, so the test fills it with whatever it likes: random
    vocabulary ids, pointers, `<pad>` (a hole resolving to nothing at all) and `<eos>`. If any of
    those could change the text left of the hole, the prefix argument would be about one rendering
    rather than about the completion set, and every `doomed` label would be an assertion.
    """
    ids = tok.encode(text)
    rng = random.Random(1)
    fillers = [PAD_ID, EOS_ID, V + 0, V + 1] + [rng.randrange(256, V) for _ in range(12)]
    for _ in range(120):
        k = rng.randint(1, max(1, len(ids) - 1))
        masked = set(rng.sample(range(len(ids)), k))
        frame, mask_at = _frame(ids, masked)
        try:
            r = render_partial(frame, NAMES, V, mask_at=mask_at, tokenizer=tok)
        except EmptyFrame:
            continue
        completion = [rng.choice(fillers) if i in masked else t for i, t in enumerate(ids)]
        full = render_proof(completion, NAMES, V, tokenizer=tok)
        assert full.startswith(r.prefix), (
            f"prefix {r.prefix!r} is not a prefix of completion {full!r} (masked {sorted(masked)})")


@pytest.mark.parametrize("text", PROOFS)
def test_the_prefix_never_reaches_past_the_first_hole(tok, text):
    """`prefix_end <= first_hole_char` always: the injected separator lives between them."""
    ids = tok.encode(text)
    rng = random.Random(2)
    for _ in range(100):
        masked = set(rng.sample(range(len(ids)), rng.randint(1, max(1, len(ids) - 1))))
        frame, mask_at = _frame(ids, masked)
        try:
            r = render_partial(frame, NAMES, V, mask_at=mask_at, tokenizer=tok)
        except EmptyFrame:
            continue
        assert r.first_hole_char is not None
        assert 0 <= r.prefix_end <= r.first_hole_char


# ── agreement with `render_proof` ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("text", PROOFS)
def test_a_frame_with_no_holes_renders_exactly_as_render_proof_does(tok, text):
    """Zero masks is the seam between the two functions, and it must be byte-exact or the two
    renderings of the same proof are not comparable."""
    ids = tok.encode(text)
    r = render_partial(ids, NAMES, V, mask_at=[False] * len(ids), tokenizer=tok)
    assert r.source == render_proof(ids, NAMES, V, tokenizer=tok) == text
    assert r.holes == () and r.first_hole_char is None and r.prefix == text
    assert not r.trailing_hole


# ── holes ────────────────────────────────────────────────────────────────────────────────────────

def test_a_hole_renders_as_sorry_at_the_offset_it_reports(tok):
    ids = tok.encode("by\n  exact trivial")
    frame, mask_at = _frame(ids, {len(ids) - 1})
    r = render_partial(frame, NAMES, V, mask_at=mask_at, tokenizer=tok)
    assert len(r.holes) == 1
    a, b = r.holes[0]
    assert r.source[a:b] == HOLE_TEXT, f"{r.source[a:b]!r} at {a}:{b} in {r.source!r}"
    assert r.first_hole_char == a


def test_a_contiguous_masked_run_collapses_to_one_hole(tok):
    """One unknown SPAN, not one unknown token per position — and this is also what makes the
    verifier's `(decl, source)` memo bite."""
    ids = tok.encode("by\n  simp only [Nat.add_comm]\n  omega")
    n = len(ids)
    frame, mask_at = _frame(ids, {n - 4, n - 3, n - 2, n - 1})
    r = render_partial(frame, NAMES, V, mask_at=mask_at, tokenizer=tok)
    assert len(r.holes) == 1
    assert r.source.count(HOLE_TEXT) == 1
    assert r.hole_tokens == ((n - 4, n),)


def test_two_runs_separated_by_a_resolved_token_are_two_holes(tok):
    ids = tok.encode("by\n  constructor\n  · exact trivial")
    n = len(ids)
    frame, mask_at = _frame(ids, {n - 5, n - 3})
    r = render_partial(frame, NAMES, V, mask_at=mask_at, tokenizer=tok)
    assert len(r.holes) == 2
    assert r.source.count(HOLE_TEXT) == 2
    assert r.holes[0][1] <= r.holes[1][0]


def test_a_hole_does_not_fuse_with_the_word_beside_it(tok):
    """`exactsorry` is one identifier and would be an `unknown identifier` charged to the model."""
    ids = tok.encode("by\n  exact trivial")
    frame, mask_at = _frame(ids, {len(ids) - 1})
    r = render_partial(frame, NAMES, V, mask_at=mask_at, tokenizer=tok)
    assert "exact sorry" in r.source, r.source


def test_a_trailing_hole_is_reported_as_one(tok):
    ids = tok.encode("by\n  exact trivial")
    frame, mask_at = _frame(ids, {len(ids) - 1})
    assert render_partial(frame, NAMES, V, mask_at=mask_at, tokenizer=tok).trailing_hole


def test_a_pointer_still_resolves_beside_a_hole(tok):
    ids = list(tok.encode("by\n  exact")) + [V + 0]
    frame, mask_at = _frame(ids, {len(ids) - 2})
    r = render_partial(frame, NAMES, V, mask_at=mask_at, tokenizer=tok)
    assert "Nat.add_comm" in r.source and HOLE_TEXT in r.source


# ── the live region ──────────────────────────────────────────────────────────────────────────────

def test_a_masked_tail_is_a_hole_and_not_dropped(tok):
    """`scmd.eval.trace._live_len` drops a trailing mask because it reads a FINALISED sequence.
    Here the tail may still resolve to content, so it is a genuine hole."""
    ids = list(tok.encode("by\n  exact trivial")) + [MASK_ID] * 5
    mask_at = [False] * (len(ids) - 5) + [True] * 5
    r = render_partial(ids, NAMES, V, mask_at=mask_at, tokenizer=tok)
    assert len(r.holes) == 1 and r.trailing_hole


def test_trailing_resolved_pad_is_dropped_not_holed(tok):
    ids = list(tok.encode("by\n  exact trivial")) + [PAD_ID] * 5
    r = render_partial(ids, NAMES, V, mask_at=[False] * len(ids), tokenizer=tok)
    assert r.holes == () and r.source == "by\n  exact trivial"


def test_a_resolved_eos_kills_the_masks_after_it(tok):
    """A committed `<eos>` cannot be revised, so a mask past it can never reach the source. It is
    dead, not holed — and rendering it as a hole would invent a completion the process forbids."""
    body = list(tok.encode("by\n  exact trivial"))
    ids = body + [EOS_ID] + [MASK_ID] * 4
    mask_at = [False] * (len(body) + 1) + [True] * 4
    r = render_partial(ids, NAMES, V, mask_at=mask_at, tokenizer=tok)
    assert r.holes == () and r.first_hole_char is None


def test_a_masked_eos_position_is_still_a_hole(tok):
    """The cut is on the FRAME: an unresolved terminator has not terminated anything yet."""
    body = list(tok.encode("by\n  exact trivial"))
    ids = body + [MASK_ID] * 2
    mask_at = [False] * len(body) + [True, True]
    assert len(render_partial(ids, NAMES, V, mask_at=mask_at, tokenizer=tok).holes) == 1


# ── refusals ─────────────────────────────────────────────────────────────────────────────────────

def test_a_frame_with_no_resolved_content_is_refused(tok):
    """It renders to the same string for every target. Checking it 1M times measures nothing."""
    with pytest.raises(EmptyFrame):
        render_partial([MASK_ID] * 8, NAMES, V, mask_at=[True] * 8, tokenizer=tok)


def test_ids_and_mask_at_disagreeing_is_an_invariant_error(tok):
    ids = list(tok.encode("by\n  exact trivial"))
    with pytest.raises(MaskMismatch):
        render_partial(ids, NAMES, V, mask_at=[True] + [False] * (len(ids) - 1), tokenizer=tok)
    with pytest.raises(MaskMismatch):
        render_partial([MASK_ID] + ids, NAMES, V, mask_at=[False] * (len(ids) + 1), tokenizer=tok)


def test_a_mask_at_of_the_wrong_length_is_refused(tok):
    with pytest.raises(MaskMismatch):
        render_partial([1, 2, 3], NAMES, V, mask_at=[False, False], tokenizer=tok)


def test_a_second_hole_text_is_refused(tok):
    """Two campaigns that spelled their holes differently produce labels nobody can pool."""
    ids = list(tok.encode("by\n  exact trivial"))
    with pytest.raises(ValueError, match="One hole convention"):
        render_partial(ids, NAMES, V, mask_at=[False] * len(ids), tokenizer=tok, hole_text="?_")


# ── the codec map this rests on ──────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("text", PROOFS)
def test_decode_with_map_agrees_with_decode(text):
    """Two copies of a rule are two rules: `decode_with_map` must not drift from `decode`."""
    codec = CODEC.encode(text)
    out, pos = CODEC.decode_with_map(codec)
    assert out == CODEC.decode(codec) == text
    for src_at, codec_at, length in pos.segments:
        assert out[src_at:src_at + length] == codec[codec_at:codec_at + length]


# ── the completion-safe boundary (amendment 2) ───────────────────────────────────────────────────

def test_the_prefix_never_ends_inside_an_identifier(tok):
    """A hole starts where the model's text stops, and that is NOT a token boundary. `Finsupp` is a
    prefix of `Finsupp.single` and a DIFFERENT identifier, which is how family C scored a 2.5%
    false-positive rate on gold frames before this existed."""
    from scmd.tok.render import completion_safe_end
    assert completion_safe_end("by\n  rw [Finsupp", 16) == 8      # back to just after `rw `
    assert completion_safe_end("by\n  exact ", 11) == 11          # already on whitespace
    assert completion_safe_end("", 0) == 0
    assert completion_safe_end("abc", 3) == 0                     # nothing safe at all


@pytest.mark.parametrize("text", PROOFS)
def test_the_safe_prefix_ends_on_whitespace_or_is_empty(tok, text):
    ids = tok.encode(text)
    rng = random.Random(3)
    for _ in range(80):
        masked = set(rng.sample(range(len(ids)), rng.randint(1, max(1, len(ids) - 1))))
        frame, mask_at = _frame(ids, masked)
        try:
            r = render_partial(frame, NAMES, V, mask_at=mask_at, tokenizer=tok)
        except EmptyFrame:
            continue
        assert not r.prefix or r.prefix[-1].isspace(), f"{r.prefix!r} ends mid-token"
