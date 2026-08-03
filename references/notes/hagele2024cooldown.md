# hagele2024cooldown — Scaling Laws and Compute-Optimal Training Beyond Fixed Training Durations

Alexander Hägele, Elie Bakouch, Atli Kosson, Loubna Ben Allal, Leandro Von Werra, Martin Jaggi
(EPFL · Hugging Face)
NeurIPS 2024 · arXiv:2405.18392 · fetched 2026-08-03 · `pdf/2405.18392.pdf`

## Substantiates
- **whitepaper §8.1, LR schedule row** — the strongest direct evidence that SCMD's `cosine peak→3e-5`
  is replaceable by `constant + short cooldown`, at ~124M–210M params, i.e. inside SCMD's scale band.
- **§8.1, EMA 0.999 row** — the only paper found that ran EMA against SWA against a cooldown *in the
  same setup*; EMA lost.
- **P4/P5 planning** — the checkpoint-reuse argument: SCMD wants several configurations
  (pilot-40M, matched-AR, ablations) inside a week on one GPU.

## Verified quotes

> "The constant LR + cooldown schedule offers significant convenience by not requiring the number of
> training steps to be specified in advance, and provides similar performance compared to a well tuned
> cosine schedule." — Takeaway 1, §3.1

> "Our study of the relative number of cooldown steps, as shown in Fig. 5, reveals that the benefits
> of extended cooldown periods plateau at around 20%, which we select for the remaining experiments.
> Additionally, in Fig. 6 we demonstrate that using only 5% decay with the (1-sqrt) cooldown can
> nearly match the performance of the cosine schedule on a 20B token run" — §3.2

The measured number SCMD can use directly: cooldown length **10–20% of total steps**, and 5% is
already near-parity at long durations. SCMD's pilot is ~285,000 optimizer steps (192,836 examples /
64 per step = 3,013 steps per epoch × 100 epochs ≈ 301k); 20% is ~60k steps, 5% is ~15k.

> "We find a cooldown form (1-sqrt) that consistently performs better than linear decay." —
> Takeaway 2, §3.1

with

> "The results indicate that the longer the training duration, the more linear cooldown is
> outperformed by the (1-sqrt) cooldown" — §3.1

`f(n, N, N_decay) = 1 − sqrt((n − (N − N_decay)) / N_decay)`. Note this is *concave* — it drops fast
at the start of the cooldown and flattens — the opposite curvature to cosine's tail.

> "We find the LR sensitivity (right) to be similar for both schedules, albeit less for cooldown,
> where the optimum lies slightly below at half of the optimal cosine maximum LR." — Fig. 3 caption

**This is a trap for a schedule swap.** A constant+cooldown run wants roughly **half** the peak LR of
the cosine run it replaces. Swapping the schedule while keeping SCMD's 6e-4 / 3e-4 would run ~2×
too hot.

> "We also experimented with an exponential moving average (EMA), which performed worse than SWA,
> and therefore we do not report EMA." — §4.1

> "Irrespective of the schedule and without additional overhead, SWA improves performance along the
> training trajectory and provides better models during training. While it does not match the
> cooldown, it reduces the gap without the need for a separate decay phase." — Takeaway 5, §4.1

SWA here is a **windowed uniform average**, window `h = 500` steps, and "For all our experiments, we
find that windows below or at 2500 steps (256M tokens) are optimal". SCMD's EMA 0.999 has an
effective horizon of ~1/(1−0.999) = **1,000 steps**, which is inside that band — so SCMD's decay
value is not crazy, but this paper says the *uniform* window beat the exponential one, and that
neither replaces an actual LR decay.

> "We find that, perhaps unsurprisingly, the influence of the final LR is non-negligible: decaying
> to lower values improves performance to match the best (1-sqrt) cooldown. However, when evaluating
> on downstream benchmarks (see next Section 3.3), we see that annealing to zero can hurt metrics;
> we posit this comes from too early saturation. Combining these two arguments implies that the
> maximum and final LR should be set (and ideally swept over) independently." — §3.2

SCMD's `3e-5` final LR is 1/20 of 6e-4 (pilot) and 1/10 of 3e-4 (main) — i.e. the two tiers do not
even use the same decay ratio, and this paper says the ratio is a *separate* knob with a loss↔
downstream disagreement at the zero end. R4 is a downstream (verified pass@1) gate, not a loss gate.

> "Since a cooldown can also be initiated retrospectively from a checkpoint, the" — §2

(the sentence continues into the scaling-study argument: one constant-LR trunk plus several short
cooldowns replaces N independent cosine runs.)

> "we find a significant performance boost for SWA on top of a constant LR. Yet, it does not reach
> the loss values of explicit cooldowns." — §4.1

> "both settings are matched or outperformed by the cooldown schedule, in particular when comparing
> the same momentum configuration." — §4.2 (vs. the schedule-free optimizer)

## Caveats
- All experiments are **decoder-only autoregressive** LMs (Llama/Noam architecture) on SlimPajama /
  FineWeb, **single-pass over unique data**. SCMD is an encoder–decoder masked-diffusion model on
  31.6M tokens repeated ~100×. The mechanism the paper attributes the cooldown drop to — "the model
  immediately descends into a connected minimum" (Takeaway 4) — is a statement about the *loss
  landscape*, which is plausibly regime-independent, but the 10–20% and 5% cooldown fractions were
  measured at ≥20B unique tokens and are **not** validated under repetition.
- The "20%" plateau was measured at 124M params with ≤50k steps; SCMD's pilot is 47M params with
  ~300k steps. The paper's own Fig. 6 says the *required* cooldown fraction **falls** with longer
  training as long as absolute step count is sufficient, which argues SCMD needs closer to 5% than
  20% — an extrapolation, not a measurement.
- The EMA-vs-SWA result is a one-line negative report with no decay value stated. It is evidence
  that SCMD should *measure* EMA rather than assume it, not evidence that 0.999 is wrong.
- Downstream benchmarks here are multiple-choice NLP evals. SCMD's downstream metric is
  verified pass@1 on Lean proofs, which is a much sharper, lower-entropy target; the observed
  loss↔benchmark disagreements may be larger or smaller and nothing here predicts which.
