# dao2022flashattention — FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness

Tri Dao, Daniel Y. Fu, Stefano Ermon, Atri Rudra, Christopher Ré (Stanford / SUNY Buffalo)
NeurIPS 2022 · arXiv:2205.14135 · fetched 2026-08-03 · `pdf/2205.14135.pdf`

## Substantiates
- **whitepaper §5.4 — the PENDING peak-VRAM figure.** The 5,248-position encoder memory is the single
  biggest change since §5.4 was written, and whether it is a problem depends entirely on whether any
  attention matrix over 5,248 positions is ever materialised. This paper is the reason it need not be.
- **§5.2 — the cost model for question (c).** Its compute-bound/memory-bound taxonomy is what says
  SCMD's `Lp = 80` slots are *not* attention-bound, so most of what SCMD would recover from padding
  has to be recovered outside the attention kernel.

## Verified quotes

> "We analyze the IO complexity of FlashAttention, showing that it requires fewer HBM accesses than
> standard attention, and is optimal for a range of SRAM sizes." — abstract

> "FlashAttention trains Transformers faster than existing baselines: 15% end-to-end wall-clock
> speedup on BERT-large (seq. length 512) compared to the MLPerf 1.1 training speed record, 3×
> speedup on GPT-2 (seq. length 1K), and 2.4× speedup on long-range arena (seq. length 1K-4K)."
> — abstract

> "FlashAttention and block-sparse FlashAttention have the same memory footprint, which grows
> linearly with sequence length. FlashAttention is up to 20× more memory efficient than exact
> attention baselines" — §4.3

**This retires the naive VRAM arithmetic for SCMD's encoder.** A dense `5248 × 5248` bf16 attention
matrix is 55 MB *per head per layer per example*; at 8 heads × 4 layers that is 1.8 GB for a single
example and the 24 GB card is gone before batch 1. With FlashAttention the attention memory is
**linear** in sequence length and the matrix is never written to HBM. **The 24 GB budget is therefore
not decided by 5,248 at all** — it is decided by activations in the FFN and by the cross-attention
memory the decoder holds, which are linear in positions. §5.4's peak-VRAM re-measurement at P4 should
be read with that in mind: a large number there would indicate a *materialised mask or dense SDPA
fallback*, not a fundamental cost.

### The taxonomy that decides where SCMD's padding money is

> "Compute-bound: the time taken by the operation is determined by how many arithmetic operations
> there are, while time accessing HBM is much smaller. Typical examples are matrix multiply with
> large inner dimension" — §2.1

> "Memory-bound: the time taken by the operation is determined by the number of memory accesses,
> while time spent in computation is much smaller. Examples include most other operations:
> elementwise (e.g., activation, dropout), and reduction (e.g., sum, softmax, batch norm, layer
> norm)." — §2.1

**Applied to SCMD's encoder: attention over one slot is `80 × 80`. That is 6,400 scores against
`80 × 512` FFN work per slot per layer — the attention op is a rounding error.** Whatever the encoder
costs, it is *not* the attention. Two consequences worth pre-registering before P4 measures anything:

1. **FlashAttention buys SCMD's encoder close to nothing on its own.** Its win is the elimination of
   an `N²` HBM round-trip; at `N = 80` there is no `N²` to eliminate. It matters only if the
   implementation ever concatenates the 64 slots into one 5,248-long sequence.
2. **The recoverable padding cost lives in the linear layers**, which is exactly what
   `zhai2023bytetransformer` measures separately (24.7% from removing pad from the non-attention
   modules, a further 20% from the fused MHA) and why un-padding rather than a better attention
   kernel is SCMD's lever.

> "The approximate attention runtimes begin to cross over with FlashAttention at sequences between
> 512 and 1024." — §4.3

**Every measurement in this paper starts at a sequence length 6.4x SCMD's slot.** Nothing here is
evidence about `N = 80`, and the note records that rather than interpolating.

### Block sparsity — the number that decides the encoder's implementation

> "The runtime (for seq. length 4K) of block-sparse FlashAttention is faster than FlashAttention by
> a factor proportional to the sparsity." — Figure 2 caption

**SCMD's encoder mask, written as one sequence, is 98.5% block-sparse** — the 5,248 positions are
`Lt = 128` target tokens plus `K = 64` slots of `Lp = 80`, so the live scores are
`128² + 64·80² = 425,984` out of `5248² = 27,541,504`, a density of **1.55%** [d]. "Proportional to
the sparsity" says a block-sparse kernel recovers essentially all of the ~65×. **This is the formal
statement that "fold `K` into the batch dimension" and "one long sequence with a block-diagonal mask
under a block-sparse kernel" are the same computation** — and that a *dense* SDPA with a materialised
boolean mask is ~65× worse than either. `dong2024flexattention` turns that into a shipped PyTorch
path and measures the dense-mask penalty directly.

**Where FlashAttention *does* pay for SCMD is the decoder's cross-attention.** `Ly = 384` decoder
positions against a 5,248-position memory is `2,015,232` scores per head per layer — at 8 heads and
micro-batch 32 that is 516 M scores per layer, **1.03 GB in bf16 per decoder layer** if the matrix
is ever written to HBM [d]. Six decoder layers is 6.2 GB of a 24 GB card for nothing but attention
intermediates. That number goes to zero under FlashAttention and is the single item most likely to
decide whether §5.4's re-measured peak VRAM is comfortable or not.

## Caveats
- **This is a systems paper. It changes no result, only its cost** — the attention it computes is
  exact and bit-comparable up to reassociation.
- Benchmarks are A100 (40/80 GB). SCMD's node1 is a single RTX 4090; SRAM per SM and HBM bandwidth
  both differ, so *ratios* transfer and *TFLOPs/s* do not. `dao2024flashattention2` is where the
  achieved-fraction-of-peak numbers live, and they are also A100.
- The 15% BERT-large figure is **inference-and-training end-to-end at length 512** — the closest
  setting in the paper to a bidirectional encoder, and still one 512-token sequence rather than 64
  independent 80-token ones.
- Its own limitation is the one `dong2024flexattention` exists to fix:

> "Our current approach to building IO-aware implementations of attention requires writing a new
> CUDA kernel for each new attention implementation." — §5
