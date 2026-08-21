# S27 · runs (runs) — GAP-RUNS-016 correction ladder, rung 1 — the real-shard smoke pair (200k examples/tier)

**Status: green** · evidence_id `3a9ebcfddf56d412` · git `4ac538c43bfa` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: GAP-RUNS-016 correction ladder, rung 1 — the real-shard smoke pair (200k examples/tier)

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 3038 | 0 | 5 | 0 | 84.9 |
| cpu | 236 | 0 | 0 | 0 | 39.8 |
| lean | 129 | 0 | 1 | 0 | 895.1 |
| gpu | 10 | 0 | 1 | 0 | 73.1 |
| gpu24 | 6 | 0 | 0 | 0 | 246.2 |
| measure | 25 | 0 | 0 | 0 | 11.6 |
| **total** | **3444** | **0** | 7 | 0 | |

Required tiers (gates.toml): `['all']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'lean', 'gpu', 'gpu24', 'measure']` (declared `['unit', 'cpu', 'lean', 'gpu', 'gpu24', 'measure']`)
- python 3.13.14 · Linux-7.0.0-29-generic-x86_64-with-glibc2.43
- pytest -q · 1419.5s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 2.7s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- gpu: NVIDIA GeForce RTX 4090 · 25.28 GB · 151.0 TFLOPS bf16 4096² · torch 2.10.0+cu128+cu12.8
- cpu: 14 fixture(s) hashed
- measure: 5 $data_root artifact(s) hashed on node1

### Known gaps (xfail-strict)

