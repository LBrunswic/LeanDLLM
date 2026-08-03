# zhao2026stilltransfer — Most Transformer Modifications Still Do Not Transfer at 1–3B: A 2020–2026 Update to Narang et al. (2021) with Downstream Evaluation and a Noise Floor

Yang Zhao, Jiahao Lu, Bin Huang, Guhua Zhang, Jie Zhou (Tencent)
Preprint · arXiv:2605.20798 · fetched 2026-08-03 · `pdf/2605.20798.pdf`

## Substantiates
- **whitepaper §5.2** — it prices the *post-2021* architecture catalogue (QK-Norm, softmax
  variants, sandwich/hybrid norm, value-residual, GeGLU) under one recipe, and finds almost all of
  it is noise. It is the direct rebuttal to adopting a modification because a paper reported a gain.
- **R4** — its methodology section is the strongest available argument for SCMD's decision to gate
  on **verified pass@1 rather than loss**.

## Verified quotes

> "The central finding reproduces theirs at this curated set: most modifications do not transfer.
> Of the 20 modifications, only two clear Bonferroni correction at 1.2B; one of those two further
> fails to train stably at 3B under the shared recipe." — abstract

> "We also find that the loss–downstream gap reported by Tay et al. (2023) enlarges several-fold
> for attention-output modifications: two significant failures converge to within 2–3% of baseline
> validation loss yet drop 6–16 CLIMB-points." — abstract

> "Sigmoid Attention's validation loss is only 2.4% above baseline and SSMax's only 3.0%, yet their
> CLIMB accuracies drop by 16 and 6 percentage points. A loss-only ranking would place both near
> baseline." — §1

**This is the load-bearing finding for R4.** A 2–3% loss difference concealed a 6–16 point
downstream collapse. SCMD's kill gate is verified pass@1, not held-out NELBO — and this paper says
that is the *only* defensible choice, because an architecture change can move loss and downstream
performance in opposite directions by a large margin. Conversely: SCMD should **not** substitute
`loss_by_t` or validation NELBO for the R4 comparison, however tempting the cost saving.

> "we establish a baseline noise floor by running three independent seeds each of the baseline and
> the strongest modification, and adopt the seed-level distribution as the significance threshold"
> — §1

The measured floor is **σ_baseline = 0.00208** on CLIMB-avg (3 seeds: 0.4820, 0.4815, 0.4853, mean
0.4829). Every claimed effect is reported as `z = Δ/σ_base`. **SCMD's R4 arm has no stated noise
floor.** A single-seed diffusion-vs-AR pass@1 comparison cannot distinguish a real win from seed
variance, and this paper's whole contribution is that at 1.2B that distinction eliminated 18 of 20
candidate improvements.

**Of the 20 post-2021 modifications, QK-Norm is one of the two Bonferroni survivors** (CLIMB-avg
0.4882, Δ = +0.005, z = +2.51; per-method 3-seed Welch's t = +4.39, p = 0.015), and it is the one
that **also trains stably at 3B** — the other survivor (Softpick) diverged to NaN on all three
seeds in a 2800–3500 step window. Notably **GeGLU alone falls inside the baseline bootstrap 95%
interval (|z| < 2)** at 1.2B on downstream, as do QK-Norm + GeGLU, Gated + QK-Norm, Softmax-Cap,
Selective + QK-Norm and Value-Residual.

> "A 1.2B-significant gain therefore does not automatically imply 1–3B deployability." — §1

## Caveats
- **1.2B and 3B, Llama-style decoder-only, CLIMB-Mix-400B, single-epoch.** SCMD is 47M/145M,
  encoder-decoder, masked diffusion, 31.6M tokens × 100 epochs. This is **20–60× SCMD's scale** —
  the *opposite* extrapolation direction from most of this lane, and its "does not transfer"
  verdicts are therefore weak evidence about 47M. A modification can be real at 200M and vanish at
  1.2B (the GeGLU case is exactly that: 8σ in `shazeer2020glu` at 223M on loss, within noise here
  at 1.2B on downstream) — the disagreement may be scale, may be metric, may be architecture, and
  the paper does not disentangle them.
- **The metric change is itself a confound.** Narang measured held-out loss; this paper measures
  CLIMB-12 accuracy. "Does not transfer" here sometimes means "the effect was real on loss and does
  not show on downstream", which is a different claim from "the effect was noise".
- **The modification set is disjoint from Narang's by construction** and is not claimed to be
  random or exhaustive — so "most do not transfer" is a statement about a curated 20, not a law.
- Nothing here is about diffusion, encoder-decoder, cross-attention, or two-source output heads.
  Its value to SCMD is **methodological**, not architectural.
- Preprint; the 3B arm has 13 attempted / 10 completing runs, so its cross-scale filter rests on a
  small sample.
