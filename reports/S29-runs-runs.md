# S29 · runs (runs) — GAP-RUNS-016 correction ladder, rung 3 — main-150M on corpus_v2_ms32k, 100 epochs: the corrected spend

**Status: green** · evidence_id `b1e3c0965a0d49c2` · git `19a204f70c96` (parent of the commit carrying this report)

Plan item: GAP-RUNS-016 correction ladder, rung 3 — main-150M on corpus_v2_ms32k, 100 epochs: the corrected spend

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 3092 | 0 | 5 | 0 | 89.4 |
| cpu | 236 | 0 | 0 | 0 | 36.1 |
| lean | 129 | 0 | 1 | 0 | 889.7 |
| gpu | 10 | 0 | 1 | 0 | 72.3 |
| gpu24 | 6 | 0 | 0 | 0 | 179.0 |
| measure | 25 | 0 | 0 | 0 | 11.8 |
| **total** | **3498** | **0** | 7 | 0 | |

Required tiers (gates.toml): `['all']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'lean', 'gpu', 'gpu24', 'measure']` (declared `['unit', 'cpu', 'lean', 'gpu', 'gpu24', 'measure']`)
- python 3.13.14 · Linux-7.0.0-29-generic-x86_64-with-glibc2.43
- pytest -q · 1349.1s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 2.7s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- gpu: NVIDIA GeForce RTX 4090 · 25.28 GB · 152.0 TFLOPS bf16 4096² · torch 2.10.0+cu128+cu12.8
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
| `run.epochs_per_day` | 26.15447959243883 | 26.02 | ±10% | [m] node1 run s29-main150m: 99 complete epochs in 327041.5 s, epoch 0 dropped — `s16.epoch_rate`, the same window rule every run stage uses. | pass |
| `run.peak_vram_gb` | 14.20891648 | 14.5 | <= | [m] node1 run s29-main150m: `torch.cuda.max_memory_allocated` high-water mark over 264400 logged steps. The pin's basis is in the [S29] block — a fresh pre-registration, never [S18]'s bar moved after its measurement. | pass |
| `run.ptr_frac_gold` | 0.00547967201908092 | [0.001154, 0.028845] | in | [m] node1 run s29-main150m: mean gold-pointer fraction over the whole run, as the loop charged it against the model's vocab — banded x[0.2, 5] of the shard's own predicted rate, [S27]'s rule at 100-epoch length. | pass |
| `run.ptr_frac_pred` | 0.004427855885843674 | [0.00109593, 0.0273984] | in | [m] node1 run s29-main150m: mean predicted-pointer fraction (R9). Band: x[0.2, 5] of the run's own gold rate. | pass |
| `run.corpus_is_pinned` | 37a4dffa1fb8eb4e | 37a4dffa1fb8eb4e | == | [m] node1 run s29-main150m: the store's corpus_id against the stage's pre-registered shard. | pass |
| `eval.gold_control` | 0.92 | 0.9 | >= | [m] node1: gold proofs decoded through the run's own config and Lean-verified (368/400); harness ceiling 0.915. | pass |
| `shard.sibling_text_identity` | 0 | 0 | <= | [m] node1: corpus_v2ref vs corpus_v2_ms32k decoded field-by-field over 192829 common decls — 802336 byte-equal, 13068 truncation-prefix (ms16k's token budget cuts first, the one legitimate divergence), 0 mismatched. Until this row, 'the sibling is the same corpus in another vocabulary' was held only by build provenance; `tools/measure/sibling_text_identity.py` is the producer. | pass |
| `eval.pass1_file_c1` | 0.154102 | — | report-only | [m] node1 run s29-main150m: unbiased pass@1 over 200 pinned file-split targets, variant `C1_quota_over_eligible`, 256+ per-draw-seeded draws; ever-solved 58. Verdict conflicts: 0. | pass |
| `eval.pass32_file_c1` | 0.256415 | — | report-only | [m] node1 run s29-main150m: unbiased pass@32 over 200 pinned file-split targets, variant `C1_quota_over_eligible`, 256+ per-draw-seeded draws; ever-solved 58. Verdict conflicts: 0. THE 2026-08-09 RANKING KEY (verified pass@32+). | pass |
| `eval.pass128_file_c1` | 0.276159 | — | report-only | [m] node1 run s29-main150m: unbiased pass@128 over 200 pinned file-split targets, variant `C1_quota_over_eligible`, 256+ per-draw-seeded draws; ever-solved 58. Verdict conflicts: 0. | pass |
| `eval.pass1_file` | 0.102246 | — | report-only | [m] node1 run s29-main150m: unbiased pass@1 over 200 pinned file-split targets, variant `baseline`, 256+ per-draw-seeded draws; ever-solved 49. Verdict conflicts: 0. | pass |
| `eval.pass32_file` | 0.196915 | — | report-only | [m] node1 run s29-main150m: unbiased pass@32 over 200 pinned file-split targets, variant `baseline`, 256+ per-draw-seeded draws; ever-solved 49. Verdict conflicts: 0. | pass |
| `eval.pass128_file` | 0.228102 | — | report-only | [m] node1 run s29-main150m: unbiased pass@128 over 200 pinned file-split targets, variant `baseline`, 256+ per-draw-seeded draws; ever-solved 49. Verdict conflicts: 0. | pass |

## Open gaps

- **GAP-RUNS-023** (major) blocks [] — THE PRE-REGISTERED PRIMARY KEY WAS EMITTED FOR s18 AND SILENTLY OMITTED FOR s29. `tests/fixtures/main150m_eval_prereg.json` names 'C1 verified pass@32 on the AMBIENT-COMPLEMENT stratum' as `ranking_key.primary`, and `reports/S18-runs-runs.md` carries it (`eval.pass32_file_complement_c1`, called THE PRE-REGISTERED PRIMARY KEY in its own row prose) — but `[S29].required_measurements` declares no complement/reachable key, no strata job existed in the s29 queue, and the committed S29 report scores the main-tier model on the aggregate alone. The aggregate is the one number the ambient floor inflates: recomputed from the committed verdicts (2026-08-22, `tools/measure/passk_strata.py`, the s29 aggregate reproducing the committed `eval.pass32_file_c1 = 0.256415` exactly first), the primary key reads pilot 0.102709 vs main 0.103966 — +0.19 targets of 147 for 3.08x the parameters — while the +1.1 pp aggregate delta sits inside the reachable-53, the stratum a zero-parameter tactic closes at 1.000. The prereg's own P2 branch ('the gain is inside the reachable-53 — a larger model learning the default simp set's reach faster is not learning to prove; report it as such') fired and no committed row said so.
- **GAP-RUNS-024** (major) blocks [] — NO HELD-OUT LOSS EXISTS FOR s29 AT ANY STEP, so 'was the terminal checkpoint past its optimum' — the one question that decides whether the 3.82-day spend was scored at the wrong epoch — is unanswerable from the committed record. The run retains 80 checkpoints (epochs 1-16 and 37-100; 17-36 are a permanent `retain=64`/`pin_first=16` hole) and `tools/measure/heldout_loss.py` prices the full ladder at ~8-10 h, yet neither the s29 queue nor `[S29].required_measurements` carries any held-out row. The precedent says the risk is real: s18's 20-checkpoint subset bottoms at epoch 75 and rises monotonically for 25 epochs (slope +5.60e-4/ep, t=+20.9, R^2 0.995 — 4.5x the pilot's late slope), and every pass@k this project has ever drawn came from a TERMINAL EMA checkpoint. Two cautions bind any reading of the ladder once it exists (2026-08-22 code review, both CONFIRMED): the epoch-1/2 EMA is 7.1%/0.5% random init (no bias correction), and the NELBO level is not unit-comparable to the pilot's (ms32k vs ms16k entropy ceiling and live/pad mix) — the ladder locates s29's optimum, it cannot rank the tiers.

