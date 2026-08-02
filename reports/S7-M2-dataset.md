# S7 · M2 (dataset) — BM25 hard negatives, near-miss bank

**Status: RED** · evidence_id `44a1e929b189a5f4` · git `3fa9de59fc60` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: BM25 hard negatives, near-miss bank

## Why not green

- measurement nearmiss.per_example failed: 1.776 vs 3.0 (tol >=)

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 747 | 0 | 0 | 0 | 1.8 |
| cpu | 121 | 0 | 0 | 0 | 1.6 |
| lean | 104 | 0 | 0 | 0 | 517.7 |
| measure | 23 | 0 | 0 | 0 | 11.9 |
| **total** | **995** | **0** | 0 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'lean', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'lean', 'measure']` (declared `['unit', 'cpu', 'lean', 'measure']`)
- python 3.13.14 · Linux-7.0.0-28-generic-x86_64-with-glibc2.43
- pytest -q · 593.0s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 2.59s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- cpu: 11 fixture(s) hashed
- measure: 5 $data_root artifact(s) hashed on node1

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `bm25.b` | 1.0 | — | swept | the same sweep. `b` is length normalisation, and `b = 0` turns it off: Lean signatures vary in length for reasons (instance binders, universe levels) that say nothing about how much a statement is about the query | pass |
| `bm25.bruteforce_max_abs_err` | 2.842170943040401e-14 | 1e-09 | <= | max |indexed - brute force| over 1928 (query, document) pairs stratified across the gold premises, the top of the ranking and uniform draws. `brute_force_score` recomputes from raw term lists with no index and no accumulation order a textbook would not have | pass |
| `bm25.discriminability_gap` | -21.8217 | — | report-only | gold premises score 32.6674 against 54.4892 for the top 16 hard negatives, over 1920 targets. A LARGE gap is R2's signature — the tier is lexically filterable and a model can reach the right slot without reading a type. `discriminability_gap_report_only = true`: there is no threshold at which this becomes a pass before the model exists, and the point is that it is visible per commit. At the prose default it is -13.5522 | pass |
| `bm25.gold_in_hard_negatives` | 0 | 0 | == 0 | gold dependencies appearing in a hard-negative list, over all 1920 rows and 30720 drawn negatives. Excluded documents are set to -inf BEFORE the selection rather than filtered after it, so this is structural; the number exists because the gate is about the rows, not about the function | pass |
| `bm25.grid` | {"0.6/0.0": 12959.43, "0.6/0.25": 11962.99, "0.6/0.5": 11476.01, "0.6/0.75": 10914.28, "0.6/1.0": 10240.19, "0.9/0.0": 13039.95, "0.9/0.25": 11941.85, "0.9/0.5": 11360.07, "0.9/0.75": 10705.39, "0.9/1.0": 9950.47, "1.2/0.0": 13129.76, "1.2/0.25": 11949.46, "1.2/0.5": 11285.85, "1.2/0.75": 10561.04, "1.2/1.0": 9741.52, "1.5/0.0": 13215.67, "1.5/0.25": 11960.14, "1.5/0.5": 11235.18, "1.5/0.75": 10455.29, "1.5/1.0": 9585.58, "2.0/0.0": 13339.6, "2.0/0.25": 11983.87, "2.0/0.5": 11181.86, "2.0/0.75": 10328.95, "2.0/1.0": 9397.47, "3.0/0.0": 13533.63, "3.0/0.25": 12046.68, "3.0/0.5": 11132.8, "3.0/0.75": 10184.35, "3.0/1.0": 9169.22, "4.0/0.0": 13686.99, "4.0/0.25": 12101.79, "4.0/0.5": 11116.68, "4.0/0.75": 10106.2, "4.0/1.0": 9037.83, "6.0/0.0": 13891.09, "6.0/0.25": 12197.19, "6.0/0.5": 11112.17, "6.0/0.75": 10025.88, "6.0/1.0": 8901.03, "10.0/0.0": 14124.92, "10.0/0.25": 12311.27, "10.0/0.5": 11127.55, "10.0/0.75": 9964.68, "10.0/1.0": 8782.84, "20.0/0.0": 14389.06, "20.0/0.25": 12436.51, "20.0/0.5": 11161.86, "20.0/0.75": 9931.05, "20.0/1.0": 8698.15} | — | report-only | mean rank of the true deps at every swept point. §7.1 asks for the sweep to be reported, not just its argmin | pass |
| `bm25.hard_over_random` | 50.6975 | 0.0 | > | hard negatives score 54.4892 against 3.7917 for uniform draws at the same seed. The direction the tier exists for: if the top-scoring non-dependencies do not outscore a uniform draw, `retrieval-hard` is not hard | pass |
| `bm25.k1` | 20.0 | — | swept | chosen by mean-rank-of-true-deps over a 50-cell grid [node1], 500 query targets against 100853 premises. §7.1 asks for `k1`/`b` to be re-tuned or at minimum reported, because the defaults are tuned for prose. The prose default (1.2, 0.75) scores 10561.04 | pass |
| `bm25.mean_rank_true_deps` | 8698.15 | — | report-only | mean rank of the 1426 true dependencies of 500 targets, over 100853 premises — a uniform ranker would score 50426. median 190.0, recall@10 0.2356, recall@64 (= K_MAX) 0.4095. This is not a gate: it measures whether the ranking is ABOUT the query, which is what makes 'top-scoring non-dependency' mean anything | pass |
| `bm25.negative_idf_terms` | 4 | — | report-only | of 198322 distinct terms, the number the UNCLAMPED Robertson-Sparck-Jones idf would score below zero — i.e. that a document would be PENALISED for containing. Over prose this is a stopword rounding error; over Lean signatures it is `:`, `(`, `→` and the type-class preamble. The shipped scheme is Lucene's `ln(1 + x)`, which is strictly positive | pass |
| `nearmiss.bank_size` | 45300 | — | report-only | premises with at least one verified near-miss, of 87373 cited THEOREMS over 6079 modules. Definitions are excluded: they are cited and occupy slots, but a mutated `def` is not a mutated fact and side 1 rejects every one of them | pass |
| `nearmiss.membership_coverage` | 0.833583 | — | report-only | the fraction of the corpus's 474723 dep-set MEMBERSHIPS whose premise is in this pass's population — 95009 of 110181 cited names. No citation cap: every cited theorem with a source record is in. The ceiling is 0.833583 either way, because that is the share of citations that go to THEOREMS — the rest are definitions, which have no near-miss | pass |
| `nearmiss.per_example` | 1.776 | 3.0 | >= | mean verified near-misses available to a training example [node1]: mutations of ITS OWN dependencies, over 146726 examples (the 146726 declarations in corpus_v1). median 0, 0.2257 have at least 3, 0.6038 have NONE. WHERE THE SHORTFALL IS, because the number alone does not say: 0.3191 of examples have no dependency at all and can never have a near-miss however large the bank grows — the tier is defined as a mutation of a true dependency. Over the examples that DO have one the mean is 2.6083. The other lever is premise coverage: 45300 of 87373 attempted premises (0.5185) yielded at least one surviving mutant, so roughly half the dependency slots point at a premise the bank cannot mutate. At full premise coverage the same yield would give about 3.43 — i.e. the gate is reachable by widening the OPERATORS, not by growing the pass, and 22.4% of the 225,012 candidates died `ill-formed` before any mathematics was asked of them | fail |
| `nearmiss.per_example_with_deps` | 2.6083 | — | report-only | the same mean over only the 99906 examples that have at least one dependency. Reported beside the gated figure because the two answer different questions: this one measures the BANK, and the gated one measures the bank against a corpus a third of which has nothing to mutate | pass |
| `nearmiss.per_operator_yield` | {"arg_swap": 0.2913, "converse": 0.5857, "drop_hypothesis": 0.7737, "off_by_one": 0.6216, "operand_substitution": 0.6378, "relation": 0.6159, "strengthen_hypothesis": 0.6861, "weaken_hypothesis": 0.6926} | — | report-only | §7.1 names four mutation families and this pass runs 8; a single yield would hide a family that never produces a surviving mutant. arg_swap 15349/52693 (0.2913), converse 26647/45493 (0.5857), drop_hypothesis 35198/45493 (0.7737), off_by_one 15379/24741 (0.6216), operand_substitution 14081/22076 (0.6378), relation 12794/20773 (0.6159), strengthen_hypothesis 5827/8493 (0.6861), weaken_hypothesis 3636/5250 (0.6926) | pass |
| `nearmiss.premise_coverage` | 0.5185 | — | report-only | 45300 of 87373 premises attempted have at least one verified near-miss. 941 premises had a file context that did not elaborate — an S2/S3 fact about the file, counted outside `attempted` rather than charged to a mutation | pass |
| `nearmiss.primed_name_frac` | 0.8217 | — | report-only | mutants whose name fell back to a prime, against mathlib's own primed-name rate of 0.0799 over the same premises. A tier where every slot ends in `'` is one a model filters on a single character; the per-operator renaming exists to keep this near the corpus's own rate | pass |
| `nearmiss.reject_frac` | 0.4271 | — | report-only | 96101 of 225012 candidate mutants failed at least one of the three sides. Outcomes: ok 83129, ill-formed 50388, ok-eq-na 45782, provable 37353, repl-error 6107, equivalent 2253. A bounded battery makes this a one-sided error in the safe direction — a mutant that IS equivalent but that the battery cannot see survives, so the bound inflates the bank rather than corrupting the corpus | pass |
| `nearmiss.repl_commands` | 486139 | — | report-only | REPL commands over the pass, 250938.2 s of elaboration in 0.0 s wall at ? workers. Each mutant costs up to three: well-formed, not provable, not equivalent | pass |
| `nearmiss.three_sided_frac` | 0.6449 | — | report-only | of 128911 accepted mutants, the fraction side 3 actually returned a verdict on. THE REST SPLIT TWO WAYS AND THE SPLIT MATTERS: 44661 left the conclusion unchanged, so side 3 is `X ↔ X` and vacuous BY CONSTRUCTION — that is the whole binder-mutation family and it is fine. The other 1121 DID change their conclusion, side 3 was posed, and the equivalence goal itself failed to elaborate: undecided, not not-applicable, and weaker evidence than either. Both were stored under one reason string until a test asserted `ok-eq-na` implied an unchanged conclusion and found the ones where it did not | pass |

## Open gaps

- **GAP-M2-004** (medium) blocks [] — nearmiss.per_example is 1.776 against the pre-registered 3.0 — the gate FAILS and S7 is red on it. The number decomposes into two independent shortfalls and neither is the pass being too small: every one of the 87,373 cited theorems was attempted and 0 chunks failed. (1) STRUCTURAL: 31.91% of the 146,726 examples have no dependency at all, and §7.1 defines a near-miss as a mutation of a true dependency, so those can never have one however large the bank grows; over the examples that do have a dependency the mean is 2.608. (2) COVERAGE: only 45,300 of 87,373 attempted premises (51.85%) yielded a surviving mutant, so about half the dependency slots point at a premise the eight operators cannot mutate. At full premise coverage the same yield gives about 3.43, so the gate is reachable — by widening the operators, not by running longer.
- **GAP-M2-003** (medium) blocks [] — 82.9% of verified near-miss mutants carry a DISAMBIGUATORS suffix ('  '' ₂ ₃ ₄ _aux _left _right …) against 7.44% of the 110,181 cited premises in mathlib itself — an 11x gap on a single trailing character. A model can classify a near-miss slot by its name without reading its type, which is the one thing §7.1 built the tier to prevent: 'forces reading the type, not the shape'. Per suffix, mathlib's rates are ' 3.86%, _left 1.49%, _right 1.39%, ₂ 0.44%, everything else below 0.2%.
- **GAP-M2-002** (low) blocks [] — The BM25 k1/b sweep has no interior optimum over the premise universe. `b` is capped at 1 by definition and the argmin sits there; `k1` has no ceiling and mean-rank-of-true-deps improves monotonically as term-frequency saturation is removed — 9,397 at k1=2, 8,901 at 6, 8,783 at 10, 8,698 at 20 (`bm25.grid` at b=1.0, this report's own rows), each extension buying less than the last. The shipped k1=20 is the flattest point of a plateau, not a stationary point. Worse for the tier specifically: the pre-registered objective and the head of the ranking DISAGREE — recall@10 peaks at k1=3.0 (0.2609, the artifact's own sweep) and falls to 0.2356 at the selected k1=20, while mean rank keeps improving. Mean rank is dominated by the tail; `retrieval-hard` draws from the head.

## Gaps closed at this stage

- **WR-27** (major) — Two S6 split-fraction rows carried a numeric target and a tolerance glyph and passed five arguments to a row builder whose sixth is the verdict, so neither was compared to anything: shard.temporal_test_frac rendered `pass` at 0.030427 against a displayed 0.05, 39% below it, and the 0.05 appeared nowhere in gates.toml.
  - closed by: The two split-fraction rows are no longer displayed against a target they are not judged against. `shard.temporal_test_frac` is report-only with its FILE basis stated (the split holds out 5% of files, 360 of 7,204 = 4.997%, which is 3.04% of declarations — a defensible construction that was reported against the wrong denominator). `shard.novel_premises_test_frac` IS constructed on declarations, so it is judged there against `[S6.thresholds].novel_premises_test_frac = 0.05 +/- 0.005`, pre-registered rather than a literal in the emitter, and the verdict is computed. `tests/unit/test_data_build_rows.py` pins both halves plus the general form — no row may carry a numeric target it is not judged against — and re-derives S6's own figures from the committed SUMMARY.json.
- **WR-28** (minor) — `shard.premise_truncated` interpolated a missing `detail['lp']` and so read 'premise slots cut at Lp=.', and paired a per-citation count (7,845) with a hand-typed 7.2% that is a fraction of a different population.
  - closed by: The row now reads `Lp=64` (the geometry constant, since the build's detail dict carries no `lp` key and never did) and states its own denominator: 7,845 truncated slot WRITES over 474,740 dep-set memberships = 1.65%. The two other populations are named beside it rather than one of them being hand-typed next to a count of the other — `premise.under_lp_frac` 0.928 over 100,853 DISTINCT premises (7.2% not fitting) and `premise.under_lp_weighted_ms16k` 0.965 citation-weighted (3.5%).

## Do not proceed if

> True dependencies appear in any row's hard-negative list (`gold_in_hard_negatives_max`, exact); or
> the BM25 scorer disagrees with the brute-force reference beyond `bm25_vs_bruteforce_tol`. RESTATED
> 2026-08-01 against the tiers that still exist (WR-44): until S7b this clause also demanded
> near-misses "FOUR-sidedly REPL-verified" and rejected a mutant whose own binder set is
> inconsistent — a construction the project no longer builds. The bank ran three-sided, was measured,
> and was withdrawn with its tier; it is kept only as the paraphrase tier's raw material, and no
> `BASE` slot is built from a mutant. The inconsistent-binder check survives as
> `nearmiss_inconsistent_max`, whose live rationale is S7b's — see the comment beside the key.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
