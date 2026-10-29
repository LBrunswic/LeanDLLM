# V-refs: adversarial verification of lane `refs`
**Database:** corpus_v5d-mathlibonly, `database_id 258bae4d…`

**Host and run conditions:**
- Host node1, read-only.
- Every Python run went through `systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 nice -n 15 ionice -c2 -n7`, one at a time. Peak RSS was 2.5 GB.
- No `row_text`/`render`/`constants` index was built. No Lean, lake or git.

**Files:**
- Scripts: `verify/V-refs/scripts/`
- Outputs: `verify/V-refs/out/`
- Verdicts: `verify/V-refs/verdicts.json`

## How my paths differ from the lane's

**Constants.** My own table, `ctab.py`, built from `names.jsonl` and `constants.jsonl`. I did not use the lane's `consts.pkl`.

**Renders.** `vr_render_scan.py` streams every one of the 358,070 renders once and runs two methods. Neither is the lane's. The lane lexes every identifier, looks it up in the whole name table, and keeps those outside every head or notation span.
- **Method A (count per constant of the type).** For each constant in the rendered constant's kernel `type_refs`, it compares the whole-identifier tokens equal to its printed name with the number of head spans naming it.
- **Method B (name-free coverage).** It lists every identifier token that no leaf span (head, head_abbrev, notation, bvar, binder, label, other) and no `locals` span covers, and classifies them afterwards.

**Proofs.**
- `vr_module_pass.py` reads `text/modules/<M>.jsonl` and `text/src/<M>.lean` in SOURCE coordinates. It never calls `proof_records_of` or `ProofAlignment`, which is the lane's path.
- The view's `occurrence_kind` is re-typed in this script and applied to the source text.
- For REFS-03, source and proof are aligned by line and token index after blanking comments.
- **Known limit.** I do not read the `row_refs` of the 162 rows that write out notation. That explains the small 61, 567 and 619 deltas below.

**Order.** I read the lane's scripts only after I had my own numbers.

---

## REFS-01 (major): CONFIRMED

**Numbers.**

