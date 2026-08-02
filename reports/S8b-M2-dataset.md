# S8b · M2 (dataset) — Pretraining corpus freeze: corpus_v2 — 3-tier mixture, randomised slot names, the bank join

**Status: RED** · evidence_id `c1030590962d80b3` · git `b84b740def0e` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: Pretraining corpus freeze: corpus_v2 — 3-tier mixture, randomised slot names, the bank join

## Why not green

- measurement assemble.k_freq_maxdev failed: 0.012705 vs 0.0041 (tol <=)
- measurement assemble.tier_mix_maxdev failed: 0.0562 vs 0.0041 (tol <=)

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 969 | 0 | 0 | 0 | 7.4 |
| cpu | 123 | 0 | 0 | 0 | 1.5 |
| measure | 24 | 0 | 0 | 0 | 11.8 |
| **total** | **1116** | **0** | 0 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.13.14 · Linux-7.0.0-28-generic-x86_64-with-glibc2.43
- pytest -q · 41.9s
- cpu: 11 fixture(s) hashed
- measure: 5 $data_root artifact(s) hashed on node1

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- lean/tier-not-selected: 115

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `assemble.batch_golden_sha` | 6ef324922a1b7cf3 | — | report-only | sha256 of `tests/fixtures/batch_golden.npz`, assembled at the pinned `(seed=0, epoch=7)` over eight fixed indices. Epoch 7 rather than 0 because epoch 0 is the curriculum's start, where the near-miss weight is 0.00 and the mixture exercises three tiers instead of four | pass |
| `assemble.dataloader_ex_per_s` | 1220.5 | 707.4 | >= | a real `DataLoader` with 6 workers at batch 64 [node1], over 4032 examples. Single-process on the same host is 437.7 ex/s, which is the per-worker figure. The gate is 707.4 = 3x the pilot's measured 235.8 ex/s, so data is never the limit | pass |
| `assemble.dataloader_single_process` | 437.7 | — | report-only | assembly + collate in one process, which is what each of the six workers runs. Kept beside the fleet figure because scaling is the claim: if the two are not ~6x apart, the workers are contending on something rather than assembling | pass |
| `assemble.epoch37_pure` | True | True | == | epoch 37 built ALONE against epoch 37 built after epochs 0..36, over 200 examples: identical slot contents. §7.2's data-ceiling argument and §9's ablations both need an epoch to be reproducible from its NUMBER rather than from a replayed stream | pass |
| `assemble.k_drawn_maxdev` | 0.000545 | — | report-only | the same deviation over what `choose_k` DREW, before the sufficiency correction: {'8': 48186, '16': 48214, '32': 48314, '64': 48122}. This is the number that measures the sampler, and it is the one a bias in `random.choice` or in the seed derivation would move | pass |
| `assemble.k_freq_maxdev` | 0.012705 | 0.0041 | <= | max |P(K=c) - 1/4| over {8,16,32,64} in 192836 REALISED arities: {'8': 45759, '16': 49561, '32': 49322, '64': 48194}. §7.1 varies K per example so the model generalises across BASE sizes rather than overfitting one arity. THE DEVIATION IS NOT THE SAMPLER. `choose_k` alone gives 0.000545 (0.55 sigma) over the same draws; the realised figure is 12.88 sigma because §3's sufficiency guarantee RAISES K for the 3006 examples whose gold set does not fit the draw — an example with 9 dependencies cannot have K=8, so K=8 runs a deficit and K=16 a surplus. That is a fact about mathlib's dependency tail, not about the draw, and truncating instead would make §3's guarantee false. Drawn: {'8': 48186, '16': 48214, '32': 48314, '64': 48122}. The bound 0.0041 is `gates.toml`'s 3 sigma at p=0.25 for n=100,000 and this pass drew 192836, where one sigma is 0.000986 — the pre-registered bound decides, but passing a bound computed for a smaller sample is a weaker statement than 'within 3 sigma' and the two are not the same claim | fail |
| `assemble.retrieval_hard_coverage` | 1.0 | — | report-only | targets with a non-empty BM25 hard-negative list: 192836 of 192836. 0 have no rendered statement to query by at all. THIS ROW EXISTS BECAUSE IT WAS ONCE 0.42 WITHOUT ANYONE KNOWING: the query was taken from the PREMISE universe, keyed by the names some dep set cites, so a target no theorem cites had no query, drew no hard negatives, and its shortfall was redistributed to the easier tiers in silence. A tier that is absent for most of the corpus is not a tier, and the realised mixture below is the only place it would have shown | pass |
| `assemble.slot_chi2` | 51.6282 | 111.9 | <= | worst chi-square over K in {8,16,32,64} [node1] is K=64, seeded at 0 over 192836 examples at the END of the curriculum. df = K-1, and the threshold is chi2 < 111.9 at p = 0.001 for df = 63. §7.1 makes slot uniformity mandatory: the named failure is the pointer head learning a position prior. All K: {'8': 1.314511, '16': 13.984102, '32': 25.807269, '64': 51.628176} | pass |
| `assemble.slot_obs_over_exp_maxdev` | 0.0624 | 0.1 | <= | max |observed/expected - 1| over every slot at every K: {'8': 0.006004, '16': 0.024373, '32': 0.031991, '64': 0.062431}. The chi-square can pass on a distribution with one badly-off slot; this cannot | pass |
| `assemble.tier_mix_end` | {"gold": 0.073781, "random": 0.092857, "retrieval_hard": 0.653907, "sibling": 0.179455} | — | report-only | the same at progress 1.0, nominal (0.1, 0.25, 0.65). `sibling` is the tier that can run short — a thin module supplies nothing, which is why `siblings_of` falls back to the namespace — and `TierDraw.shortfall` records what moved. A shortfall is redistributed to the harder tiers rather than padded with `random`, so a gap here is the corpus and not the sampler | pass |
| `assemble.tier_mix_maxdev` | 0.0562 | 0.0041 | <= | max |realised - nominal| over 3 tiers at the END of the curriculum, nominal (0.1, 0.25, 0.65). Realised: {'random': 0.1003, 'retrieval_hard': 0.706, 'sibling': 0.1938}. GATED at [S8b].mixture_realised_maxdev. Two things had to change before this could be a bar rather than a note. The near-miss tier is WITHDRAWN — it asked for 30% of ~60 slots from a bank supplying 1.776 per example, so GAP-M2-005's 0.2618 measured a construction, not a sampler. And `tier_counts` now allocates its integer remainder STOCHASTICALLY off the example's own rng: largest-remainder is deterministic and biased toward the smallest weight at small K (at n=5 the exact split (0.5, 1.25, 3.25) hands the leftover to `random` every time), which over the real arity mix is maxdev 0.0033 against a 0.0041 bound — a gate measuring its own rounding rule. E[realised] = nominal now holds exactly, so a firing here means a POOL could not supply the mixture, which is a fact about mathlib | fail |
| `assemble.tier_mix_start` | {"gold": 0.073781, "random": 0.648187, "retrieval_hard": 0.090385, "sibling": 0.187647} | — | report-only | realised tier mixture at progress 0.0, against §7.1's nominal (0.7, 0.25, 0.05) over the distractor slots. `gold` is the true dependencies and is not part of the mixture | pass |
| `names.collision_count` | 0 | 0 | <= | randomised slot names colliding with the 488,820-name PUBLIC table — premise and ambient alike, since a collision only needs the name to EXIST. Pool of 65536 at seed 0. A collision is legal and SILENT under a hypothesis binder (it shadows the global, with no warning and no ambiguity even under `open`) and a hard redeclaration error under the minted fork, so zero is a memorisation bound in one arm and a legality bound in the other — and nothing in Lean will ever report one, which is why it is counted against a name table | pass |
| `names.suffixed_frac` | 0.079132 | 0.0735 | +/- 0.01 | the generated suffix rate against mathlib's CITED last components (7.35%, [m] over 110,181). GAP-M2-003 measured the withdrawn bank at 82.9% — a free classifier for the fake slot. Every name is generated now, so that version is unexpressible; what the band carries is §9's argument, that the inverted ablation pair must differ in MEMORABILITY alone or R1's number means neither arm. Shape is drawn before words are chosen, because the collision filter is itself a morphology filter: short names are mathlib constants and get rejected, which skewed a first pool to 0.0938 / 2.281 | pass |
| `names.tokens_mean` | 3.080185 | — | report-only | mean tokens per generated name at ms16k, max 8 against the NAME_LP budget. The mathlib name it replaces costs 7.193 mean — so the slot surface is SHORTER for the name and the Lp ladder was measured with the budget, not with the mathlib figure | pass |
| `names.underscores_mean` | 1.977005 | 1.888 | +/- 0.2 | mean underscores in a generated name against the cited population's 1.888. 10924 of the pool's draws had to widen by one word: there are only 245 single words in the vocabulary and most ARE mathlib constants, so the cited population's 18.28% one-word share is not reachable by any collision-free generator. Counted rather than absorbed, so a future drift long has a cause | pass |
| `premise.lp_curve_ms16k` | {"24": 0.399611, "32": 0.610582, "40": 0.755089, "48": 0.843634, "56": 0.89571, "64": 0.928054, "80": 0.961726, "96": 0.976074, "128": 0.988687, "160": 0.993049, "192": 0.994794, "256": 0.996946} | — | report-only | distinct premises fitting, by Lp. Encoder cost is K x Lp, so every step of 8 is +25% of Lp=32 on the dominant term of the sequence budget (§5.2) | pass |
| `premise.lp_curve_ms32k` | {"24": 0.45367, "32": 0.660278, "40": 0.793234, "48": 0.868759, "56": 0.914727, "64": 0.941122, "80": 0.968162, "96": 0.980258, "128": 0.990432, "160": 0.993843, "192": 0.995568, "256": 0.997412} | — | report-only | distinct premises fitting, by Lp. Encoder cost is K x Lp, so every step of 8 is +25% of Lp=32 on the dominant term of the sequence budget (§5.2) | pass |
| `premise.lp_curve_weighted_ms16k` | {"24": 0.592451, "32": 0.772363, "40": 0.868987, "48": 0.92057, "56": 0.948827, "64": 0.965436, "80": 0.981209, "96": 0.988081, "128": 0.994558, "160": 0.996958, "192": 0.997726, "256": 0.998737} | — | report-only | the same curve weighted by citation count — how often a TRAINING example would carry a truncated slot, rather than how much of the library can be presented at all | pass |
| `premise.lp_curve_weighted_ms32k` | {"24": 0.63507, "32": 0.802443, "40": 0.89027, "48": 0.934392, "56": 0.958072, "64": 0.971387, "80": 0.984297, "96": 0.990052, "128": 0.995518, "160": 0.997297, "192": 0.99808, "256": 0.998933} | — | report-only | the same curve weighted by citation count — how often a TRAINING example would carry a truncated slot, rather than how much of the library can be presented at all | pass |
| `premise.under_lp_frac` | 0.943914 | 0.9 | >= | 110116 of 110181 cited premises [node1] on the MIXED population (100853 SOURCE + 9263 bank, 65 with no usable rendering), tokenised at ms16k against Lp=80 with NAME_LP=8 reserved for the randomised slot name. mean 40.444. Ladder: 32:0.5121 · 40:0.6872 · 48:0.7936 · 56:0.8583 · 64:0.8994 · 80:0.9439 · 96:0.9641 · 112:0.9757 · 128:0.9827 · 160:0.9894 · 192:0.9925 · 256:0.9957 | pass |
| `premise.under_lp_frac_ms16k` | 0.76665 | — | report-only | the same figure at ms16k: mean 63.09, p90 112 | pass |
| `premise.under_lp_frac_ms16k_raw` | 0.751986 | — | report-only | with the pretty-printer's line breaks KEPT. Each one costs a `↵<n>` token and carries no information a premise slot needs; the gap to the flattened figure is the cost of a rendering choice, not a fact about mathlib | pass |
| `premise.under_lp_frac_ms16k_source` | 0.961726 | — | report-only | mathlib's own signature at ms16k: mean 34.564, p50 28, p90 57, p99 135. This is the rendering §3.2's 28.9 measured and §5.2 sized Lp against | pass |
| `premise.under_lp_frac_ms32k` | 0.815077 | — | report-only | the same figure at ms32k: mean 57.028, p90 101 | pass |
| `premise.under_lp_frac_ms32k_raw` | 0.799411 | — | report-only | with the pretty-printer's line breaks KEPT. Each one costs a `↵<n>` token and carries no information a premise slot needs; the gap to the flattened figure is the cost of a rendering choice, not a fact about mathlib | pass |
| `premise.under_lp_frac_ms32k_source` | 0.968162 | — | report-only | mathlib's own signature at ms32k: mean 32.16, p50 26, p90 54, p99 126. This is the rendering §3.2's 28.9 measured and §5.2 sized Lp against | pass |
| `premise.under_lp_frac_source_only` | 0.961726 | — | report-only | the SOURCE-only population at Lp=80 for comparison — 100853 distinct premises, mean 34.564, p90 57. NOT the gated figure: it excludes the 9,263 premises the bank join recovers, which are the longer ones. | pass |
| `premise.under_lp_weighted_mixed` | 0.967395 | — | report-only | the same weighted by citation count — how often a TRAINING example carries a truncated slot, as opposed to how much of the library can be presented at all. 32:0.6519 · 40:0.7984 · 48:0.8718 · 56:0.9129 · 64:0.9412 · 80:0.9674 · 96:0.9807 · 112:0.9872 · 128:0.9918 · 160:0.9953 · 192:0.9967 · 256:0.9982 | pass |
| `premise.under_lp_weighted_ms16k` | 0.981209 | — | report-only | weighted by citation count over 412539 dep-set memberships — how often a TRAINING example carries a truncated slot, against the unweighted figure's 'how many premises can be presented' | pass |
| `premise.under_lp_weighted_ms32k` | 0.984297 | — | report-only | weighted by citation count over 412539 dep-set memberships — how often a TRAINING example carries a truncated slot, against the unweighted figure's 'how many premises can be presented' | pass |
| `premise.universe_typed` | 100853 | 110181 | of | premises with a pretty-printed type, of 110181 cited by any dep set. 9328 have none — a premise M1 resolved that S2's extraction never produced a declaration record for, e.g. ['AEMeasurable.add', 'AEMeasurable.tsum', 'AList.nodupKeys'] | pass |
| `shard.corpus_id` | 9831f3a0501bc66a | — | report-only | content-addressed identity: mathlib rev, REPL commit, ambient version, tokenizer_id and the build config. What makes '§9's two arms saw the same data' checkable | pass |
| `shard.holdout_file_count` | 9817 | — | report-only | declarations in the file split's holdout, from 408 files — the tokenizer's own seed-0 partition, called rather than reimplemented | pass |
| `shard.leakage_count` | 0 | 0 | <= | declarations on both sides of any of the three splits. `assert_no_leakage` raises during the build, so a non-zero value here cannot be reached — the number exists so the report states it rather than implying it | pass |
| `shard.n_examples` | 192836 | — | report-only | emitted of 196929 parsed blocks [node1]. Dropped 4093: 26 over K_MAX, 139 with a premise that has no type record, 1171 over Ly, 1662 over Lt, 0 uncodable, 0 label errors | pass |
| `shard.near_dup_frac` | 0.002648 | 0.005 | <= | 26 of 9817 file-split test declarations have a training near-twin (normalised-statement Jaccard >= 0.9). Offenders listed in SUMMARY.json | pass |
| `shard.near_dup_frac_pptype` | 0.005399 | — | report-only | the same check on the ELABORATOR's `pp_type` instead of the source signature: 53 of 9817. `pp_type` opens every statement in a namespace with the same instance-binder preamble, which for a long signature is most of the tokens — so unrelated theorems in one namespace score alike. The basis was changed after `pp_type` missed the gate, so both are reported; the source rendering is also the text the shard actually carries | pass |
| `shard.novel_premise_violations` | 0 | 0 | == 0 | test theorems in the novel_premises split whose premises are ALL seen in training — the split's own property, checked against the final partition | pass |
| `shard.novel_premises_test_frac` | 0.049998 | 0.05 | +/- 0.005 | 9641 of 40045 eligible theorems, each citing >=1 premise cited exactly once corpus-wide, from 105567 distinct premises. This split IS constructed on declarations, so the plan's ~5% is judged here, against a bound `[S6.thresholds]` pre-registers rather than a literal in the emitter | pass |
| `shard.position_impossible_dep_count` | 0 | 0 | <=  | deps that cannot precede their target and SHIP as slots. Zero by construction: the filter drops the block whole, so the count in the corpus is the target. What was filtered: 958 self-citing blocks + 137 citing an own-module premise declared at or below them, 1107 deps in all. Both are S3 resolver defects — the resolver reads a module's names as ONE scope — found by S7c's slot_closure.py while it was measuring something else | pass |
| `shard.premise_truncated` | 13481 | — | report-only | premise slot WRITES cut at Lp=80, over 474740 dep-set memberships (2.84%). Per CITATION, not per premise: a premise over Lp is counted again at every example that names it. The distinct-premise figure is `premise.under_lp_frac` (0.928 fitting at Lp=64, so 7.2% not fitting) and the citation-weighted one is `premise.under_lp_weighted_ms16k` (0.965, so 3.5%) — three populations, three numbers, and only this one is a count | pass |
| `shard.sufficiency_frac` | 1.0 | 1.0 | >= | every gold dependency present as a slot, re-read from the SHARD rather than from the builder's memory. 0 violation(s); an example whose deps cannot all be presented is not emitted at all, which is the only honest route to 1.0 | pass |
| `shard.temporal_test_frac` | 0.029244 | — | report-only | newest 370 of 7409 files by `git log --diff-filter=A` creation date, cut at 2026-03-24T15:19:16Z; 0 file(s) undated and treated as oldest. REPORT-ONLY, and the denominator is why: the split holds out 5% of FILES and this is the fraction of DECLARATIONS that lands in them, which is lower because newer files are smaller. The plan's ~5% is met on the file basis stated above; judging it here would compare a criterion against a population it was never about | pass |

