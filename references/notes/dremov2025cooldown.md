# dremov2025cooldown — Training Dynamics of the Cooldown Stage in Warmup-Stable-Decay Learning Rate Scheduler

Aleksandr Dremov, Alexander Hägele, Atli Kosson, Martin Jaggi (EPFL)
TMLR 2025 · arXiv:2508.01483 · fetched 2026-09-16 · `pdf/2508.01483.pdf`

*(Added 2026-09-16 with Tier K. Shares an author with `hagele2024cooldown`; this is the follow-up
that analyses only the cooldown.)*

## Substantiates
- **P17's `optim.cooldown_beta2`.** A higher AdamW `β2` during the cooldown consistently improves
  the result, and the gains from tuning the optimiser's half-life in the cooldown are comparable to
  the gains from choosing the cooldown shape. This is the literature-consistent reading of s37-tuned
  (`β2 = 0.999` better early, overfits late) that motivated switching `β2` only at the decay.
- **The cooldown shape is a bias-variance trade-off**, with `sqrt`-like shapes robust across the
  `β` range — the default shape the house WSD implementation offers.

## Verified quotes

> "Our analysis reveals that different cooldown shapes reveal a fundamental bias-variance trade-off
> in the resulting models, with shapes that balance exploration and exploitation consistently
> outperforming alternatives." — Abstract

> "Notably, we observe consistent improvements with higher values of β2 during cooldown." — Abstract

> "Therefore, modifying AdamW parameters during cooldown is worthwhile, as performance improvements
> can be comparable to those achieved through cooldown shape selection." — §6.2

> "it is noticeable that performance greatly depends on β2 variations, with surprisingly large values
> tending to yield the best results." — §6.2

## Scale validated at
A **210M** decoder-only transformer, single-pass language-model pretraining, with the stable phase
shared and only cooldown hyperparameters varied; validation perplexity is the metric.

## Relevance to SCMD P17
- Admitted by D4 (step pinned near `38/η`, `cohen2022adaptive`): if the step is at stability, the
  decay is the lever and `β2` in the decay is a second one.
- The study is single-pass; SCMD's s37-tuned observation is that high `β2` *overfits late* under
  repetition. Switching `β2` only at the decay is the design that uses this paper's finding without
  running high `β2` through the whole run — whether that avoids the late overfit is P17's
  measurement, not this paper's.

Quotes re-derive with: `pdftotext -q references/pdf/2508.01483.pdf - | grep -n '<phrase>'`.
