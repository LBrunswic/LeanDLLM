# Learning curves — what 100 epochs actually bought each arm

**Consumer:** **C2**, the project's central data-constrained claim · R4's reading (a loss result and
a pass@1 result point opposite ways) · `ckpt.retain` on the run configs · the epoch budget in
`plan/P14-tuning/`.

**Probes:** `TL-scmd-arm-is-past-its-optimum`, `TL-ar-arm-turns-at-epoch-8`,
`TL-c2-degradation-ratio`. **Reading:** `doc/heldout-curves.md`.

## The claim

Both arms are PAST their optimum at epoch 100, in opposite degrees, and neither wants more training.

| | best held-out | at epoch 100 | overshoot | late slope (85–100) |
|---|---|---|---|---|
| SCMD | 0.223555 @ **88** | 0.225133 | **+0.71%** | +1.2447e-04/ep, t = +12.9 |
| AR | 0.202621 @ **8** | 0.422439 | **+108.49%** | +1.8274e-03/ep, t = +38.0 |

Training loss was still falling on both while held-out rose — opposite signs, both significant. The
AR arm's held-out loss is **317×** its training loss.

## C2, and why it is stated as a RATIO

The degradation rates differ by **14.68×** (`TL-c2-degradation-ratio`). It is a ratio on purpose. The
two arms use different estimators — `mdlm_selfnorm_tgrid_v1` and `ar_nll_allpos_v1` — which are
different estimands whose LEVELS may never share an axis, so only within-arm quantities and their
ratio are licensed. This is the GPU KB's finding-23 discipline applied to a different measurement.

## Three bounds that travel with it

- **n = 1.** One corpus, one pair of runs. An existence proof at 47M on 168,807 rows, not a scaling law.
- **It is a LOSS result and R4's gate is pass@1.** `references/OPEN.md` R-2: this project has now
  *observed* that gap rather than merely inheriting it as a caveat.
- **The SCMD minimum is unobservable.** `retain = 16` destroyed epochs 17–84 (`TR-retain-destroyed-a-curve`),
  and 14.2% of the total descent happened inside the hole. "The minimum is at 88" is not supported:
  88 beats 85 by 5.4e-05. What is supported is *past its optimum by 85, and flat*.

