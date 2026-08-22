# akiba2019optuna — Optuna: A Next-generation Hyperparameter Optimization Framework

Takuya Akiba and Shotaro Sano and Toshihiko Yanase and Takeru Ohta and Masanori Koyama
KDD 2019 · arXiv:1907.10902 · fetched 2026-08-09 · `pdf/1907.10902.pdf`

## Substantiates
- **Not for adoption — for the pruning-API semantics.** `tools/sweep.py` would have to grow a
  report-and-maybe-stop interface to run any multi-fidelity method, and this is the reference
  design for what that interface looks like. Reading it is cheaper than inventing it.

## Verified quotes

> "As an optimization software designed with define-by-run principle, Optuna is particularly the
> first of its kind." — Abstract

> "Secondly, many existing frameworks do not feature efficient pruning strategy, when in fact
> both parameter searching strategy and performance estimation strategy are important for high-
> performance optimization under limited resource availability [12][5][7]." — Abstract

## Caveats

**A framework paper.** Its benchmarks are its own; nothing here is a claim about SCMD. Tier D is
where a pinned implementation would live if one were ever wanted, and none is.
