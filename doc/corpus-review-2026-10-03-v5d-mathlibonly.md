# What corpus_v5d-mathlibonly is — 199 rows read by hand, seven lanes, six verification passes

**2026-10-03 · LeanDLLM `corpus/v5d-view` at `37986a7` (`9616663` plus the view fix, §4.6) · host
node1 · database `v5d-mathlibonly`, `database_id 258bae4d0f4e1d05…` (scmdb/4) · built on
`ws-rtx5080-third` by scmd-bench `3fe533f` (`v5d/reader-refs`, unpushed) · dev view `f73df992…`
(ms16k, uncertified)**

**Evidence, committed 2026-10-03.**
- `doc/corpus-review-2026-10-03-v5d-mathlibonly/` mirrors the scratch root below: every brief,
  report, findings and verdicts file, every script, and every output under 200 KB (659 files).
- Its `README.md` says what is archived instead: the dossiers and outputs up to 20 MB, in
  `/data/scmd/archive/…tar` with its sha256.
- It also says what stays in scratch and is re-derivable (`BULK.tsv`).
- `SHA256SUMS` covers the committed and the archived files.

Analysis, not evidence. Nothing here moves a threshold, writes into `reports/` or fixes a defect, with
one disclosed exception: the view crashed on this database and was patched so that a view could be
reviewed at all (§4.6). The patch is committed as `37986a7`.
- Every figure was measured today by a pass named beside it. The passes are scratch analysis under
  `/data/scmd/scratch/v5d/ml-review/`: seven lanes (`lanes/<lane>/`) and six verifiers
  (`verify/<name>/`), each with its scripts, outputs, `findings.json` or `verdicts.json`, and a report.
  None is a gated measurement and none can satisfy a gate.
- `file:line` references are to scmd-bench `3fe533f` (`~/scmd-bench-v5d-reader`), except paths under
  `scmd/` and `tools/`, which are LeanDLLM `9616663` (`~/LeanDLLM-v5d-view`).
- Lean ran in one place: the gold oracle, which is scmd-bench's own `scmdb rowcheck`, on the remote.
  Every other pass read the release without Lean, under a 4–8 GB cap, beside the B-7 build.

**Which of the three this is.** A different corpus: the first review of a corpus_v5d database.
- corpus_v5d is the repair the 2026-09-29 plan designed after `doc/corpus-review-2026-09-28.md`
  found corpus_v5c failing all three of the maintainer's reasons. It is a tokenizer-agnostic scmd-bench
  database (amendment row 7, drafted) from which LeanDLLM builds training views.
- The full database (Mathlib plus FLT, `corpora/v5d.toml`, B-7) is still building on node1. Nothing
  here is of it. The Mathlib half was built on its own, as `v5d-mathlibonly` (call it **v5d-ml**), on
  an idle remote, so that it could be reviewed before B-7 finishes.
- v5d-ml pins Mathlib `db584cd6` at Lean v4.33.1, the same Mathlib as corpus_v5c. So the before-after
  lane could match the two theorem by theorem.

**Why now.** On 2026-09-28 the maintainer called corpus_v2 and corpus_v5b monumental failures, for
three reasons: docstrings in the dataset; the concept and theorem DAG cannot be extracted; concepts
given by name rather than by their internal structure. v5d-ml is the first artifact that could
show whether the redesign repairs them, and this is the last cheap moment to find out: before B-7
releases, before a tokenizer is fitted to it, and before any view is trained on.

**How it was done.**
- **Seven lanes**, each with a brief (`lanes/<lane>/BRIEF.md`) and the shared rules in `COMMON.md`:
  - **hand-a** and **hand-b**: 199 rows read in full, one dossier per row (`dossiers/`), seeded
    (20261003): 179 `ok` rows stratified by Mathlib area, 20 refused rows stratified by check;
  - **refs**: references at scale, over every `ok` row, with LeanDLLM's NC-11 instrument run over
    every row on the remote (`nc11/`);
  - **renders**: every statement and signature render;
  - **accounting**: coverage, statuses, refusals, the kernel layer and the validator;
  - **view**: a dev view built from the database, its audit, and the `[S43d]` gold oracle;
  - **before-after**: v5d-ml against corpus_v5c on the same theorems, with the 2026-09-28 review's own
    instruments.
- **Six verifiers**, one per lane (the two hand lanes share V-hand), each prompted to *refute* its lane's
  strongest claims, good ones included, by a path sharing as little as possible with the lane's.
  §5 says what they did to the claims. One claim was refuted, a good one (BA-11, gold no longer
  recognisable by form), and many numbers were corrected. Every figure in this document is the
  verified one.
- **The node1 copy of the release** was checked file by file against the manifest's sha256 (16,638
  of 16,638 files; `check_copy.json`).

---

## 1 · The verdict

**v5d-ml is faithful where it claims to be, and clean of every defect class corpus_v5c was condemned
for. It does not yet repair reason 3, and its statements are harder to read than the author's.**

1. **The text is the author's mathematics.**
   - **Proofs.** All 189 sampled stored proofs equal their source span after comment blanking and an
     injective rename. Three readers agree: hand-a, hand-b and V-hand, by independent comparators. At
     scale 185,173 of 185,361 `ok` proofs pass V-hand's comparator; the other 188 are documented
     rewrites it does not model.
   - **Statements.** 179 of 179 sampled statements state the source's proposition (hand lanes), and
     so do 39 of 40 and 15 of 15 drawn by the renders lane and V-renders. The exception is a class of
     about 100 statements that `defeq_inst` accepts although they state something else (§4.2, RND-03).
     On 2026-10-03 the maintainer replaced `defeq_inst` with term identity (§8, ruling on A-3).
   - **References.** No reference names a wrong constant in more than 1,350 spans read by hand, other
     than case labels (§4.3). All 5,318,384 statement head spans read their constant's name, and 0 of
     985,605 original proof occurrences fall outside the allowed shapes.
2. **Every corpus_v5c defect class is gone or nearly so** (§4.5).
   - Comments are 0 by two lexers, where corpus_v5c had them in 5.05% of the same theorems.
   - Label pointers, label-only slots, empty or binder-less slots and open targets are gone.
   - Pointers with no reference behind them fall from 2,702 to 30 (~99%).
   - The bank-form tell is gone. But gold still differs from distractors by role and length: a
     surface probe separates them at AUC 0.82, as on corpus_v5c (0.80). A view's distractor policy has
     to fix that; the database cannot.
3. **The kernel layer checks out, within a narrower scope than documented.** 749,141 of 749,141
   constants round-trip `Expr.equal`, and all 254,161 rows pass the sufficiency check. But that check
   axiomatises only premises in the theorem's own top-level proof term, so for 19.4% of rows the
   proof-side guarantee is untested (§4.1).
4. **Reason 3 is not repaired at the text layer** (§2.3). A concept reaches a view as its type
   signature only. In 28.1% of `ok` rows two of the row's slots read byte-identical text (`Group`,
   `CommGroup`, `Ring` and 149 more are all `(x₀ : Type u) : Type u`). The plan's remedy — `value`
   renders for definitions and a `structures.jsonl` table (plan B-2, B-5) — is not in the release, and
   nothing records a decision to defer it.
5. **One served statement in six is in a printer dialect no author writes** (§4.2). 17% of served
   statements are printed above the first rung of the render ladder, where named arguments, universe
   annotations on every constant and prefix `Eq.{…}` replace the author's notation (0 of 14,634
   statements at L2–L6 print infix `=`). On 2026-10-03 the maintainer dropped the ladder: the
   database keeps the L0 print only, with its verdict (§8, ruling on A-6).
6. **Standalone-ness and Article 1 have measured holes** (§4.2, §4.3):
   - 949 statements print file-local notation, and 1,366 print internal auxiliary names;
   - 150 statements, and the slot texts of 1,040 rows, spell a constant whose second printed copy has
     no span (REFS-01, recorded nowhere);
   - 550 statements carry a notation front with no span, against the 3 rows FORMAT documents. More
     widely, untagged notation (`∃ ⊆ ∑ ⨆ ⋃ …`) hides its constant in 13.1% of statements (REFS-02).
7. **Article 4 fails silently in 938 `ok` rows** (§4.3): author locals bound by `split_ifs … with`,
   `wlog`, `lift`, `generalize_proofs` and match patterns are never renamed, and neither validator can
   see it.
8. **Coverage loses 14,989 authored proofs, and at least 605 rows to the builder** (§4.1). Prop-valued
   `instance` commands, `where`/`let rec` auxiliaries and `mutual` theorems are filed `not_written`,
   the status FORMAT reserves for an attribute's twin. At least 605 of the 1,463 refusals (41%) are
   the builder's, not the theorem's.
9. **It is trainable, through a view that still has defects of its own** (§4.6).
   - A dev view emits 157,996 rows, reproducible byte for byte.
   - The `[S43d]` gold oracle passes 240 of 240 pinned Mathlib pairs and 851 of 851 dev-sample rows.
     Lean accepts each decoded row in its declaration's own scope, every reference token resolves,
     and nothing is denoted outside BASE.
   - The sample missed the view's decoder bug. Field pointers after a postfix token (`x₁⁻¹.val`)
     decode as `x₁⁻¹._root_.Units.val`, and Lean rejects all 102 such rows.
   - A classifier shared by the view and all three of its checks spells 433 real constants as text.
     In 22 rows that drops from BASE a constant the proof term uses.
   - The pre-registered surface probes read RED, by view design.

**What this means for B-7.** B-7 runs the same code (`3fe533f` after its armed resume), so its
database will carry every database-level finding here. Most of the fixes live in the `elab` stage's
code (statement renders, the row check, the rename), whose key changes with them. A fix therefore
means re-running elab: about 3.5 hours for v5d-ml on the remote, and about 30 hours for B-7 on node1.
§8 proposes the order.

---

## 2 · The maintainer's three reasons, measured on v5d-ml

### 2.1 · Docstrings: repaired

