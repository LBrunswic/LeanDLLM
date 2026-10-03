# Lane `renders` — statements and concepts by structure

**Database.** corpus_v5d-mathlibonly, `database_id 258bae4d0f4e1d057e86bbacedf579c0f75c05ba05e2ff64134e086686c11316`, at `/data/scmd/scratch/v5d/ml-review/release/`.

**Scope and method.**
- **What was read.** All 358,070 renders (186,823 `stmt`, 171,247 `sig`) of `text/renders.jsonl`, streamed and never indexed whole. They were joined with `rows.jsonl`, `text/rows.jsonl`, a projection of `constants.jsonl`, the `decl` and `comment` records of `text/modules/*.jsonl`, and `text/src/*`.
- **How it was run.** Every Python run that read the release went through `systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 nice -n 15 ionice -c2 -n7`, one process at a time, with no Lean.
- **Memory.** Peak RSS was ≤ 1.2 GB everywhere except the closure check, which peaked at 4.7 GB.
- **Where things are.** Scripts are in `lanes/renders/scripts/` and outputs in `lanes/renders/out/`. `out/names.pkl` and `out/constproj.pkl` are caches (≈180 MB) and can be deleted.
- **Code citations** are to scmd-bench `3fe533f`, the build's commit, at `/home/maxbrain/scmd-bench-v5d-reader`.
- **Labels.** MEASURED means a script counted it; JUDGED means I read rows and decided.

## Verdict
1. **Faithful, with one exception class.** 99.84% of renders read back. 39 of 40 seeded statements state the source's proposition, with every section `variable` the theorem uses and the declared binder kinds. v5c's "arguments missing" defect does not occur. The exception: `defeq_inst` can accept a text that states a different proposition (RND-03; ≥ 75 renders).
2. **Readable at L0, noisy above it.** 83.5% of statements print at L0, and 98.8% of those read like the source. 17.2% of the statements that ok rows serve carry printer noise. From L2 up, `=` is never printed infix. The lead's example is an L4 render; L4 is 0.56% of statements.
3. **"Concepts by name, not structure" is half answered.** A concept slot's text is the constant's type, so distinct concepts collapse. Constructors' signatures can tell classes and structures apart. Nothing in the text tells definitions apart.
4. **Spans are exact, but statement spans are not a subset of the row's references.** Internal auxiliary names and printer-inserted type ascriptions put constants into the text that the row's `references` do not contain.

## The ladder: status × level (MEASURED, `out/census.json`)

**`stmt`** (186,823):

| | exact | alpha | alpha_univ | alpha_norm | alpha_aux | defeq_inst | refused | total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| L0 | 1,612 | 130,795 | 16,963 | 3,526 | 26 | 2,994 | 0 | 155,916 |
| L1 | 84 | 10,337 | 55 | 2,944 | 6 | 2,697 | 0 | 16,123 |
| L2 | 35 | 887 | 0 | 70 | 0 | 254 | 0 | 1,246 |
| L3 | 144 | 9,627 | 0 | 535 | 0 | 551 | 0 | 10,857 |
| L4 | 9 | 679 | 0 | 134 | 0 | 229 | 0 | 1,051 |
| L5 | 0 | 366 | 0 | 4 | 0 | 80 | 0 | 450 |
| L6 | 3 | 976 | 0 | 15 | 0 | 36 | 150 | 1,180 |

The 150 refusals at L6 are: too_long 72, mismatch 47, elab_error 30, binder_info_mismatch 1.

**`sig`** (171,247):

| | exact | alpha | alpha_univ | alpha_norm | alpha_aux | defeq_inst | refused | total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| L0 | 5,806 | 81,372 | 30,118 | 3,619 | 12 | 8,193 | 0 | 129,120 |
| L1 | 47 | 14,427 | 181 | 5,759 | 4 | 5,964 | 0 | 26,382 |
| L2 | 519 | 2,376 | 0 | 146 | 0 | 571 | 0 | 3,612 |
| L3 | 25 | 2,487 | 0 | 271 | 0 | 548 | 0 | 3,331 |
| L4 | 3 | 512 | 0 | 111 | 0 | 197 | 0 | 823 |
| L5 | 1 | 439 | 0 | 59 | 0 | 120 | 0 | 619 |
| L6 | 19 | 6,444 | 0 | 89 | 0 | 371 | 437 | 7,360 |

