# li2018hyperband — Hyperband: A Novel Bandit-Based Approach to Hyperparameter Optimization

Lisha Li and Kevin Jamieson and Giulia DeSalvo and Afshin Rostamizadeh and Ameet Talwalkar
JMLR 18 (2018) · ICLR 2017 · arXiv:1603.06560 · fetched 2026-08-09 · `pdf/1603.06560.pdf`

## Substantiates
- **How to spend a fixed GPU budget across arms.** SCMD acquired the prerequisite only on
  2026-08-08: `scmd/eval/heldout.py` gives a cheap early signal on a partially-trained checkpoint,
  which is exactly what an early-stopping bandit needs. Before that no multi-fidelity method was
  implementable here at all.
- **`plan/P10-tuning/`'s cost model.** The pilot is 33.67 h and MICRO is 21.3% of its FLOPs, so the
  binding constraint is arms x steps. This is the standard answer to allocating that product.

## Verified quotes

> "We observe that Hyperband can provide over an order-of-magnitude speedup over our competitor
> set on a variety of deep-learning and kernel-based learning problems." — Abstract

> "While recent approaches use Bayesian optimization to adaptively select configurations, we
> focus on speeding up random search through adaptive resource allocation and early-stopping." —
> Abstract

> "Consequently, practitioners often default to brute-force methods like random search and grid
> search (Bergstra and Bengio, 2012)." — §1

## Caveats

**Scale caveat.** Hyperband's own experiments are kernel methods and small CNNs, and its speedups
are measured against *random search with the same budget* — not against a tuned baseline. It also
assumes an early signal that *ranks* like the final one, which `tay2022scale`'s perplexity inversion
and `plan/P10-tuning/objective.md` clause 1 both warn is not safe here: held-out NELBO may shortlist
and may never choose.