- `tests/integration/test_int_eval_oracle.py::test_a_localising_verifier_reports_a_position_inside_the_candidate` → GAP-M7-003
- `tests/unit/test_data_splits.py::test_a_duplicate_names_twin_in_a_held_out_file_must_not_train` → GAP-M2-013
- `tests/unit/test_lean_corpus.py::test_a_record_whose_stmt_source_does_not_match_the_local_bytes_is_refused` → GAP-M1-005
- `tests/unit/test_lean_verify.py::test_a_where_clause_field_head_is_not_a_term_reference` → GAP-M1-006
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_diffusion_models_own_argmax_is_content` → GAP-M3-005
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_ar_models_own_argmax_is_content` → GAP-M3-005
- `tests/unit/test_model_scmd.py::test_bf16_joint_argmax_agreement_at_the_shipped_tier[main]` → GAP-M3-003

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `run.smoke_steps_pilot` | 3125 | 3125 | == | [m] node1 run s27-pilot40m-smoke: logged optimizer steps. 3,125 x 64 = 200,000 examples seen — the maintainer's 2026-08-16 rung size. More steps is a different rung; fewer is an incomplete one. | pass |
| `run.corpus_is_pinned_pilot` | 9831f3a0501bc66a | 9831f3a0501bc66a | == | [m] node1 run s27-pilot40m-smoke: the store's `corpus_id` against the pre-registered shard for this side (corpus_v2, the healthy control pairing). | pass |
| `run.ptr_frac_gold_pilot` | 0.005907313223146723 | [0.001246, 0.031151] | in | [m] node1 run s27-pilot40m-smoke: mean fraction of scored positions whose GOLD label is a pointer, as `_pointer_counts` charged them against the MODEL's vocab — the number that read 0.0 on every one of s18-main150m's 263,800 steps. Band is x[0.2, 5] of the shard's own predicted rate (pointer ids / n_examples x Ly, measured from the arrays before any run). | pass |
| `run.ptr_frac_pred_pilot` | 0.0036068268604521323 | [0.00118146, 0.0295366] | in | [m] node1 run s27-pilot40m-smoke: mean fraction of scored positions whose argmax is a pointer (R9). Band: x[0.2, 5] of the run's own gold rate ([S16]'s band). s18-main150m read 2e-5 — below every band it could have been given. | pass |
| `run.smoke_loss_ratio_pilot` | 0.18157 | 0.9 | <= | [m] node1 run s27-pilot40m-smoke: mean loss over the last 200 logged steps (0.31213) over the first window (1.71907) — [S16]'s loss-decreasing clause at smoke scale. A coherent model of the WRONG task also passes this (s18's loss fell to 0.08 while pointer-blind), which is why this row never stands alone. | pass |
| `eval.gold_control_pilot` | 0.915 | 0.9 | >= | [m] node1: `s16-pass1 --gold-control` under this side's own config — the gold proofs decoded through the run's tokenizer and verified in Lean (366/400). The harness ceiling is 0.915 (S16); s18's mis-paired decode read 0.30, twelve minutes into its first eval. Below the bar, the checkpoint's ids do not mean what the eval thinks. | pass |
| `eval.screen_protocol_pilot` | 200x256 | 200x256 | == | [m] node1 run s27-pilot40m-smoke: targets x min-draws in the gated variant's verdict shards, against the pre-registered protocol. A smaller screen is an incomplete rung, not a smaller measurement. | pass |
| `eval.pass1_file_pilot_c1` | 0.073457 | — | report-only | [m] node1 run s27-pilot40m-smoke: unbiased pass@1 over 200 pinned file-split targets, variant `C1_quota_over_eligible`, 256+ per-draw-seeded draws; ever-solved 40. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `eval.pass32_file_pilot_c1` | 0.155939 | — | report-only | [m] node1 run s27-pilot40m-smoke: unbiased pass@32 over 200 pinned file-split targets, variant `C1_quota_over_eligible`, 256+ per-draw-seeded draws; ever-solved 40. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `eval.pass128_file_pilot_c1` | 0.182264 | — | report-only | [m] node1 run s27-pilot40m-smoke: unbiased pass@128 over 200 pinned file-split targets, variant `C1_quota_over_eligible`, 256+ per-draw-seeded draws; ever-solved 40. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `eval.pass1_file_pilot` | 0.074199 | — | report-only | [m] node1 run s27-pilot40m-smoke: unbiased pass@1 over 200 pinned file-split targets, variant `baseline`, 256+ per-draw-seeded draws; ever-solved 37. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `eval.pass32_file_pilot` | 0.152248 | — | report-only | [m] node1 run s27-pilot40m-smoke: unbiased pass@32 over 200 pinned file-split targets, variant `baseline`, 256+ per-draw-seeded draws; ever-solved 37. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `eval.pass128_file_pilot` | 0.174862 | — | report-only | [m] node1 run s27-pilot40m-smoke: unbiased pass@128 over 200 pinned file-split targets, variant `baseline`, 256+ per-draw-seeded draws; ever-solved 37. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `run.smoke_steps_main` | 3125 | 3125 | == | [m] node1 run s27-main150m-smoke: logged optimizer steps. 3,125 x 64 = 200,000 examples seen — the maintainer's 2026-08-16 rung size. More steps is a different rung; fewer is an incomplete one. | pass |
| `run.corpus_is_pinned_main` | 37a4dffa1fb8eb4e | 37a4dffa1fb8eb4e | == | [m] node1 run s27-main150m-smoke: the store's `corpus_id` against the pre-registered shard for this side (corpus_v2_ms32k — a main run whose corpus_id is 9831f3a0... is the defect re-run). | pass |
| `run.ptr_frac_gold_main` | 0.00550147259774869 | [0.001154, 0.028845] | in | [m] node1 run s27-main150m-smoke: mean fraction of scored positions whose GOLD label is a pointer, as `_pointer_counts` charged them against the MODEL's vocab — the number that read 0.0 on every one of s18-main150m's 263,800 steps. Band is x[0.2, 5] of the shard's own predicted rate (pointer ids / n_examples x Ly, measured from the arrays before any run). | pass |
| `run.ptr_frac_pred_main` | 0.005359637632149279 | [0.00110029, 0.0275074] | in | [m] node1 run s27-main150m-smoke: mean fraction of scored positions whose argmax is a pointer (R9). Band: x[0.2, 5] of the run's own gold rate ([S16]'s band). s18-main150m read 2e-5 — below every band it could have been given. | pass |
| `run.smoke_loss_ratio_main` | 0.212616 | 0.9 | <= | [m] node1 run s27-main150m-smoke: mean loss over the last 200 logged steps (0.31607) over the first window (1.48657) — [S16]'s loss-decreasing clause at smoke scale. A coherent model of the WRONG task also passes this (s18's loss fell to 0.08 while pointer-blind), which is why this row never stands alone. | pass |
| `eval.gold_control_main` | 0.92 | 0.9 | >= | [m] node1: `s16-pass1 --gold-control` under this side's own config — the gold proofs decoded through the run's tokenizer and verified in Lean (368/400). The harness ceiling is 0.915 (S16); s18's mis-paired decode read 0.30, twelve minutes into its first eval. Below the bar, the checkpoint's ids do not mean what the eval thinks. | pass |
| `eval.screen_protocol_main` | 200x256 | 200x256 | == | [m] node1 run s27-main150m-smoke: targets x min-draws in the gated variant's verdict shards, against the pre-registered protocol. A smaller screen is an incomplete rung, not a smaller measurement. | pass |
| `eval.pass1_file_main_c1` | 0.034824 | — | report-only | [m] node1 run s27-main150m-smoke: unbiased pass@1 over 200 pinned file-split targets, variant `C1_quota_over_eligible`, 256+ per-draw-seeded draws; ever-solved 41. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `eval.pass32_file_main_c1` | 0.145516 | — | report-only | [m] node1 run s27-main150m-smoke: unbiased pass@32 over 200 pinned file-split targets, variant `C1_quota_over_eligible`, 256+ per-draw-seeded draws; ever-solved 41. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `eval.pass128_file_main_c1` | 0.181525 | — | report-only | [m] node1 run s27-main150m-smoke: unbiased pass@128 over 200 pinned file-split targets, variant `C1_quota_over_eligible`, 256+ per-draw-seeded draws; ever-solved 41. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `eval.pass1_file_main` | 0.035469 | — | report-only | [m] node1 run s27-main150m-smoke: unbiased pass@1 over 200 pinned file-split targets, variant `baseline`, 256+ per-draw-seeded draws; ever-solved 39. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `eval.pass32_file_main` | 0.149085 | — | report-only | [m] node1 run s27-main150m-smoke: unbiased pass@32 over 200 pinned file-split targets, variant `baseline`, 256+ per-draw-seeded draws; ever-solved 39. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |
| `eval.pass128_file_main` | 0.18045 | — | report-only | [m] node1 run s27-main150m-smoke: unbiased pass@128 over 200 pinned file-split targets, variant `baseline`, 256+ per-draw-seeded draws; ever-solved 39. Verdict conflicts (side): 0. REPORT-ONLY: the rung's baseline record after ~1.2 epochs — the go/no-go reads the pointer and gold-control rows, not this one. | pass |

