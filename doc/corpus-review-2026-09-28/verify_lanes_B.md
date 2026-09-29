# Adversarial verification, lanes B: labels (L1–L3), tokenization (T1–T3), splits (S1–S3)

**2026-09-29 · node1 · corpus_v5c `d8edcd7502f2560e…` · code `corpus/v5c-premise-boundary` @ `0fc3df9`
(`~/LeanDLLM/.claude/worktrees/v5c`) · read-only, no Lean · scratch
`/data/scmd/scratch/v5c-review/tmp/verify_lanes_B/`**

This is analysis, not evidence. Nothing here moves a threshold or writes into any repository.

**How this report re-derived each claim.** None of the lanes' scripts were re-run, and none of their
intermediate pickles were read. Every figure comes from my own instruments, which use different data
paths:

- **Records index.** I built my own index of `canon_v9/records.jsonl` (`idx.py`: a parallel byte-range
  scan, with global ordinals assigned in file order). It reproduces the atlas's 849,937 declarations and
  the 847,361 proof-bearing keys, and joins 697,393 of 697,393 shard rows by `prov` with 0 name
  mismatches against `decls.txt`.
- **ms16k decoder** (`mydec.py`). It is written from `tokenizer.json` plus the codec grammar and shares
  no code with `scmd.tok`. Pointers become private-use characters before the single codec decode.
- **References.** L2 reads them from the atlas `ref` table (not `occurrences.jsonl`).
- **Lean-surface lexer** (`leanlex.py`, my own). It handles comments and strings, a bracket stack,
  structure-instance recognition, `where` blocks, and Lean's `sepByIndent` layout rule for `by` blocks.
- **Near-dup search.** A MinHash-LSH search (128 hashes, 32×4 bands, exact Jaccard verification), not
  the lane's exact AllPairs.
- **Model-view key.** Each pointer is replaced by the content hash of the slot it points at.

Build functions were called only where the claim is about what *they* do: `_from_source` and
`target_text` as the definition of the reference text, `shingles` for S3's counterfactual, and
`decl_deps`/`sufficiency_violations` for L1's synthetic.

---

## 0 · Verdicts

