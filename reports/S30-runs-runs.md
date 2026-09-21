# S30 · runs (runs) — WL-channel campaign, rung 1 — signature-key channel, premise-graph seam, and the 7-arm micro screen

**Status: INCOMPLETE** · evidence_id `9d3765eb0ad9cd0a` · git `7f98d1805b5c` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: WL-channel campaign, rung 1 — signature-key channel, premise-graph seam, and the 7-arm micro screen

## Why not green

- required tier(s) ['gpu', 'gpu24'] did not execute (executed: ['cpu', 'lean', 'measure', 'unit']). gates.toml declares them for this stage.

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 3376 | 0 | 5 | 0 | 89.8 |
| cpu | 245 | 0 | 0 | 0 | 34.9 |
| lean | 132 | 0 | 1 | 0 | 844.5 |
| measure | 30 | 0 | 0 | 0 | 12.6 |
| **total** | **3783** | **0** | 6 | 0 | |

Required tiers (gates.toml): `['all']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'lean', 'measure']` (declared `['unit', 'cpu', 'lean', 'measure']`)
- python 3.13.14 · Linux-7.0.0-30-generic-x86_64-with-glibc2.43
- pytest -q · 1056.3s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 2.64s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- cpu: 14 fixture(s) hashed
- measure: 5 $data_root artifact(s) hashed on node1

### Known gaps (xfail-strict)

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
| `tok.ms16ks_splice_single_frac` | 1.0 | None | report-only | 346 completions (tactics + sig atoms), leading-space form, pure path [node1] | pass |
| `tok.ms16ks_chars_per_token` | 3.806752 | None | report-only | CARD holdout figure, 408 files [node1] | pass |
| `tok.frozen_artifacts_unchanged` | True | True | == | sha256(shipped tokenizer.json) == committed CARD.tokenizer_id over every pre-S30 artifact | pass |
| `tok.sig_separability` | 0.999991 | None | report-only | suffix coverage of the cited universe (110181 names) — the distractor side is suffixed at run time from the SAME artifact, so a coverage gap is the only separator this channel could leak | pass |
| `tok.sig_roundtrip` | 1.0 | 1.0 | == | 393857/393857 corpus texts byte-exact under ms16ks [node1] — the TEXT half; the suffix is generated | pass |
| `tok.sig_align` | 0.997245 | 0.995 | >= | 330350 spans over 105933 span-bearing proofs [node1] | pass |
| `tok.ms16ks_span_separable_frac` | 1.0 | None | report-only | 330350 spans over 105933 span-bearing proofs [node1] | pass |
| `shard.sig_coverage` | 1.0 | 0.95 | >= | [m] node1: worst suffix coverage over rendered gold slots, both families ({'tele': {'coverage': 1.0, 'kept_frac': 0.7865292840466452, 'slots': 105574}, 'd8': {'coverage': 1.0, 'kept_frac': 0.9310247583730381, 'slots': 105574}}). | pass |
| `tok.sig_tokens_kept_frac` | 0.7865292840466452 | None | report-only | [m] node1: worst pad-fill survival over families — tele 0.7865 / d8 0.9310. | pass |
| `shard.sibling_text_identity_modulo_sig` | 0 | 0 | <= | [m] node1: text-half identity against corpus_v2ref (the same-code rebuild — [S29]'s control rule; corpus_v2-as-committed carries the Aug-02 resolver labels, WR-88), premises compared up to <sig>, target/proof unconditionally. | pass |
| `model.perm_equivariance_gnn` | 1.1680416119138523e-15 | 1e-11 | <= | [m] node1: worst fp64 relabeling-equivariance error over ['perm_gnn', 'small_dual', 'small_gnn', 'small_sig'] — slots AND slot_adj/slot_sig permuted together, [S9]'s sweep with the graph-tier bar ([S30.thresholds]'s stated basis). | pass |
| `model.pad_slot_inert_gnn` | 9.800445804383404e-16 | 1e-11 | <= | [m] node1: K_eff=5 padded to K_MAX vs alone, fp64, worst over the graph test tiers — GAP-M3-001's number with the channels tightened alongside the slots. | pass |
| `model.expected_params_variants` | 0 | 0 | == | [m] node1: built-vs-formula mismatches over 10 variant tiers (small tiers built, large tiers formula-positive + unit-battery asserted). | pass |
| `model.gnn_no_target_dep_edge` | 0 | 0 | == | [m] node1: 2000 real targets, each slate BAITED with its own gold deps; target-incident edges must be zero while 389 premise<->premise edges prove the instrument sees edges at all. | pass |
| `screen.arms_complete` | 7 | 7 | == | [m] ws-rtx5080-gpu1: arms with rc 0 at 25000 steps. | pass |
| `screen.ranking_emitted` | True | True | == | [m]: every complete arm carries the ranking currency (pointer_mrr_heldout). | pass |
| `run.memtest_on_record` | True | True | == | [m] node1 2026-08-22 (WAIVED by maintainer): maintainer decision, verbatim: 'skip the mem test' - the HANDOFF.md prescription (Memtest86+ overnight + DRAM step-down) is waived, risk accepted; the two crashes in five days (Xid 79 -> Xid 154 -> Q-Code 52) stand undiagnosed. Remaining mitigation: the queue supervisor's per-epoch checkpoint + resume discipline.. | pass |

