"""M3's tensor primitives: attention that RESPECTS PADDING, and pooling that does not average noise.

WHY THIS FILE EXISTS SEPARATELY FROM `encoder.py`
─────────────────────────────────────────────────
The inherited skeleton (`/home/maxbrain/LeanAI/research/scmd/model.py`, quoted in
`plan/P4-model/grounding.md` as "a source of defects, not a source of truth") had exactly one
attention class, and it accepted a `kpm` argument that **every call site passed as `None`**. That is
GAP-M3-001, and it is invisible in a forward pass: the shapes are right, the loss goes down, and the
model has been trained to pool 56 slots of `<pad>` into every pointer key at `K = 8`.

So padding is not an optional argument here. `MultiHeadAttention.forward` takes
`key_padding_mask` as a **required keyword** with no default, `masked_mean` takes its mask the same
way, and the one place a mask is genuinely absent — the decoder's self-attention over the proof
block, where every position is a slot the model must predict, `<pad>` included — passes `None`
explicitly with the reason written at the call site. A missing mask must be a decision someone
typed, not a default someone inherited.

THE THREE THINGS THAT ARE EASY TO GET WRONG HERE, EACH WITH ITS TEST
────────────────────────────────────────────────────────────────────
1. **A fully-masked attention row is `NaN`, not zero.** `softmax` over a row of `-inf` is `0/0`. A
   padded `BASE` slot has `premise_len = 0`, so *every* key in its own self-attention is masked and
   every one of its `Lp` rows is dead. The `NaN` then survives `mask * x` (because `0 * NaN = NaN`)
   and reaches the pointer logits of the slots that ARE real, through nothing but a reduction. The
   fix is structural: a dead row is given a full mask so the softmax is finite, and its output is
   then zeroed explicitly. `test_a_fully_padded_slot_does_not_poison_the_batch_with_nan`.
2. **`torch`'s boolean `attn_mask` is "may attend", not "is padding".** The two conventions differ by
   a `~`, and inverting it produces a model that attends to nothing but padding — which trains, and
   badly. Every mask in this module is `True == real`, stated in the type comment of every argument
   and asserted in `test_the_mask_convention_is_true_means_real`.
3. **A masked mean needs the COUNT, and the count can be zero.** `sum / count` at `count = 0` is
   `NaN` again. `masked_mean` returns exactly `0` there, which is what fix 2 asks for ("empty slots
   pooled to zero"), and the pointer head then adds the other half of that fix — `-inf` in the
   pointer logits, so a zero-pooled slot cannot win by accident.

WHY PRE-NORM, AND WHY THERE IS A FINAL NORM ON THE ENCODER
──────────────────────────────────────────────────────────
The skeleton is pre-norm (`x + att(norm(x))`) and this keeps that. Pre-norm without a final norm
leaves the residual stream unnormalised at the stack's output, which for the DECODER is fine (the
head reads `nf(x)`, and the skeleton has that) but for the ENCODER is not: the pooled premise vector
is the pointer head's key, and its scale would then be a function of `n_enc` rather than of the head.
`encoder.py` therefore applies a final `LayerNorm` before pooling and before assembling the
cross-attention memory. It is 2·d parameters and it is disclosed as a deviation from the skeleton
in `reports/` rather than folded in silently — see `scmd.model.scmd.ScmdConfig.enc_final_norm`.
"""

from __future__ import annotations

from typing import Final

import torch
import torch.nn.functional as F
from torch import Tensor, nn

#: Every mask in M3 is `True == real token / real slot`, never `True == padding`. Stated as a
#: constant so a test can assert the convention rather than a reader having to trust a docstring:
#: `torch`'s SDPA uses the same convention for boolean `attn_mask`, and the two agreeing is the only
#: reason no `~` appears between here and the kernel.
MASK_TRUE_MEANS_REAL: Final[bool] = True


def lengths_to_mask(lengths: Tensor, size: int) -> Tensor:
    """`(..., )` int lengths -> `(..., size)` bool, `True` for `i < length`.

    Used for the per-premise token mask, whose lengths arrive as `premise_len` from
    `scmd.data.dataset.collate`. Kept as a function rather than recomputed inline because the mask
    and the count must agree exactly — `collate` ships `premise_len` *beside* `premise_mask` for
    that reason, and a second derivation is a second thing that can disagree.
    """
    if size < 0:
        raise ValueError(f"size must be non-negative, got {size}")
    ar = torch.arange(size, device=lengths.device).expand(*lengths.shape, size)
    return ar < lengths.unsqueeze(-1)


