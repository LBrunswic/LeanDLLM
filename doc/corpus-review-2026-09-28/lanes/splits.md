# Lane: splits, leakage and contamination — corpus_v5c

**corpus_v5c · `corpus_id d8edcd7502f2560e53864e5f8ea995408613d3b739ee253490532574cb0e2386` · node1 ·
2026-09-28 · code `corpus/v5c-premise-boundary` @ `0fc3df9` (built at `508d056`)**

Analysis, not evidence. Read-only; no Lean. Every figure below is **[m]** node1 2026-09-28 by a scratch
instrument in `/data/scmd/scratch/v5c-review/tmp/splits/` (listed in §11), re-derived from the shard,
`splits.json`, the atlas and `canon_v9/records.jsonl` (sha `c9e9691d…`, the manifest's `records_sha`),
or quoted from `reports/S43c-M2-dataset.json` / `SUMMARY.json`. Code is cited in
`~/LeanDLLM/.claude/worktrees/v5c`. "Trainable" = train-side on all three splits, the set
`ShardSource` trains on (`split_indices(side="train")`, `scmd/data/splits.py:1157-1196`).

Three statement bases are used, and the difference between them is itself a finding (F4):
**A** = the build's own near-dup signature (`target_text`, which begins with the resolved name);
**B** = the same text with the leading name removed (what `shingles`' docstring says it must be given);
**X** = exact: byte-identical statement body (whitespace collapsed) and, where stated, byte-identical
proof. A and B use the build's `shingles` (3-grams, single-letter binders and numerals dropped) at
Jaccard ≥ 0.9; X uses no normalisation at all, so it is a lower bound on real copying.

---

## 0 · The answer

**Train and held-out are apart by NAME and not by CONTENT.** The name partition is exact
(leakage 0, every row assigned, `splits.json` ≡ atlas columns, all three splits re-derive from the
build's own functions). But **12,570 of the 35,468 `file` held-out rows (35.4%) have a trainable row
with a byte-identical statement body AND proof**, and **13,002 of the 72,733 held-out rows of the
union (17.9%)**. For FLT solution helpers held out on `file` it is **12,447 of 21,767 (57.2%)**.

**What the cross-boundary twins are.** Not mathlib/FLT duplicates — those are 11 statement pairs in the
whole corpus. They are FLT against FLT, by two mechanisms:
1. **the same helper lemma copy-pasted into many FLT solution files** (84% of `file` twins under the
   build's instrument; of the 9,985 held-out FLT names with a twin in another problem, 92.5% have one
   with a byte-identical proof and 67% one under the same local name; 717 have ≥ 20 trainable copies;
   the largest copy group is 102);
2. **one FLT problem split across the wall**: a `Theorems` shim states exactly what its `P2M/Sol`
   solution proves and they live in different files of different "sources", which the per-source
   file shuffle separates (2,637 of 2,798 FLT problems with a held-out row straddle `file`), and
   which `novel_premises` separates by construction (15,610 shims held out; every one cites its own
   trained solution as a once-cited premise, 2 of them also a once-cited definition).

**What held-out pass@k would measure.** On FLT helpers, recall of a trained proof. On held-out shims,
picking the BASE slot whose type restates the target. On mathlib — including the frozen eval
populations that are the project's cross-arm ranking key — mostly generalisation: 0.6% (`file`),
0.6% (`novel`), 1.7% (`temporal`) exact trained copies, and **0 proof-level twins among heldout600 /
pinned200 under the build's instrument** — with one leak the build cannot see
(`Set.sep_setOf` → renamed `Set.sep_ofPred`, identical statement and proof, trainable).

**And `novel_premises` is an alphabetical slice.** Its test side is exactly the first 34,716 of 223,489
eligible names in lexicographic order (`ADEInequality.admissible_E6` … `LinearMap.toMvPolynomial_constantCoeff`),
because every eligible theorem ties at rarity 1. That has been true of every corpus since S6.

---

## 1 · The splits as built

| split | rule (code) | held-out names / rows | frac (names) | held-out rows by role | re-derived |
|---|---|---:|---:|---|---|
| `file` | per-source `seed0_split` union, + 728 frozen eval names forced (`splits.py:182-200`, `:478-519`) | 35,397 / 35,468 | 0.050979 | helper 21,767 · mathlib 10,167 · shim 1,446 · solution 1,426 · definition 662 | shas `5cf319ed/39139e9f/072db00b/492aba89` identical; every non-duplicated, non-forced row's side = its own file's (s3) |
| `temporal` | per-source cut, band [0.03, 0.12] (`splits.py:389-467`) | 5,203 / 5,203 | 0.007493 | mathlib 5,203 (FLT "unavailable") | symmetric difference **0** (s11) |
| `novel_premises` | cites a premise cited once corpus-wide, first `len//20` by `(min count, name)` (`splits.py:522-558`) | 34,716 / 34,926 | 0.049999 | mathlib 17,135 · **shim 15,610** · definition 1,657 · helper 524 · **solution 0** | test set **equal**, violations **0** (s6) |
| three-way trainable | `split_indices(side="train")` | 621,886 / **624,660** (89.57%) | | helper 408,416 · mathlib 162,739 · solution 26,887 · definition 13,879 · shim 12,739 | |
| held-out union | | 72,453 / **72,733** (10.43%) | | mathlib 30,514 · helper 22,279 · shim 16,279 · definition 2,235 · solution 1,426 | |

Pairwise overlap of test sides (rows): file∩temporal 346 · file∩novel 1,920 · novel∩temporal 637 ·
all three 39. `splits.json` has 694,339 names = `decls.txt`'s distinct names; **0 row disagreements**
between a positional re-read of `splits.json` and the atlas's `split_file / split_temporal /
split_novel_premises` on each of 697,393 rows (s0).

---

## 2 · Near-twins across the boundary, per split

Held-out NAMES with ≥ 1 twin on the train side. The first column is the build's own row; the rest
compare against the trainable set, which is the set a run actually sees.

| population | build: A vs own train side | A vs trainable | B vs trainable | X: exact body+proof, rows | X: exact body, rows |
|---|---:|---:|---:|---:|---:|
| `file` (35,397 n / 35,468 r) | **12,213 = 0.345029** | 11,564 = 0.3267 | 15,674 = 0.4428 | **12,570 = 0.3544** | 14,938 = 0.4212 |
| `temporal` (5,203) | **12 = 0.002306** | 12 = 0.0023 | 169 = 0.0325 | 86 = 0.0165 | 107 = 0.0206 |
| `novel_premises` (34,716 n / 34,926 r) | **15,099 = 0.434929** | 14,429 = 0.4156 | 15,067 = 0.4340 | 359 = 0.0103 | 14,651 = 0.4195 |
| union (72,453 n / 72,733 r) | — | 25,320 = 0.3495 | 30,186 = 0.4166 | **13,002 = 0.1788** | 29,001 = 0.3987 |
| frozen `heldout600` (580 present) | — | 4 = 0.0069 | 22 = 0.0379 | 3 = 0.0052 | 9 = 0.0155 |
| frozen `pinned200` (191 present) | — | 3 = 0.0157 | 19 = 0.0995 | 1 = 0.0052 | 6 = 0.0314 |

The build column reproduces `SUMMARY.json` **to the unit** on all three splits by an exact AllPairs
search (s4, 87 s), and on `file` and `temporal` also by calling the build's literal
`near_duplicate_pairs` on the same statement dict (s2: 12,213 / 35,397 in 2,431 s; s2b: 12 / 5,203 in
149 s). The build's rare-shingle blocking loses **0** pairs on basis A (s4 models it
pair by pair), 10 / 3 / 0 on basis B.

---

## 3 · What the cross-boundary twins are

Held-out names with a trainable twin, classified by atlas role, library and `solution_key` (the FLT
problem, `scmd/data/atlas.py:206`). Exclusive class, priority as listed. "Proof twin" = the twin's
first-wins `proof_source` also has Jaccard ≥ 0.9 (s5, s5b). **The row-by-row answer to "which rows"
is `/data/scmd/scratch/v5c-review/tmp/splits/cross_boundary_twins.tsv`**: all 30,186 held-out names
with a trainable twin (every basis-A and exact-body twin is inside basis B's set), each with the
split(s) holding it out, its best twin, the class, statement and proof J, and the two exact flags (s15).

| class | `file` A | `file` B | `novel` A | `temporal` A | proof twins (file A) |
|---|---:|---:|---:|---:|---:|
| **FLT, different problem** (helper ↔ helper mostly) | **9,721** | 13,472 | 299 | 0 | **9,342 (96%)** |
| **shim ↔ its own solution** | 1,777 | 1,806 | **14,011** | 0 | 31 |
| same FLT problem, other pair | 38 | 42 | 34 | 0 | 8 |
| mathlib ↔ mathlib | 26 | 281 | 85 | 12 | 15 |
| FLT ↔ mathlib | 2 | 73 | 0 | 0 | 1 |

**The FLT cross-problem class is copying, not re-proving** (s8, `file`, basis A, 9,985 held-out FLT
names with an other-problem trainable twin): **9,240 (92.5%) have a twin whose proof is
byte-identical**, 6,721 (67.3%) a twin with the **same local name** under another problem's
`P2MW.S_<stem>.` prefix (e.g. `…CellDissection_exists_primitives_jump_eq_zero_of_dualTree.CellPeriods.hasDerivAt_γ`
held out, `…CellDissection_exists_int_pathIntegral_eq_sum_periods_add_sum_residues.CellPeriods.hasDerivAt_γ`
trained, J = 1.0, identical proof). Copies per held-out name: 1 → 3,135 names; ≥ 20 → 717. Corpus-wide
(X, s10): **73,986 groups of names sharing an identical statement body and proof; 176,133 names
(25.4% of 694,339) are copies of another**; the largest group is 102 copies of one ModularCurve helper.

**mathlib ↔ FLT is negligible.** `cross_library_dup_frac` 0.088272 re-derives exactly with the build's
own `cross_source_duplicates(method="prefix")` (47,040 pairs, 61,291 declarations, 65 s, s9) and is
**FLT against itself**: flt_p2m↔flt_theorems 43,574 · flt_definitions↔flt_p2m 3,441 ·
flt_definitions↔flt_theorems 14 · **flt_p2m↔mathlib 9 · flt_definitions↔mathlib 2**. The 11
mathlib pairs are FLT restating a mathlib lemma (e.g. `Polynomial.prod_comp` as
`…P2MKcG0RatKPow.finset_prod_comp` in four problems, `DirichletCharacter.re_log_comb_nonneg'` in three);
2 of them straddle `file`, 2 are trainable↔held-out. The `ForMathlib/` vector `[S21]` was written for
does not occur here.

**mathlib ↔ mathlib twins are parallel APIs, mostly genuinely different theorems.** Under A:
`AEMeasurable.mul_iff_left/right`, `StronglyMeasurable.fst/snd`, `groupCohomology/groupHomology.
mapShortComplexH2_id_comp` (proof J ≈ 0); the temporal 12 are newer files copying older APIs
(`ContRepresentation.Equiv.ext` ↔ `Representation.Equiv.ext`, `PartialHomeomorph` ↔
`OpenPartialHomeomorph`, `LieRinehartSubalgebra` ↔ `LieSubalgebra`), 11 of 12 with equal proofs.

---

## 4 · What a held-out number would measure

Rows, mutually exclusive, first match wins, against the trainable set (s5b, basis A — the build's
instrument; basis B in brackets). *recall*: a statement twin whose proof is also a twin. *shim_slot*: a
held-out shim whose own solution trains — its gold proof is `by p2m_exact_reverting @_root_.⟦Pj⟧`
where slot j's type IS the target (dossier row 669905). *stmt_only*: statement seen, proof not.
*degenerate*: no twin, proof is one trivial closer (atlas `is_degenerate`).

| population | recall | shim_slot | stmt_only | degenerate | clean |
|---|---:|---:|---:|---:|---:|
| `file` 35,468 | **9,408 (26.5%)** [13,013 = 36.7%] | 1,222 (3.4%) | 945 (2.7%) | 738 (2.1%) | 23,155 (65.3%) |
| … of which helper rows 21,767 | **9,293 (42.7%)** [12,778 = 58.7%] | — | 304 | — | 12,170 |
| … solution rows 1,426 | 61 | — | 594 (41.7%, seen as the shim's target) | — | 771 (54.1%) |
| … mathlib rows 10,167 | 15 [100] | — | 11 | 738 | 9,403 (92.5%) |
| `temporal` 5,203 | 11 [110] | — | 1 | 541 (10.4%) | 4,650 (89.4%) |
| `novel_premises` 34,926 | 225 (0.6%) | **14,011 (40.1%)** | 296 | 499 | 19,895 (57.0%) |
| union 72,733 (the held-out LOSS population, `scmd/eval/heldout.py:267-269`) | 9,639 (13.3%) [13,490 = 18.6%] | 14,570 (20.0%) | 1,225 | 1,722 | 45,577 (62.7%) |
| frozen `heldout600` 580 | 0 [3] | — | 4 | 33 (5.7%) | 543 (93.6%) |
| frozen `pinned200` 191 | 0 [5] | — | 3 | 23 (12.0%) | 165 (86.4%) |

So: an FLT held-out pass@k on `file` is roughly half a memory test; a `novel_premises` pass@k is 40%
slot-matching; a held-out loss over the union is one-third statement- or proof-contaminated; the
mathlib rows — and the frozen populations every cross-corpus comparison is keyed to — are clean
enough that the ambient floor (GAP-M7-007; 12% of pinned200 is a degenerate one-closer proof on v5c)
matters more than contamination.

---

## 5 · Findings

Each carries (a) measurement + instrument + corpus_id `d8edcd7502f2560e`, (b) the code that causes it,
(c) the warrant, or a statement that nothing warrants it.

### F1 · Copied FLT helpers put a trained proof behind 35% of `file` held-out rows — **major**
- **(a)** X (s10): 12,570 / 35,468 `file` rows have a trainable row with a byte-identical statement
  body and proof; helpers 12,447 / 21,767 (57.2%), definitions 52 / 662, mathlib 63 / 10,167, solutions
  8 / 1,426, shims 0. Union 13,002 / 72,733. Corpus-wide 176,133 names (25.4%) are exact body+proof
  copies of another. Mechanism (s8): 92.5% byte-identical proof, 67.3% same local name.
- **(b)** Nothing in the pipeline groups copies: `build_examples` emits every block; the only split
  unit is the FILE (`scmd/data/splits.py:192-198`); the family key `solution_key_of`
  (`scmd/data/atlas.py:206`) joins one problem's shim, solution and helpers but not a helper copied into
  another problem; `cross_source_duplicates` never takes a `Split` and has no drop path
  (`splits.py:864-1006`; stated in `config/gates.toml:3370-3373`).
- **(c)** `[S21].near_dup_frac_max = 0.005` (`gates.toml:3336`) is the only bound; `[S43c]` carries it
  report-only (RED, GAP-M2-029). `[S44]` (`85b3e86`, **unmerged, unpushed** branch
  `worktree-bridge-cse_011T8FpNDxvBqdHPiFJvz3eR`) names "helper <-> helper across problems" as the
  candidate residue; the v5b design doc calls a statement-level dedup "the maintainer's call". Nothing
  warrants training and testing on the same helper.

### F2 · The per-file split separates one FLT problem across the wall again — **major**
- **(a)** s0: of 2,798 FLT problems (`solution_key`) with a `file`-held-out row, **2,637 straddle**;
  21,664 of 24,639 FLT `file`-test rows (87.9%) have a train-side row of their own problem. Shim and
  own solution: shim held out / solution trained 1,274; solution held out / shim trained 1,286; both
  held out 136; both trained 25,567. v5b under the same rule: 2,642 straddling (doc
  `arch-family-v5b-2026-09-23.md` at `441a895`).
- **(b)** `file_split_multi` shuffles each source independently (`scmd/data/splits.py:192-195`, called
  at `scmd/data/cli.py:2524`) and FLT is configured as three sources over one repository
  (`config/hosts/node1-v5.toml:103-151`: `P2M` 29,513 files, `Theorems` 29,511, `Definitions` 1,450),
  so a problem's `Theorems/Thm_<stem>.lean` and `P2M/Sol/S_<stem>.lean` are drawn independently.
- **(c)** The per-source rule is warranted for mathlib (`[S20].holdout_file_count`, `splits.py:183-188`);
  nothing warrants splitting an FLT problem. The family split that repairs it (`[S44]`,
  `family_split_rule`, straddle 2,642 → 0 on v5b) exists only on the unmerged branch — `git
  merge-base --is-ancestor 0a35a91 0fc3df9` is false — and `[S44]`'s stop clause is scoped to "the
  corpus_v5b architecture family", so nothing on v5c's branch refuses a v5c run on this split.
  [d] On v5c it would remove the shim↔solution class (~15% of `file` twins); what remains under the
  build's instrument is ≈ (9,721 + 26 + 2) / 35,397 ≈ 0.275, consistent with v5b's measured 0.280809
  after its resplit. It does not touch F1.

### F3 · `novel_premises` is the alphabetical prefix of the eligible theorems — **major**
- **(a)** s6: the rebuilt split equals `splits.json`'s test side; 223,489 eligible, **min citation
  count over every eligible theorem = {1}**, test = the first 34,716 by name: `ADEInequality.admissible_E6`
  … `LinearMap.toMvPolynomial_constantCoeff` (first eligible train: `LinearMap.toMvPolynomial_eval_eq_apply`).
  No test name starts with M–Z; every `P2MW.*` row (all 28,313 flagship solutions) sorts after the cut,
  so the split holds out **0 solutions**; top namespaces AlgebraicGeometry 4,139 · CategoryTheory
  3,976 · AutomorphicForm 2,483 · CerednikDrinfeld 2,340. **15,610 shims (53.8% of all shims) are test,
  and every one of them is "novel" through its own `P2MW.S_<stem>.solution`** (2 also through a
  once-cited definition) — a trainable row whose statement is the shim's (body J = 1.0). For 30,181 of the 34,716 test names a once-cited premise is
  itself an emitted row; those premise rows sit train-side on `novel` in 29,724 cases, test-side in
  4,258. corpus_v2 / v3 / v5a / v5b: test sides run
  `ADEInequality.Admissible.one_lt_sumInv` … `Equiv.optionCongr_one` / `Equiv.Perm.IsCycleOn.conj` /
  `ModularCurve.modularUnitSeries_mul` / `Matrix.PosSemidef.inv_sqrt` — the same prefix shape.
- **(b)** `scmd/data/splits.py:546-553`: `rarity = (min count, name)` and `eligible` requires a
  count-1 premise (`:551-552`), so the first key is constant and `sorted(eligible, key=rarity)[:want]`
  is a lexicographic cut. Unchanged since `86ec885` (S6, 2026-07-31). The shim case comes from v5c's
  depth-1 deps giving every shim its solution (`deps_ilean_v5c.jsonl`, e.g.
  `AbsoluteValue.Completion.isUltrametricDist_of_isNonarchimedean → …solution`).
- **(c)** The docstring's intent, "the theorems taken are the ones the training set can most afford to
  lose" (`splits.py:538-539`), is vacuous under the tie. LeanDojo (`yang2023leandojo` §4,
  `references/pdf/2306.15626.pdf` line ~629) defines only the property. **Nothing warrants a
  lexicographic draw**, and R4's condition 3 on corpus_v2 was read on an A–E slice (9,641 of 40,045
  eligible).

### F4 · The near-dup instrument reproduces exactly, and it cannot see what it was written to see — **instrument**
- **(a)** s4: `file` 12,213 / 35,397, `temporal` 12 / 5,203, `novel` 15,099 / 34,716 — the build's
  three rows to the unit; blocking false negatives 0. But the statement it shingles begins with the
  declaration's own resolved name, so two identical bodies under different names differ in one shingle
  each: J = (m−1)/(m+1), which reaches 0.9 only at m ≥ 19 shingles. **219,151 names (31.6%) are
  below that ceiling — 53.9% of `temporal` test** — so a restatement under another name is
  undetectable for them. Stripping the name (basis B): `file` 0.345 → **0.462**, `temporal` 0.0023 →
  **0.0342 (15×)**, `novel` 0.435 → 0.454. **The build's row is therefore not even an upper bound on
  EXACT copying** (s13): of the held-out names with a trainable byte-identical body AND proof, the
  build's instrument reports no twin for **3,412 of 12,542 on `file`, 77 of 86 on `temporal`, 125 of
  258 on `novel_premises`** (e.g. `CommHopfAlgCat.hom_comp`, `CategoryTheory.Mon.forget_η`). The build already emits a name-free basis
  (`near_dup_pptype` 0.397972, report-only) that reads above the gated one. Separately, the tokenizer
  drops numerals and single-letter binders: `x ^ 2 + 0 = x ^ 2` ≡ `y ^ 3 + 1 = y ^ 3`, and
  `a ≤ b ↔ b ≥ a` ≡ `b ≤ a ↔ a ≥ b` (s12), so basis B's J = 1.0 includes genuinely different
  theorems (`EuclideanDomain.zero_mod` vs `mod_zero`). Neither basis is the contamination rate; the
  exact counts (X) and the proof-twin criterion are.
- **(b)** `scmd/data/cli.py:2505` `statements[name] = target_text(d)` → `scmd/data/build.py:329-330`
  → `scmd/data/premise.py:158-159` `return f"{name} {rest}"`; `_TOKEN` `scmd/data/splits.py:577`
  (no digit class); `_is_binder_name` `:585-594`.
- **(c)** `shingles`' own docstring: "PASS THE STATEMENT BODY, NOT THE DECLARATION … including them
  would put a ceiling on the similarity of exactly the pairs this is looking for" (`splits.py:613-616`),
  and the unit test pins bodies (`tests/unit/test_data_splits.py:176-183`) — the call site contradicts
  both. The name entered with pre-registration row 9 (`gates.toml:218-221`, S6: basis `pp_type` →
  source signature, 0.005641 → 0.00264). **Nothing external warrants the policy at all**: `grep -riE
  "jaccard|shingl|minhash" references/` finds one unrelated hit (MePo/SInE symbol overlap,
  `references/notes/blaauwbroek2024lgarsurvey.md:31`); Jaccard ≥ 0.9 and 0.005 originate in
  `splits.py` and `gates.toml` (`:1092`, `:3336`).

### F5 · GAP-M2-013 fires on v5c: 147 rows from held-out files train — **minor, realised**
- **(a)** s0/s3: the deps file's 1,351 multiply-declared names (`scmd/tok/corpus.py:163-164`) reach
  the shard as 969 duplicated names over 4,023 rows (3,054 excess; helpers 3,957, definitions 50,
  mathlib 16). Per row, own file vs assigned side: **157 rows whose own file is held out are assigned
  train, 147 of them trainable in all three splits**; 63 rows from train files are held out
  (e.g. `AlgebraicCurve.Cell.hKU` in two solution files). `split_indices` is positional and counts
  correctly (624,660 rows / 621,886 names).
- **(b)** The side is per NAME, decided by the first record's file (`scmd/data/cli.py:2500-2501`) and
  written name-keyed (`scmd/data/build.py:1151-1154`); `assert_no_leakage` compares name sets
  (`splits.py:98-109`) and cannot see it.
- **(c)** Constitution Article 9(a): "A row is identified by its ordinal … never by its declaration
  name" (`corpus/constitution:doc/corpus-constitution.md:309-312`); its enforcement row names only
  `deps_by_name`, not `splits.json`. The xfail(strict) test (`tests/unit/test_data_splits.py:302-335`)
  is synthetic and cannot see the realised count. **Note the interaction with F1:** a per-row
  assignment alone would turn these 157 rows into cross-boundary exact copies of their train-side
  twins; the repair has to close copy groups, not just key by row.

### F6 · A renamed eval target trains under its new name — **minor, realised**
- **(a)** s7: 29 of the 800 frozen names are absent from v5c (20 heldout600, 9 pinned200); 25 are absent
  from `canon_v9/records.jsonl` altogether (renamed or removed at `db584cd6`), 4 are present but not
  emitted. `pinned200`'s **`Set.sep_setOf`** (fabf563a) = v5c's **`Set.sep_ofPred`**: identical statement
  `{ x ∈ { y | p y } | q x } = { x | p x ∧ q x }`, identical proof `rfl`, **trainable on all three
  splits**. Under the build's name-prefixed instrument its J is 0.846, so no row sees it.
  (`Set.setOf_bijective` → `Set.ofPred_bijective` is a likely second, J 0.6 because the statement
  itself was re-spelled.)
- **(b)** `force_holdout` matches names exactly (`scmd/data/splits.py:503-511`) and counts the rest
  "absent … not a leak" (`:495-497`).
- **(c)** `[S43].frozen_eval_population_leak_max = 0` (`gates.toml:5005`; `[S43c]` `:5095`) — the intent
  is that no eval target trains; the row reads 0 while one does.

### F7 · The committed contamination instrument cannot measure v5c — **instrument**
- **(a)** `tools/measure/holdout_contamination.py --shard corpus_v5c` raises `ShardError: shard was built
  with lp=256 and this checkout has 80` before reading anything. It also renders statements LAST-wins
  with no `keep_files` filter, while the build is FIRST-wins — on the 969 duplicated names the two can
  pick different declarations, so even a repaired run would not measure the build's row.
  GAP-M2-014's durable half (check all three splits against the three-way trainable set) is still
  undone: the build checks each split against its own train side.
- **(b)** `tools/measure/holdout_contamination.py:62` (`ShardReader(shard_dir)`, default
  `check_geometry=True`, `scmd/data/shard.py:389-398`), `:83-88`; `scmd/data/cli.py:2540`, `:2554-2556`.
- **(c)** GAP-M2-014 (`reports/gaps/S17.json`, open): "`cmd_build` should check all three splits
  against the TRAINING INTERSECTION"; `[S21]` gates only `file`.

### F8 · GAP-M2-029's diagnosis names the wrong family — **ledger**
- **(a)** GAP-M2-029's fix text: "the offenders are … mathlib `X.y.z` held out in `file` against
  `P2MW.S_X_y_z.solution` in train". Those `X.y.z` rows are FLT **Theorems shims** (role
  theorem_shim, library flt_theorems — e.g. `AddCircle.exists_eq_coe_div_of_nsmul_eq_zero_of_dvd`),
  not mathlib; and the census puts shim↔solution at 15% of `file` twins against 84% copied helpers.
  The stored offender list is the first 20 test names alphabetically; shims carry mathlib-style names
  (A…), helpers are `P2MW.*`, so the sample can only show shims. The unmerged `[S44]` block's "exact
  duplicate target token sequences are 4,021 of 698,736 (0.58%) … no dedup repairs it" measures
  sequences that begin with the problem-prefixed name — the F4 mechanism — while bodies+proofs are
  25.4% copies.
- **(b)** `scmd/data/splits.py:663` (`sorted(split.test)`), `:643` (`offenders[:20]`).
- **(c)** The v5b design doc already warned "the stored 20-offender list is an alphabetical sample, not
  a census"; the ledger was not updated.

### F9 · Temporal is mathlib-only, and it says so — see §6 P4; consequence recorded here
FLT has **no temporal evaluation at all** (all three FLT sources `unavailable`), so any per-source
pass@k on FLT has only `file` and `novel_premises`, the two most contaminated populations above.

---

## 6 · Positives, at the same rigour

- **P1 · Name leakage is 0 and the partition is exact.** (a) `n_overlap` 0 on all three splits; 694,339
  assignment names = `decls.txt` names; atlas split columns disagree with a positional re-read of
  `splits.json` on **0** of 697,393 rows × 3 (s0). Consistent by construction — the atlas reads
  `splits.json` by name — and therefore it inherits F5: the 157 held-out-file rows read train in the
  atlas too. (b) `write_splits` / `assert_no_leakage`
  (`build.py:1140-1157`, `splits.py:98-109`); atlas columns from `tools/corpus/shard_metrics.py:307-317`.
  (c) `[S21].leakage_count_max = 0` (`gates.toml:3335`), `[S43c].leakage_max = 0`.
- **P2 · All three splits re-derive from the build's own functions and inputs.** `file`: the four
  per-source `seed0_split` shas reproduce and every non-duplicated, non-forced row sits on its own
  file's side (34,591 + 658,008; s3). `temporal`: symmetric difference 0 and identical per-source
  records (s11, 25 s). `novel_premises`: identical test set, 0 violations (s6). (c) `splits.file` CALLS
  `scmd.tok.split.seed0_split` (`splits.py:192-193`, `scmd/tok/split.py:86-94`), so "byte-identical to
  the tokenizer's split" is true by construction — as the lane brief asks it to stay.
- **P3 · Duplicate names stay positional.** `split_indices` scans `decls` (`splits.py:1189-1195`) and
  yields 624,660 trainable rows over 621,886 names (the 2,774 difference is duplicated-name rows);
  `deps_union_by_name` gives `novel_premises` the conservative union over a name's modules
  (`scmd/tok/corpus.py:188-204`, `cli.py:2128`). The one leak is F5, and it is in the name-keyed
  assignment, not the scan.
- **P4 · The temporal refusal works as designed.** FLT's checkout is not shallow
  (`git rev-parse --is-shallow-repository` false) but is ONE commit (`aa2d8b34`,
  2026-09-03T19:12:20Z); every FLT file carries that date, and the per-source rule declares all three
  FLT sources unavailable instead of holding out 100% (`splits.py:444-447`). mathlib's checkout has full
  history (33,737 commits, 5,899 distinct dates over 7,424 files); cut 2026-04-17T18:38:38Z, 371 files
  (4.997%). (c) `[S43].temporal_cut_rule = "per_source"` (`gates.toml:4934`), pre-registered with the
  "declared-unavailable is an honest measurement" clause; test
  `test_the_per_source_rule_declares_a_single_date_source_unavailable` (`test_data_splits.py:752`).
- **P5 · The frozen eval populations are clean.** 771 of 800 present, all test-side (728 forced + 43
  already). Under the build's instrument 4 / 580 and 3 / 191 have a trainable twin, every one a
  genuinely different mathlib theorem (proof J ≈ 0); exact body+proof copies 3 and 1 (`Rep.hom_comp` ↔
  `CommAlgCat.hom_comp`, `Sum/Prod.swap_leftInverse`, `TopRep/Rep.of_V` — one-line `rfl`s). The one leak
  is F6. (c) `[S43].frozen_eval_population_leak_max = 0`.
- **P6 · mathlib held-out rows are clean on every split** (X body+proof: `file` 0.62%, `novel` 0.58%,
  `temporal` 1.65%), and mathlib↔FLT duplication is 11 pairs corpus-wide — the multi-library hazard
  `[S21]` was written for is absent.
- **P7 · The build's blocking loses nothing on the build's basis — but its guarantee is not general.**
  The rare-shingle blocking (`splits.py:659-671`) misses **0** pairs on basis A in v5c (s4, modelled
  pair by pair). Its docstring's "never a false negative" (`splits.py:651-652`) is nevertheless false
  as a claim: on the name-stripped basis the same rule misses 10 (`file`) and 3 (`temporal`) twins
  whose every shared shingle is common — the case `cross_source_duplicates` handles with a dense pass
  and `near_duplicate_pairs` does not.

---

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

## 8 · Proposed actions

Nothing below was done. An action that would move or add a threshold is a proposal and says so.

| # | action | cost | unblocks | needs a gate? | owner |
|---|---|---|---|---|---|
| S-A1 | Decide copied FLT helpers: (i) dedup exact body+proof groups (keep one per group), or (ii) keep them but close every copy group onto one side of every split (a group-aware resplit) — 176,133 copy names; (ii) keeps rows and removes the leak | (ii) resplit ≈ 1.5 h over hard-linked arrays (the `resplit` path, 5,513 s on v5b); (i) a row selection or rebuild, hours | any FLT held-out number meaning generalisation (F1) | **yes** — the rule and its arbiter pre-registered before the figure is read (`[S44]`'s own discipline) | **maintainer** |
| S-A2 | Merge `85b3e86..1eab76d` and apply the family split to v5c, keyed on `solution_key` ∪ exact-copy group | merge + ~1.5 h resplit | F2; the precondition for S-A1 (ii) | **yes** — re-scope `[S44]` to v5c | working thread → maintainer |
| S-A3 | Replace `novel_premises`' lexicographic tie-break with a seeded draw among eligible theorems; treat a shim + its solution as one unit so a shim is never "novel" through its own solution | ~2 h + resplit; moves the test population | F3; an evaluation not confined to A–L | **yes** (changes a split's membership, which R4-era readings used) | **maintainer** |
| S-A4 | Near-dup signature: feed bodies (strip the resolved name), keep numerals, report proof-twin and exact-copy rates beside Jaccard, check all three splits against the three-way trainable set (GAP-M2-014's durable half) | ~3 h; the exact AllPairs pass runs all three splits in 90 s | F4, F7 | **yes** — a companion row first, then move the gated row by amendment | working thread |
| S-A5 | Make `holdout_contamination.py` open wide shards and use the build's first-wins statements (or retire it for the exact pass) | ~1 h | F7 | no | working thread |
| S-A6 | Follow renames in `force_holdout` (mathlib's deprecated aliases at the corpus pin, or an exact body match) and report absent names' trainable body twins | ~2 h | F6 | yes — `frozen_eval_population_leak` gains a rename limb | working thread |
| S-A7 | Per-row split assignment (`splits.json` keyed by ordinal / `(module, name)`), landed WITH S-A1 (ii) so copies stay together | ~1 day (format + `split_indices`, atlas, heldout) | F5, Article 9 | no new threshold; schema bump | working thread |
| S-A8 | Ledger: correct GAP-M2-029's offender family; file the novel alphabetical slice, the near-dup name ceiling and GAP-M2-013's realised v5c count (157 / 147) | ~1 h | the record | no | `stage-audit` |
| S-A9 | State in the eval plan that FLT has no temporal holdout, so a per-source pass@32 does not silently lack one | decision | F9 | maybe | **maintainer** |

---

## 9 · What was not measured, and why

- **Whether a model exploits the copies.** Needs a v5c-trained checkpoint scored per stratum (recall
  vs clean); none exists (no training config opts into `target_pointers` yet).
- **The ambient floor on v5c's held-out sets.** Needs the Lean verifier (a zero-parameter policy over
  the frozen populations). Only its proxy is here: degenerate rows 5.7% of heldout600, 12.0% of pinned200.
- **Whether copied helpers mean the same thing in both problems.** Same text under different
  `P2MW.S_<stem>` namespaces usually elaborates against identically-named local definitions; confirming
  it needs a REPL pass over sampled pairs.
- **The family split's effect on v5c directly.** The resplit code lives on the unmerged branch; the
  figure above is [d] against v5b's measured 0.280809.
- **The literal `near_duplicate_pairs` on `novel_premises`.** The build's function reproduced `file`
  (2,431 s) and `temporal` (149 s) exactly; the `novel` pass was stopped to free the shared box — the
  exact AllPairs pass plus a pair-by-pair model of the blocking reproduces that row to the unit (s4).
- **mathlib↔mathlib twin semantics beyond reading.** Classified by role and read on ~30 examples;
  whether each left/right pair is "the same theorem for memorisation purposes" is judgement.
- **`[S21]` `novel_premises_test_frac` and the band rule's arithmetic** — quoted, not re-gated.

---

## 10 · Three claims to stake the lane on

Run from `~/LeanDLLM/.claude/worktrees/v5c` with `PYTHONPATH=$PWD PYTHONNOUSERSITE=1
PY=~/miniconda3/envs/scmd/bin/python`; `s1` must run first (81 s, two passes over `records.jsonl`).

1. **35.4% of the `file` held-out rows (12,570 / 35,468) — 57.2% of held-out FLT helpers — have a
   trainable row with a byte-identical statement body and proof; 17.9% of the held-out union.**
   `$PY /data/scmd/scratch/v5c-review/tmp/splits/s1_statements.py && $PY /data/scmd/scratch/v5c-review/tmp/splits/s10_exact.py`
2. **`novel_premises` holds out exactly the first 34,716 of 223,489 eligible theorems in name order,
   0 flagship solutions, and 15,610 shims whose only novel premise is their own trained solution.**
   `$PY /data/scmd/scratch/v5c-review/tmp/splits/s6_novel.py` (prints
   `test_is_alphabetical_prefix_of_eligible: true`, `min_count_over_eligible: [1]`)
3. **The build's near-dup rows reproduce exactly (12,213 / 12 / 15,099) but its signature carries the
   declaration name: stripping it moves `temporal` 12 → 178 and `file` 12,213 → 16,356, and 31.6% of
   statements sit below the J = 0.9 name ceiling.**
   `$PY /data/scmd/scratch/v5c-review/tmp/splits/s4_twins.py` (87 s; `[A] … own_train` lines are the
   build's rows, `[B]` the name-stripped ones)

---

## 11 · Reproduction

All in `/data/scmd/scratch/v5c-review/tmp/splits/`, each writes a `.json` beside itself; peak RSS ≤ 4.8 GB.

| script | what | wall |
|---|---|---|
| `s0_atlas_splits.py` | `splits.json` ↔ atlas, rows/names, intersection, composition, duplicate names, family straddle | 20 s |
| `s1_statements.py` | the build's first-wins statement / pp_type / proof / file per name, with `keep_files` | 81 s |
| `s2_reproduce.py`, `s2b_temporal_literal.py` | the build's literal `near_duplicate_pairs` (`s2.log` holds the `file` result) | file 2,431 s; temporal 149 s |
| `s3_rowfile_side.py` | each row's own file side vs its assigned side (GAP-M2-013) | ~1 min |
| `s4_twins.py` | exact AllPairs twins, bases A/B, blocking model, own-train and trainable | 87 s |
| `s5_classify.py`, `s5b_measure.py` | twin classes, proof twins, row categories | ~2 min |
| `s6_novel.py` | `novel_premises` rebuild, ordering, novel-premise kinds | ~1 min |
| `s7_frozen_absent.py` | the 29 absent frozen names vs v5c trainable (v2 records) | ~3 min |
| `s8_helper_copies.py` | local-name / byte-equal-proof / copy counts for cross-problem twins | 30 s |
| `s9_cross_source.py` | `cross_source_duplicates(method="prefix")` re-run, pairs by source and split | 65 s |
| `s10_exact.py` | exact body / body+proof copies per split and corpus-wide | ~1 min |
| `s11_temporal.py` | `temporal_split_per_source` re-run | 25 s |
| `s12_shingle_demo.py` | the signature's three blind spots on hand-made statements | 1 s |
| `s13_missed_exact.py` | exact copies the build's instrument reports as twin-free | ~1 min |
| `s14_shuffle_sensitivity.py` | how much of a seed-0 per-file holdout survives one file change | 1 s |
| `s15_twin_table.py` | `cross_boundary_twins.tsv`, one line per held-out name with a trainable twin | ~2 min |
