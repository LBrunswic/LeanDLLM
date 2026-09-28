# S43c · M2 (dataset) — the corpus_v5c freeze — BASE is what the source writes, and every refusal is itemised

**Status: green** · evidence_id `33a8529702c76859` · git `ceab0765fcfb` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: the corpus_v5c freeze — BASE is what the source writes, and every refusal is itemised

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 4138 | 0 | 5 | 0 | 123.6 |
| cpu | 417 | 0 | 0 | 0 | 42.8 |
| measure | 34 | 0 | 0 | 0 | 75.2 |
| **total** | **4589** | **0** | 5 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.13.14 · Linux-7.0.0-31-generic-x86_64-with-glibc2.43
- pytest -q · 267.0s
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
- lean/tier-not-selected: 144

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `shard.n_examples` | 697393 | report-only: nothing pins the size (P10) | — | s43c-gate [m] node1-v5 | pass |
| `v5c.rows_vs_v5b` | 0.998078 | report-only: v5c rows over corpus_v5b's 698,736 | — | s43c-gate [m] node1-v5 | pass |
| `shard.corpus_id` | d8edcd7502f2560e53864e5f8ea995408613d3b739ee253490532574cb0e2386 | report-only: an identity | — | s43c-gate [m] node1-v5 | pass |
| `v5c.accounting_identity` | {'n_blocks': 703970, 'n_dropped': 6577, 'n_emitted': 697393} | n_blocks == n_emitted + n_dropped (every refusal itemised, Article 7) | exact | s43c-gate [m] node1-v5 | pass |
| `v5c.refusals` | {'n_cross_source_loser': 210, 'n_over_kmax': 69, 'n_over_lt': 162, 'n_over_ly': 12, 'n_target_no_source': 1, 'n_unk_refused': 2038, 'n_unrecorded_tactic_arg': 186, 'n_unrenderable_premise': 3899} | report-only: the itemised refusal counters | — | s43c-gate [m] node1-v5 | pass |
| `v5c.unk_rows` | 0 | <= 0 | exact | s43c-gate [m] node1-v5 | pass |
| `v5c.resolved_not_in_deps_other` | 0 | <= 0 | exact | s43c-gate [m] node1-v5 | pass |
| `v5c.resolved_not_in_deps_by_class` | {'ambient': 23173, 'cont': 266, 'label': 35166, 'self': 1624} | report-only: the by-design classes (ambient, self, label) | — | s43c-gate [m] node1-v5 | pass |
| `v5c.target_ref_unslotted_other` | 0 | <= 0 | exact | s43c-gate [m] node1-v5 | pass |
| `v5c.unpointed_gold_frac` | 0.001568 | report-only: gold slots no proof OR target pointer names | — | s43c-gate [m] node1-v5 | pass |
| `v5c.unpointed_gold_frac_proof_only` | 0.371222 | report-only: the pre-v5c definition (proof pointers alone) | — | s43c-gate [m] node1-v5 | pass |
| `v5c.sufficiency_frac` | 1.0 | >= 1.0 | exact | s43c-gate [m] node1-v5; re-keyed from the build's shard.sufficiency_frac | pass |
| `v5c.leakage_count` | 0 | <= 0 | exact | s43c-gate [m] node1-v5; re-keyed from the build's shard.leakage_count | pass |
| `shard.near_dup_frac` | 0.345029 | report-only here; [S21] judged it fail against 0.005 | — | s43c-gate [m] node1-v5; the build's [S21] row | pass |
| `shard.cross_library_dup_frac` | 0.088272 | report-only here; [S21] judged it fail against 0.005 | — | s43c-gate [m] node1-v5; the build's [S21] row | pass |
| `shard.novel_premise_violations` | 0 | report-only here; [S21] judged it pass against 0 | — | s43c-gate [m] node1-v5; the build's [S21] row | pass |
| `shard.emitted_sorry_count` | 0 | report-only here; [S21] judged it pass against 0 | — | s43c-gate [m] node1-v5; the build's [S21] row | pass |
| `v5c.max_base_k` | 208 | <= 208 | exact | s43c-gate [m] node1-v5 | pass |
| `v5c.target_pointers` | 6666982 | >= 1 | exact | s43c-gate [m] node1-v5 | pass |
| `v5c.target_pointer_rows_frac` | 0.942804 | report-only: rows whose TARGET carries at least one pointer | — | s43c-gate [m] node1-v5 | pass |
| `v5c.rows_outside_base_flt_frac` | 5.2e-05 | <= 0.005 | a lower-bound lexer audit | s43c-gate [m] node1-v5 | pass |
| `v5c.rows_outside_base_private_frac` | 7e-05 | <= 0.005 | a lower-bound lexer audit | s43c-gate [m] node1-v5 | pass |
| `v5c.rows_outside_base_frac` | 0.003364 | report-only: every class, instrument false positives included ([S43c.thresholds]) | — | s43c-gate [m] node1-v5 | pass |
| `v5c.compliance_red_articles` | ['1', '2', '3', '4'] | report-only (maintainer 2026-09-28; C6 wanted a subset of ['4']; red outside it: ['1', '2', '3']) | — | s43c-gate [m] node1-v5 | pass |
| `v5c.frozen_eval_population_leak` | 0 | <= 0 | exact | s43c-gate [m] node1-v5 | pass |