The 437 refusals at L6 are: too_long 223, inaccessible 122, elab_error 86, binder_info_mismatch 4, mismatch 2.

**Shares.**
- Accepted statements by level: L0 83.5%, L1 8.6%, L2 0.7%, L3 5.8%, L4 0.6%, L5 0.2%, L6 0.55%.
- Accepted signatures by level: L0 75.6%, L1 15.5%, L6 4.05%.
- Statement status mix: alpha 82.3%, alpha_univ 9.1%, alpha_norm 3.9%, defeq_inst 3.66%, exact 1.0%.
- The served statements (185,361 ok rows) have almost the same level distribution as all statements.

---

## MAJOR

### RND-01: Concepts are still shown by bare type (MEASURED; `out/collapse.json`, `out/row_collisions.json`)

A `sig` render is the constant's type (the signature after the name), and the constant's name is not part of the slot. Distinct concepts therefore share one text. The corpus_v5c exhibits recur verbatim:
- Group, CommGroup, AddCommGroup, Ring, CommRing, Field, Monoid and AddMonoid all read `(x₀ : Type u) : Type u`. One group of 152 concepts (103 classes) shares that text.
- Function.Injective and Function.Surjective both read `{x₀ : Sort u_1} {x₁ : Sort u_2} (x₂ : x₀ → x₁) : Prop`.
- Antivary and Monovary share a text.
- Real.sin, Real.cos and 32 other definitions read `(x₀ : ℝ) : ℝ`.
- Nat.Prime shares `(x₀ : ℕ) : Prop` with 10 others.

| kind | constants with sig | share their text with another constant | distinct texts |
|---|---:|---:|---:|
| class | 2,082 | 1,145 (55.0%) | 1,249 |
| structure | 1,662 | 713 (42.9%) | 1,174 |
| inductive | 458 | 213 (46.5%) | 295 |
| definition | 57,674 | 13,898 (24.1%) | 49,240 |
| theorem (sig form) | 59,689 | 1,397 (2.3%) | 58,959 |

**Within a row.** 108,027 of 185,361 ok rows (58.3%) reference at least two distinct concept constants (class, inductive or definition) with identical texts. Example: row 4917 cites AddCommGroup, AddCommMonoid, AddMonoid and Semiring, all one text. A view that shows a concept slot by its sig shows identical slots there. By citation, the shares landing on a shared text are: classes 71.8%, inductives 55.9%, definitions 35.9%.

**What would tell them apart.**
- **Classes and structures: yes.** Of 1,771 class/structure members of collapsed groups, 1,725 (97.4%) have a rendered constructor signature, and every one is unique within its group. For example, Group.mk reads `{x₀ : Type u} [x₁ : DivInvMonoid x₀] (h₀ : ∀ (x₂ : x₀), x₂⁻¹ * x₂ = 1) : Group x₀`. The default `type+ctor` closure reaches these constructors, so a view can show structure.
- **Definitions: no.** The value exists only as a kernel term in the DAG and is never rendered as text. Only 439 of 57,674 definitions with a sig have a rendered `eq_1`/`eq_def` lemma. Among the 13,656 collapsed definitions, 12,021 have no equation-lemma constant at all.
- Article 12(a)1 asks that a row carry "for a transparent definition, its body", written with references. The text layer does not.

### RND-02: Readability depends on the ladder level, and every rung above L0 is noisy (MEASURED + JUDGED; `out/census2.json`, `out/served_flags.json`, `out/eq_forms.json`, `out/source_join.json`)

Share of accepted renders free of all noise flags: no universe annotation `.{`, no named argument `(x := …)`, no `@`, no `_scmdb` name, no prefix-form notation head, no internal name, and length ≤ 2,000:

| level | stmt clean | sig clean |
|---|---:|---:|
| L0 | 98.8% | 98.7% |
| L1 | 1.4% | 7.3% |
| L2–L6 | 0% | 0–0.3% |

**Why.** The rungs are cumulative (`Render.lean:79-120`: `if lvl ≥ 1` turns on pp.analyze, `if lvl ≥ 2` turns on universes). So L3 (coercion types), L4 (coercion functions) and L5 also print universes.
- **With universes on, infix notation for universe-polymorphic heads disappears.** At L2–L6, 0 of 14,634 statements write ` = `; 10,286 write `Eq.{…}`. At L0 the counts are 66,325 infix and 1 prefix.
- **Membership is reversed.** `∈` becomes `Membership.mem.{u,u} s x`, the reverse of the reading order.
- **L1 has its own noise.** pp.analyze adds `(α := …)` named arguments (78% of L1 statements) and prints hidden arguments, which brings in `_scmdb` binders.

