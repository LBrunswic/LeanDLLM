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

WHY THE CROSS-ATTENTION HAS A SECOND KERNEL PATH AND THE ENCODER DOES NOT
─────────────────────────────────────────────────────────────────────────
There is exactly ONE `scaled_dot_product_attention` call in this module and BOTH the encoder's
self-attention and the decoder's cross-attention reach it. They do not cost the same thing, and the
GPU knowledge base measured which is which (`references/gpu/notes/attention.md` §1, pilot geometry,
micro-32, compiled, node1 **[m]**):

    reference — dense boolean mask                286.95 ms   1.000
    encoder self-attention mask removed           297.74 ms   0.964x   — NO GAIN
    cross-attention mask removed                  221.75 ms   1.294x

The encoder mask is free because `encoder.py` already folded `K` into the batch: after the
`(B·K, Lp)` reshape the encoder's self-attention is `B·K` independent `Lp x Lp` problems and the
slot boundary has become a *batch* boundary, so there is no block-diagonal left to skip. The
cross-attention is `Ly = 384` queries against `Lt + K·Lp = 5,248` keys carrying a per-key padding
mask, and the reshape does not touch it and cannot. A materialised boolean `attn_mask` is also
precisely what disqualifies the flash backend — verified live on node1 rather than inferred:
`sdpa_kernel(FLASH_ATTENTION)` at this call site raises *"No available kernel. Aborting
execution."* So the mask costs twice, once as a mask and once as the kernel it forces, and the
second cost is the larger one.

**The win is kernel quality, not sparsity, and the measurement says so.** The `BlockMask` built
here has a measured sparsity of **0.0000** at the real geometry: with 20-60 real tokens in each
80-position slot, no 128-wide key block is ever entirely empty, so every block is computed. That
is not a defect and it is not in tension with the 1.252x — it is why `BLOCK_SIZE` 128 and 64 land
0.41% apart, and it is the reason not to "fix" it by narrowing the block.

`block_mask=` is the second path. When a `BlockMask` is supplied, `MultiHeadAttention.forward`
dispatches to `torch.nn.attention.flex_attention.flex_attention` instead, which recovers **1.252x
of the 1.292x available** (`attention.md` §3) — 88.9% of the prize. It is accepted on the CROSS
path only; passing it to a self-attention is a hard error rather than a no-op, because "the encoder
got the fast kernel too" is a change that costs 3.6% and reads as a speedup in a diff.

Three properties are preserved rather than assumed, and each is a test:

  * **The dense path is untouched.** `block_mask=None` runs the same `_sdpa_mask` and the same
    `F.scaled_dot_product_attention` it always did, bit for bit.
  * **Both paths compute the same function.** The `BlockMask` is built from the SAME
    `mem_mask | ~alive` that `_sdpa_mask` builds, so a dead row is permissive in both and is zeroed
    afterwards in both. `[S9.thresholds].impl_equiv_rel_err_max = 1e-5` is the pre-registered bar
    and `impl_equiv_dtype = "fp32"` is half of it: measured at the real cross-attention shape on
    node1, flex against dense is **1.276e-06 in fp32** and **4.213e-05 in bf16** **[m]**. The bf16
    figure is reduction-order noise over a 5,120-term sum, not a different function — `[S9]` has a
    separate instrument for the bf16 question (`bf16_argmax_agree`) — and reading the fp32 bar
    against a bf16 comparison would refuse a correct implementation by 4x.
  * **A missing `flex_attention` is an ERROR, never a fall-back.** `FlexAttentionUnavailable`
    names the torch version. A silent dense path under a config that asked for flex is the
    "no error, no speedup, and a numerics change you then have to rule out" failure
    `references/gpu/notes/optimizations.md` §3 describes for a different row.

**FlexAttention is only fast under `torch.compile`.** Uncompiled it falls back to an unfused
implementation that materialises the full score matrix — torch warns about this itself — which is
the exact cost being removed. `optimizations.md` §4b: "adopt the two together, not separately …
there is no measurement of flex without compile", and `scmd.train.run.RunSpec.check` refuses the
pairing that has never been measured.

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

