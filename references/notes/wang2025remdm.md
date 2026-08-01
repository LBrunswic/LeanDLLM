# wang2025remdm — Remasking Discrete Diffusion Models with Inference-Time Scaling

Guanghan Wang, Yair Schiff, Subham Sekhar Sahoo, Volodymyr Kuleshov · Cornell Tech
arXiv:2503.00307 · fetched 2026-08-01 · `pdf/2503.00307.pdf`

## Substantiates
- **whitepaper claim C3 and §6 — the repair loop's sampler.** SCMD re-masks a verifier-identified
  span and re-denoises. This paper is the principled version of that operation: a remasking backward
  process derived from the diffusion model itself rather than bolted onto the sampler.
- **§6 sampling** — an alternative to confidence-ordered unmasking that does not have to be
  monotone. Same group as `sahoo2024mdlm`, whose parameterisation §6 adopts, so the two compose.

## Verified quotes
> "the fundamental ability to iteratively refine outputs. Once a discrete token is unmasked, it cannot" — §1

be revised. That is the property SCMD's repair loop needs and vanilla MDLM does not have.

> "by introducing the remasking diffusion model (ReMDM) sampler, a method that" — abstract

> "derived from a discrete diffusion model with a custom remasking backward process." — abstract

> "Here, we address the inability of masked diffusion models to perform iterative refinement by
> introducing a new sampler that supports remasking during generation." — §1

> "We augment the sampler with components that range from
> nucleus sampling to remasking schedules, significantly boosting performance." — §1

> "Our family of masked diffusion processes allow for more flexible generation with remasking" — Figure 1

> "Such mistakes can be corrected by remasking samplers." — Figure 1

## Caveats
- **It is a sampler, and `yu2026revise` argues a sampler is not sufficient.** Read the two together:
  ReMDM supplies a principled remasking process, and `yu2026revise` reports that a base MDLM handed
  such a process exhibits *preservation bias* and needs sampler-matched post-training before the
  process pays off. Adopting ReMDM's schedule at S10 does not by itself discharge C3.
- **SCMD's remasking is verifier-driven, not schedule-driven.** ReMDM chooses what to remask from
  model-internal signals (confidence, a schedule); SCMD chooses it from Lean's error position, which
  is external ground truth. The two are complementary rather than substitutes — the ReMDM machinery
  is the right reference for *how* to re-enter the reverse process without breaking the
  parameterisation, not for *what* to remask.
- **The `1/t` weighting interaction is unmeasured here.** §6 weights the loss `1/t`, so re-entering
  the reverse process at a low `t` weights the re-denoised span 1000× in training terms. Whether a
  remasking schedule interacts badly with that weighting is not something this paper measures, and
  it is R8's signature if it does. Not in §10's risk table.
