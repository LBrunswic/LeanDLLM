# Lane `before-after`: the same Mathlib theorems in corpus_v5c and v5d-ml

2026-10-03 · host node1 · read-only · lane directory `/data/scmd/scratch/v5d/ml-review/lanes/before-after/` (scripts in `scripts/`, outputs in `out/`).

**What is compared**
- **v5d-ml:** database `258bae4d0f4e1d05…` (corpus v5d-mathlibonly, format scmdb/4, Mathlib db584cd6, Lean v4.33.1), read from `ml-review/release/`.
- **corpus_v5c:** the training shard `/data/scmd/shards/corpus_v5c`, corpus_id `d8edcd7502f2560e…`, tokenizer ms16k. Its Mathlib source is the same pin, db584cd6 (`manifest.json`, `extra.sources`).

**Populations.** Every number names its corpus and one of these:
- **ALL:** the 193,195 matched pairs.
- **OK:** the 178,070 pairs whose v5d-ml text row is `ok`. These are the like-for-like rows, where both sides have statement and proof text.
- **TEXT:** OK plus the 1,403 v5d-ml rows whose status is `refused`.

**Evidence labels.** MEASURED means a script counted it. JUDGED means I read rows and decided.

## Verdict

On the theorems both corpora contain, v5d-ml repairs every row-level defect class the 2026-09-28 review measured in corpus_v5c, with one exception:
- **Repaired:**
  - comments;
  - pointers where no reference exists;
  - pointers on labels, and slots that exist only because of a label;
  - empty, typeless, binder-less, body-carrying and name-leaking slots;
  - open targets and proof text inside targets;
  - gold recognisable by its form.
- **Not repaired: concepts reach a view by signature, not structure.** Per row this got worse: distinct constants share identical slot text in 28.6% of OK rows, against 5.8% in corpus_v5c.

v5d-ml also gives up two things corpus_v5c had:
- **Coverage.** 13,722 Prop instances (7.1% of matched theorems) have no proof text.
- **View-ready rows.** A view would refuse a further 1,862 OK rows. Counted the way the view itself will count, 3,313 OK rows (1.86%) carry an unrenderable gold constant.

Its statements are faithful to Mathlib's theorems but read worse than the author's text.

## Findings, by severity

### Major

**BA-02 · Prop instances written with `instance` have no text in v5d-ml (MEASURED).**
- **Size.**
  - 13,722 of the 193,195 matched theorems (7.10%) are `not_written` in v5d-ml. They have a `sig` statement and no proof, so a view drops them. All 13,722 are corpus_v5c `instance` rows, and each has a proof there.
  - Across v5d-ml, 16,955 rows flagged `instance` are `not_written`: 13,681 matched and 3,274 unmatched. Only 112 instance rows are `ok`.
- **Cause.**
  - The row check runs only for commands whose kind ends in `theorem` or equals `lemma` (`lean/scmd-export/ScmdExport/Elab.lean:1121` and `:1199`).
  - `scmdb/stages/text.py:141-143` then labels any constant without a check `not_written`.
  - `text.py:19` and FORMAT.md describe that status as "an attribute's twin, with no source proof", which is wrong for these rows.
- **Refused rows.** Another 1,403 matched theorems (0.73%) are `refused`: elab_error 912, uses_local_notation 229, no_render 146, aux_proof_not_standalone 105, no_split 10, mismatch 1.
- **Net.** 178,070 of the 193,195 matched theorems (92.17%) are trainable text rows in v5d-ml.
- **Examples.** v5d rows 11562 (`IsIntegralHom.instMorphismRestrict`), 92642 (`FreeAbelianGroup.instFiniteInt`) and 236665, which are sample rows 8, 25 and 27.
- **Evidence.** `s01b_notwritten.py`, `s01c_coverage_detail.py` → `out/coverage_detail.json`.

