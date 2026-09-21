# S37 · runs (runs) — the twelve-arm pilot screen — the first sweep in this project whose cosine finishes

**Status: green** · evidence_id `366a1b4b2b685817` · git `7691a2d310d6` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: the twelve-arm pilot screen — the first sweep in this project whose cosine finishes

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 3519 | 0 | 5 | 0 | 814.6 |
| cpu | 254 | 0 | 0 | 0 | 1878.0 |
| measure | 32 | 0 | 0 | 0 | 82.5 |
| **total** | **3805** | **0** | 5 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.13.14 · Linux-7.0.0-31-generic-x86_64-with-glibc2.43
- pytest -q · 2891.3s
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
| `screen.arms_complete` | 12 | 12 | == | [m]: arms with `train_rc == 0` per seed {'s0': 12, 's3': 12, 's4': 12}; the reported value is the WORST seed, because a rule requiring sign agreement across seeds is only as complete as its thinnest one. | pass |
| `screen.seeds_complete` | 3 | 2 | >= | [m]: 3 seeds, one per card ({'s0': 'node1', 's3': 'ws-rtx5080-top', 's4': 'ws-rtx5080-top-gpu1'}). The round intended FIVE; `ws-rtx5080-bottom`'s two cards were withdrawn by the maintainer 2026-09-08 after three unclean crashes and zero completed arms. That is a hardware loss and the bar here is `[S30]`'s own two-seed minimum, NOT three chosen after the fact. | pass |
| `screen.schedule_completed` | True | True | == | [m]: every arm of every seed sets `optim.schedule_total_steps` equal to its own step budget, so each arm completes its OWN scaled-down cosine. This is THE repair that makes this screen readable — before it, `--steps` capped the run and not the schedule and every arm of every previous sweep finished at ≥99.98% of peak LR. Arms failing it: none. | pass |
| `screen.design_partitions_respected` | True | True | == | [m]: every delta is computed against a control resolved INSIDE the arm's own `design_sha` group. `design_sha` includes the shard and the corpus_id, so the `p_tac` arms on `corpus_v2s` form their own group with `ptac0` as its control; a delta across the boundary compares two populations and reads plausible while meaning nothing. Violations: none. | pass |
| `eval.heldout_nelbo_delta_drop01` | 0.000676 | None | report-only | [m] RETROSPECTIVE (the stanza postdates the screen): drop01 against its OWN control ctl, paired over the common-random-numbers chunk series, mean of 3 seeds ({'s0': -0.003174, 's3': 0.001993, 's4': 0.00321}). Sign agreement across all seeds: NO. Per-seed paired SE {'s0': 0.000277, 's3': 0.000241, 's4': 0.000285}. | pass |
| `eval.pointer_mrr_delta_drop01` | -0.005897 | None | report-only | [m] RETROSPECTIVE: drop01 against ctl, mean of 3 seeds ({'s0': -0.08924, 's3': 0.113989, 's4': -0.04244}), sign agreement NO. MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained MRR and lost proofs, and `[S37c]` tested the best MRR arm here and came back inconclusive. | pass |
| `eval.heldout_nelbo_delta_drop02` | 0.00411 | None | report-only | [m] RETROSPECTIVE (the stanza postdates the screen): drop02 against its OWN control ctl, paired over the common-random-numbers chunk series, mean of 3 seeds ({'s0': 0.000292, 's3': 0.004591, 's4': 0.007446}). Sign agreement across all seeds: YES. Per-seed paired SE {'s0': 0.000304, 's3': 0.000341, 's4': 0.000414}. | pass |
| `eval.pointer_mrr_delta_drop02` | -0.004525 | None | report-only | [m] RETROSPECTIVE: drop02 against ctl, mean of 3 seeds ({'s0': -0.094786, 's3': 0.020786, 's4': 0.060425}), sign agreement NO. MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained MRR and lost proofs, and `[S37c]` tested the best MRR arm here and came back inconclusive. | pass |
| `eval.heldout_nelbo_delta_lr1e3` | 0.020041 | None | report-only | [m] RETROSPECTIVE (the stanza postdates the screen): lr1e3 against its OWN control ctl, paired over the common-random-numbers chunk series, mean of 3 seeds ({'s0': 0.012385, 's3': 0.025524, 's4': 0.022215}). Sign agreement across all seeds: YES. Per-seed paired SE {'s0': 0.000613, 's3': 0.001118, 's4': 0.000978}. | pass |
| `eval.pointer_mrr_delta_lr1e3` | 0.004579 | None | report-only | [m] RETROSPECTIVE: lr1e3 against ctl, mean of 3 seeds ({'s0': -0.012613, 's3': 0.038226, 's4': -0.011877}), sign agreement NO. MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained MRR and lost proofs, and `[S37c]` tested the best MRR arm here and came back inconclusive. | pass |
| `eval.heldout_nelbo_delta_lr1e4` | 0.010646 | None | report-only | [m] RETROSPECTIVE (the stanza postdates the screen): lr1e4 against its OWN control ctl, paired over the common-random-numbers chunk series, mean of 3 seeds ({'s0': 0.007685, 's3': 0.011775, 's4': 0.012478}). Sign agreement across all seeds: YES. Per-seed paired SE {'s0': 0.000662, 's3': 0.00076, 's4': 0.000725}. | pass |
| `eval.pointer_mrr_delta_lr1e4` | -0.010947 | None | report-only | [m] RETROSPECTIVE: lr1e4 against ctl, mean of 3 seeds ({'s0': -0.068022, 's3': 0.013242, 's4': 0.021938}), sign agreement NO. MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained MRR and lost proofs, and `[S37c]` tested the best MRR arm here and came back inconclusive. | pass |
| `eval.heldout_nelbo_delta_lr6e4` | 0.010479 | None | report-only | [m] RETROSPECTIVE (the stanza postdates the screen): lr6e4 against its OWN control ctl, paired over the common-random-numbers chunk series, mean of 3 seeds ({'s0': 0.003938, 's3': 0.011692, 's4': 0.015808}). Sign agreement across all seeds: YES. Per-seed paired SE {'s0': 0.000336, 's3': 0.000513, 's4': 0.000687}. | pass |
| `eval.pointer_mrr_delta_lr6e4` | -0.020919 | None | report-only | [m] RETROSPECTIVE: lr6e4 against ctl, mean of 3 seeds ({'s0': -0.050224, 's3': 0.016483, 's4': -0.029016}), sign agreement NO. MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained MRR and lost proofs, and `[S37c]` tested the best MRR arm here and came back inconclusive. | pass |
| `eval.heldout_nelbo_delta_ptac50` | 0.029732 | None | report-only | [m] RETROSPECTIVE (the stanza postdates the screen): ptac50 against its OWN control ptac0, paired over the common-random-numbers chunk series, mean of 3 seeds ({'s0': 0.030274, 's3': 0.028553, 's4': 0.030371}). Sign agreement across all seeds: YES. Per-seed paired SE {'s0': 0.001379, 's3': 0.0012, 's4': 0.001276}. | pass |
| `eval.pointer_mrr_delta_ptac50` | 0.000517 | None | report-only | [m] RETROSPECTIVE: ptac50 against ptac0, mean of 3 seeds ({'s0': 0.018248, 's3': 0.007248, 's4': -0.023945}), sign agreement NO. MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained MRR and lost proofs, and `[S37c]` tested the best MRR arm here and came back inconclusive. | pass |
| `eval.heldout_nelbo_delta_ptraux` | -0.003083 | None | report-only | [m] RETROSPECTIVE (the stanza postdates the screen): ptraux against its OWN control ctl, paired over the common-random-numbers chunk series, mean of 3 seeds ({'s0': -0.005861, 's3': -0.002885, 's4': -0.000503}). Sign agreement across all seeds: YES — PROMOTED (negative on every seed). Per-seed paired SE {'s0': 0.000346, 's3': 0.000328, 's4': 0.000227}. | pass |
| `eval.pointer_mrr_delta_ptraux` | 0.173103 | None | report-only | [m] RETROSPECTIVE: ptraux against ctl, mean of 3 seeds ({'s0': 0.133502, 's3': 0.211703, 's4': 0.174103}), sign agreement YES. MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained MRR and lost proofs, and `[S37c]` tested the best MRR arm here and came back inconclusive. | pass |
| `eval.heldout_nelbo_delta_w2000b999` | -0.027016 | None | report-only | [m] RETROSPECTIVE (the stanza postdates the screen): w2000b999 against its OWN control ctl, paired over the common-random-numbers chunk series, mean of 3 seeds ({'s0': -0.030216, 's3': -0.027013, 's4': -0.02382}). Sign agreement across all seeds: YES — PROMOTED (negative on every seed). Per-seed paired SE {'s0': 0.001383, 's3': 0.001352, 's4': 0.001232}. | pass |
| `eval.pointer_mrr_delta_w2000b999` | -0.014611 | None | report-only | [m] RETROSPECTIVE: w2000b999 against ctl, mean of 3 seeds ({'s0': -0.0527, 's3': 0.02334, 's4': -0.014474}), sign agreement NO. MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained MRR and lost proofs, and `[S37c]` tested the best MRR arm here and came back inconclusive. | pass |
| `eval.heldout_nelbo_delta_w40b95` | -0.00103 | None | report-only | [m] RETROSPECTIVE (the stanza postdates the screen): w40b95 against its OWN control ctl, paired over the common-random-numbers chunk series, mean of 3 seeds ({'s0': -0.004455, 's3': 0.000529, 's4': 0.000837}). Sign agreement across all seeds: NO. Per-seed paired SE {'s0': 0.000336, 's3': 0.000268, 's4': 0.000275}. | pass |
| `eval.pointer_mrr_delta_w40b95` | 0.011224 | None | report-only | [m] RETROSPECTIVE: w40b95 against ctl, mean of 3 seeds ({'s0': -0.056725, 's3': 0.078388, 's4': 0.012009}), sign agreement NO. MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained MRR and lost proofs, and `[S37c]` tested the best MRR arm here and came back inconclusive. | pass |
| `eval.heldout_nelbo_delta_w40b999` | -0.020991 | None | report-only | [m] RETROSPECTIVE (the stanza postdates the screen): w40b999 against its OWN control ctl, paired over the common-random-numbers chunk series, mean of 3 seeds ({'s0': -0.024375, 's3': -0.021651, 's4': -0.016948}). Sign agreement across all seeds: YES — PROMOTED (negative on every seed). Per-seed paired SE {'s0': 0.001217, 's3': 0.001132, 's4': 0.001029}. | pass |
| `eval.pointer_mrr_delta_w40b999` | -0.011505 | None | report-only | [m] RETROSPECTIVE: w40b999 against ctl, mean of 3 seeds ({'s0': -0.035066, 's3': 0.034443, 's4': -0.033892}), sign agreement NO. MRR IS NOT PROVING: `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained MRR and lost proofs, and `[S37c]` tested the best MRR arm here and came back inconclusive. | pass |
| `screen.promoted_arms` | 3 | None | report-only | [m] RETROSPECTIVE: arms clearing `[S30]`'s rule — held-out NELBO below their own control with the sign agreeing across every seed: ['ptraux', 'w2000b999', 'w40b999']. The rule was fixed before the screen ran; this row is the count it produced, not a bound. | pass |
| `screen.ranking_emitted` | True | True | == | [m]: every complete arm of every seed carries the secondary ranking currency (pointer MRR) as well as the primary one. | pass |

## Do not proceed if

> THIS STANZA POSTDATES ITS SCREEN AND IS NOT A PRE-REGISTRATION, same as `[S38]`'s and for the same
> reason. The arms ran 2026-09-07 to 2026-09-10; this block was written 2026-09-11 with every delta on
> disk. NO THRESHOLD HERE BOUNDS A DELTA and none may be added later against these artifacts (WR-20).
> What IS pre-registered — and was, before any arm launched — is the SELECTION RULE, and it is
> `[S30]`'s, reused unchanged: an arm is promoted only if its held-out NELBO is below its own
> control's with the SIGN AGREEING ACROSS EVERY SEED. `screen.promoted_arms` reports the count that
> rule produced; it is not a bar.
> 
> WHY THIS SCREEN CAN BE BELIEVED AND ITS PREDECESSORS CANNOT. `--steps N` capped the RUN and did not
> cap the COSINE, so every arm of every previous LR/warmup sweep in this project finished at ≥99.98%
> of peak LR — a comparison between models that had not annealed. `optim.schedule_total_steps`
> (`scmd/train/loop.py:295`, GAP-RUNS-019) is the repair and this is its first use outside the sweep
> driver. `screen.schedule_completed` is the row that says every arm actually used it, because a
> repair that ships and is not passed is indistinguishable from no repair.
> 
> AND WHY IT IS AT PILOT TIER AT 3x THE COST. A micro-tier screen does not transfer: at pilot scale
> the gains shrink ~3.5x and the ranking INVERTS (`doc/ceiling-review-2026-09.md`). The cheap screen
> was available and would have chosen the wrong arm.
> 
> THE DESIGN PARTITION IS A CORRECTNESS CONDITION, NOT A PRESENTATION CHOICE. `design_sha`
> (`scmd/eval/heldout.py:194`) is `rows · chunks · t_grid · epoch · run_seed · arm · shard ·
> corpus_id`, and it includes the SHARD. The `p_tac` arms train on `corpus_v2s` — corpus_v2 with
> spans — so their in-loop held-out losses are computed over a different design and are not
> comparable to the other ten arms' at all. `ptac0` exists as their own control for exactly this
> reason. A delta across the boundary reads plausible and means nothing: I computed `ptac50` against
> `ctl` before noticing (+0.029786 against the correct +0.029732 — close enough to pass a smell test,
> which is the hazard). `screen.design_partitions_respected` is the row that refuses it.
> 
> THE SEEDS ARE THREE AND WERE MEANT TO BE FIVE, AND THAT IS A HARDWARE LOSS REPORTED AS ONE.
> `ws-rtx5080-bottom`'s two cards were withdrawn by the maintainer on 2026-09-08: the box crashed
> uncleanly three times in the round's first four hours and completed ZERO of its twelve arms across
> three launches, while the identical `ws-rtx5080-top` cards ran continuously. `screen_seeds_min` is
> `[S30]`'s own two-seed minimum, NOT three chosen after the loss. One seed per card is why the loss
> is clean: two whole seeds are absent rather than every contrast being half-missing.
> 
> WHAT WOULD INVALIDATE THE READING. An arm short of `screen_arms`: the rule needs every arm on every
> seed, and a missing arm on one seed makes that arm a one-seed result under a rule that requires
> agreement. `screen.schedule_completed` false: the ranking is then between un-annealed models and is
> the defect this whole screen exists to correct. `screen.design_partitions_respected` false: at least
> one delta compares two populations. Fewer than `screen_seeds_min` seeds: the promotion rule cannot
> fire at all and the screen ranks nothing.
> 
> AND ONE THING THIS STAGE MAY NOT BE READ AS SAYING. Pointer MRR is a ranking currency and is NOT
> proving. `doc/ceiling-review-2026-09.md` §3.4 records three arms that gained held-out MRR and lost
> proofs on the informative complement; `[S37c]` tested this screen's best MRR arm directly and came
> back INCONCLUSIVE (`doc/s37c-ptraux-conversion-2026-09-11.md`). No `eval.pointer_mrr_delta_*` row
> here authorises a spend on its own.

## Tier budget violations

- unit: 814.9s > 90s budget
- cpu: 1878.1s > 300s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
