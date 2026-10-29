# Labels lane — are corpus_v5c's pointer labels, dependencies and sufficiency TRUE?

**2026-09-28 · host node1 · corpus_v5c · corpus_id `d8edcd7502f2560e` (full `d8edcd7502f2560e53864e5f8ea995408613d3b739ee253490532574cb0e2386`) · labels `dep_indexed_v3t` · code cited at `corpus/v5c-premise-boundary` @ `0fc3df9` in `~/LeanDLLM/.claude/worktrees/v5c`**

Analysis, not evidence. Nothing here moves a threshold, writes into `reports/`, or fixes anything. No Lean,
no REPL, no `lake`: every number below is read from the shard, `records.jsonl`, `deps_ilean_v5c.jsonl`,
`occurrences.jsonl`, `atlas.sqlite`/`atlas.npz`, or the `.ilean` JSON files the FLT workspace's build wrote.
Every script is in `/data/scmd/scratch/v5c-review/tmp/labels/` and re-runs in seconds to three minutes.

**Code identity.** The build ran at `508d056`; `git diff 508d056 0fc3df9` touches no label-path file
(`scmd/tok/align.py`, `scmd/data/build.py`, `scmd/tok/corpus.py`, `scmd/data/ilean_deps.py`,
`scmd/lean/ilean.py`, `scmd/data/premise.py` are byte-identical), so `file:line` at `0fc3df9` is the build's code.

---

## 0 · The four questions, answered

1. **Are the pointer labels true at scale?** As strings, yes. Every one of the 8,118,843 proof pointers
   and 6,666,982 target pointers sits on a written form of `deps[j]` (0 exceptions, all 697,393 rows).
   Against the elaborator, **99.25 %** of proof pointers and **100 %** of target pointers coincide with
   a `.ilean` reference to the same constant at the same span. The converse also holds: 99.83 % of the
   first-piece `.ilean` references to a BASE constant in proofs, and 100 % in targets, carry their pointer.
   Two defect classes are hidden inside those rates, and no string metric sees either:
   - **60,675 proof pointers (0.75 %) sit where the elaborator recorded no reference.** The v2 text
     rules decide there, and at least **55,155 (90.9 %)** of them sit on something that is not a
     reference to their slot's constant:
     - `rfl` in an rcases pattern: 35,832;
     - a section-`variable` local: 14,962 (`v` read as `Valued.v`: 14,184);
     - `R[X]` / `Γ(` notation: 3,530;
     - a case label: 800;
     - the keywords `from`/`choose`: 27 + 114;
     - a universe: 4.
   - **21,141 proof pointers and ≥ 3,374 target pointers sit on structure-instance field labels**, and
     **34,043 BASE slots (10,279 rows) exist only because of such labels.** The constitution exempts
     labels (Article 3(a)2, amendment row 2).
2. **Where does the `.ilean` boundary differ from what the proof needs?** In five places, each measured
   below:
   - **by design** (Article 2/3), field notation reaches 4,425,323 occurrences with no slot, and
     projection-by-index reaches 740,917;
   - **a defect** — written names that `written_matches` drops:
     - leading-dot identifiers, 27,903 references in 11,818 rows;
     - `export` aliases, 6,411 references in 2,676 rows;
     - parenthesised ascriptions, 3,111;
   - never-run branches (GAP-M2-034): ≤ 489 of the lexer audit's 2,346 rows carry the combinators, a
     4.5× enrichment;
   - **instances and the simp set** are surplus by rule. Per spanned row, 13.5 charged theorems are
     outside BASE.
3. **Ambient reach of `A = [inferInstance]` + tactic syntax.** `inferInstance` itself is 22,944 proof
   and 718 target references, one token (id 2917), and that is enforced. Around it, the tactic language
   reaches the following without a slot:
   - per spanned row, 13.5 theorem-constants: instance-like 42 %, mathlib lemmas 21 %, core lemmas 21 %,
     tactic internals 14 %, FLT 1.5 %;
   - 2.9 M notation-symbol references (`ℚ`, `𝓞`, `GL`, …).
   - 5.67 % of rows have no proof pointer at all.
4. **Does `sufficiency_frac = 1.0` mean anything?** No. It is **true by construction twice over**:
   - the check compares slot COUNTS against the list the same loop emitted one slot per entry
     (`scmd/data/build.py:798-823`, rendered binary at `scmd/data/cli.py:2666`);
   - the deps ARE the `.ilean` references (`scmd/data/ilean_deps.py:102-125`).

   It cannot see any of the gaps in (2). The informative evidence is the lexer audit (0.34 % of rows, a
   lower bound with no `open` list), `resolved_not_in_deps_other = 0` (a record-identity check, which
   my all-references pass extends from atom starts to every reference), and the measurements here.

---

## 1 · Instruments, and why their numbers can be trusted

| instrument (scratch) | what it does | agreement it earned |
|---|---|---|
| `pass_a.py` | one parallel read of `records.jsonl`: every declaration's ordinal, module, privacy, pp_type presence | 849,937 declarations = the atlas's own count |
| `pass_b3.py` | **independent**: decode every row, pointers→markers, ONE layout decode; align onto `proof_source` / `target_text(decl)`; check each pointer against `deps[j]` and against `occurrences.jsonl`; the converse over every reference | proof pointers **8,118,843** = atlas `Σ n_prem_uses` = audit `pointers`; target **6,666,982** = `[S43c].v5c.target_pointers`; gold slots **7,581,162** = `n_gold_slots`; unpointed **11,890** = `Σ n_gold_unpointed` |
| `pass_d.py` | **the build's own code** (`dep_occurrences` v3 + `gold_labels[_with_spans]`, HF tokenizer as the build used) re-run on 3,000 random rows | **3,000 / 3,000 proof arrays and 3,000 / 3,000 target arrays equal id-for-id** |
| `pass_c3.py` | classifies each pointer with no `.ilean` reference by what the source says stands there; section `variable`s read from the file | manual 80-pointer cluster sample: 72/80 wrong (below) |
| `pass_e_full2.py` | re-reads **all 66,639** `.ilean` files behind emitted rows; classifies every reference `ilean_occurrences.py` dropped | reproduces the dropped mass of the build's own `text_mismatch` counter on the emitted population |
| `pass_f2.py` | per-span OWN charge (`used_constants` minus strictly-contained spans) on 20,000 random spanned rows | recomputes the atlas's `n_thm_outside_base_manual` rule to 11.13/row and shows what it contains |
| `pass_g.py` | why each unpointed gold slot is unpointed | 11,890 / 11,890 classified |
| `slot_identity*.py` | whether slot `j` renders the declaration `deps[j]` denotes | 7,581,162 slots checked |

