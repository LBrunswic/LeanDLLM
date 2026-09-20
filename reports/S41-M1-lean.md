# S41 · M1 (lean) — FLT built, audited, and its subtractive ambient measured

**Status: RED** · evidence_id `23ffadf95cd77476` · git `2802c6318176` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: FLT built, audited, and its subtractive ambient measured

## Why not green

- measurement flt.build_peak_rss_gb failed: {'peak_free_used_gb': 76.0, 'per_phase': {'definitions': 41.0, 'theorems_and_p2m': 76.0}} vs <= 70.0 (free_used) (tol GB)

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 3631 | 0 | 5 | 0 | 145.5 |
| cpu | 254 | 0 | 0 | 0 | 46.9 |
| measure | 32 | 0 | 0 | 0 | 42.4 |
| **total** | **3917** | **0** | 5 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.13.14 · Linux-7.0.0-31-generic-x86_64-with-glibc2.43
- pytest -q · 260.9s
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
| `flt.modules_built` | 60475 | >= 60475 | count | tools/measure/v5_flt_audit.py [m] node1 — partition {'FinalCheck': 1, 'Definitions': 1450, 'P2M': 29513, 'Theorems': 29511} | pass |
| `flt.build_wall_s` | {'mathlib': 1847, 'subset_definitions': 1691, 'theorems_and_p2m': 47574, 'total': 51112} | subset + full, both present | seconds | tools/measure/v5_flt_audit.py [m] node1 — Theorems IS the P2M build (6ac0e8c); the subset row is the §5 entry criterion | pass |
| `flt.build_peak_rss_gb` | {'peak_free_used_gb': 76.0, 'per_phase': {'definitions': 41.0, 'theorems_and_p2m': 76.0}} | <= 70.0 (free_used) | GB | tools/measure/v5_flt_audit.py [m] node1 — the machine's `free` used; a sum-of-RSS figure is refused, not converted | fail |
| `flt.sol_targets` | 29511 | 29511 | exact | tools/measure/v5_flt_audit.py [m] node1 | pass |
| `flt.subtractive_modules` | {'Definitions': {'frac': 0.0, 'modules': 0, 'of': 1450}, 'P2M/Sol': {'frac': 0.4843, 'modules': 14293, 'of': 29511}, 'Theorems': {'frac': 0.5452, 'modules': 16090, 'of': 29511}} | report-only (lexical `attribute [-`) | count | tools/measure/v5_flt_audit.py [m] node1 | pass |
| `flt.p2m_prefix_parse_frac` | {'flt_definitions': {'admitted': 1450, 'frac': 1.0, 'ok': 1450}, 'flt_p2m': {'admitted': 29306, 'frac': 1.0, 'ok': 29306}, 'flt_theorems': {'admitted': 29511, 'frac': 1.0, 'ok': 29511}} | >= 0.95 PER lean_lib | frac | tools/measure/v5_flt_audit.py [m] node1 — admitted = under the extraction's byte cap; ok = an `ok` record | pass |
| `flt.local_lemma_count` | 650612 | 650612 | exact | tools/measure/v5_flt_audit.py [m] node1 — .ilean census {'P2M': {'modules': 29513, 'unreadable': 0, 'decls': 680123, 'mean': 23.04, 'median': 7, 'max': 1573}, 'Theorems': {'modules': 29511, 'unreadable': 0, 'decls': 29558, 'mean': 1.0, 'median': 1, 'max': 2}, 'Definitions': {'modules': 1450, 'unreadable': 0, 'decls': 30033, 'mean': 20.71, 'median': 12.0, 'max': 305}} | pass |
| `flt.emitted_sorry_count` | 0 | <= 0 | count | tools/measure/v5_flt_audit.py [m] node1 — `classify_sorry` (the build's atom|literal union) over FLT's extracted proofs; per library {'mathlib': {'bearing': 18, 'atom': 5, 'literal_only': 13}}; the verifier's sorryAx check is the elaborated form | pass |
| `flt.local_helpers_admitted_frac` | 0.778111 | [0.6, 0.95] | frac | tools/measure/v5_flt_audit.py [m] node1 — 374708 non-empty / (453160 helper rows + 28401 degenerate-dropped); rule nonempty_deps_and_not_degenerate | pass |

## Open gaps

- **GAP-M1-017** (minor) blocks [] — THE FULL FLT BUILD PEAKED AT 76 GB OF `free` USED AGAINST `[S41.thresholds].build_peak_mem_gb_max = 70.0`, so `flt.build_peak_rss_gb` (short key build_peak_rss_gb) FAILS. The bound was written on 2026-09-11 when the two subset phases (mathlib from source, `Definitions`) had each measured 41 GB; the Theorems-and-P2M pass — 29,511 + 29,513 modules on `nproc = 32` with no jobs cap, because Lake 5 has no `-j` — recorded `peak_mem_used_gb = 76` in its own `theorems.json` (`$data_root/lean/flt-stage-b/`). The instrument is the one the block names (`free_used`, never a sum of RSS). The build itself completed: 60,475/60,475 modules, 0 errors, 47,574 s.

## Do not proceed if

> `p2m_prefix_parse_frac` is high GLOBALLY while any single `lean_lib` target is at zero — the S21c
> batteries failure exactly, where all 175 dumps failed inside a green summary, which is why this
> row is per-source and not a mean. Or the §5 subset build was not run, i.e. `build_wall_s` carries
> only a full-build value with no subset value beside it, which means the phase entered a multi-day
> pass by estimate. Or `emitted_sorry_count` is above `emitted_sorry_count_max`. Or the premise
> universe was decided by counting rather than by `local_helpers_rule` below.

## Tier budget violations

- unit: 145.7s > 90s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
