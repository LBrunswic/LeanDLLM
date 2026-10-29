# V-renders: adversarial verification of lane `renders`

**Database.** corpus_v5d-mathlibonly, `database_id 258bae4d0f4e…`, at `/data/scmd/scratch/v5d/ml-review/release/`, on host node1. All paths below are under `/data/scmd/scratch/v5d/ml-review/verify/V-renders/`.

**Method.**
- Every number was re-derived by my own scripts (`scripts/`), using my own projections of `names.jsonl` and `constants.jsonl`, my own stream of `text/renders.jsonl`, `text/rows.jsonl`, `rows.jsonl` and `text/modules/*.jsonl`, and my own decoder of the `dag/` columns (`scripts/dag.py`).
- I did not use the reader's helpers, except to read how the LeanDLLM view defines its slots.
- I read the lane's scripts only after I had my own number, and only where reconciliation needed it (`lib.ckind`, `source_join` sampling).
- Runs were capped (`MemoryMax=6G`, peak 4.83 GB), one at a time, with no Lean and no git.
- Labels: MEASURED means a script counted it; JUDGED means I read packets and decided (recorded in `out/hand_judgements.json`).

## Verdicts

| finding | verdict | one line |
|---|---|---|
| RND-01 | CONFIRMED-WITH-CORRECTION | Collapse is real and the plan's remedy is absent. 58.3% is a kernel-reference figure; on view slots it is 28.1% (46.4% ignoring universe names). The definition row is kind-based. |
| RND-03 | CONFIRMED-WITH-CORRECTION | 15/15 re-checked lose the subject. The 75 is a lower bound: there is a second shape (coercion target dropped), with 22 more found by an independent detector, cited by 329 rows. |
| RND-02 | CONFIRMED | Served levels and flags re-derive within ±0.8 pp. 0 of 14,634 at L2–L6 print infix `=`. |
| RND-04 | CONFIRMED-WITH-CORRECTION | Numbers exact. 1,366 = 1,327 (hand-b) + 25 + 14. Severity minor rather than major. |
| RND-06 | CONFIRMED-WITH-CORRECTION | 42 statements + 1 sig, not 43 statements. ACC-07's 41 is the OfNat subset. mdata is necessary but not sufficient. |
| RND-05 | CONFIRMED | 5,217 / 4,573 / 119 exact. At view level, 3,495 rows. |
| RND-13 | CONFIRMED | All head spans match, and no span is a partial identifier. |
| RND-12 | CONFIRMED | The table matches cell for cell and 591 drops reconcile. 127 refusals have an empty `err`. |
| RND-14 | CONFIRMED | The draw reproduces, 10/10 of the lane's picks are re-judged the same, and my own 15 are 15/15 faithful. |

---

## RND-01: concepts collapse to bare-type sig texts (major)

