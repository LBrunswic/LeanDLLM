# P8 — the R4 kill gate · runs

> **Objective.** Decide, on pre-registered criteria, whether SCMD beats a matched autoregressive
> baseline on verified pass@1. **R1 first** — if the model is reciting mathlib, the comparison is
> meaningless and must not be run as if it were valid.
>
> **Stages:** S16, S17 · **Depends on:** P5, P6, P7 · **State:** **in flight** (2026-08-08) — S16
> emitted RED on one row and routed (`a67f14e`); S17's SCMD arm is complete at epoch 99 and its
> matched-AR arm lands ≈ 2026-08-08T23:10Z. **The blocker is the VERDICT, not the arm:** all six
> `[S17]` required measurements are unimplemented, so this phase cannot close on GPU time alone

> ## ═══ SEAM ═══
> **R4 kills the project.** Do not start the **3.96-day** main run until pilot-40M beats a matched AR
> baseline on verified pass@1. Everything else is downstream of this. *(2.4 days was `Lp = 32`;
> re-pinned against P4, 2026-08-03 — and at `Lp = 80` "2.39 days" is the **pilot's** number; then
> 4.52 days for the adopted stack, then 3.96 for GAP-RUNS-004's 168,807-row hold-out.)* **The pilot
> pair is 2.81 days and that figure is now MEASURED** — the SCMD arm cost 33.67 h [m] node1
> 2026-08-07, against 1.377 days predicted from `epochs_per_day = 72.62`.

---

## S16 — 20-epoch pilot smoke, SCMD **and** AR

**Purpose.** Prove the pipeline end to end and catch the two risks that are cheap to catch now and
expensive to catch at hour 21.

**Exit criteria.** **72.62 epochs/day ± 15%** *(re-pinned three times: 111.8 at `Lp = 32`, then 42.0 at
P4's `Lp = 80` re-measurement, then 63.57 on 2026-08-04 when `[perf].compile_model` and
`[perf].flex_cross_attention` were defaulted ON, then 72.62 on 2026-08-05 when GAP-RUNS-004's
three-way train-side hold-out made an epoch 168,807 rows instead of 192,836 — `[d]` from S9's
225.533 ms at micro-32 over the smaller denominator, no new measurement. The run
itself ships micro-**16** and measures **61.90/day**, inside the band; `[S16]`'s block says why that
is disclosed rather than re-pinned)*; no OOM; **VRAM ≤ 11.533 GB** (micro-16 measured 10.485 + 10%,
tightened 2026-08-04 when the measurement GAP-M5-006 was blocked on arrived — WORK_REVIEW WR-66);
loss decreasing by epoch 5;
**grad norm settled below its warm-up peak by step 5,000** (R8) and `loss_by_t[0]` stable;
`ptr_frac_pred` inside the R9 band throughout; **20-epoch pass@1 > 0** — any non-zero value proves
the pipeline end to end.

**Pre-register R4 here.** Three `comparison` rows committed with `declared_at` set **before the runs
finish**. `inconclusive` is a first-class verdict.

### Two deferred decisions land at S16, keyed

1. **The BM25 `k1`/`b` re-decision against verified pass@1** (GAP-M2-002's deferral). Mean rank was
   the only objective available before a model existed; pass@1 is the objective it was a proxy for.
   **If the smoke's pass@1 is too weak to separate the grid, the decision escalates to S17's full
   campaign — and the report says so** rather than silently picking.
2. **The `retrieval-hard` false-negative sampling, per `k1`** (`qu2021rocketqa`). The instrument is
   the surviving battery: run it on `TARGET` with the distractor substituted for the gold premise; a
   success is a demonstrated false negative. **Sample the rate, do not filter on it.**

---

## S17 — the gate: pilot-40M SCMD + pilot-40M-ar, 100 epochs each

Full `n = 64` campaign, all five ablations, all three splits.

### The four conditions, in the order they are evaluated

**(1) R1 FIRST.** Deps-removed pass@1 **≤ 0.20× headline AND ≤ 5 pp absolute**.

> If this fails, the model is reciting mathlib and the comparison is meaningless — so this branch is
> evaluated **before** the comparison, not alongside it. R1's action is *"stop; fix splits; re-run"*,
> and the main run would produce numbers that mean nothing.

**(2) The comparison.** Paired **McNemar p < 0.01 AND gap ≥ 2.0 pp** on the same 1,000 theorems.

> Pairing is free and an unpaired 3σ rule would demand ~6 pp and discard a real win.

**(3) Not worse on `novel_premises`.** Winning the file split while losing there is winning by
memorisation.

**(4) BASE-shuffled ≥ 99.5% byte-identical proofs — run on the AR arm too, and reported as a pair.**

> SCMD's number is a near-tautology: §5.1's invariance is structural and S9 already measures it at
> < 1e-12. **The AR arm's number is the informative one.** `chen2024premiseorder` measures **over
> 30%** lost to premise permutation alone on models that read premises as a prompt, amplified as
> distractors are added. An architectural asymmetry inside a comparison the project defends as
> *matched* must be reported **by** the comparison, not discovered later.

### The name pair inverts (v1.2)

Training names are randomised, so v1.1's `opaque_names` arm is **the baseline by construction** and
the informative arm is **real names** — run on both arms, expected ≈ no change.

A large move in either direction is name-surface sensitivity, and the arm doubles as the
**train/deploy shift measurement** (§9). Rename the `[S17]` gate key (`opaque_rel_drop_max`) in the
same commit.

### Add the paraphrase pair

Verbatim-gold vs paraphrase-slot pass@1. The drop is bounded and **reported as a pair**.

### Two reporting obligations that are not thresholds

**The AR arm's best-epoch checkpoint is reported beside its epoch-100 one.**
`muennighoff2023scaling` puts AR saturation near 4 epochs; a matched schedule may be well past the
AR arm's best, and a checkpoint is free. Reporting only epoch 100 would be winning against a
handicapped baseline without saying so.

**The report must record §9's own caveat**: this baseline is **fixed-order** AR, and `du2026a3`
argues an any-order arm would make the gate genuinely decisive. A PASS here is a pass against the
**weaker** of the two available tests, and the report must say so rather than let a green badge
overstate it.

**Gold-only ceiling reported.**

---

## Budget

S16: 1 day + 9 h GPU. S17: 2 days + 43 h GPU. *(GPU-hour figures inherit §5.4's supersession and
re-total at P4.)*