def masked_mean(x: Tensor, mask: Tensor, *, dim: int) -> Tensor:
    """Mean of `x` over `dim`, counting only positions where `mask` is `True`. Empty -> exactly 0.

    THIS IS FIX 2. The skeleton pooled with `xp.mean(1)` over all `Lp` positions of all `K_MAX`
    slots, including the `<pad>` ones. At `K = 8` that is 56 of 64 slots — 87% of the pointer keys —
    made of the padding embedding, competing for probability mass against 8 real premises.

    Returning `0` (not `NaN`, not the unmasked mean) for an empty group is the half of the fix that
    lives here; the other half is `-inf` in the pointer logits, in `scmd.model.heads`. Both are
    needed: a zero vector is a perfectly good pointer key, and a bilinear form can score it high.
    """
    if mask.dtype != torch.bool:
        raise TypeError(f"mask must be bool ({MASK_TRUE_MEANS_REAL} == real), got {mask.dtype}")
    m = mask.unsqueeze(-1).to(x.dtype)
    total = (x * m).sum(dim=dim)
    count = m.sum(dim=dim)
    # `clamp(min=1)` guards the division and `torch.where` discards its result where the count was
    # zero. Doing it in this order matters: `total / count` at `count == 0` is `NaN`, and
    # `torch.where` does NOT stop a `NaN` in the discarded branch from producing `NaN` gradients.
    return torch.where(count > 0, total / count.clamp(min=1.0), torch.zeros_like(total))


def _sdpa_mask(key_padding_mask: Tensor | None, *, causal: bool, q_len: int, k_len: int,
               device: torch.device) -> tuple[Tensor | None, Tensor | None]:
    """Build SDPA's `attn_mask` and the per-row "this row had at least one real key" flag.

    Returns `(attn_mask, alive)`. `alive` is `None` when no row can be dead — the caller then skips
    the output zeroing entirely, which keeps the common path free of an extra multiply.

    A dead row (no real key at all) is handed a mask that permits everything. Its attention output is
    then meaningless but FINITE, and the caller zeroes it. The alternative — leaving the row fully
    masked — yields `NaN`, and a `NaN` in a tensor that is later multiplied by zero stays `NaN`.
    """
    m: Tensor | None = None
    alive: Tensor | None = None
    if key_padding_mask is not None:
        if key_padding_mask.dtype != torch.bool:
            raise TypeError(
                f"key_padding_mask must be bool with True == real key, got "
                f"{key_padding_mask.dtype}. The inverted convention trains a model that attends to "
                "padding only, and it trains without complaint."
            )
        if key_padding_mask.shape[-1] != k_len:
            raise ValueError(
                f"key_padding_mask covers {key_padding_mask.shape[-1]} keys, attention has {k_len}"
            )
        alive = key_padding_mask.any(dim=-1)                       # (B,)
        m = key_padding_mask[:, None, None, :] | ~alive[:, None, None, None]
    if causal:
        tri = torch.ones(q_len, k_len, dtype=torch.bool, device=device).tril(
            diagonal=k_len - q_len)
        m = tri[None, None] if m is None else (m & tri[None, None])
    return m, alive


