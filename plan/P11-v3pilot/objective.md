# P11 — v3pilot · runs

**This document is authoritative.** It is the plan text S22 is audited against.

> **Objective.** pilot-40M trained on the **frozen corpus_v3**, evaluated at **verified pass@32**
> on the mathlib-`fabf563a` eval pin — the first run under the post-R4 evaluation standard.
>
> **Stages:** S22 · **Depends on:** P10 (the S21e freeze) · **State:** not started ·
> **Priority 1** of the 2026-08-11 executive decision.

## What this phase is for

The 2026-08-11 decision (`plan/plan.md`, "The 2026-08-11 executive decision — R4 retired,
method-first") rests on two expectations that are recorded there as **motivations, not gates**:
a larger corpus is expected to bring significant improvement, and a larger model to handle more
sophisticated proofs. This phase is the measurement behind the first expectation: the same
pilot-40M geometry, the same eval targets and oracle environment, with the corpus as the one
moved variable — as far as the ambient-version caveat below allows "same" to mean anything.

The headline is **verified pass@32** on the `file`-split held-out targets, per the 2026-08-09
executive decision that made pass@32+ the ranking key (`plan/laptop-architecture-track.md` §3)
and the 2026-08-11 retirement of pass@1-headlined R4. pass@1 is still reported
(`eval.pass1_file`) because it is cheap, historical, and the decomposition against the ambient
floor needs it — but it ranks nothing.

## What this phase is NOT

- **It is not a v2-vs-v3 A/B.** `AMBIENT_VERSION` goes 1 → 2 at the S21e freeze, so *every*
  v2-keyed figure — the S17 arms included — is incomparable to anything trained on v3
  (`[S21]`'s ambient block states this as a gate). The comparison this phase supports is
  qualitative ("does the method keep working, and how does its pass@k curve look, on the larger
  mixed-source corpus"), not a paired delta against the v2 pilot. Anyone quoting a v2 pass@k
  beside a v3 one is contradicting a gate.
- **It is not the corpus freeze.** S21d/S21e belong to P10. `[S22].do_not_proceed_if` refuses to
  start until `ambient_version_required = 2` has a matching frozen shard, and the throughput pins
  this stage runs against are owed by the S21e freeze commit — pinning them before the shard
  exists would pin a corpus that does not exist.
- **It is not the RL phase.** The sampler here is the shipped `ConfidenceSampler` at the
  campaign anchor settings; trainable denoising policies are P12. Running both changes on one
  checkpoint would make neither measurable.

## Module contract

`module = "runs"` — no new code module. The stage reuses M5's trainer and checkpoint machinery,
M7's eval harness and the pooled verifier, and P10's frozen shard. The one build item is the
gated **pass@32 emitter** (`eval.pass32_file` has no producer when `[S22]` was written — the
row-15 pattern; the pass@k estimator and saturation tooling exist at `scmd/eval/passk.py` and
`tools/measure/passk_saturation.py`, and the emitter routes them through a gated measurement
the report can read).

## Deliverables

| item | what closes it |
|---|---|
| the pass@32 emitter | `eval.pass32_file` producible by the report path, refusing stamped/diagnostic payloads (the `s16-pass1 --draws` lesson) |
| the training run | 100 epochs on the frozen v3 shard, node1, checkpoint cadence + the rsync mirror (TO-PLAN §6's loss stands) |
| the eval | verified pass@32 + pass@1 on the pinned `file`-split targets, 8-worker pooled verification, ambient-floor decomposition reported beside the headline |
| the report | `make report STAGE=S22 MODULE=runs` — generated, never written |

## Decisions already taken

- **Eval stays at mathlib `fabf563a`** (`[S21].eval_source_pin`): a v3-trained model is scored on
  the same held-out mathlib targets and the same oracle environment every prior figure used.
- **WR-83 is withdrawn** (risk accepted, maintainer 2026-08-11, recorded beside
  `[S18.thresholds]`) — no hardware diagnosis gates this run. The checkpoint cadence is the loss
  bound; the `resolve_device` silent-CPU-fallback fix (TO-PLAN F-17) should land before launch.
- **Sequencing**: this run is priority 1 on the card. S18/P9 (priority 3) waits for it; P12's
  S23 build is CPU-side and runs concurrently.