| claim | verdict | my figure | notes |
|---|---|---|---|
| **L1** `sufficiency_frac = 1.0` is true by construction | **CONFIRMED** | Synthetic through the build's own `decl_deps` + `sufficiency_violations`: proofs needing `Eq.symm` (via `h.symm`) or `add_zero` (via `simp`) get BASE = [] and read **1.0**. Real rows: 843 rows write `Coalgebra.counit/comul`, and **399 of the first 400** have no slot for it. | The gate can go below 1.0 only if a row's shard slot count ≠ its deps record, or an ordinal has no key, or there are 0 examples. It is **binary**: one bad row reads 0.0. Roots are correct. Nothing in `gates.toml` catches a missing constant. |
| **L2** field labels become BASE slots | **CONFIRMED-WITH-CORRECTION** (mechanism exact, counts low) | **38,509 label-only slots in 11,892 rows** (lane 34,043 / 10,279). **23,708 proof** and **5,772 target** pointers on labels (lane 21,141 / ≥3,374). Unpointed slots: **11,854 of 11,890** are labels. | The lane missed the leading field of a `where` declaration's recorded proof: 2,563 pointers and 2,361 slots. 34 of the lane's "11,888" are **real `True`/`False` references** that the build's `_is_binding_before_assign` misreads in `∀ x, True := …`, a guard false positive. Hand checks: 40/40 proof, 40/40 target, 20/20 slots. |
| **L3** GAP-M2-032 leaks premise selection (≥287,789 pointers, 8,790 rows) | **CONFIRMED-WITH-CORRECTION** | Exact: **311,866 target pointers after the statement's own value boundary, in 9,266 rows**. 42 of the ledger's 9,432 rows (not 7) carry no body. | The leak proper: **4,740 of 16,915 (28.0%)** slots the remaining gold proof points at are pre-pointed in the target, and in 1,008 rows all of them are. The ledger's regex misses the same defect in ≥7,600 rows (`:= fun …`, `:=⏎ term <|`; 17/18 hand-checked genuine). With `where`-rows, that adds **24,552** pointers. Equation-compiler statements are a further, uncounted class. |
| **T1** all targets and proofs decode exactly; every pointer on the written name of its dep | **CONFIRMED-WITH-CORRECTION** | **All 697,393 targets and 697,393 proofs** align under my decoder. 6,666,982 + 8,118,843 pointers each consume a dotted suffix of `deps[j]`, 0 exceptions; 607 target pointers swallow an `@`. | Full population, not a sample; 15/15 seeded eyeball. But "written name" is only a **string** property. **61 proof pointers in 42 rows** cover a dep-name suffix that is not a reference: field notation after `⁻¹.` (46), `Ē₁.I` (7), leading-dot `.refl` (5), named holes `?log`/`?lift` (3). The labels lane's ≥55,155 text-rule pointers and L2's 29,480 label pointers are string-true too. No `[S43c]` row measures any of this. |
| **T2** flattening changes meaning | **CONFIRMED-WITH-CORRECTION** | `--` swallow (comment followed by code): **202 targets** (62 in the statement proper, incl. row 16627; 140 in carried proof text) and **260 premises / 1,635 slot writes**. Multi-line `by`: **10,148 targets** (lane 10,137), of which **9,832 are real parse hazards**, but only **180** in the statement proper. | The lane's 339 / 15,747 **conflates two mechanisms**. 144 targets and **15,077 of the 15,747 writes (96%)** are *leading* comments, where `_from_source` deletes the `--` and the prose becomes statement text, so **nothing is swallowed**. Row 16627 is confirmed verbatim. ~98% of `by` hazards sit in proof text the target should not carry. |
| **T3** 2,038 `<unk>` refusals, all FLT, 77% U+0304, RationalLattice 51.6%, ms16kv4 1,742 | **CONFIRMED** | Independent census: **2,053** non-emitted blocks carry a character outside ms16k's 1,459-char alphabet, **0 mathlib**. Minus my own over-K (5) and unrenderable (8) attributions, 2,040 remain (build 2,038). U+0304 in **1,577 (77.3%)**; 312 slot-only; **ms16kv4 1,742**; RationalLattice **94/182 = 51.6%**. | Refusal counters reconcile: over-K 5 + 64 = 69; unrenderable 8 + 3,882 + 9 bank = 3,899. 15/15 seeded blocks checked. `unk_rows_max = 0` forces the refusal; nothing bounds its per-subject loss. |
| **S1** 12,570/35,468 `file` rows have an exact body+proof trainable twin; 57.2% of FLT helpers; 17.9% union; 11 mathlib pairs | **CONFIRMED-WITH-CORRECTION** (headline robust) | Row-keyed, exact proof bytes: **12,510 / 35,468 (35.3%)**; helpers **12,392 / 21,767 (56.9%)**; union **12,939 / 72,733 (17.8%)**. Model view: **11,850 (33.4%)** identical *including slot contents*. The "11 pairs" reproduces **exactly** with my search. | 744 source-identical `file` copies point at slots whose content differs. The 11 is bound to the name-prefixed Jaccard (S3): byte-identical bodies give **55 mathlib rows** (9 also with an identical proof), about half genuine restatements. Still negligible next to FLT↔FLT. 15/15 pairs have byte-identical proofs. |
| **S2** `novel_premises` is an alphabetical slice, and v2's ran A–E | **CONFIRMED** (both corpora, exactly) | v5c: my eligibility gives 223,489 eligible / 671,131 premises (= the shard's basis string); min count = 1 for **all**; test = first 34,716 in `str` order (sym. diff **0**), `ADEInequality.admissible_E6` … `LinearMap.toMvPolynomial_constantCoeff`; 0 solutions, 15,610 shims. **corpus_v2** (deps_v3): **40,045 eligible / 105,567 premises** (= its basis string); test = first 9,641 (sym. diff 0), `ADEInequality.Admissible.one_lt_sumInv` … `Equiv.optionCongr_one`, **A 2,320 · B 327 · C 5,716 · D 579 · E 699**. | The tie is **logical**, not empirical: `eligible` requires a count-1 premise, so `min(count) = 1` always and the sort is by name (`splits.py:546-553`, unchanged since S6 `86ec885`). v2's slice: `CategoryTheory` 33.6%; 23,708 lowercase root-namespace names could never be held out; 248 `heldout600` names sit in it. |
| **S3** near-dup compares name-prefixed statements; removing the name moves temporal 12→178, file 12,213→16,356 | **CONFIRMED** (file 16,340 by my search) | My MinHash-LSH reproduces the build's rows **to the unit** (12,213 / 12 / 15,099). Name-free: **temporal 178** (exact), **file 16,340** (lane 16,356; both 0.462), novel 15,770. Missed exact copies: **3,406 of 12,488** (`file`), 78/87 (temporal), 135/268 (novel). 219,151 statements (31.6%) sit below the J = 0.9 ceiling. | Root confirmed: `cli.py:2505` → `premise.py:158-159`, against `splits.py:613-616`. `_TOKEN` (`splits.py:577`) makes a dotted name one token, so identical bodies score exactly (m−1)/(m+1). All 15 seeded missed pairs have J_body = 1.000 and J_name = 0.600–0.895 with m = 4–18. |

---

## L1 · `sufficiency_frac = 1.0` is true by construction — CONFIRMED

