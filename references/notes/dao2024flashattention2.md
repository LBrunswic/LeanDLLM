# dao2024flashattention2 — FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning

Tri Dao (Princeton / Stanford; Together AI)
ICLR 2024 · arXiv:2307.08691 · fetched 2026-08-03 · `pdf/2307.08691.pdf`

## Substantiates
- **whitepaper §5.4 — the attention kernel SCMD will actually run**, and the source of the "how much
  of the card am I using" denominator that an MFU claim needs (`chowdhery2022palm` defines MFU; this
  defines what attention's share of it can be).
- **§5.2 / question (c) — the scheduling argument that decides how SCMD's `K = 64` slots should be
  laid out.** §3.3's occupancy discussion is the reason a `(B·64, 80)` batched encoder is a *good*
  shape on one GPU and a 5,248-long sequence is not.

## Verified quotes

> "FlashAttention [5] exploits the asymmetric GPU memory hierarchy to bring significant memory saving
> (linear instead of quadratic) and runtime speedup (2-4× compared to optimized baselines), with no
> approximation. However, FlashAttention is still not nearly as fast as optimized matrix-multiply
> (GEMM) operations, reaching only 25-40% of the theoretical maximum FLOPs/s." — abstract

> "These yield around 2× speedup compared to FlashAttention, reaching 50-73% of the theoretical
> maximum FLOPs/s on A100 and getting close to the efficiency of GEMM operations. We empirically
> validate that when used end-to-end to train GPT-style models, FlashAttention-2 reaches training
> speed of up to 225 TFLOPs/s per A100 GPU (72% model FLOPs utilization)." — abstract

**72% MFU is the ceiling this literature reports for a well-shaped causal decoder at 1.3–2.7B on
2k–8k sequences.** SCMD is 47–145M on 80-token slots and will not approach it; recording the ceiling
is what stops §5.4's eventual MFU number from being read as either good or bad without a reference.

### The block-skipping principle, stated for the causal mask and true of any mask

> "As FlashAttention and FlashAttention-2 already operate by blocks, for any blocks where all the
> column indices are more than the row indices (approximately half of the blocks for large sequence
> length), we can skip the computation of that block. This leads to around 1.7-1.8× speedup compared
> to attention without the causal mask." — §3.1.2

**A causal mask is 50% block-sparse and buys 1.7–1.8×.** SCMD's encoder mask — a 128-token target
block plus 64 diagonal blocks of 80, over 5,248 positions — is **98.5% block-sparse (1.55% density)
[d]**. The same argument, applied to the same
kernel family, is what `dao2022flashattention`'s Figure 2 states as "proportional to the sparsity"
and what `dong2024flexattention` implements generically. **A mask that skips 63/64 of the blocks and
a batched `(B·K, Lp)` reshape are the same FLOPs; the only question is which one the framework
actually executes**, and that is a P4 implementation check rather than a design question.

### Why the slot dimension belongs in the batch dimension

> "In the case of long sequences (which usually means small batch sizes or small number of heads), to
> make better use of the multiprocessors on the GPU, we now additionally parallelize over the
> sequence length dimension. This results in significant speedup for this regime." — §3.3

> "This scheduling is efficient when this number is large (say ≥ 80), since we can effectively use
> almost all of the compute resources on the GPU." — §3.3

**FlashAttention's work is scheduled over `batch × heads × row-blocks`, and it needs ≳ 80 of those to
fill an A100-class GPU.** SCMD's encoder, laid out as `(B·64, 80)`, has `B × 64 × 8` thread blocks —
at micro-batch 32 that is 16,384, saturating trivially. Laid out as one 5,248-long sequence it is
`B × 8 × 66`, still fine, but every block then carries a mask test. **The `K = 64` slot dimension is
free parallelism, and this is the paper that says why**: SCMD is in the *many short sequences*
regime, which is the easy end of this kernel's scheduling problem, not the hard end the paper was
written for.

## Caveats
- **`varlen` is not in this paper.** The `flash_attn_varlen_*` entry points — cumulative-sequence-
  length packing with no `<pad>` positions at all, which is the API SCMD's encoder wants — live in
  the released library, not in the archived PDF. Any claim about what varlen costs SCMD must be
  measured on node1 at P4, not sourced here. `zhai2023bytetransformer` is the closest published
  measurement of that construction.
- **Benchmarks start at sequence length 512** ("we vary the sequence length from 512, 1k, ..., 16k"),
  head dim 64 or 128, hidden 2048, on an A100 80GB SXM4. `Lp = 80` is 6.4× below the shortest
  measured point and node1's card is a 4090; the *shape* of the argument transfers, the TFLOPs/s
  numbers do not.
- Every end-to-end number is a **causal decoder-only** GPT at 1.3B/2.7B. There is no bidirectional
  arm, no encoder-decoder arm, and no masked-diffusion arm.
- The paper is a kernel paper: it changes no output, only how fast it is produced.
