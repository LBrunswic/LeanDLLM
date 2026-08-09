# R4's first internally-matched pass@1 — and it reads against SCMD

**Measured 2026-08-09 on node1.** Both S17 pilot arms, the same 200 pinned `file`-split held-out
targets, the same host, the same seed 0, the same `n = 4`, the same Lean (`repl_rev 0cc6026`).
Artifacts: `$data_root/data/s17_v1/node1-pass1-{scmd,ar}.json` and their candidate dumps. Fixture:
`tests/fixtures/r4_pilot_arm_comparison.json`, with eleven tests that recompute every statistic
below from the stored counts.

> **THIS IS NOT R4.** R4's protocol is `n = 64` over 1,000 theorems with all five ablations. This is
> 200 targets at `n = 4` — what `[S16]`'s `pass1 > 0` row already calls a plumbing check. No
> threshold moves in this document, no gate is evaluated, and `[S17]`'s pre-registered rows are
> untouched. What follows is a measurement and a decomposition of it.

---

## 1 · The headline

| | SCMD | AR |
|---|---:|---:|
| **pass@1** | **0.10750** (86/800) | **0.18125** (145/800) |
| targets ever solved | 30 | 41 |
| `has_gold` stratum | 0.05474 (30/548) | **0.12044** (66/548) |
| `zero_gold` stratum | 0.22222 (56/252) | **0.31349** (79/252) |
| wall | 1,753 s | 2,589 s |

**The AR arm scores 7.375 pp higher.** Paired over the same targets: **b = 6** solved only by SCMD,
**c = 17** solved only by AR, McNemar exact two-sided **p = 0.0347**.

Read against `[S17]` condition 2 — *paired McNemar p < 0.01 AND gap ≥ 2.0 pp*, in SCMD's favour —
the point estimate is against SCMD by more than the bar's width, and the evidence does not meet the
bar's standard in either direction.

**Two things must travel with that number.**

- **Both arms lose to a constant.** GAP-M7-007 measured `by aesop` alone closing 45 of these same
  200 targets — **0.2250**. Neither trained arm reaches it. A comparison between two models that are
  both below a zero-parameter policy is still a valid *comparison*; it is not a capability claim.
- **Half this discordance is the size of pure noise.** GAP-M7-008, measured hours earlier: the
  *same* checkpoint scored on two hosts produced **11** discordant targets. Here b + c = 23.

---

## 2 · Where the gap lives, and it is not the mathematics

The candidate dumps classify every failure by its own Lean error string.

| | SCMD | AR |
|---|---:|---:|
| **fails to parse** | **452 / 800 = 0.5650** | **135 / 800 = 0.1688** |
| unknown name | 8 | 62 |
| elaborated, failed to close | 195 | 393 |
| inadmissible | 55 | 61 |
| REPL error | 4 | 4 |
| **reached the elaborator** | **344** | **661** |

**The SCMD arm fails to produce parseable Lean on 56.5% of its draws, against the AR arm's 16.9% —
3.3×.** It is not losing arguments about mathematics; on most draws it never gets to have one.

### GAP-M3-005 is an arm asymmetry, and it is a hard zero

`live_after_first_pad > 0` — content still alive after the first `<pad>`, which `render_proof` then
deletes, splicing two fragments into text Lean cannot read:

| | draws with a splice | of which succeed |
|---|---:|---:|
| SCMD | **194 / 800 = 0.2425** | **0** |
| AR | **0 / 800** | — |

**Not one of the 194 succeeds.** All 86 of the SCMD arm's successes come from the unspliced 606
(rate 0.1419), so this defect is levied on one arm of a comparison the project defends as *matched*.

> **CORRECTION, 2026-08-09.** This paragraph read *"The AR arm cannot produce the shape at all —
> once it emits `<pad>` the tail is pad"*, and that is **false**. `ArSampler`'s
> `honour_pad_argmax` forces `<pad>` only where the model's **argmax** is `<pad>`
> (`scmd/model/sample.py:735`); it leaves the **draw** untouched wherever the argmax is content, so a
> drawn `<pad>` at a content-argmax position is committed there exactly as on the diffusion arm.
> Nothing absorbs afterwards either — `done` is fed only by `eos_id`, which is `None` at every call
> site because the corpus writes no `<eos>`. **The AR arm's 0 of 800 is an empirical count, not a
> mechanism**, and the repository's own `xfail(strict)` in
> `tests/unit/test_model_sample_temperature.py` had said so the whole time. The correction does not
> change any number on this page; it changes how the asymmetry may be argued, and it means family A's
> AR half is a real change rather than a no-op. See `plan/P8-gate/sampler-screen.md` §2.3 and the
> technical report §19.2.