## Do not proceed if

> [S28] has not emitted green — the reproduction control precedes the 3.96-day spend, per the
> ladder's order; `pass128_baseline_lo` there is the instrument. THAT LIMB IS DEFERRED BY THE
> MAINTAINER, 2026-08-17 (pre-registration table row 26), in their words: "redoing the pilot on v2
> is not priority and can be done on v3. the priority is main on corpus v2." [S28] is deferred, not
> retired: its queue and bands stand committed and un-run, and the reproduction-control function
> moves to the corpus_v3 pilot, where a fresh 100-epoch pilot run is owed anyway. What this spend
> loses without the control is stated rather than absorbed: if this stage's terminal pass@k
> surprises, no same-code pilot run exists to separate "the guarded code changed the model" from
> "the main tier is different" — the nearest controls are s17 (pre-guard code) and the S27 smoke
> pair, and [S27] emitted GREEN on all 26 rows before this launch. The remaining limbs stand
> unchanged: loss not decreasing by
> epoch 5 (`epochs_per_day` is the rate the check reads against). Or the run is not the
> pre-registered one: `shard_corpus_id` must be corpus_v2_ms32k's — a main run whose corpus_id is
> 9831f3a0... is s18-main150m again, and `check_shard_vocab_contract` refuses it before this clause
> can. This stage REPLACES s18-main150m as the main-tier evidence; its pass@k carries NO success
> bar ([S24]'s design: the first main-tier model that ever read its pointer labels has no honest
> prior, and the deliverable is the measured number beside the pilot's, whichever value it lands).

## Tier budget violations

- lean: 889.7s > 720s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
