# micikevicius2018mixed — Mixed Precision Training

Paulius Micikevicius, Sharan Narang, Jonah Alben, Gregory Diamos, Erich Elsen, David Garcia,
Boris Ginsburg, Michael Houston, Oleksii Kuchaiev, Ganesh Venkatesh, Hao Wu
ICLR 2018 · arXiv:1710.03740 · fetched 2026-08-03 · `pdf/1710.03740.pdf`

## Substantiates
- **whitepaper §8.1 — `bf16 autocast with fp32 master weights`.** This is the paper that invented
  the fp32 master copy and, more importantly, the paper that says *why* — a mechanism SCMD can
  evaluate against its own learning-rate schedule to find out whether the master copy is a formality
  or load-bearing. It is load-bearing, and the arithmetic below says by how much.
- **P5 — the numerics of a 284,800-step run.** The failure it describes is silent: updates become
  exact zeros and nothing raises. There is no loss spike, no NaN, no gradient-norm signal. It is the
  one training defect in this whole tier that a supervisor cannot detect from the loss curve.
- **§8.1's float64 EMA shadow** is the same family of decision — a running sum whose increments are
  small relative to its own magnitude — reached from the other end.

## Verified quotes

> "we recommend maintaining a single-precision copy of weights that accumulates the gradients after
> each optimizer step" — Abstract

> "In mixed precision training, weights, activations and gradients are stored as FP16. In order to
> match the accuracy of the FP32 networks, an FP32 master copy of weights is maintained and updated
> with the weight gradient during the optimizer step." — §3.1

> "Another explanation is that the ratio of the weight value to the weight update is very large. In
> this case, even though the weight update is representable in FP16, it could still become zero when
> addition operation right-shifts it to align the binary point with the weight." — §3.1

> "This can happen when the magnitude of a normalized weight value is at least 2048 times larger
> that of the weight update. Since FP16 has 10 bits of mantissa, the implicit bit must be
> right-shifted by 11 or more positions to potentially create a zero" — §3.1

> "This will cause the weight update to become a zero which cannot be recovered." — §3.1

> "we match FP32 training results when updating an FP32 master copy of weights after FP16 forward
> and backward passes, while updating FP16 weights results in 80% relative accuracy loss." — §3.1

> "While the need for FP32 master weights is not universal" — §3.1

### The mechanism transposed to bf16, at SCMD's schedule **[d]**

The paper's threshold is a mantissa count, so it transposes directly. FP16 has 10 explicit mantissa
bits → swamping at a weight:update ratio of `2^11 = 2048`. **bfloat16 has 7 explicit mantissa bits
→ the same argument gives `2^8 = 256`, and the paper's more conservative "12 or more positions"
form gives `2^9 = 512`.** bf16 keeps FP32's exponent range, so the paper's *first* mechanism
(underflow below `2^-24`) does not apply — but its *second* mechanism, swamping on the add, applies
**4–8× more readily than in FP16**, because bf16 buys its range by spending mantissa.

Order-of-magnitude for SCMD, with the assumptions stated because none of them is measured here:
take a typical weight magnitude at `d_model = 768` initialisation, `1/√768 ≈ 0.036`, and an Adam
update `|Δw| ≈ lr · |m̂/√v̂|` with `|m̂/√v̂| ≈ 0.3` (`liu2025muon` reports AdamW's update RMS
"usually around 0.2 to 0.4"). Swamping at ratio 512 begins when `lr ≲ 2.3e-4`.

| tier | peak LR | final LR | fraction of the cosine below 2.3e-4 |
|---|---|---|---|
| pilot-40M | 6e-4 | 3e-5 | roughly the last **two-thirds** |
| main-150M | 3e-4 | 3e-5 | roughly the last **80%** |

**Read conservatively, this says the fp32 master weights are what makes most of SCMD's cosine tail
do anything at all** — not a 1% correction but the difference between a decaying learning rate and a
frozen model. The estimate is crude (weight magnitudes drift, `|m̂/√v̂|` is per-parameter, and
rounding recovers some updates the paper itself notes), and the direction is what matters: the
*later* the run, the *worse* it gets, so the tail of a 284,800-step cosine is precisely where a
bf16-weights implementation would silently stop learning. SCMD already keeps fp32 masters, so this
is a **confirmation of a spec line with a number behind it**, and a standing reason never to
"optimise" the master copy away for VRAM on a 24 GB card.

## Caveats
- **FP16, not bf16, and 2017 hardware.** Every experiment is FP16 on Volta: ILSVRC classification,
  Faster R-CNN, DeepSpeech 2, GNMT, WaveNet, a DCGAN. No transformer, no bf16, no AdamW. The
  mantissa argument is arithmetic and transposes exactly; the *empirical* claim (80% relative
  accuracy loss without masters) is FP16 speech recognition and does not transpose.
- **Loss scaling — the paper's second technique — is unnecessary in bf16** and SCMD correctly does
  not use it. That is the whole point of bf16 over fp16: the exponent range is FP32's, so gradients
  do not underflow. Do not read the loss-scaling sections as applying.
- **The paper's third technique, accumulating half-precision dot products into FP32, is what modern
  tensor cores do by default** and is not a choice SCMD makes. It is recorded because
  `torch.autocast` inherits it, not because it is open.
- **It says nothing about optimizer *state* precision.** SCMD keeps Adam moments in fp32 by
  default; whether they could be bf16 is `zamirai2021bfloat16`'s question, not this paper's.
