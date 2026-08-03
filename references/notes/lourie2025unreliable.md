# lourie2025unreliable — Scaling Laws Are Unreliable for Downstream Tasks: A Reality Check

Nicholas Lourie, Michael Y. Hu, Kyunghyun Cho (New York University · Prescient Design · CIFAR LMB)
arXiv:2507.00885 · fetched 2026-08-03 · `pdf/2507.00885.pdf`

## Substantiates
- **The `C_crit`-is-a-loss-crossover open item** (`references/DISCREPANCIES.md`, "Unsourced risks").
  SCMD's C2 argument comes from `prabhudesai2025diffusion`'s **validation-loss** crossover; R4's gate
  is **verified pass@1**. This paper measures how often a loss→downstream inference is even valid,
  and the answer is: 39% of the time.

## Verified quotes

> "we conduct a meta-analysis of existing data on downstream scaling laws, and we find that
> predictable scaling only occurs in a minority of cases: 39% of the time. Moreover, seemingly benign
> changes to the experimental setting can completely change the scaling behavior." — Abstract

> "Revisiting a prior study (Gadre et al., 2025), we only find predictable scaling in a minority of
> cases: 39%. Phenomena like emergence or inverse scaling can actually be quite common, occurring for
> many downstream tasks" — §1

> "Choosing a different dataset for the validation perplexity can flip scaling trends. For instance,
> models pretrained on one corpus might appear to improve faster than another, but this trend can
> reverse with different validation data" — §1

**This is the sharpest form of the warning for SCMD**: the *ordering of two training recipes* can
reverse purely by changing the validation corpus. SCMD's validation set is a seed-0 file split of
mathlib — one arbitrary choice, never varied.

> "Scaling behavior from one experimental setup can qualitatively change under another; a task with
> predictable scaling could become nonmonotonic or even show no trend at all" — §1

> "Are the experimental choices of Gadre et al. (2025) abnormal? On the contrary, all three of
> pretraining corpora, validation datasets, and downstream tasks are from well-known sources in the
> literature." — §4

> "Irregular scaling occurs within popular tasks and is easy to find." — §4

The six categories the 46 tasks are sorted into (§1, Figure 1): linear, **inverse**, **nonmonotonic**,
**noisy**, **trendless**, **breakthrough**. Only the first is extrapolable.

> "inverse Performance decreases as loss improves." — Appendix, category definitions

> "Better perplexity does not always translate to better downstream performance (§3); perplexity is
> not all you need. Even when holding pretraining and validation data the same, more often than not a
> predictable scaling law does not exist at all (§4)." — §6

> "one must establish predictable scaling for the given task before relying on it." — §6

> "Until we better understand why predictable scaling arises and its sufficient conditions,
> investigators must verify scaling laws in their own settings." — §6

**The actionable form for SCMD**: before R4 is read as evidence about the main-150M run, SCMD must
show that verified pass@1 is *monotone in validation loss on its own data* — by evaluating pass@1 at
several pilot checkpoints, not one. That is the same instrument `ni2025superdata`'s crossover
requires, so one design satisfies both.

## Caveats
- The meta-analysis is over decoder-only AR models, 20M–7B, on multiple-choice and QA benchmarks.
  **No diffusion models, and no functional-correctness metric.** There is no published evidence
  either way on whether MDM loss → verified pass@1 is one of the well-behaved 39%.
- The 39% figure is specific to Gadre et al.'s 46-task set and their fitting choices; it is a
  prevalence estimate, not a probability that SCMD's own task misbehaves.
- The paper's remedy is "verify in your own setting", which for SCMD means *more* verification
  compute, on a project whose eval cost is already a Lean REPL per sample.
- Notably, one of its failure modes — "trendless ... comes from the models spanning too small a
  validation loss range" — is a *design* artifact SCMD can avoid cheaply by evaluating early
  checkpoints as well as late ones.