**Code path, end to end:**
- **Deps.** `tools/corpus/deps_from_ilean.py` → `scmd/data/ilean_deps.py:102-125` (`decl_deps`). Deps are the
  statement's `target_refs` plus the proof's `refs`, excluding three kinds: `*_cont` (a piece after a `.`),
  `proof_label` (case alternatives only), and the declaration's own name and auxiliaries plus `A`.
- **Load.** `scmd/data/cli.py:2127` loads `deps_by_key`.
- **Build.** `scmd/data/build.py:490-492` hands the row exactly that list. The row is refused if it has no
  record (`--require-deps-record`), if K > 208, or if a dep is unrenderable. `:642-703` then appends
  **one slot per dep**, and a bank refusal `break`s and drops the row.
- **Check.** `cli.py:2469-2470` calls `sufficiency_violations` (`build.py:798-823`). It re-reads the shard,
  joins `decl_ord → (module, name)` through `key_of_ord` (filled from the same block stream), and
  tests `len(ex["premises"]) != len(deps_by_key[key])` (`:821`).
- **Reduction.** `cli.py:2617` stores the count and `cli.py:2665-2666` returns
  `1.0 if n_examples and not n_viol else 0.0`.

**What the check tests.** It tests a count identity between the shard's slot arrays and the dict that
produced them. The proof is never read.

**Synthetic, run through the build's own functions** (`decl_deps`, `sufficiency_violations`, a fake reader):
- An occurrences row for `h.symm` (its `Eq.symm` reference flagged `proof_cont`) gives
  `deps = []`, dropped `cont_or_label: 1`.
- `by simp` closing on `add_zero` (never written) gives `deps = []`.
- Emitted with zero slots each, the violations are `[]`, so the gate reads **1.0**.

**The only ways the gate reads below 1.0:**
- a row whose shard slot count differs from its record (`'T: 1 slots for 0 gold deps'`, which gives **0.0**);
- a `decl_ord` with no key (`'no (module, name) key for decl_ord 99'`);
- `n_examples = 0`.

It is **binary**: one corrupt row among 697,393 reads 0.0, never a fraction.

**Real corroboration.** 843 emitted rows write `Coalgebra.counit` or `Coalgebra.comul`, which are `export`
aliases that `written_matches` drops. Of the first 400, **399 have no slot for the constant**, neither
the alias nor `CoalgebraStruct.*`. For example, row 6080 `Deformation.map_counit_of_mem_wittHom` writes
`congrArg (Coalgebra.counit (R := R) (A := A)) hrs`. All of these ship under 1.0.

**Cause and gates.**
- **Cause.** The lane's roots are the cause.
- **Gates.** `[S43c].sufficiency = 1.0` (`gates.toml:5052`) *is* the tautology, although `[S21]`'s comment
  (`:3334`) describes the intended property, "gold_deps subset of BASE". The non-tautological
  instruments are both weak:
  - the lexer audit gates only FLT and private classes (`rows_outside_base_flt_frac_max = 0.005`, `:5069`),
    and `Coalgebra.counit` is a mathlib constant;
  - the compliance suite is report-only (`:5092`).

  **Nothing would catch a needed constant missing from BASE.**

## L2 · Structure-instance field labels become BASE slots — CONFIRMED-WITH-CORRECTION

**Method.** Three independent inputs:
- **References:** the atlas `ref` table (21.8M rows, source coordinates, `first_piece`).
- **Pointers:** my aligner's exact spans. Target pointers are mapped back to `stmt_source` through the
  inverse of `from_source_with_map`, so newline-separated fields stay visible.
- **Labels:** my lexer's detector. A field label is:
  - inside a `{` whose relative-depth-0 content has `:=` before any `|`;
  - at a field start (after `{`, `,`, `with`, or first on its line);
  - followed on the same line by binder tokens and `:=`;
  - also: fields of a depth-0 `where` block at the block's indentation, the leading field of a
    `where`-declaration's proof, and config options `(occs := …)`.

A first detector (line-start/`,` plus `:=`) had false positives on `∀ τ, HasSum … := by` and on
continuation lines of a `have`. It was replaced after the hand check.

**Figures (all 697,393 rows):**

| | mine | lane |
|---|---:|---:|
| label-only slots (every first-piece ref to the dep is a label) | **38,509 in 11,892 rows** | 34,043 in 10,279 |
| … of which the leading field of a `where` declaration's recorded proof | 2,361 | not detected |
| … of which statement `where`-fields | 3,976 | partly |
| proof pointers on labels | **23,708** (brace newline 20,349 · `where`-first 2,563 · `with` 626 · `{` 140 · `,` 30) | 21,141 (20,344 · — · 626 · 140 · 30) |
| target pointers on labels | **5,772** (`where` 4,094 · brace newline 959 · `{` 420 · `,` 259 · `with` 40) | ≥ 3,374 |
| unpointed gold slots | 11,890 = **11,844** brace/`where` labels + **10** config labels + **34** real `True`/`False` refs + **2** combining-character atoms | 11,888 labels + 2 |

