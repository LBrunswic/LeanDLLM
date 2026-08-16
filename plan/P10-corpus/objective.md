# P10 — corpus_v3: the pretraining corpus beyond mathlib4

**This document is authoritative.** It is the plan text S19/S20/S21 are audited against.

## What this phase is for

corpus_v2 is one library at one revision: 8,169 files under `mathlib_root/Mathlib`, mathlib
`fabf563a`, 192,836 examples, **21,240,825 tokens seen 100 times**. C2 — the claim that masked
diffusion tolerates that repetition where AR saturates — is a claim about a data-CONSTRAINED
regime, and 21.2M tokens is the constraint. More *unique* mathematics is the one lever that tests
C2 instead of assuming it.

**The property that must hold when this phase ends:** an example carries its library and its pin,
is scored against the ambient theory of the source that produced it, and is not a duplicate of a
mathlib example wearing another name — while corpus_v2 re-derives byte-identically from the same
code.

## Two things this phase is NOT

**It is not a response to R4.** The pilot pair reads against SCMD (AR 0.18125 vs 0.10750, McNemar
p = 0.0347) and both arms sit below a zero-parameter ambient floor (0.2650, GAP-M7-007). A larger
corpus does not address a model that loses to `by aesop`. This phase is worth running because the
corpus is a durable asset under any verdict.

**It is not a bigger corpus_v2.** Admitting new premise sources changes `A`, which bumps
`AMBIENT_VERSION`, which changes `corpus_id`. Every figure keyed to `9831f3a0501bc66a` — R4's two
completed arms included — is incomparable to anything trained on v3. `[S21].ambient_version = 2`
records that as a gate rather than a paragraph.

## The decision that shapes the whole phase: the port is a checkout

There is no Lean 4 → Lean 4 porting tool. mathlib's only mechanism is `@[deprecated] alias` under a
hard *"deprecated declarations can be deleted after 6 months"* policy, with no machine-readable
rename map — `fix_deprecations.py` reconstructs one from compiler warning TEXT at each build — and a
hard break has no tooling at all beyond `git bisect` on a mathlib clone. Maintaining a ported set
was priced by the sibling project at ~30M tokens up front plus 50–100M/yr.

**We need none of it, for two independent reasons.**

1. **Extraction only reads.** `ReplSession.run_file` hands the REPL an absolute source path, the
   file supplies its own imports, and `LEAN_PATH` comes from `lake env printenv` in whatever
   workspace a source names. The one-mathlib-per-workspace rule binds a project that *proves on
   top of* its dependencies; it does not bind this one.
2. **Reservoir already ran the experiment.** Its index is mirrored at
   `github.com/leanprover/reservoir-index` and each `builds.json` names a `(toolchain, revision)`
   pair that BUILT. At our pin, 249 of 796 packages have such a revision and 196 built as
   committed. A package on v4.33 today may have a v4.31 revision — you check that one out.

## Module contract

**Owns:** the `CorpusSource` list on `LeanConfig`; per-source enumeration, name tables and premise
prefixes; the cross-source merge and its dedup; `corpus_v3`'s shard and manifest.

**Must not own:** the eval environment. **Verification stays at mathlib `fabf563a`**
(`[S21].eval_source_pin`) so S15's oracle, the R4 gate and every `[S17]` row keep the environment
they were measured in. Multi-environment verification is a scheduling problem and becomes one when
a stage asks for it, not as a side effect of the corpus growing.

## Deliverables

| stage | deliverable |
|---|---|
| **S19** | `tools/corpus/reservoir_cohort.py`, `tools/corpus/source_audit.py`, `config/sources/v4.31-{cohort,audit}.json`, `reports/S19-corpus-sources.md` |
| **S20** | `CorpusSource`, per-source `A`, `corpus_id` v2 encoding, per-source splits, the `lake-manifest.json` package reader — **landed inert**, `reports/S20-corpus-plumbing.md` |
| **S21** | `$data_root/shards/corpus_v3`, `AMBIENT_VERSION = 2`, `reports/S21-corpus-v3.md` |

## S21's sub-stages, and the entry criteria for the freeze

**Added 2026-08-11. Until then this table did not exist and the sub-stage scope lived only in
`plan/plan.md`'s status cell — which is why the phase could drift toward a corpus that is not
bigger without any document noticing.** The work that produces the size was not in the document
that defines the phase.

| | sub-stage | state |
|---|---|---|
| **S21a/b** | the source list reaches Lean; `source_admit.py`; the negative controls | DONE |
| **S21c** | batteries end to end — the two-source pilot, the boundary controlled by experiment | built, **figures uncommitted** (no report, no board row) |
| **S21d** | the linglib pre-flight, then `acquire.py` + the 77-source sweep, **backlog widened by the 2026-08-11 web-discovery pre-step** (`caveats.md` §19: 5,985 candidates beyond Reservoir, audited by the same rubric; `config/sources/web-2026-08-11-*.json`) | next |
| **S21e** | the freeze: bank render, cross-source dedup, the `Lt`/`Ly` re-pin, `[S16]`/`[S18]`/`[S22]` throughput re-pin, the S21 report | after S21d |

