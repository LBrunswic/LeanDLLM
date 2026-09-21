# Lane: distractors and problem difficulty

You are auditing **one aspect** of the SCMD Lean corpus: whether `BASE` poses an honest selection
problem. You do not fix anything and you do not write into `reports/`.

**Substitute before dispatch:** `<CORPUS>` = shard name, `<CORPUS_ID>` = its id.

## The question you own

**C1** — the claim the project rests on — is that with `BASE` given and sufficient, proving becomes
*selection and arrangement over a finite presented set*. That claim is only as good as the
distractors. If the wrong premises are obviously wrong, the task is easier than it looks and `pass@k`
overstates. If the tiers cannot be filled, the realised curriculum is not the specified one.

- **Tier mixture** — three tiers since S8b: `random`, `sibling`, `retrieval_hard` (`near_miss` was
  built, measured and **withdrawn**). Curriculum runs `(0.70, 0.25, 0.05)` → `(0.10, 0.25, 0.65)`.
- **Realised vs nominal vs achievable** — the distinction that acquits or indicts the sampler.
- **Retrieval hardness** — BM25 `k1`/`b`, and whether "hard" negatives are actually hard.
- **Slot uniformity** — is the gold premise uniformly positioned over `[0, K)`?
- **Usability** — can a distractor even be *named* in the scope the verifier elaborates in?

## Already measured, and two rows are RED on purpose

**Do not re-report these as discoveries.** Both were pre-registered and deliberately not widened:

| row | measured | bound | gap |
|---|---|---|---|
| `assemble.k_freq_maxdev` | **0.012705** | 0.0041 | **GAP-M2-011**, `open-red-at-S8b` |
| `assemble.tier_mix_maxdev` | **0.039** | 0.0041 | **GAP-M2-012**, `open-red-at-S8b` |
| `mixture_vs_achievable_maxdev` | **0.0** | 0.0041 | passes — which is the point |
| `assemble.slot_chi2` | 57.015 (S8) | ≤ 111.9 | passes |
| `k_drawn_maxdev` | 0.000545 | 0.0041 | passes |

`mixture_vs_achievable_maxdev = 0.0` **acquits the sampler and indicts the specification**: the
`sibling` pool cannot be filled — realised 0.2110 against a nominal 0.25, ceiling ≈ 0.1955. And
`k_freq_maxdev` has a **closed form**, `E[maxdev] = P(|gold| > 8)/4`, which predicts the measured
0.012705 to within 0.000092; the 0.0041 bound would need `P(|gold|>8) < 0.0164` against a measured
0.050452, so **it was never satisfiable** and S8's pass was the pre-join tail, not the gate working.

BM25 (`reports/S7-M2-dataset.json`): `k1 = 20.0`, `b = 1.0`, `mean_rank_true_deps = 8698.15`,
`gold_in_hard_negatives = 0`, `hard_over_random = 50.6975`, and **`discriminability_gap = −21.8217`**
— gold 32.6674 against 54.4892 for the top-16 hard negatives. **A negative gap is the good
direction**: the hard negatives are lexically *closer* to the target than the gold premises are, so
the tier is not filterable by lexical score.

**GAP-M2-002** (`open-measured-at-S7` → `open-escalated-to-S17`): the `k1`/`b` sweep has no interior
optimum. Mean rank improves monotonically to the no-saturation limit — Lean has no stopwords, no
synonyms, no rhetorical repetition — and `doc/lean-dataset-review.md` turns that reason into a
number: **there is no saturable head to saturate** (most-cited premise = 0.451% of citations). Head
and tail disagree: recall@10 peaks at `k1 = 3.0` (0.2609) and falls to 0.2356 at the shipped `k1=20`.

**S7c**: a distractor premise is usually **not nameable** in the target's header env. Per-example
usability of an unfiltered K=64 draw is **2.4e-13** minted / **7.9e-10** hypothesis; the in-closure
filtered draw fails the 0.99 bar on both substrates (0.947006 / 0.952118).

## Where difficulty is currently unmeasured — the real work

`doc/lean-dataset-review.md` §6 names this explicitly:

> **Per-tier distractor difficulty.** BM25 has a sweep and near-miss had three-sided REPL
> verification, but nothing scores a realised shard's slots by tier for "was this actually hard".
> The `random` tier has no quality measure at all.