**Why the lane is low.** A `where` declaration's `proof_source` is its **last field**
(`lemma essSurj_of_iso … : EssSurj G where` / proof `mem_essImage Y := …`; row 135830 carries
`map_add f := …` in the statement and `map_smulₛₗ f := …` as the proof). So the proof text has no `where`
for a detector to see.

**The 34 `True`/`False` slots are not labels.** They are genuine references, e.g.
`have hsec : ∀ (i : Fin 2), ⟦True⟧ := fun _ => trivial` and `∀ᶠ _ in 𝓝[>] a, ⟦False⟧ := by`. The build
leaves them unpointed because `_is_binding_before_assign` (`scmd/tok/align.py:380-397`, applied at
`:572-576`) reads `, CONST :=` as a field binding. This is a guard false positive in the
opposite direction from L2.

**Hand checks (all seeded):**
- 40/40 proof and 40/40 target label pointers are genuine field labels.
- 20/20 label-only slots: every first-piece reference to the dep is a label. The concept is otherwise used
  only through field notation (`A₀.lev`, `D.sp`, fp = 0).

**Cause.** The lane's root is the cause:
- `tools/corpus/ilean_occurrences.py:117-119` flags only case alternatives in proofs, and statements get
  **no** label flags at all (`labels=False` at `:97`, `:100`);
- `scmd/data/ilean_deps.py:123-124` keeps the rest as deps.

For pointers, the cause is `align.py:380-397` (only `(`/`{`/`,` + immediate `:=`) and `build.py:564-575`
(no guard in targets).

**Gates.** None. `unpointed_gold_frac` is report-only and is itself the symptom.
`resolved_not_in_deps_other_max = 0` counts references that are *not* deps, and labels are deps.
Compliance is report-only.

## L3 · GAP-M2-032 leaks the premise selection — CONFIRMED-WITH-CORRECTION

**Method.**
- **Pointers:** exact target-pointer spans from my aligner, mapped to `stmt_source` coordinates.
- **Body boundary:** the statement's own value boundary is the first depth-0 `:=` or `where` under my
  comment-aware lexer. A `:=` belonging to a `let`/`letI`/`have`/`haveI` on the same line is skipped,
  because those are bindings **inside** the type.
- **The lane's instrument, for contrast:** a flattened target, no comment handling, each pointer
  approximated as one character.

**Results:**
- **The ledger's 9,432 rows.** 9,390 have a value boundary. **42** do not, so they are false positives of
  the ledger's regex, not 7: autoParams `(h : P := by⏎ tac)`, in-type `haveI … := by⏎`, and one docstring
  code block. **311,866 target pointers** sit after the boundary, in **9,266 rows**; the lane's lower
  bound holds.
- **What "leak" means here.** Most of those pointers label proof text that the target itself carries, and
  the model is not asked to write that text: 147,864 slot occurrences are pointed only in the carried
  body. The leak into what the model *must* generate is narrower. Of the **16,915** slots the remaining
  gold proof points at, **4,740 (28.0%)** are already pointed in the target body, and in **1,008 rows**
  every one of them is.
- **Beyond the regex.** 7,600 more rows have a depth-0 value `:=` (`:= fun τ =>`, `:=⏎ coe_injective <|`,
  proof `by simp`). By seeded hand check, 17 of 18 are genuine carried bodies and 1 is a multi-line
  `let`. There are also 6,355 `where`-rows carrying earlier fields. Together they add **24,552 target
  pointers in 8,998 rows**.
- **A further, uncounted class.** Statements carrying every equation-compiler alternative but the last
  (`| 0 => by …⏎ | n + 1 =>`).

**Cause.** The lane's root, `scmd/data/build.py:564-575`, is where the pointers are placed, and it
places them as designed (every statement reference). The **cause** is upstream, in canon_v9's
statement/proof split: `stmt_source` holds everything but the last `:=`-body, field or alternative.
The regex `:=\s*by\s*\n` in the ledger undercounts it.

**Gates.** None. GAP-M2-032 is an open disclosure, and `target_pointers_min = 1` is a floor.

## T1 · Round trip and pointer placement — CONFIRMED-WITH-CORRECTION

**Method.** `mydec.py` builds `id → piece` from `tokenizer.json`. It concatenates pieces, maps `▁ → ' '`,
strips one lead space, and expands ` ↵<n>` markers with Lean's separator rule. Pointers become
private-use characters before the single decode. A DFS aligner then:
- matches text runs byte-exactly against `target_text` (`_from_source`, the definition) and against
  `proof_source` from my own index;
