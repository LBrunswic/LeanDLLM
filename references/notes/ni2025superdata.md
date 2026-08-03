# ni2025superdata — Diffusion Language Models are Super Data Learners

Jinjie Ni, Qian Liu, Longxu Dou, Chao Du, Zili Wang, Hang Yan, Tianyu Pang, Michael Qizhe Shieh
(NUS · Sea AI Lab · StepFun) · arXiv:2511.03276 · fetched 2026-08-03 · `pdf/2511.03276.pdf`

## Substantiates
- **C2 and R4.** This is the strongest and most directly matched evidence for C2 that exists —
  and it is also the paper that shows **R4's answer depends on *when* you measure it**.
- **§8.1 / P5 monitoring** — it is the source for "do not early-stop on validation loss under heavy
  repetition", and it measures the crossover **on code** (Python), not natural language.

## Verified quotes

> "Under strictly controlled pre-training settings, we observe a Crossover: when unique data is
> limited, diffusion language models (DLMs) consistently surpass autoregressive (AR) models by
> training for more epochs. The crossover shifts later with more or higher-quality data, earlier
> with larger models, and persists across dense and sparse architectures." — Abstract

**This is the finding that most endangers R4 as designed.** A crossover means the sign of
(diffusion − AR) *changes during training*. Reading it once, at one checkpoint, samples a curve at a
point the design has not justified.

> "Under compute-bound settings—where data is abundant—AR models fit the training distribution more
> effectively and achieve stronger end-of-training performance." — §3.2

> "As the number of unique tokens increases, the crossover shifts later (0.5–1.5B) or beyond our
> observable range (1.5–96B)." — §3.2

> "As shown in Figure 3, the crossover shifts consistently earlier with larger models." — §3.3

SCMD's pilot is **47M parameters** — 21× smaller than the 1B models the crossover was localised on.
"Earlier with larger models" run backwards says **SCMD's 47M pilot should cross *later* in epochs
than anything in this paper**, and 100 epochs is at the low end of where these curves cross.

> "Our results indicate that DLMs exhibit more than a threefold higher effective data efficiency
> compared to AR models. Empirically, a DLM trained on only 0.5B unique tokens (not fully converged)
> achieves comparable performance to an AR model trained on 1.5B unique tokens (converged)." — §3.2

**The code arm** (§4) is the closest thing in the literature to SCMD's data type:

> "Models are trained on 10B unique Python tokens for ≈150 epochs, where 10B is an amount
> representative of practical high-quality data availability for certain programming languages." — §1

> "On HumanEval and HumanEval +, the crossover time is delayed" — Figure 13

i.e. on the *generative, functional-correctness* benchmarks the crossover arrives **later** than on
the multiple-choice ones. Verified pass@1 is a functional-correctness metric.

**The validation-loss result, and its limit.**

> "When models get "overfit" on pre-training validation sets, their performance on down-stream
> evaluations doesn't necessarily drop, and may keep improving till the end of training." — Figure 8

> "This phenomenon arises because validation loss is measured as an absolute Cross-Entropy loss
> (Negative Log-Likelihood, NLL), whereas accuracy on multiple-choice benchmarks depends on
> comparing the relative Cross-Entropy losses across options." — §5

**The stated mechanism is multiple-choice-specific and does not apply to SCMD.** A Lean proof is
generated, not ranked against distractor options; there is no ΔNLL between alternatives to keep
widening. The paper extends the claim to generative tasks only as a hypothesis:

> "A similar rationale applies to generative evaluations, where choices are made at the token rather
> than sentence level, and we hypothesize that being mistakenly overconfident on non-essential
> tokens has limited impact on the overall task." — §5

> "It is important to note that validation loss overfitting does not immediately imply a decline in
> model capability—actual performance degradation typically occurs much later" — §6

> "the epoch at which a model begins to overfit positively correlates with the unique data size and
> negatively correlates with model size" — §6

**On the fairness of the comparison itself**, the authors' own limitations section:

> "practical inference performance is sensitive to choices that are still under-explored at
> scale—masking schedules, denoising weights, step counts, and decoding policies—which complicates
> fair, apples-to-apples comparisons with heavily optimized AR pipelines." — §7.3

> "diffusion objectives optimize a variational bound rather than a normalized left-to-right
> likelihood, so perplexity is not directly comparable" — §7.3

> "heavy data reuse heightens contamination and memorization risk" — §7.3

The last one is a live concern for SCMD specifically: 100 epochs over 192,836 mathlib proofs, with a
held-out split drawn from the same mathlib, is exactly the setting where memorisation is cheap.

> "repeating the given 10B tokens for 10 epochs leads to only mild short-term degradation, more than
> the 4 epochs empirically observed in Muennighoff et al. (2023)." — §3.2

## Caveats
- **The models are 1B–8B; SCMD's pilot is 47M.** Every crossover in this paper was localised at a
  scale 20–170× larger. The stated scaling direction (larger → earlier) predicts SCMD crosses later,
  but the paper never measured below 1B and gives no functional form for crossover epoch.
- The unique-data budgets are 0.5B–96B tokens. SCMD's is **31.6M** — 16× below the smallest point.
  The "0.5B is a realistic regime" framing is the paper conceding it did not go lower.
- Downstream metrics are HellaSwag/MMLU (multiple choice) plus HumanEval/HumanEval+ (pass@1 on
  Python). Neither is a verifier over a formal language with a sufficiency guarantee. The
  *direction* transfers; the crossover epoch does not.
- Decoder-only DLMs on unconditional text/code. No premise encoder, no cross-attention, no pointer
  head, no conditioning that is never corrupted.
- "This is an initial draft that will be further improved" — not peer-reviewed. Its sibling
  `ni2025quokka` shares authors, infrastructure and therefore failure modes; treat the two as one
  piece of evidence, not two.
- The three attributed mechanisms (any-order, super-dense compute, Monte-Carlo augmentation) are
  argued from ablations at 1B, not isolated by theory. `xu2026dataconstrained` measures a
  *competing* explanation — that masking is a regulariser AR can also have.
