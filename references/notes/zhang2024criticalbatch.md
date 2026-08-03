# zhang2024criticalbatch — How Does Critical Batch Size Scale in Pre-training?

Hanlin Zhang, Depen Morwani, Nikhil Vyas, Jingfeng Wu, Difan Zou, Udaya Ghai, Dean Foster,
Sham Kakade (Harvard · Kempner Institute · UC Berkeley · HKU · Amazon)
ICLR 2025 · arXiv:2410.21676 · fetched 2026-08-03 · `pdf/2410.21676.pdf`

## Substantiates
- **whitepaper §8.1, `effective batch 64 examples`** — the only controlled sweep found that decouples
  *model size* from *data size* as the driver of critical batch size, with a fitted law at 85M–1.2B.
- **§8.1, `warmup 2,000 steps`** — its warmup ablation lands on a *fraction of total steps*, not an
  absolute count.
- **§8.1, `EMA 0.999`** — its `Constant+EWA` arm is a direct measurement of "does weight averaging
  replace an LR decay", answering the same question as `hagele2024cooldown` and reaching the
  opposite-signed conclusion at large batch.

## Verified quotes

> "Overall, our results demonstrate that CBS scales primarily with data size rather than model size,
> a finding we justify theoretically through the analysis of infinite-width limits of" — Abstract

> "However, we find that CBS remains nearly invariant when scaling up N while keeping D fixed
> (Figure 1, right), suggesting that CBS weakly depends on model size N but more strongly depends on
> data size D." — §1

> "we fit the power law of critical batch size with respect to model sizes N (in million) as B ∗ =
> 93.20 ∗ N 0.47 . Our results suggest that a critical batch size around 29 to 211 would be helpful to
> efficiently optimize models below 1B on Chinchilla-optimal amount of tokens" — §3.2

(`pdftotext` drops the superscripts: the range is **2⁹ to 2¹¹ sequences**, i.e. 512–2048, at context
length 512.) **Arithmetic for SCMD**: `B* = 93.20 × 47^0.47 ≈ 93.20 × 6.11 ≈ 570 sequences` at
Chinchilla-optimal duration for a 47M model. SCMD's effective batch is **64 examples** — roughly
**9× below** the fitted critical batch even before accounting for the fact that SCMD is enormously
over-trained relative to Chinchilla (3.16B processed tokens against a Chinchilla-optimal ~0.94B),
which this paper says pushes CBS *up*.

> "keeping the data size fixed leads to a scaling law B ∗ = 621.341 ∗ N 0.087 weakly dependent on
> model size." — §3.3

Exponent **0.087**: going 47M → 145M at fixed data changes CBS by `(145/47)^0.087 = 1.10`, i.e. 10%.
**Batch size is one HP SCMD can carry from pilot to main essentially unchanged** — unlike the LR,
which SCMD's own spec halves.

> "as we enlarge the number of tokens being trained on, we see an increase of CBS, similar to what we
> have observed for training large models on chinchilla target loss." — §3.3

> "we can qualitatively understand that the increase of CBS is likely to be agnostic to model sizes
> but due to the increase in training duration." — §3.3

**The open question this raises for SCMD**: is 100 epochs over 31.6M tokens "large D" for CBS
purposes, or is CBS set by *unique* data? The theory here is an infinite-width / one-pass SGD
argument on fresh samples; nothing in it covers repetition. This is the sharpest unanswered question
in the lane.

> "our proposed constant+EWA strategy which maintains a running average of model weights ξt+1 = τ ·
> ξt + (1 − τ ) · θt to improve optimization, where θt is the actual model parameter at step t and we
> use ξ for evaluation." — §2.2

Exactly SCMD's EMA-and-evaluate-the-EMA setup.

> "We show that our constant+EWA strategy can match the efficiency of cosine scheduling and WSD,
> especially for large batch sizes (Figure 2)." — §2.2

> "EWA consistently improves model training efficiency compared to using a constant learning rate
> without it. EWA proves to be an effective approach compared to other baselines with decaying
> schemes, offering competitive performance while eliminating the need to predefine training
> durations." — Takeaway, §2.2

> "For example, a very high EWA decay rate would be needed even for a 1.2B model with a moderate
> batch size of 1024." — App. A

**Note the qualifier "especially for large batch sizes".** SCMD's batch is small, which is the
regime where `hagele2024cooldown` found averaging did *not* close the gap to a real cooldown. The two
papers are consistent if averaging substitutes for decay only once per-step gradient noise is already
low — which is an argument that SCMD needs the decay, not just the EMA.

> "learning rate from zero) over 0.25 and 0.1 and find that" — App. A

> "0.25 works best for 85M models. Therefore, we fix this" — App. A

> "in Figure 7 that using a warmup ratio of 0.25 can be a reasonable design choice as it enjoys
> consistently better" — App. A

(the paragraph is interleaved with Figure 7's axis labels in the `pdftotext` stream, so it is quoted
in fragments. Read whole: they sweep the *fraction* of training steps used for linear warmup over
{0.10, 0.15, 0.25, 0.35}, find 0.25 best at 85M and consistently better than 0.15 at 151M, and fix
the warmup at 0.25 of `t_Chin` for all model sizes.)

A **0.25 warmup fraction at 85M–151M params** is far outside anything SCMD has considered. Against
SCMD's ~301k steps that would be 75k. This is measured at batch sizes of 2¹¹–2¹³ *sequences*, which
is where warmup matters most (`kosson2024warmup` §8), so it is an upper bound rather than a
prescription — but it and the 2,000-step spec differ by 37×, and neither has been measured for SCMD.

## Caveats
- **Autoregressive decoder-only transformers, 85M–1.2B, context length 512, single pass.** SCMD is a
  masked-diffusion encoder–decoder at 47M/145M with a *random subset* of positions supervised per
  step. "Batch size" here is sequences × 512 fully-supervised tokens; converting SCMD's 64 examples
  into that unit is not well-defined, so the 570-sequence figure is an order-of-magnitude signal, not
  a target.
- The decoupling result is the strongest part and it is a **fresh-sample** result: the theory
  (infinite-width limits, power-law source/capacity least squares) assumes each step sees new data.
  Under 100× repetition the per-step gradient noise across epochs is correlated in a way that no term
  in the analysis represents.
- The `Constant+EWA` result is reported as matching cosine/WSD *for reaching a target loss*, with the
  baselines given a limited step-count search ([0.9, 1.0, 1.1]× for cosine, [0.1, 0.2, 0.3]× for WSD).
  `bergsma2025d2z` Finding 4, with a peak-LR sweep per schedule, ranks decay-to-zero above WSD.
- The CBS definition is a 20%-overhead transition point (`B* = b/(5a) + 1.2·B_opt`), chosen by the
  authors. Other definitions move the number.
