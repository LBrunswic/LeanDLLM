# Adversarial verification — pointers, field notation, and proof text in the target (corpus_v5c)

Verifier: `verify_pointers`, node1, 2026-09-28/29. Subject: `/data/scmd/shards/corpus_v5c`, corpus_id
`d8edcd7502f2560e`, 697,393 rows. Code cited as `file:line` in `~/LeanDLLM/.claude/worktrees/v5c` (branch
`corpus/v5c-premise-boundary` @ `0fc3df9`) unless stated. Read-only. No Lean was run. Scratch and scripts:
`/data/scmd/scratch/v5c-review/tmp/verify_pointers/`.

## How this was re-derived, and what it shares with the reviewers

I wrote my own join, decoder, aligner and classifiers. I read the reviewers' scripts only to learn their
definitions. From the repo I used only `ShardReader` (to slice arrays) and `PureTokenizer` (to decode). I
also imported the build's two label predicates in one place: `tgtlabels.py` uses them to show what the
target path skips.

- **Join:** every row goes to its own record by `decl_ord`: 697,393 of 697,393, with 0 name or module
  mismatches. Its deps come from `(module, full_name)` in `deps_ilean_v5c.jsonl`: 697,393, 0 disagreements.
  - `records.jsonl` has **68,440 lines, one per module**. It is not an append log, which confirms the
    coordinator's correction. CONTEXT.md still calls it an append log. My ordinal count, 849,937
    declarations, does not depend on the difference.
- **Pointer spans:** I decode the proof stream with a marker per pointer and call the layout decoder once.
  I then align it to `proof_source` by requiring every inter-pointer segment to match verbatim, and every
  pointer to cover a dotted suffix of `deps[j]`.
  - **Every one of the 697,393 rows aligns (0 failures).** The proof stream is exactly `proof_source` with
    some identifier occurrences replaced by pointers.
- **References:** from the atlas `ref` table (`where='proof'`), by `decl_ord`.
  - A pointer is **backed** if a reference to the same constant overlaps its span. 8,058,168 of the
    8,118,843 proof pointers are backed.
  - Every backed pointer's span equals its reference span exactly (8,058,168 of 8,058,168).
  - **60,675 are unbacked (0.747 %), in 24,370 rows (3.49 %).**
- **Constant kinds** (claim 3) come from scmd-bench's olean export of the same workspace:
  `/data/scmd-bench/builds/flt-base/database-3bab3b33d38ed3fa/constants.jsonl`. It holds 1,930,042
  constants with kernel `kind` and `is_projection`. All 69,248 constants that occur as `first_piece = 0`
  references were found (0 missing).

## Verdicts