## Do not proceed if

> Any gated instrument row above is red — this rung exists so that a defective channel is caught at
> CPU/laptop cost, never at pilot cost. Specifically: `sig_align_min` violated means the ms16ks
> splice broke the span alignment the pointer labels depend on ([S26]'s warning, re-measured never
> inherited); `frozen_artifacts_unchanged` violated means a shipped artifact mutated, which orphans
> every corpus_id and checkpoint downstream of it; `model.gnn_no_target_dep_edge` violated means
> the premise graph carries an edge drawn from the target's own dependency row — those edges ARE
> the gold labels (`gold_deps`), so such an arm is measuring leakage, not architecture, and every
> graph-arm number is void. Or the screen is not the pre-registered one: 7 arms at equal
> `screen_steps`, ranked on `screen_ranking_key` (held-out gold-premise pointer MRR — the mechanism
> key; pass@32 at 11M params and 25k steps is floor noise and is REPORTED BESIDE, never ranked on),
> with the top-3 non-control arms confirmed at a second seed. The promotion rule is fixed here,
> before any arm draws: the telescope-channel form (token-suffix vs pooled bag) is decided by the
> screen's ranking; the two remaining [S31] slots go to the top-2 non-control arms whose ranking
> sign agrees across both seeds; `s30-ptraux` (the aux pointer-BCE probe) is REPORT-ONLY and never
> promotable this campaign — it changes the objective, not the representation, and would confound
> the comparison. If the screen control's MRR sits at or below the analytic random floor, the
> instrument has failed and nothing here ranks anything. If EVERY channel arm's MRR delta is <= 0
> across both seeds, the proxy result did not transfer — that is this campaign's honest negative
> exit, [S31] does not start, and the finding is the report. The [S28] control launch on node1 DOES
> NOT START until the HANDOFF.md hardware prescription (Memtest86+ overnight pass, DRAM one notch
> down) — or its DATED WAIVER — is on record: node1 died twice in five days (Xid 79 -> Xid 154 ->
> Q-Code 52) and a multi-day spend on unverified DRAM is the exact failure mode the prescription
> prices. The waiver limb was added 2026-08-22 with the waiver itself (pre-registration row 30,
> maintainer: "skip the mem test"): what the clause protects is that the decision is RECORDED,
> and a recorded acceptance of the risk satisfies it while a silent skip never does.

## Tier budget violations

- unit: 90.0s > 90s budget
- lean: 844.5s > 720s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