## Open gaps

- **GAP-M2-032** (major) blocks [] — THE TARGET CARRIES PROOF TEXT IN 9,432 OF 697,393 ROWS (1.35%). Their statement source contains `:= by` followed by a newline, so the part of the gold proof written inside the statement reaches the model as TARGET text. In 5,118 of them the remaining gold proof is under 40 characters (e.g. `by ring`). Present since corpus_v5b (same records); disclosed at the v5c freeze by the maintainer's decision of 2026-09-28, to be fixed in v5d.
- **GAP-M2-033** (minor) blocks [] — THE TARGET KEEPS THE DECLARATION KEYWORD AND ITS WRITTEN NAME IN 16,229 ROWS (2.33%): `render_premise`'s keyword list (`scmd/data/premise.py` `_KEYWORDS`) lacks `private lemma`, `scoped instance`, `instance (priority := …)`, `nonrec theorem` and similar, so the target reads `<full name> lemma <name> (x : …) : …`. By first word: {'instance': 8832, 'lemma': 5936, 'scoped': 1312, 'theorem': 75, 'local': 66, 'noncomputable': 8}.
- **GAP-M2-034** (minor) blocks [] — CONSTANTS WRITTEN IN A TACTIC BRANCH LEAN NEVER ELABORATED REACH THE MODEL SPELLED OUT. `first | rfl | simp [c]` after `rfl` closed the goal (and `try`/`<;>` over no goal) elaborates nothing in the dead branch, so `.ilean` records no reference, BASE holds no slot, and `c` is text. Measured together with the audit's instrument false positives in the all-class rate: 2,346 of 697,393 rows name a premise-universe constant outside BASE by the lexer audit (a lower bound).
- **GAP-M2-035** (major) blocks [] — THE CONSTITUTION'S COMPLIANCE SUITE CANNOT CERTIFY v5c YET, AND [S43c] RECORDS RATHER THAN JUDGES IT (maintainer, 2026-09-28). On the full bundle: 16 tests, 8 failed, red Articles ['1', '2', '3', '4'] (term half ['3']). The mini gate's triage traced most Article 1/2/3 offenders to the SUITE's lexer: no case-label exemption, only the first name of a destructuring pattern read as a local, section `variable` binders invisible, tokens read inside notation, and `inferInstanceAs` (builtin term syntax at v4.33.1) read as a constant. Article 4 is red as disclosed (ruling 6, deferred to v5d).

## Do not proceed if

> `sufficiency` is below 1.0 or `leakage_max` is exceeded on the full build. Or the accounting
> identity does not hold exactly (a refusal that no itemised counter carries, Article 7). Or
> `resolved_not_in_deps_other_max` or `target_ref_unslotted_other_max` is exceeded: under the .ilean
> deps rule every reference is a slot or an excluded class, so a non-zero `other` means a row was given
> a deps record that is not its own (the 2026-09-27 duplicate-name collision). Or the lexer audit puts
> more than `rows_outside_base_flt_frac_max` of rows outside BASE on an FLT class, which is the defect
> v5c exists to repair. Or the compliance suite was not run on the full bundle at all
> (`compliance_report_only` makes its verdict a record, never an absence).

## Tier budget violations

- unit: 123.8s > 90s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
