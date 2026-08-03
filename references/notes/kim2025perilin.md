# kim2025perilin — Peri-LN: Revisiting Normalization Layer in the Transformer Architecture

Jeonghoon Kim, Byeongchan Lee, Cheonbok Park, Yeontaek Oh, Beomjun Kim, Taehwan Yoo, Seongjin Shin,
Dongyoon Han, Jinwoo Shin, Kang Min Yoo
ICML 2025 · arXiv:2502.02732 · fetched 2026-08-03 · `pdf/2502.02732.pdf`

## Substantiates
- **whitepaper §5.2 — "pre-norm LayerNorm".** This is the paper that says pre-LN is not the
  settled default, and quantifies the alternative with 5 seeds per configuration at 400M/1.5B/3.2B.
- **R8 (length-driven diffusion instability)** — its mechanism (exponential hidden-state variance
  growth through the residual stream) is a *depth*-driven instability whose detector is the
  hidden-state norm, which SCMD does not currently log.
- **R4** — Peri-LN's much smaller **seed variance** matters for any matched comparison.

## Verified quotes

> "Post-LN (Vaswani et al., 2017) normalizes the hidden state" ... "Pre-LN normalizes xl before the
> module but leaves the module output unnormalized, allowing hidden-state variance to accumulate
> exponentially once parameter updates amplify the input." — §3.2

> "Peri-LN consistently achieves more balanced variance growth, steadier gradient flow, and
> convergence stability." — abstract

Peri-LN is `y_l = x_l + Norm(Module(Norm(x_l)))` — pre-normalisation **and** output-normalisation
per sub-layer, plus optional embedding and final normalisation. It is a two-line change to a pre-LN
block. Gemma and OLMo already ship it; this paper is the first controlled study of it.

### Table 1 — 5 seeds per cell, 30B tokens, sizes exclude embedding parameters

| Size | Arch. | Avg. ↑ | Loss ↓ | ARC-Easy (± over 5 seeds) |
|---|---|---|---|---|
| **400M** | Post-LN | 42.45 | 7.46 | 35.70 ± 1.09 |
| **400M** | **Pre-LN** | 49.69 | **3.43** | 54.87 ± 1.63 |
| **400M** | **Peri-LN** | **51.57** | **3.34** | 57.51 ± **0.81** |
| 1.5B | Pre-LN | 53.71 | 3.29 | 61.51 ± 1.22 |
| 1.5B | Peri-LN | 56.55 | 3.18 | 66.17 ± 0.21 |
| 3.2B | Pre-LN | 56.69 | 3.20 | 65.24 ± 2.32 |
| 3.2B | Peri-LN | 58.56 | 3.11 | 68.73 ± 0.57 |

**Pre-LN → Peri-LN is 0.09 nats at 400M** (3.43 → 3.34), which is roughly twice
`shazeer2020glu`'s GELU→GEGLU gain, and it **halves the seed spread** (±1.63 → ±0.81 on ARC-Easy at
400M; ±2.32 → ±0.57 at 3.2B). The seed-variance reduction is arguably worth more to SCMD than the
loss: R4 is a two-arm comparison that must survive seed noise.

Pre-LN also *diverged* at 400M in this study: the paper's Figure 5 panels are labelled
"Divergence at seed 2", "Loss spike at seed 3", "Gradient spikes at seed 5", and

> "Diverged checkpoints are excluded from the evaluation score computation." — Table 1 caption

so the Pre-LN row above is **survivor-biased upward**.

> "Strong weight decay (0.33, which is 10× the baseline.) suppresses Pre-LN divergence." — Fig. 10
> caption

Two cheap mitigations the paper isolates: **weight decay** and **smaller initialisation variance**
both suppress the massive-activation mechanism; at the largest init variance tested the model
diverges outright. SCMD's `wd = 0.1` is on the protective side of this already.

## Caveats
- **Smallest model is 400M excluding embeddings — ~3–8× SCMD's tiers, and the mechanism is
  depth-driven.** The instability is *exponential accumulation of hidden-state variance across the
  residual stream*; SCMD has **4 + 6 = 10 layers**, versus the 24+ of a 400M decoder-only model. Ten
  layers of exponential accumulation is a much smaller number, so **this is a case where the honest
  answer is "demonstrated only at ≥400M and ≥24 layers"** and the expected benefit at SCMD's depth
  is unknown and plausibly small.
- **Decoder-only causal LM, 30B tokens single-epoch.** No encoder-decoder arm, and **no statement
  about where normalisation should sit in a cross-attention sub-layer** — which is the placement
  SCMD actually has to decide and which is under-reported everywhere.
- Adding Peri-LN costs two extra normalisation ops per sub-layer (throughput cost not reported here).
- The gains grow with scale (0.09 nats at 400M → 0.11 at 1.5B → 0.09 at 3.2B on loss, but 1.88 →
  2.84 → 1.87 on Avg.), so the trend is not cleanly monotone and does not extrapolate downward.
