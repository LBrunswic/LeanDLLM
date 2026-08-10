# S19 · M2 (dataset) — corpus_v3 sources: the Reservoir cohort at our pin, and the content audit that admits a repo

**Status: green** · evidence_id `38e3e64cbac6eec5` · git `e3bf28141c16` (parent of the commit carrying this report)

Plan item: corpus_v3 sources: the Reservoir cohort at our pin, and the content audit that admits a repo

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 2470 | 0 | 5 | 0 | 122.4 |
| cpu | 200 | 0 | 0 | 0 | 92.5 |
| **total** | **2670** | **0** | 5 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu']`

### Attested on `hyperlolipop`

- tiers executed: `['unit', 'cpu']` (declared `['unit', 'cpu']`)
- python 3.12.13 · Linux-7.0.0-29-generic-x86_64-inconnu-with-glibc2.43
- pytest -q · 220.1s
- cpu: 14 fixture(s) hashed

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
- measure/tier-not-selected: 25

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `sources.cohort_size` | 249 | — | report-only | Reservoir packages naming a revision built at `leanprover/lean4:v4.31`, of 796 indexed and 716 ever built. Re-derivable from index fa3b4230d033 — THE PORT BECOMES A CHECKOUT: a successful row is a (package, toolchain, revision) triple known to build, so no library is migrated | pass |
| `sources.as_committed_count` | 196 | — | report-only | of 249, built with `requiredUpdate = false`. The rest built only after `lake update` moved their dependencies, so the named revision is not self-consistent with its own lake-manifest.json and checking it out reproduces the manifest rather than the build | pass |
| `sources.audited_count` | 196 | 196 | >= | 0 audit failures. `audited_ge_admitted` is the clause this row serves: an admission with no measurement behind it is the failure the stop condition names | pass |
| `sources.admitted_count` | 78 | — | report-only | of 196 audited, by `usable_proof_decls >= 100`. 313,168 usable proof declarations in all, 127,798 of them outside mathlib — 68.9% of mathlib's own count. Lexical declaration heads, not verified proofs: a FLOOR, since declarations produced by elaboration are invisible to it (the GAP-M2-001 blind spot) | pass |
| `sources.rejected_count` | 118 | 1 | >= | of 196. THE COUNT IS NOT THE CONTROL and this row is not evidence the rubric discriminates: every one of these is tooling or a micro-repo (aesop is 137 files and 5 theorem-shaped declarations), because the skeleton repos the stop clause names are not in the cohort at all. `sources.control_repos_admitted` is the control | pass |
| `sources.admitted_sorry_frac_max` | 0.114983 | 0.2 | report-only | highest `sorry`-bearing theorem fraction among admitted sources. REPORT-ONLY since 2026-08-10 (pre-registration change 15) — and this row is why the amendment could land inert: at 0.1150 the 0.20 bar never bound any admission, so restating it as yield provably moved no decision on this cohort | pass |
| `sources.admitted_usable_proof_decls` | 313168 | — | report-only | summed over admitted sources; 127,798 outside mathlib. The acquisition list is ordered by this descending, so stopping early costs the tail and never re-selects | pass |
| `sources.excluded_generated_bytes` | 0 | — | report-only | Lean bytes under a `.gitattributes` `linguist-generated` mark, over all 196 audited. ZERO here, and the zero is a real measurement rather than an unrun path: GitHub's /languages API applies these marks silently, so a byte count taken from that API is not the one a checkout produces — which is why the audit reads the tree. `exclude_linguist_generated` stays on for the sources that do set it | pass |
| `sources.oversize_file_count` | 448 | — | report-only | files over `source_file_bytes_max` = 262,144 B, excluded and their bytes reported rather than silently dropped: 1,444.7 MB in all. The bound is taken from mathlib rather than invented — its LARGEST file is 75,441 B, so this is 3.5x a maximum no hand-written Lean file approaches. It is NECESSARY AND NOT SUFFICIENT: CBirkbeck/LeanBridge clears it on every remaining file and is still 140.4 MB of LMFDB tables, which `staging_bytes` and bytes-per-theorem are what catch | pass |
| `sources.control_repos_audited` | 4 | 4 | >= | of the four repos `[S19]`'s stop clause names, put through the SAME `audit_tree` at their own HEADs. None builds as-committed at our pin, so none was in the cohort and none had ever been drawn — the clause read as satisfied by 118 rejections that were all tooling. A control that was never run is indistinguishable in the output from one that passed (the S16 lesson, EvalHarness._draw) | pass |
| `sources.control_sorry_frac_spread` | 0.66071 | 0.5 | >= | max minus min `sorry` fraction over the controls — the property the clause was actually worried about, which is whether the instrument DISCRIMINATES rather than reporting a field it failed to populate. A pass silently returning zeros cannot produce this spread: analysis 0.481, formal-conjectures 0.661, equational_theories 0.000, con-nf 0.000. Corroborated independently by equational_theories, where the `linguist-generated` path recovers the documented 7.29 MB (2.65 MB counted against 9.94 MB raw) | pass |
| `sources.control_repos_admitted` | 4 | — | report-only | of the named controls admitted. REPORT-ONLY, and it reads 4 because the stop clause's description of these repos is FALSE — they are corpora, not skeletons, and the rubric admitting them is the rubric working. con-nf has ZERO sorries in 2,844 theorems and equational_theories two in 8,617 (complete formalizations, outside cohort A by PIN — v4.21.0-rc3 and v4.29.1 — so they are cohort-B acquisition candidates); formal-conjectures, called "statements with no proofs at all", has 1,386 proved. Gating this at 0 would have reported RED for a property that is not defective. Detail: analysis 1,317 proved of 2,537; formal-conjectures 1,386 proved of 4,085; equational_theories 8,615 proved of 8,617; con-nf 2,844 proved of 2,844 | pass |

