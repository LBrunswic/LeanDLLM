# The held-out loss curves — both S17 arms, all 32 checkpoints

**Measured 2026-08-09 on node1** (torch 2.10.0+cu128, autocast bf16), from
`/data/scmd/data/heldout_loss/s17-pilot40m-{scmd,ar}.json`. Re-derive with:

```
python tools/measure/heldout_loss.py --run s17-pilot40m-scmd --config configs/pilot40m.toml \
       --draws 2 --micro-batch 32 --steps all --out <artifact>
```

This document is **analysis of a measurement, not evidence**. No threshold moves here, no `[m]` is
created, and nothing pre-registered is touched. What it does is answer one question that had never
been asked in this project — *was either arm still improving at epoch 100?* — and the answer changes
how R4 must be read.

---

## 0 · Why this could not be answered before 2026-08-08

`eval_metric` had **zero rows across all eight runs this project has ever made**, and `Runner.fit`
has no eval branch. `MetricStore.log_eval` exists, is tested, and had never been called. Every loss
figure in every report before this one is **training loss** on the 168,807 rows the arm saw 100
times — a quantity that cannot distinguish continued generalisation from memorisation, which is
precisely the distinction C2 is a claim about.

**Checkpoints 17–84 do not exist.** `ckpt.retain = 16` deleted them as the run advanced, on both
arms. The curves below are epochs 1–16 and 85–100, and the 69-epoch hole is permanent for the SCMD
arm. It is not permanent for the AR arm's conclusion, because the AR arm's minimum falls inside the
surviving early block.

> **CORRECTION, 2026-08-28 — the sentence above is TRUE OF THE SCMD ARM AND FALSE OF THE AR ARM, and
> the difference is 56 checkpoints that are on disk right now.** `s17-pilot40m-scmd/ckpt/` holds 32
> checkpoints (epochs 1–16, 85–100), exactly as described. `s17-pilot40m-ar/ckpt/` holds **88** —
> epochs **1–72** and 85–100, contiguous, with mtimes of 2026-08-07, i.e. original writes that were
> never pruned. Why retention behaved differently on the two arms is not established here; what is
> established is the file count, and it is checkable in one command:
>
> ```
> ls $data_root/runs/s17-pilot40m-ar/ckpt/*.pt | wc -l          # 88, not 32
> ```
>
> **So the AR curve below is a 32-point THINNING of an 88-point population, not the whole of what
> survives**, and the 69-epoch hole it shares with the SCMD arm is an artifact of what was scored
> rather than of what exists. Completing it is ~1.1 h of GPU at the measured 72 s/checkpoint and
> needs no Lean; `heldout_loss.py` resumes into the existing artifact when the `design_sha` and the
> autocast match. It is deliberately NOT run in the pass that found this (the maintainer scoped that
> pass to two models with no curve at all), so this note is the record that the work is available
> and cheap, not a claim that it was done.
>
> Nothing downstream of this document changes: every figure below was computed on the points it
> names, the SCMD arm's hole is real, and the AR arm's minimum at epoch 8 sits inside the block both
> readings share.

---

## 1 · The two curves

Common random numbers throughout: the same 24,029 held-out rows, the same corruptions drawn **once
and reused**, the same deterministic stratified `t` grid at every checkpoint. Design shas
`11b1b37a…` (SCMD) and `1a178540…` (AR). SCMD M = 2 draws; AR M is **reduced to 1 by the design**,
because `ArObjective`'s loss has no `t` and is deterministic given the batch, so a second draw would
repeat one number and inflate the reported `n`.

| | **SCMD** | **AR** |
|---|---:|---:|
| estimator | `mdlm_selfnorm_tgrid_v1` | `ar_nll_allpos_v1` |
| held-out at epoch 1 | 0.500067 | 0.321241 |
| **best held-out** | **0.223555** @ **epoch 88** | **0.202621** @ **epoch 8** |
| held-out at epoch 100 | 0.225133 | 0.422439 |
| **overshoot vs own best** | **+0.71%** | **+108.49%** |
| late-window slope (85–100) | **+1.2447e-04**/ep | **+1.8274e-03**/ep |
| its *t* | +12.86 | +38.04 |
| its R² | 0.9219 | 0.9904 |
| early-window slope (1–16) | −1.0019e-02/ep | −3.3064e-03/ep |
| train loss, epoch 0 → 99 | 0.490566 → **0.109827** | 0.361514 → **0.001332** |
| train slope, 85–100 | −6.5877e-04/ep (t = −24.38) | −9.2319e-05/ep (t = −15.04) |

