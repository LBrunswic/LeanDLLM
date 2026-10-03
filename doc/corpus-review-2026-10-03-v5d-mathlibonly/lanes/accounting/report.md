# Lane `accounting` — corpus_v5d-mathlibonly (`database_id 258bae4d…11316`)

Scope: what is in, what is out, and why; the kernel layer; what the validator establishes. Release read at `/data/scmd/scratch/v5d/ml-review/release/` (read-only); builder code at `/home/maxbrain/scmd-bench-v5d-reader` (`3fe533f`); remote build dir `ws-rtx5080-third:/home/jiaming/scmd/v5d-ml/builds/v5d-mathlibonly/` read via ssh (read-only; two RUNINFO files copied to `remote/`). Every Python run was one capped scope at a time (`systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 nice -n 15 ionice -c2 -n7`). No Lean, no `verify()`, no git writes.

All paths below are relative to `/data/scmd/scratch/v5d/ml-review/lanes/accounting/` unless absolute. MEASURED means a script counted it; JUDGED means I read rows and decided. Samples are seeded (20261003).

## 0. Headline accounting (all MEASURED)

| quantity | value | source |
|---|---|---|
| target-zone `thm` constants | 439,949 | `out/s1_constants.json` |
| rows | 254,161 (non-internal, with a source range) | `rows.jsonl` |
| exclusions | 185,788 = AUX_OF_PARENT 174,984 + GENERATED 10,804 (NO_VALUE, SORRY, NONSTANDARD_AXIOM, EXCLUDED_BY_SPEC all 0) | `exclusions.jsonl` |
| rows ∪ exclusions = target thm set | **identity holds** (0 missing, 0 foreign, disjoint) | `out/s9_validation_strength.json` |
| theorem/lemma declaring commands | 186,833 = 127,872 `theorem` + 58,961 `lemma`, each with exactly 1 check record | `out/s2_modules.json` |
| check records → rows | 186,824 rows ok+refused; 9 checks land on AUX_OF_PARENT exclusions (ACC-11) | `out/s3_join.json` |
| text status | ok 185,361 · refused 1,463 · not_written 67,276 · elab_failed 61 · not_elaborated 0 | `text/rows.jsonl` |
| identity | 254,161 = 186,824 + 67,276 + 61 | |

## 1. Findings ranked by severity

### MAJOR

**ACC-01 — 14,802 rows with an author-written proof are `not_written`, and FORMAT mislabels them.**

