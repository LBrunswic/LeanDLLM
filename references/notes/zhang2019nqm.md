# zhang2019nqm — Which Algorithmic Choices Matter at Which Batch Sizes? Insights From a Noisy Quadratic Model

Guodong Zhang, Lala Li, Zachary Nado, James Martens, Sushant Sachdeva, George E. Dahl,
Christopher J. Shallue, Roger Grosse
NeurIPS 2019 · arXiv:1907.04164v1 · fetched 2026-09-17 · `pdf/1907.04164.pdf`

*(Added 2026-09-17, P17 Phase 0/0b/0c follow-up literature review. The single most mechanistically
relevant paper found: the Noisy Quadratic Model (NQM) is an exactly-solvable analytic model of the
same drift-plus-diffusion decomposition Phase 0c's `drift^2 = D - S/2` split estimates empirically.)*

## Substantiates

- **The NQM's closed-form loss curve is the theoretical object our `D(m, n) = drift^2 + diffusion`
  decomposition is the empirical shadow of.** On a quadratic loss with additive gradient noise, the
  NQM solves exactly for the expected loss trajectory under constant-step SGD, which decomposes
  into a deterministic (curvature-driven, "classical") term and a noise-floor ("stochastic") term
  set by the step size — the same two terms Phase 0c's `drift^2` and `S/2` estimate directly from
  branch replicas, without assuming a quadratic loss or fitting the NQM's parameters. The NQM gives
  the functional FORM Phase 0c's numbers could in principle be checked against.
- **Motivates why the m-only push toward lower LR eventually stops paying off.** The NQM predicts a
  *critical* batch/step-size scale past which further reduction yields diminishing returns — the
  analytic analogue of asking where `gammaD(m, n)` would plateau rather than keep climbing toward
  the fully classical exponent as m is pushed toward 0, which is exactly the open question Phase 0c
  was built to probe rather than assume.
- **Preconditioning (Adam, K-FAC) shifts the critical scale far above plain SGD's**, which is the
  first-principles reason SCMD's AdamW-trained branches should not be read against plain-SGD
  intuitions about where the stochastic/classical crossover sits.

## Verified quotes

> "Increasing the batch size is a popular way to speed up neural network training, but beyond some
> critical batch size, larger batch sizes yield diminishing returns. In this work, we study how the
> critical batch size changes based on properties of the optimization algorithm, including
> acceleration, preconditioning and averaging, through two different lenses: large scale
> experiments, and analysis of a simple noisy quadratic model (NQM)." — Abstract

> "We also demonstrate that the NQM captures many of the essential features of real neural network
> training, despite being drastically simpler to work with." — Abstract

## Caveats

- The NQM is a *quadratic* loss model; SCMD's loss surface is not quadratic, and Phase 0's own
  curvature diagnostics found the naive power-iteration estimate of the Hessian's top eigenvalue
  too noisy to trust (Phase 0's sanity-gate failure). The NQM is cited here as the theoretical
  FORM behind the drift/diffusion split, not as a model whose parameters were fit to SCMD.
- Its "critical batch size" and Phase 0c's implied "classical-saturation m" are analogous
  quantities, not proven identical — the correspondence is structural (both mark where the
  deterministic term overtakes the noise term), not a citation for a specific numeric threshold.

Quotes re-derive with: `pdftotext -q references/pdf/1907.04164.pdf - | grep -n '<phrase>'`.