Two independent routes — the shard's token arrays decoded and aligned (pass_b3), and the build's code
re-run from its inputs (pass_d) — land on the same arrays. That is what licenses every rate below.

---

## 2 · Findings

### F1 · POSITIVE — pointers are string-true everywhere, and elaborator-confirmed almost everywhere

**(a)** pass_b3 over all 697,393 rows of `d8edcd7502f2560e`:

| | proof | target |
|---|---:|---:|
| pointers | 8,118,843 | 6,666,982 |
| rows whose stream aligns onto its source | 697,393 (100 %) | 697,393 (100 %) |
| pointer not on a written form of `deps[j]` | **0** | **0** |
| pointer at a span where `.ilean` records the SAME constant | 8,058,168 (**99.25 %**) | 6,666,982 (**100 %**) |
| pointer at a span where `.ilean` records a DIFFERENT constant | **0** | **0** |
| first-piece, non-label references to a BASE constant | 8,071,717 | 6,666,982 |
| … of which pointed | 8,058,115 (**99.83 %**) | 6,666,982 (**100 %**) |
| first-piece references to a constant in neither BASE nor A (excluding self and case labels) | **0** | **0** |

pass_d reproduces the arrays id-for-id with the build's own code on 3,000/3,000 rows. 41.5 % of proof
pointers (3,369,662) replace an ABBREVIATED written form (`mem_setOf` for `Set.mem_setOf`), exactly as
`canonical_text` designs it.

**(b)** `scmd/tok/align.py:542-578`, the v3 branch. A reference that starts at a lexer atom decides
that atom; a non-dep gets no pointer (`:559-567`); the position guards survive (`:572-576`). The deps
side is `scmd/data/ilean_deps.py:102-125`.

**(c)** v5c's design (`scmd/tok/align.py:320-329`); constitution Article 1 and Article 3(a)1. The
`[S43c]` gates `resolved_not_in_deps_other = 0` and `target_ref_unslotted_other = 0` count only
references that START AT AN ATOM. The build classified 266 `cont` references against the 2.4 M that
exist. **The all-references version measured here also reads 0**, which is the stronger statement that
every row carries its own deps record.

### F2 · DEFECT — the v3→v2 fallback puts ≥ 55,155 pointers on things that are not references

**(a)** 60,675 proof pointers (0.747 %) in 24,370 rows (3.49 %) have NO `.ilean` reference at their span
(pass_b3). pass_c3 classifies them by the source text. The build's own counters corroborate the path:
`n_projection_prefix_pointed` 6,205; `pass_d` measures 246 text-rule occurrences in 34,220 (0.72 %).

| class | pointers | example (row, source, `⟦ ⟧` = the pointer) |
|---|---:|---|
| `rfl` in an rcases/obtain/rintro pattern | **35,832** | 20449 `obtain ⟨z, ⟦rfl⟧⟩ := Ideal.Quotient.mk_surjective z` |
| a section-`variable` local | **14,962** | 174716 (mathlib) `rw [not_congr <| mem_adicCompletionIntegers R K ⟦v⟧]` → `Valued.v`; the file says `variable … (v : HeightOneSpectrum R)` |
| `R[X]` notation (`X` inside the brackets) | 3,407 | 42813 (mathlib) `have h₁ : (X ^ 2 - C 1 : R[⟦X⟧])` → `Polynomial.X` |
| `Γ(…)` notation | 123 | 229305 `let eΓ : ⟦Γ⟧(pullback …` → `AlgebraicGeometry.Scheme.Γ` |
| a case-alternative label (the `used_constants` rescue) | 800 | 34167 `\| ⟦C⟧ c =>` → `MvPolynomial.C`; 17624 `\| ⟦insert⟧ j s hjs IH =>` → `Insert.insert` |
| a keyword | 27 (`from`) + 114 (`choose`) | 85561 `suffices … ⟦from⟧` → `CategoryTheory.Limits.terminal.from`; 545424 `⟦choose⟧ hU0 eU using hsl` → `Classical.choose` |
| a universe variable | 4 | `.{max w v₂}` |
| a proof binder (heuristic, mixed) | 1,416 | — |
| plausibly the right constant | 3,898 | `simp? … says` arguments, `‹CharP R p›`, `(by decide : (1 : Fin 2) ≠ 0)`, and never-run branches (473968 `first … \| (simp only [… ⟦compPt_coe⟧ …])`) |

- **Definite-wrong classes: 55,155 (90.9 %)**, and 55,269 with `choose`. They fall in 22,610 rows (3.24 %).
  Excluding the rcases `rfl`, they fall in 4,212 rows (0.60 %): solution_helper 3,789, flagship 187,
  mathlib 138, definition_support 98.
- A random cluster sample of 80 non-`rfl` text-rule pointers (`textrule_sample.json`), judged by hand,
  was **72/80 wrong** (`v`, `X`, local `C`, `| zero`, `Γ`, `choose`). The 8 right ones were `simp`/`rw`
  arguments, `‹…›` and `(by … : T)` ascriptions, and one never-run branch.
- The `rfl` class renders back to the same text, so it is elaboration-safe and only the supervision is
  false.
- **Rendered back, the other classes change the meaning of the proof**: `Valued.v` in place of the local
  `v`, `R[Polynomial.X]`, `| MvPolynomial.C c =>`, `suffices … CategoryTheory.Limits.terminal.from`.
- The hand review corroborates this independently: `PTR-ON-LOCAL` on row 130090, the rcases `rfl`.

