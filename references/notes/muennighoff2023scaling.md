# muennighoff2023scaling — Scaling Data-Constrained Language Models

Niklas Muennighoff, Alexander M. Rush, Boaz Barak, Teven Le Scao, Aleksandra Piktus, Nouamane
Tazi, Sampo Pyysalo, Thomas Wolf, Colin Raffel · NeurIPS 2023 · arXiv:2305.16264 · `pdf/2305.16264.pdf`

## Substantiates
- **whitepaper §1 C2 and §2.3** — the "autoregression saturates by ~4–15 epochs" claim, and the
  AR-side R_D\* that `prabhudesai2025diffusion` compares against. **This is the origin of R_D\*;
  the whitepaper never cites it.**

## Verified quotes
> "training with up to 4 epochs of repeated data yields negligible changes to [loss]" — abstract

> "the number of unique tokens used, UD , and the number of repetitions, RD (i.e. epochs - 1)" — §3

Fitted value: `RD* = 15.387756`, reported elsewhere as **15.4 ± 7.3** and **15.4 ± 3.7**. This is the
"≈ 15" that `prabhudesai2025diffusion` attributes to this paper. ✔

## Caveats
- **The whitepaper conflates two different quantities.** §1 C2 says AR "saturates by ~4–15 epochs
  (R_D\* ≈ 32)". The ~4 and the 15 come from *this* paper (4 epochs = negligible loss change;
  R_D\* ≈ 15.4); the 32 is `prabhudesai2025diffusion`'s **own** AR re-fit (31.93). Pairing a "4–15
  epochs" range with "R_D\* ≈ 32" is internally inconsistent — R_D\* = 32 implies a *longer* useful
  repetition horizon than 15, not a shorter one. Each number is individually correct; the sentence
  should attribute them separately.
- §2.3's "The same arithmetic for AR (15 epochs) gives N ≈ 24M" uses **15**, i.e. this paper's value,
  not the 32 quoted in §1 — a second symptom of the same conflation. Using 32 would give N ≈ 50M.
- Note `R_D = epochs − 1` in this paper's notation, so "R_D\* = 15.4" is ~16.4 epochs. Minor, but the
  whitepaper's epoch arithmetic treats R_D\* as an epoch count directly.

## Added 2026-12-23 (tokens-per-parameter pass)

For `doc/tokens-per-parameter-literature-2026-12.md`, which turns this paper's fit into a model-size
rule for a fixed unique-token budget.

> "We use an exponential decay formulation, where the value of a data token processed loses roughly
> (1 − 1/RD) fraction of its value per repetition" — §3.1

> "The learned constants RD, RN roughly correspond to the "half-life" of repeated data and excess
> parameters." — §3.1

> "UN thus corresponds to the compute-optimal number of parameters for UD or less if N < Nopt" — §3

> "are able to get a fairly stable fit resulting in RN = 5.309743 and RD = 15.387756" — App. A

> "As data is repeated for more than a single epoch, our fit predicts that excess parameters decay
> faster in value than repeated data" — §5

> "We find the best loss to be at around 20-60× more parameters and epochs, which corresponds to
> spending around 7000× more FLOPs." — §5, at 100M unique tokens, where U_N ≈ 7M

> "We confirm this at scale by training the data-constrained compute-optimal model for 9.3 × 1021
> FLOPs and 25 billion unique tokens as suggested by our efficient frontier. Despite having 27% fewer
> parameters, this model achieves better loss and downstream performance than the model suggested by
> the Chinchilla scaling laws" — §5

> "the N = 8.7 billion parameter model trained for four epochs (DC = 44 billion unique tokens)
> finishes training with only 0.5% higher validation loss than the single-epoch model" — §6

> "Meaningful gains from repeating data can be made up to around 16 epochs" — §6

**Formulas, transcribed from the PDF (not checked quotes — `pdftotext` flattens them).** Eq. (5)
`D' = U_D + U_D·R_D*·(1 − exp(−R_D/R_D*))`, Eq. (6) the same for `N'` with `U_N`, `R_N*`, where
`R_D = epochs − 1` and `R_N = N/U_N − 1`. Eq. (17), the fitted law on C4:
`L = 521/(U_N + 5.3·U_N(1 − e^{−R_N/5.3}))^0.35 + 1488/(U_D + 15.4·U_D(1 − e^{−R_D/15.4}))^0.35 + 1.87`
**with `U_N = U_D · 0.051`** — i.e. the compute-optimal size for `U_D` unique tokens is
`U_D/19.6` on C4 (Eq. 20: `L = 1.87 + 521/N^0.353 + 1488/D^0.353`, α = β tied, Appendix B). The
Figure 1 (right) labels give the 9.3e21-FLOP pair as **8.67B on 178B tokens (7.1 epochs)** for the
Chinchilla allocation against **6.34B on 242B tokens (9.7 epochs)** for the data-constrained
optimum, both on 25B unique tokens [transcribed from Figure 1]: the recommended model sits at
**25/6.34 = 3.9 unique tokens per parameter [d]**.

**Two derived consequences used by the report [d].** (i) Because both effective quantities are
bounded (`D' → 16.4·U_D`, `N' → 6.3·U_N`) and loss is monotone in both, the fit has **no finite
optimum at infinite compute** — "largest useful model" needs a stopping rule. (ii) The half-life
stopping rule `R_N = R_N*` gives `N = (1 + 5.31)·0.051·U_D = 0.322·U_D`, i.e. ~3.1 unique tokens per
parameter, the size at which excess parameters are worth on average `1 − 1/e` of a compute-optimal
one. That is the paper's own "half-life" reading applied to parameters, not a number it states.
