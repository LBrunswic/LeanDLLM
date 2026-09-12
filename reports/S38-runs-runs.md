# S38 · runs (runs) — the attribution campaign — what the headline is made of, and what moving |BASE| does to it

**Status: green** · evidence_id `7afe72f080f1fe93` · git `7691a2d310d6` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: the attribution campaign — what the headline is made of, and what moving |BASE| does to it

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
| `eval.s38_ablation_arms_complete` | 3 | 3 | == | [m] node1: §9 ablation arms with a joined heldout600 verdict set (['deps_removed', 'gold_only', 'headline']), all three drawn on ONE card per GAP-M7-008 and verified deterministically. | pass |
| `eval.s38b_dose_arms_complete` | 4 | 4 | == | [m] node1: |BASE| rungs with a joined verdict set at pilot-40M (K = [8, 16, 32, 64]); `gold_only` supplies the |deps| rung and is counted with the ablation arms, not here. | pass |
| `eval.s38_verdict_conflicts` | 0 | 0 | <= | [m] node1: `(variant, decl, draw)` keys for which two verdict rows disagree, summed over every shard read ({'deps_removed-h600': 0, 'deps_removed-p200': 0, 'gold_only-h600': 0, 'gold_only-p200': 0, 'headline-h600': 0, 'headline-p200': 0, 'main-k32': 0, 'main-k64': 0, 'main-k8': 0, 'pilot-k16': 0, 'pilot-k32': 0, 'pilot-k64': 0, 'pilot-k8': 0}). Lean answering differently for the same candidate is a fact about the toolchain, so it is counted and never averaged away. | pass |
| `eval.s38_draws_min` | 64 | 33 | >= | [m] node1: fewest draws any scored target carries. `pass_at_k` REFUSES n <= k rather than degrading to the naive form, so a campaign below k + 1 = 33 silently scores fewer targets than it names. | pass |
| `eval.ambient_floor_heldout600` | 0.163333 | None | report-only | [m] node1: 98 of 600 heldout600 targets are closed by a ZERO-PARAMETER 15-tactic battery (GAP-M7-007 re-measured on this population). The complement is the other 502, and is where every headline below is read. Population sha 324b6804645fed23. | pass |
| `eval.pass32_heldout600_complement_headline` | 0.070565 | None | report-only | [m] node1 RETROSPECTIVE (the stanza postdates the run): pass@32 over the 502 scored complement targets, 41 ever solved; whole-600 0.163704 beside it, floor 0.163333. Variant C1_quota_over_eligible. | pass |
| `eval.pass32_heldout600_complement_gold_only` | 0.131918 | None | report-only | [m] node1 RETROSPECTIVE (the stanza postdates the run): pass@32 over the 502 scored complement targets, 77 ever solved; whole-600 0.217766 beside it, floor 0.163333. Variant C1_quota_over_eligible. | pass |
| `eval.pass32_heldout600_complement_deps_removed` | 0.026631 | None | report-only | [m] node1 RETROSPECTIVE (the stanza postdates the run): pass@32 over the 502 scored complement targets, 15 ever solved; whole-600 0.124299 beside it, floor 0.163333. Variant C1_quota_over_eligible. | pass |
| `eval.pass32_heldout600_complement_delta_gold_only` | 0.061353 | None | report-only | [m] node1 RETROSPECTIVE: gold_only 0.131918 against the SAME checkpoint's headline 0.070565 on the complement. Exact two-sided McNemar over ever-solved on the 502 targets both arms drew: b 43 arm-only, c 7 headline-only, p = 2.1e-07. | pass |
| `eval.pass32_heldout600_complement_delta_deps_removed` | -0.043935 | None | report-only | [m] node1 RETROSPECTIVE: deps_removed 0.026631 against the SAME checkpoint's headline 0.070565 on the complement. Exact two-sided McNemar over ever-solved on the 502 targets both arms drew: b 1 arm-only, c 27 headline-only, p = 2.2e-07. | pass |
| `eval.pass32_heldout600_complement_dose_pilot_k8` | 0.111315 | None | report-only | [m] node1 RETROSPECTIVE: |BASE| = 8 slots, membership held fixed (the gold deps stay in BASE; only the slot count moves), 502 complement targets, 65 ever solved. Tier pilot. | pass |
| `eval.pass32_heldout600_complement_dose_pilot_k16` | 0.091345 | None | report-only | [m] node1 RETROSPECTIVE: |BASE| = 16 slots, membership held fixed (the gold deps stay in BASE; only the slot count moves), 502 complement targets, 53 ever solved. Tier pilot. | pass |
| `eval.pass32_heldout600_complement_dose_pilot_k32` | 0.058558 | None | report-only | [m] node1 RETROSPECTIVE: |BASE| = 32 slots, membership held fixed (the gold deps stay in BASE; only the slot count moves), 502 complement targets, 35 ever solved. Tier pilot. | pass |
| `eval.pass32_heldout600_complement_dose_pilot_k64` | 0.062937 | None | report-only | [m] node1 RETROSPECTIVE: |BASE| = 64 slots, membership held fixed (the gold deps stay in BASE; only the slot count moves), 502 complement targets, 36 ever solved. Tier pilot. | pass |
| `eval.pass32_heldout600_complement_dose_main_k8` | 0.086334 | None | report-only | [m] node1 RETROSPECTIVE: |BASE| = 8 slots, membership held fixed (the gold deps stay in BASE; only the slot count moves), 502 complement targets, 52 ever solved. Tier main. | pass |
| `eval.pass32_heldout600_complement_dose_main_k32` | 0.068296 | None | report-only | [m] node1 RETROSPECTIVE: |BASE| = 32 slots, membership held fixed (the gold deps stay in BASE; only the slot count moves), 502 complement targets, 40 ever solved. Tier main. | pass |
| `eval.pass32_heldout600_complement_dose_main_k64` | 0.062899 | None | report-only | [m] node1 RETROSPECTIVE: |BASE| = 64 slots, membership held fixed (the gold deps stay in BASE; only the slot count moves), 502 complement targets, 38 ever solved. Tier main. | pass |

