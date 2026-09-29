# verify_slots — adversarial verification of five slot claims on corpus_v5c

node1, 2026-09-28. Subject: `/data/scmd/shards/corpus_v5c`, corpus_id `d8edcd7502f2560e…`. Code under
test: the v5c worktree, branch `corpus/v5c-premise-boundary` @ `0fc3df9`. It has no `scmd/` diff from
the build commit `508d056`, and `scmd/lean/extract.py` is unchanged from the records' `code_sha`
`379adedd`. All figures below are `[d]`, derived by me on node1. None is an `[m]` of the project.

## Method, and why the figures can be trusted

- **Inputs match the manifest.** sha256: records `c9e9691d…`, deps `99933027…`, bank `d1304f85…`. All
  three equal `manifest.extra.{records_sha, deps_sha, hyp_bank_sha}`.
- **I wrote my own code.** The index, the records join, the head lexer, the binder parsers, the
  body/dangle scanners, the scope replay and the shim analysis are all mine. I read the reviewers'
  scripts only to learn their definitions. None of their scripts was run.
- **The build's own functions were used for one thing only:** to prove that my join reproduces the
  shard. `premise_rest` and `encode_continuation` were applied to my first-record-with-pp_type join
  (and to the bank, with `load_bank`'s last-row-wins rule). They reproduce the shard's tokens id for
  id for all **671,070 of 671,070** distinct premises: 622,944 from records and 48,126 from the bank.
- **The "append log" has no superseded module lines.** `canon_v9/records.jsonl` holds 68,440 lines
  for 68,440 distinct modules and 849,937 declarations. `CANON.json`'s 76,826 lines / 8,248
  superseded describe a pre-canonical state. So "the FIRST record carrying the name" only matters
  when one name is declared in several modules; item 2 of the last section covers that case.
- **Slots are per premise.** Every one of the 7,581,162 slot occurrences is byte-identical to the
  first occurrence of its premise. The slot layout tiles every row exactly, and every row's deps
  length equals its slot count.
- **The Article 13 instrument is the audit's own function.** `comment_spans` was copied verbatim
  from `corpus/constitution@463377e` (`scmd/data/compliance.py:199-293`). My copy reproduces the
  committed figures exactly:
  - 21,829 slot occurrences, 411 distinct token sequences, 20,797 rows with a slot comment;
  - target 271, proof 1,924, and 22,714 rows with any comment.
- **Scratch.** Scripts are `s1…s12` in `/data/scmd/scratch/v5c-review/tmp/verify_slots/`, and every
  JSON cited here sits beside them. The full chain runs in about 6 minutes, at a peak of about 5 GB.

## Verdicts

| # | claim | verdict | my figure | precision (hand, seeded) |
|---|---|---|---|---|
| 1 | eaten comment markers in slots | **CONFIRMED-WITH-CORRECTION** | 15,219 occ / 13,291 rows / 210 premises; of these, 13,624 occ (11,854 rows, 129 premises) are invisible to Article 13's lexer. **Corrected Article 13 slot figure: 35,453 occ** (540 premises), 31,865 rows | 40/40 hand (20 uniform + 20 occurrence-weighted); the mechanism holds for 210/210 premises. The reviewer's detector: 94.2% precision and 99.7% recall by occurrence |
| 2 | type declarations filed under an auxiliary's name | **CONFIRMED** (reviewer 05, exact) · **CONFIRMED-WITH-CORRECTION** (reviewer 03's sample rates) | 719 / 5,336 own-named; 4,617 (86.5%) under `.rec/.recOn/.mk/.casesOn/.noConfusion/…`. Population rates: structures 393/2,975, classes 261/2,012 (not 43/636 and 41/386). Consequence: 3,239 cited types become bank types, 851,323 occ (11.2%) in 324,685 rows (46.6%) | 25/25 records classified correctly; the reviewer's named examples verified |
| 3 | section `variable`s dropped | **CONFIRMED-WITH-CORRECTION**: every figure is a lower bound of one fact measured at a different scope | targets: 504,187 (72.3%) omit a named binder, 414,526 (59.4%) omit instance binders. Slots: 75.5% of record-rendered occ (52.5% of all), 90.6% of rows. Explicit binders only: 1,471,522 occ (19.4% of all) | 25 targets + 25 slot occurrences + 15 explicit-binder slots read in the `.lean` file, **65/65** bound by an in-scope `variable`. Scope replay: targets 400/400, slots 400/400, explicit targets 399/400, explicit slots 400/400 |
| 4 | body/proof text in slots (three definitions) | **CONFIRMED**: all three reproduce exactly. **WITH CORRECTION** for population false positives | (a) 468,163 / 271,158; (b) 142,096 / 108,195 → 133,074 / 103,975 after FPs; (c) 126,603 / 102,798 → 122,472 / 100,239 after FPs | (a) 20/20 · (b) 18/20 · (c) 19/20 |
| 5 | theorem-shim `.solution` slot cut at Lp | **CONFIRMED-WITH-CORRECTION** | 13,634 truncated (46.99% of 29,017), not 13,672: 38 slots are exactly 248 tokens and uncut. The conclusion is lost in **12,787 (44.1%)**; 847 lose only proof text | 18/18 hand, plus 4 edge cases inspected (2 reclassified) |

