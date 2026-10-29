# Lane hand-a — 100 rows of corpus_v5d-mathlibonly read by hand

**Release** `database_id 258bae4d…` (node1 copy at `/data/scmd/scratch/v5d/ml-review/release/`). **Sample** `sample.json` key `hand-a`, 100 rows (seed 20261003, stratified by Mathlib area, plus refused rows stratified by check): **93 `ok`, 7 `refused`**. Every row's dossier was read. When a dossier did not settle a point, I read the source file it names: local notations, `include`, the scope of `≫`, `≪` and `ℵ₀`, `#adaptation_note`. I used no Lean and no `row_text`/`render`. Every Python run went through the capped scope (4 GB), one process at a time.

The lane's outputs, all in this directory:

- `rows.jsonl` — one line per row: `statement` / `proof` / `references` / `row` verdicts, each `{verdict, why, text}`; judged `classes`; and `measured_flags`.
- `findings.json` — 19 findings: 4 major, 9 minor, 6 good.
- `aggregate.json` — rates and class tables.

**What "MEASURED" means here.** A script in this directory counted it:

- `show.py --check-all`: an independent proof↔source comparison, with its own comment lexer;
- `refcheck.py`: every proof `occ` against the row's kernel `references`, and statement references that have no span;
- `measures.py`: renames, premises, `rfl`, comments, render levels, binder notation;
- `localcheck.py`, `localnot.py`: canonical locals; file-local notation in the sample;
- `scale_localnot.py`: file-local notation over all 185,361 `ok` rows, in one streamed pass;
- a `grep` of the row-check records for the `#adaptation_note` error.

"JUDGED" means I read the row against its source declaration and context and decided. The judgments are in `j/b01.py … j/b34.py`, one `J(row, statement, proof, references, row, classes)` per row.

**How refused rows are judged.** The statement and proof verdicts judge what the database stores. The row verdict judges the refusal itself:
- `minor`: a correct refusal that loses a row;
- `defect`: a refusal caused by the builder.

## 1 · Verdict rates

| field | all 100 rows: ok / minor / defect | 93 `ok` rows | 7 refused |
|---|---|---|---|
| statement | 71 / 21 / **8** | 70 / 19 / **4** | 1 / 2 / 4 |
| proof | 94 / 5 / **1** | 91 / 2 / 0 | 3 / 3 / 1 |
| references | 81 / 17 / **2** | 76 / 15 / **2** | 5 / 2 / 0 |
| row (learnability) | 66 / 33 / **1** | 66 / 27 / 0 | 0 / 6 / 1 |

- **All four fields `ok`:** 40 of 93 `ok` rows (43.0%, 95% CI 33.4–53.2).
- **At least one `defect`:** 6 of 93 `ok` rows (6.5%, CI 3.0–13.4):
  - statement: 95498, 133415, 218892, 242662;
  - references: 157624, 168346.
- **Statement fidelity:** no `ok` row states a different proposition from its source (93/93, CI 96.0–100).
  - Every statement `minor` or `defect` is about readability or being standalone, not about meaning.
  - The exception is 218892, whose meaning depends on file-local notation (HA-01).
- **Sample design.** It is stratified by area with a floor of 2 per area, so the rates approximate the corpus rather than estimate it exactly. HA-01 is the one rate measured on the whole corpus.

## 2 · Findings, ranked

**No blocker.** No row serves a wrong statement, a proof that is not the source's, or a term reference to the wrong constant.

### Major

**HA-01 · Statements print FILE-LOCAL notation, so ~1,000 rows are not standalone.** MEASURED at corpus scale and JUDGED on 218892.

- **The sample row.** In 218892 (`WeierstrassCurve.Projective.isUnit_dblZ_of_Y_ne`) the statement reads `(h₂ : x₂ z ≠ 0) … (h₄ : x₂ x * x₃ z = x₃ x * x₂ z)`.
  - `x`, `y` and `z` are the source file's `local notation3 "x" => (0 : Fin 3)`, `"y" => 1` and `"z" => 2` (lines 64–68).
  - Standalone they read as free variables. Their values appear nowhere: the spans only say `OfNat.ofNat`.