**Example.** `zero_lt_four`, source `(0 : α) < 4`, is stored at L3 as `… [NeZero.{u_1} (1 : x₀)] … : LT.lt.{u_1} (0 : x₀) (4 : x₀)`. One untyped numeral sent the whole statement through universes.

**Served statements (185,361 ok rows), MEASURED.**
- 82.7% are L0, clean and ≤ 2,000 characters.
- 17.2% carry noise: universes 13.0%, prefix notation heads 10.8%, named arguments 8.7%, `_scmdb` names 2.4%, `@` 1.5%, internal names 0.7%.

**Inflation against the source.** Median length of the conclusion (after the top-level colon) relative to the source's own conclusion:

| level | L0 | L1 | L2 | L3 | L4 | L5 | L6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| median ratio | 1.6× | 2.2× | 3.25× | 3.7× | 6.2× | 5.4× | 67× |

Full signatures, which include section variables, are 2.5× the source at L0.

**Length** (accepted, characters):

| | p50 | p90 | p99 | max |
|---|---:|---:|---:|---:|
| `stmt` | 200 | 511 | 1,915 | 252,880 |
| `sig` | 196 | 805 | 18,249 | 261,870 |

L6 alone has p50 ≈ 6,000 and p90 51–74K.

**JUDGED, from 25 seeded renders per level** (`out/samples_level.md`) and 36 stratified source comparisons (`out/faithful_packets.md`):
- L0 reads like the source.
- L1 is readable with effort.
- L2–L5 are hard: universes on every constant and prefix `Eq`/`Membership.mem`.
- L6 explicit mode is unreadable for a model.

The lead's AlgHom.coe_coe (c=24382, L4) is typical of L4, which is 0.56% of statements, not of the corpus.

**Examples.**
- c=527523 (L1): `Eq.{u_2 + 1} (α := Submodule x₀ x₁) ⊥ᗮ ⊤`, for the source `(⊥ : Submodule 𝕜 E)ᗮ = ⊤`.
- c=732133 (L2): `Membership.mem.{u_2, u_2} (nhds.{u_2} 0) x₂`.
- c=412493 (L5): `Not (Membership.mem.{u + 1, u + 1} (γ := PSet.{u}) EmptyCollection.emptyCollection.{u + 1} x₀)`.

### RND-03: `defeq_inst` can accept a text that states a different proposition (MEASURED pattern scan + JUDGED; `out/subject_loss*.json`, `out/subject_loss_list.tsv`, `out/defeq_review.md`)

**What happens.** `compareTypes` returns `defeq_inst` whenever the read-back is defeq to the original at `.instances` transparency (`Render.lean:565-575`, `580-602`). `acceptedStatus` counts that as faithful (`938-950`). Unfolding instances can make two different statements defeq.

**Worked example.** BooleanSubalgebra.coe_top (c=49663, row 19022, ok, check `defeq_inst`, proof `rfl`):
- Source: `(⊤ : BooleanSubalgebra α) = (univ : Set α)`.
- Stored: `{x₀ : Type u_2} [BooleanAlgebra.{u_2} x₀] : Eq.{u_2 + 1} (↑Top.top.{u_2} : Set.{u_2} x₀) Set.univ.{u_2}`.
- `BooleanSubalgebra` is in the kernel type but has no span, and no binder has that type. The text therefore cannot elaborate to the original; it can only mean `⊤ = univ` on sets.

**The same shape elsewhere.** Subgroup, Submonoid, Subring, Subfield, Submodule.top_coe, LieSubalgebra, TopologicalSpace.Opens/Closeds/Compacts/Clopens, LowerSet, ClosedSubmodule, CompleteSublattice (`Eq (α := x₀) ↑⊥ ⊥` with the sublattice binder unused), MeasurableSet, WithBot/WithTop.

**Counts.** A pattern scan finds 75 renders of this kind: 65 statements of ok rows and 10 sigs of attribute twins. 84 ok rows cite them. A further 11 `Set.EqOn f g ↑⊤` cases mean the same set either way.

**Why it is hidden.** The `firstDiff` that would expose the difference is discarded for accepted statuses (`Render.lean:1040`). No release field shows which "instance path" a `defeq_inst` differs by.

