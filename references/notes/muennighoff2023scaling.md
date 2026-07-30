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
