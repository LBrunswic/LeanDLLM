# chen2026augmentation — Demystifying Training-Time Augmentation for Data-Constrained Language Model Pretraining

Michael K. Chen, Xikun Zhang, Fan Bai, Zhengding Hu, Zhen Wang
arXiv preprint (v2, 2026-06-19; UC San Diego · RMIT · Bloomberg AI) · arXiv:2606.16246 ·
fetched 2026-08-03 · `pdf/2606.16246.pdf`

## Substantiates
- **whitepaper §8.1 and §2.3/C2 — this is the closest published run to SCMD's, and it is not
  close on architecture but exact on regime.** A **150M-parameter** model, **75M tokens**, **100
  epochs by default**, one fixed corpus, `peak LR 6e-4`, `grad clip 1.0`, AdamW. SCMD is 145M,
  31.6M tokens, 100 epochs, `peak LR 3e-4`, `grad clip 1.0`, AdamW. Every other pretraining-recipe
  source in the library is ≥1B on single-pass data.
- **§8.1 `warmup 2,000` and `wd 0.1`** — it is the one source that states both at SCMD's scale and
  epoch count, and it states **100 warmup steps** and **`wd = 0.033`**.
- **§8.1 LR schedule** — it runs **WSD, not cosine**, in exactly the fixed-corpus many-epoch setting
  where question (b) is open, and gives the reason (checkpoint reuse across decay restarts).
- **§8.1 dropout / regularisation under repetition, and C2's mechanism.** Its whole subject is
  whether corrupting the input keeps epochs useful, which is the AR-side statement of why SCMD
  believes masked diffusion tolerates 100 epochs.

## Verified quotes

> "Standard autoregressive (AR) pretraining overfits severely in this setting, reaching its optimum
> early and then continuously deteriorating. We investigate training-time data augmentation as a
> regularizer to mitigate this overfitting and enable productive training for hundreds of epochs on
> the same data." — Abstract

> "The model reaches its minimum loss of 4.015 at epoch 16, after which loss increases monotonically
> for the remainder of training. Standard AR pretraining collapses into memorization within the
> first 20% of training, rendering continued training counterproductive." — §4.1

> "In the data-constrained regime, naive repetition is self-defeating: standard AR pretraining stops
> improving early and then actively degrades, so the real question is how to keep more epochs useful
> rather than harmful." — Finding 1

> "Diffusion offers a contrast: a diffusion model learns to reconstruct data from many sampled noise
> levels, so across training each sequence is seen through a continually changing set of corrupted
> views." — §1

> "The robustness itself, though, is usually attributed to a concrete property of the objective:
> each sequence is presented as many varied, stochastic views, so the model rarely solves the same
> prediction problem twice." — §1

> "The form of corruption matters: replacing tokens with plausible-but-wrong ones regularizes better
> than masking, because the model must judge correctness from context instead of detecting an
> obvious gap." — Finding 2

> "A useful training view stays close to the evaluation task" — Finding 3

> "our 75M-token corpus therefore places us roughly 40× below the compute-optimal budget,
> intentionally targeting the data-constrained regime" — §3, *Dataset*

> "We use a peak learning rate of [6 × 10^−4], a weight decay of 0.033, and 100 warmup steps.
> Gradient norm clipping is applied at 1.0. The global batch size is 512 sequences of 2,048 tokens."
> — App. D

> "We train with the Warmup-Stable-Decay (WSD) learning rate schedule (Hägele et al., 2024), which
> decouples a constant stable training phase from a short final decay." — §3

> "WSD achieves validation loss comparable to a cosine schedule while reducing training costs by
> allowing the stable-phase checkpoint to be reused across multiple decay restarts." — §3

> "When token noise is set at 15%, adding it to any R2L + offset pair raises minimum loss while
> delaying the point of overfitting" — §4.5

> "at 150M parameters, individual task scores are highly variable, and differences of 0.05 in
> validation loss correspond to differences of only 1–2 pp in mean accuracy" — §4.7

### The rows that matter for SCMD

| configuration | min val loss | epoch of the minimum |
|---|---|---|
| baseline AR, no augmentation | 4.015 | **16** |
| best individual (random replacement 15%) | 3.841 | 28 |
| best overall (random 5% + R2L 50% + `i≤5` exp.) | **3.805** | 68 |
| heaviest corruption (mask 15% + R2L + `i≤2`) | 4.003 | **176** |

