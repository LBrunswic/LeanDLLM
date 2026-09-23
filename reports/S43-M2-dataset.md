# S43 · M2 (dataset) — the corpus_v5 freeze — and the two specifications it must not default

**Status: RED** · evidence_id `2d9874a3b2d4eb89` · git `33cdfda7ecfc` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: the corpus_v5 freeze — and the two specifications it must not default

## Why not green

- measurement shard.ambient_version failed: 2 vs == 3 (decision open-2026-09-12; the producer returns 1|2 and cannot return 3) (tol exact)
- measurement shard.eval_source_pin failed: {'pins': {'flt_definitions': 'aa2d8b34692b16c70f699536de0d8e75b9a3e9ef', 'flt_p2m': 'aa2d8b34692b16c70f699536de0d8e75b9a3e9ef', 'flt_theorems': 'aa2d8b34692b16c70f699536de0d8e75b9a3e9ef', 'mathlib': 'db584cd6d46c92f209a44c0f1c829460d327499d'}, 'rule': 'per_source'} vs {'disagrees': {'flt_definitions': {'pinned': 'aa2d8b34', 'rule_wants': 'db584cd6'}, 'flt_p2m': {'pinned': 'aa2d8b34', 'rule_wants': 'db584cd6'}, 'flt_theorems': {'pinned': 'aa2d8b34', 'rule_wants': 'db584cd6'}, 'mathlib': {'pinned': 'db584cd6', 'rule_wants': 'fabf563a'}}, 'target': "rule 'per_source', mathlib fabf563a, every other source db584cd6, every source pinned"} (tol spec)

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 3718 | 0 | 5 | 0 | 96.2 |
| cpu | 253 | 0 | 0 | 0 | 39.3 |
| measure | 32 | 0 | 0 | 0 | 39.1 |
| **total** | **4003** | **0** | 5 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.13.14 · Linux-7.0.0-31-generic-x86_64-with-glibc2.43
- pytest -q · 198.1s
- cpu: 14 fixture(s) hashed
- measure: 5 $data_root artifact(s) hashed on node1

### Known gaps (xfail-strict)

- `tests/unit/test_data_splits.py::test_a_duplicate_names_twin_in_a_held_out_file_must_not_train` → GAP-M2-013
- `tests/unit/test_lean_corpus.py::test_a_record_whose_stmt_source_does_not_match_the_local_bytes_is_refused` → GAP-M1-005
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_diffusion_models_own_argmax_is_content` → GAP-M3-005
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_ar_models_own_argmax_is_content` → GAP-M3-005
- `tests/unit/test_train_optional_schema.py::test_the_finished_arms_hash_exactly_as_their_pre_registration_records` → GAP-RUNS-020

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- gpu/tier-not-selected: 11
- gpu24/tier-not-selected: 6
- lean/tier-not-selected: 133

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `shard.n_examples` | 698736 | report-only ([S43] pins no size, deliberately) | count | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.corpus_id` | 51d33d31fb7f2b5e | report-only (an identity, not a target) | sha16 | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.ambient_version` | 2 | == 3 (decision open-2026-09-12; the producer returns 1|2 and cannot return 3) | exact | ambient_version_of(premise_prefixes) at the call site [m] node1-v5 | fail |
| `shard.source_count` | 4 | n_sources + |exclusions| == the declared count | == | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.temporal_cut` | {'band': [0.03, 0.12], 'held_files': 372, 'n_files': 66717, 'per_source': {'flt_definitions': 'unavailable', 'flt_p2m': 'unavailable', 'flt_theorems': 'unavailable', 'mathlib': 'cut'}, 'rule': 'per_source'} | rule 'per_source', each source's held fraction in [0.03, 0.12] or declared unavailable | spec | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.eval_source_pin` | {'pins': {'flt_definitions': 'aa2d8b34692b16c70f699536de0d8e75b9a3e9ef', 'flt_p2m': 'aa2d8b34692b16c70f699536de0d8e75b9a3e9ef', 'flt_theorems': 'aa2d8b34692b16c70f699536de0d8e75b9a3e9ef', 'mathlib': 'db584cd6d46c92f209a44c0f1c829460d327499d'}, 'rule': 'per_source'} | {'disagrees': {'flt_definitions': {'pinned': 'aa2d8b34', 'rule_wants': 'db584cd6'}, 'flt_p2m': {'pinned': 'aa2d8b34', 'rule_wants': 'db584cd6'}, 'flt_theorems': {'pinned': 'aa2d8b34', 'rule_wants': 'db584cd6'}, 'mathlib': {'pinned': 'db584cd6', 'rule_wants': 'fabf563a'}}, 'target': "rule 'per_source', mathlib fabf563a, every other source db584cd6, every source pinned"} | spec | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | fail |
| `shard.sufficiency_frac` | 1.0 | report-only here; [S21] judged it pass against 1.0 | >= | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.leakage_count` | 0 | report-only here; [S21] judged it pass against 0 | <= | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.novel_premise_violations` | 0 | report-only here; [S21] judged it pass against 0 | == 0 | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.emitted_sorry_count` | 0 | report-only here; [S21] judged it pass against 0 | <= | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.near_dup_frac` | 0.345305 | report-only here; [S21] judged it fail against 0.005 | <= | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.cross_library_dup_frac` | 0.088686 | report-only here; [S21] judged it fail against 0.005 | <= | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.cross_library_dup_count` | 46483 | report-only here; [S21] judged it pass against — | report-only | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.yield_vs_v2` | 3.623473 | report-only here; [S21] judged it pass against 1.25 | >= | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.forced_holdout` | {'moved_per_split': {'file': 732, 'novel_premises': 0, 'temporal': 0}, 'n_absent': 25, 'n_present': 775, 'n_requested': 800} | report-only here; [S21] judged it pass against every present frozen eval name test-side in every split | exact | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.holdout_file_count` | 35444 | report-only here; [S21] judged it pass against — | report-only | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.zero_gold_frac` | 0.179052 | report-only here; [S21] judged it pass against — | report-only | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |
| `shard.unpointed_gold_frac` | 0.07771 | report-only here; [S21] judged it pass against — | report-only | the shard build's measurements (/data/scmd/shards/corpus_v5b/measurements.json) [m] node1-v5 | pass |

