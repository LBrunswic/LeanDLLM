# Stage B — training-free probes of generation structure and selection on v5e (pre-registration)

Written 2026-10-24, before any Stage B draw. Committed before the first draw, so the commit time is the
registration time.
- **Design and costs:** `/data/scmd/scratch/v6/science/STAGE-B-SCOPE.md`.
- **Why these probes:** the science audit, Dropbox `LeanDLLM-literature/scmd-science-audit-2026-10-24` (§1.4, §2, §3.1, §3.3).
- **Nothing here is a gate.** Stage B decides which generation and selection interventions go forward to controlled training contrasts (Stage C).

## Fixed before drawing

**Checkpoints.**
- **Screen:** `s43f-none-s1` at step 252,300 (e100), config `configs/pilot40m-v5e-none.toml --set seed=1`, view `545a1e67`.
- **Confirmation:** `x066-ctl-s1` and `x066-ctl-s2` at step 252,300 (`configs/pilot40m-v5e-ctl.toml`). This is the only v5e pair with distinct initialisation.

**Card.** Every screen draw is made on one RTX 4090; every confirmation draw on one RTX 4090. node1 and ws-rtx4090 are bitwise identical on X-064's check; no 5080. Paired comparisons never cross cards.

**Populations** (lists in `/data/scmd/data/stageb_v1/targets/`, sha256 prefixes from the scope):
- **R477:** the 477 test1000 complement targets with gold < 24 tokens (`83e4b0451dcee740`).
- **T100:** 100 of the 404 complement targets with gold ≥ 24 tokens, drawn by `random.Random(20261024)` (`c7890fa79a1d7ae0`).
- **C881:** the full complement, drawn only if a screen arm moves ≥ 24-token pass@32.
- The floor is the [S43f] 119-target floor, unchanged.

