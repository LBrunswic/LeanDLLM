# portes2023mosaicbert — MosaicBERT: A Bidirectional Encoder Optimized for Fast Pretraining

Jacob Portes, Alex Trott, Sam Havens, Daniel King, Abhinav Venigalla, Moin Nadeem, Nikhil Sardana,
Daya Khudia, Jonathan Frankle
NeurIPS 2023 · arXiv:2312.17482 · fetched 2026-08-03 · `pdf/2312.17482.pdf`

## Substantiates
- **whitepaper §5.2 — the MLP and the normalisation kernel, in a bidirectional encoder trained
  from scratch.** MosaicBERT is the middle rung between `geiping2023cramming` (one consumer GPU,
  one day, 110M) and `warner2024modernbert` (8×H100, 2T tokens, 149M): 137M parameters, 8×A100,
  ~1–3 hours, **error bars over 5 pretraining seeds** — the only source in Tier G.1 that plots a
  seed-resolved Pareto curve for a bidirectional encoder.
- **§5.2 / §5.4 — GLU parameter policy.** It is the counter-example to Cramming: MosaicBERT
  *deliberately grows* the model to pay for the gate and reports that as the better trade.
- **§8.1 bf16 autocast** — a measured claim that LayerNorm may run in bfloat16 without instability,
  which PyTorch AMP refuses by default and which SCMD's `bf16 autocast + fp32 master` spec has not
  considered.

## Verified quotes

> "This efficient architecture incorporates FlashAttention, Attention with Linear Biases (ALiBi),
> Gated Linear Units (GLU), a module to dynamically remove padded tokens, and low precision
> LayerNorm into the classic transformer encoder block." — Abstract

> "When pretrained from scratch on the C4 dataset, this base model achieves a downstream average
> GLUE (dev) score of 79.6 in 1.13 hours on 8 A100 80 GB GPUs at a cost of roughly $20." — Abstract

> "Error bars indicate 95% confidence interval over n=5 pretraining seeds." — Figure 1 caption

> "The extra gating matrix in a GLU model potentially adds additional parameters to a model; we
> chose to augment our MosaicBERT-Base model with additional parameters due to GLU modules, as it
> leads to a Pareto improvement across all timescales. While BERT-Base has 110 million
> [page break] parameters, MosaicBERT-Base has 137 million parameters. Note that MosaicBERT-Base
> reaches higher accuracy faster than BERT-Base despite having more parameters" — §2.2.2

> "In MosaicBERT, we modify LayerNorm modules to run in bfloat16 precision instead of float32.
> This reduces the amount of data that needs to be loaded from memory, as only 2-bytes are required
> per-element. PyTorch's automatic-mixed-precision package does not, by default, run LayerNorm in
> lower precision because this can lead to numerical instabilities for certain models. However, our
> experimental results show that MosaicBERT does not experience any numerical instabilities with
> bfloat16 precision LayerNorm." — §2.2.3

> "For MosaicBERT, however, we applied 0.1 dropout to the feedforward layers but did not apply
> dropout to the FlashAttention module" — §2.2.3

## The GLU parameter-policy split, stated plainly

Three bidirectional encoders at ~110–150M each chose a **different** answer to "who pays for the
gate", and none of them ran the arm that would settle it:

| source | policy | reported effect |
|---|---|---|
| `geiping2023cramming` | **do not compensate** — inner dim halves, params ≈ constant | *"small improvements"* |
| **`portes2023mosaicbert`** | **do not compensate, grow the model** — 110M → **137M** (+25%) | *"a Pareto improvement across all timescales"* |
| `warner2024modernbert` | unstated; `"GLU expansion of 2,304"` at `d = 768` is ambiguous | *"close to no difference"* between GeGLU and SwiGLU |
| `shazeer2020glu` (held) | **2/3 rule** — params and FLOPs matched | +0.3–0.6 on GLUE-style, at 220M |

**Nobody at ≤150M has run a param-matched GELU-vs-GEGLU arm on a bidirectional model.** The
closest is Cramming's uncompensated arm, which is param-matched by construction and reports "small
improvements" without a number. **SCMD's `4×d GELU` line is therefore not refuted by anything in
this tier — but the cheapest available upgrade is Cramming's version (gate, halve the inner
dimension, keep the parameter count), which is the only variant with a measurement at SCMD's
compute budget.**

## Caveats
- **The Pareto claim is against MosaicBERT's own BERT-Base baseline**, trained in the same
  codebase — a fair comparison but not an isolation of GLU. Five changes ship together
  (FlashAttention, ALiBi, GLU, unpadding, bf16 LayerNorm) and **no per-change ablation is
  reported**; the +27M parameters and the GLU are entangled with four throughput changes. The GLU
  sentence is a design rationale supported by an aggregate curve, not by an A/B.
- **8×A100-80GB, C4, ~2 epochs, sequence length 128.** SCMD is one 24 GB card, `Ly = 384` with a
  5,248-position encoder memory, and 100 epochs of 31.6M tokens.
- **ALiBi and unpadding are agent B's territory**; the 30% masking ratio is agent C's. Only the
  GLU, the bf16 LayerNorm and the seed-resolved methodology are claimed here.
- **The bf16-LayerNorm result is a null result on one model family.** It is worth ~2 bytes/element
  of bandwidth on node1 and it is exactly the kind of change that fails silently — if P4 takes it,
  it needs its own loss-curve comparison, not this citation.
