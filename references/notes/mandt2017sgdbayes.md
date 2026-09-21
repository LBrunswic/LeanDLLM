# mandt2017sgdbayes — Stochastic Gradient Descent as Approximate Bayesian Inference

Stephan Mandt (Columbia), Matthew D. Hoffman (Adobe), David M. Blei (Columbia)
JMLR 18 (2017) 1-35 · arXiv:1704.04289v2 · fetched 2026-09-17 · `pdf/1704.04289.pdf`

*(Added 2026-09-17, P17 Phase 0/0b/0c follow-up: the maintainer asked for a literature review of
the stochastic-to-classical transition as LR decreases. This is the canonical result behind the
"noise floor" reading in `doc/p17-langevin-eos-literature.md` — constant-LR SGD does not converge,
it circulates around a stationary distribution whose width is set by η.)*

## Substantiates

- **The mechanism behind the branch-held-out-loss ordering (0.3x < 0.1x < 1x < 3x, Phase 0b/0c).**
  Constant-step SGD is a time-homogeneous Markov chain with a non-degenerate stationary
  distribution — not a sequence converging to a point. Its variance (the "noise ball" radius) is
  what a lower constant multiplier shrinks, which is the textbook reading of why a smaller-η
  branch ends lower after a fixed number of steps: not a slower walk toward the same floor, a
  smaller floor.
- **The Langevin-dynamics precedent the "stochastic" half of the phase transition is named for.**
  §4 quantifies the *finite-LR approximation error* of Langevin Dynamics against the ideal
  continuous-time diffusion — the same "how well does a diffusion picture describe discrete SGD
  at this η" question Phase 0c's (m, n) grid answers empirically via `gammaD` rather than
  analytically.

## Verified quotes

> "Stochastic Gradient Descent with a constant learning rate (constant SGD) simulates a Markov
> chain with a stationary distribution. With this perspective, we derive several new results. (1)
> We show that constant SGD can be used as an approximate Bayesian posterior inference algorithm.
> Specifically, we show how to adjust the tuning parameters of constant SGD to best match the
> stationary distribution to a posterior, minimizing the Kullback-Leibler divergence between these
> two distributions." — Abstract

> "(4) We analyze stochastic-gradient MCMC algorithms. For Stochastic-Gradient Langevin Dynamics
> and Stochastic-Gradient Fisher Scoring, we quantify the approximation errors due to finite
> learning rates." — Abstract

## Caveats

- The stationary-distribution picture assumes the chain has *settled* — i.e. is already in the
  regime our `S` (pairwise replica distance) measures as diffusive. It is not itself evidence
  about *when* that regime is reached from a given checkpoint; it describes the destination, not
  the approach, which is what `gammaD(m, n)` is for.
- Convex / locally-quadratic loss throughout; no claim about the edge-of-stability curvature
  regime (`cohen2021eos`, `cohen2022adaptive`) that governs whether the local quadratic
  approximation itself stays valid at the tested η.

Quotes re-derive with: `pdftotext -q references/pdf/1704.04289.pdf - | grep -n '<phrase>'`.
