# The learning-rate finding: the shipped schedule already specifies a better rate than any run has used

**Status: measured, reproduced on two checkpoints, and not yet acted on.** This is the campaign's
actionable result. It was in the branch grid from Phase 0b and was reported for weeks only as a
*constraint* ("the noise floor binds the LR from below") rather than as the *gain* it is. Raised as
the headline by the maintainer's review of the results deck, 2026-09-18.

## 1 · Lowering the learning rate improves held-out loss, now, at equal compute

Branch from a mid-training checkpoint, hold the LR constant at `m · η₀`, train `n` steps, evaluate.
At n = 1000 **[m]**:

| checkpoint | m=0.1 | m=0.3 | m=1 (shipped) | gain of m=0.3 over m=1 |
|---|---|---|---|---|
| @131900 (epoch 49) | 0.239437 | **0.238742** | 0.252168 | **+0.013426 nats** (58.4 SE) |
| @26380 (epoch 10) | 0.280697 | **0.280626** | 0.295268 | **+0.014642 nats** (80.1 SE) |

`m=1` is **flat** over the same window — 0.252168 at n=1000 and 0.251988 at n=3000 — so at the
shipped rate this trajectory is sitting at its noise-ball floor and the entire remaining gain is
available only by lowering η. For scale, +0.0134 nats is **half** of S37's best arm over twelve
(`w2000b999`, −0.027016), measured directly on the trajectory rather than through an 8-epoch screen.

**The gain replicates; the interior optimum does not.** Using the across-replica variance:

| | m=0.1 − m=0.3 | SE | |
|---|---|---|---|
| @131900 | +0.000695 | 1.48e-4 | **4.7 SE — bracketed** |
| @26380 | +0.000071 | 1.30e-4 | **0.5 SE — tied** |

So the minimum is *located* at epoch 49 and is *not* located at epoch 10, where "lower is still
better" is not excluded. An earlier version of this page claimed the bracket replicated on both;
it does not, and the error bar was in the reducer's `V` field the whole time. **Phase 0j** (m = 0.03,
0.01, pre-registered at amendment 24) is what closes this: if m=0.03 is worse than m=0.3 the optimum
is located; if it is better, the grid floor was doing the work and the "interior optimum" framing
goes.

## 2 · The shipped cosine already passes through the measured optimum

`scmd/train/loop.py:267` — `floor + 0.5·(peak − floor)·(1 + cos(π·progress))`, with
`peak_lr = 3e-4`, **`floor_lr = 3e-5`**, `warmup_steps = 2000` (`configs/base.toml`), total 263,800
steps for 100 epochs:

| epoch | step | lr | × η₀(epoch 49) |
|---|---|---|---|
| 50 | 131,900 | 1.6662e-04 | **1.000** |
| 75 | 197,850 | 7.0115e-05 | 0.421 |
| **82.6** | **217,876** | **4.9986e-05** | **0.300 ← the measured optimum** |
| 90 | 237,420 | 3.6708e-05 | 0.220 |
| 100 | 263,800 | 3.0000e-05 | 0.180 (the floor) |

**The formula reproduces the measured η₀ at the branch step to 0.000%** — 1.666200e-04 against a
measured 1.6662e-04. That exactness is what makes this a derivation rather than an estimate, and it
only appears once the **floor** is included: a first derivation omitting `floor_lr` was 9.8% off at
the branch step, and wrong at every row (0.911× / 0.268× / 0.045× / 0 against 1.000 / 0.421 / 0.220
/ 0.180). The floor also means the schedule never reaches zero; it ends at 0.180×, *below* the
optimum.

**So this is not a retune proposal.** It is a measurement of what the shipped schedule already
specifies and no run has ever reached, because `--steps` caps the run and not the schedule, and
`optim.schedule_total_steps` is declared once, set to 0, and used by nothing. A completed 100-epoch
cosine passes through the measured optimum at **epoch ~83** and spends its last ~17 epochs below it.

## 3 · What is not established

- **Whether the optimum is located at all.** Only at epoch 49, and only against a grid whose floor
  is m=0.1. Phase 0j tests it.
- **Whether a *constant* 0.3× beats the *schedule*.** Every number here is a constant-LR branch of
  100–3000 steps from a fixed checkpoint. It says what the loss does over that window; it does not
  say what a full run under a different schedule would reach.
- **Whether this transfers past epoch 49.** The two checkpoints agree on the gain and disagree on
  the bracket, which is the only evidence either way.
