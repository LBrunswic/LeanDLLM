# S18 · runs (runs) — main-150M, 100 epochs, EMA, full eval

**Status: RED** · evidence_id `004e28971dfefb36` · git `99451ca9c3b9` (parent of the commit carrying this report)

Plan item: main-150M, 100 epochs, EMA, full eval

## Why not green

- measurement run.peak_vram_gb failed: 14.20573952 vs 13.87 (tol <=)
- 1 required measurement(s) not reported: ['eval.pass1_novel_premises']. gates.toml declares them for this stage, so the stage is INCOMPLETE until they are measured.

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 3092 | 0 | 5 | 0 | 94.5 |
| cpu | 236 | 0 | 0 | 0 | 44.4 |
| lean | 129 | 0 | 1 | 0 | 888.3 |
| gpu | 10 | 0 | 1 | 0 | 72.0 |
| gpu24 | 6 | 0 | 0 | 0 | 180.2 |
| measure | 25 | 0 | 0 | 0 | 11.7 |
| **total** | **3498** | **0** | 7 | 0 | |

Required tiers (gates.toml): `['all']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'lean', 'gpu', 'gpu24', 'measure']` (declared `['unit', 'cpu', 'lean', 'gpu', 'gpu24', 'measure']`)
- python 3.13.14 · Linux-7.0.0-29-generic-x86_64-with-glibc2.43
- pytest -q · 1362.7s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 2.69s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- gpu: NVIDIA GeForce RTX 4090 · 25.28 GB · 151.1 TFLOPS bf16 4096² · torch 2.10.0+cu128+cu12.8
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
| `run.epochs_per_day` | 26.09253965430428 | 25.28 | ±10% | [m] node1 run s18-main150m: 99 complete epochs (1-99, 2638 steps each) in 327817.8 s. Epoch 0 dropped (compile warm-up) and short epochs none dropped — `s16.epoch_rate`, the same window rule [S16] used. The pin is [d] from S9's 161.995 ms over the 168,807-row hold-out | pass |
| `run.peak_vram_gb` | 14.20573952 | 13.87 | <= | [m] node1 run s18-main150m: `torch.cuda.max_memory_allocated` high-water mark over 263800 logged steps. The bar is the bench figure (12.609, forward+backward only) x 1.10; a training step also holds Adam's two moments and the EMA shadow (~1.74 GB at 145.35M params), which the bench never allocates. GAP-RUNS-015 (reports/gaps/S18.json): the threshold is NOT moved after the run and this row ships RED — the derivation is owed to the NEXT pin, not this one | fail |
| `run.ptr_frac_gold_report_only` | 0.0 | — | report-only | [m] node1 run s18-main150m: fraction of scored positions whose GOLD label is a pointer, as the training loop counted them against the MODEL's vocab_size (`_pointer_counts`). ZERO: the run never recognised a pointer label — GAP-RUNS-016 (reports/gaps/S18.json): the MAIN tier's vocab_size 32,768 read corpus_v2's `16384 + slot` labels as ordinary tokens for the whole run. The pilot arm's rate is 0.0059. | pass |
| `run.ptr_frac_pred_report_only` | 0.0 | — | report-only | [m] node1 run s18-main150m: fraction of scored positions whose argmax is a pointer (R9). `[S16]` gated this row against x[0.2, 5] of the arm's gold rate and, with no gold rate, against `[S9]`'s init band [2e-4, 0.30] — 0.00e+00 sits BELOW that band, which is the reading a gated row would have given at step 1. | pass |
| `eval.pass1_file` | 0.000937 | — | report-only | [m] node1 run s18-main150m: unbiased pass@1 over 200 `file`-split held-out targets x 64 per-draw-seeded draws of the pre-registered probe sampler (`baseline`: ConfidenceSampler 32 steps, T 0.7 — the `PROBE` protocol every committed pass@1 used), Lean-verified through `verify_pool` (8 workers); 4 targets ever solved. REQUIRED by [S18] and REPORT-ONLY in verdict: [S18.thresholds] pre-registers no bound for it and this emitter invents none. Verdict conflicts: 0. Beside it, the pilot-40M SCMD arm on the same targets: 0.101387 (tests/fixtures/scmd_passk256.json, s17-pilot40m-scmd step 263,800, 256 draws). | pass |
| `eval.pass8_file_c1` | 0.012853 | — | report-only | [m] node1 run s18-main150m: unbiased pass@8 over 200 targets, variant `C1_quota_over_eligible`, 64+ draws each; ever-solved 4. Pilot-40M SCMD, same targets: 0.202363. | pass |
| `eval.pass32_file_c1` | 0.01744 | — | report-only | [m] node1 run s18-main150m: unbiased pass@32 over 200 targets, variant `C1_quota_over_eligible`, 64+ draws each; ever-solved 4. Pilot-40M SCMD, same targets: 0.245224. THE 2026-08-09 RANKING KEY (verified pass@32+), reported beside [S18]'s pass@1 and never in its place. | pass |
| `eval.pass32_file_complement_c1` | 0.010204 | — | report-only | [m] node1 run s18-main150m: unbiased pass@32 over 147 of the 147 targets no constant tactic reaches (tests/fixtures/ambient_baseline.json), variant `C1_quota_over_eligible`; ever-solved 2. THE PRE-REGISTERED PRIMARY KEY (tests/fixtures/main150m_eval_prereg.json): where a model's own contribution lives. | pass |
| `eval.pass32_file_reachable_c1` | 0.037508 | — | report-only | [m] node1 run s18-main150m: unbiased pass@32 over 53 of the 53 GAP-M7-007 targets `by aesop`/`simp`/… close (tests/fixtures/ambient_baseline.json), variant `C1_quota_over_eligible`; ever-solved 2. | pass |
| `eval.pass8_file` | 0.006119 | — | report-only | [m] node1 run s18-main150m: unbiased pass@8 over 200 targets, variant `baseline`, 64+ draws each; ever-solved 4. Pilot-40M SCMD, same targets: 0.147988. | pass |
| `eval.pass32_file` | 0.015013 | — | report-only | [m] node1 run s18-main150m: unbiased pass@32 over 200 targets, variant `baseline`, 64+ draws each; ever-solved 4. Pilot-40M SCMD, same targets: 0.181932. | pass |
| `eval.pass32_file_complement` | 0.003401 | — | report-only | [m] node1 run s18-main150m: unbiased pass@32 over 147 of the 147 targets no constant tactic reaches (tests/fixtures/ambient_baseline.json), variant `baseline`; ever-solved 1. | pass |
| `eval.pass32_file_reachable` | 0.047217 | — | report-only | [m] node1 run s18-main150m: unbiased pass@32 over 53 of the 53 GAP-M7-007 targets `by aesop`/`simp`/… close (tests/fixtures/ambient_baseline.json), variant `baseline`; ever-solved 3. | pass |
| `eval.leanhammer_calibration_report_only` | 0.43 | — | report-only | LeanHammer given ground-truth premises (zhu2025premise) — CALIBRATION ONLY, never a pass/fail, and it travels with §9's two qualifications: it is a reported UPPER BOUND rather than a realised score (realised 33.3% / 37.3%), and its premise sets are kernel-level while SCMD's are source-level (R7: a `simp` proof naming zero premises consumes 16 constants). A pass@1 beside 43.0% without both sentences is a comparison the evidence does not support (plan/P9-main/objective.md) | pass |
| `run.heldout_loss_union_terminal` | 0.257151 | — | report-only | [m] node1 run s18-main150m: held-out masked-diffusion NELBO at step 263800 over 24029 held-out rows (file 0.17888 / novel_premises 0.36622 / temporal 0.22629), `tools/measure/heldout_loss.py --draws 2 --micro-batch 16`, the estimator doc/heldout-curves.md used for the pilot. Best retained checkpoint: step 197850 at 0.245520 over 20 checkpoints | pass |
| `eval.gold_control_pass1_report_only` | 0.915 | — | report-only | [m] node1: `s16-pass1 --gold-control` under configs/main150m.toml — the gold proof substituted for the sampler's output through the identical path, 366/400 verified over 200 targets. Anything below 1.000000 is a harness defect and every pass@k above is unreadable until it is explained (the pre-registration's first falsification clause) | pass |