## Open gaps

- **GAP-M2-029** (major) blocks [] — THE FREEZE'S TWO DUPLICATION ROWS FAIL AND NEITHER HAS A RULE. Built under `[S21]` (a four-source corpus derives that block, and `--stage` accepts nothing else), corpus_v5a read `shard.near_dup_frac` 0.269114 against `near_dup_frac_max = 0.005` and `shard.cross_library_dup_frac` 0.02603 against `cross_library_dup_frac_max = 0.005`; corpus_v5b, the shard this report is emitted from, reads 0.345305 and 0.088686 — the same two failures, larger, because the wide geometry keeps the long FLT rows the narrow one dropped. Both are carried into `[S43]`'s report as REPORT-ONLY companions with `[S21]`'s verdict in their target string, because a freeze that omitted them would hide its own failing measurements and a freeze that inherited their verdicts would be RED on rows `[S43]` never pre-registered.
- **GAP-M2-030** (major) blocks [] — `shard.ambient_version` READS 2 AGAINST A PRE-REGISTERED 3, BECAUSE ITS NAMED PRODUCER CANNOT RETURN 3. `[S43.thresholds]` sets `ambient_version = 3` marked PROVISIONAL beside `ambient_version_required_decision = "open-2026-09-12"`, and the stop clause requires the value be 'computed at the call site' rather than obtained by editing the AMBIENT_V1 constant. The call site is `ambient_version_of(cfg.lean.premise_prefixes)`, whose whole body returns 1 for the corpus_v1/v2 boundary and 2 for any widening. corpus_v5's boundary is widened, so it computes 2 and the row FAILS. This is the open decision arriving as a measurement, not a defect in the emitter.
- **GAP-M2-031** (major) blocks [] — `[S43]`'s EVAL-PIN SPECIFICATION AND THE BUILD'S ROW DESCRIBE DIFFERENT THINGS, AND THE ROW FAILS THE RULE AS WRITTEN. The gate names two literal revisions — `eval_source_pin_mathlib = fabf563a` ('so every prior mathlib figure stays comparable') and `eval_source_pin_flt = db584cd6` ('FLT targets verify at v4.33.1'). The build emits each source's OWN `rev`: mathlib `db584cd6`, and all three FLT sources `aa2d8b34`. So under the rule as pre-registered every limb disagrees, and the row is emitted FAIL naming which.

## Do not proceed if

> `frozen_eval_population_leak_max` is exceeded — v5's splits put any member of the frozen eval
> populations train-side in all three splits. Or `hard_negative_coverage` is below its floor. Or
> `temporal_cut_rule` or `eval_source_pin` is absent from the freeze commit, or either was chosen
> after its measurement rather than by the rule written here. Or `ambient_version` is not 3, or it
> was obtained by editing the AMBIENT_V1 constant rather than computed at the call site — the
> constant's digest `ambient_v1_digest` is frozen by test and baked into S15's oracle and both R4
> arms. Or the `[S44]` throughput re-pin is not in this same commit: `epochs_per_day` moving in a
> later commit than the corpus it describes is WR-53 and WR-66's shape, twice observed.

## Tier budget violations

- unit: 96.4s > 90s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
