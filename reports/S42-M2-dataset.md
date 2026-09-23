# S42 · M2 (dataset) — corpus_v5 extraction — deps_v5, the premise universe, and the cross-revision merge

**Status: green** · evidence_id `181e2b512102a27c` · git `cbcd3d52879d` (parent of the commit carrying this report)

Plan item: corpus_v5 extraction — deps_v5, the premise universe, and the cross-revision merge

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 3631 | 0 | 5 | 0 | 110.3 |
| cpu | 254 | 0 | 0 | 0 | 41.6 |
| measure | 32 | 0 | 0 | 0 | 39.5 |
| **total** | **3917** | **0** | 5 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.13.14 · Linux-7.0.0-31-generic-x86_64-with-glibc2.43
- pytest -q · 215.4s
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
| `extract.resolver_vs_imports_agree_frac` | 0.998483 | >= 0.844 | frac | tools/measure/v5_resolver_control.py over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] | pass |
| `extract.resolver_vs_flt_imports_subset_frac` | 0.999952 | >= 0.844 | frac | tools/measure/v5_resolver_control.py over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] | pass |
| `extract.resolver_vs_imports_n` | 9887 | report-only | count | tools/measure/v5_resolver_control.py over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] | pass |
| `extract.resolver_vs_flt_imports_n` | 20865 | report-only | count | tools/measure/v5_resolver_control.py over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] | pass |
| `extract.resolver_dep_in_closure_frac` | 0.99996 | report-only | frac | tools/measure/v5_resolver_control.py over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] | pass |
| `extract.resolver_unresolved_dep_names` | 0 | report-only | count | tools/measure/v5_resolver_control.py over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] | pass |
| `extract.resolver_targets_scored` | 29304 | report-only | count | tools/measure/v5_resolver_control.py over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] | pass |
| `extract.resolver_targets_import_mathlib_root` | 19335 | report-only | count | tools/measure/v5_resolver_control.py over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] | pass |
| `extract.resolver_targets_import_any_mathlib_module` | 22391 | report-only | count | tools/measure/v5_resolver_control.py over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] | pass |
| `extract.cross_revision_dup_frac` | 0.951066 | report-only (first sight; `cross_revision_dup_frac_report_only = true`) | frac | tools/measure/v5_cross_revision.py fabf563a->db584cd6 [m] | pass |
| `extract.cross_revision_distribution` | {'gone': 2075, 'identical': 233911, 'n_new_rev': 245946, 'n_old_rev': 241162, 'new': 6670, 'renamed': 189, 'restated': 5176} | report-only | count | tools/measure/v5_cross_revision.py fabf563a->db584cd6 [m] | pass |
| `extract.sufficiency` | 1.0 | 1.0 | exact | the shard build's measurements (/data/scmd/shards/corpus_v5_probe/measurements.json) [m] node1-v5 | pass |
| `extract.leakage` | 0 | <= 0 | count | the shard build's measurements (/data/scmd/shards/corpus_v5_probe/measurements.json) [m] node1-v5 | pass |
| `extract.near_dup` | 0.237869 | report-only (first sight on a two-revision population; v2/v3's 0.002648 / 0.002657 are provenance, not a bound) | frac | the shard build's measurements (/data/scmd/shards/corpus_v5_probe/measurements.json) [m] node1-v5 | pass |
| `extract.k64_coverage` | 0.997285 | >= 0.996 | frac | summarise_deps over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] node1-v5 | pass |
| `extract.k_coverage_at_arm_k` | {'coverage': 0.997285, 'k': 64} | >= 0.996 at the arm's K | frac | summarise_deps over /data/scmd/corpus/v5_p2m_gcp/canon_v8/deps.jsonl [m] node1-v5 | pass |

## Do not proceed if

> Either control form — `resolver_vs_imports_agree_frac` (strong) or
> `resolver_vs_flt_imports_subset_frac` (FLT-internal) — is materially below S3's 84.4%
> elaborator-confirmation rate without a named mechanism: FLT's imports are a machine-checked ground
> truth, and a resolver that disagrees with them at scale is reporting a defect in itself, so the
> report must say which. Or only ONE of the two forms was measured, which is the shape of averaging
> a real control away. Or `sufficiency` is below 1.0, or `leakage` is above 0, on any split.

## Tier budget violations

- unit: 110.5s > 90s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