**The two estimators are different estimands and must never share an axis** — the artifacts say so
in their own `estimator_note`. Nothing below compares an SCMD level to an AR level. Every claim is
*within* one arm, over epochs.

### The union series, verbatim

```
SCMD  1:0.50007  2:0.37558  3:0.34296  4:0.32703  5:0.31493  6:0.30488  7:0.29684  8:0.29031
      9:0.28458 10:0.28030 11:0.27689 12:0.27347 13:0.27047 14:0.26763 15:0.26537 16:0.26292
     85:0.22361 86:0.22370 87:0.22368 88:0.22355 89:0.22380 90:0.22381 91:0.22402 92:0.22398
     93:0.22410 94:0.22434 95:0.22465 96:0.22475 97:0.22492 98:0.22525 99:0.22526 100:0.22513

AR    1:0.32124  2:0.25741  3:0.23165  4:0.21749  5:0.20936  6:0.20478  7:0.20305  8:0.20262
      9:0.20307 10:0.20473 11:0.20688 12:0.20942 13:0.21200 14:0.21479 15:0.21756 16:0.22045
     85:0.39509 86:0.39720 87:0.39961 88:0.40207 89:0.40416 90:0.40635 91:0.40806 92:0.41020
     93:0.41194 94:0.41393 95:0.41547 96:0.41679 97:0.41835 98:0.41990 99:0.42100 100:0.42244
```

---

## 2 · The AR arm turns at epoch 8 and never recovers

The minimum is **directly observed**, not extrapolated: epoch 8 is lower than both its neighbours,
and every adjacent pair from 8 → 16 rises, as does every adjacent pair from 85 → 100. Twenty-three
of twenty-three observed adjacent transitions after the turn go the same way. By epoch 16 it has
given back 8.8% of its minimum; by epoch 85, 95.0%; by epoch 100, **108.5%**.

Meanwhile its **training** loss falls to **0.001332** — a 99.6% reduction from epoch 0, still
falling at t = −15.04 in the last fifteen epochs. Same normalisation on both sides (`ArObjective`
scores every `Ly` position including the `<pad>` tail, denominator `Ly`, which is exactly what
`ar_nll_allpos_v1` computes — `scmd/model/objective.py:330`), so the ratio is a legitimate
within-arm quantity: held-out is **317×** training loss at epoch 100.

That is memorisation with no ambiguity left in it. The arm learned 168,807 examples by heart.

`muennighoff2023scaling` puts AR's useful-repetition ceiling near 4 epochs. **Measured here: 8.**
The prediction was right in order of magnitude and mildly conservative.

## 3 · The SCMD arm is flat, and its true minimum is unobservable

The late-window slope is **positive and significant** — +1.2447e-04/epoch at t = +12.86, R² 0.9219,
and all three splits agree in sign (`file` +8.94e-05 t = +10.38, `temporal` +1.61e-04 t = +24.44,
`novel_premises` +1.55e-04 t = +10.32). Over the same fifteen epochs the **training** loss falls at
−6.5877e-04/epoch, t = −24.38. **Opposite signs, both highly significant.** The arm is past its
optimum.

But by how little: the whole 85 → 100 excursion is **+0.68%**, and the gap between the block's best
(0.223555 at 88) and its first point (0.223609 at 85) is 5.4e-05 — inside anything one would call
resolution. The honest statement is not *"the minimum is at epoch 88"*; it is **the minimum lies
somewhere in the 69-epoch hole `retain = 16` destroyed, and the curve is flat by the time it
reappears at 85.** Epoch 16 reads 0.262917 and epoch 85 reads 0.223609, so **14.2%** of the total
descent (0.500067 → 0.223555) happened inside the hole with no witness.

**There is no room for longer training on this arm.** That question is now closed, and it was the
one thing the curve was built to decide.

Train/held-out ratio at epoch 100 is **2.05×**, against AR's 317×. One caveat that does not change
the direction: SCMD's training loss draws a random `t` per example while the held-out pass uses a
2-point stratified midpoint grid, so the two are the same estimand under different `t` quadrature.
Any midpoint bias is common to every checkpoint — which is what makes the *trend* safe — but it does
not cancel in a *level* comparison against training loss. Read 2.05× as approximate; read 317× as
exact.

---

## 4 · What this is: C2, measured

**C2** is the claim that masked diffusion tolerates ~100 epochs of repeated data where AR saturates
far sooner. It has been a citation (`prabhudesai2025diffusion`, `muennighoff2023scaling`) since the
whitepaper was written, and the project's own evidence for it was zero.