| # | claim | verdict | my figure | precision (hand-checked, seeded) |
|---|---|---|---|---|
| 1 | Pattern `rfl` pointed to the `rfl` slot | **CONFIRMED-WITH-CORRECTION** (slightly more than claimed, plus a worse subclass) | **18,829 rows (2.70 %), 35,826 pointers**, none with an `.ilean` reference behind it. Reviewer 09's own seed-9 sample re-counts to 502 rows (497 pointing to `rfl` itself) against their 498. Reviewer 05's 18,221 is a stricter count; their looser 18,756-row set overlaps mine at 18,694. **213 of the pointers (124 rows) go to `Iff.rfl`, `Set.Subset.rfl` and similar.** | **31/31** real pattern positions (seed 1: 20/20; seed 101: first 11/11) |
| 2 | A local is pointed by name suffix (`v` → `Valued.v`, `X` → `Polynomial.X`) | **CONFIRMED-WITH-CORRECTION** | Reviewer 04's table reproduces **to the digit**: `Valued.v` 2,345 rows, 36,413 pointers against 21,629 references; `Polynomial.X` 1,038; `MvPolynomial.C` 150; `PowerSeries.X` 87; `Real.pi` 72. **But only `Valued.v` is a local.** Among the 60,675 unbacked pointers: local-by-suffix is **15,396 pointers in 2,522 rows**, 14,203 of them `Valued.v`. Structure-instance field labels are **0** here, because they carry `.ilean` references and are mispointed on the reference path instead (extra finding A). Everything else ("other") is 9,453 pointers in 3,771 rows. | Local class 37/43 raw: 29/29 `Valued.v`, 8/14 other locals. That is about 97 % by weight. Case labels 12/12; notation 9/10; `from` 15/15 |
| 3 | Field notation bypasses BASE: 459,943 theorem references in 183,564 rows (26.3 %) | **CONFIRMED-WITH-CORRECTION.** Their number is miscounted, and the defect is larger than they say. | Their 459,943 / 183,564 reproduces **exactly**, but only when counted over all 847,361 declarations of the `ref` table. **Restricted to corpus rows the same definition gives 438,356 references in 173,161 rows (24.8 %).** Their definition also drops core theorems (`Iff.mp`, `Eq.symm`…). **With all kernel theorems: 969,052 proof references in 280,060 rows (40.2 %)**; with the statement stream added, 293,256 rows (42.1 %). **16,165 rows** have a proof whose every constant is such a reference; **2,887 of them have an empty BASE**, 149912 and 30166 included. | 20/20 references, each spelled in the model stream with no slot; 16/16 "only" rows |
| 4 | Proof text in the target beyond GAP-M2-032: 13,014 rows, 10,475 outside the rule | **CONFIRMED-WITH-CORRECTION.** Their numbers reproduce exactly and still undercount. | GAP-M2-032's rule reproduces exactly: **9,432** rows (177 / 1,824 / 7,420 / 11). Reviewer 03's three shapes reproduce exactly: **13,014** rows, **10,475** outside the rule (Mathlib 6,649 · P2M 3,575 · Definitions 251). A principled depth-0 scan confirms **10,459 of their 10,475**. It finds **20,291 rows (2.91 %)** with value text in the target, **10,892 of them outside the rule**, plus 4,485 rows showing only `where` and a field label. | **35/35** of my flagged rows. Reviewer 03's set is 99.85 % by cross-check (16 false positives). GAP-M2-032's rule has 33 false positives out of 9,432 |

None of the four is caught by a gating row of `[S43c]`; see "Gates" under each claim.

---

## Claim 1 — the rcases-pattern `rfl`

**Figure.**
- 35,826 unbacked pointers sit on an `rfl` inside an `obtain` / `rcases … with` / `rintro` / `ext`
  pattern, in **18,829 rows (2.70 %)**. They are 71 % of all unbacked pointers, and none has an
  `.ilean` reference (my census: pattern-context `rfl` pointed, with no reference, 35,780).
- 88,396 rows point `rfl` somewhere in the proof (reviewer 05 decoded 88,272).
- Recounted on reviewer 09's exact sample (`default_rng(9)`, 20,000 rows) I get 502 rows (497 for the
  `rfl` slot), against their 498.
- Reviewer 05's strict 18,221 is a subset-style count. Their looser file (`rfl_pattern_rows.npy`,
  18,756 rows) overlaps mine at 18,694 rows.

**Why `.ilean` has nothing there.** Lean's own `rcases` handles the keyword by name.
`~/.elan/toolchains/leanprover--lean4---v4.33.1/src/lean/Lean/Elab/Tactic/RCases.lean`:
- **:278-282:** `| .one ref `rfl => … Term.addTermInfo' ref (.mdata {} e) … substEq`. That records an
  mdata-wrapped *hypothesis* term, not a constant.
- **:283-286:** any other name only names the hypothesis (`addLocalVarInfo`) and does **not** substitute.

**The claimed consequence holds, and is sharper than stated.**
- **With a randomised slot name** (the slot-name design), the pattern binds a hypothesis instead of
  running `subst` (RCases.lean:283-286), so the gold proof changes meaning.