## Open gaps

- **GAP-RUNS-017** (major) blocks [] — A CANDIDATE WHOSE ELABORATION HANGS COSTS ITS WHOLE JOB'S VERDICTS, AND THE LOG SAYS ONLY '1 failed job(s)'. Found by [S27]'s own `eval.screen_protocol_pilot` row (199x256 against the pinned 200x256): the pilot smoke's target `RestrictedProduct.isUnit_of_eventually_isUnit` produced ZERO of its 512 verdicts because two model-emitted candidates (C1 variant, draws 21 and 30, each reproducibly hanging Lean solo; every other candidate verifies in seconds on a fresh session) raised through `verify_group`'s `check` and killed the job in `map_rounds` — verdicts are flushed per JOB, so 510 good verdicts died with the 2 bad candidates, twice (the campaign job at 2,145 s and a clean-room retry at 646 s ≈ 2 x the 300 s timeout). GAP-RUNS-014's RSS bound converts ITS class to verdicts ('a verdict, not a hole'); the timeout/crash class had no such conversion, and the failed-job branch printed no reason. FIX (same commit): `_VerifyRaised` — a verifier exception becomes a `status: 'verify-error'` VERDICT carrying the exception text, memoised per source so a dead session fails fast into the same branch; and the failed-job branch prints its error. The two wedge candidates are at `$data_root/data/s27_v1/retry-restricted.jsonl` (C1 draws 21/30); WHY a 1.2-epoch model's emission diverges the elaborator, and whether `lean_verifier`'s 300 s timeout leaves the session recoverable, are open questions under this id. The [S27] emit that caught this is the protocol row added by the 2026-08-17 gate review — without it the rung would have read green over 199 targets.

## Do not proceed if

> Any gated row above is red — this rung exists to be failable cheaply, and a red row here is the
> defect the ladder was built to catch, caught at ~1 GPU-hour instead of 3.96 days. Specifically:
> `ptr_gold_lo_main`/`ptr_gold_hi_main` violated means the main tier is STILL not reading pointer
> labels after the re-encode; `gold_control_min` violated means the eval's decode does not read the
> checkpoint's ids as the training data meant them; `loss_end_over_start_max` violated means the
> smoke never trained. Or the protocol is not the pre-registered one — `smoke_steps` = 3,125 (the
> maintainer's 200k-examples rung size) and a run capped elsewhere, or a main smoke whose
> `run.corpus_is_pinned_main` row shows corpus_v2's id (9831f3a0...), is the defect re-run, not the
> rung. The rungs above this one (pilot-40M and main-150M at 100 epochs, then the corpus_v3 pair)
> DO NOT START until this stage is green — the maintainer's 2026-08-16 go/no-go ladder decision —
> and each gets its own pre-registered block before its spend, this stage's shape again.
> `test_every_required_s27_measurement_has_the_emitter` is the producer guard (WR-91's lesson:
> declare a producer or do not declare the row — `scmd.report.cli s27-gate` is the producer).

## Tier budget violations

- lean: 895.1s > 720s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