**Release vs plan (MEASURED).**
- `renders.jsonl` has exactly two forms: `sig` 171,247 and `stmt` 186,823. There is no `value` form.
- MANIFEST names 16,638 files: text/modules 8,310, text/src 8,310, text/renders.jsonl, text/rows.jsonl, dag/* (10 files), constants, rows, exclusions, levels, names and ambient. There is no `structures.jsonl` and no `aliases.jsonl`.
- What the plan promised:
  - Part B-2 promised `value` renders for transparent definitions (recursive ones via `f.eq_def`) and structure field tables.
  - B-5 promised `structures.jsonl` and `aliases.jsonl`.
  - The v5c-defect table maps "concepts by name" to "`value` renders and `structures.jsonl`".
  - Amendment row 7(i) and Article 12(a)1 require a transparent definition's body as text.
- FORMAT.md documents none of them. A grep of scmd-bench `docs/`, `scmdb/` and `ScmdExport/` finds no descoping note.
- Definition bodies exist only as DAG kernel terms (`constants.value`).
- The lane's exhibits re-read verbatim:
  - Group, CommGroup, AddCommGroup, Ring, CommRing, Field, Monoid and AddMonoid are all `(x₀ : Type u) : Type u`.
  - Function.Injective equals Function.Surjective (a group of 4, with HasLeft/RightInverse).
  - Antivary equals Monovary.
  - Real.sin's group has 34 definitions; Nat.Prime's has 11.
  - Group.mk's sig is exactly as quoted.
- **Severity major stands:** this is the maintainer's reason (3), and the promised remedy is not in the release.

**Per-constant table (MEASURED, `rowsjoin_v.py`).**
- These rows reproduce exactly:
  - class: 2,082 with a sig / 1,145 sharing a text / 1,249 distinct texts;
  - structure: 1,662 / 713 / 1,174;
  - inductive: 458 / 213 / 295.
- The Type-u group is 152: 103 classes, 11 structures, 15 inductives, 23 definitions.
- **Correction 1: the definition row.**
  - The lane's "definition" is kind=def that is not an instance or projection (`lib.ckind`). That includes about 8.5k auxiliary recursor definitions.
  - By role=definition it is 49,122 with a sig, 7,032 sharing a text (14.3%, not 24.1%), and 44,054 distinct texts. Among these are 1,614 parser descriptors (`: Lean.ParserDescr` ×1,077, `: Lean.TrailingParserDescr` ×537).
  - Only 438 of 49,122 have an accepted `eq_1`/`eq_def` render; 10,771 (21.9%) have such a constant at all.
  - Of the 7,032 collapsed definitions, 5,347 have no equation-lemma constant.
- **Correction 3: exact text undercounts collapse.**
  - Renaming universe parameters by first appearance merges `Type u` with `Type u_1`. The `(x₀ : Type υ) : Type υ` group then has 387 members (224 classes), and class sharing rises from 1,145 to 1,248 of 2,082 (59.9%).
- Constructor disambiguation holds:
  - 1,811 of 1,858 class/structure members of collapsed groups (97.5%) have an accepted constructor sig, and each is unique in its group;
  - 42 constructor sigs are not accepted and 5 members have no constructor.
  - The lane counted 1,771 members because it grouped differently; the substance is the same.

**Within a row (correction 2, MEASURED).**
- 108,027 / 185,361 (58.28%) re-derives exactly. It counts the row's kernel `references` with role class, inductive or definition on any side.
- The LeanDLLM v5d view builds a row's slots (GOLD) from DENOTING spans only: statement head spans plus proof `term`/`syntax` occurrences that are original identifiers, excluding case labels and configuration options (`scmd/data/view/source.py`, `build.py`; my `proofocc.py`).

| definition of "the row's concepts" | ok rows with ≥2 identical slot texts |
|---|---:|
| references, any side (the lane's) | 108,027 (58.3%) |
| references, statement side | 83,072 (44.8%) |
| references, inductive + definition only | 62,757 (33.9%) |
| **view GOLD, concept roles** | **52,041 (28.1%)**; 85,926 (46.4%) ignoring universe names |
| view GOLD, class + inductive | 34,435 (18.6%) |
| view GOLD, definitions only | 7,052 (3.8%); 8,249 (4.5%) ignoring universe names |

- The 58.3% is **not** inflated by instance-implicit classes: `[AddCommGroup x₀]` is a head span, so the view makes it a slot.
- It **is** inflated by kernel-only proof-side references. The lane's own example, row 4917, spells only AddCommGroup. AddCommMonoid, AddMonoid and Semiring are side-2 kernel references (`out/checks1.json`), so the view shows no identical slots in that row.

## RND-03: `defeq_inst` accepts texts that state a different proposition (major)

**Mechanism (code, verified).**
- `defeqInst` runs at `.instances` transparency (Render.lean:565-575).
- `compareTypes` returns `defeq_inst` after the alpha forms fail (580-602).
- `acceptedStatus` counts it as faithful (938-950).
- `renderLine` drops `err` when the status is accepted (1040).

**The lane's list (MEASURED + JUDGED).**
- 75 class-a constants, 65 own ok rows (row check `defeq_inst` for all 65), and 84 citing ok rows all re-derive exactly (`checks5.py`).
- I drew 16 seeded entries from the lane's 82 non-EqOn entries and built packets from the release: source header, scope lines, render, and DAG kernel type (`out/packets.md`, sl*).
- 15 are class a, and **15/15 lose their subject**. In each, the subobject type (AffineSubspace, BooleanSubalgebra, ClopenUpperSet, CompleteSublattice, HomogeneousIdeal, OpenSubgroup, `ρ.invtSubmodule`, `Set.Ici a`, Finsubgraph, Subsemigroup, Clopens, …) is a kernel-type constant that the text never spells and that no spelled constant's type reaches. Typically a binder becomes unused (e.g. `{x₁ : CompleteSublattice x₀} : Eq (α := x₀) ↑⊥ ⊥`).
- The 16th, Ext.mk₀_hom, is in the lane's class c and is not a subject loss: `(↑0)` collapses `((0 : ℕ) : ℤ)` to `(0 : ℤ)`. I agree with leaving it out of the 75.

**Hunt outside the lane's regex (MEASURED + JUDGED).**
- Detector: for every defeq_inst statement, find hidden "type formers" (inductives, or definitions whose type ends in Sort) that are in the kernel type but neither spanned nor in the `type_refs` of any spanned constant (`defeq_dag.py`). This alone is unspecific: 30.4% of defeq_inst statements vs 13.3% of 3,000 seeded alpha controls.
- Sharper: keep only those whose last name component the author's **source signature** spells while the render does not (`subject_hunt.py`). That gives **98 of 6,841 defeq_inst statements vs 6 of 3,000 alpha**.
- 61 of the 98 are already in the lane's list. The 37 new ones, judged:
  - **21, coercion target dropped:** `x ∈ ↑s ↔ x ∈ s`, `↑↑s` binder types, `↑I ≤ ↑J`.
    - Examples: Finset.mem_coe, AffineSubspace.mem_coe, FractionalIdeal.coe_le_coe/mem_coe, Ultrafilter.mem_coe, Lie(Rinehart)Sub*.mem_coe, Finset.coe_mem, finprod_mem_coe_finset.
    - Lean's `↑` elaborator, given an unassigned-metavariable expected type, makes the coercion the identity, so Lean reads e.g. `x ∈ s ↔ x ∈ s`. That is defeq at `.instances` because SetLike/Finset membership unfolds.
    - Statistical support: among accepted renders, bare `∈ ↑…` texts are 41 stmt + 9 sig `defeq_inst` against only 2 `alpha` (`out/memcoe_test.json`), and both alpha cases have a known expected type.
    - A reader can still recover the meaning from the binder types; Lean cannot.
  - **1 of the lane's own shape** with `↑{x₁}` (MeasurableSet.coe_singleton).
  - **5 named type synonyms replaced by their body** (Complementeds ×2, LucasLehmer.X ×2, MulAut.one_def). Arguably benign.
  - **10 benign** (abbreviations Perm, Subspace and BilinForm; type ascriptions; unification).
- The brief's suggested population — defeq_inst statements whose text omits the head of a binder type or of the conclusion — has 1,891 members. In a seeded sample of 100, **1/100 is Lean-different** (Sublattice.setLike_mem_coe, the same coercion shape). The other 99 are print conventions: autoParam 64, ∃ 13, coe-to-sort carriers 13, Subtype 7, ≤ binder predicates 5, `¬`, manifold notation.
- The 23 newly found statements are **cited by 329 ok rows** (Finset.mem_coe alone 257), against 84 for the lane's 75.
- Verdict: confirmed, and the lane's count is a lower bound. Severity major is defensible as a silent break of the faithfulness guarantee in heavily cited coercion lemmas, though by volume it is about 0.05% of served statements.
- How Lean reads these texts is inferred from Lean's elaborator, not run.

## RND-02: readability by ladder level (major)

All MEASURED (`served.py`, `rnd13_boundary.py`).

- **Served levels:** L0 83.61%, L1 8.58%, L2 0.66%, L3 5.82%, L4 0.56%, L5 0.24%, L6 0.54%.
- **Flags, with my own regexes:**
  - universes 13.02%;
  - named arguments 8.68% (78.0% of L1);
  - `_scmdb` 2.42%;
  - `@` 1.53%;
  - internal spans 0.74%;
  - prefix notation heads 10.4–11.5%.
- **Noisy / clean shares:** noisy 16.96% (narrow core-notation list) to 17.97% (broad list); clean L0 82.91% to 81.90%. This brackets the lane's 17.2% / 82.7%.
- **Infix `=`:** 0 of 14,634 accepted L2–L6 statements print ` = `, against 66,325 at L0.
- **Mechanism:** the rungs are cumulative (Render.lean:92-93, 102-119), as claimed.
- **Examples:** c=527523 (L1), 732133 (L2), 412493 (L5) and zero_lt_four (L3) re-read verbatim.
- Severity is a readability judgement and is not refuted.

## RND-04: statement spans not among the row's references

- **Numbers (MEASURED, all exact):**
  - 1,366 ok rows have an internal span, 898 of them the target's own auxiliary;
  - 1,110 have a non-internal span outside the row's references: inductive 591, definition 535, projection 57, class 19, premise 1.
- **Reconciliation with hand-b's 1,327:**
  - 1,327 rows match `._proof_N`/`._simp_N` in the text;
  - 25 rows have a private `_proof_N` printed without a dotted prefix (e.g. `_proof_245`);
  - 14 rows have `match_N`.
  - Nothing matches the regex without a span.
- **Examples checked against the DAG:**
  - row 490 spans AbstractMeasure.contractFst_apply._proof_3;
  - c=653: `Set` is absent from the kernel type and comes from the L3 ascription;
  - row 1336: HasQuotient.Quotient is not a reference.
- **Severity:** I would rate it minor. It affects ≤1.4% of ok rows, it is mechanically detectable from the release, and the v5d view refuses such rows (`build.py:245-248`, `gold_unrenderable`). The 898 own-name rows leak the target's name only if a view writes span text as names.
- **Nit:** 9 internal constants do have renders (the `Mathlib.Tactic.*._*_trick` theorems).

## RND-06 vs ACC-07: mismatches with no structural difference

MEASURED (`defeq_dag.py`, `checks1.py`).

- **Count:** there are 47 `stmt` mismatches. Exactly **42** have err `(no structural difference found)`, plus **1 sig** (c=326026 List.lookup_cons, `save_info` mdata). The lane's own `mdata_probe.json` lists the same 42+1, so "43 statements" is a mislabel.
- **mdata:** all 42 carry `noindex` mdata. The other 5 have a real diff and no mdata.
- **ACC-07's 41:** it is the same set minus **Quiver.Hom.unop_op' (c=440449)**, which has `noindex` but no OfNat.
- **Cause, corrected:** mdata explains why these miss `alpha*` (`Expr.eqv` keeps mdata) and why the diff is empty (`firstDiff` skips mdata, 499-500). It does not explain why they end as `mismatch` rather than `defeq_inst`.
  - 389 accepted defeq_inst statements also carry mdata, 360 of them `noindex`. The control is 1 of 2,000 seeded alpha statements.
  - Why `defeqInst` (601) fails for these 42 is unverified without Lean.
- **Citations:** 422 reference pairs from 381 ok rows (378 of them to the 42).

## RND-05: rows citing a constant whose render was refused

All re-derived (`rowsjoin_v.py`, `checks1/2.py`).

- **Totals:** 5,217 ok rows; 4,573 cite inferInstance (c=720343).
- **Errors, verbatim:**
  - inferInstance: sig, L6, elab_error `invalid binder annotation, type is not a class instance`;
  - Equiv.mk: `unexpected identifier; expected ')'`.
- **Cited constants:** 119 refused constants are cited.
- **587 refusals:** too_long 295, inaccessible 122, elab_error 116, mismatch 49, binder_info_mismatch 5.
- **View-level impact (added):** 3,495 rows have a refused-slot constant in GOLD, 1,418 via inferInstance. The others cite the refused constant only in the kernel proof term.

## GOOD claims

**RND-13 (head spans).** CONFIRMED.
- Over all renders: 5,318,384 / 5,318,384 `head` spans and 20 / 20 `head_abbrev` spans match. Total 5,318,404 = VALIDATE's `n_heads`.
- The name construction is my own (`proj.py`): name components from names.jsonl, private prefix stripped, Lean `isIdFirst`/`isIdRest` escaping written from Lean's source, leading `@` and trailing `.{…}` removed.
- Boundary check (added): 82 spans touch identifier characters. All are `!x` boolean negation (20) or `a..b` interval notation (62), so no span is a piece of a longer identifier.

**RND-12 (accounting).** CONFIRMED.
- My form × level × status table equals the lane's in all 72 cells.
- ELAB+RENDER give 358,661 renders. The 591 dropped = 587 (MANIFEST `text.reserved_duplicates`) + 4 (render collisions in SOURCES.json).
  - All 591 are sigs: alpha 394, alpha_norm 86, defeq_inst 81, alpha_univ 28, alpha_aux 1, elab_error 1.
  - That 587 duplicates equals 587 refusals is a coincidence.
- No reference lacks a render record, over all 254,161 rows.
- "Every refusal records its reason" holds via `status`. `err` is empty for 127 refusals (inaccessible 122, binder_info_mismatch 5), which contradicts FORMAT.md's "with its reason in `err`".

**RND-14 (faithfulness by hand).** CONFIRMED.
- The lane's draw reproduces exactly: `random.Random(20261003).sample` over the 186,673 accepted statement ids contains c=49663, so it was genuinely drawn.
- I rebuilt 10 of the 40 packets from the release ([5],[10],[11],[25],[26],[28],[29],[32],[34],[37]). My verdicts are the same: 9 same proposition, [37] different.
- My own 15 picks (12 seeded-uniform ok rows with seed 4242, plus one each at L4, L5 and L6) are 15/15 the same proposition. L0 reads like the source; L4–L6 are faithful but noisy.
- Caveat: comparing a render with its source by eye cannot see RND-03's coercion-target shape, which looks faithful to a reader.

## What the lane missed (in my scope)

1. The coercion-target-loss shape of RND-03: 22 more statements, cited by 329 rows.
2. Concept collapse hidden by universe-name variants.
3. The 58.3% is a kernel-reference figure; on view slots it is 28.1%.
4. mdata in 389 accepted statements, so the RND-06 mechanism is incomplete.
5. 127 refusals with an empty `err`.
6. 9 internal constants with renders.
7. The "definition" category includes auxiliary recursors.

## What I could not check, and why

- **No Lean.** How Lean reads the coercion texts is inferred from Lean core `elabCoe` (`tryPostponeIfNoneOrMVar`, then `ensureHasType`) and from status statistics, not elaborated. The same applies to why `defeqInst` fails for the 42 RND-06 statements.
- **Detector recall.** The source-named detector only catches types the author spelled, so other subject-losing shapes are bounded only by the ~1% rate in the 100-sample.
- **Not re-derived:** RND-02's length-inflation ratios and RND-01's citation shares (71.8 / 55.9 / 35.9%).
- **Approximation:** my view-level GOLD approximates the view's occurrence classification and ignores `row_refs` (162 rows).

## Evidence index (under verify/V-renders/)

- `scripts/proj.py` → `out/consts.pkl`: projection of constants and names.
- `scripts/rscan.py` → `out/rscan.pkl`, `out/rscan_summary.json`: one stream of renders.jsonl (status table, head-span check, served-statement flags).
- `scripts/served.py` → `out/served.json`: RND-02.
- `scripts/proofocc.py` → `out/proofocc.pkl`: proof-side GOLD.
- `scripts/rowsjoin_v.py` → `out/rowsjoin_v.json`: RND-01/04/05/12.
- `scripts/defeq_dag.py` → `out/defeq_dag.json`, `out/defeq_flagged.jsonl`: RND-03 detector, RND-06.
- `scripts/subject_hunt.py` → `out/hunt_counts.json`, `out/hunt_records.jsonl`; `out/heads100.txt`: RND-03 hunt.
- `scripts/memcoe_test.py` → `out/memcoe_test.json`: bare-coercion status statistics.
- `scripts/packets.py` + `out/items_*.json` → `out/packets.md`: hand-review packets.
- `scripts/rnd13_boundary.py` → `out/rnd13_boundary.json`: head-span boundary check, narrow RND-02 flags.
- `scripts/checks1-5.py` → `out/checks1-5.json`: reconciliations and example checks.
- `out/hand_judgements.json`: all judged classifications.
- `verdicts.json`: the nine verdicts.