- **Corpus scale.** `scale_localnot.py` counts **1,023 `ok` rows (0.55% of 185,361) in 65 modules** whose statement prints a token of a `local notation/notation3/infix…` declared in the row's own file:
  - by token: `z` 283, `x` 215, `y` 202, `tsze` 104, `~ᵤ` 93, `σₙ` 80, `⟪` 64, `~ᵢ` 46, `⟦⟧` 27, …;
  - by module: EllipticCurve Projective/Jacobian Formula, Basic and Point (295), TrivSqZeroExt, GroupWithZero.Associated, CFC, Topology.Inseparable, ….
- **Precision.** I spot-checked more than 20 hits over 12 tokens, and all were true. Some are harmful beyond being unreadable:
  - **227663** `Commute (L x₁) (R x₁)`: Jordan multiplication, where `L`/`R` look like variables.
  - **90392** `‖x₀ ↪ x₁‖ = Nat.descFactorial ‖x₁‖ ‖x₀‖`: `‖α‖` is `Fintype.card` and collides with the global norm notation.
  - **237** `Finmap.entries ⟦x₂⟧`: `⟦·⟧` is `AList.toFinmap` and collides with `Quotient.mk`.
  - **59884** `↑γ`: Euler's constant.
- **Why the row check passes anyway.** It reads the statement back in the file's own scope.
- **The asymmetry.** FORMAT writes a nullary local notation out in the *proof* "so that row is stated standalone". The *statement* gets no such treatment.
- **Code.**
  - `Render.lean:651-666` (`withoutLaterNotation`) keeps every delaborator and unexpander declared before the theorem, the file's local ones included.
  - That contradicts `Render.lean:33-35` ("A rendered statement therefore means the same thing wherever it is read").
  - The proof side is handled by `Elab.lean:861-873` (`expandNotation`).

**HA-02 · Higher ladder rungs (L1+) produce a second, notation-free statement dialect.** MEASURED and JUDGED.

- **How often.** Of the 93 `ok` statements:
  - 77 are L0, 6 are L1, 8 are L3 and 2 are L4;
  - 10 of 93 (10.8%, CI 5.9–18.7) carry 6–24 universe-annotated heads each.
- **What changes.** L2+ renders lose the infix and binder notation: `Eq.{u_3 + 1}`, `HAdd.hAdd.{0, 0, 0} (HMul.hMul.{0, 0, 0} (Neg.neg.{0} x₀) …)`, `Membership.mem.{u_3, u_3} (PartialEquiv.source.{u_3, u_2} …) x₇`.
- **L1+ noise.** 14 rows (15.1%) carry it:
  - named arguments (`(α := x₁ → x₂)`, `(β := fun (x_scmdb1 : x₁) ↦ x₂)`);
  - `@` with `_` (`@MeasureTheory.integral.{u_2, 0} _ _ _ _ …`);
  - `x_scmdbN` machine binders (3 rows).
- **Length.** The median render is 2.7× its source signature at L0 and **6.2× at L2+**.
- **Unreadable** (JUDGED), 3 rows (3.2%):
  - **95498**: 16 lines for a one-line Gaussian integral;
  - **133415**: 14 lines, `E ≃L[ℝ] E` printed as `ContinuousLinearEquiv.{0, 0, u_1, u_1} (RingHom.id.{0} ℝ) x₀ x₀`;
  - **242662**: 17 lines for a 3-line statement.
- **Faithful nonetheless.** All of them read back `alpha`/`alpha_norm`. The cost is learnability: about one training statement in ten is in a dialect no human writes, and nobody will write it at test time.
- **Code.** `Render.lean:28-32` and FORMAT:178-185 (the ladder).

**HA-03 · The proof's spelled constants are not a subset of the row's `references`.** MEASURED (`refcheck.py`).

- **How often.** **54 of 451 proof constant occurrences (12.0%), in 17 of 93 `ok` rows (18.3%, CI 11.7–27.3),** name a constant that is not among the row's kernel `references`.
- **22 are original text:**
  - simp-list lemmas that simp applied by definitional unfolding (rfl-lemmas) or never used: 13 occurrences in 4 rows (55025, 141807, 182531, 244220);
  - the four `rfl` match patterns of 125118;
  - HA-04's case labels and config option.
- **32 are synthetic expansions spanning a whole tactic:**
  - `simp_rw […]` → `Lean.Meta.Simp.Config.failIfUnchanged` + `Bool.false` (6 rows);
  - `cat_disch` → `id`, `Option.some`, `Lean.Meta.TransparencyMode.default`, `Aesop.Options.introsTransparency?`, `Bool.true`, `Aesop.Options.terminal` (46625);
  - `fun () ↦` → `Unit.unit`/`PUnit.unit` ×8 (52923);
  - `rw [agmSequences]` → `NNReal.agmSequences.eq_1` (151448);
  - `by_contra` → `Decidable.byContradiction` (159178).