**BA-08 · Concepts still reach a view by signature only, and distinct concepts collide more often per row (MEASURED, with JUDGED examples).**
- **What the view shows.** On OK rows, 950,644 depth-1 occurrences (55.5%) are concepts, meaning their role is class, inductive or definition. The view shows each as its signature text and nothing else (`scmd/data/view/build.py:168-193`, `source.py:285-294`). The release has no text form of a body or of a structure's fields; those exist only in the term DAG.
- **Collisions within a row.**
  - v5d-ml: 50,998 OK rows (28.6%) contain two distinct depth-1 constants with byte-identical slot text (74,499 pairs).
  - corpus_v5c: 10,385 rows (5.8%; 12,948 pairs).
  - Why v5d-ml has more: its statements are now closed, so section-variable classes join the BASE, and many share `(x₀ : Type u) : Type u` (`Mul`/`Add`, `CommRing`/`Ring`, `CommSemiring`/`Semiring`). Canonical binder names also remove the variable names that sometimes told v5c's source slots apart.
- **Collisions per constant.** The rates are similar: 3.5% of 151,688 distinct constants in v5d-ml against 4.7% of 124,385 in v5c. By occurrence they are 29.5% against 22.2%.
- **Example (sample row 3).** In v5d-ml, `IsUnit` and `Irreducible` both read `{x₀ : Type u_1} [Monoid x₀] (x₁ : x₀) : Prop`. corpus_v5c showed `Irreducible`'s fields, with their docstrings.
- **Not measured.** The view's default `depth2 = anonymous` replaces every constant inside a slot with one anonymous token, which can only add collisions.
- **Evidence.** `out/compare.json` (keys `v5d.OK.depth1`, `v5d_signature_shared_by_distinct_constants_OK`, `v5c.slot_text_shared_by_distinct_premises_OK`) and `out/judged30.json`.

**BA-09 · A view would refuse 3,313 OK rows (1.86%) because a gold constant has no accepted signature (MEASURED).**
- **Size.** 4,140 depth-1 occurrences have no accepted signature, so the view refuses the row as `gold_unrenderable` (`build.py:237-240`).
- **Cause (a): internal auxiliaries, 1,972 occurrences.**
  - 1,944 of them sit in statements, 1,162 at the first rung (L0).
  - Lean abstracts the author's in-type `by …` proofs and match lambdas into auxiliaries, the statement render names them, and they have no render record.
  - Example: v5d row 87494 prints `x₆ (↑x₁₂) (Finset.prod_apply_dite._proof_1 x₁₂)`. Sample row 29 prints `…coind_comp_friend_left.match_1` at rung L5.
  - Cross-check: those 1,944 are absent from the rows' kernel references, so the text layer and the kernel row disagree about what the statement references. This contradicts premise rule v1, under which an internal auxiliary is part of the proof, not a reference.
- **Cause (b): `inferInstance`, 1,421 occurrences.**
  - Its own signature `{x₀ : Sort u} [x₁ : x₀] : x₀` is refused at all seven rungs: "invalid binder annotation, type is not a class instance" (render record c=720343).
  - So every row whose proof writes `inferInstance` is unrenderable. corpus_v5c had declared it ambient.
- **Cause (c): text-only constants, 626 occurrences.** These are named in the proof text but not used by the kernel term: simprocs such as `↓reduceIte` and `Nat.reduceAdd`, and dropped simp lemmas such as `ite_true`. They have no render, because VALIDATE's `references_rendered` covers kernel references only. Example: in v5d row 123093 `reduceIte` is written but is not among the row's 64 kernel references.
- **Other refused renders:** 121 (mismatch 78, too_long 43).
- **Evidence.** `s09_extra.py` → `out/extra.json`; `s11_text_vs_kernel.py` → `out/text_vs_kernel.json`.

### Minor

**BA-10 · v5d-ml statements trade readability for fidelity (MEASURED, with JUDGED examples).**
- **Length.** v5d-ml statements are a median 1.61× the characters of corpus_v5c's source statement, which itself includes the keyword and the name: 197 characters against 115.
  - 61,612 OK rows (34.6%) are more than twice as long.
  - 9,414 (5.3%) are more than five times as long.
