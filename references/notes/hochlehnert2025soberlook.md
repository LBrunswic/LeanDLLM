# hochlehnert2025soberlook — A Sober Look at Progress in Language Model Reasoning: Pitfalls and Paths to Reproducibility

Andreas Hochlehnert, Hardik Bhatnagar, Vishaal Udandarao, Samuel Albanie, Ameya Prabhu,
Matthias Bethge
(Tübingen AI Center, University of Tübingen · University of Cambridge)
COLM 2025 · arXiv:2504.07086 · fetched 2026-08-03 · `pdf/2504.07086.pdf`

## Substantiates
- **R4, and specifically the variance source SCMD's plan does not name.** `sellam2022multiberts` and
  `picard2021seed` (both held) cover the *pretraining* seed; `miller2024errorbars` covers eval-set
  size; `card2020power` covers McNemar's discordant cell. **None covers the decoding seed**, and
  SCMD's gate is verified pass@1 from a *stochastic* 32–64-step diffusion sampler. This is the only
  source in the library that measures pass@1's seed variance directly and says how many draws it
  takes to stabilise.
- **§9 evaluation protocol and `make report` hygiene** — it also measures the effect of the hardware
  and software stack on the same checkpoint, which is the cross-host question the repo's
  `Host:`-trailer discipline exists for.

## Verified quotes

The scope of the sensitivity:

> "we conduct a comprehensive empirical study and find that current mathematical reasoning benchmarks
> are highly sensitive to subtle implementation choices—including decoding parameters, random seeds,
> prompt formatting, and even hardware and software configurations." — Abstract

The measurement, at 20 seeds per model over nine models:

> "We find significantly high Pass@1 variation across 20 different random seeds for nine models" —
> Fig. 2 caption

> "Pass@1 values show surprisingly high standard deviation—ranging from 5 to 15 percentage points
> across seeds." — §3.2

> "A change in just one question shifts Pass" [@] "1 by 2.5-3.3 percentage points." — §3.2

> "Single-seed evaluations on small datasets are highly unstable. Accurate reporting requires
> averaging over multiple seeds." — §3.2, Takeaway 1

> "Small benchmarks like AIME'24 (30 samples) yield unreliable comparisons—single-question
> differences shift Pass" [@] "1 by 3%, making rankings unstable when models cluster around similar
> performance levels." — §3.2, Takeaway 2

The number of draws:

> "finding that the variance is extremely high for small K and significantly reduced by K = 30. This
> suggests that using multi-seed evaluations (K" — Fig. 3 caption

> "Bootstrapping over 30 runs substantially stabilizes Pass" [@] "1 estimates and should be considered
> a minimal standard for reliable evaluation." — §3.2.1, Takeaway 3

Sampling parameters are a second axis, and reproducibility trades against measured performance:

> "we observe consistently large variations in performance (upto 15%) induced by changing the
> temperature" — Fig. 4 caption

> "a more reproducible estimate is associated with significant drops in measured performance,
> highlighting a consistent tradeoff between reproducibility and high performance." — §3.2.2

And the stack itself:

> "Performance can also vary due to non-obvious factors like hardware and evaluation framework—yet
> this is rarely acknowledged." — §3.4

> "We evaluated the same model across five different compute clusters, each with varying GPU types
> and memory configurations." — §3.4

## Caveats
- **1.5B and 7B decoder-only AR models, evaluated not trained.** Every number is an *inference-time*
  seed effect on an existing checkpoint; none of it is about pretraining seeds or about diffusion.
- **The magnitudes are driven by benchmark size.** AIME'24 has 30 items and AMC'23 has 40, so the
  5–15-point standard deviations are largely a small-`n` binomial effect. SCMD's eval set is a
  held-out slice of a 192,836-example corpus and can be made much larger, which shrinks this term —
  the *mechanism* transfers, the *magnitude* does not.
- `K ≥ 30` is a recommendation calibrated on those small benchmarks; it is not a general theorem, and
  the paper does not derive a required `K` as a function of eval-set size and effect size (that is
  `miller2024errorbars`' job).
- Long-context truncation (32k) and chat-template formatting are large confounds in their setting and
  have no SCMD analogue.

## What it settles for SCMD
**It names the variance term R4 is missing on the *evaluation* side, and it is the cheap one to fix.**

SCMD's R4 as specified is one diffusion checkpoint against one AR checkpoint, McNemar's test on
verified pass@1. There are now three independent variance sources in the library, and the plan
budgets for none of them:

| source | held entry | SCMD's exposure |
|---|---|---|
| pretraining seed | `sellam2022multiberts`, `picard2021seed`, `zhao2026stilltransfer` | one run per arm |
| eval-set size | `miller2024errorbars`, `card2020power` | unstated |
| **decoding seed** | **this entry** | **the sampler is stochastic and `k = 1`** |

The third is the one SCMD can close for the price of GPU inference rather than GPU training.
**Concretely: report pass@1 as a mean over ≥30 decoding seeds per checkpoint with a bootstrap
interval, not as one number**, and hold temperature and the unmasking rule fixed and *recorded*
across both arms — the paper's Takeaway 4 shows temperature alone moves accuracy by up to 15 points,
which for SCMD is the confidence-ordered-unmasking knob `olausson2026twotemperatures` (held) already
warns maximises pass@1 while flattening pass@k.

Two further carry-overs:
- **The "tune the sampling parameters per model" recommendation is the decoding-time twin of
  `choi2019comparisons`' tuning-protocol argument.** A matched AR baseline evaluated at the diffusion
  arm's temperature is not matched. Each arm gets its own decoding sweep, same budget, both reported.
- **The hardware/framework result corroborates the repo's own `Host:` discipline**: the same
  checkpoint scored differently across five clusters. SCMD already refuses a `gpu24` attestation from
  the laptop; this is the published reason that refusal is not pedantry, and it extends to the eval
  path (`vllm`/torch version, kernel selection), not just to throughput claims.
