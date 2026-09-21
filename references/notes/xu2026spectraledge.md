# xu2026spectraledge — Spectral Edge Dynamics: An Analytical-Empirical Study of Phase Transitions in Neural Network Training

Yongzhong Xu
arXiv:2603.28964v3 [cs.LG] 7 May 2026 (v1: 30 Mar 2026) · fetched 2026-09-17 ·
`pdf/2603.28964.pdf`

*(Added 2026-09-17, P17 Phase 0/0b/0c follow-up literature review. Found searching the literal
phrase "phase transition" against neural-network training dynamics — the closest match to the
maintainer's own framing of the stochastic-to-classical crossover, though the mechanism it
analyzes (grokking, rolling-window spectral gaps) is a different phenomenon from Phase 0c's
per-LR diffusion/drift split.)*

## Substantiates

- **An explicit, named "adiabatic parameter" for classifying a training regime as fast-relaxing vs
  transitional vs unstable** — `A = ||K̇||/(ηg²)`, with `A << 1` in stable plateaus and `A ~ 1`
  during a phase transition. Structurally the same KIND of object as Phase 0c's `gammaD(m, n)`:
  both are ratios that classify a regime rather than raw magnitudes, and both are read against
  fixed reference values (this paper's `A ~ 1`; our `classical_beta = 0.3` / diffusive `~1`).
- **States explicitly that the optimizer changes which spectral modes are active** ("Muon drives
  k* = 1 while AdamW gives k* = 2 on the same TinyStories 51M model") — a citable precedent for
  treating the optimizer choice (AdamW vs the Muon-hybrid arm `[S16.thresholds]`'s
  `phase2_admission.muon_hybrid` trigger already considers) as changing the EFFECTIVE dimensionality
  of the regime being measured, not just its speed.

## Verified quotes

> "We develop the analytical machinery for the spectral edge phenomena observed across earlier
> work: gap dynamics equations, a spectral loss decomposition, and an adiabatic parameter for
> training stability. Phase transitions, grokking, and feature circuit formation are described as
> consequences of the spectral gap structure of rolling-window parameter updates, with the
> architecture entering only through NTK eigenvalues and Hessian curvatures." — Abstract

## Caveats

- **Single-author preprint, 2026-03/05, not yet at a refereed venue** — the weakest-provenance
  entry in this review, included only because its phrase-level framing ("phase transitions ...
  neural network training") is the closest literal match to the question asked, and because the
  adiabatic-parameter STRUCTURE (a dimensionless ratio classifying a regime) is a useful pattern
  independent of whether this paper's specific claims replicate.
- **Different phenomenon from Phase 0c's measurement.** This paper's "phase transition" is
  grokking / feature-circuit formation over the course of training (a transition in TIME at
  roughly fixed hyperparameters), verified on small algorithmic/toy tasks (modular arithmetic,
  Dyck-1, SCAN) and one GPT-2-class model. Phase 0c's transition is in the LEARNING RATE at a
  roughly fixed point in training (one checkpoint, branched at different constant η). Citing this
  paper is NOT a claim that SCMD's pilot pass@k curve should show grokking-like discontinuities —
  it is cited for the adiabatic-parameter pattern only.
- No claim here is used to set or justify any Phase 0/0b/0c threshold; `classical_beta = 0.3` and
  `edge = 0.7` are Phase 0/0b's own pre-registered numbers, unrelated to this paper's `A ~ 1`.

Quotes re-derive with: `pdftotext -q references/pdf/2603.28964.pdf - | grep -n '<phrase>'`.