---

## Claim 1 — comments whose marker the renderer ate

### Mechanism, confirmed from the source side
- **`strip_attributes` stops at the first comment.** At `scmd/lean/verify.py:124-156` it strips only
  `/--…-/` (`:129-134`) and `@[…]` (`:135-156`). Any other head, a `--` line comment or a `/- -/`
  block comment, returns at `:136`.
- **`_from_source` then eats the marker as the name.** In `scmd/data/premise.py:147-159` it flattens
  whitespace (`:147`) and fails every `_KEYWORDS` match (`:148-151`). It then drops the first
  whitespace token as "the written name" (`:152-156`), and that token is the `--`, or `--@` in
  `--@[simps]`.
- **Called from both streams.** Slots go through `scmd/data/build.py:654`. Targets go through
  `target_text` at `build.py:322-330`.

My head lexer walks each premise's `stmt_source` over doc comments, attributes, `--` and `/- -/`, as
Lean does. It flags a premise when the first head element that is neither a doc comment nor an
attribute is a comment:
- 210 premises: 199 line comments and 11 block comments;
- **15,219 slot occurrences in 13,291 rows**.

The decoded shard slot begins with the comment's words in 207 of the 210. The other 3 are `--@[…]`,
where the drop stops at `[` and the slot begins `[nolint …]` or `[simps! …]`. So the mechanism holds
in 210 of 210.

### Which of these the audit can see
- **81 premises (1,595 occ)** still hold a later marker: a second `--` line, or a `/-- … -/` inside an
  `@[to_additive …]` that followed the comment. These are already inside the 21,829.
- **129 premises (13,624 occ, 11,854 rows) have no marker left.** `comment_spans` returns `[]` on
  them.

**Corrected Article 13 slot figure: 21,829 + 13,624 = 35,453 of 7,581,162 slot occurrences** (540
distinct premises, 539 distinct token sequences). Rows with a slot comment: **31,865** (was 20,797).

### The same defect in targets, which the reviewers did not count
- `target_text` renders through the same `_from_source`, so **152 targets** start, after the row's own
  name, with comment prose whose marker is gone. **139** of them are invisible to the audit.
- Example, `SeparationQuotient.mk_zpow`: `mk_zpow \`mk_zsmul\` is not a \`simp\` lemma because we have
  \`mk_smul\` theorem mk_zpow …`.
- Article 13's target figure becomes **410** (was 271).
- Rows with any comment text become **33,837 (4.85%)** (was 22,714).

