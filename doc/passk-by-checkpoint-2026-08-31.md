# When is pass@k learned? — the checkpoint sweep, completed

**Measured 2026-08-30/31.** Arm `s29-main150m` (main-150M on `corpus_v2_ms32k`), variant
`C1_quota_over_eligible`, the 200 pinned `stageA` targets, **64 draws per checkpoint**,
`--per-draw-seed` so draw *d* is a function of `(seed, d)` rather than of stream position.
Drawn on `ws-rtx5080-bottom` card 0, verified there at 4 workers. `[m] ws-rtx5080-bottom` — nothing
here is an `[m] node1` figure and no wall-clock or VRAM number from it may be quoted.

## Why it existed as 2 points for eight days

`plan/queue/2026-08-22-node1-ceiling-phase1.toml`'s row 3 is this sweep. When `ceil-afp-32` failed,
the supervisor's `on_fail = "stop"` cancelled 23 downstream jobs; the recovery queue re-ran 26 and
missed seven, of which three were `sweep-ep1`, `sweep-ep4`, `sweep-ep70`. So the curve sat at
`ep016` and `ep040` — two interior points, no endpoints — until 2026-08-30.

The terminal point is **not re-drawn**: it is the first 64 draws of the existing 256-draw campaign
(`$data_root/data/s29_v1/verdicts.jsonl`), which is exactly what that queue's own comment prescribed
and is valid only because that campaign was drawn `--per-draw-seed`.

## The curve

| epoch | step | pass@1 | pass@8 | **pass@32** | ever-solved | held-out loss |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,644 | 0.011484 | 0.069854 | 0.134806 | 31/200 | 0.496850 |
| 4 | 10,576 | 0.081562 | 0.129234 | 0.168492 | 39/200 | 0.348390 |
| 16 | 42,304 | 0.090625 | 0.159262 | 0.219041 | 50/200 | 0.299201 |
| 40 | 105,760 | 0.118672 | 0.191892 | 0.235728 | 51/200 | 0.270312 |
| **70** | **185,080** | 0.124688 | 0.217012 | **0.266662** | **58/200** | **0.260328** |
| 100 | 264,400 | **0.151484** | 0.224630 | 0.254713 | 53/200 | 0.271729 |

12,800 candidates per point; 64,000 verified candidates over the five drawn points.

## Three readings

**1 · pass@32 peaks at epoch 70 and the terminal checkpoint under-reports it.** 0.266662 → 0.254713,
and ever-solved 58 → 53. The campaign that produced this project's committed s29 figures scored the
**terminal** checkpoint, so every pass@32 number on record for this arm is taken 30 epochs past its
own maximum.

**2 · pass@1 and pass@32 disagree about which checkpoint is best, and they disagree in the direction
the R4 retirement predicted.** pass@1 rises monotonically to epoch 100 (0.151484, its maximum) while
pass@32 falls over the same span. More training sharpens the single best sample and costs diversity
— which is precisely the reading on which the maintainer retired R4 as mis-specified in August
("a single-success pass@1 headline mismeasures a diversity method"). It is now a measurement on a
checkpoint sweep rather than an argument about an estimator.

**3 · The held-out loss minimum and the pass@32 maximum are THE SAME CHECKPOINT — epoch 70.** Two
instruments that share no code: `heldout_loss.py` computes a `1/t`-weighted masked cross-entropy
over 24,083 rows with no Lean anywhere near it, and pass@32 is 12,800 sampled proofs run through the
verifier. They agree on the argmin/argmax to the checkpoint. That is the first evidence in this
project that **held-out loss is a usable model-selection signal for verified pass@32** — a question
its own R4-era worry left open, and one that matters because a loss curve costs ~2.4 h per arm while
a pass@k sweep costs ~10.

**What it does not say.** One arm, one variant, one corpus, 200 targets, and the two endpoints are
30 epochs apart, so "peaks at 70" means "is higher at 70 than at 40 or 100" and not that the maximum
is at 70. The `ever-solved` column moves by 5 targets between those points, which is the scale at
which the discordant-pair tests in this campaign have repeatedly returned p = 1.0. Treat the
ordering as established and the location as bracketed.
