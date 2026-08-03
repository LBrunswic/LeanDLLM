# narang2021modifications — Do Transformer Modifications Transfer Across Implementations and Applications?

Sharan Narang, Hyung Won Chung, Yi Tay, William Fedus, Thibault Fevry, Michael Matena, Karishma
Malkan, Noah Fiedel, Noam Shazeer, Zhenzhong Lan, Yanqi Zhou, Wei Li, Nan Ding, Jake Marcus,
Adam Roberts, Colin Raffel
EMNLP 2021 · arXiv:2102.11972 · fetched 2026-08-03 · `pdf/2102.11972.pdf`

## Substantiates
- **whitepaper §5.1/§5.2 (the whole architecture spec)** — this is the single closest control
  experiment to SCMD's regime in the literature: a **223M encoder-decoder** trained on a **masked
  denoising** objective (span corruption), with **~40 modifications each held to constant parameter
  count or FLOPs**, and **5 seeds** per variant so an effect can be read against noise.
- **§5.2 depth-vs-width**, **§5.2 activation**, **§5.2 normalisation**, **§5.3 embedding tying** —
  it has a param-matched row for each of SCMD's four open architecture choices.
- **R4** — its methodology (iso-param, iso-recipe, multi-seed) is the template for the matched-AR arm.

## Verified quotes

> "We use the original Transformer model as our baseline model with two modifications: First, we
> apply layer normalization before the self-attention and feedforward blocks instead of after. ...
> Our baseline model is a standard encoder-decoder with 12 layers in the encoder and decoder. The
> feedforward network in each layer consists of a dense layer with dimension of dff = 3072. All
> attention mechanisms have 12 heads and "key" and "value" matrices have a dimension of dkv = 64.
> All other sublayers have a dimension of dmodel = 768 resulting in 223 million parameters in the
> model." — §3

> "We pre-train encoder-decoder models in a self-supervised manner using the "span corruption"
> masked language modeling objective" — §3

The objective is **masked denoising on an encoder-decoder**, not causal LM on a decoder-only stack.
That is why this paper transfers to SCMD far better than any of the 1B+ decoder-only ablations.

> "To capture the inter-run variance on these models, we run each model 5 times for 65, 536 steps"
> — §3

Table 1's `Early loss` column is therefore *mean ± std over 5 seeds*, and the std is **0.002–0.037**,
typically **±0.005**. Any Δ below ~0.010 is noise. This is the noise floor against which every
number below must be read.

### Table 1 — the rows SCMD needs (all 223M, all iso-param, `Early loss` = 5-seed mean ± std;
### `Final loss` at 524,288 steps)

| variant | params | Early loss | Final loss | steps/s |
|---|---|---|---|---|
| Vanilla Transformer (GELU-less ReLU, LayerNorm, all-tied) | 223M | 2.182 ± 0.005 | 1.838 | 3.50 |
| GeLU | 223M | 2.179 ± 0.003 | 1.838 | 3.58 |
| **GeGLU** | 223M | **2.130 ± 0.006** | **1.792** | 3.55 |
| **SwiGLU** | 223M | **2.127 ± 0.003** | **1.789** | 3.53 |
| ReGLU | 223M | 2.145 ± 0.004 | 1.803 | 3.57 |
| **RMS Norm** | 223M | **2.167 ± 0.008** | **1.821** | **3.68** |
| Rezero + RMS Norm | 223M | 2.221 ± 0.009 | 1.875 | 3.34 |
| Fixup | 223M | 2.382 ± 0.012 | 2.067 | 2.95 |
| 24 layers, dff = 1536, H = 6 | 224M | 2.200 ± 0.007 | 1.843 | 3.33 |
| 18 layers, dff = 2048, H = 8 | 223M | 2.185 ± 0.005 | 1.831 | 3.38 |
| 8 layers, dff = 4608, H = 18 | 223M | 2.190 ± 0.005 | 1.847 | 3.69 |
| 6 layers, dff = 6144, H = 24 | 223M | 2.201 ± 0.010 | 1.857 | 3.70 |
| Tied decoder input and output embeddings | 248M | 2.187 ± 0.007 | 1.827 | 3.57 |
| Untied embeddings | 273M | 2.195 ± 0.005 | 1.834 | 3.53 |
| Mixture of softmaxes | 232M | 2.227 ± 0.017 | 1.821 | **2.24** |

