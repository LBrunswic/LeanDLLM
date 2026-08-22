# snoek2012practicalbo — Practical Bayesian Optimization of Machine Learning Algorithms

Jasper Snoek and Hugo Larochelle and Ryan P. Adams
NeurIPS 2012 · arXiv:1206.2944 · fetched 2026-08-09 · `pdf/1206.2944.pdf`

## Substantiates
- **The GP-BO baseline, and the cost model when each evaluation is hours.** SCMD's arms cost
  ~35 min (MICRO) to 33.67 h (pilot), which is the regime where a model-based method's overhead is
  irrelevant and its sample efficiency is everything.
- **The "black art" framing is this project's own situation stated by someone else** — 14 of
  `A-provenance.tex`'s 42 rows are contradicted, inconsistent or untested precisely because the
  values were inherited rather than searched.

## Verified quotes

> "Unfortunately, this tuning is often a “black art” that requires expert experience, unwritten
> rules of thumb, or sometimes brute-force search." — §1

> "In this work, we consider the automatic tuning problem within the framework of Bayesian
> optimization, in which a learning algorithm’s generalization performance is modeled as a
> sample from a Gaussian process (GP)." — §1

> "We show that these proposed algorithms improve on previous automatic procedures and can reach
> or surpass human expert-level optimization on a diverse set of contemporary algorithms
> including latent Dirichlet allocation, structured SVMs and convolutional neural networks." —
> Abstract

## Caveats

**Predates the multi-fidelity line entirely.** It assumes each evaluation runs to completion,
which is the assumption `li2018hyperband` and `falkner2018bohb` remove. Hold it as the baseline, not
as the recommendation.