- **Measured.** 0 comments in any statement, proof or signature render.
  - Two lexers, independent of the builder, agree: the reader's `has_comment` and Article 13's
    `comment_spans` (before-after BA-03; V-hand's own lexer on 189 proofs).
  - On the same theorems, corpus_v5c `d8edcd75…` carries comment text in 9,749 of 193,195 matched
    rows (5.05%), 2,284 of them with the marker eaten by its renderer.
  - In the source regions behind 1,900 `ok` proofs the audit lexer finds 6,830 comments, and none
    leaves a non-blank character in the stored proof.
- **Code.** The elab pass blanks Lean's own comment spans, taken from `SourceInfo` and from the
  `docComment` and `moduleDoc` nodes (`Elab.lean:145-150`, `:662-672`). A statement is printed from the
  kernel type, which carries no comment.
- **Warrant.** Article 13 (amendment rows 5 and 6).
- **One cost the blanking imposes** (§4.1): `#adaptation_note` requires its `/-- … -/`. Blanking it
  makes 66 rows fail to elaborate, so they are refused (HA-05, confirmed by V-hand).
- **A residue of the documented choice** (minor): blanked comments leave whitespace-only lines in
  1,836 `ok` proofs (1.0%; HB-14). A view should strip them.

### 2.2 · The DAG: stored, and queryable without Lean

- **Measured.** `Database.closure([c], k=2)` over the stored graph agrees with the row's statement-side
  `references` on 20 of 20 seeded rows, and with an independent recomputation from a streamed
  projection on 20 of 20 (renders RND-16). It runs without Lean in about 0.02 ms per query, after a
  one-time 32 s load of the constant table (4.7 GB).
- **Each row also carries** its kernel references with role and side (8.35 M over the `ok` rows; mean
  45.1 per row), and every source occurrence with its position (14,368,003 `occ` records, equal to
  VALIDATE's `n_occ`).
- **Warrant.** Article 12(a)2–4.
- **What a view does with it** is the view's choice. The dev view presents depth 1 (§4.6).

### 2.3 · Concepts by structure: not repaired at the text layer

A slot shows a constant by its `sig` render: the constant's type, printed. That is the structure of
a *theorem*, but for a *concept* (a class, a structure, a definition) the type says almost nothing.
- **Collapse (MEASURED, renders RND-01, confirmed with correction by V-renders).**
  - 152 constants, 103 of them classes, share the text `(x₀ : Type u) : Type u`: Group, CommGroup,
    AddCommGroup, Ring, CommRing, Field, Monoid, AddMonoid, … With universe names normalised the group
    has 387 members (224 classes).
  - Function.Injective and Function.Surjective share one text. So do Antivary and Monovary, and Real.sin,
    Real.cos and 32 other functions `ℝ → ℝ`.
  - Per constant: 55.0% of classes, 42.9% of structures, 46.5% of inductives and 14.3% of definitions
    (by role) share their text with another constant.
- **Per row, on the slots a view actually builds** (V-renders): **28.1% of `ok` rows (52,041)** show
  two concept slots with identical text, and 46.4% if universe names are ignored. For definitions alone
  the rate is 3.8%.
  - The renders lane's 58.3% counted kernel references the text never spells. V-renders corrected it.
  - The before-after lane measured the same quantity at 28.6% on matched rows, against **5.8% in
    corpus_v5c**. V-ba showed this is BASE composition, not worse text. On the constants both
    corpora put in a row's BASE, v5d-ml's signatures collide in 10,076 rows and corpus_v5c's slots in
    10,215. The rise comes from the section-variable classes the closed statements now bring into
    BASE: 75% of colliding pairs are one signature, `(x₀ : Type u) : Type u`.
- **What would tell them apart.**
  - **Classes and structures: their constructors.** 97.5% of collapsed class or structure members
    have an accepted constructor signature that is unique in its group (`Group.mk` reads
    `{x₀ : Type u} [x₁ : DivInvMonoid x₀] (h₀ : ∀ (x₂ : x₀), x₂⁻¹ * x₂ = 1) : Group x₀`). The
    database's `type+ctor` closure reaches them, so a view can show them.
  - **Definitions: nothing.** No definition body is rendered. Only 438 of 49,122 definitions have an
    accepted equation-lemma render, and 5,347 of the 7,032 collapsed definitions have no equation
    lemma at all.
- **Code.** The release ships two render forms, `stmt` 186,823 and `sig` 171,247, and no `value`.
  - Its file table holds no `structures.jsonl` and no `aliases.jsonl` (V-renders, and the lead's own
    listing of `MANIFEST.files`).
  - Definition bodies exist only as kernel terms in the DAG (`constants.value`).
- **Warrant.**
  - Plan B-2 promised a `value` form ("transparent definitions; recursive definitions use `f.eq_def`")
    and structure field tables. B-5 promised `structures.jsonl` and `aliases.jsonl`. The plan's own
    defect table maps "concepts by name" to exactly these.
  - Article 12(a)1 requires a transparent definition's body, written under Articles 1 and 4.
  - **No commit, document or FORMAT section records a decision to defer them** (grep of scmd-bench
    `docs/`, `scmdb/` and `ScmdExport/`).
- **Verdict.** The database has the structure, as kernel terms. Its text layer does not show it, so
  no view can, without Lean. Reason 3 is repaired for theorems and for classes (via constructors) and
  not repaired for definitions. Repairing it is a builder task (§8, A-9), not a view task.

---

## 3 · What 199 rows read by hand show

hand-a read 100 rows (93 `ok`, 7 refused) and hand-b read 99 (86 `ok`, 13 refused), every row in
full, against the source file and its context. V-hand re-derived both lanes' central claims. The full
verdict tables are in `lanes/hand-{a,b}/report.md`.

| field (179 `ok` rows) | ok | minor | defect |
|---|---:|---:|---:|
| statement | 142 | 28 | 9 |
| proof | 174 | 4 | 1 |
| references | 148 | 29 | 2 |
| row (would it teach proving?) | 127 | 51 | 1 |

- **82 of 179 `ok` rows (46%) are clean on all four fields.** 13 carry a defect, listed below. The
  other 84 carry only minors, most often a thin row (51 row minors) or a synthetic or syntax-position
  reference (29 reference minors).
- **Statement defects are about readability or standalone-ness, never meaning.**
  - Unreadable L3/L4 renders: 95498, 133415, 242662, 90261, 116147, 172959, 240723.
  - A file-local notation: 218892.
  - The target's own auxiliary printed in the statement: 38686.
- **Reference defects.**
  - Case labels pointed at instance constants. 157624's `| zero | add | smul` reference Submodule's
    Zero, Add and SMul *instances* (V-hand's correction of HA-04).
  - A `simp +contextual` option pointed at `Lean.Meta.Simp.Config.contextual` (168346).
- **Proof defect.** An author local kept unrenamed after `split_ifs … with h` (166293).
- **The good, verified as hard as the bad.**
  - Section variables are bound exactly as Lean includes them: `include`, `omit … in`, `variable … in`,
    named instance binders, shadowed duplicates.
  - The source's binder split is kept: a `∀` after the colon stays there.
  - Named-argument labels keep the callee's parameter name.
  - Shadowing survives.
  - Every refusal read is for a real reason or a builder limit named in §4.1.
- **Thin rows are Mathlib's nature.** 13.6% of `ok` proofs are one-token closures (`rfl` 19,340; `by
  simp` 1,600; `Iff.rfl` 1,424), and a further ~16% are two or three tokens (HB-13). Rows like these
  teach little but are not builder defects.

---

## 4 · Findings by lane

Each finding gives the number, the corpus it is of, the code that causes it and the warrant it
breaks. Severities are the verifiers' where they corrected the lane's.

### 4.1 · Accounting: what is in, what is out, and why (lane `accounting`, verifier V-acc)

**Good.**
- **ACC-G1 · Coverage is an exact identity.** The 439,949 target theorems equal the 254,161 rows plus
  the 185,788 exclusions, with no overlap. Both exclusion reasons (AUX_OF_PARENT 174,984, GENERATED
  10,804) re-derive from the constants' own flags (V-acc, from `constants.jsonl` alone).
- **ACC-G2 · A crude source grep reconciles to the unit.** 186,848 `theorem`/`lemma` heads, with
  comments blanked by Lean's own spans, against 186,833 commands. The +15 is explained one by one.
- **ACC-G5 · Axioms.** Only `propext`, `Classical.choice` and `Quot.sound` occur. `native_decide` 0,
  `sorry` 0.
- **ACC-G6 · Duplicates are few and genuine.**
  - 245 kernel-α groups (395 excess rows), mostly deprecated aliases.
  - 89 text-identical `ok` groups (90 excess, 0.05%).
  - One is an upstream Mathlib defect: `Monotone.convex_lt` and `convex_gt` both state `{x | f x ≤ r}`
    (`Mathlib/Analysis/Convex/Basic.lean:378, 384` at `db584cd6`; V-acc checked the source).

**Major.**
- **ACC-01 · 14,989 authored proofs are filed `not_written`.** That is 22.3% of `not_written` and 5.9%
  of all rows. The count is V-acc's; the lane's 14,802 misfiled `@[to_additive]` instances both ways.
  - What they are: 14,970 Prop-valued `instance` commands, 9 `where` and 2 `let rec` auxiliaries, and
    8 theorems inside `mutual`.
  - Real proof text: about 13.5k of them. 659 are empty `where` and 771 are plumbing
    (`inferInstance`).
  - Code: only commands whose kind ends in `theorem` or equals `lemma` get a row check
    (`Elab.lean:1198-1199`). A `mutual` block's kind is `mutual` (`:213-217`). A row with no check
    becomes `not_written` (`scmdb/stages/text.py:141-143`).
  - Warrant: FORMAT.md:223 and `text.py:19` define `not_written` as "an attribute's twin, with no
    source proof". That is false for these rows.
  - Cost: the `ok` rows cover 91.8% of the 201,822 authored proofs. CategoryTheory loses 3,700.
- **ACC-02 · The sufficiency check axiomatises only premises in the theorem's own top-level proof
  term.**
  - Code: `v.replace` over the target's value only, and `n_axiomatised` counts what occurs there
    (`Verify.lean:200-206`). Premise rule v1 also counts premises reached through the theorem's own
    auxiliaries (`examples.py:221-236`).
  - The reconciliation is exact *per row*. V-acc compared its own DAG walk with the kernel's per-row
    `sufficiency.jsonl`, which sits in the remote build directory and is not released: 0 mismatches
    over 254,161 rows.
  - 321,068 of 1,865,303 premise references (17.2%) are never replaced. 309,191 of them sit behind
    proof auxiliaries, in 49,422 rows (19.4%). The other 11,877 are statement-only.
  - Warrant: FORMAT.md:133-135 and `roundtrip.py:8-11` state the stronger check. FORMAT.md:133's
    "every premise literally occurs in this proof term" is false for the 11,877.
  - Risk, bounded by V-acc's reduction argument: a false claim needs a large-eliminating Prop
    constructor reached only through an auxiliary. That is 1,358 rows (0.53%). Exactly one row reaches
    `Acc.intro` that way: `PSet.mem_wf_aux`, the single best re-check candidate.

**Minor.**
- **Refusals: at least 605 of 1,463 (41%) are the builder's**, not the theorem's (V-acc: 603–608 by
  its own detectors; the terms are disjoint):

  | cause | rows | code |
  |---|---:|---|
  | own `_auto_N` (81), private `_simp_N` (23), private `_proof_N` (2), realized `congr_simp` (1) not carried into the row's environment | 107 | `ownAuxProofs`, `Elab.lean:681-700` |
  | the canonical rename breaks the proof: named-argument labels, `case` tags, field projections named like a local | 91 | `proofRename`, `Elab.lean:905`, applied at :1257-1260 |
  | comment blanking empties `#adaptation_note`'s required doc comment | 66 | `Elab.lean:145-150, 662-672` |
  | namespace capture: printed in the root scope (`Render.lean:918-921`), checked in the declaration's namespace (`Elab.lean:762`), so `_root_.X` resolves to `<ns>.X` | 4 + 193 (heuristic) | |
  | the comparator refuses a `no_index` mdata node the text cannot carry | 41 (42) | `Render.lean:487, 492-501, 580-602` |
  | an anonymous `(_ : P)` binder printed after the colon | 101–106 (heuristic) | `Canon.lean:200-210` |

- **ACC-09 · Nullary local notation is written out from the file's FIRST definition of the token**
  (`Elab.lean:1241`). 12 files redefine a token. At most 14 refused rows are lost.
- **HB-08 · Nullary `local notation3` is never written out**, because `Elab.lean:427` matches only the
  core `notation` command. 84 of the 232 `uses_local_notation` refusals come from this (V-hand recounted
  them from Lean's macro records).
- **ACC-12 · `Mathlib.CategoryTheory.Bicategory.Product`, the one module that failed elaboration.**
  - It timed out at 629.4 s, not for memory (peak 1.4 GB): its `@[simps!]` lemmas cost about 78 s per
    rung from L2 to L5. There is no per-render time cap (`renderLadderTimed`, `Render.lean:958-988`).
    The render stage's flat 7,200 s batch timeout exists (V-acc's correction).
  - Cost: 61 `elab_failed` rows. The file writes no `theorem` or `lemma`, so no `ok` row is lost.
- **ACC-13 · The release's stage summaries are not bound to it.**
  - ROUNDTRIP, ELAB, RENDER and SOURCES.json carry no `database_id` and are outside the manifest's
    `files`. ROUNDTRIP.json is the only released evidence for the kernel claim.
  - The per-row `sufficiency.jsonl` is not released.
  - Process: the first `validate` of this same `database_id` failed 18 rows, and the reader was then
    extended (`3fe533f`). The release does not record that. V-acc read 5 of the 18; they are
    legitimate rewrites.
- **ACC-14 · Validator checks weaker than their names** (lane §5, confirmed in passing by V-hand,
  V-renders and V-refs):
  - `references_rendered` passes on a REFUSED render. 159 referenced constants have no faithful text,
    in 8,228 rows; 4,573 `ok` rows cite `inferInstance`, whose own signature never reads back (RND-05).
  - `locals_are_canonical` reads the rename's pairs, not the proof text (§4.3, REFS-03).
  - `text_status_accounted` checks that an `ok` row's render exists, not that it is faithful.
  - `every_target_theorem_accounted` compares per-module counts. The identity holds anyway (ACC-G1).
  - 127 refusals have an empty `err`, against FORMAT's "with its reason in `err`" (V-renders).

### 4.2 · Statements and signatures (lane `renders`, verifier V-renders; hand lanes, V-hand)

**Good.**
- **RND-12 · 99.84% of 358,070 renders are accepted**, and render accounting closes exactly:
  358,661 made, minus 587 reserved duplicates and 4 collision renders.
- **RND-13 · All 5,318,384 head spans read their constant's own name.** V-renders checked this with
  its own name construction, plus a boundary check: no span is a piece of a longer identifier.
- **RND-14 · Faithfulness by hand.** 39 of 40 uniformly drawn statements, and 15 of 15 of V-renders'
  own picks, state the source's proposition. That includes every section variable the theorem uses,
  declared binder kinds, and kept auto-parameters.
- **RND-15 · Clean texts.** No `⋯`, `✝` or `sorry` in any accepted render. Every local is `xᵢ`/`hᵢ`
  (85.4% of local spans) or `_scmdb` (14.6%).

**Major.**
- **RND-03 · `defeq_inst` accepts texts that state a different proposition** (V-renders: confirmed,
  and the lane's count is a lower bound).
  - **Subject loss, ≥75 renders and 65 `ok` rows.** `BooleanSubalgebra.coe_top` is stored as `{x₀ :
    Type u_2} [BooleanAlgebra.{u_2} x₀] : Eq.{u_2 + 1} (↑Top.top.{u_2} : Set.{u_2} x₀)
    Set.univ.{u_2}`. `BooleanSubalgebra` is in the kernel type and nowhere in the text, so the text
    can only mean `⊤ = univ` on sets. The same shape appears for Subgroup, Submonoid, Subring,
    Submodule, LieSubalgebra, Opens/Closeds/Compacts/Clopens, CompleteSublattice and others. V-renders
    re-checked 15 against the DAG: 15/15 lose their subject.
  - **Coercion target dropped, 23 more statements** (found by V-renders). For example
    `Finset.mem_coe`: with no expected type, Lean elaborates `↑` as the identity, so the text reads
    `x ∈ s ↔ x ∈ s`. These 23 are cited by 329 `ok` rows; `Finset.mem_coe` alone by 257.
  - **Code.** `defeqInst` runs at `.instances` transparency (`Render.lean:565-575`). `compareTypes`
    returns `defeq_inst` (580-602) and `acceptedStatus` counts it as faithful (938-950). The `firstDiff`
    that would show the difference is dropped for accepted statuses (1040).
  - **Warrant.** The 2026-09-30 ruling (`docs/v5d-probes.md:123`) counts `defeq_inst` as faithful on
    the premise that it is "the same statement through a different instance path". That premise fails
    for these ~100 statements. In samples it mostly holds: 50 of 50 seeded `defeq_inst` renders
    (renders lane) state the source's proposition. So do 99 of 100 drawn from the 1,891 whose text
    omits the head of a binder type or of the conclusion (V-renders).
  - **Severity.** Small by volume (~0.05% of served statements), but it silently breaks the
    faithfulness guarantee in heavily cited coercion lemmas, and nothing checks for it.
  - **Ruled, 2026-10-03.** The maintainer replaced `defeq_inst` with term identity. The kernel term
    is the statement of record and the print an extra column (§8, ruling on A-3). Lean has since
    read both examples back (`q1-lean/`).
- **RND-02 / HB-02 / HA-02 · One served statement in six is printed above the first rung.**
  - **Distribution** of served statements by rung: L0 83.6%, L1 8.6%, L2 0.7%, L3 5.8%, L4 0.6%, L5
    0.2%, L6 0.5%.
  - **Noise.** 17.0–18.0% carry printer noise, by V-renders' narrow and broad definitions: universes
    13.0%, named arguments 8.7%, `_scmdb` binders 2.4%, `@` 1.5%.
  - **Mechanism.** The ladder is cumulative (`Render.lean:79-120`). L1 turns on `pp.analyze`; from L2
    every constant carries universes; L3–L5 inherit both. With universes on, notation for
    universe-polymorphic heads is off. So **0 of 14,634 statements at L2–L6 print infix `=`**, against
    66,325 at L0, and `∈` becomes `Membership.mem.{u,u} s x`, reversed.
  - **Example** (L3): `zero_lt_four`, source `(0 : α) < 4`, reads `… [NeZero.{u_1} (1 : x₀)] … :
    LT.lt.{u_1} (0 : x₀) (4 : x₀)`. One untyped numeral sent the whole statement through universes.
  - **Length.** The median conclusion is 1.6× the source's at L0, 3.7× at L3 and 6.2× at L4.
  - **Severity.** Faithful, but a dialect no author writes and nobody will write at test time. It is a
    design question, which rung set to use, for the maintainer (§8, A-6).
  - **Ruled, 2026-10-03.** The database keeps only the L0 print, with its read-back verdict and
    spans. A view unfolds the ancestor DAG of a node whose L0 print does not read back (§8, ruling
    on A-6).
- **HA-01 · Statements print file-local notation; 949 `ok` rows are not standalone.**
  - The count is V-hand's: the lane's 1,023 included 87 global notations sharing a token, and missed
    13 rows.
  - Example, 218892: `(h₂ : x₂ z ≠ 0)`, where `z` is the file's `local notation3 "z" => (2 : Fin 3)`.
  - Harmful collisions: `‖α‖` is `Fintype.card` in 90392, colliding with the norm, and `⟦·⟧` is
    `AList.toFinmap` in 237.
  - **Mechanism** (V-hand). The statement environment is the module's END-OF-FILE state with later
    declarations erased (`Elab.lean:1110-1127`; `Render.lean:651-666` erases only later entries, never
    `local` ones). So a local notation prints exactly when its scope is still open at end of file:
    1,358 of 1,359 confirmed hits.
  - **Warrant.** `Render.lean:33-35` claims a rendered statement "means the same thing wherever it is
    read". The row check passes these rows only because it reads them back in the file's own scope.
- **HB-01 / RND-04 · 1,366 `ok` statements print internal auxiliary names.**
  - 888 print the target's own auxiliary, 439 another declaration's, plus 25 bare private `_proof_N`
    and 14 `match_N`. Example, 38686: `… (CategoryTheory.Limits.lift_comp_kernelIsoOfEq_hom._proof_1
    h₀ x₆ h₁)`.
  - The cause is `pp.proofs true` (`Render.lean:84`) printing abstracted proofs.
  - None is ever a row reference (0 of 254,161 rows) and none has a render (0 of 1,251). So the view
    refuses these rows as `gold_unrenderable`.
  - V-renders rates this minor: ≤1.4% of rows, and mechanically detectable.
- **Further:** 1,110 `ok` rows have a statement span to a non-internal constant outside the row's
  references, from type ascriptions the printer inserts (`(↑x₂ : Set x₁)`).

**Minor.**
- **HB-03 / RND-08 · Scoped notation prints iff its namespace is open at end of file**, by the same
  mechanism as HA-01.
  - 0 exceptions in 14,953 L0 statement-notation pairs (V-hand).
  - `≫` is printed 2,730 times and spelled `CategoryTheory.CategoryStruct.comp` 2,673 times, while the
    stored proof keeps the author's `≫`. Faithful, but inconsistent surface syntax.
- **HB-04 / RND-09 · Binder and big-operator notations carry no span.**
  - Spanless share of uses: `⨆ ⨅ ⋂ ⋃ ∉` 100%, `∑` 97%, `⊆` 98%, `∃` 84%.
  - Their head constants are references with no span.
  - FORMAT.md:365-370 says manifold notation is the one such case met.
- **RND-05 · 5,217 `ok` rows cite a constant whose render was refused.** 4,573 of them cite
  `inferInstance`: its signature `{x₀ : Sort u} [x₁ : x₀] : x₀` fails the read-back with "invalid
  binder annotation" (`Render.lean:155-157`). At view level this is 3,495 rows.
- **RND-07 · Machine binder names.** `x_scmdbₖ`/`inst_scmdbₖ` appear in 4.0% of renders and 2.4% of
  served statements. `Canon.lean:137-139` says levels 0–4 never print them, but 56% of L4 renders do.
- **RND-10 / HA-13 · Stale documentation of the ladder.** `Render.lean:28-32` and :954 describe L0–L3,
  while the code has seven rungs.

### 4.3 · References at scale (lane `refs`, verifier V-refs; hand lanes, V-hand)

V-refs re-derived every claim below by methods that do not use the lane's path: a per-constant
count, a name-free coverage scan, and a source-coordinate module pass that never calls the reader's
proof alignment. Nothing was refuted.

**Good.**
- **REFS-05 · NC-11 reproduces from independent inputs.** The lane's own path rebuilt 2,777 rows
  (all 787 hit rows plus 2,000 seeded) and got the lead's 1,510 hits exactly. The compliance suite
  (`tests/compliance/test_database.py`) runs on a 150-row database bundle: 6 passed, 1 strict xfail
  (row 243957, the recorded GAP-M2-037 `mfderiv[` class).
- **REFS-08 · Every original proof occurrence has an allowed shape.** None of 985,605 falls outside:
  exact name 381,562, dotted suffix 313,544, field piece 226,034, numeric field piece 39,352,
  notation token 16,997, leading dot 6,902, `_root_.` 1,145, alias 69 (all 69 read).
- **REFS-11 · corpus_v5c's pointer defects are gone.** Over every `ok` proof:
  - 0 `rcases`/`obtain`/`rintro` pattern `rfl` references (11,008 pattern `rfl` tokens carry no span);
  - 0 constants at an original local's span;
  - all 8,741 structure-instance field labels have provenance `field`;
  - all 5,811 true case-alternative names become non-denoting `label` in the view.

  V-refs' correction: another 116 "case labels" (44 rows, 33 emitted by the dev view) are
  constructors in tactic-`match` patterns (`| Int.ofNat _ =>`, `| some ⟨u, hu⟩ =>`). They are real
  references, but Lean wraps them in the same `null` record as `induction` alternatives, so the view
  writes the constant's name as text, and NC-11 cannot see it because a span exists.

**Major.**
- **REFS-01 · A position Lean prints twice gets a span on one copy only. Recorded nowhere.**
  - Lean's arrow fold prints `A → A → B` from one reused syntax piece (`Delaborator/Builtins.lean`
    1071-1072; also the regroup at 1033-1035, and double ascriptions). scmd-export keeps one span per
    position (`Render.lean:840-858`), so copies 2…k spell their constant with no reference.
  - Size: 195 occurrences in 150 `ok` statements, and 1,482 in 436 other signature renders.
  - **1,040 `ok` rows have a gold slot whose text has such a constant**, e.g. `List.Perm`'s signature
    `List x₀ → List x₀ → Prop`. The dev view emits 846 of them.
  - V-refs proved the mechanism positionally. In row 104756 the printed copy carries the INNER
    binder's domain position, and the outer binder's position is never printed.
  - Nothing recorded it before this review: FORMAT.md, `reports/gaps/*.json` and NC-11's
    `UNRECORDED_SHAPES` were all checked.
  - No check reads slot texts for this: the view's spelled-constant refusal reads only the statement
    and the proof (`scmd/data/view/build.py:155-166`).
- **REFS-02 · Untagged notation hides its constant far more widely than FORMAT says.**
  - **Notation fronts with no span: 550 `ok` statements (0.30%).** FORMAT.md:368-370 says the case is
    "met" in "3 rows of the compliance subset's 8,355".
    - Manifold fronts: `MDiffAt[` 243, `mfderiv%` 133, `MDiff[` 115, `mfderiv[` 113, `T%` 88, …
    - Topology fronts, which FORMAT never mentions: Mathlib's untagged `app_delab`s `IsOpen[`,
      `Continuous[`, `IsClosed[`, `closure[` (`Topology/Defs/Basic.lean:212-224`).
  - **NC-11 sees fronts in 293 of those rows** (V-refs). 251 pass the view's check with the constant
    hidden, and the dev view emits 26 of them.
  - **The instrument mishandles the class.** It files the `%` forms as unrecorded
    (`scmd/data/compliance.py:507-508`), and names `mfderiv` where the hidden constant is
    `mfderivWithin` (`Geometry/Manifold/Notation.lean:923-929`).
  - **The wider class** (V-refs). Characters outside every head or notation span hide their constant in
    **24,306 `ok` statements (13.1%)**, from `∃ ⊆ ∑ ∏ ⊔ ⨆ ∉ ⋃ ⊓ ⨅ ⋂`. Counting the coercion arrows
    `↑ ⇑ ↥`, it is **59,648 (32.2%)**. The builder's own probe measured this class
    (`docs/v5d-probes.md:114-119`).
  - **Severity.** For a view this is minor: a notation reference is non-denoting text either way. For
    the database it is an Article 1 gap, and FORMAT's scope statement is wrong.
- **REFS-03 / HB-05 · Article 4 fails silently in 938 `ok` rows.**
  - 2,354 occurrences of 287 author names.
  - Three independent methods (refs, V-hand, V-refs) find the identical row set.
  - The dev view emits 689 of these rows.
  - Sources: `split_ifs … with h` (~470 rows), `wlog` (~230), `lift … with`, `induction h : e`,
    `generalize_proofs`, `peel`, `injection … with`, `rename'`, `introv`, and ascribed match patterns.
  - Cause: `proofRename` renames a written name only if a non-hygienic binder record carries that
    exact text (`Elab.lean:923-941`).
  - Neither the reader's `locals_are_canonical` (`reader/scmdb_reader.py:803-806`) nor LeanDLLM's
    `test_database_locals_are_canonical` can see it: both read only the `renamed` pairs and render
    locals.
  - Warrant: Article 4(a). The proof is half-renamed, which is what `Canon.lean:24-25` says the rename
    refuses to produce.
- **HA-03 / HB-07 / REFS-10 · The text's references and the kernel's disagree, in both directions.**
  - **Text, not kernel.** 27,231 text-denoted constants in 15,614 `ok` rows (8.4%) are not kernel
    `references`. Mostly simp lemmas that act by definitional unfolding or are unused:
    `Function.comp_apply` 747, `Set.mem_ofPred_eq` 573, `smul_eq_mul` 535, `ne_eq` 523.
    - Example, 55025: `simp only [unop_comp, Category.assoc]`, where `unop_comp := rfl` leaves no
      kernel trace.
    - So a BASE built from kernel `references` cannot express the gold proof.
  - **Kernel, not text.** 78.9% of kernel references are never written: instances, plumbing such as
    `Eq.mpr`, `congrArg` and `of_eq_true`, and tactic certificates. One `linarith` contributes 37
    `Mathlib.Tactic.Ring.*`/`NormNum.*` lemmas.
  - **Consequence.** The view builds BASE from the text (depth 1), which is the right choice.
    - The kernel sufficiency check (§4.1) is about the kernel set, not the text one.
    - The oracle's third condition, nothing denoted outside BASE, is what checks the text set. It
      passes on all 1,091 checks of 1,089 distinct rows (§4.6).
    - But that condition shares the view's classifier (FR-10). VIEW-19 finds 22 emitted rows where a
      constant the proof term uses is written as text and left out of BASE.

**Minor.**
- **HA-04 · Case labels and configuration options are recorded as constant references** (documented,
  FORMAT.md:310-325).
  - 157624's `| zero | add | smul` point at Submodule's Zero/Add/SMul **instances**: wrong constants.
  - The view classifies case labels as `label` from Lean's `null`-kind tactic records. An occurrence
    still carries no syntactic role field.
- **HB-06 · Tactic macros attach synthetic references to whole tactics.** In 12.8% of sampled `ok`
  rows: `simp_rw` → `failIfUnchanged`/`Bool.false`, `by_cases` → `dite`, `cat_disch` → six Aesop
  options. A view must drop non-original occurrences that span a whole tactic.
- **REFS-04 · The syntax pass records 21 non-references as constants.** These are `open X in`
  namespaces, Aesop rule-set names, a universe in `.{w}`, and `intro rfl` binders
  (`Elab.lean:404-415`; `Render.lean:279-284` lacks those parents).
- **REFS-06 / REFS-07 · NC-11's precision and recall.**
  - 703 of its 1,164 unrecorded hits are false positives: universe names resolved through the
    namespace, `Type`, case tags, `iterate`.
  - The view therefore drops 129 `ok` rows for nothing, 100 of them universe-only. Six more of the
    lane's 135 are refused for author-named locals, which is REFS-03's real defect (V-refs).
  - It also misses 10 hits by reading an ascription as a binder group.
  - Its result depends on the bundle's other rows (a whole-atom name slice).
- **HA-08 / HB-15 · `renamed` omits header-parameter renames** in ~50% of rows, against FORMAT's
  "every local's written name".

### 4.4 · The refusals, and what they cost

Folded into §4.1: refusals, coverage and the sufficiency scope. In short, by Mathlib area:
- CategoryTheory loses 24.1% of its authored proofs (refused, elab_failed or authored `not_written`),
  AlgebraicGeometry 24.3%, Condensed 51.6%;
- against Algebra 8.9% and Topology 9.5%.

In CategoryTheory the loss is mostly Prop instances: 3,700 of its 3,972 (V-acc).

### 4.5 · v5d-ml against corpus_v5c, theorem by theorem (lane `before-after`, verifier V-ba)

**The match.** Rows are matched by (module, user name), and neither side repeats a key.
- 193,195 of corpus_v5c's 193,253 Mathlib rows (99.97%) have a v5d-ml partner.
- 54 of the unmatched 58 are anonymous instances whose kernel name carries a `_mathlib`
  disambiguator that corpus_v5c's records dropped (BA-13).
- v5d-ml's 60,966 extra rows are mostly attribute twins (53,554), plus 5,918 rows in the 131 modules
  corpus_v5c's records lacked.
- Of the matched pairs, 178,070 are `ok` in v5d-ml, the like-for-like population.

**Repaired** (each measured on both corpora with the 2026-09-28 review's own instruments, V-ba
re-deriving the v5d-ml side):

| defect class | corpus_v5c `d8edcd75…` | v5d-ml `258bae4d…` |
|---|---|---|
| comment text anywhere in the row | 9,749 rows (5.05%) | 0 (two lexers) |
| pointers with no reference behind them | 2,702 in 1,497 rows (2,200 pattern `rfl`) | **30 in 26 rows** (V-ba; ~99% repaired, see below) |
| label pointers / label-only slots | 1,817 + 1,903 / 4,186 | 0 / 0 (field labels are provenance `field`) |
| slots: bank arrow form, typeless, named binder omitted | 31.7% / 5.9% / 55.5% of gold slots | 0: every slot is Lean's print of the kernel type, read back |
| targets omitting a named binder | 88.3% | 0: the statement is the kernel type, row-checked |
| gold recognisable by the bank-form regex | P(gold \| match) 0.965 | regex AUC 0.43: no longer a tell (V-ba) |

**V-ba's corrections.**
- **The 30 surviving pointers (BA-04).**
  - 12 are induction or `cases` alternatives written without `=>`. The view's rule needs the arrow
    (`scmd/data/view/source.py:160-166`), so `cases q with | div n d hd` points at the unrelated
    `Rat.div` (row 16657).
  - 9 are pattern `rfl`s under `intro`, `filter_upwards … with` and `contrapose … with`.
  - 9 are namespace names in `open … in`, resolved to same-named constants.
  - The last two classes are REFS-04's: `Render.lean:279-284` omits those syntax parents.
  - After decoding, the first and last classes cannot elaborate.
- **The gold tell moved; it did not vanish (BA-11, refuted).**
  - Slot length alone separates gold from uniform distractors: AUC 0.77 (gold median 76 characters
    against 180).
  - A 14-feature probe reaches 0.82, and 0.86 against same-module distractors. The same probe on
    corpus_v5c gives 0.80.
  - The cause is role: gold slots are 21.7% classes and 27.2% definitions, which have short
    type-former signatures, while the uniform universe is 77.2% theorems.
  - The database cannot fix this. A view's distractors must be matched on role or length (§4.6).
- **Collisions per row (BA-08).**
  - The rise from 5.8% to 28.6% re-derives exactly, but it is BASE composition, not worse text. On the
    constants both corpora put in a row's BASE, v5d-ml's signatures collide in 10,076 rows and
    corpus_v5c's slot texts in 10,215.
  - 75% of v5d-ml's colliding pairs are one signature, `(x₀ : Type u) : Type u`, shared by 132
    section-variable classes and type formers. The closed statements now bring these into BASE, and
    corpus_v5c's open targets never named them.
  - Under the view's default anonymous depth-2 the rate is 31.5%.

**Regressions and costs.**
- **BA-02 · 13,722 matched theorems lose their proof text.** These are Prop-valued `instance`
  commands, each with a proof in corpus_v5c. It is ACC-01, measured on the matched population.
- **BA-09 · 3,313 matched `ok` rows (1.86%) carry a gold constant with no accepted signature**, so a
  view refuses them:
  - 1,944 internal auxiliaries printed in statements;
  - 1,364 `inferInstance`;
  - 626 simprocs and other text-only constants;
  - 178 other refused renders.

  V-ba reproduced the dev view's own `gold_unrenderable` 3,385 exactly from these.
- **BA-10 · Readability.**
  - v5d-ml's statements run a median 1.61× corpus_v5c's source statement (which includes the keyword
    and the name), and 34.6% run over twice as long.
  - Scoped notation becomes full names, while the proof keeps the author's notation.

**BASE size (BA-12).**
- v5d-ml's depth-1 set averages 9.61 constants (median 8), against corpus_v5c's gold 5.10 (median 4).
- It contains 98.67% of corpus_v5c's gold occurrences.
- The additions are the closed statements' classes (298,672 occurrences) and the field-notation and
  leading-dot references corpus_v5c's first-piece rule dropped (189,520).
- corpus_v5c's own extras (12,034) are label slots, config options and ascription types.

**30 rows side by side** (seeded; V-ba re-judged 12 blind):
- **More faithful to Mathlib:** v5d-ml in 30 of 30. corpus_v5c's targets are open in 27, two lack
  hypotheses their proofs use, and two lose part of the proof into the target.
- **More readable:** corpus_v5c's target, or mixed, in 17; similar in 8; v5d-ml in 2, where its typed
  binders make the statement legible; not applicable in 3.

### 4.6 · Is it trainable? The dev view and the gold oracle (lane `view`, verifier V-view)

**The dev view.**
- **How it was built.** LeanDLLM's builder made it on the remote (`view/view.toml`): ms16k, Lt 128,
  Ly 384, Lp 80, K ≤ 64, `depth2 = anonymous`, and the `[S43d]` split spec
  `config/views/splits/v5d.toml`. It took 1 h 25 min at 17.9 GB peak.
- **ms16k is a stand-in.** It is not the tokenizer v5d will train on: it has no fit certificate and
  no `⟨c⟩` token. So every token-level figure below is the dev view's, not the database's, and the
  table says which is which.
- **The first build crashed** on this database (VIEW-02).
  - The database records 10,922 option-name occurrences with `"const": null`. FORMAT allows that for
    an option no constant declares (`set_option backward.isDefEq.respectTransparency false in`).
  - `ScmdbTextLayer._proof` tested only `"const" in o` (`scmd/data/view/source.py:337`). Only 5 such
    records lie inside `ok` proofs, and they were enough.
  - The fix skips occurrences whose constant is null. It ships with a regression test that fails
    without it, and is committed as `37986a7` (114 unit tests pass).
  - The shipped `view_id f73df992…` recomputes from the patched tree; `9616663` alone gives
    `24c2a2e3…`. So the id did its job; with `37986a7` the view is reproducible from a commit.

**Accounting closes, and the build reproduces** (VIEW-12).
- 254,161 database rows = 157,996 emitted + 96,165 refused.
- The lane replayed the builder's decision path from streamed projections, at 1.5 GB instead of
  17.9. It reproduced every refusal count, every `ViewStats` field and the arrays of all 157,996
  examples, byte for byte.
- V-view's correction: the replay re-runs the builder's own `ViewBuilder.example()`, so it proves
  determinism, not independence. VIEW-01 and VIEW-19 reproduce by construction.
- V-view's own check that shares no code with the builder: it decoded 5,000 seeded examples and
  aligned them with the database's texts.
  - The text between pointers is equal in 5,000 of 5,000 targets and proofs.
  - Every target pointer, and 19,555 of 20,335 proof pointers, stands where the database spells its
    gold constant. The other 780 are numeric projections (`h.1`), written by name by design.
  - Every gold slot decodes to its accepted render, or to that render's 72-token prefix.

| refusal | rows (first match) | whose property |
|---|---:|---|
| `status:not_written` / `refused` / `elab_failed` | 67,276 / 1,463 / 61 | database (§4.1) |
| `target_over_lt` (Lt 128) | 22,159 | dev geometry; overflow tracks the statement's rung (L0 8.5% over, L3 41%, L6 92%) |
| `gold_unrenderable` | 3,385 | database render coverage × the view's gold rule (§4.2, RND-05; reconciles exactly with before-after's 3,313 on matched rows) |
| `proof_over_ly` (Ly 384) | 777 | dev geometry |
| `spelled_outside_reference` | 595 | 460 database span gaps (REFS-01, REFS-02), and 135 NC-11 false positives: 129 dropped for nothing, 6 carrying a real unrenamed local (V-view) |
| `gold_over_k_max` (K 64) | 364 | view geometry |
| `duplicate` | 85 | genuine Mathlib twins, the view's dedup policy |

**The `[S43d]` view rows, as this dev view reads them.**

| row | bound | dev view | reads | whose |
|---|---|---|---|---|
| accounting identity | holds | 254,161 = 157,996 + 96,165 | green | |
| `depth1_in_base_frac` | 1.0 | 1.0 | green, but blind to VIEW-19 | |
| `gold_render_oracle_frac` | 1.0 | 240/240 pinned; 851/851 dev | green, but see VIEW-01 and VIEW-11 | |
| `pointer_without_reference_max` | 0 | 0 | green | |
| comments, `unk`, unassemblable rows | 0 | 0 | green | |
| exact α-duplicates in train, cross-split twins, frozen-population leak | 0 | 0 | green | |
| `gold_slot_universe_equal_frac` | 1.0 | 1.0 | green | |
| `reference_token_violations_max` | 0 | 1,334,348 | **RED** | dev tokenizer: no `⟨c⟩`, so in-slot references fall back to text |
| `tokenizer_fit_certified` | true | false | **RED** | dev tokenizer, expected |
| `surface_probe_auc_max` | 0.55 | slot_len 0.736 (random sample 0.766) | **RED** | **view design**, not tokenizer |
| `novel_premises_lexicographic_p_min` | 0.01 | 0.000399 | **RED** | the rule against its own draw |

**The gold oracle passes everything it saw, and missed a decoder bug.**
- **What passed.**
  - 240 of 240 pinned Mathlib pairs, and 851 of 851 dev-sample rows. That is 1,091 checks of 1,089
    distinct rows, with 11,328 pointers resolved.
  - Lean's status on the decoded text equals the database's own row check on every row.
  - The 700 absent pins are exactly the FLT pins. Each of the 185 pins not in the view has a named
    refusal.
- **VIEW-01, confirmed in Lean by the lead: 102 of 102 rows fail.**
  - The decoder recognises a field position after an identifier or a closing bracket only
    (`scmd/data/view/decode.py:34, 49-60`). After a postfix token (`⁻¹ ᶜ ᵀ ⟯ ᗮ ⌋ †`) it writes a
    field pointer as `_root_.<name>`, e.g. `x₁⁻¹._root_.Units.val`.
  - That is 127 pointers in 102 emitted rows. Neither oracle sample contained one.
  - Run through the view's own oracle, the 102 rows fail `elab_error` 102 of 102
    (`view/oracle-view01.json`).
    - 101 fail first with "Invalid field `_root_`".
    - One, `Matroid.map_dual`, fails first at an earlier `simp`. Its `x₃✶._root_.Matroid.E` sits
      later in the proof.
  - So a sampled 1.0 hid a 0.065% decoder failure, and any model output decoded at such a position
    fails the same way.
  - Sampling would usually miss a class this rare (V-view): 1,089 uniform rows miss all 102 with
    probability 0.50, and the pre-registered pinned set's 240 checkable rows with 0.86. So
    `[S43d].gold_render_oracle_frac` can read 1.0 while 102 view rows fail.
  - The oracle is cheap: 229 modules in 38 s, and 102 rows in 36 s. It can run on the whole view
    rather than a sample.
- **VIEW-19, a blind spot the three checks share.**
  - `_is_config_option` (`source.py:169-176`) reads simp erasures (`simp [-foo]`) and negations
    (`-X` for `Polynomial.X`, `-I` for `Complex.I`) as tactic options.
  - That covers 433 occurrences of 235 real constants: 280 simp erasures and 153 negations. Each is
    written as text.
  - In the 215 emitted rows, 146 of the occurrences (122 rows) name a constant that is then absent
    from BASE.
  - **In 22 emitted rows that constant is one the kernel proof term uses** (V-view). For example,
    `linear_combination (norm := ring1) -Y_sub_Y_add_Y_sub_negY h₁ + …` and `Q.comp (-X)`. So
    sufficiency breaks silently.
  - The audit's `depth1_in_base` and the oracle's third condition use the same classifier, and NC-11
    puts a sentinel over every span, so none of the three sees it.
- **VIEW-11, what a 1.0 does not establish.**
  - Slot texts are never elaborated or compared.
  - The classifier is common to the view and its checks.
  - The sample is conditioned on the view's refusals.
  - The oracle keeps verdicts only, so a pass cannot be re-judged offline.

**The surface probes read RED, and the audit never ran them** (VIEW-18).
- `cmd_build` never calls `probes.py`, so the lane ran the pre-registered procedure itself: endpoint
  epoch, seed 0, 20,000 rows.
- `slot_len` separates gold from distractors at 0.74–0.77 and `bank_regex` at 0.57–0.60, against
  `surface_probe_auc_max = 0.55`. Citation popularity separates them at 0.91.
- **Mechanism.** Gold is the occurrence-weighted text depth-1 set: popular concepts, 28% definitions
  and 24% classes. Distractors are drawn per constant from the universe, which is 72% premises.
- This agrees with V-ba's refutation of BA-11 (probe AUC 0.82). It is a property of the view's
  distractor design, not of the tokenizer: one `⟨c⟩` per span moves slot length by about 0.1 token.
- **V-view's control confirms the cause.** It kept the same gold and drew distractors from the gold
  *occurrence* distribution, and the probe reads 0.498.
- **A view has no `retrieval_hard` tier.** `hard_by_decl` is empty (`scmd/train/run.py:1235,
  1240-1241`). So at the endpoint the distractors are 62% sibling and 38% random, not §7.1's
  0.10/0.25/0.65 mixture.
- **Disclosure: the RED rests on a fold.**
  - `probes.py` scores `max(AUC, 1 − AUC)`. That fold entered the code at `1f8e0a1` (2026-10-01
    07:07), after the `[S43d]` pre-registration (`60af9c9`, 2026-09-30 23:48) and before any v5d view
    existed. Its docstring discloses it as stricter.
  - Gold sits *low* on both failing probes (raw AUC 0.26 and 0.40), so the raw AUC the gates.toml
    comment names would pass.
  - The fold is the faithful reading of "gold cannot be told apart by form", and this review reads
    the row as RED. The maintainer should confirm that reading on the record.
- A-17 proposes the fix.

**The split rule cannot pass under its own draw** (VIEW-03).
- The held-out premises are the seeded-hash subset of the 49,841 premises cited once. Inside that
  class the rank test reads p = 0.49.
- The test fails because rarely cited names sit slightly earlier in the alphabet. The singleton
  class against the rest gives AUC 0.4748, p = 8e-44.
- 95.6% of uniform draws from the singleton class fail `p ≥ 0.01` (96.3% under V-view's own seed). The effect is |AUC − 0.5| = 0.012,
  the longest contiguous held run is 4 names, and the held share by alphabet decile runs 8.8–11.7%.
  It is not a slice.
- The bound is pre-registered (`60af9c9`, 2026-09-30). Changing it is the maintainer's decision, and
  would be post-measurement (A-15).

**Splits otherwise hold.**
- 343 of 6,844 families are held out, and every row of a held family is test-side.
- No held-out premise is gold in any train-side row.
- All 611 frozen-population rows are test-side in both splits, and every one is Mathlib.
- The α-closure moved 4 and 9 rows.

**Properties of this dev view, not of the database.**
- 1,334,336 in-slot names are written as text (no `⟨c⟩`).
- Lt 128 refuses 12.8% of `ok` rows.
- 28.9% of gold constants' slots are cut at 72 tokens (7.7% of gold occurrences). No check reads
  slots (§6.5).

---

## 5 · What the verification passes did

Each verifier took its lane's strongest claims, the good ones included, and tried to refute each by
a path sharing as little as possible with the lane's own. A verdict is CONFIRMED, CONFIRMED WITH
CORRECTION (the substance holds; a number, scope or severity moved) or REFUTED.

| verifier | lanes | claims | confirmed | with correction | refuted | what moved |
|---|---|---:|---:|---:|---:|---|
| V-hand | hand-a, hand-b | 17 | 10 | 7 | 0 | file-local notation 1,023 → **949** (87 global notations removed); auxiliaries are the target's own in 888 of 1,327, not all; case labels point at wrong constants (instances), not just wrong roles; the Article 4 class is wider than `split_ifs` (**938** rows); `notation3` and `#adaptation_note` severities and counts |
| V-acc | accounting | 10 | 8 | 2 | 0 | authored `not_written` 14,802 → **14,989** (the lane misfiled `@[to_additive]` instances both ways); the render stage does have a flat 7,200 s timeout; ACC-02 holds **per row** against the kernel's own file, exposure bounded at 1,358 rows |
| V-renders | renders | 9 | 5 | 4 | 0 | per-row collapse 58.3% → **28.1%** on the slots a view builds; the `defeq_inst` class is a lower bound (+23 statements, cited by 329 rows); auxiliary spans minor, not major; 42 statements + 1 signature with `mdata` |
| V-refs | refs | 8 | 5 | 3 | 0 | notation-front rows passing the view 253 → **251**; untagged notation at **13.1%** of statements (32.2% with coercion arrows); rows dropped for nothing 135 → **129**; 116 tactic-`match` constructors made labels |
| V-ba | before-after | 7 | 3 | 3 | **1** | **BA-11 refuted**: gold is still recognisable, by role and length (AUC 0.82); 30 non-reference pointers survive (~99%, not 100%); per-row collapse is BASE composition, not worse text |
| V-view | view | 7 | 4 | 3 | 0 | VIEW-19: 280 erasures + 153 negations; 146 occurrences (122 rows) absent from BASE, and **22 rows lose a constant the proof term uses**; the replay proves determinism, not independence (an independent decode-and-align passes 5,000/5,000); NC-11 false-positive rows 132 → **135**, database span-gap rows 463 → 460; the probes' RED rests on the `max(AUC, 1−AUC)` fold |

Two things the verification itself established, beyond the lanes:
- **Three independent methods agree on the Article 4 failure.** The refs lane, V-hand and V-refs find
  the identical 938-row set.
- **The ACC-02 reconciliation holds row by row, not only in total.** V-acc compared its DAG walk with
  the kernel's per-row file, `sufficiency.jsonl`, which the build kept and the release does not ship.

---

## 6 · Synthesis

**6.1 · Faithful by construction, unreadable by construction.**
- The row check makes every served statement faithful: the ladder climbs until Lean reads the text
  back as the kernel type.
- The same mechanism makes one statement in six unreadable. A rung is reached because a *lower* rung
  failed the read-back, and each rung adds everything the rungs below it added (§4.2).
- So faithfulness and readability are not traded per statement. The ladder's shape trades them, and
  the ladder is a design choice (A-6). The maintainer has since dropped it, and the kernel term now
  carries faithfulness (§8, rulings on A-3 and A-6).
- The one place meaning fails is where the acceptance test itself is weaker than "the same
  statement": `defeq_inst` (FR-1). Every other faithfulness defect found is a statement that cannot
  stand alone (file-local notation, auxiliary names), and the row check cannot see those because it
  reads the text back in the file's own scope.

**6.2 · One mechanism, three findings.**
- The statement environment is the module's end-of-file state (FR-3). That one fact explains:
  - the 949 file-local notation prints (HA-01);
  - the scoped-notation split, with `≫` printed 2,730 times and spelled 2,673 (HB-03);
  - `∞` against `⊤` for the same ENNReal theorem family.
- V-hand measured the rule with 0 exceptions in 14,953 pairs. One change, printing in the
  declaration's own scope with file-local notation written out, fixes all three (A-4).

**6.3 · Two reference sets, and three notions of sufficiency.**
- A row carries two reference sets that disagree in both directions (§4.3).
  - The **kernel's**: 45.1 per row, of which 78.9% are never written.
  - The **text's**: 9.6 per row in depth 1, of which 27,231 are not kernel references. Typically these
    are simp lemmas that act by unfolding.
- The view builds BASE from the text, which is right: a model writes text.
- Each available check, though, covers only part of a row:
  1. **The kernel check** (§4.1) is about the kernel set, and for 19.4% of rows only partly.
  2. **The oracle's third condition**, nothing denoted outside BASE, is about the text set. It reads
     the view classifier's decisions, so it shares that classifier's blind spot: VIEW-19's 22 rows
     whose proof term uses a constant written as text. It has passed on the 1,089 rows it has seen.
  3. **Nothing checks that the stored proof elaborates when the environment is restricted to BASE
     plus A.** That is the sufficiency the training task assumes.
     - The nearest measurement is GAP-M2-008's hypothesis-style re-elaboration. It succeeded for 7.2%
       of gold proofs on a corpus_v2 sample (0.0721), its fork clause fired, and the substrate became
       the maintainer's decision.
     - v5d runs no such check. A view's spec should say so rather than assume it.

**6.4 · Green validation, documentation that overstates it.**
- All 44 `validate` checks pass, and most re-derive the builder's claims from the stored bytes, which
  is real evidence (§4.1, ACC-14).
- But the checks whose names promise a semantic property read the builder's own summaries:
  - `locals_are_canonical` reads the rename's pairs, not the proof;
  - `references_rendered` reads that a render record exists, not its status;
  - `text_status_accounted` reads counts.
- And six FORMAT statements are wrong against the data:
  - `not_written` means an attribute's twin (14,989 authored proofs are not);
  - every premise literally occurs in the proof term (11,877 statement-only references do not);
  - manifold notation is the one spanless case "met" (13.1% of statements have spanless notation);
  - `renamed` holds every local's written name (~50% of rows omit header renames);
  - every refusal has its reason in `err` (127 do not);
  - the ladder's levels.
- This is the 2026-09-28 review's §6 pattern, "green by construction", at a smaller scale. A check
  that cannot fail on its own failure mode was written by the code it checks. A-7 and A-12 give each
  such check a way to fail, and A-13 corrects the prose.

**6.5 · The slot is the least-checked text in the pipeline.**
- A slot's text is a `sig` render. The database prints it, and the view shows it. But:
  - the oracle checks only the decoded statement and proof;
  - NC-11 reads only statements and proofs;
  - the round trip reads a slot back in isolation, never in the context the view puts it in.
- So the defects that reach slots reach the model unchecked:
  - REFS-01's unspanned second copies, in the gold slots of 1,040 rows, 846 of them emitted;
  - collapsed concepts (§2.3);
  - the length and role tell (§4.5);
  - the RND-03 statements that are themselves cited as gold, by about 413 rows.
- A-5, A-12 and A-17 each close a part of this.

**6.6 · What v5d-ml buys and what it gives up against corpus_v5c.**
- **It buys** a statement that is the theorem: closed, typed and row-checked. It also buys a proof
  that is the author's, a reference that is Lean's, no comment anywhere, and a stored graph.
- **It gives up:**
  - the author's surface, which reads closer to the source in 17 of 30 side-by-side rows;
  - 13,722 Prop-instance rows;
  - 1.9% of rows a view cannot render.
- Its BASE is larger (9.6 against 5.1), because the statement now carries its section variables'
  classes. Those classes are where concept collapse concentrates.
- None of the losses is inherent. A-2, A-4, A-6, A-8 and A-9 address them, at the cost of one
  rebuild.

---

## 7 · Fragility register

Which code must not change, or must change, without measuring the database again. These are ranked by
silence × blast radius. A crash is not here. Each entry says whether its guard can actually fail.

### FR-1 · `defeq_inst` acceptance decides what "faithful" means
**Code:** `compareTypes` returns `defeq_inst` when the read-back is defeq at `.instances`
transparency (`Render.lean:565-575, 580-602`). `acceptedStatus` counts that as faithful (938-950).
The `firstDiff` that would show the difference is dropped for accepted statuses (1040).
**Holds:** statement faithfulness for the 6,841 `defeq_inst` statements (3.66%) and for every row
check accepted as `defeq_inst` (6,666 `ok` rows).
**Silent failure:** two kinds of print are accepted, and nothing errors: one that erases the subject
type (`↑⊤ = Set.univ` for a subalgebra), and one that drops a coercion's target (`x ∈ ↑s`, read as
`x ∈ s`). About 100 statements, cited by about 413 `ok` rows (RND-03).
**Guarded by:** nothing. The row check accepts with the same status. No release field shows what a
`defeq_inst` differs by.
**Ruled, 2026-10-03:** the kernel term becomes the statement of record, so this fragility moves to
the print column, where a verdict is recorded rather than trusted (§8, ruling on A-3).

### FR-2 · Which command kinds get a row check
**Code:** `Elab.lean:1198-1199`, a kind ending in `theorem` or equal to `lemma`. `declKind` returns
`mutual` for a mutual block (`:213-217`). A row with no check defaults to `not_written`
(`text.py:141-143`).
**Holds:** 186,833 checked commands; 14,989 authored proofs filed `not_written` (ACC-01).
**Silent failure:** any authored Prop proof under another command kind is dropped as if it were an
attribute's twin. That covers today's `instance`, `where`, `let rec` and `mutual`, and any future
one. No error, no count.
**Guarded by:** `text_status_accounted`, which checks counts and cannot see a misfiling. FORMAT.md:223
documents the wrong meaning.

### FR-3 · A statement is printed in the module's END-OF-FILE environment
**Code:** `stmtEnv` is built from the final `cmdState.env` (`Elab.lean:1110-1127`).
`withoutLaterNotation` erases only entries declared after the theorem (`Render.lean:651-666`).
**Holds:** which notation a statement prints: 949 file-local prints (HA-01) and the scoped split
(`≫` printed 2,730 times, spelled 2,673; HB-03, 0 exceptions in 14,953 pairs).
**Silent failure:** adding or moving a top-level `open` or `local notation` in a Mathlib file changes
how every statement of that file prints. The row check reads statements back in the file's own scope,
so it passes either way.
**Guarded by:** nothing that can fail on it.

### FR-4 · One reference span per delaborator position
**Code:** `Render.lean:840-858` keeps the shortest text carrying a tag, with one `out.push` per
position.
**Holds:** Article 1 for positions Lean prints more than once (arrow fold, regroup, double
ascription): 150 `ok` statements, 436 signatures, and the gold slots of 1,040 `ok` rows (REFS-01).
**Silent failure:** a new delaborator, or a Mathlib unexpander, that prints a position twice adds
unspanned constants. `render_heads_resolve` checks the spans that exist, not the copies that have
none.
**Guarded by:** NC-11 over statements catches it (195 hits; the view refuses those rows). Nothing
reads signature texts, which is where 1,040 rows' gold slots carry it.

### FR-5 · The canonical rename is driven by binder records
**Code:** `proofRename` gives a written name a canonical one only if a non-hygienic binder record
carries that exact text (`Elab.lean:905, 923-941`).
**Holds:** Article 4 in proofs. 938 `ok` rows fail it (REFS-03, HB-05).
**Silent failure:** a tactic that binds a name without such a record (`split_ifs … with`, `wlog`,
`generalize_proofs`, `introv`, ascribed match patterns) leaves the author's name in a half-renamed
proof.
**Guarded by:** `locals_are_canonical` (`reader/scmdb_reader.py:803-806`) and LeanDLLM's
`test_database_locals_are_canonical`. Both read the rename's own pairs and render locals, never the
proof text, so **neither can fail on this**.

### FR-6 · The sufficiency check substitutes inside the top-level proof term only
**Code:** `Verify.lean:200-206`.
**Holds:** "the kernel accepts the proof with every premise replaced by an axiom" (FORMAT.md:133-135)
for 80.6% of rows. It is untested proof-side for 49,422 rows (ACC-02).
**Silent failure:** a premise that matters only inside `_proof_N`, `_simp_N` or a matcher stays real.
A false claim is possible in at most 1,358 rows.
**Guarded by:** nothing. ROUNDTRIP.json's `n_premises_axiomatised` reconciles to the direct count,
which is the gap's own size, and no check compares it with Σ`premises`.

### FR-7 · `references_rendered` passes on a refused render
**Code:** the reader's check counts a render record, whatever its status (lane accounting §5).
**Holds:** "every referenced constant has text". 159 referenced constants have none, in 8,228 rows;
`inferInstance` alone is in 4,573 `ok` rows (RND-05).
**Silent failure:** a constant whose every rung fails the read-back passes validation. The view then
refuses its rows as `gold_unrenderable` (3,385 rows), which reads like a view statistic, not a
database defect.
**Guarded by:** the check itself, which cannot fail on it.

### FR-8 · LeanDLLM's NC-11 lexer decides which view rows are dropped
**Code:** `_spelled_at` and `unrecorded_shape` (`scmd/data/compliance.py:350-373, 464-508`), applied
by the view (`scmd/data/view/build.py:155-166, 222-226`) over the whole name table.
**Holds:** the view's `spelled_outside_reference` refusals (595 rows) and the database suite's NC-11
verdict.
**Silent failure:** 703 of 1,164 unrecorded hits are false positives (universe names, `Type`, case
tags, `iterate`), so 135 `ok` rows are dropped for nothing. The instrument also misses 10 hits by
reading an ascription as a binder group. Its verdict on a row depends on the bundle's other rows.
**Guarded by:** `tests/unit/test_compliance_database.py` and its negative controls, over a fixture
that has none of these shapes.

### FR-9 · The view knows a case label only from Lean's `null`-kind tactic record
**Code:** `case_label_spans` in `scmd/data/view/source.py`. The database records no syntactic role
for an occurrence (FORMAT.md:310-325).
**Holds:** 5,811 case-alternative names non-denoting. Each would otherwise be a pointer that breaks
its proof ("Invalid alternative name").
**Silent failure:** the heuristic already misfires both ways.
- 12 alternatives written without `=>` stay pointers (`cases q with | div n d hd` → `Rat.div`).
- 116 constructors in tactic-`match` patterns become labels, and are written as their names.
- If Lean changes `evalAlt`'s tactic-record kind, all case labels become pointers.

**Guarded by:** `test_a_case_alternatives_name_is_a_label_found_by_its_tactic_span` (a fixture), and
the gold oracle, which would fail such rows in Lean. That is a real guard, but only on the pinned
sample: none of the 53 rows carrying the 128 misfires is among the 1,089 distinct rows the oracle
checked (measured by joining the misfire rows to the oracle's checked pairs).


### FR-10 · The view and the checks that judge it share one classifier
**Code:** `occurrence_kind` and `_is_config_option` (`scmd/data/view/source.py:169-176`, and the
classifier around them). The view uses them to build BASE. The audit's `depth1_in_base`
(`scmd/data/view/audit.py`) and the oracle's third condition (`scmd/data/view/oracle.py`) call the
same functions. NC-11 puts a sentinel over every span, whatever its kind.
**Holds:** which written constants are pointers and BASE slots (961,432 denoting proof references in
`ok` rows).
**Silent failure:** a misclassification passes all three checks together. VIEW-19 is one: 433
occurrences (`simp [-foo]` erasures and `-X` negations) are written as text. In 122 emitted rows this
leaves the constant out of BASE, and in 22 of those the kernel proof uses it. Meanwhile
`depth1_in_base_frac` reads 1.0 and the oracle passes.
**Guarded by:** nothing independent. Lean's own occurrence records (the oracle's condition 2) see
only the tokens that were pointed.

### FR-11 · The decoder's notion of a field position
**Code:** `decode.is_field_position` (`scmd/data/view/decode.py:49-60`, `_CLOSERS` at :34).
**Holds:** that a field-notation pointer decodes back to `.name`, for 241,875 field pointers in
the dev view.
**Silent failure:** after a token the closer list lacks (postfix `⁻¹ ᶜ ᵀ ⟯ ᗮ ⌋ †`), the pointer
decodes as `._root_.<full name>`, which Lean rejects. That is 127 pointers in 102 rows, all 102
rejected in Lean. Any model output decoded at such a position fails the same way.
**Guarded by:** the audit's `decode_kind_agreement`, which counted 147 disagreements and gates
nothing; and the gold oracle, but only on the rows its sample happens to contain (none of these
102).
---

## 8 · Proposed actions

**A database-level fix means re-running `elab`.** Statement renders, the row check, the rename and the
blanking are all `elab`-stage code, so they key that stage. A v5d-ml rebuild on the remote costs about
3.5 hours wall-clock: started 2026-10-02 23:48Z, released 2026-10-03 03:17Z, with fixes landing along
the way. A B-7 rebuild on node1 costs about 30 hours. So fixes should be developed and measured on
v5d-ml, and B-7 rebuilt once. B-7 run 6 can still finish, for what it alone can show: the FLT-specific
failures.

| # | action | cost (host) | unblocks | needs a gate? | owner |
|---|---|---|---|---|---|
| A-1 | ~~Commit the view's null-option fix~~ — done, `37986a7` (`scmd/data/view/source.py` + its regression test, §4.6) | — | any view of full Mathlib | no | done |
| A-2 | Row-check every authored Prop proof command (`instance`, `where`/`let rec` auxiliaries, `mutual`); give unwritten rows a status that says why; correct FORMAT.md:223 | hours + an elab rebuild (remote) | 14,989 rows, ≈13.5k with proof text (ACC-01) | no; the maintainer rules whether Prop instances are rows | working thread |
| A-3 | ~~Make `defeq_inst` prove it kept the subject: accept it only when every type-former constant of the kernel type is spanned or reached from a spanned constant's type, else take the next rung; keep `firstDiff` for every accepted status~~ — **superseded by the maintainer's ruling of 2026-10-03** (below): the kernel term is the statement of record, verified by identity, and the print is an extra column | hours + rebuild | faithfulness of ~100 statements in ~413 rows (RND-03) | ruled by the **maintainer**, 2026-10-03 | working thread builds |
| A-4 | Print statements in the declaration's own scope, with file-local notation written out as proofs already do; decide one policy for scoped notation | hours + rebuild | 949 non-standalone statements; consistent surface syntax (HA-01, HB-03) | no | working thread |
| A-5 | Give every printed copy of a position its own span (`Render.lean:840-858`); run NC-11 over signature texts too | hours + rebuild | Article 1 for 150 statements and 1,040 rows' gold slots (REFS-01) | no | working thread |
| A-6 | ~~Redesign the ladder so a rung adds one thing: typed numerals and coercion targets without universes; named arguments only where read-back needs them~~ — **superseded by the maintainer's ruling of 2026-10-03** (below): the database keeps the L0 print only, with its verdict and spans | days + rebuild | readability of the 17% of served statements above L0 (RND-02) | ruled by the **maintainer**, 2026-10-03 | working thread builds |
| A-7 | Drive the rename from every `fvar` use, not only binder records; refuse a row that keeps an author local; make `locals_are_canonical` read the proof text | hours + rebuild | Article 4 in 938 rows; a guard that can fail (REFS-03, FR-5) | no | working thread |
| A-8 | Recover the builder's refusals: carry own `_auto_N`/private `_simp_N` into the row's environment (107); keep `#adaptation_note`'s doc comment (66); write out nullary `notation3` (84) and the in-scope definition of a redefined token (≤14); print anonymous binders before the colon (~103); check in the scope the text was printed for, or print `_root_` (4 + ~193); erase `mdata` before comparing (42); cap render time per rung (Bicategory.Product) | a day + rebuild | ~600 rows (§4.1) | no | working thread |
| A-9 | Show concepts by structure: `value` renders for transparent definitions (`eq_def` for recursive ones), a structures table (fields, parents, constructor) and the aliases table, as plan B-2/B-5 promised; or record a ruling that defers them | days + rebuild | **reason 3** (§2.3), Article 12(a)1 | scope: **maintainer** | maintainer rules; working thread builds |
| A-10 | Substitute premises inside the theorem's own auxiliaries too, or narrow FORMAT.md:133-135 to what is checked; release `sufficiency.jsonl`; re-check `PSet.mem_wf_aux` first | hours (remote) | the published sufficiency contract (ACC-02) | no | working thread |
| A-11 | Bind the release's evidence to it: `database_id` in every stage summary, the summaries hashed by the manifest, every `validate` attempt recorded, `err` set for every refusal | minutes | the evidence chain (ACC-13) | no | working thread |
| A-12 | Make the validators able to fail: `references_rendered` on refused renders, `text_status_accounted` on acceptance, NC-11 on signatures | hours | FR-4, FR-7 | no | working thread |
| A-13 | Correct FORMAT.md: `not_written`; which notations are spanless (binder notation, topology `app_delab`s, `%` forms); "3 rows of 8,355"; "every premise literally occurs"; `renamed`; the ladder | an hour | every consumer's model of the format | no | working thread |
| A-14 | Fix LeanDLLM's NC-11 instrument: universe names and sorts, case tags, `iterate`/`next`, the `%` notation forms, ascriptions are not binders, private names restricted to their module, a name table independent of the bundle | hours (node1) | 135 rows wrongly dropped; 10 hits missed (FR-8) | no, but it feeds `[S43d]`'s spelled-constant row | working thread |
| A-15 | Replace `[S43d].novel_premises_lexicographic_p_min = 0.01`, a significance test that a correct rarity draw fails at this n, by an effect-size bound, e.g. on \|AUC − 0.5\| (§4.6) | minutes | `[S43d]`'s split row | **yes**, post-measurement: **maintainer**, with this measurement disclosed | maintainer |
| A-16 | Decide B-7's order: let run 6 finish for its FLT findings, then rebuild once with A-2…A-10; or stop it now and rebuild after the fixes | — | the v5d release date | no | **maintainer** |
| A-17 | Draw distractors from the gold occurrence distribution, or match them on role and length, and give views the `retrieval_hard` tier they lack (`run.py:1235`); make `cmd_build` run the surface probes its docstring promises; record whether `surface_probe_auc_max` means the folded `max(AUC, 1−AUC)` (which the review uses) or the raw AUC | hours (node1) | the gold tell: separation 0.74–0.77 today against 0.55; V-view's occurrence-distribution control reads 0.498 (§4.6) | the fold reading: **maintainer**, on the record | working thread |
| A-18 | Treat an alternative without `=>` as a case label in the view (`source.py:160-166`); add `intro`, `filter_upwards`, `contrapose` and `open … in` to the exporter's non-reference parents (`Render.lean:279-284`) | an hour (view) + rebuild (exporter) | the 30 surviving false pointers and REFS-04's 21 | no | working thread |
| A-19 | Fix the decoder's field position after postfix tokens (`decode.py:34, 49-60`); run the gold oracle over the whole view, not a sample (102 rows in 36 s) | an hour + about 30 min of oracle (remote) | VIEW-01's 102 rows; `gold_render_oracle_frac` measured on the population it gates | no | working thread |
| A-20 | Stop `_is_config_option` treating simp erasures and negations as options; give `depth1_in_base` and the oracle's third condition a classifier the view does not share | hours (node1) | VIEW-19's 433 constants in 215 rows; the common-mode blind spot (FR-10) | no | working thread |

Two things not proposed:
- **Re-measuring corpus_v5c's defects on v5d-ml.** The before-after lane already did it with the
  2026-09-28 review's own instruments.
- **A Lean re-check of all 185,361 rows.** The row check already did that at build time. What it
  cannot see is FR-1 and FR-3, and the ruling on A-3 and A-4 fix those at the source.

### Ruling on A-3 (maintainer, 2026-10-03)

The maintainer replaced `defeq_inst` with a stronger verification, after Lean read RND-03's two
examples back and the cost of the alternative was measured (both below). In the maintainer's words:
*"What the database should contain and present to proving model is a faithful Lean type with
dependencies."* Every dependency, explicit or implicit, is a reference, shown by its own entry: in
`A : Matrix Real`, `Matrix` and `Real` are passed as `A : T1 T2`. A model shown the whole past cone
then has full information. In practice the cone is cut off by some strategy, and the database must
allow any such strategy. On the print: *"In the database, the pretty print is just an extra column.
It is up to the train designer downstream to decide whether to present it or not."*

**The ruling, as recorded.**
1. `defeq_inst` no longer counts as faithful. The 2026-09-30 ruling (scmd-bench
   `docs/v5d-probes.md`) is superseded, and so is A-3's subject check, which will not be built.
2. The kernel term is the statement of record. The database stores and presents each type as its
   exact kernel term, in which every constant, explicit or implicit, is a reference to that
   constant's own entry. It supports any cut-off over the past cone.
3. The print is an extra column. Whether a training set presents it is the view designer's decision.

**What it implies** (the working thread's reading, not part of the ruling).
- **Verification is identity.** An encoding shown to a model must parse back to the stored term with
  the same digest, and `gtok/arms.py` ships three that do. The row check elaborates the proof
  against the kernel type, not a print, so the database must record where the author's colon falls.
- **The print column keeps its read-back verdict**, so a view that shows it can keep only the prints
  that read back as the same term.
- **Constitution row 7(i)** makes the text the statement of record, with the kernel terms beside it.
  It needs amending, best together with the remaining rulings (A-2's instance question, A-6, A-9,
  A-15, A-16, A-17).

**A-3's stated effect was wrong.** As worded, its rule is V-renders' `H` detector. That detector
flags 2,078 of the 6,841 `defeq_inst` statements, and 398 of 3,000 `alpha` controls, which are
faithful by construction. The "~100" was the narrower source-name hunt: 98 of 6,841, and 6 of 3,000
(`verify/V-renders/out/hunt_counts.json`).

**Measured since the review** (`q1-lean/`, node1, Lean v4.33.1, Mathlib `db584cd`).
- **The two examples, read back by Lean.** `BooleanSubalgebra.coe_top`'s stored text reads as
  `(⊤ : Set α) = Set.univ`, and `Finset.mem_coe`'s as `x₁ ∈ x₂ ↔ x₁ ∈ x₂`. Neither equals the
  original at `.reducible` transparency, and both do at `.instances`. The gold proofs `rfl` and
  `Iff.rfl` prove both texts. For these two, this replaces V-renders' "inferred from Lean's
  elaborator, not run".
- **What serving the term costs**, over the 185,361 `ok` statements (`term_cost.py`):

  | | median | p90 | p99 |
  |---|---:|---:|---:|
  | print served today (characters) | 199 | 508 | 1,866 |
  | exact term, written out (nodes) | 169 | 1,281 | 14,391 |
  | exact term, repeated subterms shared (nodes) | 93 | 292 | 754 |
  | constants the statement references | 16 | 39 | 76 |

  A node is about one symbol, so at about 4 characters per token the shared form is roughly twice
  the print's length. The written-out form reaches 4,421,593 nodes, so a served encoding must share
  subterms. 69.8% of the referenced constants are instances, projections or classes.

### Ruling on A-6 (maintainer, 2026-10-03)

The maintainer chose the cheap option over a redesign: *"the cheap option should suffice."* The
database stores each statement's and signature's plain L0 print, with its read-back verdict and its
reference spans, and prints no higher rung. Since the ruling on A-3 the kernel term is the statement
of record, so the print is a column a view may show or not.

**The cut-off the maintainer expects** (a view's strategy, not a database rule) is a Galton–Watson
ancestor search. A node whose L0 print reads back is not unfolded further, and a node whose print
does not is unfolded into its ancestor DAG. With 80%+ of prints sufficient, the maintainer expects
the expansion to die out quickly and the cut to keep most information.

**Clarified the same day: names are not provided.** A row's view is its type with every constant
replaced by one index token pointing at the row that defines it. A cutoff algorithm, still to be
decided, chooses which referenced rows enter the context as their own views. The read-back verdict
says whether a view is faithful, not whether the model knows what an index stands for, so it cannot
be the cutoff by itself.

**Measured since the review** (`q2-ladder/`, node1, over the release's renders and rows).
- **The ladder, rung by rung.** `scmd-export render-probe` printed seven statements that stopped
  at L0 to L6, with every lower rung's text and why Lean refused it (`probe.out.0`). The binary is
  the one B-7 runs, and its `Render.lean` is the release's (`4c7f449`).
- **What an L0 print references.** Take the 152,021 served statements whose L0 print reads back.
  Every constant the print shows is spelled by name and carries a span with its `const_id` and its
  term position. The print references 40.2% of the statement's ancestors (median 7 of 15). 80.7% of
  the others are instances, present only among the kernel term's references (`l0_refs.txt`). An
  expansion must therefore follow the kernel term's references.
- **Sufficiency.** L0 reads back as the same term for 82.0% of served statements (152,021 of
  185,361) and for 76.5% of all 358,070 printed constants. Weighted by citation, 94.5% of statement
  ancestors do (`l0_status.txt`, `gw_first_gen.txt`).
- **The first generation.** An insufficient statement has 2.04 insufficient ancestors on average
  (median 1, 45.7% none, p90 7), counted over the row's statement-side references
  (`gw_first_gen.txt`).
- **The whole cut, simulated** (`gw_cut.py`, over all 33,340 statements whose L0 print does not read
  back). A constant's ancestors are its `type_refs`, explicit and implicit, and a constant is shown
  once per cut. The expansion dies out after one generation:
  - failing ancestors per failing node are 2.12 at the root, then 0.16 and 0.04, and no cut passes
    generation 4 (50.2% reach generation 2, 9.3% generation 3). The root's 2.12 exceeds the 2.04
    above because the simulation reads `type_refs` and counts a constant with no print as failing
    (0.18 per cut, max 31);
  - a cut shows 22 constants (median; p90 55, p99 98, max 189), 1 of them beyond depth 1 (p90 7,
    max 69), and 23 reference edges (p99 185). Over all served statements the median cut is the
    target alone (p90 20, p99 67);
  - its length was first estimated with names, at ~4 characters per token (437 tokens for a failing
    statement); the index-token measure below supersedes it. Written out, the unfolded terms reach
    2,138,206 nodes, so the encoding must share subterms;
  - on 1,000 random served statements the cut shows 1 constant and 105 term nodes (medians), depth 1
    shows 17 and 287, and the whole type cone 25 and 332. The type cone is small because a type
    former's type is a sort (`Real : Type`): types never reach what a constant is, which is A-9's
    question.
- **How the context grows with depth, names not provided** (`view_growth.py`, 20,000 random served
  statements). Depth k adds every row the views already in the context reference. Tokens count one
  per index, one per local, and one per remaining word or symbol; no tokenizer ran. Median / p99:

  | depth | rows, term views | tokens, term views | rows, print views | tokens, print views |
  |---|---|---|---|---|
  | 0, the statement | 1 | 94 / 758 | 1 | 57 / 519 |
  | 1 | 17 / 74 | 275 / 2,984 | 9 / 60 | 207 / 2,013 |
  | 2 | 24 / 135 | 309 / 3,463 | 13 / 94 | 264 / 2,564 |
  | whole type cone | 24 / 145 | 310 / 3,508 | 13 / 99 | 268 / 2,655 |

  A term view is the shared kernel type and shows every constant. A print view is the L0 print
  where it reads back, else the term view, and shows only the constants the print spells. 78% of
  type cones end within 2 steps and all within 5, and the largest is 307 rows and 10,252 tokens.
  The read-back cut, re-costed with index tokens, shows 1 row and 62 tokens at the median (p90
  20 / 463, p99 67 / 2,149). So within types a cutoff barely matters. But a type's own type is a
  sort, so ℝ and ℂ both read `Type`: without names, identity must come from definition bodies (A-9)
  and from instance rows, which term views include and print views skip.

### Target, proof and context (the maintainer's thesis, 2026-10-03), bearing on A-9

The maintainer: *"For the context we merely need to understand how objects relate to each other and
how to assemble them. Their internal structure is less relevant or even irrelevant. For the target
and its proof, the internal matters. We have to actually build the proof."* What follows is the
working thread's analysis, not a ruling; A-9 stays open.
- **It holds for premises.** The sufficiency check replaces every premise with an axiom of the same
  type, so a proof sees premise statements only. All 254,161 rows still check, and 4 need a
  premise's body. The swap is made in the top-level proof term only (ACC-02, A-10).
- **It breaks for definitions in at least 15.1% of served proofs** (27,984 of 185,361;
  `q3-context/unfold_census_v2.txt`). 21,276 (11.5%) are definitional only (`rfl`, `Iff.rfl`,
  `decide`), and 6,708 (3.6%) use a definition's equation lemma through `rw`, `simp` or `unfold`.
  Row 0, `ADEInequality.Admissible.one_lt_sumInv`, opens with `rw [Admissible]` and uses four. Both
  counts are lower bounds: `show`, `change`, `dsimp` and an `exact` checked up to definitional
  equality leave no trace, and 5,703 more proofs (3.1%) use those tactics.
- **The refinement.** What a proof uses when it unfolds `f` is the equation `f = fun x => …`, a
  statement. With the defining equations in the context, the context stays statements only: types
  (how to assemble), premises (how objects relate), instance rows and defining equations. Without
  names, an index is known by its relations, not by its body.
- **For A-9** the question becomes which defining equations go into the context, not whether to
  render every body. 2,752 definitions are unfolded through equation lemmas, and 2,676 of them have
  a `value` in this release.
- **The exact test**, not run: extend the sufficiency check to make each context definition opaque
  and re-check. A row that fails names the definitions whose equations its context must carry.
- **A correction.** The first count, 0.5% (`q3-context/unfold_census.txt`), read each row's
  `references`, where premise rule v1 has already dissolved `f.eq_N` (internal) into its body's
  constants, so row 0's four equation lemmas were invisible to it. v2 reads each target's own
  `refs` and follows internal auxiliaries, stopping at equation lemmas. Every row v1 flags, v2
  flags.

---

## 9 · Not measured, and why

- **Lean, beyond the oracle.** Every other pass read the release without Lean, by rule, beside a
  30-hour build. Unanswered, each a Lean run:
  - whether `unop_comp`-style rfl-lemmas are needed by their proofs (55025);
  - why `defeqInst` fails on the 42 `no_index` statements;
  - whether `PSet.mem_wf_aux` is a false sufficiency claim (ACC-02);
  - whether REFS-01/02 rows and REFS-03's half-renamed proofs still elaborate after a view rewrites
    them;
  - whether A-8's fixes recover the ~600 builder-caused refusals. A rebuild of v5d-ml would answer
    this one: about 3.5 hours on the remote.
- **The FLT half.** B-7 is still building; nothing here is of it. FLT's P2M modules elaborate far
  more slowly and use local notation and instances heavily (plan Probe C), so FR-3 and A-8's classes
  may weigh more there.
- **The real view.** The dev view uses ms16k, which has no fit certificate and no `⟨c⟩` token, so
  its token-level rows are properties of the dev view, not of a view v5d will train on (§4.6).
- **Surface probes on an assembled view.** `[S43d]`'s pre-registered probes were not run on assembled
  examples. V-ba's AUCs model the uniform and same-module distractor tiers only.
- **Distractor slots.** REFS-01's slot exposure counts gold and reference slots, not distractors.
- **Readability "to a model"** is measured through proxies (rung, noise flags, length ratios) and by
  reading. No tokenizer or model was involved, because the database is tokenizer-free.
- **Recall of the hunts.** RND-03's subject-loss detector catches only types the author spelled.
  REFS-03 counts locals with an `fvar` record and is a lower bound. HA-01's scanner does not parse
  `local macro`/`syntax` notations.

---

## Appendix · Where everything is

**Scratch root** `/data/scmd/scratch/v5d/ml-review/` (node1):
- `COMMON.md`, `lanes/<lane>/BRIEF.md` and `verify/BRIEF.md`: the instructions every lane and
  verifier followed.
- `lanes/<lane>/` and `verify/<name>/`: `report.md`, `findings.json` or `verdicts.json`, `scripts/`,
  `out/`. Subagents could not write `.md` files, so each report was extracted verbatim from its
  hand-back by `extract_report.py`.
- `sample.json` (`make_sample.py`, seed 20261003) and `dossiers/` (`make_dossiers.py`, built on the
  remote).
- `nc11/`: NC-11 over every row (`nc11_all.py`, `hits.jsonl`, `summary.json`) and the 150-row
  database bundle (`review150.json`, `bundle150.json`).
- `view/`: the dev view's spec, build log, manifest, splits, audit, oracle outputs and pins. The
  shard's arrays and universe stay on the remote.
- `check_copy.py` and `check_copy.json`: the release copy against its manifest.
- `view-option-null.patch`: the view fix, committed as `37986a7`.
- `q1-lean/`: Lean reading back RND-03's two examples, and the cost of serving the kernel term,
  added with the ruling on A-3 (2026-10-03).
- `q2-ladder/`: the ladder probed rung by rung, what an L0 print references, and the first
  generation of the expected cut, added with the ruling on A-6 (2026-10-03).
- `release/`: the node1 copy (15 GB).

**Remote** `ws-rtx5080-third:/home/jiaming/scmd/v5d-ml/`:
- `releases/v5d-mathlibonly-258bae4d0f4e1d05/`;
- `builds/v5d-mathlibonly/`, every stage directory, including
  `roundtrip-9dd75b5f003ad5d3/sufficiency.jsonl`;
- `review/view/` (shard arrays, universe, oracle logs);
- `review/nc11/`;
- `LeanDLLM/`: `9616663` plus `UNCOMMITTED.patch`.

**Code.**
- scmd-bench `3fe533f` on `v5d/reader-refs` (`~/scmd-bench-v5d-reader`). Four of its commits are
  unpushed: `bfa9ba9` (the spec), `f53a87f`, `2a1d676`, `3fe533f`.
- LeanDLLM `corpus/v5d-view`: `9616663`, plus the view fix `37986a7`.