class MultiHeadAttention(nn.Module):
    """Bias-free MHA over `scaled_dot_product_attention`, with padding as a required argument.

    `cross=True` reads keys and values from `mem` instead of from `x` — the decoder's route to the
    encoded TARGET and `BASE`. `causal=True` is the AR arm's *only* structural difference from the
    diffusion arm (`plan/P4-model/caveats.md` §5), which is what makes
    `assert scmd.n_params() == ar.n_params()` a real check rather than a hopeful one: a mask is not
    a parameter.
    """

    def __init__(self, d: int, h: int, *, cross: bool = False, causal: bool = False) -> None:
        super().__init__()
        if d % h:
            raise ValueError(f"d ({d}) must be divisible by h ({h})")
        self.h, self.cross, self.causal = h, cross, causal
        self.q = nn.Linear(d, d, bias=False)
        self.kv = nn.Linear(d, 2 * d, bias=False)
        self.o = nn.Linear(d, d, bias=False)

    def forward(self, x: Tensor, *, mem: Tensor | None = None,
                key_padding_mask: Tensor | None) -> Tensor:
        """`x` is `(B, T, C)`; `key_padding_mask` is `(B, S)` bool, `True == real key`.

        `key_padding_mask` has NO DEFAULT. That is GAP-M3-001's fix at the level where the defect
        actually was: the skeleton's signature said `kpm=None` and every one of its four call sites
        took the default. A caller that genuinely has no padding — the decoder over the proof block,
        where `<pad>` is a token to be PREDICTED and not a position to be hidden — passes `None` and
        says so.
        """
        if self.cross and mem is None:
            raise ValueError("cross-attention needs `mem`")
        src = mem if self.cross else x
        b, t, c = x.shape
        s = src.shape[1]
        m, alive = _sdpa_mask(key_padding_mask, causal=self.causal, q_len=t, k_len=s,
                              device=x.device)
        q = self.q(x).view(b, t, self.h, c // self.h).transpose(1, 2)
        k, v = self.kv(src).split(c, dim=2)
        k = k.view(b, s, self.h, c // self.h).transpose(1, 2)
        v = v.view(b, s, self.h, c // self.h).transpose(1, 2)
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=m)
        y = self.o(y.transpose(1, 2).reshape(b, t, c))
        if alive is not None:
            # Rows with no real key at all were given a permissive mask above so the softmax stayed
            # finite; their output is discarded here. This is what keeps a padded BASE slot — whose
            # every row is dead — from putting NaN into a batch that other slots share.
            y = y * alive.view(b, 1, 1).to(y.dtype)
        return y


class FeedForward(nn.Module):
    """The 4x GELU MLP, bias-free, as in the skeleton. Kept as a class so `param_breakdown` can
    attribute its two-thirds of the parameter count to a name a reader recognises."""

    def __init__(self, d: int, mult: int = 4) -> None:
        super().__init__()
        self.f1 = nn.Linear(d, mult * d, bias=False)
        self.f2 = nn.Linear(mult * d, d, bias=False)

    def forward(self, x: Tensor) -> Tensor:
        return self.f2(F.gelu(self.f1(x)))


class EncoderLayer(nn.Module):
    """Pre-norm self-attention + MLP. One stack encodes the TARGET and every `BASE` slot.

    The stack is applied to each premise INDEPENDENTLY (`encoder.py` folds `K` into the batch), which
    is the mechanism behind §5.1's permutation invariance: there is no operation in this layer that
    can see another slot, so there is nothing for slot order to change. `zaheer2017deepsets` is the
    general statement; here it is simply the shape.
    """

    def __init__(self, d: int, h: int) -> None:
        super().__init__()
        self.n1, self.n2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.att = MultiHeadAttention(d, h)
        self.ff = FeedForward(d)

    def forward(self, x: Tensor, *, key_padding_mask: Tensor | None) -> Tensor:
        x = x + self.att(self.n1(x), key_padding_mask=key_padding_mask)
        return x + self.ff(self.n2(x))


class DecoderLayer(nn.Module):
    """Pre-norm self-attention, cross-attention into `[TARGET ; BASE]`, MLP.

    `causal` is threaded to the SELF-attention only. Cross-attention is never causal: the encoded
    premise set has no order, and imposing one on it would be a position prior over `BASE` — exactly
    what §7.1's mandatory slot shuffle exists to prevent.
    """

    def __init__(self, d: int, h: int, *, causal: bool = False) -> None:
        super().__init__()
        self.n1, self.n2, self.n3 = nn.LayerNorm(d), nn.LayerNorm(d), nn.LayerNorm(d)
        self.self_att = MultiHeadAttention(d, h, causal=causal)
        self.cross_att = MultiHeadAttention(d, h, cross=True)
        self.ff = FeedForward(d)

    def forward(self, x: Tensor, *, mem: Tensor, mem_mask: Tensor) -> Tensor:
        # No key-padding mask on the SELF-attention, deliberately: every one of the `Ly` proof
        # positions is a position the model must produce a token for, and `<pad>` past the proof's
        # end is one of the tokens it must produce (§6; R10 is about not letting the sampler finalise
        # those early, which is `scmd.model.sample`'s problem, not this layer's).
        x = x + self.self_att(self.n1(x), key_padding_mask=None)
        # GAP-M3-001 lives HERE as much as in the pooling: without `mem_mask` the decoder cross-
        # attends to `K_MAX - K` slots of pure padding, so `K ~ U{8, 16, 32, 64}` is not a curriculum
        # over BASE sizes but a curriculum over how much padding to ignore.
        x = x + self.cross_att(self.n2(x), mem=mem, key_padding_mask=mem_mask)
        return x + self.ff(self.n3(x))
