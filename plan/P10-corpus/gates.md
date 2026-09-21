# P10 gates — digest only

**`config/gates.toml` is authoritative for every threshold below.** These are snapshots; if one
disagrees, the file wins and this document is stale.

All three blocks were committed **before any P10 code existed** — the WR-11/WR-37 discipline, and
the half that cannot be repaired afterwards.

## `[S19]` — sources

Tiers `unit, cpu`. No Lean, no GPU: JSON parsing plus a lexical scan of checkouts.

| row | value | kind |
|---|---|---|
| `toolchain_prefix` | `leanprover/lean4:v4.31` | selection |
| `admitted_as_committed_frac` | 1.0 | provenance |
| `source_sorry_frac_max` | 0.20 | **cost bar, not a measurement** |
| `source_proof_decls_min` | 100 | **cost bar, not a measurement** |
| `source_file_bytes_max` | 262144 | from mathlib's own max, 75,441 B |
| `cohort_re_derives` · `audited_ge_admitted` · `rejected_count_min` | true · true · 1 | instrument |

**What a firing means: STOP and fix the instrument, not the ecosystem.** `rejected_count_min` in
particular gates the RUBRIC — a pass there with zero rejections means the field was not populated,
which is the `EvalHarness._draw` failure shape (a guard that SKIPS reads exactly like one that
succeeded).

Both cost bars say in their own comments that they are cost judgements with no measurement of the
ecosystem's distribution behind them. Moving either is a cost argument in a commit message, not a
re-fit after seeing the answer.

## `[S20]` — plumbing

Tiers `unit, cpu, measure`.

| row | value | why |
|---|---|---|
| `legacy_corpus_v1_id` | `6776fcb5c8fd4521` | EXACT equality — a hash has no tolerance |
| `legacy_corpus_v2_id` | `9831f3a0501bc66a` | ditto |
| `holdout_file_count` | 408 | can only move if the enumeration did |
| `v2_reverify_exit` | 0 | **the inert-refactor row** |
| `premise_prefix_is_a_set` | true | no scalar survives beside the set |

**What a firing means: STOP.** A refactor that moves either corpus id has silently invalidated
every report in `reports/` and every figure keyed to them, R4's two completed arms included. The
discipline is S9's: land inert, measure that nothing moved, then turn it on.

## `[S21]` — the freeze

Tiers `unit, cpu, lean, measure`.

| row | value | provenance |
|---|---|---|
| `sufficiency_frac` | 1.0 | inherited verbatim from `[S6]`/`[S8b]` |
| `leakage_count_max` | 0 | ditto |
| `near_dup_frac_max` | 0.005 | ditto |
| `emitted_sorry_count_max` | 0 | **correctness**, unlike S19's cost bar |
| `cross_library_dup_frac_max` | 0.005 | **MOVED 2026-08-18** from `cross_library_dup_count_max = 0` |
| `dup_resolution` | `mathlib_wins` | mathlib is the gated pin |
| `ambient_version` | 2 | the task changed |
| `eval_source_pin` | `fabf563a…` | eval does not move |
| `source_accounting` | `true` | landed 2026-08-15 (`ee6226d`) |

**The cross-library bound moved from a COUNT of 0 to a FRACTION of 0.005 on 2026-08-18**, decided by
the maintainer before any corpus_v3 example count existed — the only window in which it is a
decision rather than a fit. `[S21.thresholds]` carries the four-point argument in full; in short:
the NAME half reads 0 *by construction* because `mathlib_wins` deletes the loser's block before it
can be emitted (measured on the v3 records: 87 names over more than one source, 89 blocks dropped),
so the zero only ever bound the STATEMENT half — for which **no drop path exists in any module**,
making it a gate the build could not satisfy even in principle. The train/test leakage the row was
written for is separately and directly gated by `near_dup_frac_max = 0.005` **across splits**; what
remains here is within-corpus redundancy, which at 79 independently maintained libraries is
substantially a property of the ecosystem. 0.005 is `near_dup_frac_max`, taken rather than chosen,
and the unit changed with the form: `n_dup_decls / n_names`, declarations over declarations, because
pairs over rows is not a fraction of anything. `shard.cross_library_dup_count` stays in
`required_measurements`, report-only, so a fraction cannot hide a large absolute number.

**Neither form is "no two examples share a name."** mathlib's own `decls.txt` carries **9 duplicate
names** over corpus_v2's 192,836 rows — each split's `n_train` is exactly 9 below its row count — so
gating that would fail on mathlib alone.