> "Specifically, SwiGLU and GeGLU improve performance on pre-training, fine-tuning, and supervised
> training without sacrificing any efficiency in terms of speed. Replacing layer normalization with
> RMS normalization yields improvements while also improving training speed." — §3.1

**Activation is the largest single-choice effect in the table.** GELU (SCMD's current choice)
2.179 → GeGLU 2.130 is **0.049 nats at identical parameter count**, ~8× the ±0.006 seed std, and
free in wall-clock (3.55 vs 3.58 steps/s). RMSNorm is worth **0.015** (~2σ) *and* 5% faster
(3.68 vs 3.50). Both are cheap and both point away from SCMD's current spec.

> "Our experiments with varying the depth of the model indicate that deeper models tend to
> outperform shallower ones with a fixed parameter count. However, these deeper models are also more
> compute-intensive and therefore slower than their shallower counterparts." — §3.1

**The prose overstates what the table shows, and the table is the evidence.** On `Early loss` the
24-layer model (2.200) is *worse* than the 12-layer baseline (2.182), and 18 layers (2.185) is
within noise of it. On `Final loss` the ordering is 18L 1.831 < 12L 1.838 < 24L 1.843 < 8L 1.847 <
6L 1.857 — a **total spread of 0.026 nats across a 4× range of depth (6 → 24 layers)**, non-monotone
at the deep end, against a 0.049-nat effect from changing one activation function. At 223M on an
encoder-decoder denoising objective, **depth-vs-width at fixed params is nearly flat and is the
cheapest place to stop optimising.**

> "Interestingly, untying the encoder/decoder embeddings improve performance with only a modest
> increase in parameter count." — §3.1

**Read this against the table, not the sentence.** `Untied embeddings` costs +50M params (273M vs
223M) and is *worse* on early loss (2.195 vs 2.182, ~2.6σ) and within noise on final loss (1.834 vs
1.838). The prose is supported only by the SuperGLUE column (72.99 vs 71.66). For SCMD's decision —
whether to keep the vocab head **tied** — the pre-training evidence here says tying costs nothing.

> "Using mixture of softmaxes does improve performance but is almost 40% slower than the vanilla
> Transformer." — §3.1

MoS: 2.227 early (worse), 1.821 final (better by 0.017), 16.3T ops vs 11.1T, and 2.24 vs 3.50
steps/s. **A negative result for the mixture-of-softmaxes route to SCMD's two-source output
distribution**: 36% of throughput for an effect the early-loss column does not even see.

## Caveats
- **223M vs SCMD's 47M/145M.** Effects can grow or shrink by 5×; nothing here says a 0.049-nat GLU
  gain survives at 47M. But this is the *closest available scale* — every alternative controlled
  ablation of these same choices is at 1B+.
- **Optimiser and schedule are T5's, not SCMD's**: Adafactor with an inverse-square-root schedule,
  4,000-step linear warmup, batch 65,536 tokens. SCMD uses AdamW + cosine at batch 64 examples.
  Rezero and Fixup were additionally re-run under Adam because Adafactor broke them — so the
  init-scheme rows are the least transferable in the table.
- **Single-epoch on C4 (524,288 steps × 65,536 tokens ≈ 34B tokens).** SCMD repeats 31.6M tokens
  **100×**. Nothing here bears on regularisation or overfitting under repetition; the *ordering* of
  architecture variants is what transfers, not the absolute losses.
- **The decoder is causal and the objective is teacher-forced AR over the target.** SCMD's decoder
  is bidirectional with no causal mask and a `1/t`-weighted masked objective. The GLU / RMSNorm /
  depth rows are about the *feedforward and normalisation stack*, which is shared; the attention
  rows (Synthesizer, transparent attention) are not obviously portable.
- **No row for a pointer head, a two-source softmax, or cross-attention placement.** The table is
  silent on R9.
- Positional encoding is **relative attention with shared biases**, not learned absolute — so this
  paper cannot be cited for or against SCMD's positional choice (lane B).
