# jia2025stablemdm — Bringing Stability to Diffusion: Decomposing and Reducing Variance of Training Masked Diffusion Models

Mengni Jia, Mengyu Zhou, Yihao Liu, Xiaoxi Jiang, Guanjun Jiang
University of Cambridge / Qwen Large Model Application Team, Alibaba / Peking University ·
arXiv:2511.18159 · fetched 2026-08-03 · `pdf/2511.18159.pdf`

## Substantiates
- **R8 (length-driven diffusion instability)** — this is the only paper found that *decomposes* MDM
  training variance and names which parts an AR baseline does not pay. It is the mechanism behind
  R8's `loss_by_t` detector.
- **whitepaper §6 / §8.1 — time sampling.** Supplies three concrete, unbiased, cheap replacements for
  `t ~ U(0,1)`.
- **R4 (matched-AR comparison)** — the paper's headline is that MDM/AR gaps observed after training
  are partly *run-to-run variance*, not capability. That is a direct threat to a single-seed kill gate.

## Verified quotes
> "we derive the first decomposition of MDM training variance into three sources: A masking pattern
> noise, B masking rate noise, and C data noise – while ARMs are only affected by C . This cleanly
> explains the fundamental training gap." — abstract

Formally (Eq. 2):
`Var(l_θ) = E_{x0,t}[Var_{x_t}(l_θ|x0,t)]  +  E_{x0}[Var_t(g_θ(x0,t)|x0)]  +  Var_{x0}(E_t[g_θ(x0,t)])`
— i.e. **A** masking-pattern, **B** masking-rate, **C** data. SCMD pays all three; its matched AR
baseline pays only C. This is the quantitative form of "the matched comparison is not variance-matched".

> "Even under identical training setups, MDMs can converge to very different solutions" — §1

> "On GSM8K, the accuracy of standard MDM training ranges from 50.6% to 53.7%, while P-POTS+MIRROR
> improves to 58.6%–62.0%. On HiTab, the accuracy range rises from 52.9%–62.6% to 66.0%–68.6%." — §1

**MIRROR (§3.1.2) — the cheapest of the six and the one with no hyperparameters:**

> "MIRROR (Variance reduction with MIRRORed masks) targets A by creating two masked samples
> complementarily from the same x_0 and t." — §3.1.2

Sample `x0`, sample one `t`, draw one uniform vector `U`; build `x_t¹` masking where `U_i < t` and
`x_t²` masking where `U_i > 1−t`; average the two losses. The two are negatively correlated, so A is
provably reduced by at least half. Cost: one extra forward/backward per example (2× step cost, same
number of distinct `x0`, so no extra overfitting pressure — which matters at SCMD's 100 epochs).

**StraTS (§3.2.3) — stratified `t`, the near-free option:**

> "Instead of drawing i.i.d. t_i ∼ U [0, 1] for batch size n, partition [0, 1] into k equal strata
> [j/k, (j + 1)/k] ... This approach was first introduced in Sahoo et al. (2024) with k = n. In this
> work, we prove that stratified sampling yields an unbiased estimator and reduces B via inter-stratum
> variance. Furthermore, we recommend k = ⌈√n⌉ instead of k = n as a general strategy" — §3.2.3

> "Stratified sampling enforces fixed proportions of t-values in each batch, which is particularly
> beneficial when the batch size is small. As the batch size grows, its advantage over simple
> independent sampling diminishes" — Appendix A.6.1

**SCMD's effective batch is 64 examples — squarely in the regime where this helps most.** The
recommended `k = ⌈√64⌉ = 8` strata of 8 examples each.

**P-POTS (§3.1.1)** replaces `t ~ U[0,1]` with a data-fitted `p*(t)` plus importance weight `1/p(t)`
(unbiased). `p*(t)` is estimated **once, before training**, by drawing `a` examples × `b` values of
`t` × `c` masks and fitting `ĝ(t)`, `v̂(t)`; harder (higher-`g²+v`) `t` get more samples with
proportionally smaller weights.

> "We call a t hard to train if g²(t) + v(t) is large, typically at higher t" — §3.1.1

> "We do not recommend combining EMA with stratified sampling." — Appendix A.6.1

## Caveats
- **Validated on supervised fine-tuning of 8B models (LLaDA-8B-Instruct, MMaDA-8B-MixCoT), not on
  from-scratch pretraining.** The paper says "our methods naturally extend to pretraining" (§4) but
  does not show it. SCMD is 47M from scratch — 170× smaller and a different training phase.
- In SFT only response tokens are "eligible" to be masked; in SCMD *all* proof tokens are eligible
  and conditioning is never masked, which is closer to the paper's stated pretraining case than to
  the case it measured.
- The `p*(t)` fit is done once and the paper acknowledges it drifts ("the drift of p(t)", §3.1.1),
  leaving re-estimation as future work. Over a 100-epoch run the drift is longer-lived than in an SFT
  run.
- MIRROR doubles per-step cost. On a 2.4-day single-4090 budget that is a real trade against epochs;
  StraTS is free and should be tried first.
- Their `t`-loss heteroscedasticity plots (Fig. 5) are for text LLMs; SCMD's `loss_by_t` on Lean
  proofs may have a different shape, so P-POTS' fitted `p*(t)` must be re-estimated on SCMD's own
  corpus and is not transferable as a curve.
