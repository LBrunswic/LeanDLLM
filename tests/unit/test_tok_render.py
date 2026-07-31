"""`render_proof` — the inverse of §5.3's output space, and what it must refuse.

The temptation in a renderer is to be forgiving, because a forgiving renderer never crashes an eval
run. That is exactly wrong here: a pointer to a slot BASE does not have means the pad mask or the
slot shuffle has already broken, and rendering it as nothing turns an infrastructure failure into a
pass@k row that reads as a wrong proof. So the split is by CAUSE — anything the model can do wrong
renders and is judged by Lean; anything only the harness can do wrong raises.
"""

from __future__ import annotations

import pytest

from scmd.common.schemas import EOS_ID, K_MAX, MASK_ID, PAD_ID
from scmd.tok.codec import METASPACE
from scmd.tok.hf import LeanTokenizer
from scmd.tok.pure import PureTokenizer
from scmd.tok.render import PointerError, is_pointer, pointer_id, render_proof, split_at_eos

pytestmark = pytest.mark.cpu_int

V = 32768
NAMES = ["Nat.add_comm", "Nat.mul_comm", "Nat.succ_le_iff"]


@pytest.fixture(scope="module")
def tok():
    return LeanTokenizer.from_artifact("ms32k")


def _ids(tok, text):
    """A whole proof, as `encode` would produce it — lead space and all."""
    return tok.encode(text)


def _mid(tok, codec_fragment):
    """A run of tokens for text sitting MID-sequence, so no `LayoutCodec.LEAD`.

    The distinction is the reason this helper exists: `encode` prepends the lead because it is
    encoding a whole text, and splicing that in after a pointer would insert a space that the
    proof does not contain.
    """
    return tok.encode_codec(codec_fragment)


def test_a_proof_with_no_pointers_renders_as_itself(tok):
    text = "by\n  constructor\n  · exact trivial"
    assert render_proof(_ids(tok, text), NAMES, V, tokenizer=tok) == text


def test_a_pointer_renders_as_the_premise_occupying_that_slot(tok):
    """`base_names[k]` verbatim — no space of its own, because one slot serves every occurrence."""
    head = _ids(tok, "by\n  exact")
    ids = head + [tok.token_to_id(METASPACE), pointer_id(0, V)]
    assert render_proof(ids, NAMES, V, tokenizer=tok) == "by\n  exact Nat.add_comm"


def test_a_word_initial_pointer_keeps_its_space(tok):
    """The convention S6's label builder inherits: `[▁, V+k]`, not a name that carries its own space.

    Pinned here rather than at S6 because both stages would otherwise decide it, and a premise
    inside `simp only [a, b]` is not at a pre-token boundary at all — so a name that carried a
    leading space would be right in one position and wrong in the other.
    """
    space = tok.token_to_id(METASPACE)
    assert space is not None, "`▁` must be a token; it is in the initial alphabet"
    with_space = render_proof(_ids(tok, "by\n  exact") + [space, pointer_id(1, V)],
                              NAMES, V, tokenizer=tok)
    glued = render_proof(_ids(tok, "by\n  exact") + [pointer_id(1, V)], NAMES, V, tokenizer=tok)
    assert with_space == "by\n  exact Nat.mul_comm"
    assert glued == "by\n  exactNat.mul_comm", "the space belongs to the stream, not to the name"


def test_several_pointers_and_the_layout_between_them_survive_together(tok):
    """Decoded as ONE codec string, not piecewise — piecewise would space-pad every boundary."""
    space = tok.token_to_id(METASPACE)
    from scmd.tok.codec import NEWLINE_MARK
    ids = (_ids(tok, "by\n  simp only [") + [pointer_id(0, V)] + _mid(tok, ",") + [space]
           + [pointer_id(1, V)] + _mid(tok, f"] {NEWLINE_MARK}2 done"))
    got = render_proof(ids, NAMES, V, tokenizer=tok)
    assert got == "by\n  simp only [Nat.add_comm, Nat.mul_comm]\n  done", got


