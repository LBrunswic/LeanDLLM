# Lane hand-b — 99 database rows read by hand

corpus_v5d-mathlibonly, `database_id 258bae4d0f4e1d057e86bbacedf579c0f75c05ba05e2ff64134e086686c11316`, release at `/data/scmd/scratch/v5d/ml-review/release/`. Lane directory: `/data/scmd/scratch/v5d/ml-review/lanes/hand-b/`; paths below are relative to it unless absolute. Builder code: `/home/maxbrain/scmd-bench-v5d-reader/`.

## 1. What was done

- **Input.** The 99 rows under `"hand-b"` in `sample.json` (seed 20261003): 86 `ok` rows stratified by Mathlib area and 13 `refused` rows stratified by check.
  - Every dossier (`dossiers/<row>.md` and `.json`) was read in full.
  - Where a dossier was not enough, I read further sources. That covers continuation-line `variable`s, local notations, namespace and `open` structure, and auxiliaries.
  - Those sources were the source file in `release/text/src/`, the module records in `release/text/modules/`, and the builder code. The builder files were `lean/scmd-export/ScmdExport/Elab.lean`, `Canon.lean`, `Render.lean` and `reader/scmdb_reader.py`.
- **Mechanical aids, written apart from the builder.** All live in `scripts/`, and each ran alone in the 4 GB capped scope.
  - `precheck.py`:
    - re-derives every stored proof from its source with its own line/token aligner (not the reader's `ProofAlignment`);
    - lists every identifier of a statement or proof that no span covers;
    - flags constant occurrences whose text is not a dotted suffix of their constant's name.
  - `uncovered_original_only.py` repeats the coverage test counting only original spans.
  - `noncanonical_fvar_uses.py` and `canon_consistency.py` check Article 4 canonical names.
  - `text_refs_vs_kernel.py`, `stmt_hidden_refs.py` and `sample_ref_classes.py` measure reference classes on the sample.
- **Scale passes.** Classes found by hand were sized over the whole release by streaming `text/rows.jsonl` and `text/renders.jsonl`, each pass under 15 s. The scripts are `scale_text_rows.py`, `scale_split_ifs.py`, `scale_stmt_renders.py`, `scale_spanless_tokens.py` and `scale_uln_notation3.py`; results sit beside them as `*.json`. No index-building reader helper was called.
- **Outputs.**
  - `rows.jsonl`: one line per row, with:
    - four verdicts (`statement`, `proof`, `references`, `row`), each with a one-line `why`;
    - the exact offending `text` on every defect;
    - a `refusal` verdict on refused rows, plus `span_gaps` notes.
  - `findings.json`: 25 findings.
  - `judged.jsonl`: my working notes.

**Grading, stated so the rates can be read:**
- **statement.**
  - `defect`: unfaithful, not standalone, or unreadable (an L3-style render where universes switch notation off).
  - `minor`: faithful, with a readability cost (lost scoped notation, pp.analyze insertions, projection chains).
- **references.**
  - `defect`: a span names the wrong constant, or a constant is spelled with no span. None were found.
  - `minor`: spans that sit on syntax rather than terms (tactic-macro references, case labels).
- **row.**
  - `minor`: a one-token closure, a shim (one lemma applied to the variables), or tactic infrastructure.
  - `defect`: meta code.
- **n/a**: nothing is stored, because the row was refused before canonicalisation.
- **Refused rows** carry a `refusal` verdict: correct / correct but recoverable / documented limit / spurious.
- **Spanless notation** (statement constants with no span) is not graded per row. It is recorded in `span_gaps` and measured (HB-04).

## 2. Verdict rates

| field | all 99 | 86 ok rows | 13 refused rows |
|---|---|---|---|
| statement | ok 75 · minor 10 · defect 12 · n/a 2 | ok 72 (84%) · minor 9 · defect 5 (5.8%) | ok 3 · minor 1 · defect 7 · n/a 2 |
| proof | ok 88 · minor 2 · defect 2 · n/a 7 | ok 83 (97%) · minor 2 · defect 1 | ok 5 · defect 1 · n/a 7 |
| references | ok 76 · minor 16 · n/a 7 | ok 72 (84%) · minor 14 · defect 0 | ok 4 · minor 2 · n/a 7 |
| row | ok 68 · minor 29 · defect 2 | ok 61 (71%) · minor 24 · defect 1 | ok 7 · minor 5 · defect 1 |

- 42 of the 86 `ok` rows (49%) are clean on all four fields.
- Refusals:
  - 6 correct: 11958, 27511, 86593, 224561, 228948, 253048.
  - 2 correct, but caused by the printer: 10360, 214213.
  - 1 documented limit: 235969.
  - 4 spurious and recoverable: 108636, 221272, 251758, 226372.
- Statement render levels among the 86 `ok` rows: L0 77, L1 4, L3 4, L6 1. This matches the database distribution (HB-02).

## 3. Findings, by severity

### Blocker — none
In the sample:
- no served row states the wrong mathematics;
- no reference span names the wrong constant;
- no constant is spelled without a span;
- no stored proof differs from its source beyond the documented rewrites.

Every class below either degrades readability or is something a view must handle. Each has a measured size.

### Major

**HB-01 · Served statements name auxiliaries of the target itself.**
- **Rate:** 1,327 of 185,361 served statements (0.72%) contain `._proof_N` or `._simp_N` (`scale_stmt_renders.py`).
- **Example, row 38686:**
  - The source statement contains `(by simp [← h, he])`.
  - It is served as `… = CategoryTheory.Limits.kernel.lift x₅ x₆ (CategoryTheory.Limits.lift_comp_kernelIsoOfEq_hom._proof_1 h₀ x₆ h₁)`, with a head span on the auxiliary.
  - The auxiliary is named after the target theorem itself.
  - It is not a row reference: premise rule v1 expands it, so its premises (Eq.symm, Eq.trans, congrArg, congrFun', eq_self, of_eq_true) appear as side-1 references with no span.
- **Why the row check passes:** `rowEnv` adds the declaration's own abstracted proofs (`Elab.lean:702-735`).
- **Correct refusals of the same construction:** when the auxiliary depends on a private `_simp_`/`_proof_`, the row is refused as `aux_proof_not_standalone`. Sample rows: 27511 and 86593 (the latter an explicit `as_aux_lemma`).

**HB-02 · High-rung renders are faithful but unreadable.**
- **Served statements by ladder rung:**

  | rung | count | share |
  |---|---|---|
  | L0 | 154,972 | 83.6% |
  | L1 | 15,907 | 8.6% |
  | L2 | 1,220 | 0.66% |
  | L3 | 10,788 | 5.8% |
  | L4 | 1,030 | 0.6% |
  | L5 | 443 | 0.2% |
  | L6 | 1,001 | 0.5% |

- **Other markers:** explicit universe annotations `.{…}` appear in 24,134 statements (13.0%); a machine binder `x_scmdb` in 3,984 (2.1%).
- **Mechanism:** the ladder is cumulative (`Render.lean:20-33`). L3's typed coercions come together with L2's universes, and a universe-annotated head prints with no notation.
- **L3 examples:**
  - 116147: `Eq.{max (u_2 + 1) (u_3 + 1)} (↑(HSub.hSub.{max u_2 u_3, max u_2 u_3, max u_2 u_3} x₃ x₄) : LinearMap.{u_1, u_1, u_2, u_3} (RingHom.id.{u_1} x₀) x₁ x₂) (HSub.hSub.{…} (↑x₃ : …) (↑x₄ : …))`. The source is `↑(D1 - D2) = (D1 - D2 : L →ₗ[R] M)`.
  - 172959: `LE.le.{0} (0 : ℝ) ((↑(…stieltjesFunction.{u_1} h₀ x₂) : ℝ → ℝ) x₃)` for `0 ≤ hf.stieltjesFunction a r`.
  - 90261: 688 characters, with `fun (x_scmdb3 : x₀) ↦ Membership.mem.{u_1, u_1} x₃ x_scmdb3` beside a canonical binder for the same `(· ∈ s)`.
  - 240723.
- **L1 (pp.analyze) noise:**
  - 178697 `HDiv.hDiv (α := ℚ) ↑x₀ ↑x₀`.
  - 119881 `Function.Surjective.{v + 1, v' + 1} (α := x₁) (β := x₂) ⇑x₃`.
  - 90837 `(L' := x₅) (β := x₄) (g := fun (x_scmdb1 : ℕ) ↦ x_scmdb1)`.
  - Refused 221272 `Eq (α := x₀ ⧸ HPow.hPow (α := Ideal x₀) …) …`.
- **Sample:** 4 of 86 `ok` statements are L3, all judged defect; 4 are L1 (3 minor).

**HB-03 · Whether scoped notation prints depends on the file's root-level `open`s, not on the declaration's context.**
- **Mechanism:**
  - `stmtEnv` is `Render.withoutLaterNotation` applied to `cmdState.env`, the module's end-of-file command state (`Elab.lean:1110-1127`).
  - By then every `namespace`/`section` has ended and its scoped activations have been popped.
  - So notation prints only if its namespace was `open`ed at file top level.
- **Contradiction:** `Render.lean:34` states "scoped notation never prints".
- **Measured on L0 served statements only** (so notation-off rungs are excluded):

  | notation | printed | spelled |
  |---|---|---|
  | `≫` | 2,730 | 2,673 |
  | `𝟙` | 609 | 758 |
  | `⥤` | 1,125 | 2,290 |
  | `⊗` | 101 | 267 |
  | `⊗ₘ` | 59 | 161 |
  | `𝓝` | 3,108 | 200 |

- **Sample, spelled:** 22463, 24665, 31958, and 27102 (a 1,083-character render of a ~200-character source statement). These files open CategoryTheory inside a namespace.
- **Sample, printed:** 37099, 37203, 38686, 41870, whose files `open CategoryTheory` before the first namespace.
- **Same mechanism, ENNReal:** `∞` prints in 104187 (top-level `open scoped ENNReal`) but becomes `⊤` in 73333 (only `namespace ENNReal`).
- **Effect:** the stored proof keeps the author's `≫`, so statement and proof use different surface syntax for one operation.

**HB-04 · Binder and big-operator notations carry no span.**
- **Measured over served statements** (`scale_spanless_tokens.py`):

  | token | spanless / total tokens | statements with ≥1 spanless token |
  |---|---|---|
  | ∑ | 3,895 / 4,009 | 2,807 |
  | ∏ | 2,549 / 2,896 | 1,750 |
  | ⨆ | 2,267 / 2,267 | 1,488 |
  | ⨅ | 1,451 / 1,451 | 971 |
  | ⋂ | 1,163 / 1,163 | 695 |
  | ⋃ | 2,149 / 2,149 | 1,479 |
  | ∃ | 9,395 / 11,153 | 8,375 |
  | ∉ | 1,612 / 1,612 | 1,480 |
  | ⊆ | 6,970 / 7,106 | 5,769 |
  | <*> | 74 / 74 | 47 |

- **Always spanned:** `∑'`, `∏'`, `⋃₀`, `⋂₀`, `∀ᶠ`.
- **Note on ⊆:** on sets it elaborates to `LE.le` with `Set.instLE`, so the row has an `LE.le` reference but no token for it.
- **Consequence:** the head constants (Finset.sum, Finset.prod, iSup, iInf, Set.iInter, Set.iUnion, Exists, Not, Membership.mem, LE.le, Seq.seq) are references with no span.
- **Contradiction:** FORMAT ("A notation's spans") says manifold notation is "the one met" spanless case.
- **Extreme case:** 87918 `⋂ x₆ ∈ Finset.biUnion x₃ x₄, x₅ x₆ = ⋂ x₇ ∈ x₃, ⋂ x₈ ∈ x₄ x₇, x₅ x₈`. Its main operator is invisible to span-based references; only DecidableEq, Finset, Set, Finset.biUnion and `=` are spanned.
- **Asymmetry:** the same `∏` in a proof gets a synthetic `Finset.prod` occurrence (125852).
- **Other sample rows:** 37203, 71452, 95276, 102321, 105687, 108956, 116523, 129622, 138970, 139901, 195317, 203517.

**HB-05 · `split_ifs … with NAME` locals are never canonicalised.**
- **Mechanism:** Lean records no binder (`local` record) for them, and the proof rename is driven by binder records (`Elab.lean:925-940`). Served `ok` proofs therefore keep non-canonical local names, against Article 4.
- **Rate:** 541 of the 644 `ok` proofs that contain `split_ifs … with` (0.29% of `ok` rows). Most common names: `h` 311, `hi` 22, `hn` 18.
- **Confirmed against module records** on two rows:
  - 166293: `split_ifs at h₂ with h` … `simp only [Ne.symm h, h₄, List.mem_cons]`.
  - 106: `split_ifs with h` … `aeSeq.fun_prop_of_mem_aeSeqSet h₀ h`; two `fvar` uses, no `local` record.
- **Why verify misses it:** `locals_are_canonical` reads only the `renamed` pairs and render locals (`reader/scmdb_reader.py:805`).

**HB-06 · Tactic macros attach synthetic references to whole tactics.**
- **Rate:** 27 occurrences in 11 of 86 `ok` rows (12.8%). All have original=False and span the whole tactic text, and none is a constant the text means.
- **Examples:**
  - `simp_rw` → `Lean.Meta.Simp.Config.failIfUnchanged` + `Bool.false` (59656, 116523, 140300, 214979; refused 27511).
  - `by_cases` → `dite` (129622, 139901, 178697).
  - `by cat_disch` (27102) → six references: `id`, `Option.some`, `Lean.Meta.TransparencyMode.default`, `Aesop.Options.introsTransparency?`, `Bool.true`, `Aesop.Options.terminal`.
  - `filter_upwards … with` (140300) → `Filter.mp_mem`, `Lean.Meta.DSimp.Config.zeta`, `Bool.false`, `Set.mem_ofPred_eq`.
  - `rw […]` → `Iff.rfl` (247141, 166293); `convert_to` → `id` (234781); `tauto` → `Classical.or_iff_not_imp_left` + `Iff.mpr` (166293).
  - Refused 224561: 30 references on the 20-character call `ghost_fun_tac 1, ![]`.
- **Documentation gap:** FORMAT documents only the configuration-field projection.
- **Consequence:** a view that turns every occurrence span into a reference token would overwrite tactic syntax. These must be filtered (original=False and the span equal to a tactic record).
- **Contrast:** the other 53 synthetic occurrences, on `⟨…⟩`, `∘ₗ`, `≃`, `⟶`, `x[i]`, `{x // p}`, are meaningful.

**HB-07 · Text references and kernel references differ in both directions.**
- **Text names constants outside the kernel references:** 34 of 525 proof constant occurrences (6.5%), in 15 of 86 `ok` rows (17.4%).
  - simp rfl-lemmas: 16080 `Set.domRestrict_apply` and `Subtype.edist_mk_mk`; 6971 `LinearMap.coe_comp`; 95276 `Function.comp_def`.
  - a simp erasure: 81871 `-val_fin_lt`.
  - configuration constants (HB-06).
  - a recursive self-call: 123102 `auxlocal` → the target theorem.
  - a statement span on an auxiliary (HB-01).
- **Most kernel premises never appear in the text:** only 274 of 833 (32.9%) are named there.
  - 119 (14.3%) are tactic internals (`Mathlib.Tactic.*`, `Mathlib.Meta.NormNum.*`, `Int.Internal.*`, `Lean.Grind.*`, `Nat.ToInt.*`).
  - In 3 rows they are the majority: 24665 has 29 of 36 `Mathlib.Tactic.Bicategory.*`; 59656 has 66 of 79 Ring/RingNF/NormNum; 81871 has 11 of 20 lia/grind.
- **Fields are not premises:** Prop-valued structure fields cited as lemmas are role `projection`, not `premise`.
  - 37099 has 0 premises although it cites `IsLimit.fac`.
  - 69498 cites `DFunLike.coe_injective`.
  - 24277 cites `Hom₂.conjugateEquiv_τl`.
- **Consequence:** a BASE drawn from kernel premises cannot be pointed at for these text references. The refs lane should size this at scale.

**HB-08 · A nullary `local notation3` is never written out.**
- **Mechanism:** the write-out (`Elab.lean:1235-1242`) uses only the notations collected at `Elab.lean:427`, which matches the core `Lean.Parser.Command.notation` with `local`. Mathlib's `notation3` is a different command kind.
- **Contradiction:** FORMAT says nullary local notations are written out.
- **Sample:** 3 of the 4 `uses_local_notation` refusals use only a nullary `notation3` over header parameters:
  - 108636 `local notation3 "𝒑" => (span {(p : ℤ)})`.
  - 221272 `local notation3 "𝔭" => span {(p : R)}`.
  - 251758 `local notation3 "i" => fun (w : V) => … • w`.
- **Database estimate** (`scale_uln_notation3.py`, textual): 84 of 232 `uses_local_notation` refusals use only a nullary `notation3`. Of the rest, 90 use argument-taking notations (the documented limit; sample 235969), 3 use only a nullary core `notation`, and 52 were not classified by the regex. Mathlib has 95 `local notation3` lines in 43 files.

### Minor

- **HB-09 · `#adaptation_note` loses its required comment.**
  - Comment blanking (Article 13) removes the doc comment that `#adaptation_note` syntactically requires.
  - All 67 rows whose proof contains it are refused `elab_error`, with "Adaptation notes must be followed by a /-- comment -/". That is 7% of the 960 `elab_error` refusals. Sample: 226372, whose real proof is `simp_all`.
  - Recoverable: drop the command, or keep its comment.
- **HB-10 · Anonymous binder split not kept.**
  - The render does not keep the source's binder split for an anonymous binder before the colon. Row 214213's source has `(_ : TwoUniqueProds G) : TwoUniqueProds H`; the render has `… : TwoUniqueProds x₀ → TwoUniqueProds x₁`.
  - The proof loses its local instance: "failed to synthesize TwoUniqueProds x₀".
  - Code: `Canon.lean:200-210`. FORMAT promises the source's binder split.
- **HB-11 · Root-scope print captured by the namespace.**
  - In the row check, which runs inside `namespace Algebra.TensorProduct`, `TensorProduct.comm` resolves to `Algebra.TensorProduct.comm`; the author wrote `_root_.` (10360).
  - The render read-back (`defeq_inst`) and the row check (`mismatch`) disagree. There are 4 `mismatch` checks database-wide.
- **HB-12 · Article 4's x/h split broken by name reuse.**
  - Renaming by written name takes Prop-ness from the first binding.
  - So in 125852, `hs` (first `∀ hs : Finset α`, then `intro s hs`, a proof) becomes `intro x₈ x₆ … subst x₆`.
  - 1 of 86 `ok` rows; every local record was checked (`canon_consistency.py`).
- **HB-13 · One-token closures and shims are frequent.**
  - Database: 25,256 of 185,361 `ok` proofs (13.6%) are one-token closures. The breakdown: `rfl` 19,340; `by simp` 1,600; `Iff.rfl` 1,424; `by grind` 695; `by ext; simp` 635; `by rfl` 355; `.rfl` 347; `by cat_disch` 247; `by aesop` 195.
  - By size, 15.9% of `ok` proofs are a single whitespace-separated token and 15.9% are two or three tokens.
  - Sample: 24 `ok` rows judged minor on `row` (closures, shims, and the `module`-tactic lemma 125628). 1 defect: 176415, a Qq metaprogramming lemma closed by `⟨⟩`.
- **HB-14 · Whitespace-only lines.** Blanked comments leave them in 1,836 `ok` proofs (1.0%), e.g. 18148's lines of 66 and 78 spaces. This is the documented Article 13 choice; a view should strip them.
- **HB-15 · `renamed` omits header-parameter renames.**
  - `renamed` lists only names bound inside the proof. In 48 of 86 `ok` rows the proof also renames header parameters with no pair recorded; e.g. 18148 renames R→x₀, b→x₃, s→h₀ with `renamed []`.
  - FORMAT describes the field as covering every local's written name.
- **HB-16 · Syntax positions and record quirks a view must handle.**
  - Case-alternative names are recorded as constructor references: 90837 `| falsum | equal | rel | imp | all`; 166293 `| none | some | nil | cons`. The constants are right but the positions are syntax labels.
  - A zero-width binder record for an anonymous `have :` (116523, 13–13).
  - One `ℤ`/`ℚ` token carrying two references (116523, 178697).
  - Equation-compiler proofs (123102) carry synthetic `fvar`/`local` records spanning the whole proof (0–285), and their stored text starts at `|`.
- **HB-17 · Cosmetic statement inconsistencies.**
  - Numbering gaps where a hidden binder consumed an index: 215627 `(x₂ : ↥(unitary x₁)) (x₄ : x₁)` skips x₃; refused 226372 groups `{x₃ x₅ : …}`.
  - The same notation printed differently across modules: `∉` in 129622 vs `¬x₃ ∈ x₂` in 193573; bounded `∀ x ∈ s,` kept in 108956 vs expanded in 195384.
  - Field notation off spells projection chains: 202167 `PartialEquiv.source (PartialHomeomorph.toPartialEquiv (OpenPartialHomeomorph.toPartialHomeomorph x₅))`.
- **HB-18 · Refusal tags don't always name the cause.**
  - 224561: a proof that is one call to a file-local tactic macro over a section variable is refused only as `elab_error` / `Unknown constant R✝`.
  - 228948, 253048: a statement whose *type* is a tactic block is refused as `no_split` (`afterColonForalls`, `Elab.lean:193`; 10 database-wide). These refusals are correct.
- **HB-19 · Dossier limitation, not a database defect.** `make_dossiers.py:37-39` shows only the first line of a multi-line `variable` command (4841, 92167).

### Good — verified independently

- **HB-20 · Proofs match their sources.** My own aligner reproduces all 92 stored proofs (86 `ok` + 6 refused) as their source value region with comments blanked and locals renamed, with 0 alignment problems. Every rename map is a function, injective, and onto canonical names.
- **HB-21 · Statements are faithful.** All 86 served statements are the same proposition as their source, read against the file context. Binder kinds and splits match. Section variables are included exactly when used, including:
  - `include`, and one correctly not applied after its section closed (116523);
  - `variable … in` and `variable (R) in`;
  - named instance binders;
  - continuation-line variables;
  - universe re-inference (`alpha_univ`).
- **HB-22 · References are right where they exist.**
  - Across 525 proof constant occurrences and all statement spans of the 86 `ok` rows, there are 0 wrong constants. There are also 0 constants spelled without a span, checked counting only original spans as coverage.
  - Right in every case: dot-notation fields; numeric projections (`.1`/`.2` → And.left, Iff.mp, …); exports and aliases (`mul_zero` → `MulZeroClass.mul_zero`, `mul_smul` → `SemigroupAction.mul_smul`); namespace and `open` resolution; private constants; simp erasures.
  - Named-argument labels are never spanned or renamed, even when they coincide with a renamed local (140619 `(ε := x₂)`). Simp-set names (`functor_norm`, `mfld_simps`) are unspanned.
- **HB-23 · Scoping is preserved.** Shadowing and re-binding survive exactly: 20070 (`hJ` bound three times), 108956, 177451 (re-binding header names), 195384. `this` is deliberately left as written.
- **HB-24 · Refusals protect the served set.** No refused row would have been faithful as stored, and the row check catches namespace capture, binder-split loss and dependence on auxiliaries. 7 of the 13 refusals are recoverable losses (HB-08, HB-09, HB-10, HB-11, 235969).
- **HB-25 · Most rows teach real proving.** 61 of 86 `ok` rows (71%) do.
  - Long proofs are carried intact with every reference right: 125852 (31 lines, 55 references), 139901, 166293, 108956, 6971.
  - In 227199 the text's 11 references are exactly the 11 kernel premises.

## 4. Defect classes in the sample, with row ids

- **Statement, defect:**
  - auxiliary in statement: 38686 (`ok`); 27511, 86593 (refused).
  - unreadable L3: 90261, 116147, 172959, 240723 (`ok`); 224561 (refused).
  - unreadable L1: 221272 (refused).
  - binder split: 214213.
  - namespace capture: 10360.
  - no text (too_long): 11958.
- **Statement, minor:**
  - lost scoped notation: 22463, 24665, 27102, 31958.
  - pp.analyze: 90837, 119881, 178697; refused 108636.
  - L6: 176415.
  - projection chain: 202167.
- **Proof:**
  - defect: 166293 (non-canonical `split_ifs` local); 226372 (`#adaptation_note`, refused).
  - minor: 18148 (whitespace lines); 125852 (x/h).
- **References, minor:**
  - tactic-macro references: 27102, 27511, 59656, 116523, 129622, 139901, 140300, 166293, 178697, 214979, 224561, 234781, 247141.
  - case labels: 90837, 166293.
  - auxiliary span: 38686.
  - equation-compiler records: 123102.
- **Row, minor:** 4841, 21412, 27102, 38686, 63395, 70775, 82403, 87918, 90261, 98491, 116147, 122767, 125628, 163158, 169734, 172959, 193573, 199550, 208165, 210220, 215627, 217274, 240723, 245691.
- **Row, defect:** 176415 (meta code); 224561 (refused).

## 5. What I could not check, and why

- **No Lean.** The brief does not authorise Lean, `lake`, the REPL or `scmdb rowcheck`. No row was re-elaborated, so the recoveries proposed for HB-08, HB-09 and HB-10 are untested.
- **Faithfulness is judged, not re-derived.** It rests on reading each row against its source and on the release's own row-check status; I did not rebuild kernel types from the DAG.
- **Premise correctness and BASE construction** belong to the refs lane. HB-07 reports only what the sample shows.
- **Some scale counts are textual.**
  - `split_ifs` is counted by regex, confirmed on 2 rows against module records.
  - The `notation3` estimate uses each local notation's leading token; 52 of 232 refusals went unclassified.
  - The scoped-notation counts cover six head constants only.
- **The refused sample is stratified by check,** so its refusal mix is not a database rate. Only the scale passes give rates.
- **Not graded per row:** the 69 of 86 `ok` statements that have non-instance references without a span (`stmt_hidden_refs.json`). Most are expected — coercions, numerals, the types of subterms — and only the notation-token cases are counted (HB-04).