- lets each pointer consume a dotted suffix of `deps[j]`, optionally with `@`.

This was run on **every row**.

**Results:**
- `ok` 697,393 / 697,393 in both streams; 0 `<unk>` and 0 special ids in content.
- **Target pointers:** 3,528,897 exact-name + 3,137,478 suffix + 582 `@`+suffix + 25 `@`+exact =
  **6,666,982**.
- **Proof pointers:** 4,749,181 + 3,369,662 = **8,118,843**; 34,566 of them sit right after `_root_.`, as designed.
- **Seeded eyeball:** 15/15 rows decode to their reference, with pointers covering `logb`, `Place`,
  `CommRingCat.of`, and so on.

**Correction.** An identifier-boundary check under Lean 4's own identifier rules (`isIdFirst`,
`isIdRest`, `isLetterLike`, written from the spec) finds **61 proof pointers in 42 rows** that consume a
dep-name suffix that is not a reference to it:

| class | pointers | rows | example |
|---|---:|---:|---|
| field notation after `⁻¹.` | 46 | 33 | `u⁻¹.⟦isUnit_units_mul⟧`, `T⁻¹.⟦mulVec⟧` |
| field notation after an FLT identifier | 7 | 1 | `Ē₁.⟦I⟧.comap` |
| leading-dot constructor | 5 | 5 | `.⟦refl⟧` |
| named hole | 3 | 3 | `?⟦log⟧`, `?⟦lift⟧` |

Rendering the canonical name back into any of these breaks the term. The 6 target flags are the
`∫⋯∫⁻_s` notation and are benign.

The string check cannot see this class. It also cannot see the labels lane's ≥55,155 text-rule pointers
on non-references, or L2's 29,480 label pointers: all of these are "written forms" as strings.

**Gates.** None on v5c. `[S4].roundtrip_frac` (`gates.toml:999`) and `[S5].render_exact_frac` (`:1044`)
are mathlib-stage gates, and `[S43c]` declares no `tok.*` row.

## T2 · Whitespace flattening — CONFIRMED-WITH-CORRECTION

**Method.** My lexer's comment spans and a `by`-block rule, both applied to
`strip_attributes(stmt_source)` (exactly what `premise.py:147` flattens). The `by` rule follows Lean's
`sepByIndent`:
- a same-column line is a new tactic;
- a shallower line ends the block;
- flattening therefore changes the parse if the block holds ≥ 2 tactics, or if a dedent (not a closing
  bracket) ended it.

Slot figures are taken over the 622,944 SOURCE-rendered premises, weighted by their 5,275,030 writes.

**Row 16627: confirmed verbatim.** The source is
`{f : F} :⏎ -- TODO: introduce a better coercion …⏎ (map f S).toSubmodule = Submodule.map …`. The target
reads `… {f : F} : -- TODO: … (⟦1⟧ f S).toSubmodule = ⟦2⟧ (⟦3⟧ f) S.toSubmodule`, so three pointers and
the whole conclusion sit inside what a Lean lexer reads as a comment.

**`--` comments:**

| class | targets | slots (distinct / writes) | effect |
|---|---:|---:|---|
| non-leading `--` followed by code | **202** (62 in the statement proper; 140 inside carried proof text) | **260 / 1,635** | the code is pulled **into** the comment: a real hazard for any Lean reader and for a post-flattening comment stripper |
| … followed only by more comments | 5 | 10 / 119 | harmless |
| leading `--` (text starts with a comment) | **144** | **199 / 15,077** | `_from_source`'s name-dropping loop (`premise.py:152-156`) **deletes** the `--`, so the prose becomes bare statement text; nothing is swallowed |

**The lane's `line_swallow`** is "any line comment with text on a later line". It therefore includes the
leading class, and 15,077 of its 15,747 writes (96%) are the second mechanism (e.g. `mul_inv_cancel₀`).

In the 15 seeded swallow targets:
- 6 swallow statement content: 16627; 135759 (binder + conclusion); 30796; 79598; 200508; and 155861,
  where a second leading comment line swallows the whole `lemma`;
- 9 swallow proof text carried by the statement.

**Multi-line `by`:**
- **Targets.** **10,148** carry a `by`⏎ (lane 10,137): **9,832** are real hazards (9,333 sequences, the
  rest dedent-ended) and 316 are benign. Only **180** have a real hazard in the statement proper
  (term-embedded tactic proofs, e.g. `GL.mk'' M (by⏎ rw [Matrix.det_fin_two_of]⏎ norm_num)`). The rest
  sit in proof text the target should not carry at all: GAP-M2-032 bodies, `where` fields and
  equation-compiler alternatives.