def test_eos_cuts_and_everything_after_it_is_gone(tok):
    ids = _ids(tok, "by rfl") + [EOS_ID] + _ids(tok, " and more")
    assert render_proof(ids, NAMES, V, tokenizer=tok) == "by rfl"
    assert split_at_eos([1, 2, EOS_ID, 3]) == [1, 2]
    assert split_at_eos([1, 2, 3]) == [1, 2, 3], "no <eos> means the length budget ran out"


def test_pad_and_mask_are_dropped_wherever_they_appear_not_only_at_the_tail(tok):
    """R10: the confidence sampler can finalise a `<pad>` mid-sequence. A literal one is a parse
    error charged to the model rather than to the sampler."""
    body = _ids(tok, "by rfl")
    ids = [PAD_ID] + body[:1] + [MASK_ID] + body[1:] + [PAD_ID, PAD_ID]
    assert render_proof(ids, NAMES, V, tokenizer=tok) == "by rfl"


def test_a_pointer_past_the_end_of_base_raises_rather_than_rendering_empty(tok):
    """An empty render produces `exact ` — broken Lean scored as a wrong proof. It is not one."""
    with pytest.raises(PointerError, match="slot"):
        render_proof([pointer_id(len(NAMES), V)], NAMES, V, tokenizer=tok)
    with pytest.raises(PointerError, match="slot"):
        render_proof([V + K_MAX], NAMES, V, tokenizer=tok)
    with pytest.raises(PointerError):
        pointer_id(K_MAX, V)
    with pytest.raises(PointerError):
        pointer_id(-1, V)


def test_the_pointer_boundary_is_where_the_vocabulary_ends():
    assert pointer_id(0, V) == V and pointer_id(63, V) == V + 63
    assert not is_pointer(V - 1, V) and is_pointer(V, V)


def test_the_pure_decoder_renders_identically(tok):
    """node1 does this one, so it is the path that has to be right there."""
    pure = PureTokenizer.from_artifact("ms32k")
    space = tok.token_to_id(METASPACE)
    ids = _ids(tok, "by\n  exact") + [space, pointer_id(2, V)]
    assert render_proof(ids, NAMES, V, tokenizer=pure) == \
        render_proof(ids, NAMES, V, tokenizer=tok) == "by\n  exact Nat.succ_le_iff"


def test_a_malformed_layout_marker_renders_as_text_for_lean_to_reject(tok):
    """The other side of the split: the model CAN emit this, so Lean judges it, not Python."""
    from scmd.tok.codec import NEWLINE_MARK
    ids = tok.encode_codec(f"by {NEWLINE_MARK}x rfl")
    assert isinstance(render_proof(ids, NAMES, V, tokenizer=tok), str)


def test_a_proof_the_tokenizer_itself_produced_renders_back_to_itself(tok, repo):
    """The end-to-end shape, on real proofs: `render_proof(encode(p), …) == p`.

    Covers the lead: `encode` opens the stream with a `▁`-prefixed first token and `decode` strips
    exactly one leading space, so a stream that starts with an ordinary token and one that starts
    with a pointer both come out right.
    """
    import json
    n = 0
    with (repo / "tests" / "fixtures" / "corpus_mini" / "decls.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            p = json.loads(line).get("proof_source")
            if not p:
                continue
            n += 1
            assert render_proof(tok.encode(p), NAMES, V, tokenizer=tok) == p, p[:80]
    assert n >= 25, "corpus_mini should carry enough proofs for this to mean something"


def test_a_stream_that_opens_with_a_pointer_keeps_no_phantom_space(tok):
    """No lead to strip, so none may be invented."""
    assert render_proof([pointer_id(0, V)] + _mid(tok, " h"), NAMES, V, tokenizer=tok) == \
        "Nat.add_comm h"