- **It is not cosmetic.** In **55025** the author's proof is `simp only [unop_comp, Category.assoc]`.
  - `unop_comp` is a `:= rfl` lemma (`Opposites.lean:95-96`), so simp uses it without leaving a trace in the kernel term, and it is **not a reference of the row**. The proof needs it, though I did not re-check that with Lean.
  - So a BASE built from `references` cannot express the gold proof.
  - The row's sufficiency guarantee is about the kernel term, not about the text a model must write.
- **Code.** `references` are kernel-derived (FORMAT:117-131); proof references come from info-tree `occ` records (FORMAT:239-247, 268-285). Nothing reconciles the two sets or flags the difference.

**HA-04 · Wrong-role reference spans are still emitted, with no role field to filter them.** JUDGED (every span of 100 rows read).

- **The spans.**
  - **157624**: three case-alternative labels, `| zero =>` → `Submodule.zero`, `| add …` → `Submodule.add`, `| smul …` → `Submodule.smul`.
  - **96194** (refused): the wildcard alternative `| _ …` → `Graph.mk`.
  - **168346**: the simp option in `simp +contextual`, twice, → `Lean.Meta.Simp.Config.contextual`.
- **Their records.** All have `prov term, original true`.
- **How often.** 2 of 93 `ok` rows (2.2%, CI 0.6–7.5) and 5 occurrences. That is consistent with LeanDLLM's gold oracle, which found these classes in 11 of 831 decoded rows.
- **Why it matters.** Decoding these spans back to names breaks the proof.
- **Known but unfixed.** FORMAT:310-325 documents both classes and says a per-occurrence role "is not recorded yet". Case alternatives can be located through the `null` tactic records; configuration options cannot.

### Minor

**HA-05 · Comment blanking breaks `#adaptation_note`.** MEASURED, and JUDGED on 77620.

- **Mechanism.** Article 13 blanks `docComment` nodes. The `#adaptation_note` tactic *requires* its `/-- … -/`.
- **Size.** **66 rows in 56 modules** are refused `elab_error` (raw and canonical) with Lean's own error, "Adaptation notes must be followed by a /-- comment -/". That is 66 of the 960 `elab_error` checks.
- **Sample row.** 77620, a 40-line Euclidean-geometry proof. Its stored proof keeps the bare `#adaptation_note`; the rest of that line and the next 4 lines are blank.
- **Code.** `Elab.lean:145-150` (`syntaxComments` takes `docComment` nodes as comments) and `Elab.lean:662-672` (`blankSpans`).
- **Fix.** Keep `/-- -/` or drop the no-op tactic.

**HA-06 · Statement constants with no span.** MEASURED.

- **Size.** 194 of 959 non-instance statement references (20.2%), in 66 of 93 `ok` rows, have no span.
- **By constant:** `OfNat.ofNat` 24, `DFunLike.coe` 18 (`⇑` and implicit coercions), `Membership.mem` 9, `Subtype` 7, `Nat` 7, `Exists` 6, `Finset.univ` 5, `RingHom.id` 5, `Finset.sum` 4.
- **Binder notation never carries its constant:**
  - plain `∃`: 0 of 7 uses;
  - `∑`: 0 of 6;
  - `∏`: 0 of 1;
  - in 12 rows (11 ok and 1 refused). Only `∃ᶠ`, `∫ᶜ` and `⋃₀` have spans.
- **Contradictions with the docs.** This contradicts FORMAT:365-370 ("mathlib's manifold notation … is the one met"). It also contradicts `Render.lean:25`, which says `pp.tagAppFns` makes `∑ x ∈ s, f x` carry its head constant.
- **Impact.** It matters for reference completeness, not readability.

**HA-07 · A scoped notation prints only when the file `open`s its namespace.** JUDGED, with each notation's scope checked in the sources.

- **What happens.** A notation scoped to a namespace is printed only if the file says `open X`; being inside `namespace X` is not enough.
- **Rows that lose the author's notation:** 6 of 93 (6.5%):
  - `≫` → `CategoryTheory.CategoryStruct.comp` (52923, 55025);
  - `≪` (139973);
  - `ℵ₀` (22252);
  - `ℝ≥0` (151448);
  - `R[X]` (168346).