- **With real-name rendering** (the eval path) `rfl` renders back to `rfl`. That is elaboration-safe, so
  the defect is false supervision only, which is what the labels lane says.
- **Except for 213 pointers in 124 rows.** There no `rfl` dep exists, and the pattern's `rfl`
  suffix-matched another dep through `by_suffix`: `Iff.rfl` 175, `Set.Subset.rfl` 17, `SameRay.rfl` 11,
  `SModEq.rfl` 4, `Finset.Subset.rfl` 3, `Filter.EventuallyEq.rfl` 3.
  - With real names the canonical render writes the full dep name. Row 26600 (mathlib
    `Associates.irreducible_mk`): source `rintro h x y rfl`, rendered **`rintro h x y Iff.rfl`**. By
    RCases.lean:283-286 that binds a hypothesis named `Iff.rfl`, and the next line
    `exact h _ _ <| .refl _` relies on the substitution.
  - Confirming the elaboration failure needs Lean (proposed action P2).

**Inconsistent supervision of identical syntax.** The label depends only on whether `rfl` (or an
`X.rfl`) is a term dep elsewhere in the same proof:
- 53,022 rcases-pattern `rfl`s in 36,939 rows stay plain text;
- 35,826 in 18,829 rows become pointers;
- within one pattern, `rcases h with ⟦rfl⟧ | rfl` points the first and not the second, because a
  `|` makes the second a "tactic head" (`align.py:610`). Verified on row 493402's decoded stream:
  `rcases hS with ⟦P55=rfl⟧ | rfl`.

**Precision.** 31/31 sampled pointers sit on a genuine pattern `rfl`: `rintro ⟨p, ⟨h1, h2⟩, ⟦rfl⟧⟩`,
`obtain ⟨⟨f, hf⟩, ⟦rfl⟧⟩ := …`, `rcases eq_or_ne f 0 with ⟦rfl⟧ | hf`, `rintro ⟦rfl⟧`,
`obtain ⟦rfl⟧ : n = 0 := …`, and the rest.

**Code root.** The coordinator's brief cites `align.py` 545-576. That range is the `.ilean`
*reference* path (reference lookup at :549-553, reference-path label demotion at :573-576). The pointer
is placed by the *text fallback*, which runs only when no reference starts at the atom:
- `scmd/tok/align.py:508-513`: `by_suffix` maps every dotted suffix of every dep, so `rfl` matches
  `rfl` and also `Iff.rfl`.
- `:580-583`: the fallback suffix match.
- `:610-619`: a keyword is demoted only at a tactic head.
- `:628-643`: the binder guard cannot help. `local_binders` drops every `NON_IDENTIFIER_TOKENS` word,
  and `rfl` is one (`scmd/lean/deps.py:697-698`; `rfl` ∈ `AUTOMATION_TACTICS`).
- `:649-662`: no `term_spans` is passed on v3 (`scmd/data/build.py:602-609`), so the occurrence is
  `in_term = True`.

**Gates.** None catches it.
- `resolved_not_in_deps_other_max = 0` (`config/gates.toml:5063`) counts only atoms that have a
  reference.
- `sufficiency = 1.0` (`:5052`) is `sufficiency_violations`, `scmd/data/build.py:798-823`, which only
  compares slot count with deps count.
- No build counter or report row counts text-rule pointers.

## Claim 2 — pointers with no `.ilean` reference, by class

**Reviewer 04's metric reproduces exactly** (`r04` in `out/chunk_*.jsonl`): `Valued.v` 2,345 rows
(36,413 vs 21,629), `Polynomial.X` 1,038 (17,967 vs 14,620), `MvPolynomial.C` 150 (3,785 vs 3,447),
`PowerSeries.X` 87 (3,411 vs 3,160), `Real.pi` 72 (8,911 vs 8,835). **The excess equals my unbacked
count for each dep exactly** (e.g. `Valued.v` 36,413 − 21,629 = 14,784). But the metric mixes
mechanisms. My decomposition of each excess:

