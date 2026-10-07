# litman2026originofeos — The Origin of Edge of Stability

Elon Litman (Stanford)
arXiv:2604.20446v1 [cs.LG] 22 Apr 2026 · fetched 2026-09-17 · `pdf/2604.20446.pdf`

*(Added 2026-09-17, P17 Phase 0/0b/0c follow-up literature review — stochastic-to-classical
transition as LR decreases.)*

## Substantiates

- **A first-principles mechanism for WHY the edge-of-stability threshold (2/η for GD, 38/η for
  Adam at β1=0.9 — `cohen2021eos`, `cohen2022adaptive`, and the number Phase 0b/0c's SLQ mass
  computation reads against) is a FORCED attractor rather than a coincidence.** Prior EoS accounts
  establish self-regulation once near the edge; this paper derives a step recurrence and a
  telescoping loss-change formula that force curvature toward 2/η from arbitrary initialization,
  giving the discretization-stability side of the phase transition a derivation rather than only an
  empirical regularity.
- **Independent theoretical grounding for reading a small `mass_above_adam_cutoff` (Phase 0b's SLQ,
  ~1e-7 at the shipped peak LR) as "genuinely below the forcing threshold" rather than "an artifact
  of an unconverged estimator"**: if curvature is mechanically FORCED toward the threshold rather
  than merely fluctuating near it, a measurement that reads far below it is informative about the
  actual dynamical regime, not sampling noise.

## Verified quotes

> "Full-batch gradient descent on neural networks drives the largest Hessian eigenvalue to the
> threshold 2/𝜂, where 𝜂 is the learning rate. This phenomenon, the Edge of Stability, has resisted
> a unified explanation: existing accounts establish self-regulation near the edge but do not
> explain why the trajectory is forced toward 2/𝜂 from arbitrary initialization." — Abstract

## Caveats

- **Single-author preprint, 2026-04, not yet at a refereed venue as of this note** — held for the
  mechanism, not as an established result, matching how `references/INDEX.md`'s Tier G.6 already
  flags its own unrefereed 2026 entries.
- Full-batch gradient descent, not mini-batch SGD/Adam. `andreyev2024eoss` is the extension to the
  mini-batch setting SCMD actually trains under; this paper's forcing argument has not itself been
  shown to transfer to Batch Sharpness rather than the full-batch Hessian's λmax.

Quotes re-derive with: `pdftotext -q references/pdf/2604.20446.pdf - | grep -n '<phrase>'`.
