# prabhudesai2025diffusion — Diffusion Beats Autoregressive in Data-Constrained Settings

Mihir Prabhudesai, Mengning Wu, Amir Zadeh, Katerina Fragkiadaki, Deepak Pathak
arXiv:2507.15857 · fetched 2026-07-29 · `pdf/2507.15857.pdf`

## Substantiates
- **whitepaper §1 claim C2** — the whole "data regime favours diffusion" argument.
- **§2.3** — the ~100-epoch repetition tolerance behind the 158M data ceiling.
- **§7.2** — the `C_crit` crossover arithmetic and the "3.4× past the crossover" claim.

## Verified quotes
> "of 512.85, compared to just 31.93 for autoregressive models. A higher RD" — §3.2

So R_D\* = **512.85** (diffusion) vs **31.93** (AR). The whitepaper's "513 vs 32" is correct
rounding. A second fit in Table 1b gives 493.89 / 31.19; the paper also summarises it loosely as
"R_D\* ≈ 500 for diffusion models".

> "This frontier follows a power law: Ccrit (U ) ∝ U 2.174 ." — §3.3, Figure 6(b)

> "The linear fit in log-log space is: log10 (U ) = 0.460 · log10 (C) − 1.050, so
> Ccrit (U ) = 2.12 × 10^1.956 · U 2.174 ." — §3.3

**The constant is 2.12 × 10^1.956 = 191.6, with U in raw tokens.** The whitepaper's
`C_crit ≈ 192 · U^2.174` is therefore the paper's own formula restated, not a rescaling.
Re-derivation from the fit: `log10(C) = (log10(U) + 1.050)/0.460 = 2.174·log10(U) + 2.283`,
so `C = 10^2.283 · U^2.174 = 191.7 · U^2.174`. ✔

Checking the whitepaper's numbers at U = 3.16e7 (mathlib):
`192 × (3.16e7)^2.174 = 192 × 2.02e16 = 3.87e18` → whitepaper's "≈ 3.9e18" ✔
`1.33e19 / 3.87e18 = 3.44` → whitepaper's "~3.4× past" ✔

> "For autoregressive models, they estimate RD* ≈ 15 . In contrast, we find RD* ≈ 500 for
> diffusion models" — §1, citing Muennighoff et al. [see muennighoff2023scaling]

## Caveats
- R_D\* is a **half-life of data reuse** fitted on validation loss, not a cliff. "100 epochs is
  near-fresh" is an extrapolation from R_D\*=513, not something the paper measures at 100 epochs.
- The fits come from natural-language corpora (C4-derived), not formal mathematics. Whether Lean
  source has the same repetition tolerance is an open assumption — arguably the single biggest
  untested transfer in the whitepaper's C2.
- `C_crit` is defined as the point of equal **validation loss**, not equal downstream/verified
  pass@1. SCMD's §9 gate is pass@1, so crossing C_crit does not by itself predict winning the gate.