**(b)** The chain:
- `scmd/tok/align.py:549-553`: v3 finds no reference, because a local has no constant reference, and the
  `{"f": …}` local keys that `scmd/lean/ilean.py:60` would skip are not even present in these v5
  `.ilean` files.
- The atom then falls to the v2 text rules at `:579-660`:
  - the plain suffix match at `:583`;
  - the projection rescue at `:589-599`;
  - the case-label `used_constants` rescue at `:651-655`.
- The only guard against a local is `:628-633`'s `binders`. Those come from
  `local_binders(stmt_source, proof_source)` (`scmd/lean/deps.py:642-701`), which reads the statement and
  the proof and **never the file's `variable` commands**, so a section variable is invisible to it.
- The tactic-keyword guard at `:610` needs `is_tactic_head` and misses `suffices … from`.

**(c)** The rule's own docstring, `scmd/tok/align.py:314`, says the projection rule fires "never on a
local's field (`h.symm`), whose head is a binder". Its premise that the head is recognised as a binder
fails for section variables. Constitution amendment row 2 and Article 3(a)2: a case-alternative label
and a match-pattern constructor are syntax positions, never rewritten. GAP-M4-001's class: string
fine, meaning broken.

The only test of the fallback, `tests/unit/test_tok_align.py:637`
`test_v3_falls_back_to_the_text_rules_where_lean_recorded_nothing`, asserts that the fallback EXISTS.
Nothing asserts that it fails safe.

### F3 · DEFECT — structure-instance field labels are BASE slots, and are pointed

**(a)** pass_b3 + pass_g over all rows:
- **34,043 gold slots (0.449 %) in 10,279 rows (1.47 %)** have ONLY label-position references
  (`NAME binders* :=` directly inside `{…}`, after `{`/`,`, after `with`/`where`, or at a line start
  inside braces or a `where` block).
  - 4,717 distinct constants;
  - top: `OneHom.toFun` 1,336, `OneHom.map_one'` 1,320, `MonoidHom.map_mul'` 1,320,
    `LinearMap.map_smul'` 1,164, `AddHom.toFun` 1,114, `Iff.mp` 443 (`where mp := …`).
- **21,141 proof pointers (0.26 %) sit on such labels**: 20,344 newline-separated fields inside braces,
  626 after `with`, 140 + 30 fields with arguments.
- **≥ 3,374 target pointers** sit on them too: `where` 2,527, `{` 425, `,` 365, `with` 57. This is a
  lower bound, because `_from_source` collapses whitespace and so hides newline-separated fields.
- 782 of those target pointers are exactly the shape the proof-side guard refuses.
- **The build's own residue `v5c.unpointed_gold_frac = 0.001568` (11,890 slots) is this class: 11,888
  / 11,890** are slots whose only non-`cont` references are labels that the build's guard leaves
  unrewritten; 2 are combining-character atoms.

  So the report-only rate the freeze discloses is not "a few citations missed". It is a count of slots
  that should not exist.

Examples:
- 46172 (mathlib) `⟨ { carrier := s ↵ ⟦zero_mem'⟧ := h.1 ↵ ⟦add_mem'⟧ := h.2.1 …`;
- 21046 (mathlib) `{ toRingHom := f ↵ ⟦commutes'⟧ _ := rfl }`. Here `AlgHom.toRingHom` is a slot and
  unpointed;
- 43649 (target) `IsLeftRegular.pow_iff … where ⟦mp⟧ := by rw […]`.

The hand review flags the same class, citing Article 3(a)2, on rows 26615, 166380, 5731, 367356 and
261295.

**(b)** Four places, all label handling:
- `tools/corpus/ilean_occurrences.py:117-119` flags as `proof_label` only `_is_alternative_label`
  positions (case alternatives).
- `scmd/data/ilean_deps.py:123-124` therefore keeps every structure-instance field label as a dep. Lean
  records a field label as a usage of the projection, so `.ilean` does too.