- **Rows that keep the same notations,** because their files `open` the namespace: 8383 (`μHE[·]`), 167266 and 169293 (`R[X]`), 216176 (`ℍ`), 12464/46625/50151/182531 (`≫`).
- **Contradiction with the docs.** `Render.lean:33-35` ("scoped notation never prints") is contradicted in both directions.

**HA-08 · `renamed` holds only the names bound inside the proof.** MEASURED by an independent source↔proof comparison.

- **Size.** 51 of 93 `ok` rows have 130 header-parameter renames missing from `renamed`. Example: 7840 maps `e` to `x₅`, yet `renamed = []`.
- **Contradiction with the docs.** FORMAT:227-230 says `renamed` maps "every local's WRITTEN name".
- **Code.** `Elab.lean:916-935`.

**HA-09 · Some author names survive the rename.** MEASURED and JUDGED.

- **Rows.** `split_ifs with h` keeps `h` (150852), and `split_ifs with hpn` keeps `hpn` in `rw [← Nat.div_mul_cancel hpn]` (169293). 2 of 93 rows.
- **Cause.** No binder record sits on the name, so `Elab.lean:925-927` skips it and its uses are never renamed.

**HA-10 · Namespace capture in renders.** JUDGED.

- **What happens.** The renderer prints in the root namespace, so a root name that the declaration's namespace shadows is printed bare:
  - 3832 prints `associator` for `_root_.associator` inside `AddMonoidHom`;
  - 10410 prints `TensorProduct.lid` inside `Algebra.TensorProduct`.
- **Consequence.** Both are refused as `mismatch`, which is the correct outcome. Corpus-wide the class covers at most 4 rows (ELAB `row_checks.mismatch = 4`).

**HA-11 · `premises` are mostly lemmas no human proof writes.** MEASURED.

- **The split.** Of 596 kernel premises in the 93 `ok` rows:
  - **241 (40.4%)** are named in the proof text;
  - **242 (40.6%)** are elaborator plumbing (`Eq.mpr`, `congrArg`, `of_eq_true`, `eq_self`, `propext` …);
  - **39** are tactic certificates, in 3 rows. In 224660, one `linarith` alone contributes 37 `Mathlib.Tactic.Ring.*`/`Mathlib.Meta.NormNum.*` lemmas.
- **Impact.** A BASE made of `premises` is dominated by lemmas the model will never write. Only the `occ` records separate what the author chose.

**HA-12 · Thin rows.** JUDGED and MEASURED. This is Mathlib's nature, not a builder defect.

- **Shape of the 93 `ok` rows:**
  - **22 (23.7%)** are one-token closures: `rfl` ×14, `by simp`, `ext; simp`, a bare lemma name, `.empty`, `.refl _`;
  - **22** apply one lemma;
  - **49** are multi-step.
- **Length.** The median proof is 2 lines; 13 rows have ≥ 5 lines.
- **Infrastructure.** 2 rows are `Mathlib.Lean` infrastructure (`Thunk` rfl lemmas) and 1 is a norm_num support lemma (125118).

**HA-13 · Ladder documentation drift.**

- **The disagreement.** `Render.lean:28-32` says L3 = `pp.explicit`; FORMAT:178-185 says L3 = typed coercions and L6 = `pp.explicit`.
- **Which is right.** The L3 renders in the sample (204873, 133415) match FORMAT.

### What the sample shows the database does well

These are verified with the same rigour as the defects.

- **HA-G1 · Proofs are the author's proofs, exactly.** MEASURED, independent of the builder's `ProofAlignment`.
  - All **97 of 97** stored proofs equal their source's value region to the end of the command, line for line and token for token.
  - The only differences are comment blanking (by my own lexer) and an injective written→canonical rename.
  - Layout, bullets, `<;>`, `|>.` and equation-compiler alternatives all survive (125118 has no `:=`).
- **HA-G2 · No comment text anywhere.** MEASURED.
  - No comment marker, `⋯`, `✝` or `sorry` appears in any of the 100 statements or proofs.
  - Docstrings on sources (71653, 117229, 127296, 133415, 238679, 240011, 244370, …) never leak.
  - Neither do docstrings embedded in attributes (146106 `@[to_additive /-- … -/]`).