- **Slots.** 14,048 distinct premises / 103,137 writes carry a `by`⏎ (lane 14,042 / 103,129), and
  13,516 / 101,788 of them are real hazards.
- **Hand checks.** The sequence, dedent and statement-proper classes are genuine. The "benign"
  multi-line blocks often contain inline `calc` steps (`:= by rw […]⏎ _ = R`) that do break, which is why
  the row-level count uses every `by`.

**Cause.**
- `scmd/data/premise.py:147` is the cause of flattening.
- The leading-comment class is `premise.py:152-156` together with `scmd/lean/verify.py:101-156`, which
  strips only a leading `/--` and `@[…]`.
- The by-hazard population is mostly GAP-M2-032's split.

**Gates.** None. Article 13 was committed after the freeze, on another branch.

## T3 · `<unk>` refusals — CONFIRMED

**Method.** Every candidate block (`is_thm` with a proof) whose ordinal is absent from `prov`: 6,577
blocks. For each, the target (`_from_source`), the proof, and every slot text are built:
- SOURCE from the first record carrying the name and a `pp_type`;
- otherwise HYP from `bank_merged_v5c.jsonl`, last wins, as `load_bank` does.

A character is representable iff it is a single-character vocab entry: BPE with `byte_fallback: false`,
1,459 such entries in ms16k and 1,688 in ms16kv4 (a superset).

**Results:**
- **2,053** blocks carry an unrepresentable character: flt_p2m 1,981, flt_theorems 44, flt_definitions 28,
  **mathlib 0**.
- After my own earlier-refusal attributions (over-K 5, unrenderable 8), **2,040** remain; the build has
  2,038. The other counters reconcile exactly (over-K 5 + 64 = 69; unrenderable 8 + 3,882 + 9
  bank-refused = 3,899). The residual of 2 is Lt/Ly/cross-source/aesop refusals I did not replay.
- **By character:** U+0304 is in **1,577 (77.3%)**, and the only offending character in 1,576. Then
  `Ẑ` 164, `ĵ` 69, `⨳` 67, `ĉ` 49.
- **Slot-only:** **312**.
- **ms16kv4** represents every character of **1,742** blocks.
- **By subject:** RationalLattice **94 / 182 = 51.6%**. P2M GaloisRep 255 / 2,323 = 11.0% (lane 10.6%, a
  different area rule).
- **Hand check:** 15/15 seeded blocks carry exactly the stated characters.

**Cause and gates.**
- **Cause:** ms16k's alphabet, fit on mathlib (`scmd/tok/artifacts/ms16k/CARD.json`). The refusal site,
  `build.py:707-720`, is correct.
- **Gates:** `[S43c].unk_rows_max = 0` (`:5054`) forces the refusal and the accounting identity itemises
  it. Nothing bounds its size or its per-subject selectivity.

## S1 · Cross-boundary exact copies — CONFIRMED-WITH-CORRECTION

**Method.** Per **row** through `prov`, not per name.
- **Membership:** the atlas's per-row split columns; trainable means train on all three splits.
- **Source key:** `target_text` minus the resolved name and a GAP-M2-033 keyword, plus the **exact**
  `proof_source` bytes (the lane collapsed proof whitespace).
- **Model-view key:** my decode of the shard's target (minus the name) and proof, with each pointer
  replaced by the blake2b hash of the slot it points at in *that* row.

**Results:**

| population | exact body + proof | model view | lane |
|---|---:|---:|---:|
| `file` 35,468 | **12,510 (35.27%)** | 11,850 (33.41%) | 12,570 (35.4%) |
| … helpers 21,767 | **12,392 (56.9%)** | 11,748 (54.0%) | 12,447 (57.2%) |
| temporal 5,203 | 86 (1.65%) | 86 | 86 |
| novel_premises 34,926 | 356 (1.02%) | 256 | 359 |
| union 72,733 | **12,939 (17.79%)** | 12,186 (16.75%) | 13,002 (17.9%) |

**Hand check.** In 15 seeded `file` pairs, all proofs are byte-identical (up to 3,742 characters) and
14/15 are model-identical. **744** source-identical `file` copies point at slots whose content differs,
i.e. problem-local constants that share a short name.

**Cross-library.**
- My MinHash search on the build's name-prefixed basis reproduces **11 mathlib pairs exactly** (9
  flt_p2m, 2 flt_definitions; 6 mathlib names).
- Name-free, it finds 5,047 pairs over 389 mathlib names, inflated because the shingler drops binders and
  numerals.
- Byte-identical bodies give **55 mathlib rows**, 9 of them with an identical proof. About half are
  genuine FLT restatements (`Complex.re_le_norm`, `Int.units_mul_self`, `Nat.two_dvd_mul_sub_one` as
  `two_dvd_mul_pred`); the rest are short-statement coincidences (`: p ≠ 0`, `: Continuous e`).
