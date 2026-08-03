# kumar2024precision — Scaling Laws for Precision

Tanishq Kumar, Zachary Ankner, Benjamin F. Spector, Blake Bordelon, Niklas Muennighoff,
Mansheej Paul, Cengiz Pehlevan, Christopher Ré, Aditi Raghunathan
arXiv preprint (v2, 2024-11-30; Harvard · Stanford · MIT · Databricks · CMU) · arXiv:2411.04330 ·
fetched 2026-08-03 · `pdf/2411.04330.pdf`

## Substantiates
- **whitepaper §8.1 — `bf16 autocast`, and the standing question of whether 16-bit costs SCMD
  anything.** This is the only fitted scaling law for training precision in the library: **465
  pretraining runs, up to 1.7B parameters and 26B tokens**, with weights, activations and KV cache
  varied independently. It is what lets "bf16 is fine" be a measured claim rather than a habit.
- **§5.4 / R11 — the fp8 temptation.** If §5.4's throughput figures come back tight on node1, the
  obvious lever is lower precision. This paper prices that lever and says where it stops paying.
- **§2.3's compute accounting.** The paper's `C ∝ N·D·P` form makes precision a third allocation
  axis beside `N` and `D`, which is the frame §2.3 currently does not have.

## Verified quotes

> "We propose that training in lower precision reduces the model’s effective parameter count,
> allowing us to predict the additional loss incurred from training in low precision and post-train
> quantization." — Abstract

> "We fit on over 465 pretraining runs and validate our predictions on model sizes up to 1.7B
> parameters trained on up to 26B tokens." — Abstract

> "In practice, we use a BF16 model as the “infinite-precision” model, finding no real difference if
> we use an FP32 model or even a functional fit estimating [P_w → ∞] based on our integer
> quantization loss results." — App., deriving the effective-parameter fit

> "We use “high precision” to mean 16-bit or above." — §2, *Notation*

> "which reveals that in general the optimal pretraining precision is independent of compute budget."
> — §4.3.2

> "de-facto practice of training models in 16-bit may be suboptimal. Second, the race to low
> precision training may have to stop before going below 4-bits, since this would force model sizes
> to become disproportionately (more than 4x) larger to maintain loss scaling" — §4.3.2

> "When N, D, P are optimized jointly, compute-optimal pretraining precision is independent of
> compute. 16-bit has many unnecessary bits, and 4-bit requires increasing the model size
> disproportionately to maintain loss scaling. Our fits imply that 7-8 bits are compute-optimal."
> — Finding 3

> "For inference, we find that the degradation introduced by post-training quantization increases as
> models are trained on more data, eventually making additional pretraining data actively harmful."
> — Abstract

## What applies to SCMD and what does not

- **The load-bearing sentence for SCMD is the incidental one.** Across 465 runs the authors use a
  **BF16 model as their "infinite-precision" reference, finding no real difference from FP32.** That
  is the strongest published warrant that SCMD's `bf16 autocast` is numerically free — and it is
  consistent with `zamirai2021bfloat16`'s decomposition, which locates the whole 16-bit penalty in
  the *weight update*, which SCMD performs in fp32. Two independent lines of evidence, same
  conclusion: **the bf16 half of §8.1 costs nothing; the fp32-master half is what is doing the work.**
- **"16-bit has many unnecessary bits" is not licence to go lower here.** The 7–8-bit optimum is
  derived under joint optimisation of `(N, D, P)` at fixed `C ∝ N·D·P` — i.e. it says *if you can
  spend the saved compute on a bigger model, do*. SCMD's `N` is fixed by a 24 GB card and its `D` is
  fixed by mathlib; there is no free axis to spend into, so the optimisation the finding rests on
  is not available. Its other half — 4-bit forces disproportionately larger models — is the
  operative one.
- **The post-training-quantisation results do not apply at all**, and this note says so rather than
  borrowing their authority. SCMD does no PTQ; it evaluates fp32 EMA weights through a Lean
  verifier. The headline "overtrained models degrade more when quantized" is about `δ_PTQ`, and
  SCMD's `δ_PTQ` is identically zero.
- **SCMD is not "overtrained" in this paper's sense, which is worth stating because the phrase
  invites the opposite reading.** `D/N` here is *unique* tokens per parameter; SCMD's is
  `31.6M / 145M ≈ 0.22`, roughly 100× **below** Chinchilla, not above it. What SCMD has is 100
  *presentations* of a small `D`, which is `muennighoff2023scaling`'s and `hernandez2022repeated`'s
  axis, not this paper's. Nothing here speaks to repetition.

## Caveats
- **Decoder-only autoregressive, OLMo-style, single-epoch on Dolma; fits done in integer type and
  validated in floating-point.** No encoder-decoder, no diffusion objective, no repetition.
- **The precision axis is applied to weights/activations/KV-cache, not to optimizer state or to the
  master copy.** The paper never studies the fp32-master-vs-bf16-weights question that
  `micikevicius2018mixed` and `zamirai2021bfloat16` answer; its "BF16 model" already has whatever
  master-weight convention its codebase uses. Do not read it as evidence that bf16 *weights* are
  safe.
- **`lourie2025unreliable` (held) is the standing caveat on all of it**: these are validation-loss
  scaling laws, and R4's gate is verified pass@1.