## Do not proceed if

> The cohort is not re-derivable from a committed index revision — `cohort_re_derives` false, because
> `tools/corpus/reservoir_cohort.py` emitted a different list at the same index HEAD. An acquisition
> list that cannot be recomputed is a hand-picked list wearing a tool's name.
> 
> Or the audit admits a repo it did not measure (`audited_ge_admitted` false).
> 
> Or the rubric rejects nothing (`rejected_count_min`). This one is a gate on the INSTRUMENT, not on
> the ecosystem: teorth/analysis is 2.07 MB of deliberately incomplete textbook exercises and
> google-deepmind/formal-conjectures is statements with no proofs at all. A rubric that admits those
> is not measuring `source_usable_proof_decls_min`, it is reporting a field it failed to populate —
> the same failure shape as a defensive getattr guard that SKIPS being indistinguishable from one that
> succeeded (the S16 pre-flight lesson, EvalHarness._draw).
> 
> AND THE CONTROL MUST ACTUALLY BE RUN, which is a separate clause because the first sweep did not run
> one: NONE of the four repos named above builds as-committed at our pin, so none was in the audited
> 196, and `rejected_count = 118` was 118 tooling and micro-repos rather than the skeletons this
> paragraph is about. A control that was never drawn is the S16 lesson at one remove — the guard did
> not fire because it was never reached, and nothing in the output distinguishes that from passing.
> `control_repos_audited_min` is how many were put through the same `audit_tree`.
> 
> THE PARAGRAPH ABOVE IS KEPT AND ITS FACTUAL CLAIMS ARE WITHDRAWN. Drawn on 2026-08-10, all four are
> corpora: con-nf has zero sorries in 2,844 theorems and equational_theories two in 8,617, and
> formal-conjectures — "statements with no proofs at all" — has 1,386 proved. They are outside cohort A
> by PIN, not content. So the verdict this clause reads is `control_sorry_frac_spread_min`, which asks
> whether the instrument discriminates at all, and the admitted count is reported rather than gated.
> The full table and the reasoning are in `[S19.thresholds]` beside those rows.

## Tier budget violations

- unit: 122.6s > 90s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
