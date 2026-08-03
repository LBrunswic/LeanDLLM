# agarwal2021precipice — Deep Reinforcement Learning at the Edge of the Statistical Precipice

Rishabh Agarwal, Max Schwarzer, Pablo Samuel Castro, Aaron Courville, Marc G. Bellemare
(Google Research, Brain Team · Mila, Université de Montréal)
NeurIPS 2021 (Outstanding Paper Award) · arXiv:2108.13264 · fetched 2026-08-03 ·
`pdf/2108.13264.pdf`

## Substantiates
- **R4's arm count and reporting format.** The library now holds three sources saying SCMD's
  single-seed comparison is under-powered (`sellam2022multiberts`, `picard2021seed`,
  `zhao2026stilltransfer`) and two saying how to size the *eval set* (`miller2024errorbars`,
  `card2020power`). **None says what to do when you can only afford 2–3 runs per arm**, which is
  SCMD's actual constraint: one pilot run is ~21.5 h on a single 4090. This is the methodology paper
  written for exactly that regime.

## Verified quotes

The problem, which is R4's:

> "Most published results on deep RL benchmarks compare point estimates of aggregate performance such
> as mean and median scores across tasks, ignoring the statistical uncertainty implied by the use of
> a finite number of training runs." — Abstract

> "we argue that reliable evaluation in the few-run deep RL regime cannot ignore the uncertainty in
> results without running the risk of slowing down progress in the field." — Abstract

> "Since any performance estimate based on a finite number of runs is a random variable, we argue that
> it should be treated as such." — §1

The prescription, and its explicit budget:

> "As a practical solution that is easily applicable with 3-10 runs per task, we identify three
> statistical tools" — §1

> "we advocate for reporting interval estimates of aggregate performance and propose performance
> profiles to account for the variability in results, as well as present more robust and efficient
> aggregate metrics, such as interquartile mean scores, to achieve small uncertainty in results." —
> Abstract

Why *more runs* is not the answer available:

> "While claiming improvements with 3 or fewer runs may naturally raise eyebrows, folk wisdom in
> experimental RL suggests that 20 or 30 runs are enough." — §3

> "we find that this number is closer to 50–100 runs in Atari 100k – far too many to be
> computationally feasible for most research projects." — §3

The statistical-efficiency argument that makes 3–10 runs usable:

> "While median is more robust to outliers than IQM, this robustness comes at the expense of
> statistical efficiency, which is crucial in the few-run regime: IQM results in much smaller CIs" — §4.3

> "and is able to detect a given improvement with far fewer runs" — §4.3

And a second metric worth stealing wholesale for a two-arm comparison:

> "another possible metric to consider is the average probability of improvement – this metric shows
> how likely it is for X to outperform Y on a randomly selected task." — §4.3

> "Note that, unlike IQM and optimality gap, this metric does not account for the size of
> improvement." — §4.3

## Caveats
- **Deep reinforcement learning benchmarks** (Atari 100k / ALE, Procgen, DeepMind Control Suite), not
  language models and not pretraining. RL's run-to-run variance is famously larger than supervised
  pretraining's; the *magnitudes* here do not transfer.
- **Its unit of aggregation is a suite of `M` tasks × `N` runs.** SCMD has one "task" (verified
  pass@1 on a held-out target set) and would be aggregating over *targets*, which are not
  exchangeable in the same way tasks are — a stratified bootstrap over targets is a different object
  from a stratified bootstrap over tasks. The tooling transfers; the theory needs restating.
- IQM discards the top and bottom 25%, which is a deliberate robustness/bias trade. On a binary
  per-target outcome (verified or not) the natural analogue is a bootstrap over targets *and* seeds
  jointly, not a trimmed mean of run scores — the paper's `rliable` library implements the stratified
  bootstrap that does this.
- Written in 2021, before the language-model evaluation literature (`miller2024errorbars`,
  `hochlehnert2025soberlook`) restated much of it for LMs. Read it for the few-run regime
  specifically, which those two do not cover.

## What it settles for SCMD
**It makes "2–3 seeds per arm" a defensible protocol instead of a compromise, provided the reporting
changes with it.** The second pass's Finding 9 recommended running the pilot 2–3 times per arm
(~5.4 days for three) and reporting the between-seed spread beside the p-value. This paper is the
citation for that being a *method* rather than a shortfall: with 3–10 runs you report **interval
estimates via a stratified bootstrap**, not point estimates, and you choose an aggregate whose
variance is small at that `N`.

Concretely for R4, and each of these is cheap relative to the GPU time already committed:

1. **Bootstrap over both axes.** Resample targets *and* seeds (SCMD has two seed axes: pretraining,
   and — per `hochlehnert2025soberlook` — decoding). Report a 95% interval on the pass@1 difference.
   McNemar's test stays, but as one line beside the interval, not as the verdict.
2. **Report the average probability of improvement.** For a two-arm gate this is the most legible
   statistic in the paper: over randomly drawn (target, seed) pairs, how often does diffusion beat
   AR? It is exactly what "beats a matched autoregressive baseline" means in words, it needs no
   effect-size assumption, and it degrades gracefully at `N = 3`.
3. **Refuse the folk-wisdom framing in both directions.** The paper's own finding is that the number
   of runs needed for a *point estimate* to be trustworthy is far larger than anyone runs — so R4
   must not claim "3 seeds is enough to be sure", only "here is the interval, and here is whether it
   excludes zero". An R4 that fires on a difference smaller than its own interval has not fired.

**Handoff to G.5:** this sits on the boundary with `card2020power`, `miller2024errorbars` and
`mollersen2025multiplicity`. It is filed in G.4 because the decision it drives is *how many training
runs to budget*, which is a P4/P5 GPU-scheduling decision, not an eval-set design decision.