- The rewrite guard `scmd/tok/align.py:380-397` (`_is_binding_before_assign`) recognises only
  `(`/`{`/`,` followed immediately by `:=`, and so misses:
  - fields separated by newlines (Lean 4's usual layout);
  - `with` and `where`;
  - fields with binders.
- The target path `scmd/data/build.py:564-575` applies no position guard at all.

**(c)** Constitution Article 3(a)2 / amendment row 2: *"A label is exempt: a structure-instance field
label (Lean records a projection; the term uses the constructor) and a match-pattern constructor … are
syntax positions, like a case-alternative label, and are never rewritten."* The deps rule honours the
case-label half and not the field-label half. The warrant exists, so this is a defect.

The guard test `tests/unit/test_tok_align.py:384` covers only `{ toFun := f, inv := g }`, the comma
form.

### F4 · DEFECT — 342 gold slots render a DIFFERENT declaration that shares the name

**(a)** slot_identity3.py over all 7,581,162 slots:
- **3,659 slots** whose dep is declared in the row's OWN module are rendered from another module's
  same-named record: 3,652 of them privates, in 2,944 rows.
- 3,126 of those have an identical pp_type and 191 agree after qualifier/α-normalisation.
- **342 slots in 233 rows show a genuinely different statement.**
- Of 1,238 more slots whose name is declared in several modules, none of them the row's, **91 slots in
  90 rows** differ; which copy the row imports is unknown.

Examples, decoded from the shard's own premise arrays:
- rows 69890-69902 (mathlib, `Mathlib.Analysis.Real.Pi.Irrational`, e.g. `I_zero`, whose proof is
  `rw [mul_comm, I]`). The slot for `I` reads `abbrev I : Bool → Type max u v`, which is
  `Mathlib.Algebra.Group.UniqueProds.Basic`'s private `I`. The proof's `I` is `ℕ → ℝ → ℝ`.
- row 61754 (`Set.Nonempty.intrinsicInterior`). The slot `aux` shows `FDeriv.Pow`'s
  `(f : E → 𝔸) (f' : E →L[𝕜] 𝔸) (x : E) (n : ℕ) : …`, where the proof uses `Convex.Intrinsic`'s
  private `aux`.

**(b)**
- `scmd/lean/ilean.py:152-158` `demangle` maps `_private.<M>.0.<n>` to `<n>` and loses the module.
- `scmd/lean/ilean.py:63` keeps `c["n"]` and discards `c["m"]`, the declaring module the `.ilean`
  records for every reference.
- `scmd/data/cli.py:174-180` `premise_universe` keys `types` by name: the first record carrying a
  pp_type wins.
- `scmd/data/build.py:649-657` caches the rendering per NAME.

**(c)** Article 9: rows, and so anything a row is joined to, are keyed by position, never by name.
Article 3(a)1: BASE carries the boundary, and a slot showing another statement does not carry it.
Article 11: a slot carries a true statement *of the premise it stands for*.

Verification is unaffected, because the verifier renders by name inside the citing module, where the
right private resolves. **Only the supervision is wrong.** Nothing guards it.

### F5 · BOUNDARY — what `written_matches` drops though the source writes it

**(a)** pass_e_full2 re-reads all 66,639 `.ilean` files behind emitted rows:
- **proof**: 10,636,530 references kept, **1,497,868 dropped (12.3 %)**;
- **statement**: 8,708,993 kept, **2,240,655 dropped (20.5 %)**.

A dropped reference reaches neither `deps` nor a pointer.

| class | proof | statement | rows | distinct consts | verdict |
|---|---:|---:|---:|---:|---|
| notation symbol (`ℚ` 850k, `ℂ`, `𝓞` 417k, `ℕ`, `ℤ`, `ℝ`, `GL` 93k, `ℍ`, `π`, `rexp`, `Δ`, `𝕢`) | 984,131 | 1,921,405 | 339,351 | 285 | syntax by rule (Art. 2(a)1) |
| projection by index (`.1` → `Subtype.val` 202k, `Prod.snd/fst`, `And.left/right`, `Iff.mp/mpr`) | 485,640 | 255,277 | 126,991 | 530 | excluded like field notation |
| **leading-dot identifier** (`.of` → `CommRingCat.of`, `.some`, `.inl`, `.rfl`, `.trans`) | **16,390** | **11,513** | **11,818** | **2,760** | a written name, dropped |
| **`export` alias** (`Coalgebra.counit` → `CoalgebraStruct.counit` 2,646, `Coalgebra.comul`, `HopfAlgebra.antipode`, `MeasureTheory.volume` → `MeasureSpace.volume`) | **2,726** | **3,685** | **2,676** | **38** | a written name, dropped |
| **parenthesised / ascribed range** (`(NNReal.toRealHom : ℝ≥0 →+* ℝ)`, `(J)`, `(Complex.I : ℂ)`) not duplicated by a tight range | **1,901** | **1,210** | **1,529** | 309 | a written name, dropped |
| duplicate of a kept tight range (`Scheme.{u}` beside `Scheme`, `@X` beside `X`) | 5,676 (+1,252) | 45,823 (+1,551) | — | — | no loss |

**(b)** `scmd/lean/ilean.py:161-167` (`written_matches`: the whole name or a dotted suffix, after
`@`/`_root_.`) applied at `:216-221` (proof) and `:231` (statement). `_flags`' `cont` test
(`tools/corpus/ilean_occurrences.py:115`) never sees these references, because they are already gone.

**(c)**
- Article 3(a): depth 1 is *"every constant its statement and gold proof **name**, as the elaborator
  resolved each written identifier"*. An `export` alias, a leading-dot identifier and a parenthesised
  identifier are all written and all resolved, so dropping them contradicts the Article. That is a
  defect: 37,425 written references (27,903 + 6,411 + 3,111) in ≈ 16,000 rows, which overlap.
- Notation and projection-by-index are syntax by Article 2(a)1, so dropping those is by design.
- GAP-M2-035 already lists leading-dot identifiers as an open ruling for the compliance suite. This
  measures the stake.
- The guard test `tests/unit/test_lean_ilean.py:25` asserts `ℕ` and `1` are refused. It says nothing
  about aliases, leading dots or ranges.

### F6 · REACH — field notation: 4.43 M constant occurrences with no slot, and a constitutional contradiction

**(a)** pass_b3, `.ilean` references flagged `cont` (a piece after a `.`) whose constant is not in BASE:
- **2,419,466 in proofs** (327,341 rows, 46.9 %);
- **2,005,857 in targets** (342,460 rows, 49.1 %);
- 56,267 distinct constants after an identifier and 18,048 after a closing bracket;
- a further 85,903 `cont` references whose constant IS a slot, reached by another occurrence.

Top constants:
- `IsDedekindDomain.HeightOneSpectrum.adicCompletion` 134,966 (`v.adicCompletion`);
- `Nat.Prime` 67,031 (`p.Prime`);
- `Iff.mpr`/`Iff.mp` ~123k after an identifier and 91k after a bracket;
- `AlgebraicCurve.Place.ord`, `Eq.symm`, `PresheafedSpace.Hom.base`, `RingHom.comp`.

Per row:
| role | proof | target |
|---|---:|---:|
| flagship | 22.1 | 17.0 |
| P2M helper | 3.6 | 1.9 |
| theorem shim | 0 | 16.9 |
| mathlib | 1.1 | 0.95 |

This is maintainer reason (3), "concepts given by NAME", in countable form: `p.Prime` and
`v.adicCompletion` present the concept as a bare field name with no slot. The hand review counts
`SPELL-FIELD` 186 times in 194 rows.

**(b)** `tools/corpus/ilean_occurrences.py:115` (`cont` = the preceding character is `.`) and
`scmd/data/ilean_deps.py:113-115`, which excludes it. The same line sends `.symm` in `h.symm` and
`Nat.Prime` in `p.Prime` down one path.

**(c)** **The constitution contradicts itself here, and only the maintainer can resolve it:**
- The Definitions and Article 3(a) define the boundary as "the first piece of a dotted atom", which
  excludes these.
- Article 1(a) says "*Every* occurrence of a constant in a target statement, a gold proof … is ONE token:
  a reference to a BASE slot, or — only for a constant in the corpus's declared `A` — that constant's
  own vocabulary token". That rule is violated 4.43 M times.

The hand-review brief (C4) reads field notation as an Article 1 violation. The build reads it as outside
the boundary. Both readings are defensible. The corpus cannot satisfy both.

### F7 · REACH — the tactic language's surplus (R7), and a stale atlas column

**(a)** pass_f2 on 20,000 random spanned rows. Per row:
| | per row |
|---|---:|
| distinct constants charged by the elaborator | 83.3 |
| … of which theorems (env-table `t`) | 18.7 |
| **theorems charged outside BASE** | **13.5** (269,365; 71.9 % of charged theorems) |
| BASE size | 12.9 |
| BASE constants the term never charges (statement vocabulary, unfired `simp` arguments) | 3.5 |

The same theorem-charges outside BASE, attributed to each span's OWN charge (703,701 uses):
| category | share | examples |
|---|---:|---|
| instance-like | **42.1 %** | `NumberField.RingOfIntegers.instIsDedekindDomain`, `SubringClass.toSubsemiringClass` |
| mathlib lemmas | 21.4 % | `@[ext]` lemmas via `ext`; `Filter.univ_mem'`/`Filter.mp_mem` via `filter_upwards`; field-notation targets |
| core | 21.0 % | `congrArg`, `Eq.trans`, `of_eq_true`, `eq_self` |
| tactic internals | 13.9 % | `Mathlib.Tactic.Ring.*`, `Mathlib.Meta.NormNum.*`, `Mathlib.Tactic.FieldSimp.*` |
| FLT | 1.5 % | — |

- Automation spans own 4.3 of these per row and non-automation spans own 10.2.
- By span kind: `rw` 172k, `simp` 106k, `have` 75k, `ring` 57k, `exact` 57k.
- Rows with no proof pointer at all: **39,553 (5.67 %)**. That is mathlib 11.6 % and helpers 3.7 %,
  with a median proof of 6 tokens; 5,419 of them have an empty BASE.

The atlas column `n_thm_outside_base_manual` (4,647,300 over 389,844 rows) measures this surplus:
- it unions the RAW `used_constants` of non-automation spans, so a `have … := by simp` parent carries
  its child's charge (11.13/row under the atlas rule, 10.24 by own charge);
- its description — *"The sharpest rung: a theorem missing here is a defect of the extraction"* —
  was written for v5b. Under v5c it is mostly instances and tactic glue.

**(b)** The surplus is outside `.ilean` by construction (`scmd/data/ilean_deps.py:8-10`). The atlas
column is `scmd/data/atlas.py:745-774` and its prose `scmd/data/corpus_db.py:249-252`.

**(c)** Article 3(a)3 / amendment row 4: *"The surplus is recorded, not mandatory … What reaches them is
the tactic language, which is `A`."* By design. **Nothing records it per row for v5c**: the atlas's
`surplus` join slot is EMPTY, because plan E stopped at `roundtrip`. The simp-set size at this pin
(mathlib `db584cd6`) is not re-measured; the 97,393 figure is the v4.31 pin's.

### F8 · `sufficiency_frac = 1.0` is true by construction

**(a)** Code, not a count:
- `sufficiency_violations` (`scmd/data/build.py:798-823`) compares `len(ex["premises"])` with
  `len(deps_by_key[key])`. That is a slot COUNT, and it never reads the proof.
- `cmd_build` turns the list into `suff = 1.0 if detail["n_examples"] and not n_viol else 0.0`
  (`scmd/data/cli.py:2666`), which is binary.
- The builder emits exactly one slot per dep (`scmd/data/build.py:644-703`) and refuses the row if any
  dep is unrenderable (`:537-540`, `:704`).

**(b)** The deps are the `.ilean` first-piece references (`scmd/data/ilean_deps.py:102-125`), so even
an independent re-derivation against `.ilean` is tautological: pass_b3's "first-piece reference not in
BASE ∪ A ∪ self ∪ case labels" is **0**, as it must be.

What `sufficiency_frac` cannot see is everything in F2-F7:
- written names dropped by `written_matches`;
- never-run branches;
- field notation;
- the tactic surplus.

**(c)** The row's own reason text says so: *"an example whose deps cannot all be presented is not
emitted at all, which is the only honest route to 1.0"*. Article 3(b) already names the hazard:
*"`sufficiency_frac = 1.0` was vacuous wherever it compared a proof against the same defaulted set it
was building"*.

The non-tautological evidence is the lexer audit: 2,346 rows (0.3364 %) by `cited_outside_base.py`. It
is a lower bound, because it uses no `open` list (`scmd/data/premise_audit.py:394-396`). Its target-side
figure, **`rows_target_outside` 13,399 (1.92 %)**, is in `audit.json` but in no `[S43c]` row.

### F9 · GAP-M2-032's label consequence: the proof's premise selection arrives pre-labelled in the TARGET

**(a)** pass_h: of the 9,432 rows the gap's own rule selects (`:=\s*by\s*\n` on `stmt_source`, the
same count as the ledger), **8,790** carry **≥ 287,789 target pointers inside the proof text** that the
statement carries (73 % of those rows' target pointers). The figure is a lower bound: a pointer's span is
approximated by one character.

**(b)** `scmd/data/build.py:564-575` points every statement reference, and GAP-M2-032 makes some of those
proof references.

**(c)** The design note (`doc/corpus-v5-releases.md` §"Design notes pending") warned that target pointers
leak "is this slot gold" to `objective._ptr_aux`. Here the leak is literal: `where mp := by rw [⟦P5⟧, …]`.
**The ledger entry (`reports/gaps/S43c.json` GAP-M2-032) does not record this.**

### F10 · 607 target pointers swallow an `@`

**(a)** pass_b3: 607 target pointers (359 rows) cover `@X` and not `X`. Examples:
`(P := @IsOpenImmersion)` → `(P := ⟦P2⟧)`; `IsStableUnderComposition @QuasiSeparated`. The proof side
keeps the `@` (0 cases).

**(b)** `.ilean` records `@X` twice, once with the `@` and once without (verified on
`Theorems.Thm_AlgebraicGeometry_IsFinite_…`: `[23,116)` and `[24,116)`). `scmd/tok/corpus.py:282-284`
keeps both. `scmd/data/build.py:572-575` strips only `_root_.`. `_occurrence_cuts`' overlap skip
(`scmd/tok/align.py:758`, `if slot is None or o.char_start < at: continue`) applies the
earlier-starting one.

**(c)** Target fidelity: the hand-review brief's C1 criterion, where the target is exactly the statement.
There is no explicit gate. The `@` is an explicit-application marker that changes elaboration.

### F11 · POSITIVE — the assembly-time remap keeps target pointers true through the per-epoch shuffle

`scmd/data/assemble.py:259-264` applies `slot_of` to the target exactly as to the proof, at `:258`. The
design note had called this "the highest-risk silent bug". It is guarded by
`tests/unit/test_data_assemble.py:381` (`test_a_target_pointer_follows_its_premise_through_the_shuffle`),
which fails if the remap is removed, because it asserts that the premise sitting in the slot is the one
the statement named.

### F12 · POSITIVE — the boundary inputs are stamped and uniform, and `A` is one token

- `deps_ilean_v5c.jsonl` carries **1 distinct `deps_stamp` across all 68,198 lines**, checked over the
  whole file: rule `ilean_source_refs_v1`, occurrences sha `3e6ca25e…` equal to the manifest's
  `resolved_refs_sha`, ambient sha `a9a16823…`.
- `inferInstance` encodes to **one** ms16k token (2917), bare and after `exact`. `ambient_token_problems`
  returns `[]`, and `cmd_build` refuses a multi-token member (`scmd/data/cli.py:2287-2291`).
- References to it in emitted rows: 22,944 in proofs and 718 in targets.
- 615,804 gold slots (8.1 %) are `Init` constants, and 329,427 rows carry at least one core slot, as
  amendment row 4(v) requires. This is the Article 2 repair working.
- Private helpers of the row's own module ARE slots, per Article 3(a)4; F4 is about which statement a
  slot shows, not whether it exists.

### F13 · INSTRUMENT — eight atlas columns read 0 where the value is unmeasurable

**(a)** In `atlas.npz`/`atlas.sqlite` of `d8edcd75…`, eight columns are **0 on all 697,393 rows**:
`n_used_constants`, `n_confirmed`, `n_unconfirmed`, `n_ambiguous`, `n_ambient`, `n_unresolved`,
`n_shadowed`, `n_dot_on_local`. Meanwhile `n_charged` (from spans) averages 83.0 on the same rows.

**(b)** `scmd/data/atlas.py:937-941` reads `dep.get("n_confirmed", 0)` and so on. v5c's deps records
carry only `full_name, module, deps, n_deps, source` (`tools/corpus/deps_from_ilean.py:76-77`).

**(c)** The atlas's own rule, `scmd/data/atlas.py:783`: *"`-1` NEVER means zero. It means not
measurable"*, repeated in `_readme`. A query "`n_used_constants = 0`" or "confirmed deps = 0" returns
the whole corpus and reads as a finding.

### F14 · Article 8 — the evaluator's boundary is not the corpus's

`scmd/lean/verify.py:482-529` resolves admissibility against `NameUniverse`, whose `is_premise` is a
**module-prefix** test (`scmd/lean/ambient.py:281-289`). v5c's boundary is `** minus A`, so the 621,011
core slots (`Init` 615,804, Batteries 3,875, Lean 1,331, Std 1) are premises to the corpus and free
to such an evaluator. The
constitution's enforcement map already marks Article 8 "not built". This quantifies what that costs:
8.2 % of gold slots.

### F15 · GAP-M2-034 (never-run branches), bounded

GAP-M2-034's footprint is at most 489 rows, measured through the lexer audit:
- Of the audit's 2,346 rows that spell a premise-universe constant outside BASE, **489 (20.8 %)** carry a
  never-run-branch combinator (`first`, `try`, `<;>`, `all_goals`, `repeat`). The base rate over 20,000
  random rows is 4.6 %, so that is a 4.5× enrichment.
- `first` alone appears in 355 of them (15.1 %), against a 0.36 % base rate: 42×.
- The other 1,857 audit rows are other mechanisms (F5's aliases, lexer false positives on section
  variables).

A dead-branch constant that is ALSO a dep through another occurrence is pointed by the text rules; the
`plausible` class of F2 includes such pointers, for example row 473968. The code root is the GAP's own:
`.ilean` records only what elaborated.

---

## 3 · Cross-check with the 200-row hand review (194 rows returned)

- **C3 `pointer_truth`**: 31 defects.
- **`PTR-ON-LOCAL`**: 20. Nearly all are field labels (26615, 166380, 5731) or the rcases `rfl` (130090).
  These are F3 and F2.
- **`PTR-MISSED`**: 6, all field notation, a `‹…›` or a comment. These are F6 and F2-plausible.
- **`BASE-UNUSED`**: 2, both label slots (367356 slots 106-113 are the 8 fields of
  `CuspForm.HeckeGaloisRepDatum`; 261295 is `AlgHom.toRingHom`/`commutes'`). That is F3.
- **`SPELL-CONST`**: `Coalgebra.comul`/`counit` and `MeasureTheory.volume` (export aliases), and
  `.of_natIso` (leading dot). That is F5.
- **`SPELL-FIELD`**: 186. That is F6.
- **`SLOT-WRONGDECL`**: 2. Both are leftover keywords, not wrong declarations. The sample of 200 has
  about a 0.05 % chance per row of containing an F4 slot, which is why no reviewer met one.

---

## 4 · Fragility register (labels lane)

Ranked by silence × blast radius. `corpus_id` folds input digests and `labels = dep_indexed_v3t`,
**not code**, so a label-rule edit that keeps the same inputs rebuilds to the SAME `corpus_id` with
different arrays.

### FR-L1 · The v3 → v2 fallback, and its binder set
**Code:** `scmd/tok/align.py:549-553` (a miss falls through) → `:583` `hits = by_suffix.get(txt)`,
`:589-599` (projection rescue gated on `txt.split(".", 1)[0] not in binders`), `:628-633`
(`if txt in binders …`), `:651-655` (`in_term = used is not None and o.dep in used`). `binders` comes
from `scmd/lean/deps.py:642-701`, which reads no `variable` command.
**Holds:** 60,675 text-decided proof pointers (0.747 %), ≥ 55,155 of them on non-references, in 22,610
rows. `corpus_id d8edcd75…`.
**Silent failure:** any of the following moves tens of thousands of pointers and changes no count the
freeze reports:
- adding one binding head to `_BINDING_HEADS`;
- changing a stop character;
- widening `NON_IDENTIFIER_TOKENS`;
- a mathlib bump adding `variable (v : …)` sections.

What stays put:
- `render_exact_frac` stays 1.0, because the string is intact;
- `sufficiency_frac` stays 1.0 (F8);
- `unpointed_gold_frac` barely moves, because these pointers point at slots that are pointed elsewhere
  anyway.

**Guarded by:** `tests/unit/test_tok_align.py:637` asserts the fallback EXISTS, on `mul_comm`.
`:643` guards one case label under v3 with a reference. **No test feeds a section variable, an rcases
`rfl`, `R[X]`, or `suffices … from` to the fallback**, so no test can fail on this class.

### FR-L2 · The label exemption is one shape of label
**Code:** `tools/corpus/ilean_occurrences.py:117-119` (`_is_alternative_label` only) → deps
`scmd/data/ilean_deps.py:124`; rewrite guard `scmd/tok/align.py:380-397` (`({,` + immediate `:=`);
target path `scmd/data/build.py:564-575`, which has no guard.
**Holds:** 34,043 label-only slots in 10,279 rows; 21,141 + ≥ 3,374 label pointers; the whole of
`unpointed_gold_frac` (11,888/11,890).
**Silent failure:**
- A style change in the sources flips thousands of slots between pointed and unpointed while every gate
  stays green: newline versus comma fields, `where` versus `{}`.
- Extending the guard without extending the deps rule turns 21,141 pointed label slots into unpointed
  ones. `unpointed_gold_frac` would then jump about 3×, and it is report-only.

**Guarded by:** `tests/unit/test_tok_align.py:384`, which covers the comma/brace form only. Nothing
asserts that a label never becomes a dep.

### FR-L3 · Premise types keyed by a demangled name
**Code:** `scmd/lean/ilean.py:157` (`name.partition(".0.")`) and `:63` (`c["n"]`, dropping `c["m"]`);
`scmd/data/cli.py:179-180` (`if name in cited and name not in types and d.get("pp_type")`);
`scmd/data/build.py:649` (`premise_cache.get(d)`).
**Holds:** 3,659 slots rendered from another module's record, 342 of them with a different statement
(233 rows), plus 91 ambiguous and different.
**Silent failure:** every new source that reuses common private names (`aux`, `I`, `key`, `main`)
raises the rate. A change in records order reshuffles which statement wins. Nothing errors, and every
count stays equal.
**Guarded by:** nothing.

### FR-L4 · `written_matches` as the extraction filter
**Code:** `scmd/lean/ilean.py:161-167`, applied at `:218` and `:231`.
**Holds:** what BASE can contain. It drops 12.3 % of proof and 20.5 % of statement references, among
them 37,425 written references (aliases, leading dots, ascribed ranges).
**Silent failure:**
- Accepting the notation class to fix aliases would put `Rat`, `Nat`, `Complex` and
  `NumberField.RingOfIntegers` in about 340 k rows' BASE: 2.9 M references, and a K shift.
- Tightening it would drop written names.

The occurrences sha moves, and so `corpus_id` does. But every gate stays green, and `sufficiency_frac`
reads 1.0 in both directions.
**Guarded by:** `tests/unit/test_lean_ilean.py:25`, which pins `ℕ` and `1` as refused. It can fail for
those two shapes only.

### FR-L5 · `sufficiency_frac` is a count identity
**Code:** `scmd/data/build.py:821` `if len(ex["premises"]) != want:`; `scmd/data/cli.py:2666`.
**Holds:** `v5c.sufficiency_frac = 1.0`, a `do_not_proceed_if` gate.
**Silent failure:** any upstream change that SHRINKS the deps still reads 1.0, because the check compares
the shard with the same deps. That includes the occurrences filter, the cont rule and the label rule.
**Guarded by:** nothing that reads a proof. The lexer audit is the only independent instrument, and it
gates only the FLT and private classes.

### FR-L6 · `read_stamps(probe=4096)`
**Code:** `scmd/data/ilean_deps.py:246-256`.
**Holds:** "a deps file resolved under one boundary and built under another is refused". True today:
there is 1 stamp across 68,198 lines.
**Silent failure:** a deps file assembled from two runs, whose second part starts past line 4,096,
passes `check_stamp`.
**Guarded by:** `tests/unit/test_ilean_deps.py:86`, on a two-line file. It cannot see the probe limit.

### FR-L7 · Target occurrences built straight from references
**Code:** `scmd/data/build.py:564-575`, with `scmd/tok/corpus.py:282-284`.
**Holds:** 6,666,982 target pointers, all reference-confirmed.
**Silent failure:**
- 607 `@` swallowed;
- every statement field label pointed;
- a future `.ilean` that records an extra range at the same identifier shifts pointers without error.

**Guarded by:** `tests/unit/test_data_build_cmd_seam.py:525`, which covers one reference in one row.

### FR-L8 · Atlas defaults of 0 on keys a deps record does not carry
**Code:** `scmd/data/atlas.py:937-941`.
**Holds:** eight `base` columns, which read 0 on every row of `d8edcd75…`.
**Silent failure:** any deps format without those keys reads as "0 confirmed, 0 used constants", and it
sits beside a `_readme` that says -1 is the only "not measurable".
**Guarded by:** nothing checks the column against the deps format.

---

## 5 · Proposed actions

| # | action | cost | unblocks | needs a gate? | owner |
|---|---|---|---|---|---|
| L1 | Under v3, restrict the text-rule fallback to regions `.ilean` provably does not cover (`simp? … says`, `‹…›`, `(by … : T)` ascriptions, `aesop`/`grind` arguments). Feed `local_binders` the file's `variable` binders, or better the elaborator's binder table. Never apply the `used_constants` case-label rescue when v3 is on | ~1 day code + the 3.6 h rebuild | 55 k false pointers in 22.6 k rows; F2 | no (code); the rebuild is the maintainer's | working thread → maintainer |
| L2 | Extend the label exemption to structure-instance field labels at the DEPS stage (flag `NAME binders* :=` inside `{}`/`where`/`with` in `_flags`, statement and proof), and in the target path | ~0.5 day + rebuild | Article 3(a)2 compliance; removes 34,043 slots and ~24.5 k pointers; `unpointed_gold_frac` → ~0 | no | working thread |
| L3 | Key premise renderings by `(declaring module, name)` for privates and multi-module names, using `.ilean`'s `c.m`; refuse when unresolvable | ~3 h + rebuild | 342 + 91 wrong-statement slots (F4); Article 9 | no | working thread |
| L4 | Rule on field notation, projection-by-index, leading-dot identifiers and `export` aliases: Article 1(a)'s "every occurrence … is ONE token" against the Definitions' "first piece". Measured stakes: 4,425,323 / 740,917 / 27,903 / 6,411 occurrences | decision | the constitution's internal consistency; reason (3) | **yes** (constitution amendment + compliance suite) | **maintainer** |
| L5 | Gold-render oracle on a stratified sample of the 4,212 rows whose text-rule pointers are not `rfl` patterns: render the labels back and verify | Lean, ~15 min at 8 workers (node1 or `lean8`) | confirms that F2 breaks meaning, not just labels | no | working thread |
| L6 | Add a report-only, non-tautological sufficiency row: the lexer audit with each row's `open` list, target side included (`rows_target_outside` 1.92 % already sits in `audit.json` with no `[S43c]` row) | ~2 h | an instrument that can disagree with the builder | **yes** (a new row; the window for v5c is closed, so it is a v5d pre-registration) | **maintainer** |
| L7 | Make `scmd/data/atlas.py:937-941` write -1 when the deps record lacks the key; re-export the v5c atlas | ~30 min + ~7 min | F13 | no | working thread |
| L8 | Append F9 (≥ 287,789 target pointers inside proof text, 8,790 rows) to GAP-M2-032's ledger text, and F3's attribution of `unpointed_gold_frac` to the report's reading | ~30 min | a ledger that says what the gap costs the labels | no (ledger) | `stage-audit` |
| L9 | `check_stamp` over the whole file, not the first 4,096 lines | ~20 min | FR-L6 | no | working thread |
| L10 | Article 8: the evaluator loads the corpus spec's boundary (`** minus A`) instead of `NameUniverse` prefixes | ~1 day | eval ≠ training contract on 8.2 % of slots (F14) | no (code); constitution already requires it | working thread |

- **L1 and L2 are the ones to do before any v5c-derived run trains**: together they remove about 80 k
  false pointer labels and 34 k label slots. Both change arrays without changing `corpus_id`'s inputs,
  so the rebuild must say so in its manifest (a new `labels` tag).
- **L4 is the only one that decides what "true" means for 5.2 M occurrences.**
- L5 is the one Lean check this lane recommends.
- **Deliberately not proposed:** per-cause counters for the text-rule fallback that produce nothing
  until a rebuild. L1 changes the rule itself.

---

## 6 · What I did not measure, and why

- **Whether the rendered gold of F2's 4,212 rows still elaborates.** This needs Lean (L5). The claim
  that meaning breaks rests on reading the source, with a manual 72/80 sample.
- **Never-run branches exactly** (GAP-M2-034). Which branch ran is an elaboration fact. Only the
  enrichment bound of F15 is given.
- **The default simp set at mathlib `db584cd6`.** Needs Lean. 97,393 is the v4.31 pin's figure.
- **Kernel-term surplus per row.** The atlas `surplus` join is empty (plan E stopped at `roundtrip`), so
  spans' `used_constants` stand in (F7). They are a per-span, not a kernel-term, account.
- **Field labels in newline-separated statement structures.** `_from_source` collapses the target's
  whitespace, so F3's target count is a lower bound. That the collapse also changes the statement's
  syntax is the tokenization lane's question.
- **The lexer audit's 13,399 target-outside rows and 1,450 target in-base-unpointed rows.** Not
  decomposed; F5 and F10 explain part of them.
- **The F4 "not own module" slots.** Which copy the citing module imports is recorded in `.ilean`'s
  `c.m`, which I did not join. 91 slots are reported as ambiguous and different.
- **Anything about distractors.** At assembly, slot names are randomised and distractors drawn. That is
  another lane.

---

## 7 · Re-derivation

All commands run from `/data/scmd/scratch/v5c-review/tmp/labels` with
`PYTHONNOUSERSITE=1 OMP_NUM_THREADS=2 ~/miniconda3/envs/scmd/bin/python`. `pass_a.py` must run first,
because the rest read its index.

| figure | command | wall |
|---|---|---|
| index | `pass_a.py 8` | 7 s |
| F1, F3, F6, F10 (all rows) | `pass_b3.py 12 1` → `pass_b_full_v3.json`, `pass_b_full_v3_rows.npy` | 30 s |
| F2 classes and rows | `pass_c3.py` → `pass_c3.json` (needs pass_b3's npy) | 10 s |
| build-code reproduction | `pass_d.py 3000 20260928` | 6 s |
| F3's `unpointed_gold` attribution | `pass_g.py` | 10 s |
| F4 | `slot_identity3.py` | 60 s |
| F5 | `pass_e_full2.py` → `pass_e_full2.json` | 75-180 s |
| F7 | `pass_f2.py 20000` | 15 s |
| F9 | `pass_h.py` | 3 min |
