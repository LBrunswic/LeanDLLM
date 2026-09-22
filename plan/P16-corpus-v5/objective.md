# P16 — corpus_v5: FLT, and the end of the data-constrained regime

**This document is authoritative.** It is the plan text S40/S41/S42/S43 are audited against.

**Refolded 2026-09-11.** Drafted 2026-09-09 as P13 / S25-S28 against a tree at `3616c91`, where
those numbers were free; on the live trunk they are not. Renumbered to **P16 / S40-S43** (P17's
pilot at S44) with no change of content, and amended in place where the checkout has since been
measured — every amendment is marked **[AMENDED 09-11]** and keeps the sentence it corrects.
`gates.md` carries the numbering note and the two regexes that had to widen with it.
Written 2026-09-09 on the maintainer's decision of the same day; the two forks it rests on were
put and answered before a line of it existed (see §"The two decisions", below).

## What this phase is for

corpus_v2 is 21,240,825 tokens seen 100 times. corpus_v3 widens the boundary to Batteries and
lands at 192,272 examples — **564 fewer than v2**, because the widening moved deps out of `BASE`
into `A` faster than the new source added rows. That is the honest shape of P10: it made the corpus
*correct about its sources*, and it did not make it *bigger*.

`anthropics/fermats-last-theorem` makes it bigger by an order of magnitude, in one repository:

| | files | `.lean` bytes | ratio to mathlib at our pin |
|---|---:|---:|---:|
| mathlib4 `fabf563a` (v4.31.0) | 8,169 | 94,723,694 | 1.00× |
| `anthropics/fermats-last-theorem` | ≥45,938 (60,475 modules claimed) | **≥1,018,640,905** | **≥10.75×** |
| `openai/NavierStokesAndEuler` | 2,486 | 32,437,656 | 0.34× |

[m] 2026-09-09, GitHub trees API, `main` at each repo. The FLT tree response is **truncated**, so
its two figures are FLOORS. Both repos are Apache-2.0.

**The property that must hold when this phase ends:** an example manufactured from FLT carries its
library, its pin, and the ambient theory of *its own module* — including what that module
subtractively removed from `A` — and is verified in an environment that contains it.

## The claim this changes, and it is C2

C2 says masked diffusion tolerates ~100 epochs of repeated data (R_D\* ≈ 513) where AR saturates
far sooner. **That is a claim about a data-constrained regime, and this phase ends the constraint.**
At ms16k's measured 3.8206 chars/token, ≥1.02 GB of Lean source is ≈267M tokens of raw text before
any example assembly — against corpus_v2's 21.2M. A pilot-40M trained on corpus_v5 is not running
100 epochs over a small corpus; at that volume the Chinchilla-optimal token count for 47.2M
parameters is passed in well under one epoch.

**So P16 does not test C2 — it retires the premise C2 was an argument about.** Say that in the
report rather than quietly reporting a better number. The corresponding gain is C1's: `BASE` given
and sufficient over vastly more presented sets. The corresponding *risk* is new and is §3 of
`caveats.md`: 29,513 of those files are one model's output, and the epoch/LR/EMA recipe pinned at
P4/P5 was fitted to the repeated-data regime this phase leaves.

## The two decisions

Both were the maintainer's, put as forks with their costs priced, on 2026-09-09.

**1 · The pin is `leanprover/lean4:v4.33.1`, mathlib `db584cd6`** — FLT's own, so FLT is a
**checkout, not a port**. This is `[S19.thresholds]`'s rule (*"THE PORT BECOMES A CHECKOUT"*)
applied to a repo that was never in Reservoir's cohort because it did not exist. The rejected
alternatives, recorded because refusing them is the decision:

- *v4.34.0-rc2* (NS/Euler's pin) would take both repos as-committed and a newer mathlib, at the
  cost of porting 13.5M machine-generated lines across a mathlib release. "One version" is still an
  unbounded diff over 60,475 modules with no rename map.
- *Stay at v4.31 and port FLT back* preserves `deps_v3`, corpus_v2, corpus_v3, the gold oracle, the
  408-file holdout sha and both R4 arms — and is the `git bisect` archaeology across 2–3 releases
  that P10's objective already refused once, at 7.4× the module count.

**`openai/NavierStokesAndEuler` is DEFERRED, not rejected.** At 0.34× mathlib it is a rounding
error beside FLT, and it is on a different pin, so it cannot ride along. It becomes a cohort-B
candidate for a later phase — or arrives free if a future re-pin lands on v4.34.

**2 · corpus_v3 is frozen AND its pilot runs first.** P10 finishes S21d/S21e and P11 runs S22 on
the GPU before any v5 training. Two reasons: the S21c batteries work is not stranded as an orphan
stage, and the v3 pilot is the **last measurement taken on the v4.31 pin** — a comparison point
recorded before everything downstream becomes incomparable. It costs ~1.5 GPU-days and it costs
**almost no calendar**, because of the scheduling fact this phase is built around:

> **P11's pilot occupies the GPU. All of P16's acquisition, build and extraction is CPU/REPL.**
> They do not contend. This is S12's core-split coexistence, used for the purpose it was designed
> for. `epochs_per_day` was measured with a REPL pool running beside it.

## What this phase is NOT

**It is not a response to R4, and it is not a bigger corpus_v3.** Both sentences are P10's and both
still bind, harder. `AMBIENT_VERSION` goes to **3**; `corpus_id` changes; the toolchain changes;
`eval_source_pin` moves. Every figure keyed to `9831f3a0501bc66a` or `cf260241367513e2` —
R4's two completed arms, S15's oracle, every `[S17]` row — is incomparable to anything trained on
v5. Nothing downstream of this phase may be compared to anything upstream of it without a bridge
measurement that is itself a deliverable.

**It is not a claim that more data fixes the model.** The pilot pair reads against SCMD (AR 0.18125
vs 0.10750, McNemar p = 0.0347) and both arms sit below a zero-parameter ambient floor of 0.2650
(GAP-M7-007). corpus_v5 is worth building because the corpus is a durable asset under any verdict —
and because at ≥10.75× it is the first thing in this project that changes the *regime* rather than
a coefficient.

## The one thing P10 deferred that P16 must take

P10's module contract reads: *"**Must not own:** the eval environment. Verification stays at mathlib
`fabf563a` … Multi-environment verification is a scheduling problem and becomes one when a stage
asks for it, not as a side effect of the corpus growing."*

**P16 is the stage that asks for it.** An FLT target does not exist at `fabf563a` and cannot be
verified there, so `[S21].eval_source_pin` cannot hold. This is a deliberate taking of the deferred
work, not an oversight in P10 — and it is the single largest piece of new machinery in the phase.

## State

Read `reports/SCOREBOARD.md` first; this table is the phase's own summary of it and exists so the
guard that checks a phase names its own red has something to read.

| stage | tier | state |
|---|---|---|
| S40 | unit,cpu | green — 8/8 rows, evidence `6f1a748755cbbb02` |
| S41 | unit,cpu,measure | **RED** on `flt.build_peak_rss_gb` — 76.0 GB measured against a pre-registered 70.0, GAP-M1-017, minor, blocks nothing. The other eight rows pass and the build completed 60,475/60,475 with 0 errors |
| S42 | unit,cpu,measure | green — every required row from an artifact, evidence `181e2b512102a27c` |
| S43 | unit,cpu,measure | **RED**, shipped disclosed (2026-09-22, emitted from corpus_v5b — 698,736 rows, `corpus_id 51d33d31fb7f2b5e`) on two rows: `shard.ambient_version` 2 against 3 (GAP-M2-030 — the producer cannot return 3) and `shard.eval_source_pin` (GAP-M2-031 — the rule and the build disagree on every limb). `near_dup_frac` 0.345305 and `cross_library_dup_frac` 0.088686 travel report-only carrying `[S21]`'s FAIL (GAP-M2-029). Every other row passes: sufficiency 1.0, leakage 0, 0 sorry, 775 of 800 frozen eval names held out |

**The release is a SERIES, not a single freeze** (maintainer, 2026-09-20 — `doc/corpus-v5-releases.md`).
`objective.md` below still describes S43's deliverable as one `corpus_v5` shard because that is what
the phase was planned against; what is actually built is **v5a** at the frozen constants
(`128 x 384 x 80 x 64`), so a v2/v3/v5a comparison varies the data and nothing else, and **v5b** at
`8192 x 16384 x 256 x 208`, the superset every narrower corpus is a row filter over rather than a
rebuild. Nothing in the rolling release supersedes `[S43]`: the freeze block still decides
`ambient_version`, the temporal cut and the eval pin, and a release is a release only once
`scoreboard verify` can re-derive the report that names it.

## Deliverables

| stage | deliverable |
|---|---|
| **S40** | *(the build half ran 2026-09-11; the block and report are owed)* The second toolchain: `$data_root/lean/library-v4.33.1/`, a REPL built at v4.33.1, `config/hosts/node1-v5.toml`, `CorpusSource` at a non-v4.31 pin. **Lands INERT** — corpus_v2 and corpus_v3 re-derive byte-identically, `AMBIENT_V1.digest` unmoved. `reports/S40-corpus-toolchain.md` |
| **S41** | FLT acquired and BUILT, the content audit, and the **subtractive-ambient** instrument (`attribute [-simp]` / `[-instance]` per module) plus the `p2m_open` prefix handler. `AMBIENT_VERSION = 3` designed and computed at the call site. `reports/S41-corpus-flt.md` |
| **S42** | Extraction: `deps_v5` over FLT + mathlib `db584cd6`, the premise universe, the cross-source merge and its dedup. `reports/S42-corpus-extract.md` |
| **S43** | The freeze: `$data_root/shards/corpus_v5`, the moved `eval_source_pin`, `[S44]` throughput re-pin, `reports/S43-corpus-v5.md` |

**P17 (`v5pilot`, S44) is deliberately NOT yet a row in `plan/plan.md`'s table.** It is a separate
phase, as P11 is to P10 — pilot-40M on frozen corpus_v5 at verified pass@32, with **per-source**
pass@32 so mathlib and FLT stay separable after the fact, and a schedule re-pre-registered as
**token-budget-first rather than epoch-first** (caveats §10). It gets its row and its four documents
when S43 freezes, because `test_every_phase_in_the_table_has_its_four_support_documents` requires a
table row to have them and a phase with no work behind it would have four empty files.