### The reviewer's figures
- **Reproduced exactly.** I re-implemented reviewer 01's detector from its docstring: the slot's first
  word is a letter-word that is not a declaration keyword. It gives 16,108 occ, 14,167 rows and
  14,520 with no marker, exactly.
- **But the detector is not the mechanism.** By occurrence it has 94.2% precision and 99.7% recall.
- **939 false-positive occurrences.** None of them is a comment:
  - `FunLike` (561), whose slot `F α β` is the untyped binders of `abbrev FunLike F α β`;
  - `ExpChar` (317), where `class inductive` leaves `inductive` to be eaten as the name, so the real
    name `ExpChar` leaks into the slot;
  - `CategoryTheory.Functor.IsHomLift` (48), `HasSmallInductiveDimensionLT` (9), and 4 others.
- **50 missed occurrences:** comments that begin with `@[`, `[` or a backtick, such as
  `Fin.cycleIcc` and `plusPlusAdjunction`.

### Hand check
I read 20 uniform distinct premises (seed 20260928). All 20 are true positives: comment prose,
then the keyword, then the real written name.

| premise | occ | audit sees it | slot begins |
|---|---:|---|---|
| `MulOpposite.unop` | 186 | no | `implicit-reducible so that \`op_star\` can be \`rfl\` def unop : αᵐᵒᵖ → α` |
| `map_mem_nonunits_iff` | 22 | no | `High priority shortcut lemma theorem map_mem_nonunits_iff [Monoid α] …` |
| `UniformSpace.metricSpace` | 1 | no | `see note [reducible non-instances] protected noncomputable abbrev Unif…` |
| `Order.coheight_bot_eq_krullDim` | 2 | no | `not as useful as a simp lemma as it looks, due to the coe on the left lemma …` |
| `ModuleCat.restrictCoextendScalarsAdj` | 3 | no | `@[simps] Porting note: not in normal form and not used def …`. The first-word detector misses this one |
| `Con.mrange_mk'` | 1 | no | `Porting note (https://github.com/…/11036): removed dot notation theorem …` |
| `MulOpposite.op` | 470 | yes (docstring inside the attribute) | `implicit-reducible so that … @[to_additive /-- … -/, implicit_reducible] def op …` |
| `MeasureTheory.spanningSets` | 61 | yes (second `--`) | `Note: \`Set\` has no computational content … -- See https://… noncomputable def spanningSets …` |
| …plus 12 more, all true positives | | | (`claim1.json` → `sample_uniform_premises`) |

The occurrence-weighted draw also gives 20/20 true positives, 19 of them invisible to the audit:
- `mul_inv_cancel₀` ×8 and `inv_mul_cancel₀` ×6;
- `Subalgebra.toSubmodule` ×2;
- `inv_mul_cancel_right₀`, `map_mem_nonunits_iff`, `CostructuredArrow` and
  `pseudoMetrizableSpaceUniformity`, once each.

`inv_mul_cancel₀`'s slot also carries its whole `:= calc …` proof (claim 4).

- **Gate:** none. Nothing in `[S43c]` (`config/gates.toml:5022-5093`) reads slot text.
  - Article 13's test postdates the freeze, is lexer-based, and cannot see these by construction.
  - The compliance suite is `compliance_report_only = true` (`:5092`).

---

## Claim 2 — type declarations filed under an auxiliary's name

### Mechanism
1. **The join keeps only the last decl per selection range.** `scmd/lean/extract.py:567` builds
   `by_sel = {m.sel: m for m in module_decls}`. A structure, class or inductive shares its declId
   selection range with its auxiliaries (`.rec`, `.recOn`, `.casesOn`, `.mk`, `.noConfusion`,
   `.ctorElim`, …), so the last one wins.
2. **The type's own syntax root takes that auxiliary's name and type.** `:664` looks the root up, and
   `:686` takes its `full_name` and `pp_type`. The result is a hybrid record: the auxiliary's name
   and elaborated type, beside the type's source text. For example, `Normalizes.recOn`'s `pp_type`
   carries `motive`.
