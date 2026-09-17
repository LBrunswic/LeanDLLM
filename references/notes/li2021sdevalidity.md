# li2021sdevalidity — On the Validity of Modeling SGD with Stochastic Differential Equations (SDEs)

Zhiyuan Li, Sadhika Malladi, Sanjeev Arora (Princeton / IAS)
arXiv:2102.12470v2 [cs.LG] · fetched 2026-09-17 · `pdf/2102.12470.pdf`

*(Added 2026-09-17, P17 Phase 0/0b/0c follow-up literature review — stochastic-to-classical
transition as LR decreases. Same Arora/Malladi line as `malladi2022adamsde`, already in the
library; this is the earlier, more foundational paper on whether the diffusion picture is even
the right model at a given step size.)*

## Substantiates

- **The exact question Phase 0c's (m, n) grid was built to answer empirically.** The paper states
  plainly that formal justification for approximating SGD with an SDE "only applies to SGD with
  tiny LR" and that experimental verification is "computationally infeasible" by direct
  simulation — which is why they build a separate simulator (SVAG) rather than testing at the real
  η. Phase 0c's branch-replica design is a cheaper, more direct empirical substitute: instead of
  simulating the SDE and comparing, it measures whether the *discrete* trajectory's own spread
  statistic (`S`, `gammaD`) is consistent with ANY diffusive limit at all, at the shipped η.
- **Names the linear scaling rule** (Goyal et al. 2017, LR ∝ batch size) as the SDE approximation's
  "most famous implication" and derives a testable *necessary condition* for it to hold — directly
  relevant to any future dynamic/adaptive LR rule built on Phase 0c's fitted v(m), σ(m): a rule
  that assumes the SDE picture holds at m=1 needs this condition checked first, not assumed.

## Verified quotes

> "It is generally recognized that finite learning rate (LR), in contrast to infinitesimal LR, is
> important for good generalization in real-life deep nets. Most attempted explanations propose
> approximating finite-LR SGD with Itô Stochastic Differential Equations (SDEs), but formal
> justification for this approximation ... only applies to SGD with tiny LR. Experimental
> verification of the approximation appears computationally infeasible." — Abstract

## Caveats

- "Tiny LR" here is a mathematical limit (η → 0 at fixed noise covariance), not a claim about
  where our tested multipliers (0.01-3x peak) sit relative to it. Phase 0c's empirical
  `gammaD`/signal-fraction read is the substitute for the limit this paper says cannot be verified
  directly by simulation at realistic η.
- Convex/simple-landscape theory underlies the necessary condition; no claim transfers to SCMD's
  encoder-decoder diffusion-LM loss surface without the empirical check Phase 0c performs.

Quotes re-derive with: `pdftotext -q references/pdf/2102.12470.pdf - | grep -n '<phrase>'`.
