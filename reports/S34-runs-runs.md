# S34 · runs (runs) — the dual pointer key — the readout screen on the borrowed card, and what it may promote

**Status: INCOMPLETE** · evidence_id `6245ccea5aaa44ef` · git `7f98d1805b5c` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: the dual pointer key — the readout screen on the borrowed card, and what it may promote

## Why not green

- 1 required measurement(s) not reported: ['eval.pointer_mrr_delta_cdepthranddual']. gates.toml declares them for this stage, so the stage is INCOMPLETE until they are measured.

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 3376 | 0 | 5 | 0 | 90.2 |
| cpu | 245 | 0 | 0 | 0 | 35.5 |
| measure | 30 | 0 | 0 | 0 | 11.7 |
| **total** | **3651** | **0** | 5 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.13.14 · Linux-7.0.0-30-generic-x86_64-with-glibc2.43
- pytest -q · 159.8s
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
| `tok.sig_marker_slot_survival` | 0.9693645762057039 | 0.95 | >= | [m] node1: worst per-SLOT marker survival over the built sig shards ({'corpus_v2_ms16ks_cdepth': 0.969367842055992, 'corpus_v2_ms16ks_cdepthground': 0.969367842055992, 'corpus_v2_ms16ks_cdepthrand': 0.969367842055992, 'corpus_v2_ms16ks_d8': 0.9693645762057039, 'corpus_v2_ms16ks_tele': 0.9693645762057039}); the loss is entirely slots whose text alone reached the budget (survival below budget {'corpus_v2_ms16ks_cdepth': 1.0, 'corpus_v2_ms16ks_cdepthground': 1.0, 'corpus_v2_ms16ks_cdepthrand': 1.0, 'corpus_v2_ms16ks_d8': 1.0, 'corpus_v2_ms16ks_tele': 1.0}), no slot carries two markers, and within a build the missing SET is identical across families (worst overlap 1.0). | pass |
| `model.perm_equivariance_gnn` | 1.1680416119138523e-15 | 1e-11 | <= | [m] node1: worst fp64 relabeling-equivariance error over ['perm_gnn', 'small_dual', 'small_gnn', 'small_sig'] — slots AND slot_adj/slot_sig permuted together, [S9]'s sweep with the graph-tier bar ([S30.thresholds]'s stated basis). | pass |
| `model.pad_slot_inert_gnn` | 9.800445804383404e-16 | 1e-11 | <= | [m] node1: K_eff=5 padded to K_MAX vs alone, fp64, worst over the graph test tiers — GAP-M3-001's number with the channels tightened alongside the slots. | pass |
| `model.expected_params_variants` | 0 | 0 | == | [m] node1: built-vs-formula mismatches over 10 variant tiers (small tiers built, large tiers formula-positive + unit-battery asserted). | pass |
| `screen.arms_complete` | 6 | 6 | == | [m] jiaming-US-Desktop-Infinite-RS: arms with rc 0 at 25000 steps (['s34-ctl', 's34-d8-tok', 's34-d8-dual', 's34-cdepth-tok', 's34-cdepth-dual', 's34-cdepthrand-dual']). | pass |
| `screen.ranking_emitted` | True | True | == | [m]: every complete arm carries the ranking currency (pointer_mrr_heldout); 6 of 6 arms scored. | pass |
| `eval.pointer_mrr_delta_d8dual` | 0.077761 | None | report-only | [m] jiaming-US-Desktop-Infinite-RS sweep-s34_screen-s34-d8-dual vs ITS OWN TWIN sweep-s34_screen-s34-d8-tok: paired bootstrap over 3080 held-out declarations scored by both, 95% CI [+0.070127, +0.085403], excludes zero; zero-gold rows excluded (0.248047 arm / 0.248047 twin); design f4bd63a87fc09d3e. | pass |
| `eval.pointer_mrr_delta_cdepthdual` | 0.114515 | None | report-only | [m] jiaming-US-Desktop-Infinite-RS sweep-s34_screen-s34-cdepth-dual vs ITS OWN TWIN sweep-s34_screen-s34-cdepth-tok: paired bootstrap over 3057 held-out declarations scored by both, 95% CI [+0.105844, +0.123421], excludes zero; zero-gold rows excluded (0.253662 arm / 0.253662 twin); design 2185c9a4ebd75ce8. | pass |