- **Ladder rungs.** 16.3% of OK statements are printed above the first rung (L0). 1,367 (0.77%) sit at L5 or L6, where notation is off or the print is fully explicit (`@` chains, universe arguments, `inst_scmdb0`).
  - At L6, depth-1 averages 32.1 constants against 9.1 at L0, because about 12.6 instance-plumbing constants per row become slots.
  - Sample row 9 (`analyticOrderAt_pow`) is a 57-line statement with 22 instance-chain slots.
- **Scoped notation.** Statements are printed in the root scope, so scoped notation becomes full names: `≫` turns into `CategoryTheory.CategoryStruct.comp`, and `⊗` into `CategoryTheory.MonoidalCategoryStruct.tensorObj` (sample rows 4 and 7). The proof keeps the author's notation.
- **Printer-added ascriptions.** These put 1,039 statement constants that the kernel statement never references into 978 OK rows. Row 9062 prints `(↑x₃ : AlgHom.{…} x₀ x₁ x₂)` for the author's `e.toAlgHom`.
- **Signatures.** Of 150,305 distinct depth-1 signatures:
  - 11.6% show explicit universe arguments;
  - 6.4% use named arguments;
  - 1.8% contain machine names (`_scmdb`);
  - 1.4% contain an explicit `@`.
- **Locals.** All locals are `x₀` / `h₀`.

**BA-13 · 54 corpus_v5c rows (53 names) are keyed by a name the kernel does not have (MEASURED).**
- These are anonymous instances whose kernel name carries a `_mathlib` disambiguator that v5c's records dropped: `instReflDvd` → `instReflDvd_mathlib`, `Prod.instReflLex_1` → `Prod.instReflLex_mathlib_1`.
- 4 more v5c rows are filed under another module: the two same-name declarations FORMAT.md documents, plus `instCommutativeMax` and `instAssociativeMax`, which the kernel files under Order.MinMax.
- **Evidence.** `s01d_v5c_only_names.py` → `out/v5c_only_names.json`.

### Good

**BA-01 · Coverage is a near-superset on the same pin (MEASURED).**
- 193,195 of corpus_v5c's 193,253 Mathlib rows (99.97%) have a v5d-ml row; neither side repeats a key.
- v5d-ml's 60,966 extra rows are:
  - 53,554 attribute twins with no source proof;
  - 5,918 rows in 131 modules missing from corpus_v5c's records, the review's 138 dropped modules;
  - 152 rows in 15 modules that have v5c records but no v5c row (61 of them in `Mathlib.CategoryTheory.Bicategory.Product`, which v5d-ml itself failed to elaborate);
  - 521 declarations v5c never extracted;
  - 821 declarations v5c extracted but refused at build.

**BA-03 · Comments are repaired (MEASURED).**
- **corpus_v5c (ALL):** 9,749 matched rows (5.05%) carry comment text. The count uses Article 13's `comment_spans` with the audit's decoding convention, plus the review's flags for slots whose comment marker the renderer consumed ("eaten markers"):

  | where | rows |
  |---|---|
  | target | 271 |
  | proof | 1,924 |
  | slots the lexer can see (6,874 occurrences) | 6,524 |
  | slots with an eaten marker (2,426 occurrences) | 2,284 |
  | targets with an eaten marker | 152 |

  On OK rows the count is 7,994 (4.49%).
- **v5d-ml:** 0 statements, 0 proofs and 0 of the 150,305 distinct signatures carry a comment. I used two independent lexers: the reader's `has_comment` and Article 13's `comment_spans`.
- **Source side.** Independently of Lean's own comment spans, the audit lexer finds 6,830 comments in the source regions behind 1,900 OK proofs, and none leaves a non-blank character in the stored proof.

**BA-04 · Pointers where no reference exists are repaired (MEASURED counts, JUDGED precision).**
- **corpus_v5c (OK):** 2,702 proof pointers have no `.ilean` reference behind them, in 1,497 rows. By the review's classes:

  | class | pointers / rows |
  |---|---|
  | pattern `rfl` | 2,200 / 1,240 |
  | notation tokens | 170 / 82 |
  | case alternatives | 68 / 47 |
  | locals | 58 |
  | keywords and tactic words | 25 |
  | correct constant `.ilean` did not record | 88 |
  | other | 93 |