**GAP-M2-023 was decided the same day, also blind: options (a) AND (c).** Extraction is restricted to
modules that have an `.olean` (`n_unbuilt_module`, measured cost 1,189 blocks of 277,708 = 0.43%),
and the residue that repair cannot reach ships as `shard.own_name_coverage_min`, report-only. A
consequence the identity will name rather than hide: **`game` emits zero under (a)** — 189 oleans,
but none of the 18 modules carrying its 53 proof blocks is among them — so it must be excluded with
a reason from the fixed vocabulary or built, never accommodated by widening the vocabulary.

**Nothing pins `shard.n_examples` or `epochs_per_day`, deliberately.** corpus_v3's size is the
OUTCOME of the rubric, not an input to it; a target row would invite choosing the corpus to fit the
number. The throughput coupling is real and belongs to whoever re-pins `[S16]`/`[S18]` in the commit
that freezes v3 — a bigger corpus LOWERS `epochs_per_day` against a ±10–15% band, the same coupling
GAP-RUNS-004 made visible in the other direction.

**What IS pinned is the RESPONSE to the size — `yield_ladder = [1.25, 1.50]` and
`yield_refuse_below = 1.25`** (pre-registration row 22: written 2026-08-11 as row 17 in the laptop's
working tree, committed 2026-08-16 at the reconciliation, still before any v3 shard exists — WR-111). The sentence above still holds exactly as
written: no bound on `shard.n_examples` was added, and none is intended. The ladder is `[S8b]`'s
`lp_ladder` shape — a rule committed while the outcome is unknown, so the measurement selects a rung
rather than a rung being chosen to fit the measurement. Below 1.25 × corpus_v2's 192,836 the freeze
is REFUSED and the escalation runs in the order `objective.md`'s sub-stage table names; between the
rungs it freezes with the shortfall stated; above 1.50 it freezes clean.

It exists because the two-source pilot landed **564 examples smaller than corpus_v2** (GAP-M2-018) and no gate in
this file would have noticed v3 landing flat — while the phase's entire premise, and P11's, is that
the corpus gets materially bigger. **A row count is a property of the artifact, not a model score,
so measuring it against v2 is not the cross-`ambient_version` comparison `[S21].ambient_version`
forbids** — that rule is about pass@1 and loss, and the two do not touch.

**And nothing pins `shard.source_count` either — which is NOT the same decision, and is PROPOSED to
change.** Both it and `shard.examples_per_source` are in `[S21].required_measurements`;
`[S21.thresholds]` bounds neither; `tools/scoreboard.py` checks key PRESENCE, and the RED path needs
`verdict == "fail"`, which the producer never emits for this row. So a corpus built from 48 of the 79
frozen sources is exactly as green as one built from all 79 (WORK_REVIEW WR-103).
`plan/P10-corpus/AMENDMENT-2026-08-15.md` item 1 proposed the rows below. **They LANDED on
2026-08-15, approved by the maintainer before the v3 shard existed; the paragraph above describes
what they closed, in the past tense.** This table said "NOT in `config/gates.toml`" for two days
after they were committed:

| row | value | provenance |
|---|---|---|
| `source_accounting = true` | `shard.source_count + |exclusions| == <configured count>` | `config/gates.toml:3190`; producer `scmd/data/cli.py:2404-2425`; approved 2026-08-15, AMENDMENT item 1 |
| `sources.excluded_count` | report-only, target `—` | `[S19]`'s `sources.excluded_generated_bytes` doctrine; emitted at `scmd/data/cli.py:2438-2443` |

**What the identity demands today (2026-08-17): 67 of the 79 configured sources must each emit at
least one example.** `config/sources/v3-exclusions.json` carries 12 entries — `manual` and `tutorial`
(`not_a_proof_corpus`, 2026-08-15), and nine added 2026-08-17: `flttest`, `vcviowidgets`, `utils`,
`dashboard`, `ssg`, `latticecryptotest`, `vcviotest`, `ffi`, `lmltutorial` (`no_declarations`, each
measured to hold zero theorem/lemma heads by two independent instruments) plus `leanbridge`
(`unbuildable_library`, 2,216 `.lean` against 2 oleans). **The identity cannot be closed before the
build**: it counts sources that emit a row, and a source with few parsed pairs may still emit zero
after `build.py`'s nine drop counters, so expect the first build to name a few more.

The distinction from `shard.n_examples` is the whole argument: that row would bound the corpus's
SIZE, and this one bounds nothing. Every source is either in the corpus or named in
`config/sources/v3-exclusions.json` with a reason from a fixed vocabulary, and **both branches are
green** — a corpus may legitimately shrink. What it forbids is a source vanishing *silently*, which
is the failure `selfcheck`'s one `Path(...).is_dir()` cannot see. The shape is `[S8b]`'s `lp_ladder`
(the rule pre-registered, the value not); the species is `[S19.thresholds].audited_ge_admitted`, a
relational gate between two counts of one population that this phase's own gate block already uses.
