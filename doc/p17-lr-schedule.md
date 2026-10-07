# The learning-rate finding is WITHDRAWN

**Status: the pre-registered decision rule fired and it says withdrawn.** The result this page
previously led with — *lowering the learning rate gains 0.0134 nats at equal compute* — is an
artifact of scoring **raw weights**. It does not appear on the object a run actually deploys.

## 1 · The verdict

Phase 0k re-ran the ladder with `--score-ema`: the checkpoint's EMA state restored, updated through
the branch, and **scored**, so the branch is a faithful continuation of the run and its numbers are
comparable to a checkpoint's. 16 branches, 4 replicas × 4 multipliers, all at design
`62628cff21c8e546`, all points stamped `scored: "ema"`, none diverged.

| m | held-out @ n=1000, **EMA** | held-out @ n=1000, raw |
|---|---|---|
| 0.03 | 0.248242 | 0.243349 |
| 0.1 | 0.246439 | 0.239437 |
| 0.3 | 0.244656 | **0.238742** ← raw minimum |
| **1 (shipped)** | **0.243872** ← EMA minimum | 0.252168 |

**Gain of m=0.3 over m=1, EMA-scored: −0.000783 (SE 1.30e-4, 6.0 SE).** Negative. The
pre-registered three-band rule (amendments 25/27) reads `< 0.004 → the headline is withdrawn`, and
it was fixed before the data existed.

**Prediction (D) fires in its strongest form.** It asked whether the argmin would move *up* from
m=0.3 under EMA scoring, and noted that if so, EMA and low η are substitutes and the optimum is a
property of the evaluated object rather than of training. The argmin moved to the **endpoint**, and
the entire raw ladder inverted: the raw minimum is the EMA maximum and vice versa.

## 2 · The mechanism is more specific than "EMA does the same work"

The predicted mechanism was overlap — EMA at 0.999 averages ~1000 steps, lowering η reduces the
variance of the same trajectory. That is not quite what happens. Each arm's movement from its own
n=100:

| m | n=100 | n=1000 | change |
|---|---|---|---|
| 0.03 | 0.243867 | 0.248242 | **+0.004375** |
| 0.1 | 0.243842 | 0.246439 | +0.002597 |
| 0.3 | 0.243813 | 0.244656 | +0.000843 |
| 1 | 0.243755 | 0.243872 | +0.000117 |

**Every arm gets worse, and the lower the learning rate the worse it gets.** The shadow starts as
the checkpoint's EMA (0.242299) and, over a branch whose horizon equals its own averaging horizon,
turns over toward the branch's **raw** weights — which are 0.0205 worse. At low η the raw weights
barely leave the raw checkpoint, so the shadow converges to something near raw quality. At m=1 the
raw trajectory keeps improving, so the shadow has something better to average toward.

So the low-η arms are not being punished for learning slowly. They are being punished because **a
frozen trajectory gives a decaying average nothing to decay toward.**

## 3 · What this does and does not establish

**Established, and it is the load-bearing claim**: the 0.0134-nat raw-weight gain is not a property
of the deployable model. At n=100, where the shadow is still ~90% the checkpoint's 131,900-step
history, all four multipliers lie within **0.000112** of each other — the learning-rate effect is
*invisible* on the EMA at short horizon. At n=1000 it is present and **inverted**. There is no
horizon measured at which lowering η helps the deployed object.

**NOT established: that m=1 is optimal.** The branch horizon (1000 steps) equals the EMA horizon
(1/(1−0.999) = 1000), so the n=1000 column is dominated by shadow turnover and cannot be read as a
converged comparison. It says the raw gain does not transfer; it does not say the shipped rate is
best. Using this nuance to rescue the withdrawn headline would be the move the pre-registration
exists to prevent — the rule fired on the number it named.

**Still open, and now without its supporting evidence**: whether a *completed schedule* at lower η
would end better. Every number here is a constant-η branch of at most 3000 steps from a fixed
checkpoint. §4 of the previous version of this page made that caveat and it now carries the whole
weight: the schedule question was never tested, and the branch result that motivated it has not
survived.

## 4 · What the campaign actually has

- The completed run's own held-out curve, measured for the first time on 2026-09-18:
  **0.287776 → 0.241488 → 0.234773** at epochs 10 / 50 / 100 (all rows, 8 draws).
- The approach to classical is real: `drift²/D` rises monotonically to **0.8371** and `gammaD` to
  **1.5058** as η falls, and β_S could never have seen it — S is a replica spread and the shared
  drift cancels by construction.
- The catapult results (§4b–§4e), which were never load-bearing for the learning rate.

The schedule question remains the interesting one and is untested. It needs a run, not a branch.
