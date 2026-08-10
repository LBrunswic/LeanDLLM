# S20 · M2 (dataset) — Multi-library plumbing: a source LIST where there was a scalar, landed inert

**Status: green** · evidence_id `0e1b328e26e84589` · git `8036ef336411` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: Multi-library plumbing: a source LIST where there was a scalar, landed inert

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 2468 | 0 | 5 | 0 | 73.8 |
| cpu | 200 | 0 | 0 | 0 | 36.5 |
| measure | 25 | 0 | 0 | 0 | 12.0 |
| **total** | **2693** | **0** | 5 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.13.14 · Linux-7.0.0-29-generic-x86_64-with-glibc2.43
- pytest -q · 144.1s
- cpu: 14 fixture(s) hashed
- measure: 5 $data_root artifact(s) hashed on node1

### Known gaps (xfail-strict)

- `tests/unit/test_data_splits.py::test_a_duplicate_names_twin_in_a_held_out_file_must_not_train` → GAP-M2-013
- `tests/unit/test_lean_corpus.py::test_a_record_whose_stmt_source_does_not_match_the_local_bytes_is_refused` → GAP-M1-005
- `tests/unit/test_lean_verify.py::test_a_where_clause_field_head_is_not_a_term_reference` → GAP-M1-006
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_diffusion_models_own_argmax_is_content` → GAP-M3-005
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_ar_models_own_argmax_is_content` → GAP-M3-005

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- gpu/tier-not-selected: 11
- gpu24/tier-not-selected: 6
- lean/tier-not-selected: 127

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `sources.configured_count` | 1 | 1 | >= | `[[lean.sources]]` entries resolved for host `node1`: mathlib@fabf563a7. ONE is the inert state and not a missing feature: neither host TOML carries the array, so `_parse_sources` synthesises the mathlib source from the `mathlib_root` / `mathlib_rev` scalars — the path that keeps every existing config working unchanged | pass |
| `sources.premise_prefix_count` | 1 | 1 | >= | distinct premise-module prefixes over all sources: ['Mathlib.']. This is the corpus_v3 hazard's own counter — an undeclared library's declarations become part of the ambient theory `A`, free and never occupying one of K=64 BASE slots, with no error and no log line. It is a union over sources, order-preserving, and `AMBIENT_V1` keeps its digest 0d7206a64be4000c because the wire format stayed singular and comma-joined while the type became a tuple | pass |
| `corpus.legacy_ids_stable` | True | True | == | corpus_v1 and corpus_v2 ids re-derived through the LIVE `corpus_id`, with no `sources` argument and with the explicit one-source list — two different claims, and only the second is new. 6776fcb5c8fd4521 -> 6776fcb5c8fd4521/6776fcb5c8fd4521; 9831f3a0501bc66a -> 9831f3a0501bc66a/9831f3a0501bc66a. A second source moves the id to 7e0df6230394c0d0 (as required), because a corpus drawn from a different set of libraries is a different task and not a bigger one. Ambient version still 1 | pass |
| `corpus.v2_reverify_exit` | 0 | 0 | == | `tools/scoreboard.py verify reports` — all nineteen committed reports re-derived from the artifacts on disk, with the one expected S7b stale-gate warning. This is the whole-repo form of the inert claim: not that the new code is careful, but that every figure the project has published still comes out of it unchanged | pass |

## Do not proceed if

> The corpus id moves for a ONE-SOURCE configuration — `legacy_corpus_v1_id` or `legacy_corpus_v2_id`
> failing to re-derive. Both are pinned by tests/unit/test_data_corpus_identity.py and by
> scmd/data/build.py's LEGACY_CORPORA; a refactor that moves either has silently invalidated every
> report in reports/ and every figure keyed to those ids, R4's two completed arms included.
> 
> Or `v2_reverify_exit` is non-zero (the one expected S7b stale-gate warning aside) with a one-source
> list. THE REFACTOR LANDS INERT FIRST and this is the row that says it did — the same discipline the
> adopted stack paid for at S9, where the ported pass returned 341.906 against a pin of 341.916 with
> the flags off, so the port provably changed nothing before anything turned it on. A refactor whose
> correctness is argued rather than measured is a refactor that moved something.
> 
> Or corpus_v2's file split moves (`holdout_file_count`), which can only happen if the enumeration
> did.
> 
> Or `premise_prefix_is_a_set` is false — a module-level premise-prefix SCALAR surviving anywhere
> scmd.lean.ambient can reach. It is the silent failure at the top of this section, and leaving a
> scalar beside the set is leaving the bug with a second name.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
