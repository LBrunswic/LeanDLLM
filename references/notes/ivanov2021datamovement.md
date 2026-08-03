# ivanov2021datamovement — Data Movement Is All You Need: A Case Study on Optimizing Transformers

Andrei Ivanov, Nikoli Dryden, Tal Ben-Nun, Shigang Li, Torsten Hoefler (ETH Zürich)
MLSys 2021 · arXiv:2007.00072 (v3) · fetched 2026-08-03 · `pdf/2007.00072.pdf`

## Substantiates
- **whitepaper §5.4 — what SCMD's `<pad>` positions actually cost, and why the packing literature's
  2× is not the right expectation.** The G.2 second pass's F2 estimated "~20–25% of encoder step time
  is padding, recoverable by varlen rather than bin-packing", derived from `zhai2023bytetransformer`'s
  module decomposition. This paper is the *cause* underneath that decomposition: it partitions a
  BERT encoder training iteration by operator class and shows that **39% of the runtime sits in
  operators that are memory-bound and strictly linear in the number of real positions**.
- **§5.2 — where the `Lp = 80` geometry's cost actually lands.** SCMD's per-slot attention is `80²`
  and negligible; almost all of the encoder is per-position projections, normalisation and
  element-wise work. This paper is the source that says those are the expensive part *even at
  sequence length 512*, where attention is 40× larger than SCMD's.

## Verified quotes

> "We find that data movement is the key bottleneck when training. Due to Amdahl's Law and massive
> improvements in compute performance, training has now become memory-bound." — abstract

> "Over a third (37%) of the runtime in a BERT training iteration is spent in memory-bound operators:
> While tensor contractions account for over 99% of the arithmetic operations performed, they
> constitute only 61% of the runtime." — §1

> "We find transformer training to be memory-bound and significantly underperforming on GPUs." — §1

### Table 1 — proportions for operator classes in PyTorch

| Operator class | % flop | % Runtime |
|---|---|---|
| Tensor contraction | **99.80** | **61.0** |
| Statistical normalization | 0.17 | **25.5** |
| Element-wise | 0.03 | **13.5** |

> "A significant portion of the runtime in existing transformer implementations is in statistical
> normalization and element-wise operators" — §4

> "we also find that existing frameworks use suboptimal data layouts. Using better layouts enables us
> to speed up MMM by up to 52%." — §1

> "we achieve at least 1.30× performance improvements in training over general-purpose deep
> learning frameworks, and 1.08× over DeepSpeed" — §1

> "the overhead of data movement can be reduced by up to 22.91%" — §1

## Caveats
- **BERT-large, `B = 8`, `L = 512`, `N = 1024`, 16 heads, on V100** (Lassen). SCMD is 47M/145M on one
  Ada RTX 4090 with bf16 and FlashAttention-2, at `Lp = 80` per slot. Every *absolute* number here is
  from a different generation of hardware and a different kernel stack.
- **The 61/25.5/13.5 split is measured on PyTorch's unfused implementation** and is exactly what the
  paper's own fusion recipe attacks; a modern stack (fused LayerNorm, FlashAttention-2, `torch.compile`)
  has already collected part of it. The split is therefore an *upper* bound on what remains, not a
  prediction for SCMD's step.
- The paper does not study padding at all. The relevance is structural: statistical-normalisation and
  element-wise operators cost time proportional to the number of positions processed, with no
  `O(L²)` term, so their cost tracks *padded* length exactly.
- Inference and training of one encoder architecture; nothing about encoder–decoder cross-attention.

## What it settles for SCMD

1. **It converts F2's estimate into a mechanism, and the mechanism says padding is *more* expensive
   than its FLOP share.** SCMD's encoder is ~50% `<pad>` [d, from the 34.483-token SOURCE mean
   against `Lp = 80` [m]]. Padding buys nothing in any operator class, but:
   - in *tensor contractions* it costs its share of 61% of runtime and 99.8% of flop — this is the
     part a FLOP-based estimate sees;
   - in *statistical normalization* (25.5%) and *element-wise* (13.5%) it costs its share of 39% of
     runtime for **0.2% of the flop** — this is the part a FLOP-based estimate misses entirely.

   **So a §5.4 estimate that prices padding as "half the encoder FLOPs" is wrong in the direction
   that flatters the current design.** The right first-order model is "padding costs its share of
   *runtime*, in every class", which at ~50% occupancy is ~50% of the encoder stack's time and is
   the honest ceiling behind F2's ~20–25% recoverable figure once realistic occupancy and the
   unaffected decoder are accounted for.
2. **It explains why `zhai2023bytetransformer`'s 24.7% is the number to plan against, not
   `krell2022packing`'s 2×.** ByteTransformer measures 24.7% from un-padding *the non-attention
   stack alone*; this paper says that stack is 39% of runtime in the unfused case. The two are the
   same finding measured from opposite ends, and they agree.
3. **It changes the order of P4's optimisation work.** Before increasing model size or re-cutting
   `Lp`, the cheap wins are in the same class this paper names: fused normalisation, fused
   element-wise chains, and layout. `torch.compile` plus a fused-norm kernel is a few lines and
   attacks the 39%; re-deciding `Lp` is a corpus rebuild. **Re-pin §5.4's ms/step with the fused
   stack before treating the geometry as the problem** — this is the same warning F1 gives about
   materialised attention masks, one layer down.
4. **It is a second reason the `(B·K, Lp)` reshape is the right encoder implementation.** A reshape
   puts every slot in the batch dimension, which is the layout that makes the per-position operators
   contiguous and fusible; a `5248`-long sequence with a block-diagonal mask does not change the
   per-position work at all but does add a mask read per layer (F1's 27.5 MB/example). The reshape
   is better on both the attention axis and this one.