**Rate.** In a seeded hand sample of 50 other `defeq_inst` renders (25 stmt, 25 sig), all 50 state the same proposition (RND-17). The failure is rare, but nothing checks for it.

### RND-04: Statement texts name constants that are not references of their row (MEASURED; `out/census2.json`, `out/rowsjoin.json`)

**(a) Internal auxiliaries printed by name.** `_proof_N` (27,542 spans), `_autoParam` (2,609), `match_N` (1,548), `_auto_N` (425).
- In total 32,499 spans in 5,793 accepted renders; 1,366 ok rows.
- In 898 ok rows the internal is the target's own auxiliary, so the target's name appears inside its own statement. Example, row 490: `continuous_toFun := AbstractMeasure.contractFst_apply._proof_3 x₄ x₅`.
- c=67249 shows `_proof_449 … _proof_454` (private internals) in binder types.
- The cause is `pp.proofs true` (`Render.lean:84`) printing abstracted proofs. Internal constants are never row `references`, since the premise rule expands them, and they have no render.

**(b) Printer-inserted type ascriptions.** pp.analyze and L3 `(↑x : Set α)` (`Render.lean:102`) mention constants absent from the kernel term.
- Span constants that are not in the type's own constants number about 4,000.
- 1,110 ok rows have a statement span to a non-internal constant outside the row's `references` (inductive 591, definition 535, projection 57, class 19).
- Example: c=653 shows `Set` from `(↑x₂ : Set.{u_3} x₁)`.

FORMAT.md:268-269 says "a statement's references are its render's spans that carry a const_id". With (a) and (b), those spans are not a subset of the row's references. A view that enforces "every spelled constant is a reference" must handle about 2,400 rows.

## MINOR

**RND-05: 5,217 ok rows (2.8%) cite a constant whose render was refused** (`out/rowsjoin.json`, `out/refusals.json`).
- 4,573 of them cite `inferInstance` (c=720343). Its sig `{x₀ : Sort u} [x₁ : x₀] : x₀` fails with `invalid binder annotation, type is not a class instance`, because the read-back options leave `checkBinderAnnotations` on (`Render.lean:155-157`).
- `Equiv.mk` (189 rows) fails because its auto-parameter tactic `by intro; first | rfl | ext <;> rfl` prints across lines and does not parse (`Render.lean:376-382`).
- In all, 587 renders are refused (0.16%) and 119 of those constants are cited.
- Refusals: too_long 295 (explicit prints of 262K to 13.4M characters); inaccessible 122 (`irreducible_def` `_def` lemmas and `noConfusionType`); elab_error 116; mismatch 49; binder_info_mismatch 5.

**RND-06: 43 false refusals caused by `mdata`** (`out/mdata_probe.json`).
- All 43 `stmt` mismatches with err `(no structural difference found)` carry an `mdata` node, `noindex`, from Mathlib's `ofNat(n)`. Examples: Nat.ofNat_pos, map_ofNat, Pi.ofNat_apply.
- The printed text cannot carry it. `compareTypes` compares with `Expr.eqv` without erasing mdata (`normLevels`/`projNorm` keep it, `Render.lean:487`), while `firstDiff` skips mdata (`492-501`), which is why the diff is empty.
- Control: 0 of 300 seeded accepted statement types carry mdata.
- These rows are refused, and the 47 statement mismatch refusals are cited 422 times.

**RND-07: machine binder names** (`out/census.json`, `out/summary.json`).
- `x_scmdbₖ` and `inst_scmdbₖ` appear in 14,274 accepted renders (4.0%) and in 4,485 served statements (2.4%). They are 14.6% of all local spans (1,549,214 of 10,644,137).
- The same machine name is reused by distinct binders in 3,945 renders, e.g. AlgHom.coe_coe's two `fun (x_scmdb1 : x₁) ↦ x₂`.
- Canon.lean:137-139 says levels 0-4 never print these names and pp.analyze rarely does. Measured: 9.5–13.6% of L1 renders and 56–57% of L4 renders contain them.
- Article 4 asks for xᵢ/hᵢ only; FORMAT.md documents the `_scmdb` exception.
- Canonical numbering has gaps in 19,622 renders (allowed, `Canon.lean:95-98`) and is out of reading order in 160.

