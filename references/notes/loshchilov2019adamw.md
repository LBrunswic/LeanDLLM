# loshchilov2019adamw — Decoupled Weight Decay Regularization

Ilya Loshchilov, Frank Hutter
ICLR 2019 · arXiv:1711.05101 · fetched 2026-08-03 · `pdf/1711.05101.pdf`

## Substantiates
- **whitepaper §8.1 — `wd 0.1`, and the one rule in the literature that makes weight decay depend
  on the *number of epochs*.** SCMD trains **100 epochs on a fixed corpus**; every other weight-decay
  source in the library (`dangelo2024weightdecay`, `wang2025adamwwd`, `xu2026dataconstrained`) fits
  λ against model size or dataset size on single-pass data. This paper is the only one whose scaling
  rule carries `T = total number of epochs` as a term, which is exactly the axis SCMD is extreme on.
- **§8.1 — AdamW itself.** SCMD specifies `AdamW fused`; this is the paper that defines what the
  W means, and the reason `wd 0.1` cannot be read off any pre-AdamW recipe.
- **§8.1's deliberate deviation — no weight decay on LayerNorm, bias or embeddings.** The paper's
  own argument is about *which* weights decoupling regularises more, which is the mechanism that
  deviation is trading against.

## Verified quotes

> "Optimal weight decay depends on the total number of batch passes/weight updates. Our
> empirical analysis of SGD and Adam suggests that the larger the runtime/number of batch
> passes to be performed, the smaller the optimal weight decay." — §1, contributions list

> "Here, we propose to reduce this dependence by normalizing the values of weight decay." — App. B.1

> "where b is the batch size, B is the total number of training points and T is the total number of
> epochs" — App. B.1, defining Eq. (15)

> "the greater the total number of epochs the smaller the values of the weight decay should be" — App. B.1

> "The optimal normalized weight decay values were also very similar (e.g., [λ]norm = 0.025 and
> [λ]norm = 0.05) across SGDW and AdamW." — App. B.1

> "Adam can substantially benefit from a scheduled learning rate multiplier. The fact that Adam
> is an adaptive gradient algorithm and as such adapts the learning rate for each parameter
> does not rule out the possibility to substantially improve its performance by using a global
> learning rate multiplier, scheduled, e.g., by cosine annealing." — §1, contributions list

> "with decoupled weight decay, only the gradients of the loss function are adapted" — §2

### Eq. (15) evaluated at SCMD's two tiers **[d]**

`λ = λ_norm · sqrt(b / (B·T))`, with `b` the batch size, `B` the number of training points and `T`
the epoch count. For `corpus_v2`: `b = 64`, `B = 192,836`, `T = 100` →
`sqrt(64 / 19,283,600) = 1.8218e-3`.

The unit conversion matters and is the easiest thing to get wrong. The paper's `λ` is applied in
Algorithm 2 as `θ ← θ − η_t(α·m̂/(√v̂+ε) + λθ)` — **`λ` is *not* multiplied by the base learning
rate `α`**. `torch.optim.AdamW` decays as `p -= lr · weight_decay · p`, so the paper's `λ`
corresponds to `peak_lr × wd_torch`, not to `wd_torch`:

| tier | peak LR | `wd` | paper's `λ` | `λ_norm` |
|---|---|---|---|---|
| pilot-40M | 6e-4 | 0.1 | 6.0e-5 | **0.0329** |
| main-150M | 3e-4 | 0.1 | 3.0e-5 | **0.0165** |

**pilot-40M lands inside the paper's measured optimal band (0.025–0.05); main-150M is ~2× below
it, purely because its peak LR is halved and `wd` is not.** Holding `λ_norm` constant across the two
tiers — which is the whole point of the normalisation — requires **`wd = 0.2` at main-150M**, or
equivalently accepting that the two tiers are regularised differently and saying so. This is a
one-line spec question that the pilot→main step currently answers by accident.

Two caveats on that table, both in SCMD's favour as reasons to *check* rather than to *adopt*:
`B` should be the train split, not all 192,836 examples, which moves `λ_norm` up by
`sqrt(1/train_frac)` — a few percent at SCMD's split, since 284,800 steps / 100 epochs / 64
examples implies a train split of ≈182,300; and `λ` under a cosine schedule is `η_t`-modulated
in the paper too, so the table compares peak against peak, which is the like-for-like point.

## What it does and does not license

- **The rule is `sqrt`, fitted on two image datasets.** The paper says so itself: *"our choice of
  normalization is merely one possibility informed by few experiments"*. The direction (more
  epochs → smaller λ) is the durable claim; the exponent is not. Treat the table above as a
  consistency check between two SCMD tiers, not as a derivation of 0.1.
- **The regime is CIFAR-10 / ImageNet32x32 ResNets, 100–1800 epochs, SGD and Adam.** No
  transformer, no language, no masked-diffusion objective. What transfers is the *epoch dependence*,
  and it transfers because it is an argument about how many times the decay term is applied relative
  to how many times each training point is seen — which is architecture-free. The 100–1800-epoch
  span is the one place in the whole G.4 tier where the source's epoch budget *exceeds* SCMD's.
- **The `T = 1800` runs are why this is the right source and `hoffmann2022chinchilla`-era recipes
  are not.** A `wd 0.1` copied from a single-epoch 1B-token recipe has `T = 1`; SCMD has `T = 100`.
  Under Eq. (15) those differ by `sqrt(100) = 10×` in `λ_norm` at fixed `λ`, so the inherited value
  is not neutral — it is a 10× stronger regularisation than the recipe it came from, in normalised
  terms. Whether that is right is exactly what `xu2026dataconstrained` and `gao2025whatmakes` argue
  about; this paper is what lets the question be *posed* numerically.
- **The `no wd on LayerNorm/bias/embeddings` deviation is not evaluated here.** The paper's
  mechanism — decoupling makes λ regularise all weights at the same rate, where L2 lets Adam's
  preconditioner shrink the decay on large-gradient weights — argues that the exempt set matters
  *more* under AdamW than under Adam+L2, because there is no longer a per-parameter scale to absorb
  it. That is a reason the deviation is defensible, not evidence that it is correct.
