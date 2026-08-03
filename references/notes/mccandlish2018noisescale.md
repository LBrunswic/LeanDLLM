# mccandlish2018noisescale — An Empirical Model of Large-Batch Training

Sam McCandlish, Jared Kaplan, Dario Amodei, OpenAI Dota Team
arXiv:1812.06162 · fetched 2026-08-03 · `pdf/1812.06162.pdf`

## Substantiates
- **whitepaper §8.1, `effective batch 64 examples` / `micro-batch 32 × accum 2`** — the origin of the
  *gradient noise scale*, and the reason batch size is a measurable quantity in SCMD rather than a
  convention. SCMD already runs gradient accumulation, which is exactly the two-batch-size setup the
  estimator needs.
- **§8.1, peak LR** — Eq. (2.6) makes optimal LR a function of `B / B_noise`, which is the honest
  form of the "sqrt vs linear batch scaling" debate.

## Verified quotes

> "Bnoise = tr (HΣ) , GT HG" — Eq. (2.8), §2.2

(`pdftotext` flattens the fraction; the definition is `B_noise = tr(HΣ) / (Gᵀ H G)`.)

> "term in the denominator dominates the first, so increasing the batch size B linearly increases the
> progress in loss. This is the small batch regime, where increases in batch size linearly speed up
> training. By contrast," — §2.2

> "then the first term dominates, so that increasing B has almost no effect on the progress in loss.
> This is the large batch regime where increases in batch size do not speed up training and simply
> waste computation; the switch between the two occurs at B" — §2.2

(the sentence opens "Equation 2.7 implies that when the batch size is much smaller than the noise
scale, B ≪ B_noise, the second …" — the `≪`/`≫` glyphs become control characters under `pdftotext`
so the quotes above are cut around them; the two clauses are `B ≪ B_noise` and `B ≫ B_noise`, and
the crossover is at `B ≈ B_noise`.)

**This is the whole decision.** SCMD's batch of 64 examples is almost certainly `B ≪ B_noise`, in
which case doubling it buys a proportional loss improvement per step and the run is *step-bound*, not
noise-bound. That is testable before the 2.4-day run is launched.

The cheap surrogate, Eq. (2.9), is `B_simple = tr(Σ) / |G|²` (the fraction is reflowed by
`pdftotext` into `tr(Σ) , (2.9) Bsimple = |G|2`, so it is quoted here by the sentence that defines
it rather than by the glyphs):

> "which says that the noise scale is equal to the sum of the variances of the individual gradient
> components, divided by the global norm of the gradient7 – essentially a measure of how large the
> gradient is compared to its variance." — §2.2

> "In practice, we find that Bsimple and Bnoise typically differ only by a small constant
> multiplicative factor" — §2.2

**The free estimator, which SCMD can implement in the accumulation loop it already has:**

> "Given estimates of |Gest |2 for both B = Bsmall and B = Bbig , we can obtain unbiased estimates
> |G|2 and S for |G|2 and tr(Σ), respectively:" — App. A.1

> "When training a model using a data parallel method, we can compute |GBsmall |2 and |GBbig |2 with
> minimal effort by computing the norm of gradient before and after averaging between devices. In
> that case Bsmall is the "local" batch size before averaging, and Bbig is the "global" batch size
> after averaging." — App. A.1

SCMD has no data parallelism, but it has **micro-batch 32 → accumulated 64** (pilot) and
**16 → 64** (main): `B_small` is the micro-batch gradient norm, `B_big` the accumulated one. The
same algebra applies unchanged, at the cost of one extra `.norm()` per micro-step.

> "In practice, to account for the noisiness of |G|2 when computed this way, we calculate |G|2 and S
> on every training step and use their values to compute separate exponentially-weighted moving
> averages." — App. A.1

> "The critical batch size typically increases by an order of magnitude or more over the course of
> training." — §3.1

So a batch size fixed at 64 for all 100 epochs is right at most once. This is the same conclusion
`hu2024minicpm` reaches from a fitted law and `zhang2024criticalbatch` from a controlled sweep.

> "at fixed values of the loss, the noise scale does not depend significantly on model size" — Fig. 8
> caption, §3.2

**Load-bearing for SCMD's pilot→main plan:** a `B_noise` measured on pilot-40M transfers to
main-150M *at equal loss*, so the batch-size half of the HP transfer is on firmer ground than the LR
half.

> "Note that while the noise scale measurement is consistent between runs at different batch sizes,
> it is not consistent at different learning rates (see Appendix C). So, it is important to use a run
> with a well-tuned learning rate in order to get a meaningful noise scale measurement." — App. A.1

A gotcha: measuring `B_simple` during a warmup or during a cooldown gives a number that is about the
LR, not about the data.

## Caveats
- 2018, pre-transformer-LM: the language-model evidence is **LSTMs on Billion Word**; the rest is
  MNIST/SVHN/CIFAR10/ImageNet/Atari/Dota. No masked-diffusion, no encoder–decoder, no repeated data.
- The derivation assumes a locally quadratic loss and i.i.d. minibatch sampling. **SCMD violates the
  second in two ways**: distractor slots are resampled every epoch (so the same example gives
  different gradients across epochs — helpful, it decorrelates), and the loss is computed on a
  *random subset* of positions determined by `t ~ U(0.001, 0.999)` with a `1/t` weight, which injects
  a large extra variance component that has nothing to do with the data distribution. `B_simple`
  measured on SCMD will therefore be inflated by the diffusion time sampling; **it should be measured
  both with and without `1/t` weighting**, or the two variance sources cannot be separated.
- `B_crit` is defined by a 50%-compute-efficiency crossover on *training loss*. R4 is a verified
  pass@1 gate; the paper explicitly notes the critical batch size "also depends on the chosen level
  of model performance".
- The optimal-LR relation `ε_opt(B) = ε_max/(1 + B_noise/B)` is derived for SGD and asserted to
  "provide a helpful guide" for Adam. It gives the *shape* of the sqrt-vs-linear debate (linear for
  `B ≪ B_noise`, saturating above) but not an Adam-specific constant.
