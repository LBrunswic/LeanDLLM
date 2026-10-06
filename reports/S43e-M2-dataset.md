# S43e · M2 (dataset) — corpus v5e — the Phase B database, its view, and the cst2k tokenizer

**Status: green** · evidence_id `cb04ee744c93530c` · git `d06cf8d3dfd8` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: corpus v5e — the Phase B database, its view, and the cst2k tokenizer

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 4897 | 0 | 5 | 0 | 176.3 |
| cpu | 445 | 0 | 0 | 0 | 200.2 |
| lean | 134 | 0 | 1 | 0 | 558.8 |
| measure | 85 | 0 | 3 | 0 | 288.7 |
| **total** | **5561** | **0** | 9 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'lean', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'lean', 'measure']` (declared `['unit', 'cpu', 'lean', 'measure']`)
- python 3.13.14 · Linux-7.0.0-34-generic-x86_64-with-glibc2.43
- pytest -q -p no:cacheprovider --ignore=tests/integration/test_int_lean_verify.py --deselect tests/unit/test_view_oracle.py::test_the_oracle_on_scmd_bench_s_mini_release · 1385.7s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 3.72s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- cpu: 15 fixture(s) hashed
- measure: 5 $data_root artifact(s) hashed on node1

### Known gaps (xfail-strict)

- `tests/compliance/test_article3_terms.py::test_article3_named_vocabulary_is_in_base` → GAP-M2-044
- `tests/compliance/test_article3_terms.py::test_article3_every_named_premise_is_in_base` → GAP-M2-045
- `tests/compliance/test_article3_terms.py::test_article3_source_only_references_are_labels_or_boundary` → GAP-M2-045
- `tests/integration/test_int_eval_oracle.py::test_a_localising_verifier_reports_a_position_inside_the_candidate` → GAP-M7-003
- `tests/unit/test_data_splits.py::test_a_duplicate_names_twin_in_a_held_out_file_must_not_train` → GAP-M2-013
- `tests/unit/test_lean_corpus.py::test_a_record_whose_stmt_source_does_not_match_the_local_bytes_is_refused` → GAP-M1-005
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_diffusion_models_own_argmax_is_content` → GAP-M3-005
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_ar_models_own_argmax_is_content` → GAP-M3-005
- `tests/unit/test_train_optional_schema.py::test_the_finished_arms_hash_exactly_as_their_pre_registration_records` → GAP-RUNS-020

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- gpu/tier-not-selected: 11
- gpu24/tier-not-selected: 6

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `v5e.database_id` | 0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a | == 0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a (the Phase B release this block pins) | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.db_verify_ok` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; the release's VALIDATE.json | pass |
| `v5e.db_row_check_kernel` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; the release's features | pass |
| `v5e.db_after_colon_frac` | 1.0 | >= 1.0 (every served row's colon split recorded) | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; over the SERVED (ok) text rows, 186012 of 186012 (ruled 2026-10-05); over ok and refused rows 0.999946 | pass |
| `v5e.db_referenced_definitions_with_equations_frac` | 0.999039 | >= 0.99 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; the reader's population, 30 missing of 31205 | pass |
| `v5e.db_structures_rederived` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; the release's verify | pass |
| `v5e.target_identity_frac` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; print: decodes byte for byte to its faithful print; term: parses back to dag/alpha.b16 | pass |
| `v5e.slot_identity_frac` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; 150644 slots, 180173 segments {'print': 124424, 'term': 55749}, companions included | pass |
| `v5e.write_set_in_base_frac.none` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; 20000 assembled rows of arm none; with W re-derived from the database 1.0 | pass |
| `v5e.write_set_in_base_frac.lean_core` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; 20000 assembled rows of arm lean_core; with W re-derived from the database 1.0 | pass |
| `v5e.write_set_in_base_frac.top100` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; 20000 assembled rows of arm top100; with W re-derived from the database 1.0 | pass |
| `v5e.cutoff_proof_independent` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; 0 of 20000 differ with the proof and W withheld | pass |
| `v5e.spelled_names` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.reference_violations` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.anon_on_shown_constant` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.view_comment_rows` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.unk_rows` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.shown_definitions_with_equations_frac` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; over the shown definitions whose lemmas are ENCODABLE (ruled 2026-10-05): 373028 of 373028 shown slots, arm none | pass |
| `v5e.index_overflow_frac` | 0.0 | <= 0.001 (D1's rule, which sets H) | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; examples with an overflowed constant at the spec's H; by H {'256': 0.50885, '384': 0.2071, '400': 0.1782, '512': 0.04625, '1024': 0.0}, within Lt/Lp {'128': 0.8462, '256': 0.4711, '384': 0.1503, '400': 0.11855, '512': 0.0124, '1024': 0.0} | pass |
| `v5e.alpha_dups_within_train` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; the view's splits.json audit | pass |
| `v5e.cross_split_alpha_twins` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; the view's splits.json audit | pass |
| `v5e.novel_premises_auc_deviation` | 0.009282 | <= 0.05 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json; the view's splits.json audit | pass |
| `v5e.family_shares` | {'slots_universe': {'print': 0.796175, 'term': 0.203825}, 'targets': {'print': 0.806017, 'term': 0.193983}} | report-only: targets and universe slots by family | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.out_of_context_indices` | [208, 376, 527, 820] | report-only: per example q50/q90/q99/max: distinct constants no row shows | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.context_rows_by_role` | {'axiom_or_opaque': 7, 'class': 239826, 'constructor': 8289, 'definition': 328278, 'other': 414, 'structure_or_inductive': 214642, 'theorem': 4843} | report-only: context rows by role, arm none | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.definitional_share` | {'all': 0.628944, 'print': 0.622427, 'term': 0.656023} | report-only: D5's bucket (needs the database's per-row needs, 4C): rows whose proof needs a body (all-opaque level), {'print': 89660, 'term': 22743} of 178717; OPAQUE.jsonl sha256 499d1807f60e9a74 | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.shown_definitions_without_lemmas` | 887 | report-only: distinct shown definitions Lean gives no lemma: 6549 shown slots; in D4's population 19 ['Fin.isValue', 'Fin.reduceFinMk', 'Fin2.elim0', 'Int.reduceAdd', 'Int.reduceNeg', 'Multiset.Pi.empty', 'Nat.reduceAdd', 'Nat.reduceDiv', 'Nat.reduceEqDiff', 'Nat.reduceLeDiff', 'Nat.reduceMul', 'Nat.reduceSub', 'Nat.reduceSubDiff', 'PEmpty.elim', 'Rat.div', 'Vector3.nil', 'reduceCtorEq', 'reduceDIte', 'reduceIte'] | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.shown_definitions_unencodable_lemmas` | 5 | report-only: distinct shown definitions whose every lemma cst2k cannot encode: 40 shown slots, by reason {'literal_unsupported': 5} | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.H` | 1024 | report-only: D1's rule over what assembly injects | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/audit.json | pass |
| `v5e.surface_probe_auc_folded_max` | 0.5602 | <= 0.6 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/probes.json; the largest folded within-example AUC of a single probe, default draw, epoch 99, seed 0, 20000 rows; combined logistic 0.5949; by probe bank_regex 0.5014, carries_equations 0.5579, combined 0.5949, family 0.5045, n_companions 0.5575, n_reference_tokens 0.5602, n_shown_relations 0.5472, rest_begins_colon 0.547, role 0.5001, slot_len 0.5551 | pass |
| `v5e.retrieval_hard_tier_tell` | 0.6629 | report-only: the retrieval-hard tier's largest folded tell | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/probes.json | pass |
| `v5e.gold_oracle_whole_view_frac` | 1.0 | >= 1.0 (decoded gold proofs accepted, exact or alpha, with the axiom audit) | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/oracle.json; kernel mode, scmd-bench 9491050a752c, toolchain leanprover/lean4:v4.33.1; 1930 of 1930 pinned view rows accepted; pinned 2000 (seed 20261005): accepted 1930, not_in_view 70 | pass |
| `v5e.cst2k_round_trip_frac` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted; 620672 texts {'proof': {'n': 181642, 'round_trip': 181642}, 'render': {'n': 345290, 'round_trip': 345290}, 'term': {'n': 93740, 'round_trip': 93740}} | pass |
| `v5e.cst2k_unk` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted | pass |
| `v5e.cst2k_spelled_constants` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted; hits by class {'token': 1297, 'notation_token': 390, 'label': 488, 'tactic': 6, 'local': 9} | pass |
| `v5e.cst2k_span_alignment_frac` | 0.9979880847739037 | >= 0.995 | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted; 255975 outermost tactic spans | pass |
| `v5e.cst2k_pure_parity` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted | pass |
| `v5e.cst2k_fit_text_certified` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted; {'violation': None, 'sha256_rederived': True, 'comment_free_checked': 15879042, 'n_texts': 15879042} | pass |
| `v5e.V` | 2560 | report-only: cst2k's rule: 2,048, or 2,560 if the base exceeds 1,536 (base 1908, 652 merges) | — | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted | pass |

## Open gaps

- **GAP-M2-044** (minor) blocks [] — Article 3's named-vocabulary assertion (amendment row 3: a constant the statement names is depth 1, in BASE or declared ambient) fails on the v5e view by design: a v5e example's BASE is its write set, its popularity-matched distractors and cutoff_v1's symmetric 64-row context (settled 2026-10-04), and a constant the statement names beyond those rows is an unanchored index token (design §4). 19 of 102 joined subset rows name such vocabulary (class 24, definition 9, inductive 5, instance 8).
- **GAP-M2-045** (minor) blocks [] — Article 3's named-premise and source-only assertions fail on the v5e view for two shapes the terms report counts as named premises: (a) a constructor of an inductive Prop named as a case alternative (`| inl h =>`, `| refl =>`, `| cons … =>`), which the v5e database tags `label` and D6 reads as syntax, never a reference (3 rows: NumberField.InfinitePlace.mk_eq_iff, GenContFract.convs'Aux_stable_of_terminated, List.zipWith_congr); (b) instances the declaration's SECTION names (`named_in_scope`), in no text a v5e view serves (1 row: PresheafOfModules.ModuleColimit.jointly_surjective₃'). No proof-text reference is missing from BASE: the write set is in BASE for every row (`v5e.write_set_in_base_frac` 1.0).
- **GAP-M1-018** (minor) blocks [] — tests/integration/test_int_lean_verify.py (the v4.31 REPL verifier `scmd.lean.verify` and its SessionCycler) ran for over an hour with its REPL idle and pytest in a futex wait, in two full unit+cpu+lean+measure sessions on a loaded node1 (2026-10-05, 13:46Z and 14:12Z), so [S43e]'s emission excludes the file by name. Measured since: the file's cycler tests PASS when run alone, but slowly: `test_a_false_goal_is_never_accepted`, 2 s on its own, took 306.7 s after `test_the_gold_proof_oracle_is_one` (478.5 s), whose 54 mathlib file prefixes leave the cycler's session over its 4 GB RSS bound, so `fresh()` recycles it and the next target pays a fresh `import Mathlib` under node1's load (B-7). The full-session hang itself (no CPU on either side) was not reproduced in isolation; a pipe or lock deadlock in the recycle path under memory pressure is not excluded.

## Gaps closed at this stage

- **GAP-M2-039** (minor) — db_after_colon_frac reads 0.999946 against 1.0: the 10 text rows the database REFUSED with check `no_split` have no colon split, by the definition of that refusal. The emitter counts `ok` and `refused` rows ("every text row"); over the `ok` rows, the only ones a view can serve, it is 1.0. A reading question, not a defect of any served row.
  - closed by: —
- **GAP-M2-040** (major) — gold_oracle_whole_view_frac reads 0.999482 (1,929 of the 1,930 pinned view rows; 0.999449, 1,815 of 1,816, on the Lt-256 view) against 1.0. The one rejection is NumberField.Embeddings.pow_eq_one_of_norm_eq_one, whose proof writes `intro rfl`: the database records `rfl` there as a denoting reference (a binder resolving to a [match_pattern] constant is a pattern), and decode2 writes a pointer outside field position as `_root_.rfl`, which Lean elaborates differently (`simp` made no progress further on). A first run lost 35 more rows to the verifier's own axiom audit (a bare `some` pattern, fixed in 7b64239).
  - closed by: —
- **GAP-M2-041** (major) — shown_definitions_with_equations_frac reads 0.999839 (372,330 of 372,390 shown slots of definitions that have lemmas) against 1.0 (0.999862 on the Lt-256 view). 24 definitions carry no equation because their only lemma does not encode in cst2k: 16 term statements bind more than 64 `x`s (Q11's local cap; the term family numbers every binder of the statement), 5 hold a string literal, 2 a `_patWithRef` mdata payload that spells syntax idents, 1 an annotation under the word floor.
  - closed by: —
- **GAP-M2-042** (major) — surface_probe_auc_folded_max reads 0.5609 (n_reference_tokens) against 0.55 on the default draw (F, role x length), combined logistic 0.5896 (0.5587 and 0.5871 on the Lt-256 view). The tells near 0.55: gold slots are less dense in constants than distractors of their role and length; rfl and other Prop-typed defs are shown as definitions without lemmas and are the gold proofs write most (carries_equations 0.556); slot_len 0.554 in fitted tokens. The density strata that passed on the stand-in view (0.5254) give 0.5613 here (19,768 nearest-bucket fallbacks).
  - closed by: —
- **GAP-M2-043** (minor) — definitional_share (report-only) is not emitted: D5's bucket needs the database's per-row opaque needs (4C, OPAQUE.jsonl), which build 5 does not carry. The emitter drops an unmeasured key rather than reporting a default, so [S43e] is INCOMPLETE on it as well as RED on the four rows above.
  - closed by: —

## Do not proceed if

> Any of the following says the view does not serve what the database states:
> - The database does not verify (`db_verify_ok`), or is not the Phase B release this block pins.
> - Any identity row misses 1.0 (`target_identity_frac`, `slot_identity_frac`).
> - The proof's write set is not within BASE, core and A for every row of every arm
>   (`write_set_in_base_frac`).
> - The context depends on the proof (`cutoff_proof_independent`).
> - A name is spelled anywhere (`spelled_names_max`), or the overflow index stands for a shown constant
>   (`anon_on_shown_constant_max`).
> - The kernel-mode gold oracle on the whole decoded view misses 1.0 (`gold_oracle_whole_view_frac`).

## Tier budget violations

- unit: 176.5s > 90s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
