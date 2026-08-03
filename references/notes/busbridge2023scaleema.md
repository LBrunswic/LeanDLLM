# busbridge2023scaleema — How to Scale Your EMA

Dan Busbridge, Jason Ramapuram, Pierre Ablin, Tatiana Likhomanenko, Eeshan Gunesh Dhekane,
Xavier Suau, Russ Webb (Apple)
NeurIPS 2023 · arXiv:2307.13813 · fetched 2026-08-03 · `pdf/2307.13813.pdf`

## Substantiates
- **whitepaper §8.1 — `EMA 0.999`, and the fact that the number is meaningless without the batch
  size it was quoted at.** This is the only source that states the decay↔batch relation as a *rule*
  with a derivation: `ρ̂ = ρ^κ` for batch `B̂ = κB`. SCMD's effective batch is **64 examples**, an
  order of magnitude below the batches most published EMA momenta were tuned at, so the transported
  value is not 0.999.
- **§8.1 — "the EMA weights are what gets evaluated".** §3.2 is exactly that configuration
  (Polyak-Ruppert averaging, EMA used at inference in place of the target model) rather than the
  teacher/distillation use the EMA literature is mostly about.
- **§8.1 / P5 — the EMA shadow in float64.** The rule fixes *which* momentum; the numerics of
  holding it are `zamirai2021bfloat16`'s and `micikevicius2018mixed`'s half of the same question.

## Verified quotes

> "Prior works have not considered the optimization of the model EMA when performing scaling,
> leading to different training dynamics across batch sizes and lower model performance. In this
> work, we provide a scaling rule for optimization in the presence of a model EMA and demonstrate
> the rule’s validity across a range of architectures, optimizers, and data modalities." — Abstract

> "When computing the EMA update (Definition 1.1) of a model undergoing stochastic optimization
> with batch size [B̂ = κB, use a momentum ρ̂ = ρ^κ] and scale other optimizers according to their
> own scaling rules." — Definition 1.2, *EMA Scaling Rule*

> "the EMA update momentum should be scaled exponentially with the batch size" — §1, contribution 1

> "where the model EMA is used during inference instead of the target model" — §1, contribution 3(i)

> "The base momentum [ρ_B] = 0.9999 at batch size 1024 was found by hyperparameter optimizing for
> EMA test performance, and we seek to achieve this optimized performance at different batch sizes."
> — §3.2

> "we stress that not changing the momentum at every scaling [κ] induces large approximation error,
> indicating there is merit to using the EMA Scaling Rule." — §3.1

> "We observe that model EMA top-1 is approximately 0.2% to 0.3% higher than the target model."
> — §3.2

### The rule at SCMD's batch **[d]**

`ρ̂ = ρ^κ` with `B̂ = κB`. Taking any large-batch recipe that quotes `ρ = 0.999`, transporting it to
SCMD's 64 examples:

| quoted at batch | κ to reach 64 | transported `ρ` | horizon `1/(1−ρ)` |
|---|---|---|---|
| 1024 | 1/16 | **0.999937** | **≈ 16,000 steps** |
| 512 | 1/8 | 0.999875 | ≈ 8,000 steps |
| 64 (SCMD as specified) | 1 | 0.999 | **1,000 steps** |

**SCMD's EMA averages over 1,000 optimizer steps ≈ 64,000 example-presentations ≈ 0.35 of one
epoch** (2,848 optimizer steps per epoch at main tier, from 284,800 steps / 100 epochs; half-life
`ln½/ln 0.999 = 693` steps ≈ 0.24 epochs). Under the scaling rule, "0.999" in a large-batch recipe
corresponds to **0.99994 at batch 64**, a ~16× longer horizon covering ~5.6 epochs.

**Why the epoch boundary is the number to look at, and this is SCMD-specific.** SCMD resamples
distractors *per epoch* and reshuffles per epoch, so the training distribution has a period of
2,848 steps. An EMA whose horizon is shorter than that period cannot average across it — it tracks
whatever slot mixture the current epoch happens to present. Whether that matters is unmeasured, but
it is the one structural reason SCMD's EMA horizon should be chosen against the *epoch length*
rather than copied from a single-pass recipe, and no source in the library measures it.

## Caveats
- **Derived for SGD under the Goyal et al. (2017) assumptions and extended to Adam via the Adam
  Scaling Rule; validated on ResNet/ImageNet, a CTC transformer on LibriSpeech, pseudo-labelling and
  BYOL ViTs.** No language modelling, no diffusion objective, no encoder-decoder. It is a statement
  about the SDE limit of an EMA over a stochastic trajectory, which is objective-agnostic in its
  derivation and unvalidated on SCMD's objective in its evidence.
- **The rule is about *preserving* a trajectory across batch sizes, not about *choosing* a good
  momentum.** It converts a known-good `(ρ, B)` pair into another batch size. It cannot tell SCMD
  whether 0.999-at-64 is better or worse than 0.99994-at-64 in absolute terms — only that the two
  are not interchangeable and that the second is what a large-batch 0.999 becomes.
- **The paper's own limitation is warm-up:** it reports that pseudo-labelling and SSL dynamics
  *during optimizer warm-up* are not always replicable at large batch under the rule alone, and
  introduces Progressive Scaling to fix it. SCMD's warmup is 2,000 steps against a 1,000-step EMA
  horizon, so the EMA is still substantially initialisation-dominated when the LR reaches peak.
- **`marek2025smallbatch` cites this rule as the precedent for its own `β2` half-life rule** and
  notes the difference (theirs is for optimizer moments, this one for weight averaging). The two
  are the same shape of argument applied to two different exponential averages, which is a reason
  to apply them together rather than to pick one.
