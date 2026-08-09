# turner2021bbo — Bayesian Optimization is Superior to Random Search for Machine Learning Hyperparameter Tuning: Analysis of the Black-Box Optimization Challenge 2020

Ryan Turner and David Eriksson and Michael McCourt and Juha Kiili and Eero Laaksonen and Zhen Xu and Isabelle Guyon
NeurIPS 2020 Competition Track (PMLR 133) · arXiv:2104.10201 · fetched 2026-08-09 · `pdf/2104.10201.pdf`

## Substantiates
- **THE COUNTER-EVIDENCE ROW, and it belongs in the coverage matrix's "bounds or complicates it"
  column.** `bergstra2012randomsearch` is the field's founding argument for random over grid; this is
  a large competition analysis concluding that model-based search beats random search for ML
  hyperparameter tuning. Both are held, and the tier does not pick a winner.
- **The finding that actually transfers to `tools/sweep.py`:** the *warping* — log-scale vs linear —
  is doing a large part of the work. SCMD's `lr` batch is specified as four raw values, not as a
  log-uniform range, which is a search-space decision nobody recorded.

## Verified quotes

> "Thus, this baseline already outperforms a more naive random search that does not use the
> warping information, e.g., log scale vs linear scale." — Abstract

> "This competition has widespread impact as black-box optimization (e.g., Bayesian
> optimization) is relevant for hyperparameter tuning in almost every machine learning project
> as well as many applications outside of machine learning." — §1

> "Baselines were set using the default settings of several open-source black-box optimization
> packages as well as random search." — §2

## Caveats

**A competition, not a controlled study**, and its budgets are far smaller per evaluation than a
training run. `choi2019comparisons` remains the sharper warning for SCMD: the ranking flips when only
the search space changes.
