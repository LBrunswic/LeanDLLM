# andreyev2024eoss — Edge of Stochastic Stability: Revisiting the Edge of Stability for SGD

Arseniy Andreyev, Pierfrancesco Beneventano
submitted 29 Dec 2024 · arXiv:2412.20553v5 [cs.LG] 29 Dec 2025 (quoted version) ·
fetched 2026-09-17 · `pdf/2412.20553.pdf`

*(Added 2026-09-17, P17 Phase 0/0b/0c follow-up literature review. The direct mini-batch/SGD
extension of `cohen2021eos` (already in the library) — the bridge paper between the "classical"
full-batch Edge-of-Stability literature and the mini-batch-stochastic setting SCMD actually trains
under.)*

## Substantiates

- **Explains why Phase 0b/0c's SLQ-measured `mass_above_adam_cutoff` can be tiny (~1e-7, nowhere
  near the edge=0.7 threshold) while raw λ_max/threshold ratios sit at 1.8-3.4x.** `cohen2021eos`'s
  2/η result is proven for FULL-BATCH gradient descent; this paper shows mini-batch SGD instead
  stabilizes *Batch Sharpness* (the expected directional curvature along the stochastic gradient
  itself) at 2/η, with the FULL Hessian's λ_max generally suppressed BELOW that — "λ_max ... is
  generally smaller than Batch Sharpness". That is a direct, literature-level account of the same
  qualitative pattern Phase 0b's SLQ found: an outlier top eigenvalue above the naive Adam
  threshold, but negligible spectral MASS there, because the quantity mini-batch training actually
  self-regulates is not the one `cohen2021eos`'s full-batch result names.
- **States the mechanism as a stability EQUATION, not just an empirical regularity** — batch
  sharpness self-stabilizes at 2/η through the same discretization-instability argument as
  full-batch EoS, giving a name and a precedent for treating Phase 0c's forthcoming curvature
  cross-checks as evidence about batch sharpness specifically, not the full Hessian.

## Verified quotes

> "Recent findings by Cohen et al. [1] demonstrate that when training neural networks using
> full-batch gradient descent with step size η, the largest eigenvalue λmax of the full-batch
> Hessian consistently stabilizes around 2/η." — Abstract

> "We show that mini-batch Stochastic Gradient Descent (SGD) trains in a different regime, which we
> term Edge of Stochastic Stability (EoSS). In this regime, what stabilizes at 2/η is Batch
> Sharpness: the expected directional curvature of mini-batch Hessians along their corresponding
> stochastic gradients. As a consequence, λmax —which is generally smaller than Batch
> Sharpness—is suppressed, aligning with the long-standing empirical observation that smaller
> batches and larger step sizes favor flatter minima." — Abstract

## Caveats

- Analysis is for plain SGD, not Adam; SCMD's preconditioned per-coordinate step size (the same
  reason `malladi2022adamsde`'s 38/η rather than 2/η threshold is what Phase 0b/0c's SLQ reads
  against) means "Batch Sharpness at 2/η" is the SGD-specific form of a result our own threshold
  computation already generalizes to Adam via `cohen2022adaptive`. Cited for the MECHANISM
  (full-Hessian λ_max is not what mini-batch training regulates) rather than for the literal 2/η
  constant.
- Recent preprint (December 2024), not yet a refereed venue as of this note; treated as a strong,
  directly-relevant mechanism precedent rather than an established textbook result.

Quotes re-derive with: `pdftotext -q references/pdf/2412.20553.pdf - | grep -n '<phrase>'`.