Method A, cleaned of its own false positives (885 Name literals such as `` `Nat ``, 9 field labels, 49 fronts, and 1 name inside a notation span, c=536664):

| scope | occurrences | renders/rows |
|---|---|---|
| ok statements | 191 + 4 = 195 | 150 rows |
| not_written | 55 | 46 rows |
| refused | 4 | 4 rows |
| other sig renders | 1,482 | 436 renders |

- **ok statements.** The 191 are at identical (render, offset) to the lane's set. The lane's 4 others are in rows 72060, 79030 and 215543 (×2), tokens `RingCon.Quotient`, `Filter`, `HasQuotient.Quotient` and `AddSubgroup`. They are constants printed only inside a `pp.analyze` ascription type, so they are not in `type_refs`. I read them: the same mechanism. In row 79030, `(↑x₂ : Filter.{u} x₀)` is in the second arrow copy.
- **other sig renders.** All 1,482 are in my set.
- **Slot reach.** It was re-derived with an independent depth-1 (the source-coordinate module pass).
  - GOLD: 1,040 ok rows, 248 constants. Exact.
  - Kernel references: 3,882 rows, 293 constants. Exact.
  - In the dev view, 846 of the 1,040 rows are emitted (`view/shard/splits.json` `assignment_by_id`).

**Mechanism, in both codebases.**
- **Arrow fold.** Lean v4.33.1 `Delaborator/Builtins.lean:1071-1072`: `let stxT ← mstxT` is reused by `curNames.foldrM (fun _ stxBody => \`($stxT → $stxBody))`.
- **Regroup.** Builtins.lean:1033-1035 (the lane cites 1031-1033). The group is delaborated at the next binder, so its domain prints twice with one position.
- **scmd-export.** `Render.lean:840-858` keeps `best`, the shortest span per position, with a single `out.push`. Only a notation position keeps every minimal span.
- **FORMAT.md:368** says "A name keeps one span, its shortest text."

**Positional proof.**
- In row 104756, the first copy is the head at pos 324 and the codomain is pos 325. They are child 0 and child 1 of node 81, the inner pi. So the first copy carries the INNER binder's domain position, and the outer binder's domain (pos 80) is never printed.
- Row 80667 shows the same: 21828 and 21829.
- This is exactly what the Lean code does: both copies carry one position, and Render keeps one span for it.

**Examples read by hand (12 rows).**

| row | case | what I saw |
|---|---|---|
| 80667 | arrow fold | 2nd `Set x₀` at [66,72) has no span, and its `x₀` has no locals span |
| 104756 | arrow fold | 2nd `Bool` unspanned |
| 19934 | regroup | `BoxIntegral.Box x₀ → (x₆ : BoxIntegral.Box x₀) → …`: the copy inside the dependent binder is unspanned |
| 183628 | double ascription | the outer `WithZero.{0} (Multiplicative.{0} ℤ)` has only the `ℤ` notation span |
| 128034, 152164, 80669, 83616, 223484, 216438, 209530, 221462 | seeded sample (20261003) | all arrow folds |

The lane's producer split is 145 arrow repeats and 50 others. My approximate split is 148 directly after `→` and 43 elsewhere.

**Unrecorded.**
- Nothing in FORMAT.md.
- Nothing in `reports/gaps/*.json` (S43d holds GAP-M2-036, 037 and 038, none of them this).
- Nothing in `compliance.py` `UNRECORDED_SHAPES`.
- The only mention is this review's own draft, `LeanDLLM-v5d-view/doc/corpus-review-2026-10-03-v5d-mathlibonly.md`, created 05:31 today.

**Severity.** Major is fair. The defect silently puts constant names into GOLD slots of 846 emitted examples, and no check reads slot text.

## REFS-02 (major): CONFIRMED-WITH-CORRECTION

**What holds.**
- **Name-free scan (Method B).** 550 ok statements contain an unspanned front. Also 47 not_written, 3 refused and 22 other renders.
- **ok per-front counts, all equal to the lane's:**
  - MDiffAt[ 243, mfderiv% 133, MDiff[ 115, mfderiv[ 113, T% 88, UniqueMDiffAt[ 72, HasMFDerivAt[ 70, UniqueMDiff[ 51, HasMFDerivAt% 46;
  - Continuous[ 43, IsOpen[ 39, d% 32, d[ 27, IsClosed[ 12, closure[ 3.
- **Code.** Mathlib `Topology/Defs/Basic.lean:212-224` holds the app_delabs `IsOpen[$x]` and `Continuous[$x, $y]`. `Geometry/Manifold/Notation.lean:923-929` makes `mfderiv[` elaborate to `mfderivWithin`, and line 1086 has `app_delab mfderivWithin`. So NC-11 names the wrong constant.
- **bundle150.** Its xfail row 243957 is `mfderivWithin_inter`, and NC-11 reports `mfderiv` there.
- **compliance.py.** Line 473's comment and lines 507-508's `[`-only shape are both as the lane says.

**Corrections.**

(a) **The NC-11 split** (`vr_front_view.py`, joined to `nc11/hits.jsonl`):

| | lane | measured |
|---|---|---|
| rows whose front is spelled like a constant (lexical prediction) | 297 | 297 |
| rows NC-11 actually hits at a front | — | 293 |
| front rows refused for any hit | — | 299 |
| front rows passing the spelled check | 253 | 251 |
| of those, emitted by the dev view | — | 26 |

- The 4 missed rows are 243973, 243982, 243983 and 244000. They are REFS-07a's ascription bug. They spell `mfderiv` and still pass the check, but none was emitted.
- 6 front rows (63177, 63179, 124649, 124887, 124888, 223622) are refused only for proof-side hits.
- The 26 emitted rows carry UniqueMDiffAt[, UniqueMDiff[, MDiff[, MDiffAt[, d% and d[.

(b) **Slot exposure** (`vr_front_named.py`). With every unspanned front, it is 835 ok rows and 391 GOLD constants. The lane's 563 rows and 215 constants count only fronts spelled like a constant.

(c) **Severity: minor for the view.** Untagged notation hides its constant far more widely than fronts (`vr_symbol_cover*.py`, characters outside every head or notation span in ok statements):

| notation | ok rows with an uncovered occurrence |
|---|---|
| ∃ | 8,375 |
| ⊆ | 5,769 |
| ∑ | 2,807 |
| ∏ | 1,750 |
| ⊔ | 1,518 |
| ⨆ | 1,488 |
| ∉ | 1,480 |
| ⋃ | 1,479 |
| ⊓ | 1,449 |
| ⨅ | 971 |
| ⋂ | 695 |
| ↑ | 28,646 |
| ⇑ | 11,862 |
| ↥ | 6,360 |

- The union for binder, big-operator, lattice and set notation is 24,306 rows (13.1%). With the coercion arrows ↑/⇑/↥ it is 59,648 (32.2%).
- I read rows 77, 58 and 201: ∃, ⊆, ⊔ and ∉ carry no span.
- The builder's own probe measures this class (`docs/v5d-probes.md:114-119`, "head of a spanned spine": 2.7% / 3.8% of constant nodes). FORMAT.md:368-370's "the one met, in 3 rows" is therefore wrong far beyond the fronts.
- For the view, a notation reference is non-denoting text either way. So the 251 front rows lose nothing that every ∃ or ∑ row does not.
- What is specific to fronts is instrument-side: the `%` forms are filed as UNRECORDED, `mfderiv` is named for `mfderivWithin`, and the comment at compliance.py:473 is wrong.

## REFS-03 (major): CONFIRMED

**Method (`vr_module_pass.py`).**
- Take original prov-`fvar` records of kind `ident` from the source records.
- Blank the comments, then map each record to the stored proof by line and token index. No row has differing line counts.
- Kept: 2,292 uses and 62 binders, so 2,354 occurrences, 287 names, 938 rows.

**Against the other two methods.**
- **V-hand.** The row set is identical to V-hand's `scale_canon.json` once the bare `intro` keyword is excluded: 938 = 938, and 0 rows differ in their per-name counts. The raw JSON's 1,198 rows include 260 whose only entry is `intro`, an anonymous local spanning the keyword. V-hand's report excludes them.
- **The lane.** All 150 entries of its per-name table are identical (occurrences, rows, binder and use).
- **Examples.** The lane's rows 85797, 75895, 74311, 48721, 52752 and 18368 are all present.

**Code.**
- Elab.lean:925-937: a binder enters `names` only without macro scopes and with its own text.
- Elab.lean:939-941: a use is renamed only if its text is in `names`.
- Canon.lean:24-25.
- Neither validator reads proofs: `scmdb_reader.py:803-806` and `test_database.py:89-91` / `130-132`.

**Reach and limit.**
- The dev view emits 689 of the 938 rows.
- This is a lower bound: 1,173 local occurrences on lines whose token counts differ were not judged, and 54 had no source token.

## REFS-06 (minor): CONFIRMED-WITH-CORRECTION

**My classifier** (`vr_nc11_classify.py`, rules written before reading the lane's):

| class | hits |
|---|---|
| universe names | 662 (136 ok target, 509 not_written, 5 refused, 12 proof) |
| sort keywords and Name literals | 7 |
| case tags, `next`, `iterate`, `open … in`, `where` helpers | 26 |
| read by hand, missed by my regex | 4 (`next` in 122586, `iterate` in 153153 and 154776, `where aux` in 185034) |
| **total false positives** | **703 of 1,164** |

**FP-only rows.**
- My set is 129 pure rows plus 6 kept-local rows, 135 in all. It is the lane's set: its local_fvar-inclusive 132 plus the 3 rule-set rows 209075, 209076 and 209214.
- **Correction.** The 6 rows 14364, 18368, 52752, 75895, 153289 and 153294 are refused only for author-named locals: `f₁`, `h`, `lt` and `le`. These are false positives as constants but real Article-4 defects. So 129 rows are dropped for nothing, 100 of them universe-only.

**Hand check, 35 rows.**
- **Sample.** 12 universe-only rows (seeded), 17 of the 29 non-universe rows (seeded), and all 6 kept-local rows (`refs06_hand_sample.json`).
- **Result.** Every pure row is an instrument false positive:
  - `Type w` or `.{v}` read as `Presheaf.w` / `Valued.v`;
  - `| @cons …`, `| @id x =>`, `case cons.left`, `case nil.nil`, `next …`, `iterate 4`;
  - `open scoped Fin.CommRing in`, `where aux`;
  - `Type u_1` read as `PSet.Type` (163533);
  - `rule_sets := [Sym2]`.

## REFS-10 (minor): CONFIRMED, in full

**Exact:**
- Kernel references: 8,352,712.
- Text-denoted constants that are not kernel references: 27,231, in 15,614 rows.
- By role: premise 23,685, definition 2,699, inductive 560, projection 151, class 121, constructor 15.
- Top constants: Function.comp_apply 747, Set.mem_ofPred_eq 573, smul_eq_mul 535, ne_eq 523, Set 434, rfl 141.
- 136 rows have an empty depth-1.

**Surplus:**
- Total is 6,587,602, which is +61 because I do not read the written-out rows' `row_refs`.
- Per row: mean 35.5, median 23, p90 79, p99 205, max 791, 999 rows with none. All exact.
- By role: instance 3,456,669, class 104,772, constructor 83,476 and recursor 52,913 are exact; every other role is within 43.

The notation-named split (541,057) was not re-derived.

## REFS-08 (good): CONFIRMED, in full

**Path.** I read the source text at every original term/syntax, non-binder constant occurrence, independently of the alignment. That is 985,038 occurrences: the lane's 985,605 less 567 row-check references inside written-out notation, which I do not read.

**Shapes:**

| shape | count |
|---|---|
| exact name | 381,339 |
| dotted suffix | 313,314 |
| field piece | 225,932 |
| numeric piece | 39,352 |
| notation token | 16,985 |
| leading dot | 6,902 |
| `_root_.` | 1,145 |
| escaped | 4 |
| alias | 65 |

**The 65 aliases, all read.**
- 64 are `export`ed names. Each export is in the Mathlib source:
  - Antidiag/Prod.lean:71;
  - MeasureSpaceDef.lean:358;
  - Fourier/Notation.lean:115 and 235;
  - CommShift.lean:156;
  - Quotient.lean:59;
  - Localization/Triangulated.lean:51;
  - ConvexSpace/Defs.lean:270.
- 1 is the renaming open of row 143959 (`max'`).

**Notation tokens.** The 14,840 identifier-like notation tokens that differ from their constant's name are all symbols: ℝ, ℕ, π, cexp, 𝓞 and the like.

## REFS-11 (good): CONFIRMED-WITH-CORRECTION

**(a) `rfl` in patterns.**
- 0 `rcases`/`obtain`/`rintro` pattern `rfl` is recorded as a constant. The one case my heuristic flagged is an `rfl` inside `obtain`'s type ascription (row 103734).
- Term-mode `rfl` patterns are recorded as the constant `rfl` (a `@[match_pattern]` def), a real reference: 17 in `intro ⟨…, rfl⟩`, 127 in fun/match patterns.

**(b) Locals read as constants.**
- 0 constant occurrences sit at an ORIGINAL ident local's span.
- 295 share a span with a synthetic implicit-argument hole of a term-mode constructor pattern, for example `fun ⟨_, g, rfl⟩` and `| none, none, _`.
- 12 constant occurrences spell a local's name. All 12 are Lean's own constant info, which I read.

**(c) Field labels.**
- 8,741 occurrences are prov `field`.
- No structure-instance label is recorded as `term`. I read a seeded sample and all six line-initial cases: every term before `:=` is the end of a `have` type. 10 configuration options are classified `option`.

**(d) Correction.**
- 116 of the 5,927 "case labels", in 44 rows (33 emitted by the dev view), sit in tactic-mode `match` alternatives. Examples: `| Int.ofNat _ =>`, `| (Nat.succ n) =>`, `| some ⟨u, hu⟩ =>`, `| true =>`, `| .inl i =>`.
- These are pattern constructors, which FORMAT.md:320-321 and source.py:38-39 call real references.
- Lean wraps tactic-`match` alternatives in the same `null` record as induction/cases alternatives, so `case_label_spans` marks them as labels. The view then writes the constant's name as text, and NC-11 cannot see it because the span exists.
- The other 5,811 are true alternative names (induction 4,864, cases 947).
- My pattern-`rfl` token count is 11,753 against the lane's 11,008. The difference comes from a different definition of the pattern part and is not material.

## REFS-05 (good): CONFIRMED

**Run.** From `/home/maxbrain/LeanDLLM-v5d-view`:

    SCMD_COMPLIANCE_DATABASE_BUNDLE=nc11/bundle150.json SCMD_TIERS=unit,measure python -m pytest -q tests/compliance/test_database.py

I added `-p no:cacheprovider` and `PYTHONDONTWRITEBYTECODE=1` so nothing is written into the repo.

**Result.** 6 passed, 1 xfailed. The strict xfail is `test_database_no_constant_is_spelled_outside_a_reference`.

**The xfail's cause.** The instrument on bundle150 gives exactly 2 hits: row 243957, `mfderiv` at offsets 503 and 531, shape `notation_front`.

**Option occurrences.** 16,968 in total. 10,922 have a null constant, and 10,913 of those sit under `Lean.Parser.Command.in`. 5 lie in ok proofs. All exact.

**Cross-check.** I classified every one of the 1,510 NC-11 hits myself, and the class totals equal the lane's.

## Beyond the lane

1. **Untagged notation is everywhere in statements** (REFS-02 (c)): 24,306 ok statements, or 59,648 with coercion arrows.
   - This is a real gap against Article 1 at the database level, and a FORMAT scope error.
   - It is not a pointer loss for the view.
2. **Tactic-`match` pattern constructors are made labels** (REFS-11 (d)): 116 occurrences in 44 rows, 33 emitted.
3. **Reach into the dev view:**
   - REFS-01: 846 emitted rows;
   - REFS-03: 689;
   - REFS-02: 26 rows with non-name fronts.
4. **Incidentally confirmed:**
   - REFS-09's counts. My term count of 1,216,664 plus 619 placed row references gives 1,217,283. fvar 1,282,579, field 8,741, auxlocal 831, syntax 792 and option 5 are exact, and the view kinds agree within the `row_refs` delta.
   - REFS-07a's 4 rows.

## What I could not check
- **No Lean.** I did not test whether affected rows decode and elaborate.
- **The lane's 2,777-row NC-11 input cross-check was not re-run.** Instead I classified every hit independently.
- **Written-out rows.** The `row_refs` of the 162 written-out rows are not read on my source path. That is the cause of every small delta above.
- **Not re-derived:** REFS-10's notation-named surplus split.
- **Not taken:** REFS-04, REFS-07(b,c) and REFS-12.
- **Distractor slots** were not counted, as in the lane.
- **The REFS-01 producer split** is approximate.