| dep | local (section / statement / proof) | notation token | case label | correct constant `.ilean` did not record | other |
|---|---:|---:|---:|---:|---:|
| `Valued.v` (14,784) | **14,207** (section 11,365 / 2,098 rows; statement-scope 2,838; proof 4) | — | — | 22 | `local notation "v" => Valued.v …` 546 (26 rows); 9 |
| `Polynomial.X` (3,347) | 50 | **3,291** (`K[X]`, 1,029 rows) | — | — | 6 |
| `MvPolynomial.C` (338) | 190 (5 rows) | — | **147** (`\| C a =>`, 145 rows) | — | 1 |
| `PowerSeries.X` (251) | 2 | **245** (`R⟦X⟧`, 82 rows) | — | 4 | — |
| `Real.pi` (76) | — | — | — | **76**: 75 inside `(by … : T)` ascriptions (71 rows), 1 in a `first` branch | — |

So the claim is right for `Valued.v` and wrong in kind for the rest:
- `X` and `C` are mispointed too, but as notation variables and case labels, not locals.
- `Real.pi` is **the right constant**, written in full inside a type ascription `.ilean` does not record.
  It is not a pointer-truth defect.

**The breakdown the brief asked for** (`reclass2.py`, `reclass2.json`): 60,675 pointers in 24,370 rows.
In the table, "≥1 of the class" rows overlap; "partition" assigns each row to its first class in the
order listed.

| class | pointers | rows with ≥1 | rows (partition) |
|---|---:|---:|---:|
| pattern `rfl` | 35,826 | 18,829 | 18,829 |
| local by suffix: section `variable` 12,141, statement-scope 2,892, proof-bound 363 | 15,396 | 2,522 | 2,452 |
| structure-instance field label | **0** | **0** | 0 |
| other | 9,453 | 3,771 | 3,089 |
| · notation token (`K[X]`, `R⟦X⟧`, `R[T;T⁻¹]`, `Γ(…)`, `Continuous[t₁,t₂]`) | 4,049 | 1,251 | 1,066 |
| · case-alternative label (`\| C a =>`, `\| insert p S h ih =>`, `\| one =>`) | 822 | 699 | 477 |
| · keyword / tactic word (`show … from` → `terminal.from` 27; `choose` → `Classical.choose` 114; `symm`, `induction`, `lift`, `revert`) | 269 | 160 | 119 |
| · `local notation` alias (`v` → `Valued.v (R := K)…`, `mk` → `Ideal.Quotient.mk`) | 616 | 28 | 15 |
| · correct constant `.ilean` did not record: `(by … : T)` 912, `‹T›` 438, `first`/`try`/`<;>` alternatives 713 | 2,063 | 1,138 | 918 |
| · residual (mostly full names in `first \| … \| …` branches and `simp? says`) | 1,634 | 595 | 494 |

The structure-instance field-label class is 0 here. My first classifier's 70 hits were
`have … : ∀ ζ ∈ ZO, v Rel ≤ … :=` lines, not fields. Field labels carry `.ilean` references, so
they go down the reference path, which mispoints the line-start ones instead: extra finding A,
22,654 pointers.

**Reconciliation with the labels lane (F2).**

| | labels lane | this verifier |
|---|---:|---:|
| unbacked pointers / rows | 60,675 / 24,370 | **60,675 / 24,370** (identical, independent join) |
| rcases `rfl` | 35,832 | 35,826 |
| section-variable local (`v` → `Valued.v`) | 14,962 (14,184) | 15,033 section + statement-scope (14,203), plus 363 proof-bound; the 616 `local notation` pointers are kept apart |
| `R[X]` + `Γ(` notation | 3,407 + 123 | 4,049 (I also count `R⟦X⟧`, `R[T;T⁻¹]`, `Continuous[…]`) |
| case labels | 800 | 822 |
| `from` / `choose` | 27 / 114 | 27 / 114 |
| plausibly the right constant | 3,898 | 2,063 in named classes, plus part of the 1,634 residual |

