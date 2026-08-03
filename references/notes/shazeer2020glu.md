# shazeer2020glu — GLU Variants Improve Transformer

Noam Shazeer (Google)
arXiv:2002.05202 · fetched 2026-08-03 · `pdf/2002.05202.pdf`

## Substantiates
- **whitepaper §5.2 — the MLP.** SCMD specifies "MLP 4× d with GELU". This is the paper that says
  what a param-matched swap to GEGLU is worth, **measured on an encoder-decoder trained with a
  denoising objective**, which is the closest published setting to SCMD's.
- **§5.4 parameter accounting** — it is also the source of the 2/3 rule, i.e. of what "same params"
  has to mean for the comparison to be honest.

## Verified quotes

> "All of these layers have three weight matrices, as opposed to two for the original FFN. To keep
> the number of parameters and the amount of computation constant, we reduce the number of hidden
> units dff (the second dimension of W and V and the first dimension of W2) by a factor of 3 2 when
> comparing these layers to the original two-matrix version." — §2

(`3 2` is `pdftotext`'s rendering of the stacked fraction **⅔**.) This is the bookkeeping rule the
brief asks for: a GLU MLP has **3** matrices, so `d_ff` must drop to **⅔** for a param-matched
comparison. The paper does exactly that:

> "The encoder and decoder each consist of 12 layers, with dmodel = 768. For the attention layers,
> h = 12 and dk = dv = 64. The FFN layers have hidden size dff = 3072. As we describe above, for
> the GLU-variant-based FFN layers, which have thee weight matrices instead of two, we reduce the
> hidden layer to dff = 2048, so as to maintain the same parameter and operation counts as the base
> model." — §3.1

3072 → 2048 is exactly ⅔. **Arithmetic for SCMD**: pilot-40M has `d_model = 512`, `MLP 4×` →
`d_ff = 2048`, i.e. `2 × 512 × 2048 = 2.097M` MLP params per layer. A param-matched GEGLU uses
`d_ff = 2048 × 2/3 = 1365` (round to a multiple of 64 → **1344** or **1408**), giving
`3 × 512 × 1365 = 2.097M`. Identical. main-150M: `d_model = 768`, `d_ff 3072 → 2048`, which is
literally this paper's configuration.

### Table 1 — heldout-set log-perplexity, span-filling on C4, all rows param- and compute-matched

| FFN variant | 65,536 steps (std over 4 runs) | 524,288 steps |
|---|---|---|
| FFN_ReLU (baseline) | 1.997 (0.005) | 1.677 |
| **FFN_GELU** | **1.983 (0.005)** | **1.679** |
| FFN_Swish | 1.994 (0.003) | 1.683 |
| FFN_GLU | 1.982 (0.006) | 1.663 |
| FFN_Bilinear | 1.960 (0.005) | 1.648 |
| **FFN_GEGLU** | **1.942 (0.004)** | **1.633** |
| FFN_SwiGLU | 1.944 (0.010) | 1.636 |
| FFN_ReGLU | 1.953 (0.003) | 1.645 |

> "The GEGLU and SwiGLU variants produce the best perplexities." — §3.2

**GELU → GEGLU is 1.983 → 1.942 = 0.041 log-perplexity early and 1.679 → 1.633 = 0.046 final, at
identical parameter and operation count, against an inter-run std of 0.004–0.005** — i.e. roughly
**9σ**. It independently reproduces `narang2021modifications`'s Table 1 (2.179 → 2.130 = 0.049) in
the same codebase family, which is the one caveat: same authors, same Mesh-TF stack.

Note also `FFN_Bilinear` (1.960 / 1.648) — a GLU with **no nonlinearity on the gate at all** beats
GELU. Most of the gain is the *multiplicative gating*, not the choice of activation.

> "Our main departure from [Raffel et al., 2019] is that we use no dropout during pre-training. We
> find this to produce superior results." — §3.2

## Caveats
- **223M encoder-decoder, single-epoch C4, Adafactor + inverse-sqrt LR.** SCMD is 47M/145M, AdamW +
  cosine, and repeats 31.6M tokens 100×. The effect is measured at ~4.7× SCMD's main-tier size.
- **The objective is span-filling with an AR decoder**, not `1/t`-weighted absorbing-state masked
  diffusion over a joint `[vocab ; pointer]` softmax. The MLP is architecture-agnostic, so this is
  the mildest of the caveats, but the *magnitude* of the gain under a diffusion loss is untested.
- **"no dropout during pre-training" is a single-epoch finding and must not be carried across.**
  SCMD's 100-epoch repetition regime is exactly where dropout earns its keep; the current spec's
  0.0 encoder / 0.1 decoder should be decided on lane-D evidence, not on this sentence.
- The paper offers **no explanation** — it closes with "We offer no explanation as to why these
  architectures seem to work" — so there is no mechanism to reason from about whether the gain
  scales down to 47M.
- Shazeer's own numbers and `narang2021modifications`'s are **not independent**: same lab, same
  codebase, same baseline. Treat them as one measurement replicated, not two.
