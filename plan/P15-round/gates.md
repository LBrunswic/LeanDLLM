# P15 — gates

## What is pre-registered, and what is honestly not

**`[S38]` is the phase's only committed stanza and it is RETROSPECTIVE, which it says in its own
first paragraph.** The three attribution campaigns ran 2026-09-08 to 2026-09-10; the block was
written 2026-09-11 with every number already on disk. That is recorded rather than hidden because
this project has caught itself doing the reverse — WR-125, where a stop clause's escape limb was
committed 3m38s after the launch it excused.

The consequence binds and is worth stating in the negative: **no threshold in `[S38]` bounds a
science result, and none may be added later against those same artifacts.** A bound fitted to the
measurement it then judges is WR-20's move.

**What `[S38]` does gate is VALIDITY**, and those four bounds are not retrospective because they are
properties of the join and of the estimator rather than of the answer:

| key | bound | why it is not a fitted bound |
|---|---|---|
| `eval.s38_ablation_arms_complete` | `== 3` | a paired ablation with a missing arm compares different target sets under one name |
| `eval.s38b_dose_arms_complete` | `== 4` | the dose curve is 8/16/32/64; `gold_only` supplies the \|deps\| rung and is counted with the ablation arms |
| `eval.s38_verdict_conflicts` | `== 0` | verification is the deterministic half of GAP-M7-008; a conflict means the verifier is not a function here |
| `eval.s38_draws_min` | `>= 33` | `pass_at_k` REFUSES n ≤ k; below k+1 the mean is over a population nobody chose |

## What this phase may not claim

- **No `[m] node1` figure and no `gpu24` attestation from a borrowed card.** Three of the four cards
  are borrowed (`ws-rtx4090`, `ws-rtx5080-top` ×2). Throughput, MFU, epochs/day and peak-VRAM rows
  from them are numbers about someone else's hardware. Where a borrowed clock is used at all it is
  used as a **ratio** against a node1-attested row, and the calibration is stated (1.3497× measured
  2026-09-11, with peak VRAM agreeing to 0.98 MB, which is what makes the two rows the same
  configuration).
- **No cross-host contrast.** GAP-M7-008 measured an identical checkpoint flipping 11 of 200 targets
  across machines. **Every draw of every contrast happens on one card.** Verification is the
  deterministic half and may shard anywhere Lean exists.
- **No corpus_v3 headline on the full 600.** 17 of `heldout600`'s names are train-side in all three
  of corpus_v3's splits. Every complement figure from a corpus_v3 arm is scored on the **583** held
  out under both corpora, the 17 are named, and its corpus_v2 comparators use the same 583.

## The screen's promotion rule, which is `[S30]`'s and is reused unchanged

An arm is promoted only if **the sign agrees across every seed**, ranked on (1) held-out NELBO, then
(2) pointer MRR, then (3) for the top arms only, held-out complement pass@32 — all drawn on one
card. `[S37c]` is what that rule looks like when it fires the third way: see
[`doc/s37c-ptraux-conversion-2026-09-11.md`](../../doc/s37c-ptraux-conversion-2026-09-11.md).

## What is still owed

`[S37]` has **no stanza, no emitter and no `reports/` entry** — the round's own decision instrument
is the largest campaign without one, and until it has them the screen's verdict is prose. The same
is true of `[S37c]`, `[S38b]` and `[S38c]` as separately-keyed stages; `[S38]`'s emitter covers the
dose curves' rows under `[S38]`'s own name, which is a choice recorded in that module's docstring
rather than an omission.

**Zero threshold VALUE moves in this phase** unless a pre-registered rule says to. That streak is
the project's strongest audit result and it is worth more than any row this phase could add.