- **HA-G3 · Statements are faithful.** JUDGED.
  - **93/93** state the source's proposition.
  - Section variables are bound exactly as Lean includes them:
    - `include hT` → `h₀` (46625);
    - `include S in` (213392);
    - `omit … in` (8383, 9521);
    - `variable {𝒜}` updates;
    - shadowed duplicate variables (72822, 72838, 139973);
    - named instance binders (`[t : OrderClosedTopology α]` → `[h₀ : …]`).
  - The source's before/after-colon split is kept: 125118's `∀` stays after the colon.
  - Every binder is `xᵢ`/`hᵢ` (MEASURED). The only exceptions are `x_scmdbN` names inside named-argument lambdas, in 3 rows.
- **HA-G4 · Term references are right.** JUDGED and MEASURED.
  - Every original term, field and dot-ident occurrence I read names the constant the text means: about 385 occurrences, 397 of 451 (88.0%) of which are kernel references. Examples:
    - opened namespaces (`coeIdeal_le_coeIdeal` → `FractionalIdeal.…`);
    - `_root_.map_ne_zero`;
    - private same-file lemmas (63940, 77620);
    - `@IsScott…`;
    - `.1`/`.2` → `And.left`/`Iff.mpr`;
    - leading dots (`.of_algebraMap_eq'`, `.mk` → `Algebra.Extension.Cotangent.mk`);
    - anonymous constructors → `Exists.intro`/`Iff.intro`/`Subtype.mk`.
  - Named-argument labels correctly keep the callee's parameter name, while the header binder of the same name is renamed: `(X := …)`, `(K := x₇)`, `(R := WithBot ℕ)`, `(α := x₀ᵒᵈ)`, `(N := x₃)`, `(k := x₀)`, `(f := …)`.
  - Shadowing survives through the bijection on names (72838, 157624, 168346, 248387, 249918).
  - The only wrong references are HA-04's.
- **HA-G5 · The v5c `rfl`-pattern class is gone.** MEASURED.
  - Of 36 `rfl` tokens, none of the 6 `rcases`/`obtain`/`rintro` `rfl` patterns and none of the 3 tactic `rfl`s carries a reference.
  - All 27 term-mode and match-pattern `rfl`s do.
  - v5c had 18,829 rows with pattern-`rfl` pointers.
- **HA-G6 · Refusals are honest.** JUDGED. 6 of the 7 refused rows are refused for a real reason:
  - no faithful render up to L6 (45532 at 401,566 characters; 177016 at 489,705);
  - a proof term inside the statement (96194);
  - a type that is a `by` block (253077);
  - namespace capture (3832, 10410).
  - The seventh is HA-05.
- **Most statements are clean.** 77 of 93 are L0 and keep the author's notation (`=Θ[·]`, `^[·]`, `⅟`, `ℤ√`, `∫ᶜ … in …`, `#{… | …}`, `≃ᵃ[·]`, `μHE[·]`, `∃ᶠ … in …`).

## 3 · Defect classes, counts and rows

Judged classes come from `aggregate.json` → `classes`; measured flags are listed after.

| class | sev | rows | ids |
|---|---|---:|---|
| STMT-UNREADABLE (L2+, 14–17 lines, notation lost) | defect | 3 | 95498 133415 242662 |
| STMT-LOCAL-NOTATION (scale: 1,023 rows) | defect | 1 | 218892 |
| REFUSED-NO-RENDER / -AUX-PROOF / -NO-SPLIT (statement not stored) | defect (refused) | 4 | 45532 177016 96194 253077 |
| REF-CASE-ALT-LABEL | defect | 2 | 157624, 96194 (refused) |
| REF-CONFIG-OPTION | defect | 1 | 168346 |
| REFUSED-ADAPTATION-NOTE (scale: 66 rows) | defect | 1 | 77620 |
| STMT-HEAVY-RENDER | minor | 14 | 9161 9340 9521 17197 58037 90361 92272 95498 133415 172280 204873 216085 242662 248387 |
| STMT-SCOPED-NOTATION-NAMESPACE | minor | 6 | 22252 52923 55025 139973 151448 168346 |
| STMT-SCMDB-NAME | minor | 3 | 9161 9521 58037 |
| STMT-AT-EXPLICIT | minor | 3 | 90361 95498 213392 |
| STMT-NOTATION-UNTAGGED (`MDiff[s] f`) | minor | 1 | 243022 |
| STMT-SPAN-OUTSIDE-REFERENCES (printer-added `LinearEquiv` ascription) | minor | 1 | 133415 |
| REF-SYNTH-CONFIG | minor | 14 | 46625 52923 77620 95498 109170 125118 151448 157624 159178 168346 169293 215368 224660 239876 |
| REF-OCC-OUTSIDE-REFERENCES | minor | 6 | 55025 125118 141807 157624 182531 244220 |
| PROOF-LOCAL-NOT-CANONICAL | minor | 2 | 150852 169293 |
| REFUSED-NAMESPACE-SHADOW | minor | 2 | 3832 10410 |
| ROW-ONE-TOKEN | minor | 25 (22 ok) | 3832 9161 9340 10410 58037 72822 76976 92272 118426 146609 148984 169870 177016 182809 194755 197692 208344 210698 210699 214046 216085 216176 222232 222385 240011 |
| ROW-LEAN-INFRA / ROW-TACTIC-INFRA | minor | 3 | 210698 210699 / 125118 |
| ONE-LEMMA (informational, row ok) | — | 22 | see `aggregate.json` |