- **v5d-ml:** every proof reference comes from Lean's info trees, or from Lean's own name resolver for identifiers no info node covers. Locals are bound variables renamed `x₀`/`h₀`, never constants.
- **The same classifier on v5d-ml.** Run on every v5d-ml reference that would become a pointer, it flags 36 pattern-`rfl`, 611 case-label, 396 notation-token and 1,920 tactic-word hits, among others. Every hit I read is a real reference (`out/handchecks.json`):
  - 36/36 pattern-`rfl` hits are term-mode `rfl`;
  - 30 of 30 case-label hits, plus 5 rows read whole, are match or equation-compiler constructor patterns;
  - the 15 read in each other class are field-notation pieces, `=ᶠ[atTop]` arguments and calc continuations.
- **Result.** No genuine pattern `rfl` is a reference in v5d-ml. corpus_v5c points 2,200 of them.

**BA-05 · Label pointers and label-only slots are repaired (MEASURED, JUDGED).**
- **corpus_v5c (OK):**
  - 1,817 reference-backed pointers sit on line-start field labels, in 1,236 rows; 30 of 30 sampled are genuine.
  - 1,903 target pointers sit on labels, in 1,314 rows.
  - 4,186 slots exist only because of a label, in 2,354 rows.
  - `@`-prefixed case alternatives are also pointed (`| @⟦cons⟧ … =>`); 5 of 10 sampled are genuine.
- **v5d-ml:** field labels are recorded with provenance `field` (8,319 occurrences). About 5,672 case alternatives are caught by the view's rule (an enclosing tactic record of kind `null`). Both become non-denoting labels, so they are never pointers or slots.
- The 40 v5d-ml references that the field-label test flags are all continuation lines of multi-line types (40/40 read).
- **Residual risk.** An occurrence record still carries no syntactic role (FORMAT.md documents this), so case-label correctness depends on that view heuristic.

**BA-06 · Slot fidelity is repaired, except concepts (BA-08) (MEASURED).**
- **corpus_v5c (OK):** of 908,183 gold slot occurrences:

  | defect | share |
  |---|---|
  | hypothesis-bank arrow form | 31.7% |
  | empty | 1.1% |
  | binders shown, no type (24.9% of rows) | 5.9% |
  | explicit binder omitted | 10.3% |
  | named binder omitted | 55.5% |
  | instance binder omitted | 41.4% |
  | body or proof text | 1.8% |
  | keyword and real name | 1.2% |
  | cut at the length limit | 0.12% |
- **v5d-ml:** every depth-1 slot text is Lean's own print of the constant's kernel type, read back by Lean, with only accepted statuses kept. Binders are complete, and no body, keyword, name or comment text can appear. 99.76% of depth-1 occurrences have an accepted signature.

**BA-07 · Statement fidelity is repaired (MEASURED, JUDGED).**
- **corpus_v5c (OK):**
  - 88.3% of targets omit a named binder, 19.0% an explicit binder and 69.1% an instance binder;
  - 4.9% carry proof text that the proof stream lacks;
  - 100% begin with the declaration's full name.
- **In the 30 sampled rows:**
  - 27 of 30 v5c targets are open terms;
  - row 23 lacks `hp hp1 hxy hx` and row 25 lacks `[Finite σ]`, so those targets are not the theorem;
  - rows 9 and 15 lose part of their proof into the target.
- **v5d-ml:** the statement is the kernel type, printed and row-checked. The row check certifies that the stored statement plus proof prove the original theorem. All 27 sampled `ok` statements are closed, and row 23 carries all four hypotheses.

**BA-11 · Gold can no longer be recognised by form (MEASURED).**
- **corpus_v5c:** the review's bank regex (`extras.py` HYP) fires on 31.2% of OK gold slots (283,414), against 0.437% of drawable distractors. The review measured P(gold | regex) = 0.965.
- **v5d-ml:** the regex fires on 51.7% of gold occurrences and on 65.5% of the distinct gold constants a view draws distractors from. Colon-first is 1.8% against 1.6%.
- The view renders gold and distractors from one cache, so the old asymmetry cannot recur.

