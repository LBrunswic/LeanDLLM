# ou2024radd — Your Absorbing Discrete Diffusion Secretly Models the Conditional Distributions of Clean Data

Jingyang Ou, Shen Nie, Kaiwen Xue, Fengqi Zhu, Jiacheng Sun, Zhenguo Li, Chongxuan Li
Renmin University of China / Huawei Noah's Ark Lab · ICLR 2025 · arXiv:2406.03736 · fetched 2026-08-03 ·
`pdf/2406.03736.pdf`

## Substantiates
- **whitepaper §5 / §6 — the timestep input.** Supplies the *ablation* (not just the theory) that a
  masked diffusion model conditioned on `t` is worse than one that is not.
- **§6 loss weighting** — Theorem 2: the absorbing-diffusion objective *is* the any-order
  autoregressive objective, which bounds how much C1 can be attributed to "diffusion" per se.
- **§8.1 sampling** — an analytic formula for how many of SCMD's denoise steps do any work.

## Verified quotes
> "we propose reparameterized absorbing discrete diffusion (RADD), a dedicated diffusion model without
> time-condition that characterizes the time-independent conditional probabilities" — abstract

> "under the same DSE loss and similar parameter counts, we observed that the RADD-DSE model without
> time-conditioning outperforms the SEDD-Scale model with time-conditioning. This ablation validates
> our analysis in Section 3.1, indicating that time-conditioning is unnecessary for absorbing discrete
> diffusion models." — §4.3

> "Additionally, while RADD models trained with four equivalent loss functions achieve similar
> performance, minor discrepancies persist. These differences stem from variations in gradient
> estimation on finite data, leading models to converge at distinct local optima despite the
> theoretical" [equivalence] — §4.3

**This is the direct answer to "does the loss weighting matter?" for likelihood: no, four provably
equivalent weightings give similar perplexity, and what separates them is gradient-estimator
variance, not the objective.** (`shi2025reweighted` is the counterpart for *generation* quality,
where reweighting does matter.)

> "Theorem 2. The absorbing discrete diffusion objective of Eq. (2.6) is equivalent to any-order
> autoregressive objective of Eq. (2.11) when the final total noise level σ̄(T ) → +∞." — §3.3

> "we further unify absorbing discrete diffusion and any-order autoregressive models (AO-ARMs),
> showing that the upper bound on the negative log-likelihood for the diffusion model can be
> interpreted as an expected negative log-likelihood for AO-ARMs" — abstract

**The idle-step formula (§3.2, eq. 3.4):**

> "In the reverse process of an absorbing discrete diffusion, once a token transitions from [M] to an
> unmasked token, it remains unchanged. Consequently, for a sequence consisting of d tokens, there
> will be at most d intervals during the sampling process where changes occur, regardless of the
> number of sampling steps D." — §3.2

`E-NFEs(n) = n(1 − (1 − 1/n)^l)` for `n` sampling steps and generation length `l`.
**Arithmetic for SCMD** (`l = Ly = 384`): at `n = 32`, `(1−1/32)^384 = e^{−12.2} ≈ 5e−6`, so
`E-NFEs ≈ 32.0`; at `n = 64`, `(1−1/64)^384 ≈ e^{−6.06} ≈ 0.0023`, so `E-NFEs ≈ 63.85`. **Effectively
none of SCMD's denoise steps are idle** — the caching/idle-step optimisations of RADD and
`chao2025mdmprime` buy SCMD nothing at 32–64 steps, and would only matter if `Ly` shrank or step
counts grew past ~200.

## Caveats
- GPT-2-small scale on OpenWebText, evaluated by zero-shot perplexity on five text benchmarks. No
  pass@k, no conditional generation, nothing at 47M.
- Dropping the time embedding is a genuine simplification but a small one: at SCMD's `d_model` 512/768
  a timestep MLP + per-layer conditioning is a low-single-digit percentage of parameters. The value is
  in removing a **failure surface** (a time embedding that is under-trained near the clipped endpoints
  `t = 0.001 / 0.999`), not in the FLOPs.
- Theorem 2 is a statement about the *objective*, and is the sharpest available challenge to C1 read
  narrowly: if the training objective is the AO-AR objective, then any C1 advantage must come from the
  **inference-time freedom to choose the order** (which is exactly `kim2025tokenordering`'s finding),
  not from the loss. Worth saying so in §6 rather than leaving it implicit.
- Caching relies on a time-*independent* network. If SCMD keeps its time input it forfeits the
  caching option — irrelevant at 32–64 steps per the arithmetic above.