from typing import Any, Final

import torch
import torch.nn.functional as F
from torch import Tensor, nn

#: Every mask in M3 is `True == real token / real slot`, never `True == padding`. Stated as a
#: constant so a test can assert the convention rather than a reader having to trust a docstring:
#: `torch`'s SDPA uses the same convention for boolean `attn_mask`, and the two agreeing is the only
#: reason no `~` appears between here and the kernel.
MASK_TRUE_MEANS_REAL: Final[bool] = True

#: The KV-axis block the cross-attention `BlockMask` is built at. 128 and 64 were both measured and
#: differ by **0.41%** — inside run-to-run noise (`references/gpu/notes/attention.md` §3: 229.09 ms
#: against 230.03 ms at the pilot geometry, micro-32, compiled, node1 **[m]**). 128 is taken because
#: it is FlexAttention's own default for `BLOCK_M`/`BLOCK_N`, which means the shipped path needs no
#: `kernel_options` at all; anything below 128 does, and getting that wrong is an Inductor lowering
#: refusal rather than a slow kernel (smoke-caught 2026-08-03, `tools/measure/arch_bench.py`).
#:
#: The block size does NOT need to divide `Lp = 80`, and NOTHING is being skipped anyway. Measured
#: sparsity of this mask at the real geometry is **0.0000** — 20-60 real tokens per 80-position slot
#: means no 128-wide key block is ever entirely empty — so FlexAttention computes every block and
#: still wins 1.252x. The gain is kernel quality (a fused kernel where a materialised `attn_mask`
#: forced the mem-efficient one), not block skipping. Narrowing `BLOCK_SIZE` to chase sparsity that
#: is not there is therefore the wrong move, and the 0.41% between 128 and 64 is what that looks
#: like from the outside. The earlier prediction that a non-dividing block would recover only
#: "16.01x of the 64.65x ideal" was arithmetic about the ENCODER's slot block-diagonal, and
#: `attention.md` §3 records it as refuted.
CROSS_ATTN_BLOCK_SIZE: Final[int] = 128


class FlexAttentionUnavailable(RuntimeError):
    """Raised when a `BlockMask` path is asked for and this torch cannot provide one.

    Never caught into a dense fall-back. A config that asked for FlexAttention and silently got the
    dense kernel is a run that is 1.25x slower than its own record says, and nothing downstream can
    tell — which is the same failure shape `references/gpu/notes/optimizations.md` §3 refuses for
    FP8 on Ada ("no error, no speedup, and a numerics change you then have to rule out").
    """


def flex_attention_ops() -> tuple[Any, Any]:
    """`(create_block_mask, flex_attention)`, or `FlexAttentionUnavailable` naming the torch.

    Imported lazily and never at module scope: `scmd.model` must keep importing on the bare
    interpreter, and `torch.nn.attention.flex_attention` did not exist before torch 2.5.
    """
    try:
        from torch.nn.attention.flex_attention import create_block_mask, flex_attention
    except ImportError as exc:                                          # pragma: no cover - old torch
        raise FlexAttentionUnavailable(
            f"torch {torch.__version__} has no torch.nn.attention.flex_attention ({exc}). The "
            "cross-attention BlockMask path needs it; turn `perf.flex_cross_attention` off rather "
            "than letting the run take the dense kernel while its record says otherwise."
        ) from exc
    return create_block_mask, flex_attention


def flex_attention_available() -> bool:
    """Whether `flex_attention_ops()` would succeed. For a report row and a test, not a fall-back."""
    try:
        flex_attention_ops()
    except FlexAttentionUnavailable:
        return False
    return True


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