**RND-08: scoped notation does print, inconsistently** (`out/summary.json`).
- At L0: `≫` (`scoped infixr`, Mathlib CategoryTheory/Category/Basic.lean:138) in 3,925 renders, against prefix `CategoryTheory.CategoryStruct.comp` in 5,615.
- `𝓝` 4,991 vs `nhds` 222; `ℝ≥0∞` 3,454 vs `ENNReal` 625.
- The render environment keeps the module's activated scoped entries (`renderEnv`, `Render.lean:646-649`). The claim at Render.lean:33-35 that scoped notation never prints and a statement "means the same thing wherever it is read" does not hold.
- Example: c=151551 prints the scoped `𝓓^{x₃}_{x₄}(x₁, x₂)`.

**RND-09: no recorded reason for hidden constants; untagged notation is broader than documented** (`out/untagged_notation.json`, `out/zero_spans.json`).
- The probe's `nDirect`/`nExtent`/`nHidden` are only computed with `coverage = true` (`Render.lean:885-897`) and are never written (`1033-1043`).
- Hidden constants are mostly by design. In statements: instances 99.1% hidden, projections 38%, inductives 26%, definitions 20%.
- 77.2% of served statements have a hidden statement-side reference that is not an instance.
- FORMAT.md:365-370 names manifold notation as the one notation that tags none of its tokens. Measured: ∑/∏/⋃/⋂ leave Finset.sum/Finset.prod/Set.iUnion/Set.iInter unspanned in 96–99% of their renders; coercion arrows and numerals likewise.
- 9 accepted renders have zero spans although their type uses Exists, Sigma or PSigma.

**RND-10: stale documentation.**
- The Render.lean module doc (28-32) says L3 adds pp.explicit, and line 954 says the ladder is L0..L3. The code has seven rungs, with explicit mode at L6.
- FORMAT.md does not say that L3–L5 inherit universes and pp.analyze.
- 20 `head_abbrev` spans exist despite pp.fullNames, e.g. `forget` for `CategoryTheory.forget` at L0.

**RND-11: refused renders still carry text and spans** (214 sig and 78 stmt refusals have non-empty text). A consumer has to gate on `status`.

## GOOD

