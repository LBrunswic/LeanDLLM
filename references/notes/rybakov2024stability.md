# rybakov2024stability — Methods of Improving LLM Training Stability

Oleg Rybakov, Mike Chrzanowski, Peter Dykas, Jinze Xue, Ben Lanir (NVIDIA)
Preprint · arXiv:2410.16682 · fetched 2026-08-03 · `pdf/2410.16682.pdf`

## Substantiates
- **whitepaper §5.2 — attention normalisation.** The only head-to-head ablation of the seven
  candidate logit-control mechanisms (σReparam, soft temperature, soft-capping, soft-clipping,
  LayerScale, QK-norm, QKV-norm) under one recipe, reporting **both** the divergence learning rate
  **and** the perplexity at a *benign* learning rate.
- **R9** — it prices **logit soft-capping** specifically, which is one of the mechanisms SCMD could
  use on the joint `[vocab ; pointer]` softmax.

## Verified quotes

> "we use a small language model with 830M parameters and experiment with higher learning rates to
> force models to diverge, as in Wortsman et al. (2024)." — abstract

> "We show that two methods 1) layer normalization after QKV layer (without pre normalization); 2)
> combination of QK layer normalization together with softmax capping, allow to increase learning
> rate by 1.5x (without model divergence) in comparison to a method based on QK layer normalization
> only" — §1

### Table 4 — perplexity at the *normal* learning rate 3.0e-4, 0.2T tokens, CI ±0.1 at 95%

| bf16 baseline | soft cap | QKV norm | QK norm cap | QK norm | QK FC norm |
|---|---|---|---|---|---|
| 11.19 | 11.24 | **10.85** | 11.00 | **10.84** | 10.87 |

> "We show that model with soft cap has no significant perplexity difference with the bf16 baseline
> model. We observe significant perplexity improvements with QKV norm, QK norm cap, QK norm, QK FC
> norm models in comparison to the bf16 baseline model." — §5

**Two findings SCMD should take literally.**

1. **QK-norm improves perplexity by 0.35 (11.19 → 10.84) at LR 3e-4, which is exactly SCMD's
   main-tier peak LR.** The usual argument against adding QK-norm to a small model is "we are not
   training at a divergent learning rate so we do not need the stabiliser". This table says QK-norm
   is not only a stabiliser — it is worth 3× the reported confidence interval on quality in a
   perfectly stable run.
2. **Logit soft-capping buys nothing on quality** (11.24 vs 11.19 baseline, i.e. inside the ±0.1
   CI, and nominally worse). Soft-capping is a *bound*, not a *calibration*. For R9 this is the key
   negative: capping the joint softmax's logits will not make a bilinear pointer branch and a tied
   vocab branch commensurate — it will only stop whichever branch is larger from running away. The
   scale mismatch has to be fixed at initialisation or by per-branch normalisation.

> "Layer normalization after QK, Proj and FC2 layers in method QK FC norm ... does not improve model
> stability in comparison to QK norm and soft cap. Even though QK FC norm normalizes the outputs of
> all linear layers, where we observed output magnitude explosion ... it makes no difference in
> comparison to QK norm method. It suggests that the main reason for divergence is in QK layers." — §5

**Normalising more places does not help.** The attention logits are the whole story — which is a
useful negative for SCMD, because it says the cheapest intervention (two RMSNorms inside attention)
captures essentially all of the available stability, and further normalisation is dead weight.

Divergence thresholds (§5): soft cap and QK norm are the most stable baselines, both diverging at
LR 60e-3; σReparam and LayerScale diverge at 40e-3; soft clip and plain soft cap at 20e-3.

## Caveats
- **830M decoder-only GPT with 24 layers, rotary positions, Megatron, 0.2T tokens single-epoch.**
  That is 6–18× SCMD's size and 6,000× its unique-token count. The *stability* half of the paper is
  studied at deliberately divergent learning rates (up to 60e-3) that SCMD will never use.
- The **perplexity** half (Table 4) is the transferable half, because it is measured at LR 3e-4 —
  but it is a **single seed per configuration** with only a stated ±0.1 CI and no seed replicates,
  so a 0.35 improvement is suggestive rather than the multi-seed evidence `zhao2026stilltransfer`
  demands. (`zhao2026stilltransfer` independently finds QK-Norm significant at 1.2B with 3 seeds,
  which is the corroboration that makes this credible.)
- **No encoder-decoder and no cross-attention arm.** Whether QK-norm on a *cross*-attention with a
  5,248-key memory behaves like QK-norm on self-attention is untested anywhere found.
- "QK norm" here means **LayerNorm after the Q and K projections**, not `henry2020qknorm`'s ℓ₂
  normalisation with a learned scalar. The two are different operations sharing a name.
- The QKV-norm variant **removes pre-normalisation** from the attention branch, which is a larger
  architectural change than it sounds and interacts with whatever normalisation placement SCMD
  chooses (see `kim2025perilin`).
