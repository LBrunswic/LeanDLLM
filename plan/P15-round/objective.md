# P15 — objective

**Break the 30% landmark, or find out what actually stops it — and this time with validation loss,
success/failure case analysis, and a synthesis of the whole round.**

The three additions are the maintainer's, stated 2026-09-06. Previous rounds had none of them:
`eval_metric` had **0 rows across all 19 runs**, and no report has ever put an arm's failure modes
beside its score.

## What this phase inherits, and why it changes the question

`doc/ceiling-review-2026-09.md` is the committed answer to *why 30% is the ceiling*, and the answer
redirects the work:

- **The 30% is a property of the population.** `0.291383` is pass@128 on the pinned 200, which is
  53 ambient-trivial (26.5%) + 17 unwinnable (8.5%) + 130 informative.
- **On an honest held-out set the model ≈ the tactic battery.** Pilot `0.163704` against an ambient
  floor of `0.163333` on `heldout600`. Off the floor the real number is **0.070565**.
- **Memorisation gap 1.94×** (train400 `0.316740` against held-out `0.163704`), and **scale is
  refuted a third time** — main-150M ties on held-out and is *worse* on train400 at 3.08× the
  parameters.
- **The sampler branch is closed** (T and step count null, checkpoint selection +1.4 pp) and
  **selection is not the bottleneck** (+83.6% pointer MRR reads 3.18× *down* on the informative
  complement).

So scale and sampling are spent. What is left is corpus-side and config-side — and every config knob
in this project sits at a value nobody chose, because **every LR/warmup sweep ever run was invalid**:
`--steps` capped the run and not the cosine, so every arm finished at ≥99.98% of peak LR. This is the
first round that can sweep them honestly (`optim.schedule_total_steps`, `scmd/train/loop.py:295`).

## The ranking key, fixed

**Held-out complement pass@32** — `heldout600` minus the 98 the ambient battery closes, so 502
targets. Currently `0.070565`. Every headline reports the **ambient floor (0.163333)** and the
**gold ceiling (~0.86)** beside it. Pinned-200 stays a continuity row and is never the headline.

**Honest expectation.** 0.071 → 0.30 is 4.2× and will not happen in a week. Complement **0.10–0.12**
is +50% on the only number that measures proving, and would be the first real movement since S17.

## The arms

A wide pilot-tier screen with a cosine that finishes (12 arms × 3 seeds, one seed per card), then
the 2×2 the screen authorises:

| | corpus_v2 | corpus_v3 |
|---|---|---|
| shipped optimiser | the round's control | **arm B** `pilot40m-v3-round` |
| `beta2 = 0.999` | **arm A** `pilot40m-tuned` | **arm C** `pilot40m-v3-tuned` |

With all four, `(C − B) − (A − control)` is an interaction rather than a guess. Beside them,
attribution: §9's ablations against a trained model, and the |BASE| dose curve at both tiers.

## State

**Synthesis written; confirmation campaign unfinished.** The screen has run at three seeds (0, 3, 4
— two seeds lost to `ws-rtx5080-bottom`'s withdrawal, which is a hardware loss and is reported as
one). `[S38]` and `[S37]` have both emitted. The synthesis, `doc/round-2026-09-13.md`, is written
and is the place to read what the round found. What it is honest about owing: the beta2 correction
`[S37]` promoted on held-out NELBO has no confirmed pass@32 delta, because the 100-epoch
confirmation arms (seed-1 replicates, the corpus_v3 2×2, the `K`-dose replication) are 54–92%
through their step budgets and have not progressed since 2026-09-24.

See [gates.md](gates.md) for what this phase may and may not claim, [caveats.md](caveats.md) for the
four constraints that shape the design rather than only the reporting, and
[grounding.md](grounding.md) for where each number above comes from.
