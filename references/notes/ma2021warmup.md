# ma2021warmup — On the Adequacy of Untuned Warmup for Adaptive Optimization

Jerry Ma, Denis Yarats
AAAI 2021 · arXiv:1910.04209 · fetched 2026-08-03 · `pdf/1910.04209.pdf`

## Substantiates
- **whitepaper §8.1 — `warmup 2,000 optimizer steps`.** This is the only source in the library that
  supplies a *closed-form* default for the warmup length rather than a tuned value or a fraction of
  the run: **linear warmup over `2/(1−β2)` iterations**. `kosson2024warmup` explains the mechanism
  (early update magnitude) and measures how to reduce the need for warmup; this one answers the
  question SCMD actually has, which is *how many steps*.
- **§8.1 `β = (0.9, 0.95)`.** The rule is a function of `β2` alone, which couples it directly to
  `marek2025smallbatch`'s half-life rule — the two together are what make SCMD's 2,000 either
  50× over-provisioned or roughly right, depending on a `β2` SCMD has not re-decided.

## Verified quotes

> "We then provide some “rule-ofthumb” warmup schedules, and we demonstrate that simple
> untuned warmup of Adam performs more-or-less identically to RAdam in typical practical settings.
> We conclude by suggesting that practitioners stick to linear warmup with Adam, with a sensible
> default being linear warmup over [2/(1 − β2)] training iterations." — Abstract

> "As a sensible untuned default, we recommend linear warmup over [2 · (1 − β2)^−1] iterations."
> — §1, contributions

> "We dive into the inner operation of RAdam and find that it is precisely Adam with a fixed
> warmup schedule, with the only deviation being to perform four iterations of heavy-ball momentum"
> — §1, contributions

> "We provide some simple and intuitive “rule-of-thumb” warmup schedules for Adam, all of which
> require no tuning." — §1, contributions

> "We define the effective warmup period" — §4.1

> "The constant τ is analogous to a linear warmup period, and we recommend [τ = (1 − β2)^−1] as a
> rule of thumb" — §4.2

> "we refute this analysis and provide an alternative explanation for the necessity of warmup
> based on the magnitude of the update term, which is of greater relevance to training stability."
> — Abstract

### The rule at SCMD's `β2` **[d]**

| `β2` | `2/(1−β2)` | SCMD's 2,000 steps is… |
|---|---|---|
| **0.95** (SCMD as specified) | **40** | **50× the rule** |
| 0.98 | 100 | 20× |
| 0.9976 (`marek2025smallbatch`'s half-life rule at SCMD's batch) | **833** | 2.4× |
| 0.9988 (same rule, supervised positions only) | **1,665** | **1.2× — essentially exact** |
| 0.999 (`chen2026augmentation`, 150M / 100 epochs) | 2,000 | **exactly 2,000** |

**This is the most useful single arithmetic fact in the G.4 surface for SCMD.** 2,000 steps of
warmup is not a value that follows from `β2 = 0.95` under any rule in this literature — it is the
value that follows from `β2 ≈ 0.999`. SCMD has copied a warmup length and a `β2` from *different*
recipes and they are internally inconsistent by a factor of 50. Two coherent fixes exist and they
land in different places:

1. **Keep `β2 = 0.95`, cut warmup toward ~40–200 steps.** Cheap, and consistent with
   `chen2026augmentation`, which runs 100 warmup steps at 150M on 100 epochs. Costs nothing but the
   1,960 steps (0.7% of the run) currently spent below peak LR.
2. **Raise `β2` to ≈0.998, keep warmup at 2,000.** This is what `marek2025smallbatch`'s
   token-half-life rule independently recommends for a 24,576-token step, and it makes the two
   hyperparameters agree. **This is the option two separate rules converge on**, which is the reason
   to prefer it.

Neither is free: warmup is also doing large-batch/high-LR duty that neither rule prices, which is
`kosson2024warmup`'s and `wortsman2023proxies`' territory. But *"2,000 because everyone uses
2,000"* is now a claim with a number against it.

## Caveats
- **The argument is about Adam's second-moment variance and update magnitude, not about the loss
  surface.** It bounds how long the *optimizer* needs before its preconditioner is trustworthy. It
  says nothing about how long a randomly-initialised 47M encoder-decoder needs before its
  cross-attention is doing anything, which is the other thing warmup is folk-believed to buy.
- **Scale and workloads: image classification, LM (Penn Treebank / WikiText), NMT and RL, all
  well below 1B and none masked-diffusion.** The rule is derived from Adam's algebra, so it is
  scale-free by construction — but "scale-free by construction" is a property of the derivation,
  not evidence at 47M on a `1/t`-weighted masked objective.
- **The paper is a rebuttal of RAdam**, and much of it is spent showing RAdam ≡ Adam + a fixed
  warmup. SCMD uses neither RAdam nor a tuned warmup, so only the rule-of-thumb section binds.
- **It predates the `2/(1−β2)`-vs-critical-batch-size interaction** that `zhang2024criticalbatch`
  (held) measures. Where they disagree, the critical-batch paper measures at larger scale and this
  one derives; SCMD should read them as bracketing rather than as one overriding the other.
