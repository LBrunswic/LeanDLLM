# bouthillier2021accounting — Accounting for Variance in Machine Learning Benchmarks

Xavier Bouthillier and Pierre Delaunay and Mirko Bronzi and Assya Trofimov and Brennan Nichyporuk and Justin Szeto and Naz Sepah and Edward Raff and Kanika Madan and Vikram Voleti and Samira Ebrahimi Kahou and Vincent Michalski and Dmitriy Serdyuk and Tal Arbel and Chris Pal and Gael Varoquaux and Pascal Vincent
MLSys 2021 · arXiv:2103.03098 · fetched 2026-08-09 · `pdf/2103.03098.pdf`

## Substantiates
- **How many seeds, and which variance sources.** `plan/P10-tuning/objective.md` clause 2 pins the
  ranking floor to a measured seed-to-seed sd; this paper is why that floor must come from varying
  MORE than the seed. Its counter-intuitive result — that adding sources of variation gets you
  *closer* to the ideal estimator at a 51x compute reduction — is the argument for a cheap
  multi-source floor over an expensive many-seed one.
- Pairs with the existing G.5 lane (`miller2024errorbars`, `card2020power`) and with
  `wang2026blockwise`'s >=3 seeds/arm at MICRO's parameter band.

## Verified quotes

> "We model the whole benchmarking process, revealing that variance due to data sampling,
> parameter initialization and hyperparameter choice impact markedly the results." — Abstract

> "Indeed, robust conclusions on comparative performance of models A and B would require
> multiple training of the full learning pipelines, including hyper-parameter optimization and
> random seeding." — §1

> "We show a counter-intuitive result that adding more sources of variation to an imperfect
> estimator approaches better the ideal estimator at a 51× reduction in compute cost." —
> Abstract

## Caveats

**Its benchmarks are vision and NLP classification**, not verified theorem proving, and its
variance decomposition assumes a pipeline that can be cheaply re-run. SCMD's pilot arm is 33.67 h,
so the 51x reduction is the part that transfers and the absolute counts are not.
