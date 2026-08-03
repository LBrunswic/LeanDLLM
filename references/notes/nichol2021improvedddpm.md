# nichol2021improvedddpm — Improved Denoising Diffusion Probabilistic Models

Alex Nichol, Prafulla Dhariwal
OpenAI · ICML 2021 · arXiv:2102.09672 · fetched 2026-08-03 · `pdf/2102.09672.pdf`

## Substantiates
- **whitepaper §6 / §8.1 — time sampling.** The origin of the *importance-sampled* `t` recipe that
  every later variance-reduction paper (CDCD's time warping, P-POTS) is a variant of, with a concrete
  estimator and update rule.
- **§6 noise schedule** — the origin of the cosine schedule MD4 and MaskGIT later adopt for masking.

## Verified quotes
> "We show that a simple importance sampling technique reduces this noise and allows us to achieve
> better log-likelihoods." — abstract

> "we hypothesized that sampling t uniformly causes unnecessary noise in the L_vlb objective. To
> address this, we employ importance sampling" — §3.3

Eq. (18): `L_vlb = E_{t∼p_t}[L_t / p_t]` with `p_t ∝ sqrt(E[L_t²])` and `Σ p_t = 1`.

> "Since E[L_t²] is unknown beforehand and may change throughout training, we maintain a history of
> the previous 10 values for each loss term, and update this dynamically during training. At the
> beginning of training, we sample t uniformly until we draw 10 samples for every t ∈ [0, T − 1]." — §3.3

**This is a complete, implementable recipe with one hyperparameter (history length 10)** and it adapts
online, unlike `jia2025stablemdm`'s P-POTS which is fitted once. For SCMD, `t` is continuous, so the
history would be kept per bin over `[0.001, 0.999]`.

> "With this importance sampled objective, we are able to achieve our best log-likelihoods by
> optimizing L_vlb. ... the importance sampled objective is considerably less noisy than the original,
> uniformly sampled objective." — §3.3

> "We found that the importance sampling technique was not helpful when optimizing the less-noisy
> L_hybrid objective directly." — §3.3

**Read that as a warning, not a footnote.** Importance sampling of `t` pays off precisely when the
per-`t` loss magnitudes are wildly unequal — which is the situation `1/t` weighting creates. If SCMD
adopts the constant/"simple" CE weight of `shi2025reweighted`, the loss becomes far more homoscedastic
in `t` and the importance-sampling win shrinks. **The two interventions are substitutes, not
complements**; do not budget for both.

> "we found that while the linear noise schedule used in Ho et al. (2020) worked well for high
> resolution images, it was sub-optimal for images of resolution 64 × 64 and 32 × 32. In particular,
> the end of the forward noising process is too noisy, and so doesn't contribute very much to sample
> quality." — §3.2

> "a model trained with the linear schedule does not get much worse (as measured by FID) when we skip
> up to 20% of the reverse diffusion process" — §3.2

That last observation is the diagnostic worth copying: **if SCMD can truncate the first 20% of its
denoise trajectory with no pass@1 loss, its endpoint clipping / schedule is wasting capacity there.**
Cheap to measure at eval time with the existing sampler.

> "models trained with our cosine schedule tended to reach optimal performance (and then overfit) more
> quickly than those trained" [with the linear schedule] — Appendix

The overfitting note is directly relevant to SCMD's 100-epoch repetition regime.

## Caveats
- **Continuous Gaussian diffusion on images (ImageNet 64×64, CIFAR-10), 2021.** None of it is masked
  diffusion; the transfer is the *mechanism* (importance-sample `t` by the RMS of its loss term) and
  the diagnostic (skip-the-first-N% test), not the schedule formula — `α_t` for images and the masking
  rate for text are different objects.
- The recipe is stated for **discrete** `t ∈ [0, T−1]` with `T = 4000`. SCMD's `t` is continuous, so
  binning is an added choice the paper does not make for you (`jia2025stablemdm` §3.2.4 gives the
  MSE-minimisation rule for the bin count).
- `L_vlb` for images with learned variances is a very different loss surface from masked-diffusion CE.
  The claim that survives is "uniform `t` is a variance choice, not a neutral default".
- No result at LM scale, no text, no pass@k.