The shared classes agree within 0.5 %: `rfl`, locals, labels and keywords. My notation class is wider
only by the extra forms listed. The headline, about 55 k pointers on non-references, stands.

**Precision.**
- Section/statement locals: 29/29 sampled `Valued.v` pointers are the local `v : HeightOneSpectrum …`.
  - For example 420062, whose file has `variable (v : HeightOneSpectrum (𝓞 ℚ))`, and 3610 and 272630.
  - Rendered with real names, `one_lt_absNorm Valued.v` is ill-typed.
- Non-`Valued.v` locals: 8/14 are true locals (`C.H m` → `Polynomial.C`, `⟦X⟧.isBasis…` →
  `MvPolynomial.X`, `∃ ⟦C⟧ : ℝ` → `Polynomial.C`, `FreeAlgebra ℤ ⟦ι⟧` → `FreeAlgebra.ι`). The other 6 are
  the right constant inside a type ascription.
- Case labels 12/12. With real names these render `| MvPolynomial.C a =>`, which is invalid as an
  `induction … using … with` alternative name.
- Notation 9/10; the tenth, `Continuous[t₁, t𝕜]`, is the right constant. `from` 15/15.

**Code root.**
- `scmd/tok/align.py:522-523` builds `binders` from `local_binders(stmt_source, proof_source)`.
- `scmd/lean/deps.py:642-701` reads only those two texts. It never reads the file's `variable` commands
  or the elaborated `pp_type` binders, so a section variable is invisible to the guard at
  `align.py:628-643`, and the suffix match at `:583` fires.
- Case labels: `:651-655` rescues a label whenever its dep is in `used_constants`.
- Notation: nothing stops the lexer's `X` inside `K[X]`.
- Keywords: `:610` needs `is_tactic_head`, which `suffices … from` and a mid-line `choose` do not meet.

**Gates.** None, for the same reasons as claim 1.

## Claim 3 — field notation (`first_piece = 0`) bypasses BASE

**Their figure, reproduced.**
- Their definition: proof references with `first_piece = 0`, to a theorem that is itself a corpus row,
  never first-piece-named in the same declaration. It gives **459,943 references in 183,564
  declarations** exactly — but only over **all 847,361 declarations** of the `ref` table, about 150 k of
  which are not corpus rows.
- Dividing that by 697,393 rows is what produced "26.3 %".
- **Over corpus rows only: 438,356 references in 173,161 rows (24.83 %).**
- The "is itself a corpus row" filter also drops everything in core: `Iff.mp` (104,713 references),
  `Iff.mpr` (100,861), `Eq.symm` (72,788), `Eq.trans`, `LT.lt.le`, `LT.lt.ne'`, …
  (`c3check.py`; `c3pass.json`).

