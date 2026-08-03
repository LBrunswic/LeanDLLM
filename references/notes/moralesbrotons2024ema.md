# moralesbrotons2024ema — Exponential Moving Average of Weights in Deep Learning: Dynamics and Benefits

Daniel Morales-Brotons, Thijs Vogels, Hadrien Hendrikx
TMLR (04/2024) · arXiv:2411.18704 · fetched 2026-08-03 · `pdf/2411.18704.pdf`

## Substantiates
- **whitepaper §8.1 — `EMA 0.999`, evaluated instead of the raw weights, *combined with* `cosine
  peak → 3e-5`.** This is the only source that studies the EMA on its own — outside a
  teacher/student pipeline — and the only one that reports the **interaction between the EMA and
  the learning-rate schedule**. That interaction is the finding SCMD needs: if the EMA is what gets
  evaluated, some of the decay to 3e-5 is doing the EMA's job twice.
- **§8.1 — the averaging window as a hyperparameter, and how to tune it for free.** Multiple EMAs
  with different decays can be maintained in one run at ~1 extra weight copy each, so SCMD's
  `EMA 0.999` need never be a guess carried through a 2.39-day run.
- **R8 / P5 run hygiene** — it reports the failure mode of a too-slow decay (divergence) and, more
  usefully for SCMD, that the mechanism behind it is BatchNorm, which SCMD does not have.

## Verified quotes

> "We also observe that EMA requires less learning rate decay compared to SGD since averaging
> naturally reduces noise, introducing a form of implicit regularization." — Abstract

> "Averaging during training is an alternative way of to reduce noise in SGD iterates and reach a
> good solution without too much learning rate decay. This allows to freely tune the final learning
> rate to control the strength of implicit regularization, while still converging to a good solution
> within the neighborhood." — §3.2

The transcription above reproduces the paper's own *"an alternative way of to reduce"*; the
grammatical slip is in the published PDF, not in this note.

> "The averaging window for an EMA is determined by the decay factor α." — §3.1

> "An EMA naturally avoids the need for (1), since we can simultaneously keep multiple EMA models
> with different decays to compare different averaging windows." — §3.1

> "The EMA decay is usually set to α ∈ [0.9, 0.9999], and the optimal value will be task
> dependent." — §3.3

> "We first highlight that the EMA model outperforms SGD throughout training. We also observe that
> the best EMA model is obtained when averaging updates with a reasonably high learning rate,
> benefiting from a stronger implicit regularization." — §3.2

> "the EMA model can diverge when a very slow decay (i.e., large [α]) is used" — §3.3

> "model parameters tolerate larger averaging window sizes than BN statistics" — §3.3

> "Models that do not use BN (e.g., VGG-16, Transformer models) naturally avoid this problem."
> — §3.3

> "In terms of computation, the optimization step remains the dominant factor by orders of
> magnitude." — §3.1

## What this re-prices in §8.1

- **`cosine → 3e-5` and `EMA 0.999` are partly redundant, and the paper says which one to keep.**
  Its Fig. 1a trajectory has the EMA peak at epoch 150 of 200 and then *deteriorate* as the cosine
  decays further — because once `η → 0` the EMA converges onto the raw iterate and both the noise
  and the implicit regularisation it was averaging out disappear. SCMD's schedule decays to 3e-5
  (5% of pilot peak, 10% of main peak) and evaluates the EMA. **On this evidence the best EMA
  checkpoint is not the last one**, which makes "which checkpoint does R4 evaluate" a real question
  rather than a bookkeeping one. The cheap answer is the paper's: track EMA validation loss at
  every checkpoint and early-stop on it, which SCMD's metric store already supports.
- **The `EMA 0.999` value is free to sweep.** Keeping M=5 shadows costs M extra weight copies
  (47M × 4 bytes × 5 = 0.94 GB at pilot; 145M × 8 bytes × 5 = 5.8 GB if all are float64 as SCMD's
  single shadow is) and no meaningful compute. Given `busbridge2023scaleema`'s rule says SCMD's
  batch-64 horizon should probably be much longer than 0.999, **a `{0.999, 0.9995, 0.9999,
  0.99995}` ladder in the pilot run answers the question once, for the price of VRAM SCMD may or
  may not have.** That is a P4 measurement, not a spec change.
- **The divergence risk does not apply.** The paper's only observed failure of a large window is
  BatchNorm statistics going stale; SCMD is LayerNorm/RMSNorm with no running buffers, and the
  paper explicitly exempts transformers. So the argument against a long window is absent here.

## Caveats
- **Vision only: CIFAR-10/100, Tiny-ImageNet, ResNet-18/WRN-28-10/VGG-16, SGD with Nesterov
  momentum.** No language model, no transformer trained from scratch, no AdamW, no diffusion
  objective. Every number is an image-classification accuracy.
- **The metric is accuracy/loss on a held-out set, not a generation metric.** SCMD's R4 gate is
  *verified pass@1*, a sequence-level generation metric. Nothing here — or anywhere in the EMA
  literature the library holds — measures whether the EMA↔raw gap has the same sign on a generation
  metric as on loss. `sahoo2026scalingbeyond` and `lourie2025unreliable` (both held) are the
  standing reasons not to assume it does. **This is the one part of question (e) the literature
  does not answer.**
- **The decays swept are 0.968–0.998 with a sampling period `T = 16`**, so the *effective* decays
  are `α^(1/16)` — 0.998 samples-every-16 ≈ 0.99987 per step. Reading "0.998" off this paper and
  putting it in a per-step EMA would be an 16× error; the note records this because the paper itself
  flags it in App. F and it is exactly the kind of unit slip `busbridge2023scaleema` exists to catch.
