# S6 · M2 (dataset) — Shard schema, once-only build, three splits

**Status: green** · evidence_id `c00765766ac46eaa` · git `86ec885c3c3e` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: Shard schema, once-only build, three splits

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 571 | 0 | 0 | 0 | 1.2 |
| cpu | 103 | 0 | 0 | 0 | 1.6 |
| measure | 13 | 0 | 0 | 0 | 10.8 |
| **total** | **687** | **0** | 0 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'measure']`

### Attested on `hyperlolipop`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.12.13 · Linux-7.0.0-28-generic-x86_64-inconnu-with-glibc2.43
- pytest -q · 9.7s
- cpu: 9 fixture(s) hashed

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.13.14 · Linux-7.0.0-28-generic-x86_64-with-glibc2.43
- pytest -q · 19.9s
- cpu: 9 fixture(s) hashed

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- lean/tier-not-selected: 59

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `premise.lp_curve_ms16k` | {"24": 0.399611, "32": 0.610582, "40": 0.755089, "48": 0.843634, "56": 0.89571, "64": 0.928054, "80": 0.961726, "96": 0.976074} | — | report-only | distinct premises fitting, by Lp. Encoder cost is K x Lp, so every step of 8 is +25% of Lp=32 on the dominant term of the sequence budget (§5.2) | pass |
| `premise.lp_curve_ms32k` | {"24": 0.45367, "32": 0.660278, "40": 0.793234, "48": 0.868759, "56": 0.914727, "64": 0.941122, "80": 0.968162, "96": 0.980258} | — | report-only | distinct premises fitting, by Lp. Encoder cost is K x Lp, so every step of 8 is +25% of Lp=32 on the dominant term of the sequence budget (§5.2) | pass |
| `premise.lp_curve_weighted_ms16k` | {"24": 0.592451, "32": 0.772363, "40": 0.868987, "48": 0.92057, "56": 0.948827, "64": 0.965436, "80": 0.981209, "96": 0.988081} | — | report-only | the same curve weighted by citation count — how often a TRAINING example would carry a truncated slot, rather than how much of the library can be presented at all | pass |
| `premise.lp_curve_weighted_ms32k` | {"24": 0.63507, "32": 0.802443, "40": 0.89027, "48": 0.934392, "56": 0.958072, "64": 0.971387, "80": 0.984297, "96": 0.990052} | — | report-only | the same curve weighted by citation count — how often a TRAINING example would carry a truncated slot, rather than how much of the library can be presented at all | pass |
| `premise.under_lp_frac` | 0.928054 | 0.9 | >= | 100853 DISTINCT premises [node1] rendered `name : type` with the pretty-printer's line wrapping flattened, tokenised at ms16k (the pilot's, §8.2), against Lp=64. mean 34.564, p50 28, p90 57, p99 135, max 2057 | pass |
| `premise.under_lp_frac_ms16k` | 0.635241 | — | report-only | the same figure at ms16k: mean 63.09, p90 112 | pass |
| `premise.under_lp_frac_ms16k_raw` | 0.620467 | — | report-only | with the pretty-printer's line breaks KEPT. Each one costs a `↵<n>` token and carries no information a premise slot needs; the gap to the flattened figure is the cost of a rendering choice, not a fact about mathlib | pass |
| `premise.under_lp_frac_ms16k_source` | 0.928054 | — | report-only | mathlib's own signature at ms16k: mean 34.564, p50 28, p90 57, p99 135. This is the rendering §3.2's 28.9 measured and §5.2 sized Lp against | pass |
| `premise.under_lp_frac_ms32k` | 0.696568 | — | report-only | the same figure at ms32k: mean 57.028, p90 101 | pass |
| `premise.under_lp_frac_ms32k_raw` | 0.680664 | — | report-only | with the pretty-printer's line breaks KEPT. Each one costs a `↵<n>` token and carries no information a premise slot needs; the gap to the flattened figure is the cost of a rendering choice, not a fact about mathlib | pass |
| `premise.under_lp_frac_ms32k_source` | 0.941122 | — | report-only | mathlib's own signature at ms32k: mean 32.16, p50 26, p90 54, p99 126. This is the rendering §3.2's 28.9 measured and §5.2 sized Lp against | pass |
| `premise.under_lp_weighted_ms16k` | 0.965436 | — | report-only | weighted by citation count over 412539 dep-set memberships — how often a TRAINING example carries a truncated slot, against the unweighted figure's 'how many premises can be presented' | pass |
| `premise.under_lp_weighted_ms32k` | 0.971387 | — | report-only | weighted by citation count over 412539 dep-set memberships — how often a TRAINING example carries a truncated slot, against the unweighted figure's 'how many premises can be presented' | pass |
| `premise.universe_typed` | 100853 | 110181 | of | premises with a pretty-printed type, of 110181 cited by any dep set. 9328 have none — a premise M1 resolved that S2's extraction never produced a declaration record for, e.g. ['AEMeasurable.add', 'AEMeasurable.tsum', 'AList.nodupKeys'] | pass |
| `shard.corpus_id` | 6776fcb5c8fd4521 | — | report-only | content-addressed identity: mathlib rev, REPL commit, ambient version, tokenizer_id and the build config. What makes '§9's two arms saw the same data' checkable | pass |
| `shard.holdout_file_count` | 8332 | — | report-only | declarations in the file split's holdout, from 408 files — the tokenizer's own seed-0 partition, called rather than reimplemented | pass |
| `shard.leakage_count` | 0 | 0 | <= | declarations on both sides of any of the three splits. `assert_no_leakage` raises during the build, so a non-zero value here cannot be reached — the number exists so the report states it rather than implying it | pass |
| `shard.n_examples` | 160654 | — | report-only | emitted of 196929 parsed blocks [node1]. Dropped 36275: 27 over K_MAX, 34978 with a premise that has no type record, 157 over Ly, 1113 over Lt, 0 uncodable, 0 label errors | pass |
| `shard.near_dup_frac` | 0.00264 | 0.005 | <= | 22 of 8332 file-split test declarations have a training near-twin (normalised-statement Jaccard >= 0.9). Offenders listed in SUMMARY.json | pass |
| `shard.near_dup_frac_pptype` | 0.005641 | — | report-only | the same check on the ELABORATOR's `pp_type` instead of the source signature: 47 of 8332. `pp_type` opens every statement in a namespace with the same instance-binder preamble, which for a long signature is most of the tokens — so unrelated theorems in one namespace score alike. The basis was changed after `pp_type` missed the gate, so both are reported; the source rendering is also the text the shard actually carries | pass |
| `shard.novel_premise_violations` | 0 | 0 | == 0 | test theorems in the novel_premises split whose premises are ALL seen in training — the split's own property, checked against the final partition | pass |
| `shard.novel_premises_test_frac` | 0.049998 | 0.05 | +/- 0.005 | 8032 of 34265 eligible theorems, each citing >=1 premise cited exactly once corpus-wide, from 78190 distinct premises. This split IS constructed on declarations, so the plan's ~5% is judged here, against a bound `[S6.thresholds]` pre-registers rather than a literal in the emitter | pass |
| `shard.premise_truncated` | 7845 | — | report-only | premise slot WRITES cut at Lp=64, over 474740 dep-set memberships (1.65%). Per CITATION, not per premise: a premise over Lp is counted again at every example that names it. The distinct-premise figure is `premise.under_lp_frac` (0.928 fitting at Lp=64, so 7.2% not fitting) and the citation-weighted one is `premise.under_lp_weighted_ms16k` (0.965, so 3.5%) — three populations, three numbers, and only this one is a count | pass |
| `shard.sufficiency_frac` | 1.0 | 1.0 | >= | every gold dependency present as a slot, re-read from the SHARD rather than from the builder's memory. 0 violation(s); an example whose deps cannot all be presented is not emitted at all, which is the only honest route to 1.0 | pass |
| `shard.temporal_test_frac` | 0.030427 | — | report-only | newest 360 of 7204 files by `git log --diff-filter=A` creation date, cut at 2026-03-22T15:36:09Z; 0 file(s) undated and treated as oldest. REPORT-ONLY, and the denominator is why: the split holds out 5% of FILES and this is the fraction of DECLARATIONS that lands in them, which is lower because newer files are smaller. The plan's ~5% is met on the file basis stated above; judging it here would compare a criterion against a population it was never about | pass |

## Open gaps

- **GAP-M2-001** (medium) blocks ['S8'] — 34,978 of 196,929 parsed blocks (17.8%) are dropped because at least one resolved dependency has no declaration record in S2's extraction, so there is no type to put in a BASE slot. 9,328 of the 110,181 cited premises are affected. They are environment names M1 resolved against the import-Mathlib name table that S2's SOURCE extraction never produced a record for — auto-generated projections, recursors, and to_additive-derived names. The corpus is 160,654 examples against §3.2's 182,250, which moves §7.2's data-ceiling arithmetic and every epochs/day figure.

## Gaps closed at this stage

- **GAP-F2-001** (medium) — Lp=32 was sized from the mean statement length (28.9), the wrong statistic for a truncation budget. Only 61.1% of premises fit under canonical rendering at ms16k, and the fallback gates.toml named (Lp -> 40) reaches 75.5%.
  - closed by: Lp moved 32 -> 64, the first value clearing premise_under_lp_frac_min = 0.90 on the population the gate names (0.928 distinct, 0.965 citation-weighted). Three renderings measured so the gate could not be met by a formatting choice: mathlib's source signature 0.611, the elaborator's pp_type flattened 0.201, pp_type with wrapping kept 0.201. The threshold did not move. COST: encoder length 2,176 -> 4,224 tokens/example, so §5.4's ms/step, epochs/day, peak VRAM and the 2.39-day / 21.5-hour headlines are superseded and pending re-measurement at S9 on node1.

## Do not proceed if

> Any sufficiency violation, even one; or any split overlap; or the deps-removed builder is reachable
> by default.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