That is the lane's headline opportunity. The second half is `qu2021rocketqa`'s: **a top-scoring
non-dependency is not a non-premise**, and the head of the ranking is where usable-but-uncited
siblings concentrate — so the false-negative rate wants sampling **per `k1`**, which is owed and
never done.

Note also that **`[S21]` does not re-inherit** `k_freq_maxdev`, `slot_chi2*`, `mixture_*` or
`name_collision_max` from `[S8b]`. For a multi-library corpus those properties are currently
ungated. Check before asserting it; the census prints the triage.

## Instruments

| pass | what it gives | cost |
|---|---|---|
| `python -m scmd.data.cli bm25` | `k1`/`b` sweep, gold-vs-hard gap, exclusion gate | ~10 min |
| `python -m scmd.data.cli --pure assemble --stage S8b --examples N -w 6` | slot uniformity, K draw, realised mixture, tier ceilings | ~2 h at full corpus; use `--examples` |
| `python tools/measure/sibling_supply.py` | can `sibling` be filled — supply ceiling under each reading of §7.1 | ~12 min |
| `python tools/measure/slot_closure.py` | can a `BASE` slot's premise be *named* in the verifier's scope | minutes, no REPL |
| `python tools/measure/premise_frequency.py` | the citation shape the pools draw against | ~30 s |

## Traps specific to this lane

- **A mixture specified as a *fraction of K* is only satisfiable by pools that scale with K.** That
  is GAP-M2-012's root and it is a §7.1 **specification** question, not a fact about mathlib.
  `references/notes/karpukhin2020dpr.md` maps `sibling` to DPR's *gold-of-other-queries*, unbounded
  in K; `whitepaper.md`'s §7.1 tier table (the `sibling` row, currently line 985) defines it as
  *same file / same namespace*, which is O(1) in K. **The whitepaper now says outright that it
  defines the tier twice, incompatibly**, and carries the amendment plus a pre-registered
  `sibling_scope_ladder` so the rung is taken by rule rather than after seeing which one clears.
  Re-grep the line number before quoting it — this document moves.
- **The `sibling` shortfall is coupled to S7c.** `sibling` has near-gold slot resolvability (0.9974
  witness / 0.9778 type — a same-file premise is in the target's import closure by construction), so
  redistributing its shortfall to `retrieval_hard` costs **6.39×** in per-example usability.
- **`distractors._take` used to walk the whole 100,853-name premise universe per example** to remove
  a mean of 3.6 banned names. 42.68 ms per 16-example micro-batch against a 16.87 ms budget.
  `_EligibleView` took it to 2.63 ms. If you touch the draw, measure it.
- **`PremisePools` has no `bank` field since S8b.** Its fields are `universe, module_of, by_module,
  by_namespace, universe_index`.
- **Slot names are randomised**, so a distractor's mathlib name is a string the model never sees.
  Charging `Lp` for it measures nothing; `NAME_LP = 8` is the budget that matters. The randomised
  generator's suffix distribution must match the **cited** population (7.35% suffixed, not the 5.50%
  declared rate) or the suffix becomes the tell with the opposite sign.
- **Every `BASE` slot must carry a TRUE statement.** The `near-miss` tier was built (128,911 verified
  mutants, 69.7 REPL-hours) and **withdrawn**: a false premise lets a model derive `False`, close any
  goal, and score on verified pass@1 without selecting anything.
- **`hard_negatives.json` is a 395 MB cache and is refused unless its `key` matches exactly**
  (`n_docs`, `k`, `k1`, `b`, `basis`). A silent re-use across parameterisations is not possible —
  do not "fix" that check.

## What to return

For each finding, all three roots: **(a)** measurement + instrument + `corpus_id`, **(b)** the
`file:line` that causes it, **(c)** the gate or reference that warrants it, or an explicit statement
that nothing does — and here that last clause bites, because two of the RED rows are red against
bounds whose derivation is now known to be unsatisfiable.

Report positives: `gold_in_hard_negatives = 0` and a negative discriminability gap are both real
evidence that the task is not trivially filterable.

Return: findings, fragility candidates, and what you did not measure and why.