## Open gaps

- **GAP-M2-001** (medium) blocks [] — 34,978 of 196,929 parsed blocks (17.8%) were dropped because a resolved dependency had no declaration record in S2's SOURCE extraction — 9,328 of the 110,181 cited premises are environment names (auto-generated projections, recursors, `to_additive` derivations) a source extraction never produced a record for. S7b's rendering pass produced 9,263 of those types as defeq-verified binder types, and S8b joins them: corpus_v2 is 192,836 examples against corpus_v1's 160,654.
- **GAP-M2-003** (low) blocks [] — The withdrawn near-miss bank's mutant names ended 82.9% suffixed against mathlib's own 7.35% over the same 110,181 cited premises — an 11x gap on one trailing character. Superseded twice over: the tier is withdrawn AND every slot name is now randomised. The surviving constraint binds the randomiser, and S8b measures it.
- **GAP-M2-005** (medium) blocks [] — The realised distractor mixture missed §7.1's four-tier curriculum endpoint by 0.2618 on the near-miss tier. The sampler was not at fault: it asked for 0.30 and the corpus supplied 0.0382.
- **GAP-M2-010** (low) blocks [] — S3's deps contain position-impossible entries: 958 targets citing THEMSELVES and 137 citing an own-module premise declared at or below them, 1,107 deps in all over 196,929 parsed blocks. Both are resolver defects rather than facts about mathlib, and both shipped as corpus slots from S6 until S8b. Found by S7c's `tools/measure/slot_closure.py` while it was measuring slot scope.
- **GAP-M2-011** (medium) blocks [] — `[S8b].k_freq_maxdev = 0.0041` gates the REALISED K distribution, and §3's sufficiency guarantee makes that distribution non-uniform by design: an example with 9 gold dependencies cannot have K=8, so K is raised. Measured on corpus_v2: realised maxdev 0.012705 against the bound, while `choose_k` alone — the sampler §7.1's `K ~ U{8,16,32,64}` is a claim about — measures 0.000545, half a sigma from uniform. The gate therefore reads a corpus property, not a sampler one, and S8b is RED on it.
- **GAP-M2-012** (medium) blocks [] — `[S8b].mixture_realised_maxdev = 0.0041` gates the realised distractor mixture — the row is `assemble.tier_mix_maxdev` — and the `sibling` tier cannot be filled: realised 0.1938 against a nominal 0.25 at the curriculum endpoint on corpus_v2, maxdev 0.0562. The sampler is not at fault — it ASKS for 0.250196 — and neither is the withdrawn near-miss tier this gate replaced. The pool is: a mathlib module holds 15.7 cited premises on average and the tier wants ~15 at K=64. This is the finding the gate was pre-registered to make, arriving as its own block predicted ("a firing here means a POOL could not supply the mixture, which is a fact about mathlib").

## Do not proceed if

> Any sufficiency violation on `corpus_v2`, even one (`sufficiency_frac`); or any split overlap
> (`leakage_count_max`); or a slot name collides with the public name table (`name_collision_max`);
> or a dependency that cannot precede its target still ships as a slot
> (`position_impossible_dep_count`); or `readers_refuse_v1` is false — a v1 shard read under the
> 3-tier schema is a silently reweighted corpus, which is the failure `require_schema` exists to
> prevent.
> 
> AND, because this stage is Track A and its whole justification is that it needs none of Track B's
> decisions: the in-closure slot filter enabled on the default path
> (`test_the_default_draw_is_unfiltered`), or `scmd/data/paraphrase.py` present in the tree
> (`test_paraphrase_py_is_not_written_at_s8b`). Either is scope creep into a maintainer decision,
> and either invalidates the reason this stage was allowed to run ahead of the fork.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
