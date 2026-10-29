# V-hand: adversarial verification of lanes hand-a and hand-b

Release `database_id 258bae4d…` at `/data/scmd/scratch/v5d/ml-review/release/`. Host node1. Every Python run went through `systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 nice -n 15 ionice -c2 -n7`, one at a time. I used no Lean and no `row_text`/`render`/`constants` helpers: I streamed `text/rows.jsonl`, `text/renders.jsonl`, `rows.jsonl`, `constants.jsonl` and module records. The lanes' scripts (`hand-a/scale_localnot.py`, `hand-b/scripts/scale_uln_notation3.py`) were read only after I had my own numbers.

## Shared instruments, written for this verification

- `lexlean.py`: a Lean lexer with Lean's own `isIdFirst`/`isIdRest`/`isLetterLike`/`isSubScriptAlnum`. It blanks nested block, doc and line comments; strings and chars are kept.
- `cnames.py` → `cnames.tsv`: a const_id → name/kind/module/is_internal/role projection, from `names.jsonl` and `constants.jsonl`.
- `localdecls.py` → `localdecls.json`: every `local notation|notation3|infix*|prefix|postfix|macro|syntax|elab` declaration in the 8,310 sources (762 declarations in 385 modules). For each it records the atoms (string literals before the top-level `=>`), the arity, the scope depth, and whether every enclosing scope is still open at end of file. It also builds a table of 765 global (non-local) notation atoms, for longest-match.
- `proofcmp.py`: my own proof↔source comparator. The source span is the `decl` value region to the end of the command; comments are blanked by my lexer. Per line it strips leading blanks and compares identifier components and characters, collecting written→stored pairs. A pass requires the pairs to form a function, be injective, and have canonical targets (`xᵢ`/`hᵢ`/`_scmdb`). It also maps every original `occ` record into the stored proof.

## Verdicts

### HA-01: confirmed with correction (major stands)

Corrected figure: **949 ok rows (0.51% of 185,361) in 58 modules**, not 1,023 in 65.

- **Method** (`stmt_scan.py`):
  - In every served `stmt` render, I match the atoms of the module's local printing notations declared before the theorem (constants.jsonl `range`). Identifier atoms need Lean identifier boundaries, and every atom must survive longest-match against the global atom table.
  - A hit is **confirmed** when the smallest const-carrying span over the token resolves to the notation's right-hand-side head. Examples: `z`→`OfNat.ofNat` for `(2 : Fin 3)`, `‖x‖`→`Fintype.card`, `⟦x⟧`→`AList.toFinmap`, `σₙ`→`quasispectrum`.
  - Result: 990 raw-hit rows, of which 949 are confirmed. The 41 unconfirmed are all false positives: global `⟦⟧`, the global slash notation, and the `(α := …)` named-argument label.
- **Precision by hand** (`ha01_pick.json`):
  - I read 48 hits over 38 tokens and 37 modules against their source declarations.
  - All 44 that the final rule confirms are true file-local prints. Examples: `L x₁`/`R x₁` (Jordan); `x₂ z`; `MvPolynomial.X y`; `dim x₀`; `expR`; `h x₀` = strictWidthInfty; `d x₆ x₁` = dist; `x₂̂` = Completion; `e(x₂|x₀)`; `x₁⋆`.
  - The other 4 are false: 203663 `SL(2, ℤ)` is the scoped `SL(` token, which led me to add longest-match for identifiers; `(α :=` is a named-argument label; and two are global notations.
- **Against the lane's set** (`lanes/hand-a/scale_localnot.json`):
  - 87 rows are only in the lane's set, and all are global notations.
    - 60 are the inner-product `⟪x, y⟫_𝕜` with a subscript, which is global. Examples: 65051 `⟪x₂ x₃, x₄⟫_x₀`, 98306, 131560, 246179 (`_ℝ`). In those files the local `⟪x, y⟫` sits in closed sections.
    - 17 are Data.Quot's `⟦x⟧` = Quotient.mk, Lean's global notation (177631, 177640). The file's local Quot.mk `notation3` is in a closed scope.
    - 10 are the global `f ∣[k] γ` = SlashAction.map (141446). The local `privateSlash` notation is in a closed section.
  - 13 rows are only in mine: `γ` = Real.eulerMascheroniConstant in NumberTheory.Harmonic.ZetaAsymp (222348, 229790, 248654, …).
  - 1,023 − 87 + 13 = 949. The lane's precision is 91.5% and its recall 98.6%.
  - The lane's script matches any notation span whose text equals a local token, with no declared-before or global-token check. Its ">20 hits, all true" spot-check missed these classes.
