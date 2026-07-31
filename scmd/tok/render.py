"""`render_proof` — sampled ids to Lean source, pointers resolved. §5.3's output space, inverted.

THE OUTPUT SPACE
────────────────
The model's softmax is over `[vocab ; K pointer slots]`, dimension `V + K_MAX` (§5.3). An id below
`V` is an ordinary token. An id at `V + k` is a *pointer* to BASE slot `k`, and it renders as the
premise NAME occupying that slot. There is no `<ptr:k>` token in any vocabulary — that is asserted
in `scmd.tok.artifacts.check_vocab_layout` — because two routes to the same premise would let the
vocabulary head and the pointer head split probability mass over one answer.

WHAT THIS REFUSES, AND WHY REFUSING IS THE SAFE DIRECTION
─────────────────────────────────────────────────────────
A pointer to a slot BASE does not have is a bug in the sampler, in the pad-mask, or in the slot
shuffle — never a proof. §5.3's pad slots are `-inf` in the pointer logits precisely so this cannot
happen, so if it happens the invariant has already broken. Rendering it as an empty string would
produce `exact ` — syntactically broken Lean, which the verifier rejects with a parse error, and
the pass@k number would then quietly carry a masked infrastructure failure as a wrong proof.

So out-of-range pointers RAISE. Everything a model can legitimately do wrong — an unknown token, a
malformed layout marker, an unterminated line — renders as text and is judged by Lean.

`<eos>` cuts. `<pad>` is dropped wherever it appears rather than only at the tail: §6's confidence
sampler can finalise a `<pad>` mid-sequence (R10), and a `<pad>` rendered as its literal spelling
would be a parse error attributed to the model rather than to the sampler.

THE CONVENTION S6's LABEL BUILDER MUST HONOUR
─────────────────────────────────────────────
`base_names[k]` is the **bare** premise name, inserted verbatim, and it carries no leading space.
It has to be position-independent, because one slot serves every occurrence of that premise in the
proof and the occurrences do not agree on their left context: `exact Nat.add_comm` has a space
before the name, `simp only [Nat.add_comm, h]` has `[`, and under Metaspace the second is not even
a pre-token boundary.

So the space, where there is one, belongs to the token stream and not to the pointer: a word-initial
premise is labelled as the two ids `[▁, V+k]`. `▁` is a token — it is in the initial alphabet — so
this costs one id per word-initial premise occurrence and buys a `base_names` that means the same
thing everywhere. `test_a_word_initial_pointer_keeps_its_space` pins it here so S6 inherits a
decision rather than making a second one.
"""

from __future__ import annotations

from typing import Iterable, Protocol, Sequence

from scmd.common.schemas import EOS_ID, K_MAX, MASK_ID, PAD_ID, SPECIAL_TOKENS
from scmd.tok.codec import CODEC, LayoutCodec


class PointerError(ValueError):
    """A pointer id names a BASE slot that does not exist. Never a model error — an invariant one."""


class _Decoder(Protocol):
    def decode_codec(self, ids: Sequence[int]) -> str: ...


#: Ids that never render as text. `<mask>` is here because a sampler that finalises without
#: resolving every mask has failed, and a literal `<mask>` in the source would be a parse error
#: charged to the model.
DROPPED: frozenset[int] = frozenset({PAD_ID, MASK_ID})


def split_at_eos(ids: Sequence[int]) -> list[int]:
    """Everything before the first `<eos>`. No `<eos>` means the whole sequence — length ran out."""
    out = list(ids)
    if EOS_ID in out:
        out = out[:out.index(EOS_ID)]
    return out


def render_proof(ids: Sequence[int], base_names: Sequence[str], vocab_size: int, *,
                 tokenizer: _Decoder, codec: LayoutCodec = CODEC, k_max: int = K_MAX) -> str:
    """Ids -> Lean source. `base_names[k]` is the premise in BASE slot `k`.

    Pointer ids are resolved to names FIRST, then the whole thing is decoded as one codec string —
    not decoded piecewise and concatenated. Piecewise decoding would put a space either side of
    every pointer and destroy indentation around it, which is the same class of mistake as
    GAP-TOK-001 and would show up only as proofs that fail to compile.
    """
    kept = [i for i in split_at_eos(ids) if i not in DROPPED]
    chunks: list[str] = []
    run: list[int] = []
    for i in kept:
        if i < vocab_size:
            run.append(i)
            continue
        k = i - vocab_size
        if k >= k_max or k >= len(base_names):
            raise PointerError(
                f"id {i} points at BASE slot {k}, but this example has {len(base_names)} premise(s) "
                f"and K_MAX is {k_max}. §5.3 sets pad-slot pointer logits to -inf, so a pointer "
                "here means the mask or the slot shuffle is wrong — not that the proof is.")
        if run:
            chunks.append(tokenizer.decode_codec(run))
            run = []
        chunks.append(base_names[k])
    if run:
        chunks.append(tokenizer.decode_codec(run))
    return codec.decode("".join(chunks))


def pointer_id(slot: int, vocab_size: int, *, k_max: int = K_MAX) -> int:
    """`V + k`. One function, so no call site writes the offset by hand."""
    if not 0 <= slot < k_max:
        raise PointerError(f"BASE slot {slot} outside [0, {k_max})")
    return vocab_size + slot


def is_pointer(token_id: int, vocab_size: int) -> bool:
    return token_id >= vocab_size


def unresolved_specials(ids: Iterable[int]) -> list[str]:
    """The specials a finalised sequence still carries — a diagnostic for R10, not a gate."""
    seen = [i for i in ids if 0 <= i < len(SPECIAL_TOKENS)]
    return [SPECIAL_TOKENS[i] for i in seen]
