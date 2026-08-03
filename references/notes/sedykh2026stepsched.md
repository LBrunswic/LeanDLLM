# sedykh2026stepsched — Not All Denoising Steps Are Equal: Model Scheduling for Faster Masked Diffusion Language Models

Ivan Sedykh, Nikita Sorokin, Valentin Malykh
arXiv:2604.02340 · fetched 2026-08-03 · `pdf/2604.02340.pdf`

## Substantiates
- **whitepaper §8.1 sampling — the 32/64-step budget.** Answers "where in the trajectory do steps
  actually matter?", which is the prerequisite for choosing a *non-uniform* step grid rather than
  cutting the count.
- **R8** — a per-`t` sensitivity profile measured directly on OpenWebText/LM1B MDLMs.

## Verified quotes
> "Across models trained on OpenWebText and LM1B, we show that early and late denoising steps are
> substantially more robust to such replacement than middle steps, enabling up to a 17% reduction in
> FLOPs with only modest degradation in generative perplexity under both unconditional and
> prefix-conditional generation, while preserving sample diversity." — abstract

> "We support these findings with a step-importance analysis based on loss and KL divergence between
> small and large models across timesteps, as well as an exhaustive search over coarse step segments,
> both of which identify the middle of the diffusion trajectory as most sensitive consistently across
> datasets." — abstract

> "Replacing steps in the middle of the trajectory (2nd/3rd quarters) yields the worst perplexity,
> while the sandwich schedule performs best, closely followed by placing all light steps in the first
> quarter. These results indicate that denoising steps are not equally important for masked diffusion
> generation." — §2.2

> "The best schedules consistently place light segments near the beginning and end of the trajectory,
> while the worst schedules place light segments predominantly in the middle. ... Middle segments
> appear disproportionately often in the worst schedules, confirming that mid-trajectory steps are the
> most sensitive to replacement." — §3.3

> "We compare light and heavy models on the same corrupted inputs at each timestep and measure their
> disagreement via differences in masked-token cross-entropy and token-level KL divergence. Both
> measures exhibit a clear peak in the middle of the trajectory" — §2.2

> "spreading cheaper steps across both ends of the trajectory tends to be preferable to concentrating
> them in the middle" — §3.3

**What SCMD should take from this.** The claim is *not* "use fewer steps"; it is that the information
content of a denoise step is **unimodal in `t`, peaking in the middle**. Two consequences:

1. A non-uniform step grid should put **more** steps in the middle of the trajectory. MD4's cosine
   grid `t(i) = cos(π/2·(1 − i/T))` moves steps toward *early* generation (high mask fraction);
   this paper says the middle is where the model and its cheap approximation disagree most. The two
   are not the same recommendation, and SCMD should measure its own `loss_by_t` before choosing
   (`dieleman2022cdcd`'s "constant rate of uncertainty decrease" is the criterion that reconciles them).
2. **`loss_by_t` and a KL-between-checkpoints profile are the right R8 detectors** — this paper uses
   exactly those two and finds they agree. SCMD already logs the first.

## Caveats
- **The intervention studied is swapping in a *smaller model* at some steps, not deleting steps.** The
  conclusion "middle steps matter most" is measured through that lens; it is evidence about where the
  model's capacity is used, and only indirectly about where to place sampling steps.
- Measured on OpenWebText and LM1B MDLMs at the usual GPT-2 small/medium scale, by **generative
  perplexity** — not by task success and not at 47M.
- The 17% FLOPs saving requires *training and holding two models*. Irrelevant for SCMD's single-GPU
  budget; only the step-importance profile transfers.
- Prefix-conditional generation is included, which is closer to SCMD's setting than unconditional —
  but the conditioning there is a clean text prefix, not a 5,248-position cross-attention memory.
- Preprint; no venue as of fetch.