- **The lane's examples hold**: 218892, 227663, 90392, 237 and 59884 are all confirmed.
- **Code attribution needs correcting.**
  - The statement env is `Render.withoutLaterNotation cmdState.env up`, built from the module's *end-of-file* state (Elab.lean:1110-1127).
  - `withoutLaterNotation` (Render.lean:651-666) only *erases* entries declared after the theorem and never erases `local` ones. A local notation exists in that env only if its scope is still open at end of file: Lean's `ScopedEnvExtension.popScope` drops a closed scope's state.
  - Measured: 1,358 of 1,359 confirmed hits come from end-of-file-visible declarations. The remaining one (226316) also matches an end-of-file-visible duplicate. Local notations in closed sections produce 0 confirmed prints.
  - So "the file's local ones included" holds only for top-level or end-of-file-open ones. This is the same mechanism as HB-03, and Render.lean:33-35 is contradicted.

### HB-01: confirmed with correction (major stands)

- **The count is exact.** 1,327 served statements (0.72%) contain `._proof_N`/`._simp_N` in their text.
- **By spans the class is larger** (`hb01_check.py`, using constants.jsonl `is_internal` on span const_ids): 1,366 rows (0.74%).
  - Add 25 rows that print a bare module-private `_proof_N`, e.g. 26477 `_proof_245`, from `_private.….0._proof_245`.
  - Add 14 rows that print a `….match_N`.
- **"Of the target itself" is only partly true** (`hb01_own.py`, with private mangling stripped).
  - 888 of the 1,327 contain the target's own auxiliary.
  - 439 contain only *another* declaration's auxiliary, via Lean's reuse of abstracted proofs. Examples:
    - 1414 `AddCircle.liftIoc_eq_lift_Icc` prints `AddCircle.liftIco_eq_lift_Icc._proof_1 h₁`;
    - 7017 prints `AdicCompletion._proof_2` and `Hausdorffification._proof_1`.
- **Never a reference.** 0 of 254,161 rows have any internal constant in `references`. Premise rule v1 expands them (FORMAT:117-121).
- **Never rendered.** None of the 1,251 distinct auxiliaries has a render (Elab.lean:1140 skips `isInternalDetail`). `references_rendered` covers references only (FORMAT:388), so `verify` cannot see this.
  - 1,237 are AUX_OF_PARENT exclusions; 13 are matchers; 1 is Init's `Fin.ofNat._proof_1`.
