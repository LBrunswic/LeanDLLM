# marek2025smallbatch — Small Batch Size Training for Language Models: When Vanilla SGD Works, and Why Gradient Accumulation Is Wasteful

Martin Marek, Sanae Lotfi, Aditya Somasundaram, Andrew Gordon Wilson, Micah Goldblum
NeurIPS 2025 · arXiv:2507.07101 · fetched 2026-08-03 · `pdf/2507.07101.pdf`

## Substantiates
- **whitepaper §8.1 — `effective batch 64 examples (micro-batch 32 × grad accum 2)`, and it says
  SCMD should not be accumulating at all.** SCMD trains on **one** RTX 4090; the paper's headline
  operational recommendation is to accumulate only when there are multiple model replicas whose
  interconnect is the bottleneck. This is the only source in the library that argues about gradient
  accumulation as a *design choice* rather than as a memory workaround.
- **§8.1 — `β = (0.9, 0.95)`.** Its scaling rule (hold the second-moment half-life fixed *in tokens*)
  prices SCMD's inherited `β2 = 0.95` against the batch size SCMD actually uses, and the answer is
  that 0.95 is a ~21× shorter memory than in the GPT-3-scale recipe the value comes from.
- **§8.1 warmup, via `ma2021warmup`.** The two interact: the untuned-warmup rule is `2/(1−β2)`
  steps, so raising `β2` per this paper is also what makes SCMD's 2,000-step warmup defensible.
- **Scale.** Exhaustive grids on a **30M-parameter** decoder-only LM on 600M tokens, validated at
  **GPT-2 124M** on 2.5B tokens and GPT-3 1.3B. That 30M–124M bracket straddles SCMD's 47M/145M,
  which is rare in this literature.

## Verified quotes

> "rather than holding the decay rate of the second moment fixed across batch sizes, we propose to
> hold its half-life fixed in terms of tokens" — Abstract

> "We further recommend against gradient accumulation unless training on multiple devices with
> multiple model replicas." — Abstract

> "when training on a single device, the smallest batch size required to achieve high arithmetic
> intensity could be as low as a few thousand tokens. We therefore recommend avoiding gradient
> accumulation unless training on multiple devices with multiple model replicas, where the
> bandwidth between model replicas is a bottleneck." — §5

> "Our general recommendation for setting the batch size is to use the smallest batch size that
> maximizes model throughput (measured in tokens / second) or equivalently the model FLOPs
> utilization (MFU)" — §5

> "While gradient accumulation allows for larger effective batch sizes, it still increases memory
> usage compared to using a small batch size, because it requires storing the accumulated
> gradients." — §2

> "The half-life provides a measure of the “typical” timescale that gradients are averaged over. For
> example, if we use a half-life of [t½ =] 10M tokens, this means that the second moment is
> averaged over roughly 10M tokens." — §2, *Moment half-life*

> "For batch size 1, we turn off weight decay and rescale [β2] to preserve the token half-life,
> resulting in [β2] = 0.9999." — Figure 1 caption

> "Loss achieved by a transformer decoder-only language model with 30M active parameters trained
> on 600M tokens of FineWeb-Edu data using SGD, Adafactor, Adam, and Muon. At small batch sizes,
> all optimizers achieve similar loss; at large batch sizes, the gap between optimizers grows."
> — Figure 1(a) caption

> "we tune the learning rate and the decay factors [(β1, β2)] jointly for each batch size to obtain
> the hyperparameter configuration that provides the lowest validation loss." — §4.1

### The half-life rule evaluated at SCMD's batch **[d]**

The rule is `β^(t½ / (B·T)) = ½`, i.e. `t½ = (B·T) · ln(½)/ln(β)` where `B·T` is tokens per
optimizer step. `ln(½)/ln(0.95) = 13.513` steps.

| recipe | tokens / step | `β2` | second-moment half-life |
|---|---|---|---|
| GPT-3 / nanoGPT, where `β2 = 0.95` comes from | 512 × 1024 = 524,288 | 0.95 | **7.09M tokens** |
| SCMD, decoder positions (64 × Ly 384) | 24,576 | 0.95 | **0.33M tokens** |
| SCMD, *supervised* positions only (E[t] ≈ ½) | ≈ 12,288 | 0.95 | **0.17M tokens** |

**SCMD's `β2 = 0.95` is a 21×–43× shorter second-moment memory than the recipe the number was
copied from.** To restore a 7.09M-token half-life at SCMD's step size the rule gives
**`β2 ≈ 0.9976`** (all decoder positions) or **`β2 ≈ 0.9988`** (supervised positions only). At
`β2 = 0.95` the second moment is estimated from **13.5 optimizer steps ≈ 864 examples**, which is
**0.47% of one epoch** (2,848 steps/epoch at main tier). Note the sign: this is the *unstable*
direction the paper is written about — every small-batch instability it reproduces and then
dissolves came from exactly this, an inherited `β2` at an uninherited batch size.

Two honest qualifications before acting on the number. The reference half-life is not universal —
`chen2026augmentation`, at 150M on 100 epochs of a fixed corpus, runs `β2 = 0.999` at 1.05M
tokens/step, a **727M**-token half-life, two orders above the GPT-3 anchor. And "tokens" in the
rule means *loss terms*, which for SCMD is masked decoder positions, not the 5,248 encoder
positions per example. What survives both qualifications is the direction and its rough size:
every anchor in this literature implies a `β2` far closer to 1 than 0.95 at 24,576 tokens/step.

## Where it cuts against SCMD, and where it cuts for

- **`micro-batch 32 × accum 2` on a single GPU is the configuration §5 names.** There is one
  device and one replica, so the exemption does not apply. The paper's alternative is batch 32 with
  `β2` rescaled and twice the optimizer steps for the same token count — which also removes the
  accumulated-gradient buffer (47M–145M params × 4 bytes) from VRAM, on a card where §5.4's peak
  VRAM is a live figure. **This does not settle it**: SCMD's step cost is dominated by a
  5,248-position encoder, so its arithmetic intensity at micro-batch 32 may already be past the
  point where halving helps, and the paper's own criterion is "smallest batch that maximises
  tokens/s", which is a measurement P4 must take on node1 rather than a value to copy.
- **The paper's regime is single-epoch, and it says so.** *"modern language model training is
  neither convex nor characterized by multiple epoch training like vision settings"* — SCMD is 100
  epochs on a fixed corpus, i.e. the vision-like regime this sentence excludes. The paper's own
  related work notes the direction: *"argue that gradient noise from small batch sizes does not
  yield similar performance advantages in the single epoch setting as it does in multiple-epoch
  training."* Small-batch noise should therefore help SCMD *more*, not less — but that is a
  citation to Vyas et al., not a measurement in this paper.
- **It is decoder-only, causal, autoregressive, on natural-language web text.** No encoder-decoder,
  no masked-diffusion loss, no pointer head. The `β2` half-life argument is an argument about
  gradient-estimator timescales and is objective-agnostic; the "SGD suffices at batch 1" headline is
  not, and SCMD should not read it as licence to drop Adam.
- **Its Muon and Adafactor arms corroborate `wen2025optimizers`' scale story from the other end**:
  at batch 1–16 all four optimizers land within noise of each other, and the optimizer gap only
  opens as batch grows. At 47M parameters on one GPU, optimizer choice is very likely not where
  SCMD's margin is.