FORMAT.md:223 defines `not_written` as "an attribute's twin, with no source proof". I classified every one of the 67,276 `not_written` rows by the declaring command that binds its constant (decl kind, attribute text, relation to the command's checked theorem). The table below totals 67,276 exactly (MEASURED, `out/s12_nw_table.json`).

| mechanism | rows | authored? |
|---|---|---|
| `@[simps]` lemmas | 16,330 | generated |
| **Prop-valued `instance` commands** | **14,783** | **authored proof** |
| `@[to_additive]` twins | 14,544 | generated |
| `alias` / `alias ⟨⟩` | 5,735 | authored statement, no proof |
| structure/class Prop-field and parent projections | 5,162 | authored statement, no proof |
| `@[reassoc]` `_assoc` | 4,175 | generated |
| `@[to_dual]` twins | 3,321 | generated |
| `@[ext]` `ext`/`ext_iff` | 1,684 | generated |
| `@[to_fun]` and other attribute twins | 448 | generated |
| `@[mk_iff]` | 313 | generated |
| `@[elementwise]` `_apply` | 289 | generated |
| `attribute [...]` command after the fact | 166 | generated |
| instances with no declaring command (deriving or macro) | 136 | generated |
| `irreducible_def` `_def` lemmas | 124 | generated |
| `run_cmd` template instances (`Data.UInt`) | 30 | generated |
| `@[higher_order]` | 14 | generated |
| **`where`-clause auxiliary declarations** | **11** | **authored proof** |
| **theorems inside `mutual … end`** | **8** | **authored proof** |
| other | 3 | — |

- **Why it happens.** Only commands whose syntax kind ends in `theorem` or equals `lemma` get a K record (`Elab.lean:1198-1199`). `declKind` returns `Lean.Parser.Command.mutual` for a mutual block (`Elab.lean:213-217`). Any row without a check record becomes `not_written` (`text.py:141-143`).
- **What I read (JUDGED).** 20 seeded instance rows (`out/samples/instances.md`), all genuine proofs: `CategoryTheory.Pretriangulated.instHasBinaryBiproducts` (a 12-line tactic proof), `ENNReal.instMeasurableMul₂`, `Pi.supConvergenceClass`, `FirstOrder.Language.instOrderedStructure`.
- **Instance body forms (MEASURED):** `:= term` 7,656 · `where` 4,542 · `:= by` 2,579 · equations 6. Body length median 64 characters, p90 258.
- **The mutual cases** are `ChevalleyThm.MvPolynomialC.{degBound_casesOn_succ, numBound_casesOn_succ, degBound_le_degBound, numBound_mono}` and four `ComputeAsymptotics…{Multiseries.const_sorted, const_sorted, Multiseries.monomialRpow_sorted, monomialRpow_sorted}`.
- **The `where` cases** include `ZMod.algebraOfModule.proof` (an authored tactic proof) and `List.Lex.asymm.aux`.
- **Impact:** 22.0% of `not_written`, 5.8% of all rows. With them, the 185,361 `ok` rows cover 91.9% of the 201,635 authored proofs (186,833 theorem/lemma plus 14,802).
- **Per area** (`out/s13_area_losses.json`), lost authored proofs (refused + elab_failed + authored `not_written`) as a share of authored ones:

| area | lost | share |
|---|---|---|
| CategoryTheory | 3,972 | 24.1% |
| AlgebraicGeometry | 996 | 24.3% |
| AlgebraicTopology | 481 | 22.0% |
| Condensed | 99 | 51.6% |
| Algebra | 2,816 | 8.9% |
| Topology | 1,789 | 9.5% |

**ACC-02 — the kernel sufficiency check never axiomatises 17.2% of premise references.**

- **Mechanism.** `Verify.lean:178-212` builds `v' := v.replace …` over the target's OWN value only, and counts `n_axiomatised` as the axioms occurring in `v'` (`Verify.lean:200-206`). Premise rule v1 also counts premises reached through the theorem's internal auxiliaries (`examples.py:221-236`). Those stay real inside `_proof_N`, `_simp_N` and matchers.
- **Exact reconciliation (MEASURED).** A full DAG walk of all 254,161 proofs (`scripts/s8_suff_coverage.py`) gives 1,544,235 premise references occurring directly in the proof term. Minus the 4 transparent rows' one real premise each, that is 1,544,231, exactly ROUNDTRIP's `n_premises_axiomatised`.
- **The gap:** 321,068 of 1,865,303 references (17.2%) in 52,020 rows (20.5%) were never replaced. 11,877 of them are statement-only premises.
- **The claim it contradicts.** FORMAT.md:133-135 ("the kernel accepts the proof with every premise replaced by an axiom") and `roundtrip.py:8-11`.
- **Risk.** Practical risk is low: proofs are irrelevant except where a body must reduce, as in the 4 transparent rows. But the published guarantee is untested for 1 row in 5.
- **Examples:** `AbsolutelyContinuousOnInterval.neg` (12 premises, 2 not axiomatised), `AlgebraicGeometry.Scheme.Pullback.t_snd` (17 premises, 6 not).

### MINOR (each loses rows or overstates a guarantee; none silently corrupts an `ok` row, because the row check compares the final type)

**ACC-03 — namespace capture.**
- **Mechanism.** The `stmt` render is read back by `Elab.process` at the root scope (`Render.lean:918-921`). The row check elaborates the same text with `currNamespace`/`openDecls` of the declaration (`Elab.lean:762`). A name the author wrote `_root_.X` prints as `X` and resolves to `<ns>.X`.
- **All 4 `mismatch` refusals** have this cause: `AddMonoidHom.associator_apply` (`associator` → `AddMonoidHom.associator`), `Algebra.TensorProduct.{comm,lid}_toLinearEquiv`, `Coalgebra.TensorProduct.lid_toLinearEquiv`.
- **In `elab_error`:** `Prod.fst`/`Prod.snd` → the functors `CategoryTheory.Prod.fst/snd` (`prod_μ_fst`, `w_prod_fst`, `coyonedaPairing_map`), and `id` → `AffineIsometry.id`.
- **Size (MEASURED heuristic, `scripts/s6_refusal_mechanisms.py`):** a printed head name `t` where `P.t` is another constant for a prefix P of the theorem's namespace. Flagged on 22.2% of rows whose raw form also fails, against 0.8% of 20,000 sampled `ok` rows. First-match attribution: 193 rows.

**ACC-04 — `aux_proof_not_standalone` (107/107) are builder omissions.**
- `ownAuxProofs` follows only own `_proof_*`/`match_*` constants (`Elab.lean:681-700`, test at 685-686).
- The missing constants are: own `_auto_N` (auto-param tactic) 81, private `_simp_N` 23, private `_proof_N` 2, realized `congr_simp` 1 (MEASURED).
- The statements carry auto-params (`(hk : k ≤ n := by lia)`) or `by simp` blocks inside the type (JUDGED, 8 read).

**ACC-05 — the canonical rename breaks 91 proofs** (raw accepted, canonical `elab_error`). JUDGED from all 20 sampled (`out/samples/refused_elab_error_raw_ok.md`). It renames text that is not a local reference:
- named-argument labels: `h (i₁ := e i₁)` → `(x₆ := …)`;
- case tags: `case a.g` → `case x₃.g`;
- field projections named like a local: `.s` → `.x₁` in `SimpContFract.determinant`;
- the rcases `rfl` pattern: `Succ.rec`, whose hypothesis is named `rfl`;
- auto-param tactic text: `Finset.ciInf_eq_min'_image`;
- goal binder names used in `conv`.

It also collides with author names that already look canonical: `split_ifs with h₀` in `DifferentiableWithinAt.hasFDerivWithinAt`, `wlog h₁`. That contradicts FORMAT.md:227-230's "bijection" claim. Code: `proofRename` (`Elab.lean:905`), applied at 1257-1260.

**ACC-06 — comment blanking breaks `#adaptation_note /-- … -/`** (Article 13): 66 refusals with "Adaptation notes must be followed by a /-- comment -/". Examples: `Matrix.IsAdjMatrix.compl_inj`, `Polynomial.hasseDeriv_coeff`, `RootPairing.ext`. Code: `Canon.rewrite` with the comment spans (`Elab.lean:1256`).

**ACC-07 — 41 `ofNat(n)` statements are refused by the comparator, not the theorem.** `compareTypes` returns `mismatch` while its own `firstDiff` reports "(no structural difference found)" (`Render.lean:596-602`). MEASURED: 41 `stmt` renders, all `OfNat` (`out/s14_mismatch_nodiff.json`). Examples: `Nat.ofNat_le`, `RCLike.norm_ofNat`.

**ACC-08 — anonymous `(_ : P)` binders are printed after the colon,** so `subst_vars` and instance search no longer see them. Such binders are on 12.9% of raw-fail rows against 0.5% of `ok` rows; first-match attribution 103 rows. Examples: `Mathlib.Tactic.Ring.Common.mul_pow_mul` (the module is the most refused, 32 rows), `DerivedCategory.Plus.Qh_map_bijective_of_isKInjective`.

**ACC-09 — nullary local notation is written out from the file's FIRST definition of the token** (`x.localNotations.find? (·.1 == t)`, `Elab.lean:1241`). `spectrum.scalar_eq` gets `algebraMap R A` where `algebraMap 𝕜 A` is in scope (the file defines `↑ₐ` 4 times). 12 files redefine a token with a different right-hand side; their 14 refused rows are an upper bound on the loss (`out/s15_dup_local_notation.json`).

**ACC-10 — `attribute [...] in` wrappers are not replayed by the row check** (its scope carries namespace, opens and options only, `Elab.lean:762`). These are local instance, local ext and `-instance`. Wrappers sit on 14.2% of raw-fail rows against 0.05% of `ok` rows; 123 rows attributed, an estimated ~60% of wrapped theorems refused. Correct relative to the served text, which carries no wrapper, but it is a coverage gap. Examples: `Algebra.FormallyEtale.of_formallyUnramified_of_field`, `CategoryTheory.Cokleisli.hom_ext` (its `attribute [local ext] Hom in` generates `Hom.ext`).

**ACC-11 — 9 written theorems are excluded as AUX_OF_PARENT.** Their names start with `_` (`Mathlib.Tactic.Group._zpow_trick`, `…AddGroup._neg_neg_trick`, …), so Lean's `isInternalDetail` treats them as internal, and the recorded "parent" is a namespace (`examples.py:202-204`). Their row checks passed (`alpha`); this is why 186,833 checks yield 186,824 checked rows. Also excluded the same way: their 3 `to_additive` twins, 23 aliases with Mathlib name typos (`_root_Probability.`, `_root.`) and 2 instances with hygienic `_@` names.

**ACC-12 — `Mathlib.CategoryTheory.Bicategory.Product`, the one `elab_failed` module.**
- **Measured from** `remote/elab_RUNINFO.json` and `remote/render_RUNINFO.json`.
- **Timeout:** 629.4 s = 3 × 9.8 s logged build time + 600 (`elab.py:241`; weight at `config/elab-weights-v4.33.1.tsv:4359`).
- **Both attempts were killed:** the first in a 12 GB scope, the retry in a 24 GB scope, at about 1.4 GB RSS. So it is not memory.
- **Where the time goes:** `sig` renders of the `@[simps!]` lemmas of `sectL/sectR/fst/snd/swap`.
  - Rungs L2–L5 each take about 78 s, give 25–32k characters, and fail to read back.
  - L6 gives 0.5–2 M characters (`too_long`).
  - Per render: `snd_mapComp_hom` 319.9 s; in the render stage, `swap_mapId_{hom,inv}` 1,581 s each.
- **The render stage**, which has no timeout, spent 5,721 s on 16 of the module's constants.
- **No per-render time cap exists;** `renderLadderTimed` caps characters only. The timeout scales with build time, but render cost does not.
- **Cost:** 61 rows `elab_failed` (60 `@[simps!]` lemmas with `shares_range`, plus 1 Prop instance `instStrictProd`) and 55 exclusions. The file has **0** written theorem/lemma, so no `ok` row is lost, and the 61 kernel rows are intact.

**ACC-13 — the release's accounting files are not bound to the database.**
- ROUNDTRIP/ELAB/RENDER/SOURCES.json carry no `database_id` and are outside `MANIFEST.files`. That is by design (FORMAT.md:399-405), but `files_sha256` ignores them, `check_copy` did not hash them, and ROUNDTRIP.json is the only evidence for the kernel claim.
- The per-row transparent sets (`sufficiency.jsonl`) are not released; only the first 20 are, which here is complete (4).
- Byte-identity, verified: ROUNDTRIP = `roundtrip-9dd75b5f003ad5d3/roundtrip.json`, ELAB = `elab-56732a01…`, RENDER = `render-ac98abd0…`, SOURCES = `sources-8c9246c0…` (latest of 3), VALIDATE = `validate-23ae3671…` (later of 2). Release AMBIENT.json is a release-time file.
- Roundtrip and both validates take the same `database` input `8e75b479…`, and the first validate's summary names 258bae4d.
- **Process note.** `validate-e14c1ed5d7555d14` on the SAME `database_id` failed `proof_is_rewritten_source` on 18 rows. The reader was extended (`3fe533f`) and the re-run passed. I read 5: a local literally named `Real.smul_max`, a pattern binder named `IntFractPair.of_eq_ifp_succ_n`, named holes `?hrec`→`?h₂` with matching case tags. They are legitimate rewrites, but the release does not record the earlier failure.

**ACC-14 — check names that promise more than the code.** See §5.

**ACC-15 — `flags.shares_range` cannot identify twins.** It is set on 19,191 rows, mostly `@[simps]` lemmas sharing their def's range. Only 865 of 15,359 twins made inside a theorem command (5.6%) carry it, so FORMAT.md:114's description over-promises. Use the text status instead.

**ACC-16 — the `premise` role holds non-lemmas.** 271,195 of 1,865,303 premise references (14.5%) are constructors, axioms or Prop-typed definitions: Eq.refl 70,932, propext 48,316, Exists.intro 18,843, And.intro 15,625, Iff.intro 13,245, HEq.refl 8,509 (`out/s11_premise_kinds.json`). It matches the rule ("Prop-typed"), but a consumer making BASE slots should know.

**ACC-17 — statement text is context-dependent.** 16 of the 89 groups of byte-identical `ok` statement and proof text are not kernel-identical. Examples: `TopologicalSpace.{Closeds,Opens}.coe_bot`, `Finset.measurable_fun_prod/measurable_prod`.

**ACC-18 — the remaining refusal classes are right as text but are builder limits.**
- `uses_local_notation` (232): 20/20 read use file-local notation over section variables (inner-product `⟪·,·⟫`, Coxeter `ℓ/π/s`, FLT-3 `λ/η`, `notation3 α>0`). They are recoverable by writing the notation out.
- `no_render` (150): too_long 72, mismatch 47 (41 are ACC-07), elab_error 30, binder_info_mismatch 1.
- `no_split` (10/10 read): every one is a `: by …` statement.

### GOOD

- **ACC-G1:** coverage is an identity, not just per-module counts; all 8,311 modules agree.
- **ACC-G2:** a crude source grep reconciles to the unit.
  - Method: Lean's own `comment` spans blanked, then a line-head `theorem|lemma` regex.
  - Result: 186,848 heads against 186,833 theorem-kind commands.
  - The +15 is 6 `run_cmd` template heads (`Data.UInt`), 2 quotation templates (`DeriveCountable`, `DeriveEncodable`), 8 `mutual` theorems, and −1 for a one-line `variable (p) in protected lemma`. 252 further heads sit in comments.
  - Bicategory.Product has 0.
- **ACC-G3:** text statuses are consistent.
  - `ok` ⇔ accepted check.
  - Every `ok` row's `stmt` render is present and accepted: alpha 152,865, alpha_univ 16,742, alpha_norm 7,161, defeq_inst 6,674, exact 1,887, alpha_aux 32.
  - No refused row has an accepted check.
- **ACC-G4:** kernel round trip.
  - 749,141/749,141 constants are `Expr.equal`, and 439,949 theorems replayed.
  - 254,161 sufficiency checks have 0 failures (scope per ACC-02).
  - 4 transparent rows, all plausible: `Acc.rank_eq`, `PFun.fixInduction_spec` and `SSet.Subcomplex.Pairing.rank'_eq` need `Acc.intro` (well-founded recursion); `…isCardinalFiltered_aux` needs `And.intro` (iota reduction).
  - ELAB: 569,872 constants type- and value-equal to their oleans, 0 errors.
- **ACC-G5:** axioms and flags.
  - Only propext, Classical.choice and Quot.sound occur (192,384 rows use all three); 18,365 rows use none.
  - `native` 0, consistent with the source: `native_decide` appears only in comments and the linter. `sorry` 0.
  - instance 17,069, private 2,230.
- **ACC-G6:** duplicates are few and genuine.
  - Kernel α-equal statement+proof: 245 groups, 640 rows, 395 excess. They are mostly Mathlib's deprecated aliases (19 aliases of `FunLike.coe_smul`, 18 of `FunLike.coe_zero`, …). 437 rows share both node ids exactly, 388 of them `not_written`.
  - Text-identical `ok` rows: 89 groups, 179 rows, 90 excess (0.05%). They are real Mathlib redundancy: `Real.le_rpow_of_log_le` and `rpow_le_of_le_log`; `LinearCombination.add_eq_eq` and `LinearCombinationPrime.add_pf`; and an upstream copy-paste defect, `Monotone.convex_lt` and `convex_gt` stated as `{x | f x ≤ r}`.
  - Statement-only α-duplicates: 4,005 groups, 8,343 rows.

## 2. Item 2 — refusal judgments (20 read per class, or all)

| check | n | read | verdict |
|---|---|---|---|
| elab_error, raw also fails | 869 | 20 | **12 builder artifacts:** 5 capture (ACC-03), 3 adaptation_note (ACC-06), 2 anonymous binder (ACC-08), 1 `alpha_univ` render that drops a universe the proof names (`hasProjectiveDimensionLE_iff_forall_maximalSpectrum`), 1 wrong write-out (ACC-09). **8 context:** 5 `attribute [...] in`, 1 recursion under section variables with the `self_recursive` tag missing (`newton_seq_dist_to_a`), 1 undetected local-notation capture, 1 undetermined. Population first-match: adaptation 66, wrapper 123, capture 193, self_recursive 67, uses_local_notation tag 17, anonymous binder 103, other 300 |
| elab_error, raw passes | 91 | 20 | all rename artifacts (ACC-05) |
| uses_local_notation | 232 | 20 | right as text; recoverable |
| no_render | 150 | 20 | printer/comparator limits; theorems fine |
| aux_proof_not_standalone | 107 | 8 + all errors | builder bug, 107/107 (ACC-04) |
| no_split | 10 | 10 | `: by` statements |
| mismatch | 4 | 4 | capture, 4/4 |

Overall, at least 605 of 1,463 refusals (41%) are builder-caused: 107 + 91 + 4 + 41 + 66 + 193 + 103, with the last two heuristic.

**Elab_failed:** all 61 rows are in `Mathlib.CategoryTheory.Bicategory.Product` (ACC-12).

**Areas with the most refusals:** CategoryTheory 276 (+61 elab_failed), Algebra 172, RingTheory 148, Analysis 120. By rate: Control 4.8%, Tactic 3.8%, AlgebraicTopology 3.5%. Most refused modules: `Tactic.Ring.Common` 32, `NumberTheory.FLT.Three` 22, `CategoryTheory.Monoidal.Functor` 16, `Algebra.DualQuaternion` 16.

## 3. Item 4 — kernel-layer facts (MEASURED, `out/s7_kernel.json`)

- **Per-row partition (median / p99 / max):** premises 3 / 58 / 277 (mean 7.34); vocabulary 23 / 166 / 572; ambient 0 everywhere. 10,559 rows have no premise.
- **References by role:** instance 4,130,549; premise 1,865,303; definition 1,474,127; projection 1,013,499; inductive 934,920; class 651,333; constructor 114,925; recursor 66,053; quot 926; axiom 127.
- **References by side:** proof 5,321,900; both 4,294,562; statement 635,300.
- **Sizes (median / p99 / max):**
  - statement_nodes 92 / 735 / 3,934; proof_nodes 183 / 4,268 / 95,124.
  - proof_depth 28 / 95 / 1,221 (`Real.log_five_near_10`).
  - The tree-expanded sizes are extreme: proof_tree max 1.2e14 (`InternalProjectivityProof.aux`), premise_occ max 1.1e8.
- Duplicates: see ACC-G6.

## 4. Item 1 — source cross-check

See ACC-G2. Grep crudeness:
- The line-head regex counts heads inside strings and quotations (8) and misses one-line `… in lemma` (1).
- A looser "anywhere" regex gives 186,889.
- Blanking comments uses Lean's own comment records, not text matching.

## 5. Item 5 — the 44 checks in VALIDATE.json, all `ok`, read in `reader/scmdb_reader.py` (no re-run)

**Strong re-derivations, from the files alone:**
- `merkle`, `alpha`: every node's digest recomputed from its children's stored digests.
- `dag_topological_and_in_range`: does not range-check binder info or the proj index.
- `levels_well_formed`, `zero_*`, `constants_well_formed`, `constants_sorted_by_components`, `decl_uid_rederived_unique`.
- `python_refs_equal_lean_refs`: DAG-derived constants equal the stored refs.
- `type_refs_rederived`.
- `roles_rederived`: re-derives the role function from stored flags; the flags themselves are trusted Lean facts.
- `premise_partition_rederived`, `references_rederived`, `every_const_node_is_a_reference`.
- `proof_is_rewritten_source`: a text alignment, but fitted after 18 failures (ACC-13).
- `proof_references_map`, `render_heads_resolve`: a head span's text must equal its constant's printed name.
- `source_files_match`, `written_out_rows_have_row_refs`.

**Weaker than the name:**
- `every_target_theorem_accounted` compares per-module COUNTS. The identity holds, verified independently (ACC-G1).
- `text_status_accounted` checks that an `ok` row's `stmt` render EXISTS, not that it is faithful. All are faithful (ACC-G3).
- `references_rendered` passes on a REFUSED render. 159 referenced constants (138 premises, 14 definitions) have only too_long/inaccessible/elab_error/mismatch renders, in 8,228 rows.
- `locals_are_canonical` reads the rename's output pairs and accepted renders' locals, not the proof text. 559 `ok` proofs keep non-canonical binders written after `split_ifs with`, e.g. row 106 `AEMeasurable.isLUB` keeps `h`. The noisier intro/fun heuristics are not used.
- `occurrences_from_info_trees` checks the provenance LABEL only (the builder's claim).
- `ambient_closure_reported` is `True` by construction.
- `files_sha256` covers listed files only; `database_id` binds files, format and boundary, but not MANIFEST `source`/`spec`/`counts`/`text`.
- `rows_and_exclusions_disjoint`, `exclusion_reasons_enumerated`, `no_value_canary`, `rows_have_statement_and_proof`, and the ambient and constitutional checks pass trivially here (ambient is empty).

**Not checked by any validator:**
- `not_written` correctness (ACC-01).
- Exclusion-reason correctness (ACC-11).
- The ROUNDTRIP claims and their scope (ACC-02, ACC-13).

## 6. Could not check

- Nothing was run under Lean. Attributions marked heuristic (capture 193, anonymous binder 103) and the "undetermined" sample rows are not confirmed by re-elaboration. Neither is whether substituting inside auxiliaries would still pass (ACC-02).
- `verify()` was not re-run (29 GB). VALIDATE.json was read and the check code reviewed.
- The elab stage deletes per-module stdout/stderr (`elab.py:260`, `shutil.rmtree(work)`). Renders still in flight at the kill are not logged, so the 629 s budget cannot be itemised exactly; the render stage's timings for the same constants stand in.
- I used my own seeded samples, not the shared dossiers.

## 7. Scripts and evidence (`scripts/`, outputs in `out/`)

| script | what it does |
|---|---|
| `s1_constants.py` | constant projection |
| `s2_modules.py` | decls, checks, rows, comment-aware grep |
| `s3_join.py` | statuses, areas, not_written classes, check↔row join |
| `s4_classes.py` | exclusion patterns, twins, instance bodies, sample |
| `s5_refusals.py` | error clusters, per-class samples in `out/samples/` |
| `s6_refusal_mechanisms.py` | feature enrichment, attribution |
| `s7_kernel.py`, `s7b_check_dups.py`, `s7c_shared_nodes.py` | partition, sizes, duplicates |
| `s8_suff_coverage.py` | ACC-02 reconciliation |
| `s9_validation_strength.py` | §5 measurements |
| `s10_alignment_rows.py` | the 18 alignment rows |
| `s11_premise_kinds.py` | premise role composition |
| `s12_nw_table.py` | not_written mechanism table |
| `s13_area_losses.py` | per-area losses |
| `s14_mismatch_nodiff.py` | ofNat comparator cases |
| `s15_dup_local_notation.py` | redefined local notation |

Remote evidence: `remote/elab_RUNINFO.json`, `remote/render_RUNINFO.json`.