## Open gaps

- **GAP-RUNS-015** (major) blocks [] — `[S18].peak_vram_gb_max = 13.870` IS EXCEEDED BY THE RUN IT GATES, AND THE PIN IS STRUCTURALLY UNABLE TO BE RIGHT: it derives a TRAINING peak from a pass that never allocates optimizer state. The threshold is `model.main_peak_vram_gb` (12.609) x 1.10, and 12.609 comes from `scmd.model.cli throughput`, which times forward+backward on a model and nothing else. A real run adds Adam's two moment buffers (2 x 145,353,217 x 4 B = **1.163 GB**) and the EMA shadow weights (**0.581 GB**) -- 1.744 GB of state the bench cannot see. 12.609 + ~1.56 = 14.17, and `s18-main150m` reports `vram_peak_gb` **14.1686** at epoch 1 rising to **14.1899** by epoch 6, so the omitted term accounts for the overrun to three digits. This is `[S18].do_not_proceed_if`'s second limb ('`peak_vram_gb_max` exceeded') firing on its own terms. THE OTHER TWO LIMBS PASS AND ARE NOT AT ISSUE: `epochs_per_day` measured 25.082 against 25.28 +/-10% = [22.752, 27.808], and loss fell 1.3508 -> 0.2467 by epoch 6, so the 'not decreasing by `n_epochs_check` = 5' limb has passed and can no longer fire. THE PILOT ESCAPED THE SAME DEFECT ONLY BY ARITHMETIC: at 47.2M parameters the identical omitted term is ~0.57 GB, which fits inside `[S16]`'s margin, so `[S16]` passing is not evidence that its derivation is sound either.
- **GAP-RUNS-016** (major) blocks [] — MAIN-150M TRAINED FOR 263,800 STEPS WITHOUT SEEING A SINGLE POINTER LABEL, AND NOTHING WAS BUILT TO NOTICE. `configs/main150m.toml` sets `tokenizer = "ms32k"` (§8.1's pairing) and the MAIN tier's model is `ScmdConfig.vocab_size = 32768`; the only shard the run could read, corpus_v2, is ms16k-encoded (`manifest.tokenizer_id 20a1bae6…`, `geometry.vocab_size 16384`) and its dep-indexed pointer labels are `16384 + slot`. Nothing compares a run's tokenizer or model vocab to the shard's manifest: `ShardGeometry.assert_current` compares every geometry field EXCEPT `vocab_size` (it constructs the expected geometry from the shard's own), and `ShardSource.from_host` reads `spec.tokenizer` without looking at `manifest.tokenizer_id`. So `split_ptr_in_ids(y_noisy, 32768, 64)` embedded every pointer id as a vocabulary token on input, the joint loss trained vocabulary rows 16384..16447 as targets on output, and the store recorded it in plain sight: `ptr_frac_gold` mean **0.0** and `ptr_frac_pred` **2e-5** over the whole run, against the pilot's 0.0059 / 0.0047. Because the slot order is a fresh uniform permutation every epoch (`assemble.py`), a vocabulary row for 'slot k' carries no information about which premise sits there — the run could not learn premise selection at all, and the pointer head (§5.3) received only negative gradient. FOUND by the evaluation campaign's own gold-control (queue A, 2026-08-16 14:00Z): the gold proof through the eval path under `main150m.toml` verified at **0.30** (120/400; 76 inadmissible, 202 incorrect — every premise-citing proof rendered its pointer ids as ms32k token strings) against the harness's known ceiling of ~0.915 (S16, GAP-RUNS-005); decoded under the shard's convention (`configs/main150m-eval-shardvocab.toml`, tokenizer the only changed field, ms32k ⊃ ms16k id-for-id) the same control read 0.909–0.919 through 176/200 targets. The harness is sound; the run is pointer-blind. Two things compounded it: `[S18]` requires no `run.ptr_frac_pred` row ([S16] does, and its fallback band [2e-4, 0.30] would have FAILED at 2e-5), and no real-shard smoke was ever run at the MAIN tier before the 3.96-day spend — S9/S11/S12 exercised the tier on synthetic sources, which is the S16 lesson ("a synthetic test source can hide an entire module's data contract") one tier up.

## Do not proceed if

> This stage is authorised by the 2026-08-11 executive decision (the retirement block above `[S17]`,
> pre-registration table row 16). The original limb read "S17 did not pass — the four R4 conditions
> pinned by `test_the_r4_gate_encodes_all_four_conditions`. No exceptions" — that limb is REPLACED
> by the decision; the four conditions stay pinned by that same test but no longer gate this spend.
> What still stops it: `epochs_per_day` outside its ±10% band, `peak_vram_gb_max` exceeded, or loss
> not decreasing by epoch 5 (`[S16]`'s clause shape). Sequencing, per the decision's priority order:
> this run is PRIORITY 3 and starts only after the corpus_v3 pilot (priority 1) completes on the
> card. SEQUENCING LIMB REVERSED (maintainer, 2026-08-12) — pre-registration table row 18. This run
> may start while P10's corpus_v3 freeze is still being built, because the freeze is CPU/REPL work
> and does not contend for the card (S12's core split), and the card was otherwise idle. The
> original sentence is kept above unedited because it is the thing that was changed. The PRIORITY
> ORDER ITSELF IS NOT REVOKED and the cost is stated rather than absorbed: the priority-1 corpus_v3
> pilot now waits behind this run's ~4 days. The three MEASUREMENT limbs above are untouched, and
> the two that can be read before the spend were read before it: 25.18 epochs/day against
> [22.752, 27.808] and 12.611 GB against 13.870 [m] node1 2026-08-12. This is the 3.96-day spend (calendar history kept: "2.4 days" was the `Lp = 32` figure for
> main-150M and is now the PILOT's; 6.19 days was the unoptimised `Lp = 80` figure; 4.52 days the
> adopted stack at 22.13 epochs/day; 3.96 days at 25.28 over the 168,807-row hold-out).

## Tier budget violations

- unit: 94.7s > 90s budget
- lean: 888.3s > 720s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
