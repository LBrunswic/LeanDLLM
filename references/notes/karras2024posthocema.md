# karras2024posthocema — Analyzing and Improving the Training Dynamics of Diffusion Models

Tero Karras, Miika Aittala, Jaakko Lehtinen, Janne Hellsten, Timo Aila, Samuli Laine
(NVIDIA · Aalto University)
CVPR 2024 · arXiv:2312.02696 · fetched 2026-08-03 · `pdf/2312.02696.pdf`

## Substantiates
- **whitepaper §8.1 `EMA 0.999`, and specifically the half the second pass's Finding 4 could not
  answer**: whether the EMA weights are the right thing to evaluate for a *generative sampler*, and
  how to choose the decay. This is the only source in the library that (i) treats the EMA horizon as
  a first-class hyperparameter of a **diffusion** model, (ii) measures it against a **generation**
  metric (FID) rather than a loss or a classification accuracy, and (iii) gives a way to sweep it
  **after** the run instead of paying one run per decay.
- **whitepaper §8.1 `dropout 0.0 encoder / 0.1 decoder`** — a diffusion-side observation on when
  dropout helps and when it is harmful, keyed to model size.

## Verified quotes

The contribution, and why it is the one SCMD wants:

> "we present a method for setting the exponential moving average (EMA) parameters post-hoc, i.e.,
> after completing the training run. This allows precise tuning of EMA length without the cost of
> performing several training runs, and reveals its surprising interactions with network
> architecture, training time, and guidance." — Abstract

> "It is well known that exponential moving average (EMA) of model weights plays an important role in
> generative image synthesis" — §3

> "and that the choice of its decay parameter has a significant impact on results" — §3

> "Despite its known importance, little is known about the relationships between the decay parameter
> and other aspects of training and sampling." — §3

The optimum is not a constant, and it drifts *with training*:

> "Figure 5a shows how FID varies based on EMA length in configurations B–G of Table 1. We can see
> that the optimal EMA length differs considerably between the configs." — §3.3

> "definition of EMA length is already relative to the length of training, we observe that the
> optimum slowly shifts towards relatively longer EMA as the training progresses." — §3.3

And it can be *sharp*: at their final configuration,

> "deviating from the common optimum of 13% is detrimental" — Fig. 5 caption

The mechanism that makes post-hoc reconstruction cheap:

> "In practice, a few dozen snapshots is more than sufficient for a virtually perfect EMA
> reconstruction." — Fig. 4 caption

> "This opens the possibility of revisiting previous training runs that were not run with post-hoc
> EMA in mind, and experimenting with novel averaging profiles, as long as a sufficient number of
> training snapshots are available." — §3.2

On dropout, keyed to size and to the overfitting signature:

> "We have found that enabling dropout […] improves our results in cases that exhibit overfitting,
> i.e., when the training loss continues to decrease but validation loss and FID start increasing.
> We thus enable dropout in our larger configurations (M–XXL) that show signs of overfitting, while
> disabling it in the smaller configurations (XS, S) where it is harmful." — §4

## Caveats
- **Continuous-state image diffusion (EDM/ADM on ImageNet-512), not discrete masked diffusion over
  text.** The forward process, the loss and the sampler are all different from SCMD's. What
  transfers is the *methodological* claim — EMA horizon is a hyperparameter of the generative
  metric, sweepable post hoc — not any numeric optimum.
- **The reported optima are expressed as `σ_rel`, a fraction of total training time**, not as a
  per-step decay. That reparameterisation is the useful part for SCMD (see below) but it also means
  none of their numbers can be read across as a `ρ`.
- The whole EMA analysis is conducted on models with a redesigned, magnitude-preserving architecture
  (CONFIGs B–G); the observation that per-tensor optima *disagree* in CONFIG B and *agree* in
  CONFIG G suggests the sharpness of the optimum is architecture-dependent, so a SCMD sweep cannot
  assume either shape.
- FID over 3 evaluations is the only uncertainty reported; no training-seed replication.
- The dropout finding is size-keyed on *their* size ladder (XS/S vs M–XXL), on single-pass image data.
  SCMD is small **and** repeats data 100×, which is the combination neither arm of their split covers.

## What it settles for SCMD
**Three things, one of which changes P4/P5's plan.**

1. **Evaluating the EMA weights is the right default for a diffusion sampler** — it is standard, it
   is load-bearing, and the decay is a real hyperparameter rather than a smoothing convenience. That
   removes the doubt raised in the second pass's Finding 4, whose two EMA sources
   (`busbridge2023scaleema`, `moralesbrotons2024ema`) both measured loss or classification accuracy.

2. **The EMA horizon should be specified relative to the length of training, not as a per-step
   decay** — which is the same reparameterisation Finding 4 arrived at from the other end when it
   observed that SCMD's `0.999` horizon is *0.35 of one epoch* while the data distribution has a
   period of one epoch. Karras's `σ_rel` says: name the fraction, derive the decay. A SCMD run of
   284,800 steps at `σ_rel` in their measured band (9–13%) would want a horizon of ~26k–37k steps,
   i.e. **`ρ ≈ 0.99996–0.99997`, two to three orders of magnitude longer than the spec's 0.999** —
   `[d]`, and an extrapolation across modality, so it is a hypothesis to test rather than a value to
   adopt.

3. **The sweep is free if it is planned before the run.** Finding 4's cheap fix was `M` EMA shadows
   at fixed decays. Post-hoc EMA is strictly better: store a few dozen snapshots of two power-function
   averages and reconstruct *any* profile afterwards by least squares, including profiles nobody
   thought of at launch. On a machine that has been crash-looping and where a pilot costs ~21.5 h,
   the ability to answer "which EMA?" without a second run is worth the disk. **Concretely: P5's
   checkpointer should write the two pre-integrated averages alongside the raw weights** — the cost
   is snapshots, not compute — and P4's EMA decision then becomes a post-run analysis rather than a
   pre-registered guess.

Note also the direction this points relative to Finding 3 of the second pass: at a horizon of ~30k
steps the per-step EMA increment is ~3e-5 relative, still far above fp32's ~6e-8 resolution, so the
float64 shadow stays over-provisioned even at the longer horizon.