def _alive_rows(key_padding_mask: Tensor | None, *, k_len: int) -> Tensor | None:
    """`(B,)` bool — "this example had at least one real key" — with the two convention checks.

    Split out of `_sdpa_mask` so the FlexAttention path can obtain `alive` (which it needs, for the
    same zeroing) WITHOUT materialising the dense `attn_mask` (which is the cost it exists to
    avoid). `_sdpa_mask` still calls it, so there is one definition of what "real key" validates to
    and the two paths cannot drift into disagreeing about a dtype.
    """
    if key_padding_mask is None:
        return None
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
    return key_padding_mask.any(dim=-1)                            # (B,)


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
    alive: Tensor | None = _alive_rows(key_padding_mask, k_len=k_len)
    if key_padding_mask is not None:
        assert alive is not None
        m = key_padding_mask[:, None, None, :] | ~alive[:, None, None, None]
    if causal:
        tri = torch.ones(q_len, k_len, dtype=torch.bool, device=device).tril(
            diagonal=k_len - q_len)
        if m is None:
            m = tri[None, None]
        else:
            m = m & tri[None, None]
            # CAUSAL + PADDING is reached only by the tree decoder's AR control (`ScmdConfig.tree`
            # with `causal`; every shipped path passes one or the other, never both). There a query
            # whose every EARLIER key is padding — a pad row stored before the real ones — would be
            # fully masked, its softmax `0/0`, and the `NaN` would reach real rows through its value
            # (`0 * NaN = NaN`). Such a row is made permissive, the dead-row rule above restated
            # per query: its output is meaningless but finite, and it is never scored.
            m = m | ~m.any(dim=-1, keepdim=True)
    return m, alive


def cross_attention_block_mask(mem_mask: Tensor, *, q_len: int,
                               block_size: int = CROSS_ATTN_BLOCK_SIZE) -> Any:
    """`(B, S)` memory mask -> a `BlockMask` over `(B, 1, q_len, S)` for the decoder's cross-attention.

    BUILD THIS ONCE PER STEP AND SHARE IT ACROSS ALL `n_dec` LAYERS. The memory mask does not change
    between decoder layers, so a per-layer build prices a cost no sane implementation pays;
    `tools/measure/arch_bench.py` builds exactly one per step and that is the configuration the
    1.252x was measured in. `Scmd.encode` builds it once per ENCODE, which is once per training step
    and once per repair loop rather than once per denoising step — strictly the same object, reused
    more.

    **The mask permits everything on a dead row, exactly as `_sdpa_mask` does.** That is not a
    stylistic match: it is what makes the two paths compute the same function, and it is also what
    keeps the kernel out of a query block with no live KV block at all. The caller still zeroes
    those rows afterwards, through the same `alive` flag.

    `mask_mod` closes over a `(B, S)` bool tensor and indexes it. FlexAttention calls it with scalar
    index tensors, so this is a gather, not a Python loop over 5,248 keys.
    """
    if mem_mask.dtype != torch.bool:
        raise TypeError(f"mem_mask must be bool (True == real key), got {mem_mask.dtype}")
    if mem_mask.dim() != 2:
        raise ValueError(f"mem_mask must be (B, S), got {tuple(mem_mask.shape)}")
    create_block_mask, _ = flex_attention_ops()
    b, s = mem_mask.shape
    alive = mem_mask.any(dim=-1)
    allow = mem_mask | ~alive.unsqueeze(-1)

    def mask_mod(bi: Tensor, hi: Tensor, qi: Tensor, ki: Tensor) -> Tensor:
        return allow[bi, ki]

    # The Q axis keeps FlexAttention's default 128 and only the KV axis is a knob: the sparsity is
    # entirely on the key side (`Ly = 384 = 3 x 128` is dense), and a narrow Q block would make the
    # kernel worse for no sparsity gain. `H = None` broadcasts one mask over every head.
    return create_block_mask(mask_mod, b, None, q_len, s, device=mem_mask.device,
                             BLOCK_SIZE=(CROSS_ATTN_BLOCK_SIZE, int(block_size)))