**My figures** (`.`-preceded `first_piece = 0` references, by kernel kind, joined to the row's own deps):

| stream | kind | references not in BASE | rows |
|---|---|---:|---:|
| proof | **theorems (kernel `thm`)** | **969,052** | **280,060 (40.2 %)** |
| | · plain theorems | 663,411 | 229,947 |
| | · Prop-structure projections (`Iff.mp`, `And.left`) | 305,641 | 125,666 |
| | definitions (incl. instances, Prop-valued defs) | 829,355 | 133,104 |
| | projections of data structures (`Iso.hom`, `PresheafedSpace.Hom.base`) | 542,222 | 75,509 |
| | inductives / constructors / other | 74,056 | 19,411 |
| statement | theorems | 71,620 | 21,945 |
| | definitions | 1,057,035 | 262,353 |
| | projections | 712,315 | 130,846 |
| either | theorems | 1,040,672 | **293,256 (42.1 %)** |
| proof | leading-dot identifiers (`.of_natIso`, all kinds) | 4,781 | 3,756 |

- Top proof theorems: `Iff.mp` 104,713, `Iff.mpr` 100,861, `Eq.symm` 72,788, `Eq.trans` 20,826,
  `LE.le.trans` 20,636, `LT.lt.le` 17,312, `Continuous.comp` 13,973, `Nat.Prime.ne_zero` 10,520,
  `RingHom.injective` 7,383.
- Split by origin, the proof theorem references come from Mathlib 506,053, core 328,926 and FLT/P2M
  134,012.
- Only 7,780 field-notation theorem references (3,745 rows) name a constant that is in BASE anyway. So
  "never a slot" holds for 99.2 %, and even those are spelled, because `dot_on_term` atoms are never
  pointed.

**Rows whose proof is only such constants.**
- **16,165 rows (2.32 %)** have a proof that names ≥ 1 constant, where every constant it names is a
  `.`-reference outside BASE: Mathlib 10,832, P2M 5,145, Definitions 410.
- **2,887 of them have an empty BASE**, which includes **149912 and 30166**.
- Examples: 135685 `Q.toFun_smul a x` (empty BASE); 178266 `hI.one_notMem`; 26157
  `h.unit'.inv_mul_eq_iff_eq_mul`.

**Precision.**
- 20/20 sampled theorem references appear spelled in the decoded model stream with no pointer and no
  slot: `(⟦P14⟧ A).mpr h`, `hunit.exists_right_inv`, `hf.mul (⟦P2⟧ m)`,
  `R.extAddEquivCohomologyClass.symm.map_sub _ _`, `(-o).oangle_sub_right_eq_arccos_of_oangle_eq_pi_div_two h`.
- 16/16 sampled "only" rows confirmed.

**Code root.** This is the ruling itself, implemented as written:
- `scmd/data/ilean_deps.py:102-125`: `decl_deps` skips the `proof_cont` / `target_cont` indices.
- `tools/corpus/ilean_occurrences.py:115` marks those indices: a reference preceded by `.` is `cont`.
- The labels mirror it: `scmd/tok/align.py:547-548` never points a `dot_on_term` atom, and
  `scmd/tok/corpus.py:282-284` drops `target_cont`.

**Gates.** None.
- `sufficiency` is circular with the deps rule (`build.py:798-823`).
- The outside-BASE audit explicitly skips dot-on-term atoms (`scmd/data/premise_audit.py:143`, the
  docstring at :398, `:416 # h.symm: field notation on a local`), and all-class is report-only anyway
  (`gates.toml:5079`).
- Compliance Articles 1 and 3 would see some of it, but `compliance_report_only = true` (`:5092`).

## Claim 4 — value text in the target beyond GAP-M2-032

**Reproduction.**
- GAP-M2-032's rule `:=\s*by\s*\n` on `stmt_source` gives **9,432** rows. By library, Definitions 177,
  Mathlib 1,824, P2M 7,420, Theorems 11, which is the ledger exactly.
- Reviewer 03's DANGLE ∪ WHEREF ∪ TERMSPLIT gives **13,014** rows, **10,475** outside the rule
  (Mathlib 6,649, P2M 3,575, Definitions 251), again exactly.

**Independent detector** (`c4pass.py`). It blanks comments and strings, then works at bracket depth 0.
It flags:
- a `:=` whose depth-0 segment contains no `let` / `letI` / `have` / `haveI` / `set` / `show` binding
  inside the type;
- a `where` followed by fields;
- line-start `|` arms.

It finds **20,291 rows (2.91 %)** with value text in `stmt_source`. All 20,291 show it in the decoded
TARGET stream. **10,892 are outside GAP-M2-032's rule**: Mathlib 6,969, P2M 3,647, Definitions 251,
Theorems 25.

By mechanism (rows, overlapping; outside the rule in parentheses):

| class | rows | outside the rule |
|---|---:|---:|
| inner `by` override (`… := fun x =>` / `… := foo <\|` / `calc …`, with proof `by …`) | 15,520 | 7,048 |
| `where` with earlier fields | 2,583 | 1,863 |
| equation-compiler arms (`\| 0 => … \| n + 1 =>`) | 2,280 | 1,693 |
| term split (proof `‹_›`, `h ▸`, `.mpr`) | 559 | 379 |

A further 4,485 rows show only `where` plus the single field's label and binders
(e.g. `… where ⟦P1⟧ a b c h`). 3,281 of those are instances.

**How much of the proof leaks.**
- Across the 20,291 rows, the target holds a median **73 %** of the value text.
- In **13,149 rows (64.8 %)** the target holds more of the proof than the proof stream does.
- **3,199 rows'** remaining proof is at most 12 characters: `by ring` 988, `by simp` 617, `‹_›` 386.
- Examples:
  - 180650 `pow_dvd_of_le_emultiplicity`: the whole tactic proof sits in the target, and the "proof" is
    `‹_›`.
  - 50694: the target ends `:= ⟦P6⟧` (the main lemma, pointed) and the proof is `‹_›`.

**Cross-check and precision.**
- My detector confirms 10,459 of reviewer 03's 10,475. The other 16 are their false positives: `where`
  in a docstring, named arguments `(A := 𝒪)`, and a legitimate `haveI … := ⟨…⟩` inside a type.
- I add 433 rows they miss.
- GAP-M2-032's rule has **33 false positives** among its 9,432: a `let` or `haveI` inside the statement
  *type* whose value is a `by` block (e.g. 696800's `let ψ := { … map_mem := by … }`), and autoParams.
  That is 99.65 % precise, and a **2.15× undercount**.
- Hand check: **35/35** real. 20 drawn at random from the outside-rule set (seed 401), and 5 each from the
  term-split, where-fields and arms classes (seed 404).

**Code root.** `scmd/lean/extract.py:648-656`, in two halves:
- `:651-653` takes the *widest node flush with the declaration end*. When no info node spans the whole
  value (`where` structure instances, equation-compiler arms, `▸` / `<|` macros), that node is the last
  field, arm or argument.
- `:654-656` overrides it with **any** `byTactic` flush with the end. In walk order the innermost wins,
  so `:= fun w => by …` splits at the inner `by`.
- `:688-692` then cuts `stmt` at `value_start`, stripping only a trailing `:=`.
- `scmd/data/build.py:322-330`/`:543` carries it into the target.
- The claim's attribution to `:654-656` covers the `by` class, about 76 % of the rows. The `where`,
  arms and term classes are `:651-653`.

**Gates.** None. GAP-M2-032 is `open-measured-at-S43c` and ungated, and no `[S43c]` row bounds value text
in the target.

---

## Extra findings the reviewers missed

**A. 22,654 reference-backed proof pointers in 8,052 rows sit on structure-instance field labels.**
- The labels are written at line start: `      ⟦map_one'⟧ := Subtype.ext …`, `⟦commutes'⟧ := fun t => by`,
  and the first field of a `where`-split proof, `⟦has_colimit⟧ F :=`.
- The reference path demotes a label only when `(`, `{` or `,` stands immediately before it
  (`_is_binding_before_assign`, `scmd/tok/align.py:380-397`, applied at `:573-576`). A field on its own
  line escapes.
- Rendered with random names, the field name is wrong. Rendered with real names, the field reads
  `OneHom.map_one' := …` inside `{ … }`, and a dotted left-hand side is read as a nested field path, so
  it is very likely rejected. That half needs Lean to confirm (P2).
- 15/15 of the final seeded sample (seed 603) are genuine fields (`prooflabels.py`). Two earlier versions
  of the test measured 8/15 (seed 601) and 13/16 (seed 602). Their false-positive patterns are now
  excluded: lines continuing a `have … :` type or an application, and comma-continued binder lists.
- This contradicts R07/R01's "field labels are in BASE but never pointed", which holds only for
  `{`/`,`-anchored labels.

**B. 6,884 TARGET pointers in 3,346 rows sit on labels.**
- `where` fields 4,929; case-alternative labels 1,172; `{ f := … }` / named-argument names 783.
- `scmd/data/build.py:563-575` turns every first-piece statement reference into a pointer with no label
  test. The proof path's label tests are never applied to the target.
- They sit mostly inside claim 4's leaked value text, e.g. 149303 `… where ⟦mp⟧ h := …` → `Iff.mp`.
- 12/12 sampled are genuine labels (`tgtlabels.py`).

**C.** The 213 pattern-`rfl` pointers to `Iff.rfl` and similar change the gold proof **even under
real-name rendering** (claim 1).

**D.** Identical rcases `rfl` syntax is text in 36,939 rows and a pointer in 18,829, depending only on
whether `rfl` is otherwise a term dep (claim 1).

**E. Positives, stated with the same rigour.**
- Every row's proof stream decodes and aligns to `proof_source` (697,393 of 697,393).
- 99.25 % of proof pointers are backed by an `.ilean` reference *with an identical span* (8,058,168).
- The deps join is exact: 0 disagreements, 0 name mismatches.

## Proposed actions (none taken; this lane is read-only)

| id | action | cost |
|---|---|---|
| P1 | Under v3, stop the text fallback except in regions `.ilean` provably does not cover (`simp? … says`, `‹…›`, `(by … : T)`, never-run branches). Give `local_binders` the file's `variable` binders, or better the elaborator's binder table. Never let a keyword-shaped or rcases-pattern `rfl` point. Drop the `used_constants` case-label rescue under v3. Apply the label tests (plus a line-start field test) on the reference path *and* the target path. | about 1 day of code, then the 3.6 h rebuild |
| P2 | Gold-render oracle, which needs Lean: render the 124 rows with pattern → `Iff.rfl`-class pointers with real names, and a stratified 200 of the non-`rfl` fallback rows, then verify them | about 15 min at 8 workers (node1 or `lean8`) |
| P3 | Re-extract `stmt_source` at the declaration's own signature range, or cut at the first depth-0 non-`let` `:=` / `where` / `\|`, and regenerate the target references with it (this subsumes GAP-M2-032, which undercounts 2.15×) | extractor change and a re-extract; lexer version first |
| P4 | Add gated rows: text-rule pointers (the build knows the path), label pointers in target and proof, value text in the target (a depth-0 scan), and field-notation theorem references outside BASE | an emitter change, plus maintainer rulings on bounds |
| P5 | Rule on field notation: either make `.`-reached theorems slots, or declare them part of A, the ambient theory. At 40 % of rows it decides what "select from BASE" means | a maintainer ruling |

## Reproduction (`tmp/verify_pointers/`)

| script | output |
|---|---|
| `prep.py` | per-row join, 48 chunks (43 s) |
| `kinds.py` | kernel kinds from the flt-base export |
| `analyze.py` | pointers vs references, field-notation counters, claim-4 flags (23 s at 12 workers) |
| `reclass2.py` | the classes in the claim-2 tables |
| `rfl_census.py` | every lexical `rfl` |
| `c3pass.py` | the reviewer-05 variants and the "only" rows |
| `c3check.py` | reviewer 05's definition, over all declarations vs corpus rows only |
| `c4pass.py` | the claim-4 detector; the sampler is `c4sample.py` |
| `prooflabels.py`, `tgtlabels.py` | extra findings A and B |
| `sample_*.py`, `c3sample.py` | the seeded hand checks (seeds as quoted) |

Results are in `agg.json`, `reclass2.json`, `rfl_census.json`, `c3pass.json`, `c4pass.json`,
`prooflabels.json` and `tgtlabels.json`.