- The "negligible" conclusion holds. The count 11 is set by the instrument.

**Cause.**
- The split unit is the file: `scmd/data/splits.py:192-198`, via `seed0_split`.
- Nothing groups copies: `build_examples` emits every block.

**Gates.**
- `[S21].near_dup_frac_max = 0.005` (`gates.toml:3336`) reads RED at 0.345, but the freeze carries it
  report-only (GAP-M2-029), and it misses exact copies (S3).
- `frozen_eval_population_leak_max = 0` is name-exact.

Nothing refuses a v5c run on this.

## S2 · `novel_premises` is an alphabetical slice — CONFIRMED, both corpora

**Code.** At `scmd/data/splits.py:546-553`:
- `rarity = (min count, name)`;
- `eligible` requires `any(counts[p] == 1)`;
- no `key` is passed (`cli.py:2525`).

So the first sort key is 1 for **every** eligible theorem **by construction**, and the test side is the
first `len // 20` eligible names in Python `str` order: uppercase A–Z, then lowercase, then Greek. The
docstring's "the ones the training set can most afford to lose" is vacuous. The code is identical at
`86ec885` (S6, 2026-07-31).

**v5c.** My eligibility is computed from `deps_ilean_v5c.jsonl`, unioned over modules per name.
- It gives **223,489 eligible from 671,131 premises**, matching the shard's own basis string, with
  `min_count = {1: 223,489}`.
- The test side equals the first **34,716** eligible names (symmetric difference **0**):
  `ADEInequality.admissible_E6` … `LinearMap.toMvPolynomial_constantCoeff`. The first eligible train name
  is `LinearMap.toMvPolynomial_eval_eq_apply`.
- Initial letters run A–L only.
- Rows by role: shims **15,610** (53.8% of 29,018), library 17,135, definitions 1,657, helpers 524,
  **solutions 0** (`P2MW.*` sorts after the cut).