**BA-12 · BASE size, and why it differs (MEASURED).**
- **Sizes (OK rows):**

  | | corpus_v5c gold | v5d-ml depth-1 | v5d-ml kernel references |
  |---|---|---|---|
  | mean | 5.10 | 9.61 | 44.5 |
  | median | 4 | 8 | 30 |
  | p90 | 10 | 17 | 93 |
  | max | 114 | 159 | 849 |
  | rows with none | 3,622 (2.0%) | 136 | 3 |
- **Overlap.**
  - 98.7% of corpus_v5c's gold occurrences (896,146 of 908,183) are in v5d-ml's depth-1 set.
  - The two sets are identical in 12,423 rows (7.0%), and v5d-ml's is larger in 163,626 (91.9%).
- **What v5d-ml adds: 815,901 occurrences (4.58 per row).**
  - 619,151 come from the now-closed statements:
    - classes: 298,672, mostly the section-variable instance binders v5c's open targets never named;
    - definitions: 149,629;
    - inductive types: 78,157;
    - projections: 72,346 (source field notation printed as applications);
    - instances: 13,781 (L6 statements);
    - auxiliaries with no render: 1,944.
  - 189,520 are proof field-notation pieces such as `h.symm` and `.mp`, which v5c's first-piece rule excluded. In 10,163 OK rows, v5c's proof uses only such constants outside BASE, and 1,979 of those rows have an empty BASE.
  - Leading dots add 5,145, other proof terms 1,921 (mostly `inferInstance`), and aliases 56.
- **What only v5c has: 12,037 occurrences.**
  - 3,442 are label-only slots.
  - 5,768 are constants in v5d-ml's kernel term but not written by name in its text. They come from type ascriptions the kernel print drops (`(map f S : Set B)`), constructors behind `⟨…⟩`/`{…}`, and coercions.
  - 2,827 are not in the kernel term at all, such as a `where mpr :=` label taken as `Iff.mpr`, or `simp +contextual` taken as `Lean.Meta.Simp.Config.contextual`.
- **Both corpora read gold off the text.** v5d-ml's gold therefore includes 22,796 proof-side occurrences (12,735 rows) that the elaborated term does not use, typically `simp` lemmas.

**BA-14 · Proofs are the author's text, whole (MEASURED, JUDGED).**
- `proof_records_of` aligned every TEXT row (179,473) with 0 errors.
- In all 27 sampled `ok` rows, the proof is the source proof with canonical local names, including the parts v5c moved into its target (sample rows 9 and 15).

## The 30 rows side by side (JUDGED)

**Method.** A seeded draw (20261003), uniform over the 193,195 matched pairs (`s02_sample30.py`). I read all 30 in `out/side_by_side.txt`. The model's view of v5c (decoded target, proof and gold slots) sits beside v5d-ml's statement, proof and depth-1 signatures, with the source declaration for reference.

**Tallies** (detail in `out/judged30.json`):

*corpus_v5c*
- 27/30 targets are open terms.
- Rows 23 and 25 lack hypotheses.
- Rows 9 and 15 put proof text into the target.
- Rows 2, 3, 7 and 12 carry comment text: eaten-marker prose, field docstrings, or `--` lines in the proof.
- Rows 2, 12, 13 and 29 have a slot that leaks the keyword and the real name.
- 11 rows have a slot carrying body or proof text, and 10 a slot with no type.
- Row 7 points a pattern `rfl`.

*v5d-ml*
- Rows 8, 25 and 27 are Prop instances with no proof.
- Rows 9 and 29 are printed at rung L5/L6, and row 29 would be refused by the view.
- Rows 1, 2, 3, 5, 6, 14, 20 and 30 have identical slot texts.

**Verdicts**
- **More faithful to Mathlib:** v5d-ml in 30/30.
- **More readable:**
  - v5c's target, or mixed, in 17: it keeps the author's names, notation, field notation and ascriptions;
  - similar in 8;
  - v5d-ml in 2: rows 13 and 23, where its typed binders and hypotheses make the statement legible;
  - not applicable in 3.