3. **The type's own name then has no record.** `premise_universe` is name-keyed
   (`scmd/data/cli.py:179-180`), so the slot falls to the bank at `scmd/data/build.py:537` and `:661`.

### Figures
Population: every decl with keyword structure, class or inductive (5,336). There are no superseded
lines: the 68,440 lines hold 68,440 distinct modules.

| keyword | records | own-named | under an auxiliary |
|---|---:|---:|---:|
| structure | 2,975 | 393 (13.2%) | 2,582 |
| class | 2,012 | 261 (13.0%) | 1,751 |
| inductive | 349 | 65 (18.6%) | 284 |
| **total** | **5,336** | **719 (13.5%)** | **4,617 (86.5%)** |

Auxiliary suffixes: `recOn` 1,235 · `rec` 1,102 · `mk` 808 · `casesOn` 712 · `noConfusion` 354 ·
`mk.noConfusion` 340 · `ctorElim` 51 · `below` 10 · `brecOn` 5.

- **Reviewer 05's figures reproduce exactly.** So do the three named examples: `PosNum` is filed as
  `PosNum.rec`, `NoncompactSpace` as `NoncompactSpace.recOn`, and `RelEffCartierDiv` as
  `AlgebraicGeometry.RelEffCartierDiv.rec`.
- **More examples:**
  - `Field` → `Field.mk`;
  - `CommRing` → `CommRing.mk.noConfusion`;
  - `Subgroup` → `Subgroup.mk`;
  - `Polynomial` → `Polynomial.rec`;
  - `Finset` → `Finset.recOn`;
  - `Algebra` → `Algebra.recOn`.
- **Reviewer 03's sample rates are corrected.** They reported 43/636 = 6.8% for structures and
  41/386 = 10.6% for classes. The population rates are 13.2% and 13.0%. In 1,000 simulated
  1-in-5-file samples of the population, the structure rate never drops below 8.4%. Their 6.8%
  therefore comes from a different counting method, not from sampling noise.

### Consequence in the corpus
| cited type names (3,755) | premises | slot occurrences | rows |
|---|---:|---:|---:|
| no own-named record, so the slot is a **bank type** | 3,239 | **851,323 (11.2% of all)** | **324,685 (46.6%)** |
| own-named record, but the slot is **empty** | 180 | 25,979 | 25,106 |
| own-named record, non-empty slot | 336 | 54,521 | 49,043 |

- **Top bank types:**
  - `Field` 52,558 and `CommRing` 47,601, both `: Type u_1 → Type u_1`;
  - `Algebra` 41,898, `Fact` 33,035, `Scheme` 28,412 and `Finset` 26,197.
- **Auxiliaries render the type's source.** 55 cited auxiliary names (146 occ) show the type's source
  or an empty slot. Examples: `Subgroup.mk` → `''`, and `IsDiscreteValuationRing.mk` → the class
  header.

**Hand check.** 25 random type records (seed 20260928): 23 are filed under an auxiliary and 2 are
own-named. The classification is right in 25/25, and every auxiliary record is a hybrid.

**Counterfactual the reviewers missed: fixing `by_sel` alone would make half of this worse.**
- Of the 3,239 bank-rendered types, 907 (419,278 occ) have a `stmt_source` that is **only the
  docstring**. They would render EMPTY under their own name.
- The cause is `extract.py:651-653`. The `structure`/`class` command node starts after the docstring
  (`ca > a`) and is flush with the end, so it becomes "the value". The same mechanism gives
  `IntermediateField` (own-named) its empty slot.
- The two defects must be fixed together.

**Gate:** none. `sufficiency = 1.0` (`gates.toml:5052`) is satisfied by any slot, whether bank-typed
or empty.

---

## Claim 3 — section `variable`s dropped