**The trade is monotone and it is the whole finding: stronger corruption buys later overfitting and
costs minimum loss.** An unaugmented AR model in this regime is *done at epoch 16*; the strongest
corruption pushes the turn to epoch 176 but ends at essentially the unaugmented model's loss.

## What this changes for SCMD

- **It is the strongest AR-side corroboration of C2 the library has, and it is measured at SCMD's
  size on SCMD's epoch count.** The stated mechanism — *"each sequence is presented as many varied,
  stochastic views, so the model rarely solves the same prediction problem twice"* — is masked
  diffusion's defining property, imported into AR as an augmentation because the authors judge a
  wholesale switch to diffusion impractical. SCMD is the arm they declined to build.
- **It also prices C2's cost.** SCMD's corruption is not 5–15%: `t ~ U(0.001, 0.999)` gives a mean
  mask rate of ≈50%, ten to thirty times the paper's *strongest* token-noise setting, and the
  paper's own curve says heavier corruption raises the loss floor while delaying the turn. That is
  the same trade C1/C2 are betting on, now with a shape and a magnitude at 150M — and it is an
  argument that **the diffusion arm's advantage should show up as "still improving at epoch 100",
  not as "lower loss at epoch 16"**, which is a testable prediction for R4's matched comparison and
  a reason to plot both arms' full trajectories rather than their endpoints.
- **Finding 2 is a direct criticism of absorbing-state masking**, and it is not one SCMD can dismiss
  as off-regime: at matched rates, *replacing* a token with a plausible-but-wrong one regularises
  better than *masking* it, because a `<mask>` token is "an obvious gap". SCMD's MDLM forward
  process is pure absorbing-state masking. Whether a D3PM-style uniform/plausible corruption arm
  would do better is `austin2021d3pm`'s and agent C's question — recorded here as a **Handoff**
  because the *evidence* is a regularisation-under-repetition measurement, which is this surface.
- **Two SCMD spec lines it contradicts outright.** `warmup 2,000` against this paper's **100** at a
  comparable model size and the same epoch count (and see `ma2021warmup`: `2/(1−β2)` = 2,000 exactly
  at their `β2 = 0.999`, and 40 at SCMD's 0.95). And **WSD rather than cosine**, chosen for a reason
  that applies to SCMD with unusual force — the stable-phase checkpoint can be reused across decay
  restarts, so a run whose length is not known in advance is not committed to a schedule. Given
  node1's current hardware fault, "the schedule does not commit to a step count" is an operational
  property, not an efficiency nicety.
- **The augmentation axis SCMD already has, that this paper does not.** SCMD resamples distractors
  **per epoch** and randomises slot names, so the *conditioning* — 61 of 64 slots, ~5,248 encoder
  positions — is a fresh draw every epoch even before the diffusion mask is sampled. That is
  training-time augmentation of the input in exactly this paper's sense, applied at a scale
  (~98% of the encoder's tokens) far beyond anything it tests. **No source in the library measures
  it**, and `DISCREPANCIES.md` risk (j) already records that neither `prabhudesai2025diffusion` nor
  `muennighoff2023scaling` fitted anything but verbatim repetition. This paper is the reason to
  expect that augmented repetition is materially better than verbatim repetition, and it is still
  not a measurement of SCMD's.

## Caveats
- **Decoder-only Llama-style AR, RMSNorm/SwiGLU/RoPE, tied embeddings, Qwen2 tokenizer (vocab
  151,646), DCLM-RefinedWeb text.** Not an encoder-decoder, not a diffusion model, not formal
  mathematics. The one number most likely to mislead is the loss floor: 4.015 nats on web text is
  not comparable to anything SCMD will report.
- **`β2 = 0.999`, batch 512 × 2048 = 1.05M tokens/step.** Its hyperparameters are internally
  consistent at *its* batch, which is 43× SCMD's in tokens. Copying its `warmup 100` without
  copying its `β2` reproduces SCMD's existing inconsistency with the sign flipped — see
  `marek2025smallbatch`.
- **Most comparisons are read off stable-phase checkpoints without the final decay** (§4.6 is a
  robustness check on exactly that shortcut). Absolute losses are therefore not final-model losses.
- **Its diffusion claims are citations, not measurements.** The contrast with diffusion in §1 is
  sourced to `prabhudesai2025diffusion` and `ni2025superdata`, both held; this paper contains no
  diffusion arm.