**What each loses**
- **corpus_v5c loses:** section binders and hypotheses; field-notation premises, which are spelled out rather than slotted; parts of proofs; and slot quality (bank arrows, bodies, comments, leaked names).
- **v5d-ml loses:** the author's surface (variable names, scoped notation, ascriptions); Prop-instance rows; and any presentation of concept structure. Distinct concepts collapse to identical signatures.

## Method and instruments

**Matching**
- Rows are matched on (module, user name).
- v5d-ml private names (`_private.<module>.<n>.<name>`) are stripped to the user name; corpus_v5c has none and no `«»`.
- Neither side has a repeated key. Built by `s01_match.py`, which writes `out/pairs.tsv`.

**corpus_v5c side: the 2026-09-28 review's own instruments, reused rather than rewritten**
- **Per-row join:** the record and deps for each row (`tmp/verify_pointers/rows/chunk_*.pkl`, the build's join, 0 mismatches).
- **Decoding and references:** `vplib` (`decode_marked`, `align`, `refs_of` on `atlas.sqlite`).
- **Classifiers:** `reclass2.classify` and `tgtlabels.where_field`, loaded verbatim from their source files by `scripts/reuse.py`. They reproduce `cls2` on 2,956 of 2,956 pointers.
- **Label tests:** the build's own `_is_alternative_label` and `_is_binding_before_assign`.
- **Comments:** Article 13's `comment_spans` (`verify_slots/audit_lexer.py`), applied with the decoding convention of `s10_claim1_rows.py`.
- **Per-premise flags (`verify_slots`):** `idx.npz`, `names.pkl`, `claim1_*.npy`, `claim3_flags.npz`, `claim4_flags.npz`, `render.npz` and `render_txt.pkl`.
- **Other outputs reused:**
  - `l2_label_only_v3.npy` (label-only slots);
  - `c4pass_rows.json` (proof text in targets);
  - `c3_only_rows.json` (proofs made only of field notation);
  - the HYP regex (`extras.py:17`);
  - the concept-census rule.
- **Script and outputs:** `s03_v5c_rows.py` → `out/v5c_rows.jsonl`.

**v5d-ml side**
- I never called the reader's whole-table helpers (`row_text`, `render`, `constants`, `names`).
- Everything was streamed, and proof references came from `proof_records_of` / `proof_alignment`, one module at a time.
- Each reference was classified by LeanDLLM's view classifier (`occurrence_kind`, `case_label_spans`, `span_kind`, `DbRow.depth1`, `signature`), loaded verbatim from `scmd/data/view/source.py`.
- Every reference the view would turn into a pointer was also run through the v5c review's classifier, for a like-for-like census.
- **Script and outputs:** `s04_v5d_rows.py` → `out/v5d_rows.jsonl`, `out/v5d_sigs.pkl`.

**Aggregation and extra measurements**
- `s05_compare.py` → `out/compare.json`.
- `s09_extra.py`, `s10_base_roles.py` and `s11_text_vs_kernel.py` → `out/extra.json`, `out/base_roles.json`, `out/text_vs_kernel.json`.
- **Hand checks:** `s07_print_samples.py`, `s08_show_v5d_rows.py` and `s08b_show_v5c_rows.py` → `out/handchecks.json`.

**Limits respected.** Every run used a 6 GB capped scope, one process at a time; peak resident memory was 3.5 GB. No Lean and no git.

## Could not check, and why

- **Whether texts still elaborate after a view rewrites them** (pointers substituted, slots renamed), on either side. This needs Lean or `scmdb rowcheck`, which this lane may not run.
- **The effect of `depth2 = anonymous` on slot collisions.** Measuring it needs signature spans per constant, which I did not keep.
- **Rows a view refuses for spelling a constant outside a reference (`spelled_outside_reference`), or for written-out notation.** Left to the view lane.
- **Distractors.** The view's universe was approximated by the distinct depth-1 constants of matched OK rows.
- **Concept structure in the DAG.** Whether a view could render structure fields or definition bodies from the term DAG (closure over types and constructors) was not attempted.
- **Hand-check sizes are small** (15 to 40 per class). The v5c `@`-case-alternative class (110 pointers) was sampled at only 10.
- **The FLT/P2M part of corpus_v5c** is out of scope: v5d-ml is Mathlib only.