| measured flag | rows (of 93 ok unless noted) |
|---|---:|
| STMT-REFERENCE-WITHOUT-SPAN | 66 |
| RENAMED-FIELD-OMITS-HEADER-RENAMES | 51 |
| PROOF-OCC-NOT-A-ROW-REFERENCE | 17 |
| STMT-BINDER-NOTATION-NO-SPAN (∃ ∑ ∏) | 12 (11 ok + 1 refused) |
| PROOF-LOCAL-RECORD-TEXT-NOT-CANONICAL (2 real: 150852, 169293; 3 record-span artefacts) | 5 |
| STMT-FILE-LOCAL-NOTATION | 1 (corpus: 1,023) |

**Worst verdict by area.** From `aggregate.json`; the defects are spread across areas:
- Geometry 2 of 4 rows (95498, 242662);
- Algebra 2 of 11;
- one each in AlgebraicGeometry, Analysis, CategoryTheory, Combinatorics, MeasureTheory, NumberTheory and Topology.

## 4 · Documented choices that are costly for a model

They are listed here because the brief asks for them. Each is documented, and each is costly.

1. **Statements are printed with full names and no field notation, and every section variable is bound.**
   - At L0 the median render is 2.7× the source signature's length.
   - 12464 is 14×: `𝒰.I₀` becomes `CategoryTheory.PreZeroHypercover.I₀ (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₂)`.
   - Standalone-ness requires the binders. The full names and parent projections are a token cost.
2. **Notation and anonymous-constructor spans cover the whole expression,** with the operands' spans nested inside:
   - `x₇ ⊗ₜ x₈` → `TensorProduct.tmul`;
   - a 5-line `⟨fun h₁ => …, fun h₁ => by …⟩` → `Iff.intro` (244220).
   - A view that turns spans into tokens must handle the nesting and must drop synthetic occurrences.
3. **Canonical numbering does not follow the author's indices.**
   - The author's `h₁ h₂ h₃` become `h₀ h₁ h₂` (215368, 108941).
   - This is correct and consistent, but a text `h₁` in the stored proof can be the author's `h₂`.

## 5 · What I could not check, and why

- **No Lean in this lane.** Faithfulness is judged by reading, and it relies on the builder's round trip for the exact elaborated type.
  - The claim that `unop_comp` is *needed* by 55025's proof follows from its `:= rfl` definition and the goal shape. It was not re-run.
  - 213392's `[Topology.IsScott x₀ Set.univ]` leaves the topology to instance resolution between two local `TopologicalSpace` binders. The round trip says it resolves to the source's `S`; I read that the same way, but did not run it.
- **Corpus-scale prevalence.** It is measured here only for HA-01 (1,023 rows) and HA-05 (66 rows). Everything else is a sample rate with a CI:
  - HA-02 (ladder levels);
  - HA-03/HA-04 (references outside the set, wrong roles);
  - HA-07 (scoped notation);
  - HA-09 (unrenamed locals).
  The renders and refs lanes can measure them over `renders.jsonl` and the module records.
- **HA-01's recall is a lower bound.** It misses:
  - local notations made with `local macro`/`local syntax`;
  - pure-punctuation tokens;
  - untagged notations.
- **`hand-b`'s 99 rows** are another lane's.
- **No row in this sample writes out local notation in its proof** (`row_refs`), so that path was not exercised.