**It is a contributor, not the whole story**: 308 of the 452 parse failures (68%) have no splice.

### Conditioning on parsing brings the arms close — and the *reversal* is not robust

| | reached elaborator | ok | **pass@1 given it parsed** |
|---|---:|---:|---:|
| SCMD | 344 | 86 | **0.2500** |
| AR | 661 | 145 | **0.2194** |

And restricted to the **140 of 200** targets where *each* arm emitted at least one parseable
candidate: b = 6, c = 11, **p = 0.3323** — the 0.0347 does not survive.

**But "parse failure" is a reading of the error list, and the reading changes the conclusion.**
Three definitions, all recorded in the fixture rather than one chosen:

| definition | SCMD | AR | ratio | SCMD given parsed | AR given parsed |
|---|---:|---:|---:|---:|---:|
| any error matches a broad parse-ish pattern *(used above)* | 452 | 135 | 3.35× | 0.2500 | 0.2194 |
| any error is a Lean parse error (`unexpected …`) | 413 | 107 | 3.86× | 0.2245 | 0.2104 |
| the **first** error is a Lean parse error | 255 | 81 | 3.15× | **0.1590** | **0.2028** |

**The ~3× ratio is robust. The direction reversal is not** — under the strictest reading SCMD is
still behind conditional on parsing. Picking the definition that supports the nicer reading is the
move WR-20 refuses, applied to an analysis choice rather than a threshold, so the claim is narrowed
to what survives all three: **conditional on parsing the arms are within 1.3× of each other, where
unconditionally they are 1.69× apart.**

> **All of these condition on a POST-TREATMENT outcome and the two conditioned populations are
> different targets.** They show where the gap lives. They do **not** establish that repairing the
> sampler would reverse the headline, and this document does not claim it. A target on which an arm
> produces parseable output is, on average, an easier target for that arm.

### The `has_gold` asymmetry, and what stratifying does to it

Unconditionally the AR arm's advantage is **larger** on `has_gold` (2.20×) than on `zero_gold`
(1.41×). `has_gold` is the stratum where premises are presented and selection is the task —
**C1's own regime** — so an "AR wins because it reaches ambient tactics better" story predicts the
opposite ordering and does not fit. **That was written here as having no comfortable reading. It has
one, and it is length.**

| | median gold proof | SCMD spliced | SCMD parse-fail | AR parse-fail |
|---|---:|---:|---:|---:|
| `has_gold` | **84 chars** | **158 / 548 = 0.288** | 0.620 | 0.197 |
| `zero_gold` | **7 chars** | 36 / 252 = 0.143 | 0.444 | 0.107 |

The splice rate is **exactly 2×** on the stratum whose proofs are **12× longer**, and splice
detection does not touch the error classifier at all — it is `live_after_first_pad`, a structural
field. That is **R8** (length-driven diffusion instability) as a measurement.

And conditioning on parsing collapses most of the stratum asymmetry:

| definition | `has_gold` SCMD | `has_gold` AR | `zero_gold` SCMD | `zero_gold` AR |
|---|---:|---:|---:|---:|
| broad-any | 0.1471 | 0.1514 | **0.4000** | 0.3511 |
| strict-any | 0.1288 | 0.1429 | **0.3733** | 0.3480 |
| strict-first | 0.0852 | 0.1372 | 0.2963 | 0.3376 |

**What is robust**: the parse-failure ratio is 3.0–4.5× in *both* strata, and in every definition
the conditional gap is far smaller than the 2.20× unconditional one — `has_gold` narrows to
1.03×–1.61×. **What is not**: who leads conditionally. AR leads `has_gold` under all three but by
anywhere from 1.03× to 1.61×, and `zero_gold` flips with the definition.

So the alarm is **substantially weakened and not eliminated**. What this does not support is the
strong reading in either direction — neither "SCMD is beaten in C1's own regime" nor "it is only a
decoder problem."

---

## 3 · What this changes, and what it must not

**It does not fire R4.** R4 is `n = 64` over 1,000 theorems and has not been run. `[S17]`'s rows
stand exactly as pre-registered, and nothing here is a reason to move them — a threshold moved after
seeing a measurement is the move WR-20 refuses, and that rule protects a *disappointing* result
exactly as it protects a good one.

**It does change what the next build is.** Before this, the critical path was R4's verdict machinery
(six unimplemented `gate.*` rows, `decide_comparison` with no CLI caller). That is still owed. But a
campaign that spends 24% of the SCMD arm's draw budget on candidates that cannot succeed by
construction is measuring the sampler as much as the model, and GAP-M3-005 is already written up,
already `xfail(strict)`, and is a decoder change rather than a retrain.