## Do not proceed if

> THIS STANZA POSTDATES ITS RUNS AND IS NOT A PRE-REGISTRATION. Say it first, because this project has
> caught itself doing the reverse (WR-125: a stop clause's escape limb committed 3m38s after the launch
> it excused). The three campaigns ran 2026-09-08 to 2026-09-10 on node1; this block was written on
> 2026-09-11 with every number already on disk. NO THRESHOLD HERE BOUNDS A SCIENCE RESULT, and none may
> be added later against these same artifacts — a bound fitted to the measurement it then judges is
> WR-20's move. What the block DOES is make the round committed evidence instead of prose, which is the
> whole reason it exists: five campaigns' worth of findings had no stanza, no emitter and no
> `reports/` entry, and an uncommitted finding is one nobody can re-derive.
> 
> WHAT THE CAMPAIGN ASKED. §9's ablation suite had never once run against a TRAINED model — `GoldOnly.apply`
> was `return ex` and `ShardSource.from_host` accepted no `ablation` at all, so every §9 number this
> project had was a measurement of the identity function. Both were repaired 2026-09-08. The three arms
> are the same checkpoint, the same populations and the same per-draw seeds:
>   · `headline`     — BASE as the shard ships it
>   · `gold_only`    — BASE cut to the target's own resolved dependencies (`k_override` returns |deps|)
>   · `deps_removed` — the gold dependencies DELETED from BASE; R1's floor, and it must score near zero
>                      or the model is not selecting anything
> `deps_removed` requires `acknowledged=True` at the ablation and `--acknowledge-deps-removed` at the
> sampler, because an arm that silently strips sufficiency is an arm whose every proof is a bug.
> 
> WHY THE DOSE CURVE EXISTS AT ALL. `gold_only` moves TWO things — which premises are present and how
> many — so an improvement over the headline is not attributable. `[S38b]` holds membership fixed (the
> gold deps stay in BASE) and moves only the slot count, 8/16/32/64, which is the contrast `gold_only`
> cannot make. `[S38c]` runs the same rungs at main-150M, and that is the whole point of spending the
> larger model: if the curve is capacity, 3.08x the parameters moves it; if it is geometry, it does not.
> 
> THE COMPLEMENT IS THE HEADLINE AND THE FLOOR IS ALWAYS BESIDE IT. 98 of the 600 held-out targets fall
> to a 15-tactic zero-parameter battery (GAP-M7-007, re-measured on this population: 0.163333). A
> pass@32 quoted over all 600 is mostly that battery. Every row above is the other 502, with the
> whole-600 number and the floor in its source string, never in its place.
> 
> ONE CARD, AND THAT IS A DESIGN CONSTRAINT RATHER THAN A REPORTING ONE. GAP-M7-008 measured an
> identical checkpoint flipping 11 of 200 targets across machines, so every draw of every contrast here
> happened on node1. Verification is the deterministic half (12,800 candidates, two hosts, zero
> conflicts) and may shard anywhere Lean exists — which is why `eval.s38_verdict_conflicts` is gated at
> 0 rather than merely reported: a non-zero conflict count would mean the deterministic half is not.
> 
> WHAT WOULD INVALIDATE THE READING. `eval.s38_draws_min` below `draws_min`: `pass_at_k` REFUSES n <= k
> rather than degrading, so a short campaign scores fewer targets than it names and the mean is over a
> population nobody chose. An arm missing: the ablation is a paired comparison and a missing twin makes
> the delta a comparison of different target sets. A non-zero conflict count: two verdicts disagreeing
> for one candidate means the verifier is not a function here, and nothing downstream survives it.

## Tier budget violations

- unit: 814.9s > 90s budget
- cpu: 1878.1s > 300s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
