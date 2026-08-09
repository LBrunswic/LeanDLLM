# falkner2018bohb — BOHB: Robust and Efficient Hyperparameter Optimization at Scale

Stefan Falkner and Aaron Klein and Frank Hutter
ICML 2018 · arXiv:1807.01774 · fetched 2026-08-09 · `pdf/1807.01774.pdf`

## Substantiates
- **The budget threshold at which model-based search starts to pay.** BOHB's own framing of the
  practitioner budget — "not much larger than that of fully training a handful of models" — is SCMD's
  situation exactly, and it is the argument for multi-fidelity over plain Bayesian optimisation.
- **A caution `plan/P10-tuning/` needs:** its observation that Hyperband stops beating random search
  at *large* budgets is the mirror of the same paper's own advice, and it bounds how much a sweep
  driver should grow before the method matters more than the budget.

## Verified quotes

> "Here, we propose to combine the benefits of both Bayesian optimization and banditbased
> methods, in order to achieve the best of both worlds: strong anytime performance and fast
> convergence to optimal configurations." — Abstract

> "The overall budget that most researchers and practitioners can afford during development is
> often not much larger than that of fully training a handful of models, and hence practical HPO
> methods must go beyond this blackbox view to already yield good configurations with such a
> small budget." — §1

> "Hyperband has strong anytime performance, but for larger budgets does not perform much better
> than random search." — §1

## Caveats

**BOHB is not proposed for adoption here.** `tools/sweep.py` is a sequential driver with no model
and no pruning; adopting BOHB is a rewrite, and the tier holds the paper for its *budget analysis*
rather than for its algorithm.
