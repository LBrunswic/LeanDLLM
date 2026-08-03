# zhai2023bytetransformer — ByteTransformer: A High-Performance Transformer Boosted for Variable-Length Inputs

Yujia Zhai, Chengquan Jiang, Leyuan Wang, Xiaoying Jia, Shang Zhang, Zizhong Chen, Xin Liu, Yibo Zhu
(UC Riverside / ByteDance / NVIDIA)
IEEE IPDPS 2023 · arXiv:2210.03052 · fetched 2026-08-03 · `pdf/2210.03052.pdf`

## Substantiates
- **whitepaper §5.4 — question (c), and the only published source found that decomposes the padding
  penalty by *module*.** SCMD's encoder is 64 slots of `Lp = 80` holding a rendered Lean premise
  whose SOURCE mean is 34.483 tokens [m]; the padding fraction is roughly half, and this paper
  measures exactly what half-padding costs a BERT-shaped bidirectional encoder on an A100, split
  into the part attention can recover and the part it cannot.
- **§5.2** — it is a *bidirectional BERT encoder*, `d = 768`, 12 heads, head size 64, at sequence
  lengths **64–384**. Nothing else in Tier G measures a transformer at SCMD's per-slot length.

## Verified quotes

> "Existing deep learning frameworks pad variable-length sequences to a maximal length, which adds
> significant memory and computational overhead. In this paper, we present ByteTransformer, a
> high-performance transformer boosted for variable-length inputs. We propose a padding-free
> algorithm that liberates the entire transformer from redundant computations on zero padded
> tokens." — abstract

> "We propose a padding-free algorithm that packs the input tensor with variable-length sequences
> and calculates the positioning offset vector for all transformer operations to index, which keeps
> the whole transformer pipeline free from padding and calculations on zero tokens." — §I

### The number that prices SCMD's `<pad>`

> "Enabling the zero padding algorithm eliminates redundant computations for all compute-intensive
> modules other than MHA due to the restrictions of batched GEMM. When the average sequence length is
> equal to 60% of the maximum, turning on the zero padding algorithm further accelerates the BERT
> transformer by 24.7%." — §IV.D

**Read the condition, because SCMD sits on it.** "Average sequence length equal to 60% of the
maximum" is close to SCMD's encoder: a mean premise of ~34.5 SOURCE tokens plus a randomised name
charged at `NAME_LP = 8`, against `Lp = 80`. At that occupancy, **un-padding the non-attention
modules alone is worth ~25% of encoder throughput** — and that is the part `dao2022flashattention`
and `dao2024flashattention2` cannot give SCMD, because it is GEMM and elementwise work, not attention.

> "Fusing adding bias and layernorm into one kernel improves the performance by 3.2%. Fusing adding
> bias and activation into GEMM epilogue further improves the performance by 3.8%. These two
> optimizations together improve the overall performance by 7.1%. After bringing in the zero padding
> algorithm, the redundant calculations are eliminated in most modules other than MHA. We observe a
> 24% improvement from the previous step. Finally, our fused MHA removes wasted calculations on
> padded tokens and enables an additional 20% improvement. To summarize, the final version achieves
> 60% improvement over the baseline version on single-layer BERT." — §V

**The decomposition is the finding: 7.1% kernel fusion + 24% un-padding the linear/elementwise stack
+ 20% un-padding attention = 60% on a single BERT layer.** For SCMD the middle term is the big
recoverable one and the last term is small, because at `Lp = 80` attention is already a rounding
error against the FFN (`dao2022flashattention` §2.1's compute/memory taxonomy). **The defensible
expectation to carry into P4's re-measurement is therefore "~20–25% of encoder step time is
`<pad>`", not the 2× that packing papers quote for 512-token workloads.**

### Short sequences are where the naive path is worst

> "cuBLAS batched GEMM improves the performance over stand PyTorch MHA by 5 folds while enabling the
> zero padding algorithm for softmax further improves the performance by 9%. Our MHA fully fuses the
> softmax and two batched GEMMs into one kernel, resulting in average speedups of 617%, 42%, and 30%
> over all three variants for variable sequence lengths ranging from 64 to 384." — §V

> "Experimental results on an NVIDIA A100 GPU with variable-length sequence inputs validate that our
> fused MHA outperforms PyTorch by 6.13x." — abstract

**6.13× over stock PyTorch MHA at lengths 64–384 is a warning about the baseline, not a promise
about SCMD.** The comparison predates `torch.nn.functional.scaled_dot_product_attention` becoming
the default path; a 2026 PyTorch already fuses. What survives is the *shape* of the curve: at these
short lengths the win comes from kernel-launch and memory-traffic elimination, not from FLOP
reduction — which is why a 64-slot encoder must avoid one kernel launch per slot
(`krell2022packing` §4.4's load-imbalance mechanism, restated for a single device as launch
overhead).

## Caveats
- **Inference only.** Every number is a forward pass. SCMD's cost is forward + backward, where the
  backward pass roughly doubles the linear-layer work and more than doubles attention's. The
  *fractions* should carry; the absolute speedups should not be quoted for training.
- **A100, BERT-base shape, batch 16, head size 64, 12 heads.** node1 is an RTX 4090.
- **The comparison set is 2022-era frameworks** (PyTorch JIT, TF XLA, TurboTransformer,
  DeepSpeed-Inference, FasterTransformer). The 87%/131%/138%/74%/55% headline is against those, and
  should not be read as a claim against a current PyTorch with SDPA.
- The paper reports no accuracy numbers at all — padding-free execution is exact, so there is
  nothing to lose, but it also means this source says nothing about quality.