### Mechanism
- **The source text never contains section `variable`s.** `stmt_source` is the declaration's own
  source text (`scmd/lean/extract.py:688-705`), so no section binder is in it.
- **Both streams render that text verbatim.** SOURCE rendering keeps it as written
  (`scmd/data/premise.py:147-159`), for slots (`build.py:654`) and for targets (`build.py:322-330`).
- **The elaborated type is dropped.** `pp_type` carries the full telescope, but SOURCE style throws it
  away.

### My measurement
- **Parsers.** Mine read the `pp_type` telescope in **both** printed forms, `∀ … ,` and
  `(x : T) → …`. On the source side they read the binders before the top-level `:`, plus the binders
  that the type part re-opens (`∀`-groups, bare and predicate binders, and Pi arrows).
- **Two parser bugs, found by the hand check and fixed.** Anonymous hypotheses `(∀ …, P) →` were read
  as binder names, and `∀ᶠ`/`∀ᵐ` were read as `∀`.
- **Exclusions.** Hybrid records from claim 2 (57 premises) and 187 unparseable sources.

| definition | targets (rows of 697,393) | slots: occ | % of all 7,581,162 | % of 5,275,030 record-rendered | rows |
|---|---:|---:|---:|---:|---:|
| **EXPL**: an explicit `(x : T)` omitted (the lead's scope) | 221,910 (31.8%) | 1,471,522 | 19.4% | 27.9% | 412,756 (59.2%) |
| **NAMED**: any named binder omitted: explicit, implicit, strict, or a user-named instance binder | **504,187 (72.3%)** | **3,983,480** | 52.5% | **75.5%** | **631,996 (90.6%)** |
| NAMED, restricted to `pp_type` printed with a leading `∀` (reviewer 06's parser) | 504,187 | 2,230,641 | 29.4% | 42.3% | 521,306 (74.75%) |
| **INST**: more instance binders in `pp_type` than the source writes | 414,526 (59.4%) | 3,351,493 | 44.2% | 63.5% | 587,753 (84.3%) |
| ANY (NAMED or INST) | 504,322 (72.3%) | 3,983,917 | 52.6% | 75.5% | 632,007 (90.6%) |

### Reconciliation
The reviewers are measuring one fact under three scopes.
- **Reviewer 06's slot figure is theorem-shaped types only.** Their 2,133,017 = 40.4% of
  record-rendered occurrences (74.2% of rows) counts NAMED binders, but their telescope parser only
  starts on a `pp_type` beginning with `∀`. Every `def`, `abbrev`, `instance` or `structure` type
  prints in arrow form and is never flagged. Their source side also reads `∀ᶠ`/`∀ᵐ` as a binder `∀`
  and grabs every identifier up to the comma, which can only under-count. Restricted to the same
  scope, my reproduction is 2,230,641 (42.3%, 74.75% of rows). With arrow forms included, the true
  rate is 75.5%. (Target rows are all theorem, lemma or instance, and none of the 13,940 whose
  `pp_type` has no leading `∀` has a binder to omit. That is why NAMED and its `∀`-only restriction
  coincide for targets.)
- **Reviewer 06's target figures hold:** 497,007 against my 504,187, and 414,532 against my 414,526
  on the instance count.
- **The lead's 1,253,865 (16.5%) differs on two axes:**
  - it counts explicit binders only;
  - its denominator includes the 2,306,132 bank occurrences, which can never be flagged.

  My EXPL on the same axes is 1,471,522 (19.4%). That is higher: the lead flagged 166,808 premises
  where I flag 209,345, and the lead's own note says its parse is a lower bound.
- **Which class matters most.** Only EXPL changes the arity the model must use (`XA` is shown as
  `: Scheme` but used as `XA c A`). NAMED and INST leave free variables and hidden typeclass
  assumptions in the slot.

### Precision, checked in the `.lean` file
**By hand.** For each flagged declaration I read the file up to the declaration and found the
`variable` binding every omitted name. **65/65** were confirmed:
- 25 targets and 25 slot occurrences, seed 20260928;
- 15 explicit-only slots.

The target sample was read before I fixed my parser. Every row was a true positive, but two rows'
name lists (`algHom_ext_gen`, `P2mWs11LT.main`) also carried junk tokens from an anonymous hypothesis
beside their real variables (`Γ`; `k G f`). The census above is after the fix. The final draws are
listed in `claim3_hand.json`.

Three of them, read by eye in the file:
- `mul_eq_zero` ← `variable [NoZeroDivisors M₀] {a b : M₀}`, `GroupWithZero/Defs.lean:299`;
- `lt_of_le_of_lt` ← `variable [Preorder α] {a b c : α}`, `Order/Defs/PartialOrder.lean:61`;
- `Set.EqOn` ← `variable {α : Type u} {β : Type v}`, `Data/Set/Operations.lean:75`.

**By an automated scope replay** (section/namespace/`end`, and `variable` blocks), on 400 seeded
flagged declarations per population:
- NAMED targets 400/400, NAMED slots 400/400;
- EXPL targets 398/400. Of the two misses, one is a true `variable` that the replay mis-scoped
  (`tate_finite_free`, `variable (p : ℕ) [hpF : Fact p.Prime]` at line 106). The other is the only
  false positive: pp renamed the source's explicit `(inst : …)` to `inst_1` (`Finset.sym2_univ`);
- EXPL slots 400/400.

**Gate:** none. `[S43c]` itself records, at `gates.toml:5086`, that the compliance suite "cannot see
section `variable` binders". There it is treated as a false-positive source in the instrument, never
as the data defect it also is.

---

## Claim 4 — body or proof text in slots (three definitions)

### Mechanism
- **The value split picks the wrong node.** `scmd/lean/extract.py:651-656` takes the value node to be
  the earliest node flush with the declaration's end. It then overrides that with **any** `byTactic`
  flush with the end.
- **So `value_start` lands inside the value.** It falls on the last calc step's `by`, the last
  structure-instance field, the last `deriving` class, or an argument after `<|`.
- **The statement then carries value text.** `stmt_source = source[a:value_start]` (`:688-701`)
  carries `:= calc …`, `where f := …`, or `… deriving A,`.
- **The renderer keeps all of it.** `_from_source` keeps everything after the name
  (`premise.py:152-159`).

### Figures
Each definition was re-implemented from its stated rule and measured on the untruncated rendering
(the reviewers' text) and on the shard's decoded tokens (what the model sees).

| definition | reviewer figure | mine, untruncated, record-rendered | mine, shown tokens | hand precision | population false-positive class → corrected |
|---|---|---|---|---|---|
| **(a) reviewer 03**: a depth-0 `:=` OR a standalone `where`, anywhere | 468,163 / 271,158 rows (38.9%) | **468,163 / 271,158**, exact | 464,228 / 271,023 | **20/20** | statement-level `let`/`letI`/`have :=`, ≤ 9,050 occ → 455,180 / 268,990 shown. It also includes 33,688 occ of class/structure **field lists** (`where` of a type declaration), which are a concept's structure rather than a leaked body. Without them: 421,492 / 255,795 |
| **(b) reviewer 06**: a depth-0 `:=` before the first `where` | 142,096 / 108,195 | **142,096 / 108,195**, exact | 138,211 / 107,362 | **18/20** | the 2 FPs are `letI := …` inside the STATEMENT (`AlgebraicCurve.isIntegral_along`, `…exists_linearEquiv_kaehlerSections…`); population 9,022 record occ → **133,074 / 103,975** (129,161 shown) |
| **(c) reviewer 06**: the rendering ends with `:`, `<\|`, `deriving`, `,` or `\|` | 126,603 / 102,798 | **126,603 / 102,798**, exact | 132,004 / 104,473 (+4,947 from Lp cuts) | **19/20** | the `\|` class is absolute value `\|x\|` (`Real.norm_eq_abs … = \|r\|`): 4,131 record occ, and all 3,151 bank ones → **122,472 / 100,239** |

- **By keyword, definition (b)** (shown text): theorem 65,600, def 65,004, lemma 6,973, abbrev 355,
  instance 247.
- **By end token, definition (c):** `,` 65,599 · `:` 30,848 · `<|` 22,177 · `|` 7,282 (almost all
  false positives) · `deriving` 3,848.

**Hand-check examples.**
- **True positives:**
  - `NumberField.AdeleRing … := InfiniteAdeleRing K × FiniteAdeleRing R K deriving CommRing,
    TopologicalSpace, IsTopologicalRing,`;
  - `Ideal.mem_span_singleton … := mem_span_singleton'.trans <| exists_congr fun _ =>`;
  - `RingHom.id … where toFun x := x map_zero' := rfl …`;
  - `Submodule … : Type v extends AddSubmonoid M,`;
  - `BorelSpace … where /-- The measurable sets are … -/ measurable_eq :` (a field docstring as
    well).
- **False positive:** `Real.norm_eq_abs (r : ℝ) : ‖r‖ = |r|`.

**Gate:** none.

---

## Claim 5 — the theorem-shim's solution slot, cut at Lp

### Mechanism
`scmd/data/build.py:696-702` truncates a slot's rest **by prefix** to `lp − name_lp = 248` tokens. The
`.solution` statements the shims cite are long: the capped ones measure p10 287, median 580, p90
2,676 and max 27,415 tokens untruncated. So the cut keeps the binders and drops what follows.

### Figures
- **Scope.** 29,018 shim rows; 29,017 carry a `.solution` slot.
- **13,672 counts a length, not a cut.** It is the number of `.solution` slots with **length == 248**.
  Of those, **38 are exactly 248 tokens long and not truncated**. The truncated count is **13,634
  (46.99%)**.
- **Where the cut falls**, in tokens, against the depth-0 `:` and the first `:=` that is a body (a
  statement-level `let`/`haveI` excluded):

| where the cut falls | shim rows |
|---|---:|
| before the conclusion's `:`, so the **whole conclusion is lost** | 8,288 |
| inside the conclusion, so **its tail is lost** | 4,499 |
| after the complete statement, inside **proof text the rendering should not carry** (claim 4's mechanism) | 847 |

"Loses the conclusion" is true of **12,787 rows (44.1% of shim rows)**.

- **"The single cited slot" needs a correction.** The *proof's* only pointer is the solution, but
  BASE is not one slot. Shim rows have median 14 slots (mean 18.8, max 146), and only 20 have exactly
  one. 1,514 further capped slots in shim rows are non-solution premises.
- **Mitigation, stated with the same rigour.** The shim's TARGET carries the full statement: targets
  are not Lp-bound (Lt = 8192). The conclusion is therefore missing from the slot, not from the row.

### Hand check
- **18 random cut slots** (seed 20260928), cut text read beside the untruncated rendering. All 18 are
  consistent with their class; for example, row 686138's slot ends `… ∣ (q - 1) / 2 ∧ Nat.gcd`.
- **4 "body-only" cases inspected.** Two turned out to be `: let α … :=` and `: haveI … :=` inside
  the statement. The class rule was corrected: 1,077 became 847.

### Gate
None in `[S43c]`.
- `premise_under_lp_frac_min = 0.90` exists only in `[S6.thresholds]` (`gates.toml:1095`) and
  `[S8b.thresholds]` (`:1937`).
- `[S21]` requires `premise.under_lp_frac` (`:3298`) but sets no bound on it.
- Even applied, it would pass: v5c's distinct-premise under-Lp rate is 0.9318, since 45,774 of
  671,070 premises are cut (76,913 occurrences, 1.01%). A universe-level rate cannot see that 47% of
  one role's gold premise is cut.

---

## What the reviewers missed

1. **The eaten-marker defect also hits targets.** 152 rows, 139 of them invisible to Article 13; see
   claim 1. The corrected Article 13 row figure is 33,837, not 22,714.
2. **A slot can show another module's declaration.** Slots are chosen by *name*
   (`cli.py:174-180`), while BASE is chosen by *(module, name)*.
   - 542 cited names are declared in two or more modules.
   - In **3,659 slot occurrences (464 premises, 2,944 rows)**, the row's own module declares the
     name, but the slot was rendered from another module's record. 3,652 of these are `private`.
   - 3,264 of them are word-for-word identical P2M copies, so the content is harmless.
   - **395 occurrences (52 premises) show a different statement.** Example: `Real.b_pos` in
     `…Log.Base` is `private theorem b_pos : 0 < b`, but its slot shows `OfDigits`'s
     `private lemma b_pos {b : ℕ} (digits : ℕ → Fin b) : 0 < b`.
   - `--deps-by-module` repaired the deps, not the types.
3. **The claim-2 fix has a trap.** It must be paired with the value-split fix: 907 types (419,278 occ)
   would otherwise go from bank type to empty slot.
4. **Hybrid records.** A misfiled type record pairs an auxiliary's `full_name` and `pp_type` with the
   type's source. Any consumer that joins by name inherits that mismatch.
5. **Attributes survive behind the comment.** Behind an eaten marker, whole attributes survive into
   the slot, including their embedded docstrings, e.g.
   `@[to_additive /-- The element of … -/, implicit_reducible]` in `MulOpposite.op` (470 occ).
6. **Two more slot shapes, found in reviewer 01's false positives:**
   - `class inductive` leaks the real name, because `inductive` is eaten as the name (`ExpChar`, 317
     occ);
   - `abbrev FunLike F α β` renders as the typeless `F α β` (561 occ).
7. **Definition (c)'s `|` class is almost pure noise** (absolute value), and every bank-typed "dangling"
   hit is that noise.

## Gates, in one place
No row of `[S43c]` (`config/gates.toml:5022-5093`) reads slot TEXT. Each row either checks presence
or examines something other than slot content:
- `sufficiency` is satisfied by any slot: bank-typed, empty, truncated or commented.
- `unk_rows` and `k_max` do not look at slot content.
- `target_pointers_min` and `resolved_not_in_deps_other` check pointers and deps.
- `rows_outside_base_*` is a proof-side lexer audit.
- `compliance` is report-only, allows only red `["4"]`, and is known blind to section variables.
- Article 13 postdates the freeze and cannot see eaten markers.

**None of the five defects is caught by any gate on the v5c branch.**

## Reproduce
From this directory, with `PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python`:

| step | script | writes |
|---|---|---|
| index | `s1_index.py` | `idx.npz`, `names.pkl`, `consistency.json` |
| records pass | `s2_records.py` (about 50 s) | `records_extract.pkl`, `pp_names.pkl` |
| id-for-id check | `s3_render.py` | `render.npz`, `render_txt.pkl` |
| claim 1 | `s4_claim1.py`, `s10_claim1_rows.py`, `s12_target_eaten.py` | `claim1*.json` |
| claim 2 | `s5_claim2.py`, `s5b_claim2_extra.py` | `claim2.json` |
| claim 3 | `s6_claim3.py`, `s7_claim3_hand.py` | `claim3*.json` |
| claim 4 | `s8_claim4.py`, `s8b_claim4_refine.py` | `claim4*.json` |
| claim 5 | `s9_claim5.py` | `claim5*.json` |
| duplicate names | `s11_dupnames.py` | `dupnames.json` |

`audit_lexer.py` is the verbatim Article 13 `comment_spans`. `input_sha256.txt` holds the three input
hashes.