| | epochs of useful training | degradation rate, epochs 85–100 |
|---|---:|---:|
| SCMD | ≥ 85, plateau thereafter | +1.2447e-04/ep |
| AR | **8** | +1.8274e-03/ep |

The late-window degradation rates differ by **14.7×**, and the useful-epoch counts by **≥ 10×**.
This is the first measurement in the project that bears on C2 directly, and it points the way the
claim predicts. Three things bound how far it can be pushed:

- **It is one corpus, one pair of runs, `n = 1`.** Not a scaling law; an existence proof at 47M
  parameters on 168,807 rows.
- **It is a loss result, not a capability result.** `prabhudesai2025diffusion`'s own critical-compute
  fit is a validation-loss crossover and `references/DISCREPANCIES.md` already logs that R4's gate is
  pass@1 instead. This measurement inherits that gap rather than closing it.
- **The two arms share every hyperparameter by construction** (`MATCHED_FIELDS`), which is what makes
  the comparison matched — and also means the LR schedule, warmup and weight decay were chosen once
  and are not separately optimal for either arm.

---

## 5 · The consequence for R4, which is the reason this document exists

`plan/P8-gate/objective.md:97` pre-registered the obligation, in writing, before either arm ran:

> **The AR arm's best-epoch checkpoint is reported beside its epoch-100 one.**
> `muennighoff2023scaling` puts AR saturation near 4 epochs; a matched schedule may be well past the
> AR arm's best, and a checkpoint is free. **Reporting only epoch 100 would be winning against a
> handicapped baseline without saying so.**

That contingency has now fired, at the far end of what it anticipated. Scoring both arms at epoch
100 — which is what the gate reads — compares a diffusion checkpoint **0.71% off its own best**
against an AR checkpoint at **2.08× its own best**.

**Both readings are legitimate and they answer different questions.**

| reading | question | status |
|---|---|---|
| ep 100 vs ep 100 | does SCMD beat AR **under a matched schedule**? | what `[S17]` pre-registered; stays the gated number |
| ep 100 vs **ep 8** | does SCMD beat AR **at its best**? | the obligation above; strictly harder |

Neither may be swapped for the other after seeing a result — that is WR-20's rule and it binds here
harder than usual, because the two now have a known and large difference. **The gated row does not
move.** The best-epoch probe is reported *beside* it, which is what `objective.md` asked for and what
`configs/`'s matched-field machinery permits without touching a threshold.

**Operational note.** Building the epoch-8 probe needed `--at-step` on `s16-pass1`, which did not
exist: `load_eval_model` has always accepted `step=`, but nothing on the pass@1 path passed it, so
the probe could only ever score the newest checkpoint. That is the correct default for a gate —
choosing a step is choosing a result — so the flag stamps `at_step` into its payload the way
`--draws` and `--plumbing` do, and a payload carrying it can never satisfy a gated row.

---

## 6 · What this overturns in `doc/review-2026-08-08.md`

That document's §3 reads, from training loss alone:

> Read together with SCMD's still-falling loss, the SCMD arm looks **under-trained on three
> independent signals** and the AR arm does not.

**The held-out curve reverses this.** The SCMD arm is *past* its optimum, not short of it, and the
AR arm is past its own by two orders of magnitude more. All three of those signals — falling
training loss, rising gradient norm, pointer rate approaching gold from below — were read off the
training set, and every one of them is consistent with memorisation continuing after generalisation
has stopped. The signals were not wrong; **the inference from them was**, and it is the exact
inference that having no held-out loss made unavoidable.

The other correction is smaller and is to this same section: §3's table quotes a 512-row probe at
0.2360 against the full 24,029-row measurement's 0.225133, a 4.7% difference. The 512-row figure was
labelled as a probe and is superseded, not contradicted.

---

## 7 · Two things worth doing that this measurement makes cheap

Neither is proposed as a decision; both are recorded so they are not rediscovered.

1. **`ckpt.retain = 16` cost this arm its minimum.** The hole is 69 epochs wide and permanent.
   `configs/micro.toml` already ships `retain = 64`; the two run configs should follow when they are
   next touched for another reason (moving them now moves `config_hash`).
2. **The AR arm spent ~92 of 100 epochs getting monotonically worse** — roughly 31 hours of node1 on
   a checkpoint nobody should score. If the matched-schedule rule survives review, that cost is
   structural rather than accidental, and worth naming as a cost of the rule rather than a bug.
