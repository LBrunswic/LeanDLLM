# kingma2021vdm — Variational Diffusion Models

Diederik P. Kingma, Tim Salimans, Ben Poole, Jonathan Ho
Google Research · NeurIPS 2021 · arXiv:2107.00630 · fetched 2026-08-03 · `pdf/2107.00630.pdf`

## Substantiates
- **whitepaper §6 / §8.1 — how `t` is sampled.** This is the origin of the low-discrepancy `t`
  sampler that `sahoo2024mdlm` uses (and that SCMD's spec, "sample `t ~ U(0.001,0.999)`" per example,
  does not).
- **§6** — the original schedule-invariance theorem that `shi2024md4` transports to discrete data.

## Verified quotes
> "we show that the continuous-time VLB is invariant to the noise schedule, except" [for the SNR at
> its two endpoints] — abstract

> "What this equation shows us is that the only effect the functions α(t) and σ(t) have on the
> diffusion loss is through the values SNR(t) = α_t²/σ_t² at endpoints t = 0 and t = 1. Given these
> values SNR_max and SNR_min, the diffusion loss is invariant to the shape of function SNR(t) between
> t = 0 and t = 1." — §5.1

> "Lowering the variance of the Monte Carlo estimator of the continuous-time loss generally improves
> the efficiency of optimization. We found that using a low-discrepancy sampler for t, as explained in
> Appendix I.1, leads to a significant reduction in variance." — §5.3

**The sampler, verbatim (Appendix I.1):**

> "When processing a minibatch of k examples x_i, i ∈ {1, . . . , k}, we require k timesteps t_i
> sampled from a uniform distribution. Instead of sampling these timesteps independently, we sample a
> single uniform random number u_0 ∼ U [0, 1] and then set t_i = mod(u_0 + i/k, 1). Each t_i now has
> the correct uniform marginal distribution, but the minibatch of timesteps covers the space in [0, 1]
> more equally than when sampling independently, which we find to reduce the variance in our VLB
> estimate." — Appendix I.1

That is a **one-line change** to SCMD's data pipeline, unbiased, with no extra compute.

**Table 4b — variance of the VLB estimate per data point (CIFAR-10 test set), all schedules rescaled
to identical SNR endpoints and therefore to an identical VLB of 2.66:**

| SNR(t) schedule | Var(BPD) |
|---|---|
| Learned (variance-minimising) | **0.53** |
| log SNR-linear | 6.35 |
| β-Linear (Ho et al. 2020) | 31.6 |
| α-Cosine (Nichol & Dhariwal 2021) | 31.1 |

**Same likelihood, ~60× spread in estimator variance.** This is the sharpest available statement of
"the schedule does not change what you are optimising, only how noisily you see it".

> "Minimizing the variance also helps the continuous time model to train faster" — §6.2

## Caveats
- **Gaussian, continuous-state diffusion on images (CIFAR-10, ImageNet 32/64), not masked diffusion
  and not text.** `shi2024md4` §3.3 is the discrete transport of the invariance theorem; the
  *variance* table does not transport — the analogous masked-diffusion numbers are in
  `sahoo2024mdlm` Table 9 (log-linear 1.81 vs linear-σ 7.57 at identical BPD 3.30).
- The low-discrepancy sampler as written correlates `t` across a **minibatch**. SCMD's micro-batch is
  32 (pilot) / 16 (main) with grad accumulation ×2 / ×4; applying it per micro-batch gives strata of
  1/32 or 1/16, applying it across the accumulated 64 gives 1/64. The paper's `k` is the number of
  examples whose losses are averaged before the gradient step, so **the accumulation-wide version is
  the faithful one** and requires threading a single `u_0` through the accumulation loop.
- The *learned* variance-minimising schedule (the 0.53 row) requires a monotonic-network
  parameterisation of `γ_η(t)` trained by SGD on the squared diffusion loss. That is real machinery;
  `jia2025stablemdm`'s P-POTS is the cheaper masked-diffusion equivalent.
- 2021 pre-Chinchilla image models; nothing here is validated at ≤200M text-model scale.