- **Row 38686, read by hand.** The head span names `lift_comp_kernelIsoOfEq_hom._proof_1`. Its expanded premises (Eq.symm, Eq.trans, congrArg, congrFun', eq_self, of_eq_true) are side **3**, not side 1 as the lane says.
- The "why the check passes" cite (rowEnv, Elab.lean:702-735) is right for the target's own auxiliaries. Another declaration's auxiliaries are simply already in the environment the check reads.

### HB-03: confirmed (severity debatable)

- **Code.**
  - Elab.lean:1111 sets `env := cmdState.env`, the final state (:1027).
  - :1124-1126 builds `stmtEnv` from it.
  - Lean v4.33.1 `ScopedEnvExtension.popScope` (lines 152-156) drops the scope state that `activateScoped` (217-230) filled.
- **Counts reproduced exactly from span kinds**:

  | notation | printed | spelled |
  |---|---|---|
  | `≫` | 2,730 | 2,673 |
  | `𝟙` | 609 | 758 |
  | `⥤` | 1,125 | 2,290 |
  | `⊗` | 101 | 267 |
  | `⊗ₘ` | 59 | 161 |
  | `𝓝` | 3,108 | 200 |

- **Scale test with my own scope tracker** (`hb03_check.py`). I tracked `≫`, `𝓝`, `ℝ≥0∞`, `ℝ≥0` and `π`.
  - In all 14,953 L0 (statement, notation) pairs, the notation prints if and only if its namespace is active at end of file. There are 0 exceptions.
  - All 2,673 statements that spell `≫` had CategoryTheory active *at the declaration itself*. So the declaration's own context does not decide.
- **By hand** (`hb03_hand.txt`):
  - Printed: 575, 606, 1631, 37099, 37203. Each file opens CategoryTheory in a scope still open at end of file. For 37099 that is under a never-closed `noncomputable section`, so "top level" should read "a scope open at end of file".
  - Spelled: 11916, 13956 (`open CategoryTheory` inside `namespace AlgebraicGeometry`), and 22463, 24665, 27102, 31958 (only `namespace CategoryTheory`).
  - The ENNReal example (`∞` in 104187, `⊤` in 73333) is confirmed.
- **Severity.** Statements stay faithful; the cost is surface-syntax inconsistency. 4,063 of the 14,953 pairs spell the head. hand-a rates the same mechanism minor (HA-07).

### HA-03 and HB-07: both confirmed (major)

- **My join** (`ha03_join.py`) uses the module `decl` record, then every `occ` with a const in [value start, command end), then rows.jsonl `references`. It uses no ProofAlignment and no dossier.
- **Both lanes' figures come out exactly**:
  - hand-a: 54 of 451, 22 original and 32 synthetic, in 17 of 93 rows;
  - hand-b: 34 of 525, 18 original and 16 synthetic, in 15 of 86 rows (11 rows with an original one).
- **Union**: 88 of 976 occurrences (9.0%) in **32 of 179 rows (17.9%, Wilson 13.0–24.1)**.
- **Original occurrences**: 40, in 18 rows (10.1%, CI 6.5–15.3):
  - 30 are lemma names in simp, simp_rw or simpa sets, in 15 rows (55025, 141807, 166293, 244220, 16080, 6971, …);
  - 4 are `rfl` match patterns (125118);
  - 3 are case labels (157624);
  - 2 are a config option (168346);
  - 1 is a recursive self-call (123102).
- **Synthetic occurrences**: 48, in 17 rows: the simp_rw config in 9 rows, cat_disch aesop options, `fun ()`→Unit/PUnit, `.eq_1` from `rw [def]`, `by_contra`, and the filter_upwards dsimp config.
- `unop_comp` is `:= rfl` (Opposites.lean:95-96), and 55025 is `simp only [unop_comp, Category.assoc]`. Whether the lemma is *needed* was not checked (no Lean).
- HB-07's "statement span on an auxiliary" item is a statement span, not a proof occurrence.

### `#adaptation_note`: reconciled exactly

HA-05 is confirmed. HB-09 is confirmed with correction. Script: `adapt.py`.

- 67 text rows store a proof containing `#adaptation_note`. All are refused `elab_error`, with raw `elab_error`, in 56 modules.
- I parsed the check records of all 8,310 module files, not a grep. 66 carry "Adaptation notes must be followed by a /-- comment -/", and those 66 rows are exactly hand-a's set. Their ids are in `adapt.json` `rows_B`.
- The 67th is **224551** (Mathlib.RingTheory.Unramified.LocalStructure, const 683165).
  - Its stored error is "unsolved goals …", truncated.
  - Judged from the error's goal context (`x₅✝`), the error sits in the `suffices … by` block, before the note.
  - It cannot be attributed to the note without Lean.
- So hand-a's 66 is "has the message" and hand-b's 67 is "contains the note". hand-b's "with 'Adaptation notes must…'" is true for 66 of its 67.
- Two ok rows have the note only inside `/- … -/` comments, correctly blanked. 4 more theorem declarations with the note are `not_written` twins.

### HB-08: confirmed with correction (severity should be minor)

- **Code.** Elab.lean:427 tests only ``Lean.Parser.Command.notation``. The write-out at Elab.lean:1235-1242 reads only `localNotations`, so Mathlib's `notation3` is never written out.
- **Count, by a method that shares nothing with the lane's regex** (`hb08_check.py`). For each of the 232 refusals I take Lean's own private-kind `macro` records in the value region (the builder's privMacros criterion), keep the outermost ones, and match each use's text to the file's declarations. Results:
  - **84 use only nullary `notation3`**, in 16 modules. This matches the lane exactly.
  - 143 use a notation with arguments.
  - 1 (210713, Topology.Gluing `𝖣`) uses only a nullary *core* notation and is refused anyway.
  - 4 use `local macro`/`syntax` forms my scanner does not parse.
- Sample rows 108636, 221272 and 251758 are confirmed.
- With comments stripped, `local notation3` occurs 91 times in 40 files. The lane's 95/43 counts commented-out lines.
- **Severity.** These are refusals: 84 recoverable rows, 0.03% of 254,161, and nothing wrong is served. Minor, not major.

### HA-G1 and HB-20: confirmed

- `proofcmp.py`: **189 of 189** stored proofs of the union pass. That is the 179 ok rows plus 10 refused rows with proofs, and it includes hand-a's 97 and hand-b's 92.
- All 947 original reference spans, mapped by my alignment, read the same text as the source. The rename never touched a constant occurrence.
- At scale (`scale_canon.py`), **185,173 of 185,361** ok proofs pass. The other 188 are rewrites my comparator does not model, each class inspected:
  - 162 write out a local notation;
  - 17 have notation-glued names (`⟫_A`, `[X]_n`, `∫⋯∫⁻_s`);
  - 9 have dotted or `ⱼ`-subscripted binders (`Real.smul_max`, `bI.num`, `hcⱼ`).

### HB-22 and HA-G4: confirmed

- **Proof spans** (`hb22_pick.txt`): I read all 409 "hard" original proof spans in 127 rows of the union:
  - 61 where the text is not a suffix of the name (`.1`/`.2` as And.left/right or Iff.mp/mpr, `ℝ ℕ ℤ ℚ π 𝓤`, `_`);
  - 7 leading dots;
  - 341 whose suffix is shared by at least 3 constants (`symm`, `trans`, `mk`, `map`, `comp_apply`, `mul_zero`→MulZeroClass, `div_zero`→EuclideanDomain, `mul_smul`→SemigroupAction).
- **Statement spans** (`stmt_spans.txt`): I read every distinct notation (token, constant) triple of the 179 statements: about 150 triples over 2,031 const spans.
- **Wrong constants found, all from HA-04** (`hb22_judged.json`): 157624's three labels, and 96194's `_`→Graph.mk (a refused row).
- **Right constants at syntax positions**: 90837 and 166293 (constructor labels), and 168346 (`contextual`).
- hand-b's own 86 rows contain no wrong constant.

### HA-04: confirmed with correction

In 157624, `| zero`, `| add` and `| smul` are recorded as `Submodule.zero`, `Submodule.add` and `Submodule.smul`. These are the **Zero, Add and SMul instances** of Submodule (`cnames.tsv` role instance). So they are wrong constants, not only wrong roles.

### Extra: HB-05 and HA-09 confirmed with correction (the class is wider; major)

- **Method** (`scale_canon.py`): I map Lean's own original `fvar` occ records into every ok proof using my comparator. I exclude `this`, names starting with `_`, and the bare `intro` keyword.
- **Result**: 938 ok rows (0.51%) still show an author's non-canonical local name in the stored proof.
  - About 470 of these rows come from `split_ifs … with`.
  - The rest come from:
    - `wlog`/`wlog!` (≈230): 19883 `wlog hc : … with H`, 237786, 243392;
    - `lift … with`;
    - `induction hs : e` (86054);
    - `generalize_proofs` (48721, 216859);
    - `peel`;
    - `injection(s) … with` (164989, 201152);
    - `rename'` (210838);
    - match patterns with a type ascription (74311 `| (r : ℝ≥0), (s : ℝ≥0) =>`).
- My regex recount of `split_ifs` gives 551 of 643 (the lane has 541 of 644).
- **Cause**: Elab.lean:925-940 renames only names that have a binder record with matching text. `locals_are_canonical` (reader:803-806) reads only `renamed` and render locals, so `verify` cannot see this.

### Extra: HB-02 and HB-04 confirmed (numbers exact)

- HB-02, ladder rungs: L0 154,972 · L1 15,907 · L2 1,220 · L3 10,788 · L4 1,030 · L5 443 · L6 1,001. Statements with `.{`: 24,134. With `x_scmdb`: 3,984.
- HB-04, spanless tokens: ∑ 3,895/4,009 · ∏ 2,549/2,896 · ⨆ 2,267/2,267 · ⨅ 1,451/1,451 · ⋂ 1,163/1,163 · ⋃ 2,149/2,149 · ∃ 9,395/11,153 · ∉ 1,612/1,612 · ⊆ 6,970/7,106.

## What I could not check

- **No Lean was run.** So I could not check:
  - whether simp rfl-lemmas such as `unop_comp` are needed;
  - the true first cause of 224551's refusal;
  - whether the HB-08 rows would pass if written out.
- **Unrenamed locals are counted by use, not by binding.** A name that is bound but never used is not counted, so 938 is a lower bound.
- **HA-01 recall is bounded by my scanner.** `local macro`/`syntax` notations are not parsed, and a notation whose delaborator tags no token is invisible to the span confirmation.

## Files

All in `/data/scmd/scratch/v5d/ml-review/verify/V-hand/`:
- verdicts and judgments: `verdicts.json`, `hb22_judged.json`;
- shared instruments: `lexlean.py`, `cnames.py`, `localdecls.py`, `proofcmp.py`;
- scale scans: `stmt_scan.py`, `hb03_check.py`, `scale_canon.py`, `hb02_04.py`, `splitifs.py`;
- per-claim checks: `ha01_pick.py`, `hb01_*.py`, `hb03_hand.py`, `ha03_join.py`, `adapt.py`, `adapt2.py`, `hb08_check.py`, `hb22_pick.py`, `stmt_spans.py`, `show_rows.py`;
- outputs: a `*.json`/`*.txt` beside each script.