**Three things are worth knowing before anyone prices a fix.**

1. **The splice repair is bounded and computable in advance.** If the 194 spliced draws scored at
   the arm's own unspliced rate (0.1419), the arm would land near **0.1419** overall — closing
   roughly half the 7.375 pp gap and not all of it. That is arithmetic on this draw, not a
   prediction; the repaired sampler would draw different proofs.
2. **The remaining 308 unspliced parse failures are the larger term** and have no filed cause. That
   is R6/R8 — length-driven diffusion instability and syntactic validity — as a measurement rather
   than a risk register entry.
3. **Any repair to the SCMD sampler unmatches the pair** unless both arms are re-scored under it,
   the same argument `plan/P8-gate/caveats.md` §20 already makes for samplers and GAP-M1-006 already
   makes for the verifier.

---

## 4 · The AR arm's best-epoch checkpoint

`plan/P8-gate/objective.md:97` requires the AR arm's best checkpoint reported beside its epoch-100
one, because a matched schedule may be well past it. `doc/heldout-curves.md` measured how far past:
the AR arm's held-out minimum is at **epoch 8**, and epoch 100 is **+108.49%** above it.

So the comparison above scores the AR arm at **2.08× its own best held-out loss** — and it still
wins by 7.375 pp. The epoch-8 probe (`--at-step 21104`) is the obligation being discharged.

**It landed, and it resolves the opposite way from what the obligation anticipated.**

| AR arm | held-out | pass@1 | **targets ever solved** | successes per solved target |
|---|---:|---:|---:|---:|
| **epoch 8** (its held-out best) | **0.202621** | 0.15375 (123/800) | **47** | 2.62 |
| epoch 100 (matched schedule) | 0.422439 | **0.18125** (145/800) | 41 | **3.54** |

**The two checkpoints disagree about which is better, and which one wins depends on what you count.**
Held-out loss prefers epoch 8 by a factor of two. **Target coverage agrees with it** — epoch 8 solves
**47** theorems against epoch 100's 41. The **headline rate disagrees**, because epoch 100 is more
*consistent*: it converts the targets it can solve into 3.54 of 4 draws against epoch 8's 2.62.
Paired at target level the two are not distinguishable at all — b = 16, c = 10, **p = 0.3269**.

So this is not the flat "held-out NLL and pass@1 dissociate" that `references/DISCREPANCIES.md`
warns about. It is sharper: **pass@1 at `n = 4` conflates coverage with consistency, and across this
arm's own checkpoints the two move in opposite directions.** The overfit checkpoint has lower output
entropy, so at `T = 0.7` it repeats itself; the earlier one explores wider and lands less often.
`pass@k` separates them and §9 draws `n = 64`, which would resolve it directly.

### What it does to the comparison

| reading | gap | b | c | McNemar exact |
|---|---:|---:|---:|---:|
| matched schedule — SCMD ep100 vs **AR ep100** | +7.375 pp | 6 | 17 | 0.0347 |
| best-epoch — SCMD ep100 vs **AR ep8** | +4.625 pp | **2** | **19** | **0.0002** |

**The best-epoch reading is worse for SCMD, not better.** The candidate-level gap narrows — 4.625 pp
against 7.375 — but the paired test is two orders of magnitude more decisive, because AR at epoch 8
covers 47 targets to SCMD's 30 and leaves only **two** that SCMD solves and it does not.

The obligation was written on the worry that scoring AR at epoch 100 would be *"winning against a
handicapped baseline without saying so."* Measured: at target level epoch 100 is AR's **weaker**
checkpoint, so the matched-schedule comparison was, if anything, the generous one to SCMD. Raising
the obligation was right; the direction it was expected to point was not, and this is why it is
discharged by measurement rather than by argument.

---

## 5 · Record

| where | what |
|---|---|
| `tests/fixtures/r4_pilot_arm_comparison.json` | counts and per-target outcomes; no derived statistics stored |
| `tests/unit/test_r4_pilot_arm_comparison.py` | eleven tests, each recomputing its own statistic |
| `reports/gaps/S17.json` | **GAP-M3-005** priced as an arm asymmetry; GAP-M7-008 (host floor) and GAP-M7-007 (ambient floor) are the two contexts above |
| `doc/heldout-curves.md` | why the AR arm's epoch-100 checkpoint is 2.08× its own best |
| `doc/pass1-audit.md` | the SCMD arm's failure taxonomy at 200 × 4, and the host-reproducibility addendum |