### The entry criteria, in escalation order

`[S21.thresholds].yield_refuse_below = 1.25` refuses the freeze below 1.25 × corpus_v2's 192,836
(= 241,045 examples). **This is the order the escalation follows**, ranked by examples per unit of
work — the first two are not optional, they are the reason the number is expected to clear at all.

| # | step | worth | state |
|---|---|---|---|
| 1 | **Bank-render the missing Batteries types**, GAP-M2-015 / GAP-M2-001's join, **inside the sweep pass and not after it** | +~2,000 now, and it unblocks every later source | the tool exists (`hypo-bank`); both `module_path` call-site bugs are fixed |
| 2 | **The linglib pre-flight** (`caveats.md` §25, written as §18) | de-risks 25.4% of the whole gain | new, one source, ~30 min |
| 3 | **The 77-source sweep** | +79k–104k | `acquire.py` not written |
| 4 | **`Lt` 128 → 192** | **≤ 1,662** — the count of blocks dropped for an over-length target, the largest single drop counter in corpus_v2's 4,093. **How many fit at 192 is UNMEASURED**: `corpus_shape.json` carries an `ly_ladder` and no `lt_ladder` | needs an `--lt-ladder` pass before it is a number; then rides the freeze, since `corpus_id` moves anyway |
| 5 | **The S3 resolver scope fix** (GAP-M2-010) | +1,095 position-impossible blocks | diagnosed, not built |
| 6 | **The dump-less fallback** (GAP-M1-008) | +122 known; **unbounded if a second source is under the CoreM floor** | conditional on S21d's per-source `ok` counts |
| 7 | **Cohort B** — con-nf + equational_theories, 11,459 proved theorems excluded by PIN and not by content | +7k–11k | last resort: two more pins, two more ambient tables, no design exists — first SIZED (floor) by the web sweep's `other_pin` admitted pool, `caveats.md` §19 |

### Two things that must not enter a headcount column

**GAP-RUNS-009 is a validity fix, not a size fix, and it is deliberately absent from that table.**
It *repairs* 13,926 rows — 7.22% of the corpus — from `BASE = ∅` to a real `BASE`, and **adds
approximately zero examples**: the blocks are already inside the 196,929 parsed and already emitted.
Putting it in a size projection is the single easiest way to overstate corpus_v3. Its value is that
the zero-gold stratum currently scores 11.7× the has-gold one at eval, which is a validity problem.

**And `Ly` is a yield knob pointing the WRONG way.** Cutting it 384 → 256 to reclaim decoder compute
would **drop ~1,428 examples** — `ly_ladder` at `ly = 256` is `n_truncated = 1428`, and
`scmd/data/build.py:280` reads `stats.n_over_ly += 1; continue`, so an over-`Ly` proof is dropped and
not truncated. It is a compute-against-examples trade that runs against the yield rule, not a free
rider on the `corpus_id` move, and it must be argued as one. `ly = 320` costs 510 examples for ~17%
of decoder compute if the `epochs_per_day` band is what is under pressure.

**`Lp` is not a yield knob.** An over-`Lp` premise is TRUNCATED, not dropped
(`scmd/data/build.py:318` — *"dropping the example would throw away the theorem for a premise it may
not even need in full"*), so raising it admits **zero** additional blocks; it is a fidelity knob
whose 2.84% of slot-writes are truncated today. `Lp = 96` also does not fit the card — pilot peak is
21.946 GB of 24. The geometry terms that move the example count are `Lt` and `Ly`.

### The projections the ladder was set against

corpus_v2 = 192,836 examples. Non-mathlib admitted = 127,798 usable proof declarations
(`theorem + lemma − sorry`; `def`/`instance` are already outside the denominator).

| basis | ex/decl | new | corpus_v3 | ×v2 |
|---|---:|---:|---:|---:|
| batteries realised, every defect still present | 0.6236 [m] | +79,695 | 272,531 | ×1.41 |
| repaired (steps 1 + 6) | ~0.814 [est] | +104,000 | ~296,800 | ×1.54 |
| mathlib theorem-only ceiling | 0.9651 [d] | +123,340 | 316,176 | ×1.64 |

**Use 0.9651 as mathlib's yield anchor, never the naive 1.0403** — the naive ratio counts
GAP-RUNS-009's 13,926 zero-gold instance rows as yield, so every projection built on it overstates
v3. And **no projection here subtracts cross-source dedup**, which nobody has estimated; the frozen
shard's own `shard.n_examples` is what the ladder reads, after dedup.