**corpus_v2** (the population R4's condition 3 was read on). Eligibility is from
`corpus/deps_v3/deps.jsonl`, name-keyed, last wins.
- It reproduces the shard's basis string **exactly**: **40,045 eligible from 105,567 premises**,
  min count 1 for all.
- The test side equals the first **9,641** eligible names (symmetric difference **0**):
  `ADEInequality.Admissible.one_lt_sumInv` … `Equiv.optionCongr_one`. The first eligible train name is
  `Equiv.piCongr'_symm_apply_symm_apply`.
- **Initial letters: A 2,320 · B 327 · C 5,716 · D 579 · E 699, and nothing else.**
- Namespaces: `CategoryTheory` 3,241 (33.6%), `AlgebraicGeometry` 700, `Algebra` 389, `Complex` 368.
- 23,708 lowercase-initial (root-namespace) names could never be held out.
- `heldout600` has 248 names in the slice; `pinned200` has 8.

**Gates.** `[S6]`/`[S21] novel_premises_test_frac` (`gates.toml:1143`) and `novel_premise_violations = 0`
are both properties a lexicographic slice satisfies. Nothing can fail on it.

## S3 · The near-dup instrument compares name-prefixed statements — CONFIRMED

**Code.**
- `scmd/data/cli.py:2505` sets `statements[name] = target_text(d)`.
- That goes through `build.py:329-330` to `premise.py:158-159`, which returns `f"{name} {rest}"`.
- `shingles`' docstring (`splits.py:613-616`) says to pass the body.
- `_TOKEN` (`splits.py:577`) keeps a dotted name as **one** token and drops bare numerals, so identical
  bodies under different names share all but one 3-gram: J = (m−1)/(m+1), which is below 0.9 for m < 19.
- The same `statements` dict feeds `cross_source_duplicates` (`cli.py:2564`).

**Method.** MinHash-LSH (128 hashes, 32 bands of 4) with exact Jaccard verification, plus an
exact-equality index (J ≥ 0.9 with a set under 9 forces equality). Shingles come from the build's own
`shingles`. Statements follow the build's rule: the first block per emitted name, with cross-library
losers skipped.

**Validation.** The name-prefixed basis gives **12,213 / 12 / 15,099**, equal to the build's three rows to
the unit.

**Name removed:**
- file **16,340** (0.4616; lane 16,356);
- temporal **178** (0.0342; lane 178);
- novel 15,770 (0.4543).

**Exact copies the build instrument does not flag** (test names with a byte-identical body **and** proof
on their own split's train side):
- `file` **3,406 of 12,488** (lane 3,412 / 12,542);
- temporal **78 of 87** (e.g. `CommHopfAlgCat.hom_comp`, `CategoryTheory.Mon.forget_η`);
- novel 135 of 268.

**Hand check.** In 15 seeded missed pairs, J_body = 1.000 and J_with_name = 0.600–0.895, with m = 4–18,
exactly the (m−1)/(m+1) ceiling. **219,151 statements (31.6%)** have m < 19.

**Gates.** None checks the basis. The unit test pins bodies (`tests/unit/test_data_splits.py:176-183`)
and cannot see the call site.

---

## What the lanes got wrong or missed

**Labels lane:**
1. **It missed the `where`-declaration last-field class.** A `where` declaration's recorded
   `proof_source` is its **last field**, so its leading label has no `where` in the proof text. That is
   2,563 label pointers and 2,361 label-only slots; with statement `where`-fields, the corrected totals
   are 38,509 slots in 11,892 rows and 5,772 target label pointers.
2. **The build's label guard also misfires in the other direction.** 34 unpointed slots are real
   `True`/`False` references (`∀ i, True := …`). `_is_binding_before_assign` treats `, CONST :=` as a
   field binding. The lane's detector shares the same `,` + `:=` reading and filed them as labels.
3. **The GAP-M2-032 regex is both over- and under-inclusive.** It has 42 false positives (the lane says
   7), and it misses the same defect in ≥7,600 `:=`-body rows, in `where`-rows and in equation-compiler
   statements. "Leaks the premise selection" overstates it: 28% of the remaining proof's slots are
   pre-pointed, not the 287,789 pointers wholesale.
4. **L1 is right but understated.** Real rows **write** a constant with no slot (399 of 400
   `Coalgebra.counit`/`comul` writers), not only rows that reach constants via automation. Also: the
   gate is binary, not a fraction.

**Tokenization lane:**
5. **T1's "every pointer on the written name" is a string property.** 61 proof pointers (42 rows) sit on
   field notation after `⁻¹.`, `.refl` constructors and `?holes`. No lane instrument checks identifier
   boundaries.
6. **T2's `--` class merges two mechanisms.** 96% of the 15,747 slot writes and 144 of the 339 targets are
   leading comments, where the marker is **deleted** and nothing is swallowed. Real swallows are 202
   targets and 1,635 writes.
7. **T2's by-block count is right, but the reading needs a qualifier.** 97% are real parse hazards, yet
   ~98% of those are in proof text the target should not carry. Only 180 statements have a
   flattening-broken tactic term of their own.

**Splits lane:**
8. **S1's headline survives a stricter key.** With exact proof bytes and a model view that includes slot
   contents, 11,850 `file` rows (33.4%) are identical *to the model*; 744 source copies differ in slot
   content.
9. **"11 mathlib pairs" is exactly right for the build's instrument, but instrument-bound.** 55 mathlib
   rows have a byte-identical FLT statement body.
10. **S3's file counterfactual is 16,340 by my search against the lane's 16,356.** The difference is
    immaterial (0.462 both); temporal 178 matches exactly.

**Cross-cutting:**
11. **The CONTEXT is wrong on ordinals.** `canon_v9/records.jsonl` is 8.7 GB and 68,440 lines (one line
    per module), not an append log. My ordinal join confirms the `decl_ord` semantics are unaffected: 0
    mismatches.

## Instruments (all in `/data/scmd/scratch/v5c-review/tmp/verify_lanes_B/`)

| script | what | wall |
|---|---|---|
| `idx.py` | records index; ordinals in file order; first-pp_type type table | 9 s |
| `mydec.py`, `t1_align.py`, `t1_boundary2.py` | independent decoder, full-population alignment, Lean-rule boundary classes | 32 s + 1 min |
| `leanlex.py` | lexer: field labels, comment spans, body boundary, `sepByIndent` by-block hazards | — |
| `l2_labels.py` (v3 output `l2_labels_v3.json`) | L2 over the atlas `ref` table and my spans | 31 s |
| `l3_proof_in_target.py` (`l3b_rows.npy`) | L3 exact spans, body boundary | 12 s |
| `t2_flatten.py`, `t2_by.py` | T2 comment and by-block census, targets and slots | 23 s + 12 s |
| `t3_unk.py` | T3 refusal census from alphabets | 9 s |
| `s1_twins.py`, `s1_xsource.py` | S1 row-keyed source and model-view keys; cross-source MinHash | 27 s + 2 min |
| `s2_novel.py` | S2 eligibility for v5c and corpus_v2 | 8 s |
| `s3_minhash.py` | S3 MinHash-LSH, basis A/B, per split | 2 min |
| `handcheck_T1_T3_S1_S3.txt` | seeded hand checks (15 each) | — |

Peak RSS stayed at or below 8.5 GB (the two MinHash passes); every other pass stayed under 5.3 GB.