## Do not proceed if

> WHAT THIS STAGE IS. GraphTokennizer's v5 campaign measured that a structural channel APPENDED to a
> premise and pooled with its text is averaged away — the appended arm LOSES (-0.0085 MRR) while the
> same symbols given their own pooled vector WIN (+0.0280/+0.0333 against a NULL-CHANNEL arm, the
> architecture control +0.0286/+0.0302, three seeds, both folds, Holm-rejected). SCMD's sig arms are
> the appended form, at 28.9% (d8) to 47.0% (tele) of a slot's tokens. This stage asks whether the
> readout transfers to SCMD's scale, corpus and objective BEFORE any 100-epoch slot is spent on it,
> and its whole design is that the cheap answer comes first.
> 
> THE MARKER MUST SURVIVE. `tok.sig_marker_slot_survival` below `sig_marker_slot_survival_min` means
> the channel is silently absent on more slots than `sig_coverage_min` accepts for the same stated
> reason — an unbalanced channel — and the repair is a shard rebuild that writes the suffix FIRST,
> never a patch in a model that cannot see why a marker is missing. Measured 0.9694 before this
> stanza existed; the bar is `sig_coverage_min`'s value, not that number rounded down.
> 
> THE ARMS AND THEIR TWINS DRAW ON ONE CARD OR THE DELTAS ARE VOID. GAP-M7-008 measured host
> nondeterminism flipping 11 of 200 targets on an IDENTICAL checkpoint, and `[S31]` voids any
> comparison drawn across hosts. node1's card left the bus 2026-08-24, `[S33]`'s half-run screen sits
> on `ws-rtx5080-bottom`, and this screen runs on `ws-rtx4090`: its control and its single-stream
> twins are RE-RUN there rather than read across, which is what the sixth arm buys. No throughput,
> MFU, epochs/day or peak-VRAM row is required, gated or quoted here — `required_tiers` declares no
> `gpu24` for that reason, and every such figure would be a number about someone else's card.
> 
> THE SCREEN IS [S30]'s INSTRUMENT, UNCHANGED: `screen_arms` arms at equal `screen_steps` on the micro
> tier, ranked on `screen_ranking_key`, the sign required to agree across `screen_seed_confirm` seeds.
> A screen whose control ranks at or below the analytic random floor has failed as an instrument and
> ranks nothing.
> 
> THE PROMOTION RULE, FIXED HERE AND BEFORE ANY ARM DRAWS. A dual arm may take a 100-epoch pilot slot
> only if it beats ITS OWN single-stream twin — `d8-dual` over `d8-tok`, `cdepth-dual` over
> `cdepth-tok` — on `eval.pointer_mrr_delta_*` with the sign agreeing across both seeds. Not "beats
> the control": a channel arm beats the control for having a channel, which `[S33]`'s own screen
> already shows (`s33-ctl` 0.1378 against `s33-d8` 0.1751 at 25k steps, ws-rtx5080-bottom), and that
> number says nothing about the READOUT. The channel contrast is `cdepth-dual` over
> `cdepthrand-dual`, which is the claim that the second stream carries WHICH constants rather than
> HOW MANY atoms; it is reported beside, and a dual arm that beats its twin while failing it is
> promoted with that failure named in the report.
> 
> THE HONEST NEGATIVE EXIT, stated so it cannot be renegotiated later: if NEITHER dual arm beats its
> own twin across both seeds, the proxy did not transfer, the finding IS the report, and no 100-epoch
> slot is spent. That outcome costs six micro arms and is the entire reason this stage exists rather
> than two pilots.
> 
> AND IT IS NOT AN [S31] ARM. `[S31]` authorises three 100-epoch arms only after `[S30]` green,
> `[S28]` green and its amendment pins; SCOREBOARD.md carries no S28/S30/S31 row at all, so nothing
> here fills one of those slots and no `[S31]` row may be read from this stage's numbers.

## Tier budget violations

- unit: 90.4s > 90s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