def _flex_kernel_options(block_mask: Any) -> dict[str, int] | None:
    """`kernel_options` for a `BlockMask`, derived from the block size it was built at.

    `BLOCK_N` (forward) and `BLOCK_N1` (backward) walk the KV axis and must divide the mask's KV
    block. Both default to 128, so the shipped `CROSS_ATTN_BLOCK_SIZE = 128` needs nothing; a 32- or
    64-wide KV block must say so or Inductor refuses to lower the kernel. Derived from the mask
    rather than passed alongside it, because the two disagreeing is a lowering error at step 1 of a
    six-day run.
    """
    kv = int(getattr(block_mask, "BLOCK_SIZE", (CROSS_ATTN_BLOCK_SIZE, CROSS_ATTN_BLOCK_SIZE))[1])
    return None if kv >= CROSS_ATTN_BLOCK_SIZE else {"BLOCK_N": kv, "BLOCK_N1": kv}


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
                key_padding_mask: Tensor | None, block_mask: Any | None = None,
                attn_bias: Tensor | None = None) -> Tensor:
        """`x` is `(B, T, C)`; `key_padding_mask` is `(B, S)` bool, `True == real key`.

        `key_padding_mask` has NO DEFAULT. That is GAP-M3-001's fix at the level where the defect
        actually was: the skeleton's signature said `kpm=None` and every one of its four call sites
        took the default. A caller that genuinely has no padding — the decoder over the proof block,
        where `<pad>` is a token to be PREDICTED and not a position to be hidden — passes `None` and
        says so.

        `block_mask` is the optional FlexAttention path (see the module docstring). It is a
        `BlockMask` over the SAME keys `key_padding_mask` describes, and `key_padding_mask` is still
        required with it: the block mask decides which scores the kernel computes, the padding mask
        decides which rows are dead, and only the second can be answered without reading the mask
        back off the kernel. Cross-attention only — the encoder's is measured at 0.964x, i.e. a loss.

        `attn_bias` (`(B, h, T, S)` float, SELF-attention only) is the tree decoder's ancestor-
        relation bias (`ScmdConfig.anc_bias`). `None` — every shipped path — takes exactly the code
        it always did. With it, the boolean mask (padding, causality) is folded into the bias as
        `-inf`, which is what SDPA's float `attn_mask` means, and the dead-row zeroing is unchanged.
        A float mask leaves the flash kernel; `doc/tree-train/proposal-graph.md` §1 prices that as
        the arm's own cost (X-070b's ms/step check), so it is never on by default.
        """
        if self.cross and mem is None:
            raise ValueError("cross-attention needs `mem`")
        if block_mask is not None and not self.cross:
            raise ValueError(
                "block_mask is for the DECODER CROSS-attention only. The encoder's self-attention "
                "mask was measured at 0.964x — removing it is a 3.6% LOSS, because `encoder.py`'s "
                "(B·K, Lp) reshape already turned the slot boundary into a batch boundary and left "
                "no block-diagonal to skip (references/gpu/notes/attention.md §1). Refusing rather "
                "than accepting: a fast kernel on the wrong call site reads as a speedup in a diff."
            )
        if attn_bias is not None and (self.cross or block_mask is not None):
            raise ValueError("attn_bias is the tree decoder's SELF-attention relation bias; the "
                             "cross-attention reads an unordered memory and has no relation to bias")
        src = mem if self.cross else x
        b, t, c = x.shape
        s = src.shape[1]
        if block_mask is None:
            m, alive = _sdpa_mask(key_padding_mask, causal=self.causal, q_len=t, k_len=s,
                                  device=x.device)
        else:
            # The dense `attn_mask` is exactly what is NOT built here. `alive` still is, from the
            # same validated mask, so the dead-row zeroing below is identical on both paths.
            m, alive = None, _alive_rows(key_padding_mask, k_len=s)
        q = self.q(x).view(b, t, self.h, c // self.h).transpose(1, 2)
        k, v = self.kv(src).split(c, dim=2)
        k = k.view(b, s, self.h, c // self.h).transpose(1, 2)
        v = v.view(b, s, self.h, c // self.h).transpose(1, 2)
        if attn_bias is not None:
            bias = attn_bias.to(q.dtype)
            if m is not None:
                bias = bias.masked_fill(~m, float("-inf"))
            y = F.scaled_dot_product_attention(q, k, v, attn_mask=bias)
        elif block_mask is None:
            y = F.scaled_dot_product_attention(q, k, v, attn_mask=m)
        else:
            _, flex_attention = flex_attention_ops()
            y = flex_attention(q, k, v, block_mask=block_mask,
                               kernel_options=_flex_kernel_options(block_mask))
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

    def __init__(self, d: int, h: int, *, causal: bool = False, dropout: float = 0.0) -> None:
        super().__init__()
        self.n1, self.n2, self.n3 = nn.LayerNorm(d), nn.LayerNorm(d), nn.LayerNorm(d)
        self.self_att = MultiHeadAttention(d, h, causal=causal)
        self.cross_att = MultiHeadAttention(d, h, cross=True)
        self.ff = FeedForward(d)
        # RESIDUAL DROPOUT, DEFAULT 0.0 AND THEREFORE ABSENT IN EVERY SHIPPED RUN.
        #
        # §8.1 specifies 0.0 encoder / 0.1 decoder and the decoder half was never implemented:
        # `grep -rn "nn.Dropout" scmd/` returned nothing at all until 2026-08-09, while
        # `A-provenance.tex` recorded 0.1 as the SHIPPED value. That is the axis `xue2023repeat`
        # measures at -0.9 with plentiful data and **+1.2 under repetition** (optimum 0.2-0.3, on a
        # T5 encoder-decoder under MLM at 2^8 epochs) — SCMD's regime almost exactly, and the one
        # regularisation lever the code could not express.
        #
        # AT p = 0.0 THIS IS INERT IN BOTH SENSES THAT MATTER, and both are asserted by
        # `tests/unit/test_model_dropout.py` rather than assumed: `F.dropout` returns the input
        # bitwise unchanged, and it draws NOTHING from the generator — so `[S11]`'s bitwise resume
        # and every committed `[S9]`/`[S10]` fixture are untouched. `nn.Dropout` also holds no
        # parameters and no buffers, so `state_dict` keys and the parameter count do not move and
        # existing checkpoints still load.
        self.drop = nn.Dropout(dropout)

    def forward(self, x: Tensor, *, mem: Tensor, mem_mask: Tensor,
                mem_block_mask: Any | None = None, self_mask: Tensor | None = None,
                self_bias: Tensor | None = None) -> Tensor:
        # No key-padding mask on the FLAT path's self-attention, deliberately: every one of the `Ly`
        # proof positions is a position the model must produce a token for, and `<pad>` past the
        # proof's end is one of the tokens it must produce (§6; R10 is about not letting the sampler
        # finalise those early, which is `scmd.model.sample`'s problem, not this layer's).
        #
        # THE TREE CANVAS IS THE OTHER CASE, and only it passes `self_mask` (`Scmd.decode_tree`):
        # canvas rows past the tree are not tokens to predict, they are absent, so they are hidden
        # as keys. The flat path keeps passing `None` and NOT an all-True mask — a boolean mask
        # changes SDPA's backend, and every bitwise fixture would move for a mask that hides
        # nothing (`doc/tree-train/proposal-graph.md` §1). `self_bias` is the tree's optional
        # ancestor-relation bias, `None` everywhere else.
        x = x + self.drop(self.self_att(self.n1(x), key_padding_mask=self_mask,
                                        attn_bias=self_bias))
        # GAP-M3-001 lives HERE as much as in the pooling: without `mem_mask` the decoder cross-
        # attends to `K_MAX - K` slots of pure padding, so `K ~ U{8, 16, 32, 64}` is not a curriculum
        # over BASE sizes but a curriculum over how much padding to ignore.
        #
        # `mem_block_mask` is the same fact in the form the FlexAttention kernel reads. It arrives
        # from `Scmd.encode` already built, and every layer in the stack is handed the SAME object:
        # `mem_mask` does not change between layers, so building one per layer would price `n_dec`
        # constructions where the measurement priced one.
        x = x + self.drop(self.cross_att(self.n2(x), mem=mem, key_padding_mask=mem_mask,
                                         block_mask=mem_block_mask))
        return x + self.drop(self.ff(self.n3(x)))
