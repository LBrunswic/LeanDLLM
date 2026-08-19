# li2020asha — A System for Massively Parallel Hyperparameter Tuning

Liam Li and Kevin Jamieson and Afshin Rostamizadeh and Ekaterina Gonina and Moritz Hardt and Benjamin Recht and Ameet Talwalkar
MLSys 2020 · arXiv:1810.05934 · fetched 2026-08-09 · `pdf/1810.05934.pdf`

## Substantiates
- **What SCMD's single-GPU sequential case LOSES.** ASHA's advantage is asynchrony under massive
  parallelism; `plan/P14-tuning/` runs one laptop GPU, arms strictly in sequence. The note is here so
  that nobody reaches for ASHA expecting its headline: the paper's own gains are a parallelism
  result, and SCMD has none to exploit.

## Verified quotes

> "To this end, and motivated by the shortfalls of existing methods, we first introduce
> Asynchronous Successive Halving Algorithm (ASHA), a simple and practical hyperparameter
> optimization method suitable for massive parallelism that exploits aggressive early stopping."
> — Abstract

> "We address this challenge by first introducing a simple and robust hyperparameter
> optimization algorithm called ASHA, which exploits parallelism and aggressive early-stopping
> to tackle large-scale hyperparameter optimization problems." — Abstract

## Caveats

**Read the scale column.** The experiments run hundreds of concurrent workers. At one worker,
ASHA degrades to successive halving, and the paper's contribution is not available.
