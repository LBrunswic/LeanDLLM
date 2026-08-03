# S8 · M2 (dataset) — Per-epoch assembler, dataset, ablation wrappers

**Status: green** · evidence_id `26498b612a07ab25` · git `3698361c20a0` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: Per-epoch assembler, dataset, ablation wrappers

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 638 | 0 | 0 | 0 | 2.0 |
| cpu | 103 | 0 | 0 | 0 | 1.9 |
| measure | 17 | 0 | 0 | 0 | 12.2 |
| **total** | **758** | **0** | 0 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu']`

### Attested on `hyperlolipop`

- tiers executed: `['unit', 'cpu', 'measure']` (declared `['unit', 'cpu', 'measure']`)
- python 3.12.13 · Linux-7.0.0-28-generic-x86_64-inconnu-with-glibc2.43
- pytest -q · 38.4s
- cpu: 9 fixture(s) hashed

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- lean/tier-not-selected: 59

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `assemble.slot_chi2` | 57.015 | 111.9 | <= | worst chi-square over K in {8,16,32,64} [hyperlolipop] is K=64, seeded at 0 over 160654 examples at the END of the curriculum. df = K-1, and the threshold is chi2 < 111.9 at p = 0.001 for df = 63. §7.1 makes slot uniformity mandatory: the named failure is the pointer head learning a position prior. All K: {'16': 9.681409, '32': 39.05727, '64': 57.014984, '8': 2.689762} | pass |
| `assemble.slot_obs_over_exp_maxdev` | 0.0702 | 0.1 | <= | max |observed/expected - 1| over every slot at every K: {'16': 0.022877, '32': 0.060204, '64': 0.070179, '8': 0.015069}. The chi-square can pass on a distribution with one badly-off slot; this cannot | pass |
| `assemble.k_freq_maxdev` | 0.003869 | 0.0041 | <= | max |P(K=c) - 1/4| over {8,16,32,64} in 160654 REALISED arities: {'16': 40694, '32': 40232, '64': 40186, '8': 39542}. §7.1 varies K per example so the model generalises across BASE sizes rather than overfitting one arity. THE DEVIATION IS NOT THE SAMPLER. `choose_k` alone gives 0.000345 (0.32 sigma) over the same draws; the realised figure is 3.58 sigma because §3's sufficiency guarantee RAISES K for the 678 examples whose gold set does not fit the draw — an example with 9 dependencies cannot have K=8, so K=8 runs a deficit and K=16 a surplus. That is a fact about mathlib's dependency tail, not about the draw, and truncating instead would make §3's guarantee false. Drawn: {'16': 40199, '32': 40108, '64': 40186, '8': 40161}. The bound 0.0041 is `gates.toml`'s 3 sigma at p=0.25 for n=100,000 and this pass drew 160654, where one sigma is 0.001080 — the pre-registered bound decides, but passing a bound computed for a smaller sample is a weaker statement than 'within 3 sigma' and the two are not the same claim | pass |
| `assemble.k_drawn_maxdev` | 0.000345 | — | report-only | the same deviation over what `choose_k` DREW, before the sufficiency correction: {'16': 40199, '32': 40108, '64': 40186, '8': 40161}. This is the number that measures the sampler, and it is the one a bias in `random.choice` or in the seed derivation would move | pass |
| `assemble.dataloader_ex_per_s` | 1050.7 | 707.4 | >= | a real `DataLoader` with 6 workers at batch 64 [hyperlolipop], over 6016 examples. Single-process on the same host is 438.3 ex/s, which is the per-worker figure. The gate is 707.4 = 3x the pilot's measured 235.8 ex/s, so data is never the limit | pass |
| `assemble.dataloader_single_process` | 438.3 | — | report-only | assembly + collate in one process, which is what each of the six workers runs. Kept beside the fleet figure because scaling is the claim: if the two are not ~6x apart, the workers are contending on something rather than assembling | pass |
| `assemble.epoch37_pure` | True | True | == | epoch 37 built ALONE against epoch 37 built after epochs 0..36, over 200 examples: identical slot contents. §7.2's data-ceiling argument and §9's ablations both need an epoch to be reproducible from its NUMBER rather than from a replayed stream | pass |
| `assemble.batch_golden_sha` | a6a167bdcf039acd | — | report-only | sha256 of `tests/fixtures/batch_golden.npz`, assembled at the pinned `(seed=0, epoch=7)` over eight fixed indices. Epoch 7 rather than 0 because epoch 0 is the curriculum's start, where the near-miss weight is 0.00 and the mixture exercises three tiers instead of four | pass |
| `assemble.retrieval_hard_coverage` | 1.0 | — | report-only | targets with a non-empty BM25 hard-negative list: 160654 of 160654. 0 have no rendered statement to query by at all. THIS ROW EXISTS BECAUSE IT WAS ONCE 0.42 WITHOUT ANYONE KNOWING: the query was taken from the PREMISE universe, keyed by the names some dep set cites, so a target no theorem cites had no query, drew no hard negatives, and its shortfall was redistributed to the easier tiers in silence. A tier that is absent for most of the corpus is not a tier, and the realised mixture below is the only place it would have shown | pass |
| `assemble.tier_mix_maxdev` | 0.2618 | — | report-only | max |realised - nominal| over the four tiers at the END of the curriculum, where the nominal is §7.1's (0.10, 0.25, 0.35, 0.30). Realised: {'near_miss': 0.0382, 'random': 0.2149, 'retrieval_hard': 0.4841, 'sibling': 0.2627}. THE NEAR-MISS TIER IS THE ONE THAT MISSES, and it misses by construction rather than by sampling: §7.1's endpoint asks for 30% of ~60 distractor slots to be near-misses, which is ~18 per example, and `nearmiss.per_example` measures 1.776 available. The sampler asks for 0.30 and the corpus supplies what it has; `TierDraw.shortfall` records the difference and `_redistribute` moves it to the harder tiers that can still supply, which is why `retrieval_hard` overshoots. The plan's 'realised mixture within 3 sigma of nominal' is therefore NOT met at the endpoint, and the reason is GAP-M2-004 rather than anything in this module — no threshold for it is in [S8.thresholds], so it is reported here rather than silently passing | pass |
| `assemble.tier_mix_start` | {"gold": 0.048972, "random": 0.665063, "retrieval_hard": 0.091779, "sibling": 0.194186} | — | report-only | realised tier mixture at progress 0.0, against §7.1's nominal (0.70, 0.25, 0.05, 0.00) over the distractor slots. `gold` is the true dependencies and is not part of the mixture | pass |
| `assemble.tier_mix_end` | {"gold": 0.048972, "near_miss": 0.03635, "random": 0.204405, "retrieval_hard": 0.46044, "sibling": 0.249833} | — | report-only | the same at progress 1.0, nominal (0.10, 0.25, 0.35, 0.30). The near-miss tier is drawn from a bank covering 45300 premises; where a target's own dependencies have no verified mutant the shortfall is redistributed to the harder tiers rather than padded with `random`, so a gap here is the corpus and not the sampler | pass |