**RND-12: render accounting closes exactly.**
- 352,434 (ELAB.json) + 6,227 (RENDER.json) − 587 reserved duplicates − 4 collision renders = 358,070 renders.
- 99.84% are accepted. Every refusal records its reason.
- No reference of any row lacks a render record (independent of validate's `references_rendered`).

**RND-13: head spans verified independently over all renders, not a sample.**
- 5,318,384 of 5,318,384 `head` spans read exactly the constant's own name: components joined, private prefix stripped, `@` and `.{…}` removed. The comparison uses my own name join, not the reader's.
- All 20 `head_abbrev` spans are dotted suffixes.
- The 9,308 distinct (notation token, constant) pairs look sane (`=`→Eq, `⟶`→Quiver.Hom, `≫`→CategoryStruct.comp, `{`/`}`→the structure's `.mk`).

**RND-14: faithfulness by hand.** 40 statement renders drawn uniformly (seed 20261003) and compared with the source declaration and the scope lines above it (`out/faithful_packets.md`, entries [0]–[39]). 39 of 40 state the same proposition:
- They include every section variable the theorem uses: instances (`[NonUnitalNonAssocSemiring x₀]`) and named hypotheses (`[h₀ : Fact (1 ≤ x₀)]`).
- Binder kinds follow the declarations: `variable {R}` gives implicit, `variable (R) (M)` gives explicit.
- Auto-parameters are kept (`(h₀ : … := by lia)`). `haveI` and `show … from` survive as `@… _ (…)` and `have`.
- The one exception is [37] BooleanSubalgebra.coe_top (RND-03).
- By level the sample is L0 28, L1 6, L2 2, L3 4. Readability follows RND-02.

**RND-15: clean texts.**
- No `⋯`, `✝` or `sorry` in any accepted render.
- Every local is canonical xᵢ/hᵢ (85.4% of local spans) or `_scmdb` (14.6%), and nothing else. This was checked independently of validate.
- Coercion chains are rare: 614 renders have a run of ≥ 2 arrows, 17 a run of ≥ 3.

**RND-16: the Article 12 closure works** (`out/closure_check.json`).
- `Database.closure([c], k=2)` (graph `type+ctor`) on 20 seeded rows:
  - depth 1 is the row's own constant in 20/20;
  - depth 2 equals the row's stored statement-side `references` in 20/20 (two artifacts produced by different code);
  - an independent recomputation from a streamed projection agrees in 20/20.
- No Lean is involved.
- **Cost.** `closure()` loads the whole constants table and names. The first call took 32 s and the process peaked at 4.7 GB RSS, above COMMON's default 4 GB cap but within this lane's 8 GB. Later queries take about 0.02 ms.
- The statement text shows 25–100% of the depth-2 set; the rest is hidden (RND-09).

**RND-17: `defeq_inst` is benign in the samples.**
- All 50 seeded `defeq_inst` renders state, for a reader, the same proposition as the source. The differences are an instance path, `ConcreteCategory.hom` coercions, or a matcher taken from another declaration.
- 3.66% of statements and 3.60% of ok rows' row checks are `defeq_inst`.

## The brief, item by item

1. **Status and level.** Tables above.
   - `defeq_inst` only: 6,841 statements (3.66%); 6,666 ok rows have a `defeq_inst` row check.
   - Is that a problem for a reader? Usually not (RND-17). The exception is the subject-erasing class (RND-03).
   - About 20 examples per non-exact status are in `out/samples_status.md` (25 per stratum, seeded):
     - alpha, alpha_univ, alpha_norm and alpha_aux are faithful renamings, universe renamings, projection normal forms and fresh matchers.
     - The refusals are as described in RND-05/06.
2. **Text quality.**
   - Length, universes, `@`, coercion chains and binder names: RND-02, RND-07, RND-15.
   - Universe annotations appear in 0% of L0 renders, 61–75% of L1, and 99–100% of L2–L6.
3. **Spans.**
   - Every head span resolves (RND-13).
   - Accepted renders with zero spans: 1,230. Of these, 1,221 have a constant-free type (`: Type`, `(x₀ : Type u) : Type u`) and 9 hide Exists/Sigma/PSigma.
   - Constants that are hidden: RND-09. Spans outside the references: RND-04.
4. **Collapsed concepts.** RND-01.
5. **Faithfulness.** RND-14 (39/40) and RND-03.
6. **Closure.** RND-16.

## What I could not check, and why
- **No Lean was allowed, so no read-back was re-run.** RND-03 rests on the text containing no span to, and no binder of, the structure type, which rules out the original term. RND-06's mdata cause rests on 43/43 against 0/300 plus code reading. Neither is confirmed by elaboration.
- **What the 6,841 `defeq_inst` statements differ by** cannot be seen from the release, because `err` is empty for accepted renders.
- **Whether a rung of "L0 plus typed coercions and numerals, without universes"** would read back the ~11,000 L3 statements is untestable here. It is a design question for the maintainer, not a measured fact.
- **Whether sig texts with scoped notation parse in another module's scope** was not tested (it needs Lean).
- **Only part of `closure`** was exercised: `type+ctor` at depth 2. `full` and deeper closures were not.
- **Readability "to a model"** is measured through proxies (noise flags, length ratios, level) and judged by reading. No tokenizer or model is involved, since the database is tokenizer-free.
- **Subject loss outside the found pattern.** The pattern scan covers coerced top/bottom/empty constants; other subject-losing `defeq_inst` texts are not bounded beyond the 0/50 hand sample.
- **The dossiers were not used.** I built source-comparison packets directly from the release.

## Evidence index (all under `/data/scmd/scratch/v5d/ml-review/lanes/renders/`)
- `out/census.json` — status × level, lengths, locals, noise (`census.py`).
- `out/census2.json` — head check, notation pairs, hidden by role, internal spans, clean shares, gaps (`census2.py`).
- `out/rowsjoin.json` — served levels, spans vs references, refused citations (`rowsjoin.py`).
- `out/collapse.json`, `out/row_collisions.json` — concepts (`collapse.py`, `row_collisions.py`).
- `out/source_join.json`, `out/faithful_packets.md` — inflation and the hand packets (`source_join.py`).
- `out/subject_loss*.json`, `out/subject_loss_list.tsv`, `out/defeq_review.md` — RND-03.
- `out/refusals.json`/`.md`, `out/mdata_probe.json` — RND-05/06.
- `out/summary.json`, `out/served_flags.json`, `out/eq_forms.json`, `out/untagged_notation.json`, `out/zero_spans.json`.
- `out/closure_check.json` — RND-16.
- `out/samples_level.md`, `out/samples_status.md` — 25 seeded renders per stratum.
- `findings.json` — 17 findings, written by `write_findings.py` from the files above.
