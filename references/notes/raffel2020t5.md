# raffel2020t5 — Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer

Colin Raffel, Noam Shazeer, Adam Roberts, Katherine Lee, Sharan Narang, Michael Matena,
Yanqi Zhou, Wei Li, Peter J. Liu
JMLR 21(140), 2020 · arXiv:1910.10683 · fetched 2026-08-03 · `pdf/1910.10683.pdf`

## Substantiates
- **whitepaper §5.1/§5.2 — the encoder-decoder itself.** T5 is the canonical from-scratch
  encoder-decoder with a denoising objective, and SCMD departs from it on four architecture lines
  without recording that it is departing: T5 uses **no LayerNorm bias**, **relative position
  biases** rather than learned absolute tables, **ReLU** rather than GELU, and **head_dim 64 with
  d_model 768** (which SCMD's `main-150M` matches).
- **§5.2 depth.** §3.2.4 contains a clean **iso-parameter depth comparison inside an
  encoder-decoder trained on a denoising objective** — the exact combination `liu2024mobilellm`
  (decoder-only, AR) cannot supply and that `narang2021modifications` reports only as a flat curve.
- **R4 — matched baselines.** §3.2.2 is the standard argument for why "parameter-matched" and
  "compute-matched" cannot both hold between an encoder-decoder and a decoder-only model. It is
  the reason SCMD's R4 design (keep the encoder, flip `causal=True`) is the *right* construction:
  it is the only one that is matched on both axes at once.

## Verified quotes

> "We use a simplified version of layer normalization where the activations are only rescaled and
> no additive bias is applied." — §2.1

> "The output of the final decoder block is fed into a dense layer with a softmax output, whose
> weights are shared with the input embedding matrix." — §2.1

> "our model is roughly equivalent to the original Transformer proposed by Vaswani et al. (2017)
> with the exception of removing the Layer Norm bias, placing the layer normalization outside the
> residual path, and using a different position embedding scheme." — §2.1

> "an encoder-decoder model with L layers in the encoder and L layers in the decoder has
> approximately the same number of parameters as a language model with 2L layers. However, the
> same L + L encoder-decoder model will have approximately the same computational cost as a
> language model with only L layers." — §3.2.2

> "For all tasks, the encoder-decoder architecture with the denoising objective performed best.
> This variant has the highest parameter count (2P ) but the same computational cost as the P
> -parameter decoder-only models. Surprisingly, we found that sharing parameters across the
> encoder and decoder performed nearly as well." — §3.2.4

> "In contrast, halving the number of layers in [page break] the encoder and decoder stacks
> significantly hurt performance." — §3.2.4

> "both the encoder and decoder consist of 12 blocks … The 'key' and 'value' matrices of all
> attention mechanisms have an inner dimensionality of dkv = 64 and all attention mechanisms have
> 12 heads. All other sub-layers and embeddings have a dimensionality of dmodel = 768. In total,
> this results in a model with about 220 million parameters." — §3.1.1

### Table 2 — architecture comparison, denoising objective (all trained identically)

| Architecture | Params | Cost | GLUE | SQuAD | SGLUE |
|---|---|---|---|---|---|
| Encoder-decoder (12+12) | 2P | M | **83.28** | **80.88** | **71.36** |
| **Enc-dec, shared** (12+12, tied stacks) | **P** | M | **82.81** | 80.63 | 70.73 |
| **Enc-dec, 6 layers** (6+6) | **P** | M/2 | **80.88** | 77.59 | 68.42 |
| Language model (decoder-only) | P | M | 74.70 | 61.14 | 55.02 |
| Prefix LM | P | M | 81.82 | 78.94 | 68.11 |

**Rows 2 and 3 are the SCMD-relevant pair, and they are iso-parameter.** Both have `P`
parameters. The 12+12 model with *tied* encoder and decoder stacks scores **82.81 GLUE**; the
6+6 model with *untied* stacks scores **80.88**. **Depth is worth 1.93 GLUE points more than
parameter independence, at a fixed parameter budget, on a denoising objective, at ~110M
parameters per stack.** Row 3 is also the only one at `M/2` cost, so the deeper model is not free
— but the comparison SCMD faces at P4 (spend the budget on layers or on width/independence) is
answered here in depth's favour.

## Caveats
- **The decoder is causal and the objective is span corruption over 34B tokens, single-pass.**
  SCMD's decoder is bidirectional, its objective is absorbing-state masked diffusion, and its
  corpus is 31.6M tokens repeated 100×. Span corruption itself is out of this note's scope
  (see the Tier G.3 entries).
- **Scale.** The baseline is 220M — 1.5× `main-150M` and 4.7× `pilot-40M`. The architecture
  comparison is run only at that one size, and `tay2022scale` (the same lab, same codebase) later
  showed that *scaling strategies do not transfer across compute regions*, so this table should be
  read as an existence proof about depth, not a coefficient.
- **`dkv = 64` with `dmodel = 768` and 12 heads means T5-Base's attention is *wider* than its
  residual** (12 × 64 = 768 here, but T5-Small uses 8 × 32 = 256 against `dmodel = 512`). SCMD's
  `pilot-40M` uses 8 × 64 = 512 = `d_model`. T5 does not defend either choice.
- **The Layer Norm bias removal was never ablated in this paper** — it is stated as a design
  decision in §2.1. Its justification arrives independently as `zhang2019rmsnorm`.

## What it settles for SCMD
1. **Question (b) has an encoder-decoder answer, and it is "depth".** 1.93 GLUE at fixed
   parameters, in the closest published setting to SCMD's stack layout.
2. **Tying is T5's default too** — "shared with the input embedding matrix" — so SCMD's tied vocab
   head is the canonical choice for this architecture family, not an economy measure.
3. **A cheap unexplored option for P4:** *sharing parameters between the encoder and the decoder*
   costs 0.47 GLUE and halves the non-embedding parameters. For SCMD this is more interesting than
   for T5, because SCMD is **data-constrained** (100 epochs of 31.6M tokens), where halving the
   parameter count at constant depth is a regularisation lever, not just a memory one. Nothing in
   the library measures stack sharing in a data-constrained regime — it is an open question, not a
   recommendation.
