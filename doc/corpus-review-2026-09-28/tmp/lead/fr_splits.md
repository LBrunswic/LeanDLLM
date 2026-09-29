## 7 · Fragility register candidates

### FR-S1 · The `novel_premises` tie-break
**Code:** `scmd/data/splits.py:548` — `return (min((counts[d] for d in deps), default=1 << 30), key(decl) if key else decl)`, consumed at `:553`.
**Holds:** the `novel_premises` test side = the lexicographic prefix `ADEInequality.admissible_E6` …
`LinearMap.toMvPolynomial_constantCoeff` (34,716 of 223,489 eligible); 15,610 shims; 0 solutions.
**Silent failure:** any change to the ELIGIBLE set's names — a mathlib rename, a new source whose names
sort early, a deps change making one more theorem eligible — slides the cut and changes membership;
a source whose names sort first takes the held-out budget first. `novel_premise_violations` stays 0 and
`novel_premises_test_frac` stays 0.05, because both are properties a lexicographic slice satisfies.
**Guarded by:** `test_the_split_is_deterministic_in_the_input_order` (`test_data_splits.py:146-150`)
asserts only determinism; `test_every_test_theorem_cites_a_premise_no_training_theorem_cites`
(`:128-135`) passes on a lexicographic slice. Nothing can fail on it.

### FR-S2 · The near-dup signature
**Code:** `scmd/data/cli.py:2505` — `statements[name] = target_text(d)` (with `premise.py:158-159` and
`splits.py:577`).
**Holds:** `shard.near_dup_frac` 0.345029, `near_dup_frac_{temporal,novel_premises}`,
`cross_library_dup_frac` 0.088272 — every near-dup figure since S6.
**Silent failure:** any edit to `target_text` moves every near-dup row without the corpus changing —
v5d's planned GAP-M2-032/033 fixes rewrite exactly this text, and stripping the name alone moves
`temporal` 12 → 178; conversely 31.6% of statements can never be flagged as a renamed restatement.
**Guarded by:** unit tests feed name-free bodies (`test_data_splits.py:176-183`) and cannot see the
call site; no test asserts the build passes bodies or keeps numerals.

### FR-S3 · The per-source file shuffle over a three-source FLT
**Code:** `scmd/data/splits.py:192-195` (`seed0_split` per source) with `config/hosts/node1-v5.toml:103-151`.
**Holds:** 2,637 straddling FLT problems; 1,274 + 1,286 shim/solution splits; the `file` test side.
**Silent failure:** one file change under `P2M/` or `Theorems/` re-draws most of that source's holdout,
because `seed0_split` shuffles POSITIONS of a sorted list. Measured on a 29,513-file list with the
same code shape (s14): one file added keeps 396 of 1,475 held-out files, one removed 207, one renamed
so that its sort position moves 72 — chance level. A problem added to FLT's next pin therefore moves
~three quarters of the FLT `file` test side with no error. The family split that would keep a problem
on one side is on an unmerged branch, and it draws families with the same positional shuffle, so it
fixes the straddle but not this sensitivity.
**Guarded by:** nothing on `corpus/v5c-premise-boundary`; `[S44]`'s
`test_family_split_never_separates_a_problem_and_is_the_identity_on_the_sentinel_key` exists only on
`worktree-bridge-cse_011T8FpNDxvBqdHPiFJvz3eR`.

### FR-S4 · First-wins file for a duplicated name
**Code:** `scmd/data/cli.py:2500-2501` — `if name not in decl_files: decl_files[name] = d["file"]`, written
name-keyed by `scmd/data/build.py:1151-1154`.
**Holds:** the side of 969 duplicated names over 4,023 rows; 157 held-out-file rows assigned train.
**Silent failure:** any change to record order (re-extraction, module walk order, a merged records
file) flips which copy's file decides the side; `leakage_count` stays 0 by construction.
**Guarded by:** the xfail(strict) synthetic test (`test_data_splits.py:302-335`) — it flips only on its
own literal; nothing reads the realised count from a shard.

### FR-S5 · Name-exact frozen-eval forcing
**Code:** `scmd/data/splits.py:507-509` — `present |= want & (sp.train | sp.test)`; `to_move = (want & sp.train)`.
**Holds:** `frozen_eval_population_leak` 0; 29 names "absent".
**Silent failure:** every mathlib rename between the populations' pin (fabf563a) and the corpus pin
turns an eval target into an "absent" name whose renamed twin trains (`Set.sep_setOf` →
`Set.sep_ofPred`); a mathlib re-pin forward multiplies it; the row still reads 0.
**Guarded by:** `test_force_holdout_*` (`test_data_splits.py:811-851`), name-level only.

### FR-S6 · The single-date "unavailable" branch
**Code:** `scmd/data/splits.py:444-447` — `elif rec["n_distinct_dates"] < 2: rec.update(status="unavailable", …)`.
**Holds:** `temporal` = mathlib-only, 5,203 rows; FLT contributes nothing.
**Silent failure:** a re-acquired FLT checkout with more than one commit makes FLT "available" and
moves ~1/20 of its files — helpers with copies on the train side included — into `temporal` test,
with no rule change and `temporal_test_frac` report-only.
**Guarded by:** `test_the_per_source_rule_declares_a_single_date_source_unavailable`
(`test_data_splits.py:752`) — synthetic, can fail; nothing constrains the realised proportion.

---