**Draws per target.** n = 64 in the screen (X-064's gain is +0.118 at n = 64 against +0.124 at n = 160); n = 160 on R477 in the confirmation.

**References.**
- **ref-A:** `l1seq@512` (`--syntax l1 --max-take-per-step 1 --steps 512 --early-exit --compact --shared-memory`, T 0.7).
- **ref-B:** C1@32 (`--schedule-domain eligible --steps 32`).
- Both are re-drawn with `--record-ids`.

## Metrics (the measurement contract, M1 and M4)

- **Primary:** paired Δ pass@32 against the arm's reference on the 8–23-token band of R477 (370 targets).
  - Estimator: the unbiased pass@k estimator, n = 64.
  - Interval: 95% paired bootstrap over targets, 10,000 resamples, `numpy.random.default_rng(20261004)`.
- **Secondaries, always reported:**
  - pass@32 per gold-length bucket (1–7, 8–15, 16–23, ≥ 24);
  - non-gold-text pass@32;
  - pass@32 on D0 and NEAR1 non-twins (VER-TWIN definitions) in the 8–23 band;
  - T100 non-termination rate, defined as no `<eos>` anywhere in the canvas (exact, from `--record-ids`);
  - interior-pad and content-after-eos rates;
  - draw length / gold length;
  - decoder-side pointer recall and precision against gold citations, by bucket;
  - pointer tokens per draw.

## Arms and reading rules

| probe | arms (screen) | rule |
|---|---|---|
| G-B1a step budget | `l1seq@S`, S ∈ {32, 64, 128, 256}, against ref-A | The **step pin** is the smallest S whose primary Δ ≥ −0.01 (point estimate) and whose T100 non-termination is ≤ ref-A + 0.02. |
| G-B1b schedule vs steps | block / C1 / C2 at S = 128 (C2 cap ⌈512/S⌉), n = 32, pass@8 | Descriptive. Separates commit granularity from sequentiality. The 64/256 ladder is drawn only if a 128 cell moves the primary by ≥ 0.02. |
| G-B2 termination | canvas64 (`--steps 64 --canvas-ly 64`) against `l1seq@64`; canvas-oracle (diagnostic upper bound, leaks length); canvas-mix; eos cut / void under ref-A and under ref-B | Promotion rule (below). canvas-oracle is never promoted; it bounds what length control could buy. |
| G-B3 pointer knobs | `--ptr-first`; `--ptr-temperature 1.4` (twice the base T); `--ptr-slots-min 4` | Promotion rule. These values are fixed here a priori and are not tuned on these draws. |
| V-B1 selection under hard negatives | `H_match`, `H_top`, `share`, `--ablation deps_removed`, under ref-A; repeated under ref-B | Let G = pass(ref, 8–23) − pass(deps_removed, 8–23), the value of having the gold. Selection is called **shortcut-dependent** if an arm with AUC ≤ 0.55 loses ≥ 0.5·G (CI excluding 0). `share` is used only if its shared-constant AUC on the scope's §1.4 probe is ≤ 0.55; otherwise it is reported as not built. |
| V-B2 slot count | `--k-cap 8 / 16 / 32`, `--k-fill 128`, against the natural load | Descriptive: the K-cost curve on v5e. |
| V-B3 truncation | `--slot-cut whole_segment` (and `own_only` as a bracket) | Descriptive. Low power on v5e (39 targets in the 8–23 band with a gold slot cut). |

**Promotion rule** (G-B1, G-B2, G-B3). An arm is promoted to the confirmation if either:
- (a) its primary Δ has a 95% CI lower bound > 0; or
- (b) its T100 non-termination rate falls by ≥ 0.05 absolute, with a CI upper bound < 0, and its primary Δ point estimate ≥ −0.01.

At most 4 arms are promoted, ranked by primary Δ, then by the non-termination change.

**Confirmation.** Each promoted arm and its reference are drawn on `x066-ctl-s1` and `x066-ctl-s2` (R477 at n = 160, T100 at n = 64). An arm is **confirmed** if its rule holds on the target-pooled bootstrap over both seeds **and** both seeds' point estimates have the same sign.

## Disclosure

- Every arm is reported, promoted or not, with every unmatched item listed. For example, `H_match` changes lexical similarity and popularity together; canvas arms change both the canvas and the step budget unless paired with `l1seq@64`.
- The screen is exploratory: no multiplicity correction applies to it, and the confirmation is the test.
- Seeds of `s43f-none-s1/s2` share initialisation, so `s2` is never used as a second seed.

## Amendment 1 (2026-10-24, before any Stage B draw)

Prompted by the implementation's acceptance probe of the `share` draw over the 881 complement targets.

**The finding.** `share` meets the AUC ≤ 0.55 bar, but it does so by reversing the cue, not removing it:
- shared-constant AUC 0.352;
- distractors share 4.24 of the target's constants on average, against gold's 2.33;
- gold is kept in 881/881;
- popularity AUC 0.524.

So `share` is an **adversarial** arm: a model that picks slots by shared constants is actively misled. That is not the same question as whether selection works once the cue is absent. The amendment separates the two.

- **New arm `share_matched` (V-B1)**, under ref-A, and under ref-B for robustness. Distractors are drawn so that each gold slot's shared-constant count is matched in distribution by the distractors of the same (role, length) stratum.
  - Acceptance on the same 881-target probe, before any draw: shared-constant AUC in [0.45, 0.55]; popularity AUC reported; gold kept in every load.
  - If the bar is not met, the arm is reported as "not built" and never drawn.
- **Reading V-B1:**

  | arm | role |
  |---|---|
  | `share_matched` | neutral; tests selection without the cue |
  | `share` | adversarial; tests reliance on the cue |
  | `deps_removed` | the floor of having no gold |

  - **shortcut-dependent** (unchanged definition) is evaluated on `share_matched`.
  - **misled by the cue** is defined as `share` losing ≥ 0.5·G more than `share_matched` (CI excluding 0). Both are reported.
- **Disclosed unmatched item:** the hard draws present fewer slots than the natural load. Over 50 R477 targets the means are F 57.3, `H_match` 47.2, `H_top` 43.3, `share` 40.4. V-B2's K curve is the reference for how much a slot-count change alone moves pass@32. The table reports every arm's mean presented slot count.
- **Pre-flight addition:** a canvas64 cell in the P0 pilot, because a short canvas under the 4090's compile path is untested.
- **Measurement note:** under `--compact`, positions right of a finished row's first `<eos>` are stand-in content, not model output. `content_after_eos` is therefore read only from draws without `--compact`; ref-A uses `--compact`, so for it only the fields up to the first `<eos>` (`first_eos`, `n_pad_interior`, non-termination) are read.

## Amendment 2 (2026-10-24, before any Stage B draw)

Prompted by the independent code review (`/data/scmd/scratch/v6/science/stageb-review/REVIEW.md`). The review approved every feature and found one must-fix (M1) and four should-fix items.

**M1: acceptance on the population where an arm is drawn.** Amendment 1 accepted `share_matched` on the 881-target complement (AUC 0.545). V-B1, however, is drawn on R477, and there `share_matched` is not neutral. From now on every acceptance statistic is computed on the population an arm is drawn on. The committed probe (`scmd.eval.hardneg.probe`) gives the following on R477 and its 8–23 band (`/data/scmd/scratch/v6/science/stageb-amend2/probe_r477.json`). These values are frozen:

| draw | shared-constant AUC R477 (gold / distractor mean) | AUC on the 8–23 band | popularity AUC (band) | BM25 type-ref AUC (band) | mean presented slots (band) |
|---|---|---|---|---|---|
| F (shipped) | 0.872 (3.40 / 0.26) | **0.862** | 0.331 | 0.602 | 52.4 |
| H_match | 0.813 | **0.801** | 0.502 | 0.516 | 44.7 |
| H_top | 0.674 | **0.650** | 0.512 | 0.289 | 40.0 |
| share_matched | 0.572 (3.40 / 3.41) | **0.563** | 0.402 | 0.464 | 43.6 |
| share | 0.436 (3.40 / 4.06) | **0.416** | 0.484 | 0.347 | 38.5 |

`share_matched` is kept as the **near-neutral** arm (band AUC 0.563); it is not called neutral. It is not tuned further: three matching rules were tried on the 881 probe (0.553, 0.551, 0.545) before Amendment 1 (S4), and a fourth would fit the acceptance statistic to the population being read.

**V-B1 reading (replaces Amendment 1's binary reading).** The five draws form a graded cue, with band AUC 0.862 → 0.801 → 0.650 → 0.563 → 0.416. V-B1 is read as a dose–response:

| quantity | definition |
|---|---|
| per-draw loss | Δᵢ = pass@32(drawᵢ, 8–23) − pass@32(F, 8–23), paired target bootstrap as in the primary metric |
| G | pass@32(F, 8–23) − pass@32(deps_removed, 8–23), the value of having the gold |
| reliance slope | the least-squares slope of Δᵢ on (AUC_F − AUCᵢ) over the four non-F draws, refit in every bootstrap resample |

- **shortcut-dependent** if both:
  - the reliance slope's 95% CI excludes 0, with pass falling as the cue weakens; and
  - `share_matched`'s Δ ≤ −0.5·G, with its CI excluding 0.
- **misled by the cue** if Δ(share) − Δ(share_matched) ≤ −0.5·G, with its CI excluding 0.
- **Slot count.** The hard draws present fewer slots, and fewer slots is the direction that *helps* (the K cost), so the confound works against finding a loss. Each draw's presented slot count is reported beside its Δ. V-B2's K curve, which caps the natural load to 8, 16 or 32 slots, gives the slot-count-only effect for reference.
- Every V-B1 Δ is reported under ref-B (C1@32) too, as M2's robustness check.

**S1: canvas fill.** On short canvases (16–128) many draws end with `<eos>` at the last canvas position after filling the canvas. The registered "no `<eos>`" metric would count them as terminated.
- **canvas-fill** means a draw has no `<eos>` before the last canvas position.
- Promotion clause (b) uses canvas-fill for every arm; both rates are reported.
- canvas-oracle is never promoted (unchanged).

**S2: `own_only` is dropped.** It differs from `whole_segment` on 16 of 3,895 cut slots, so as a bracket it carries no information.

**S3: scoring.** `v5e-score` does not tell presentation-flag jobs apart, so it is not run on Stage B jobs. The Stage-B scorer (`/data/scmd/scratch/v6/science/stageb-scorer/`, validated 23/23 against X-064 and [S43f]) reads every job's `draw.*` and `sampler.*` blocks and refuses pairs drawn on different cards or target lists.

**Clarifications the scorer needed.**
1. "CI excluding 0" in V-B1 applies to the stated difference itself.
2. A promoted arm is confirmed by the clause that promoted it.
3. If no step budget qualifies, the step pin is 512.
4. G-B1b is descriptive (pass@8 at n = 32). Its cells are compared with each other and with ref-B.
5. An arm is also drawn on **C881** (n = 64) if either:
   - its T100 pass@32 Δ has a CI lower bound > 0; or
   - it is promoted by (a) and its ≥ 24-token point gain is ≥ 0.01.
