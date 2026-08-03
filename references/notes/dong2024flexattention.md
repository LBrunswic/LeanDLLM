# dong2024flexattention — FlexAttention: A Programming Model for Generating Optimized Attention Kernels

Juechu Dong, Boyuan Feng, Driss Guessous, Yanbo Liang, Horace He (Meta / PyTorch; University of Michigan)
arXiv preprint, Dec 2024 (MLSys 2025) · arXiv:2412.05496 · fetched 2026-08-03 · `pdf/2412.05496.pdf`

## Substantiates
- **whitepaper §5.2 / §5.4 — question (c), the implementation half.** SCMD's encoder mask is a
  *document mask*: 64 blocks of `Lp = 80`, each attending only to itself. This paper names that
  construction, ships it in PyTorch, and — uniquely in this pass — **measures what it costs to get it
  wrong**, i.e. to express it as a materialised boolean mask handed to `scaled_dot_product_attention`.
- **§5.4's PENDING throughput figures** — this is the source that says the difference between the
  right and wrong encoder implementation is a factor of 5.5–8, not a few percent, and that the wrong
  one *degrades with length* while the right one does not.

## Verified quotes

> "We demonstrate that many existing attention variants (e.g. Alibi, Document Masking, PagedAttention,
> etc.) can be implemented via FlexAttention, and that we achieve competitive performance compared to
> these handwritten kernels." — abstract

> "A document mask trains multiple documents simultaneously and requires a token to only attend to
> other tokens in the same document." — §3

**That sentence is SCMD's encoder, with "document" read as "premise slot".** The mask is
`slot_id[q_idx] == slot_id[kv_idx]`, and `Lp` is fixed, so SCMD's blocks are aligned to a constant
stride — the easiest possible case for a block-sparse kernel.

### The cost of the naive path

> "SDPA utilizes a precomputed boolean mask of size B × N × N , where B is batch size and N is the
> sequence length. As shown in Figure 10, the cost of accessing this boolean mask grows
> quadratically, leading to a 25% decrease in the training throughput when the sequence length
> increases from 2k to 8k. In contrast, FlexAttention employs a BlockMask and a document ID tensor
> of size B × N and scales effectively with sequence length." — §6.3

> "For the variants lacking native support, FlexAttention achieves a 5.49x-8.00x speedup compared to
> SDPA kernels with itemized attention masks by computing the mask from mask mod at runtime, thereby
> avoiding the need to realize and load the itemized mask." — §6.2

**This is the single most actionable systems finding for P4.** A `B × 5248 × 5248` boolean mask is
**27.5 M bytes per example** and has to be read from HBM every layer; at micro-batch 32 that is
0.88 GB of pure mask traffic per attention call, on a card with 24 GB and ~1 TB/s. The measured
penalty for that pattern is 5.49–8.00× on the attention op and a throughput decay that *worsens with
length*. **If SCMD's encoder is written as one 5,248-position sequence with a boolean mask, §5.4's
re-measured ms/step will be dominated by an artefact.** The two correct shapes are (i) fold the slot
axis into the batch — `(B·64, 80)`, no mask at all — or (ii) `BlockMask` / `flex_attention`.

> "By recording sparsity at the block level, we do not realize a large sparsity matrix, significantly
> reducing memory overhead." — §4.2

> "By accessing kv num block, FlexAttention skips masked blocks and achieves proportional performance
> speedup." — §4.2

**"Proportional" at 98.5% block sparsity [d] is the whole encoder-attention bill.** SCMD's
block-diagonal mask leaves 1.55% of the score matrix live (`128² + 64·80²` of `5248²`), so the
block-skipping path and the batched-reshape path compute the same FLOPs.
`dao2024flashattention2` states the same principle for
the causal mask's 50% sparsity and measures 1.7–1.8×; this paper generalises it and supplies the
`BlockMask` machinery.

> "Attention variants usually show high sparsity such as 50% sparsity from causal mask and
> significantly higher sparsity from sliding window mask. One natural question is, could our compiler
> exploit such sparsity for acceleration? One naive approach is to check during runtime whether a
> position is masked out and skip the computation. However, this adds a large runtime overhead by
> iterating through all scalars even if it is masked out." — §4.2

> "FlexAttention boosts end-to-end training performance by over 2.4x and inference performance by up
> to 2.04x, and this speedup scales well with sequence length." — §6.3

## The composition argument, which SCMD will need

SCMD's decoder cross-attends from `Ly = 384` positions into the 5,248-position encoder memory **with
no mask at all** (every decoder token may see every premise), while the encoder self-attention is
block-diagonal and the decoder self-attention is fully bidirectional. That is three different
attention patterns in one model, which is precisely the "combinatorial explosion of attention
variants" the paper's abstract names — and the reason a single programmable kernel is worth more to
SCMD than any one hand-written variant.

## Caveats
- **A100 and H100 (and A6000) with `kv size fixed at 256 MiB`, head dimension 64, bf16.** node1 is
  a single RTX 4090; the *ratios* between mask implementations should transfer, the absolute
  TFLOPs/s will not.
- **All end-to-end numbers are LLaMA-3/3.1 causal decoders at 8B.** There is no bidirectional arm,
  no encoder-decoder arm, and no ≤150M arm. The systems claims are architecture-agnostic in a way
  the quality claims of other Tier G entries are not — this paper makes no quality claims at all.
- **FlexAttention is not uniformly faster than FlashAttention-2**: "0.68x-1.43x speedup relative to
  FAv2 when FAv2 supports the variant", and 0.86–1.05× on the causal backward pass. Its win is
  entirely on variants FAv2 has no native path for — which is where SCMD's encoder mask sits.
- Benchmarked sequence lengths in the end-to-end study are 2k–8k. SCMD's 5,248 is inside that range
  by coincidence of arithmetic, not because it is one long sequence.