## Open gaps

- **GAP-M2-005** (medium) blocks [] — The realised distractor mixture misses §7.1's curriculum endpoint by 0.2618 on the near-miss tier: nominal (0.10 random, 0.25 sibling, 0.35 retrieval_hard, 0.30 near_miss) against realised (0.2149, 0.2627, 0.4841, 0.0382). The plan's S8 clause 'realised mixture within 3 sigma of nominal' is not met, and no threshold for it exists in [S8.thresholds], so it is reported rather than silently passing. The sampler is not at fault: it asks for 0.30 and the corpus supplies 0.0382. §7.1's endpoint wants 30% of ~60 distractor slots to be near-misses — about 18 per example — and `nearmiss.per_example` measures 1.776 available. `TierDraw.shortfall` records the difference and `_redistribute` moves it to the harder tiers that can still supply, which is why retrieval_hard overshoots to 0.4841 and random to 0.2149.
- **GAP-M2-003** (medium) blocks [] — 82.9% of verified near-miss mutants carry a DISAMBIGUATORS suffix against 7.44% of the 110,181 cited premises in mathlib itself — an 11x gap on a single trailing character, so a name classifier reaches most of the tier without reading a type. Restated here because S8 is the stage that SAMPLES the slots and is therefore the stage that can act on it; measured and filed at S7.

## Gaps closed at this stage

- **GAP-M4-001** (medium) — `dep_occurrences` matches a premise by TEXT, so it also matches an identifier that is not a term reference, and expanding a case-alternative label to its full name breaks the proof — `| one =>` becomes `| Submonoid.one =>` and Lean answers `Invalid alternative name`. Measured: tok.repl_clean_canonical_frac 196/200. The string property is unaffected (render_exact_frac 1.0 over 196,929 blocks).
  - closed by: —

## Do not proceed if

> Gold-dependency slot positions are not uniform over [0, K) — §7.1 requires it explicitly, and the
> named failure is the pointer head learning a position prior; or epoch 37 built alone differs from
> epoch 37 built in sequence.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
