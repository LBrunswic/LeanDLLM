# Lane `refs` — references at scale, corpus_v5d-mathlibonly (`database_id 258bae4d0f4e1d05…`)

**Host:** node1. **Release:** `/data/scmd/scratch/v5d/ml-review/release/`.

**Code read:**
- scmd-bench at `3fe533f` (`/home/maxbrain/scmd-bench-v5d-reader`).
- LeanDLLM `9616663` plus the uncommitted view patch (`/home/maxbrain/LeanDLLM-v5d-view`).
- The Lean v4.33.1 source under `~/.elan`.

**How I ran it:**
- Every script is under `lanes/refs/scripts/` and every output under `lanes/refs/out/`.
- Each run went through `systemd-run --user --scope -p MemoryMax=8G … nice -n 15 ionice -c2 -n7`, one database-reading process at a time.
- The heaviest run peaked at 0.98 GB. Nothing used `row_text` or `render`, or built the whole-table index.

**What "all ok rows" means:**
- 185,361 `ok` rows. Their statements are 185,361 `stmt` renders.
- Their proofs went through the reader's own `proof_records_of`, one module at a time.
- Every ok proof aligned. `proof_records_of` raised no `FormatError` in any of my passes.

**Labels:** MEASURED means a script counted it. JUDGED means I read the cases.

---

## 0. What NC-11's unrecorded hits are

The lead's `nc11/hits.jsonl` holds 1,510 hits in 787 rows.

**Method:**
- I joined every target hit to its statement render (`hit_renders.py`).
- I classified each hit from the render's own spans (`classify_target_hits.py`).
- I classified every proof hit from the stored proof and the records the reader maps into it (`classify_proof_hits.py`).
- After those two scripts, **no hit is left unclassified**.
- Reading checks:
  - a seeded sample of the `universe` class (12) and of the dup class (8 + 13);
  - all 74 proof hits, scripted, with the 16 non-trivial ones read.

**`ok` rows** (rows in parentheses):

| part | NC-11 shape | class (mine) | hits (rows) | verdict |
|---|---|---|---|---|
| target | UNRECORDED (503, 364 rows) | **dup_position** | 195 (150) | **real defect, not recorded** (REFS-01) |
| | | **`%` notation** (`mfderiv%` 123, `HasMFDerivAt%` 46) | 169 (111) | documented GAP-M2-037 class, misfiled by the instrument (REFS-02) |
| | | universe name (`u`/`v`/`w` resolved via namespace) | 136 (100) | instrument FP (REFS-06) |
| | | `Type` → `PSet.Type` | 3 (3) | instrument FP |
| target | notation_front (GAP-M2-037) | `mfderiv[` 113, `HasMFDerivAt[` 70, `Continuous[` 43, `IsOpen[` 39, `IsClosed[` 12, `closure[` 3 | 280 (202) | documented class, but 97 of the 280 are topology notation that FORMAT does not mention (REFS-02) |
| target | autoparam_tactic (GAP-M2-038) | `image_nonempty.mpr` | 1 (1) | residual (REFS-12) |
| proof | UNRECORDED (74, 52 rows) | case tags and alternative names (`case cons.left =>`, `\| @cons x =>`, `next x =>`) | 22 (13) | FP |
| | | `%` notation (`mfderiv%` 10, `TangentSpace%` 6, `tangentMap%` 1) | 17 (13) | hidden constant, notation class (REFS-02) |
| | | universe in `.{max w v₂}` | 12 (8) | FP |
| | | **locals the canonical rename missed** (`lt`, `le`, `h`, `f₁`, `f₂`) | 11 (6) | FP as constants; **an Article-4 defect** (REFS-03) |
| | | `iterate` (tactic) | 6 (6) | FP |
| | | `open scoped Fin.CommRing in` | 4 (4) | FP |
| | | `where aux` helper (definition site and its use) | 2 (2) | FP |
| proof | notation_front | `mfderiv[` 33, `HasMFDerivAt[` 4, `tangentMap` 1, `AEMeasurable` 1 | 39 (17) | hidden constants; filed under the render gap although no render is involved (REFS-12) |
| proof | aesop_rule / by_ascription | 3 rule names, 3 rule-**set** names, `cell` | 6 + 1 | 4 real GAP-M2-036 residuals, 3 FP (REFS-12) |

**`not_written` target** (575 unrecorded):
- 509 universe names (FP)
- 55 dup_position (real)
- 7 `%` notation
- 3 `max` → `Equiv.max` (FP)
- 1 Name literal `` `CommSemiring `` (FP)

**`refused` target** (12 unrecorded): 5 universe, 4 dup, 3 `%`.

**All statuses together** (1,164 unrecorded hits):
- 254 are the new real defect.
- 196 are the documented notation class, misfiled.
- 703 are instrument false positives.
- 11 are missed-rename locals.

**What this costs the view.** The view refuses every row with any NC-11 hit (`scmd/data/view/build.py:222-226`). That is 595 ok rows. **135 of them carry only false-positive hits** (100 of those are universe-only), so they are dropped for nothing.

---

## MAJOR

### REFS-01 — A delaborator position printed twice gets spans on one copy only, so its constants are spelled with no reference (not recorded anywhere)

**Mechanism (code):**
- scmd-export keeps **one span per position** for a name. `Render.lean:840-858` picks `best`, the shortest trimmed text carrying the tag, and does a single `out.push`. Only a `notation` position keeps every minimal span.
- FORMAT.md:366-368 states "A name keeps one span, its shortest text". It never considers that **Lean can print one position more than once.**

**Where Lean prints a position twice (Lean v4.33.1 `Delaborator/Builtins.lean`):**
- **Arrow fold, 1071-1072:** for a group of non-dependent binders with equal domains, it runs `let stxT ← mstxT; curNames.foldrM (fun _ stxBody => `($stxT → $stxBody))`, reusing one `stxT`.
- **Regroup, 1031-1033:** when dependency changes, the next binder's domain is printed for the previous group and then again for its own.
- **Double ascription:** a coercion's target-type ascription inside a `pp.analyze` ascription of the same subterm.

**Effect.** Copies 2…k of the type carry no head span. Their bound locals carry no local span either.

**MEASURED** (`render_scan.py`: an independent lexical scan of every render, exact-name lookup outside every head/notation span; `row_counts.py`):

| where | occurrences | rows / renders |
|---|---|---|
| ok row statements | 195 | 150 rows |
| not_written | 55 | 46 rows |
| refused | 4 | 4 rows |
| other `sig` renders (slot texts) | 1,482 | 436 renders |

- In ok statements, 145 of the 195 are an immediately repeated arrow copy. The rest are copies three or more apart, a regroup, or an ascription; I read 13 of these and all are the same mechanism.
- This matches NC-11's ok-target count exactly (195 = 195, the same rows and offsets).

**Examples:**
- Row 80667 `Filter.lift_lift'_same_eq_lift'`: `{x₃ : Set x₀ → Set x₀ → Set x₁}`. The first copy has a node span (pos 21828) and a head span (pos 87312). The second `Set x₀` at [66,72) has no span at all.
- Row 104756 `Int.bitwise_bit`: in `(x₀ : Bool → Bool → Bool)`, the second `Bool` has no span (the first has pos 324, the third pos 325).
- Row 19934 (regroup): `BoxIntegral.Box x₀ → (x₆ : BoxIntegral.Box x₀) → …`.
- Row 183628 (double ascription): `((↑… : WithZero.{0} (Multiplicative.{0} ℤ)) : WithZero.{0} (Multiplicative.{0} ℤ))`.

**Reach into BASE slots** (`exposure.py`, `gold_exposure.py`). A view shows a constant's `sig` render as its slot (`ScmdbTextLayer.signature`). The view's spelled-constant refusal reads only the statement and the proof (build.py:155-166), never a slot.
- **1,040 ok rows** have a GOLD constant (the view's depth-1 set; 248 constants) whose slot text spells a constant with no span. Example: `List.Perm`'s signature `List x₀ → List x₀ → Prop`.
- Counting by kernel `references` instead: 293 constants, 3,882 ok rows (2,460 of them through a constructor).

**Verdict: a real Article-1 defect at the database level, in no recorded gap.**

### REFS-02 — The GAP-M2-037 residual is larger and broader than FORMAT says, and NC-11 sees only part of it

**What FORMAT says** (FORMAT.md:369-370): manifold notation is the case "met", in "3 rows of the compliance subset's 8,355" (0.04%).

**What full Mathlib shows** (MEASURED, `exposure.py`, `row_counts.py`):
- **550 of 185,361 ok statements (0.30%)** contain a notation front with no reference span. There is no head span and no notation span; only node spans.
- Also 47 not_written rows, 3 refused rows and 22 other renders.

Ok-statement occurrences by front:

| family | front: occurrences |
|---|---|
| manifold | `MDiffAt[` 243, `mfderiv%` 133, `MDiff[` 115, `mfderiv[` 113, `T%` 88, `UniqueMDiffAt[` 72, `HasMFDerivAt[` 70, `UniqueMDiff[` 51, `HasMFDerivAt%` 46, `d%` 32, `d[` 27 |
| topology | `Continuous[` 43, `IsOpen[` 39, `IsClosed[` 12, `closure[` 3 |

**Why the spans are missing:**
- Topology: Mathlib's own `app_delab`s (`Topology/Defs/Basic.lean:212-224`) print `IsOpen[$x]`, `Continuous[$x, $y]` with no tag on any token. Example: row 107815 `IsClosed.mono`, where `IsClosed[x₁] x₃` has only node spans.
- Manifold: the notations are `scoped elab`s (`Geometry/Manifold/Notation.lean:827-923`).

**What NC-11 can and cannot see:**
- It sees only fronts spelled like a constant: **297 ok rows**.
- It files the `%` forms as UNRECORDED (169 ok-target hits plus 17 proof hits), because `unrecorded_shape` checks only for `[` (compliance.py:507-508).
- It cannot see `MDiffAt[`, `MDiff[`, `T%`, `UniqueMDiffAt[`, `UniqueMDiff[`, `d%`, `d[`: 628 ok-statement occurrences.
- The view refuses the 297 visible rows. **The other 253 pass with their constant hidden.**

**Two descriptions are wrong:**
- The instrument's comment "the notation's span sits on another token" (compliance.py:473): there is no span at all.
- For `mfderiv[s] f x` the hidden constant is `mfderivWithin` (Notation.lean:923), not `mfderiv`, so the hit names the wrong constant.

**Slots** (`gold_exposure.py`): 563 ok rows have a GOLD premise (215 constants) whose slot text has such a front.

The suite's strict xfail on bundle150 comes from exactly this class (row 243957, two `mfderiv[` hits).

### REFS-03 — Article 4 fails silently: locals the canonical rename missed keep their author names

**MEASURED** (`details.py`). I counted `fvar` occurrences that are original, of syntax kind `ident`, whose proof text is a single non-canonical identifier and not `this`. `this` is never renamed by design (Elab.lean:913-915).
- **2,354 occurrences, 287 distinct names, 938 ok rows (0.51%).**
- Top names (occurrences / rows): `h` 643/326, `f` 85/23, `hn` 67/31, `h'` 57/28, `S` 57/23, `hab` 55/18.

**Mechanism** (JUDGED from the records of rows 48721, 52752, 74311, 75895, 85797, 18368). `proofRename` (Elab.lean:923-937) gives a written name a canonical one only when a binder record inside the proof carries exactly that text and a non-hygienic name. Uses are renamed only if their text is already in that table (939-941). Two shapes miss:
- **(a) No binder record carries the name; only its uses are recorded:**
  - `wlog lt : x₂ < x₃` (75895)
  - `split_ifs with h1` (85797)
  - a term-mode match-pattern variable, `| (r : ℝ≥0), (s : ℝ≥0) =>` (74311)
  - names that `introv` takes from the goal (52752)
- **(b) The binder record's name has macro scopes:** `generalize_proofs … h1 h2` (48721; the local is `pf._@…_hyg.101`).

**Why it matters:**
- The proof is left half-renamed, which is exactly the outcome Canon.lean:24-25 says the rename refuses.
- **Neither validator can see it.** The reader's `locals_are_canonical` (scmdb_reader.py:803-806) and LeanDLLM's `test_database_locals_are_canonical` both read only render locals and the `renamed` pairs.
- It also feeds NC-11 false positives: `lt` → `Equiv.lt`, `h` → `Besicovitch.SatelliteConfig.h`, and `f₁` → another module's private `f₁`.

**This is a lower bound:** a local with no `fvar` record at its use is not counted.

---

## MINOR

### REFS-04 — The syntax pass records 21 non-reference identifiers as constant references

The syntax pass resolves identifiers that no info node accounts for (`U` records). There are 792 such occurrences in ok proofs; the full list is in `details.json`.

**21 are not references, and the view makes each one a denoting `term`** (MEASURED; all 21 read):

| shape | count | examples |
|---|---|---|
| namespaces in `open [scoped] X in` | 9 | rows 58480 `ContinuousFunctionalCalculus`, 213441 `UniformSpace` and `TopologicalSpace.vietoris`, 250351 `IntermediateField`, 239124 `IsSimpleOrder` |
| aesop rule-set names | 2 | `rule_sets := [Sym2]` → `Sym2` |
| universe name | 1 | `isSheaf_iff.{w}` → `CategoryTheory.Presheaf.w` |
| `rfl` binders | 9 | `intro rfl` ×7, `contrapose … with rfl`, `filter_upwards … with … rfl` |

**Cause.** `Elab.lean:404-415` (`unattributed`) excludes only `Render.notReferenceParents` (Render.lean:279-284). That list has no open-command kinds, no Aesop `ruleSetSpec`, no level syntax, and no intro/contrapose/filter_upwards binders. The rename keeps its own `levels` list (Elab.lean:947-949) that the syntax pass does not use.

**The rest look right** (JUDGED): a seeded sample (20261003) of 38 of the other 771 is all real references: `‹T›`, `(by tac : T)` types, aesop rules, `simp? … says` lists, match-pattern ascriptions.

### REFS-06 — NC-11 false positives: 703 of the 1,164 unrecorded hits

**MEASURED** (`classify_*_hits.py`):

| class | hits | example |
|---|---|---|
| universe names via the namespace | 662 (136 ok target, 509 not_written, 5 refused, 12 proof) | row 218979 `{x₀ : Type u}` → `WeierstrassCurve.VariableChange.u` |
| `Type`, `max`, a Name literal | 7 | row 163498 `Type` → `PSet.Type` |
| case tags and alternative names | 22 | |
| `iterate` | 6 | |
| `open … in` namespaces | 4 | |
| `where` helpers | 2 | |
| aesop rule-set names (inside the recorded `aesop_rule` shape) | 3 | `Sym2` |

**Causes in LeanDLLM's code:**
- `_spelled_at` (compliance.py:350-373) has no universe, sort or case-tag rule.
- `TACTIC_WORDS` (compliance.py:66-71) lacks `iterate` and `next`.
- The name universe lists private constants of other modules under their user names with no module restriction (compliance.py:578-580; compliance_bundle.py:221-226). So `f₁` and `aux` resolve anywhere.

The view runs the same instrument (build.py:155-166, whole name table) and refuses on any hit. Hence the 135 ok rows lost for nothing (§0).

### REFS-07 — NC-11 false negatives, a bundle-dependent result, and limited recall

**(a) False negatives from type ascriptions** (MEASURED). `binder_names` reads a type ascription `(mfderiv% x₉ x₁₀ : T)` as a binder group (`_GROUP`, compliance.py:79, 87-93). It then blocks `mfderiv` for the whole row.
- 10 real hits are missed in rows 243973, 243982, 243983 and 244000.
- My independent render scan finds them; `debug_row.py` shows the block.

**(b) A row's result depends on the other rows in the bundle** (MEASURED, `nc11_crosscheck.py`).
- The bundle's name-table slice is built from whole atoms (compliance_bundle.py:220-226).
- `resolve` falls back to dotted prefixes (deps.py:617-622), which may need a name the slice left out.
- So in a 2,777-row bundle, the `image_nonempty.mpr` hit of rows 84968 and 84970 vanishes. It exists in the full run because some other row's atom brought `Finset.image_nonempty` into the slice.
- The view uses the whole table, so it is not affected.

**(c) Recall in proofs** (MEASURED, `proof_scan.py`). Views carry no `opens` (compliance.py:569-574). Of the 689,125 term-kind proof references, had their spans been missing:

| outcome | count |
|---|---|
| right constant named | 539,583 (78.3%) |
| unresolved (no opens) | 108,171 |
| another constant named | 9,368 |
| skipped as `NON_IDENTIFIER_TOKENS` | 31,914 |

Field-notation pieces (265,386) and leading dots (6,852) are never read.

**Blind tokens** (JUDGED): I read 40 unspanned `rfl`/`congr`/`positivity`/`bound`/`norm_num` tokens at non-head positions. None was a missing reference: they were patterns, `congr(…)` quotes, `(disch := positivity)`, and named arguments.

### REFS-10 — The kernel/text gap (item 4)

**MEASURED** (`proof_scan.py`; `kernel_gap_rows.jsonl`; depth-1 exactly as `DbRow.depth1` builds it):
- Kernel references in ok rows: 8,352,712 (mean 45.1 per row, median 31).
- Of these, the text denotes 1,765,171 (21.1%). The median row has 8 depth-1 constants; 136 rows have none.

**Article 3's surplus** (kernel references the text never denotes): **6,587,541** in total.
- Per row: mean 35.5, median 23, p90 79, p99 205, max 791. 999 rows have none.
- By role: instance 3,456,669; premise 1,012,466; definition 691,941; inductive 596,654; projection 587,966; class 104,772; constructor 83,476; recursor 52,913.
- 541,057 of the surplus are named by a notation span. The other 6,046,484 appear in no span at all.
- Most common (rows): `Eq` 130,479; `congrArg` 90,950; `OfNat.ofNat` 68,837; `id` 66,098; `Eq.mpr` 61,189; `DFunLike.coe` 55,812; `Eq.trans` 55,053; `Membership.mem` 54,150; `Nat` 48,144; `True` 47,198; `of_eq_true` 46,328; `Eq.refl` 45,853.

**The other direction matters to a view.**
- **27,231 text-denoted constants, in 15,614 ok rows (8.4%), are not kernel `references`.**
- By role: premise 23,685, definition 2,699.
- Typical cases are unused simp arguments and rfl-lemmas: `Function.comp_apply` 747, `Set.mem_ofPred_eq` 573, `smul_eq_mul` 535, `ne_eq` 523, `Set` 434.
- So BASE cannot be derived from `references` alone, or those pointers have no slot.

### REFS-12 — Residuals inside the recorded shapes

**GAP-M2-038:** 2 hits (rows 84968 and 84970), `exact image_nonempty.mpr (h.imp …)`.
- A dotted identifier with a field projection is filtered out (Render.lean:305-306, `fs.isEmpty`).
- The stored tactic keeps the author's local `h`, so a statement render shows a non-canonical local.

**GAP-M2-036:**
- 3 real rule names the syntax pass left unresolved: `orderMonoidWithZeroHom`, `sqrt`, `im_eq_zero` (rows 124141, 178373, 178393).
- 1 by-ascription hit: `cell` (row 213211).
- The other 3 `aesop_rule` hits are rule-set names (rows 209075, 209076, 209214) and are false positives.

**Attribution:** the 39 proof-side `mfderiv[`/`HasMFDerivAt[` hits are filed under GAP-M2-037, a render gap. In proofs no render is involved: Mathlib's custom `elab` records no TermInfo, which is GAP-M2-036's class.

---

## GOOD (verified everywhere, or exactly)

### REFS-05 — The lead's NC-11 run reproduces exactly from my own inputs

**My input path** (MEASURED, `nc11_crosscheck.py`):
- Stream only the needed renders.
- Build the target spans from them using the `span_kind` mapping.
- Take proof references from `proof_records_of` plus the view's `_proof` classification (the patched tree).
- Call `database_views`, `database_name_universe` and `unreferenced_occurrences` exactly as `nc11_all.py` does.

**Result.** With the whole name table, **all 2,777 rows match:** 2,000 rows from `random.Random(20261003)` plus all 787 hit rows, 1,510 hits on each side. 10 of the 2,000 random rows have hits.

**bundle150 on the suite** (`SCMD_TIERS=unit,measure`, from `/home/maxbrain/LeanDLLM-v5d-view`):
- 7 tests: 6 passed, 1 xfailed (strict).
  - passed: `names_its_database`, `reference_spans_are_well_formed`, `every_constant_spelled_outside_a_reference_is_a_recorded_gap`, `text_has_no_comment`, `declares_its_ambient_constants`, `locals_are_canonical`
  - xfailed (strict): `no_constant_is_spelled_outside_a_reference`
- The xfail is row 243957's two `mfderiv[` hits, the same hits as the full run (`out/bundle150_hits.txt`).

**The view patch** (MEASURED, grep over all module records):
- 0 hits involve an option name.
- The 10,922 option occurrences with `const: null` are 6,909 `backward.isDefEq.respectTransparency`, 3,980 `….types`, 26 `linter.checkUnivs` and 7 `linter.defProp`.
- 10,913 of them sit under command-level `set_option … in` (macro `Lean.Parser.Command.in`). **Only 5 lie inside ok proof spans**, which is still enough to crash the unpatched view.

### REFS-08 — Item 3: every original constant occurrence in ok proofs reads as an allowed shape

**MEASURED** (`proof_scan.py`, `details.py`) over 985,605 original occurrences (prov `term`/`syntax`, not a binder). **None is outside the allowed shapes.**

| shape | count |
|---|---|
| exact name | 381,562 |
| dotted suffix | 313,544 |
| field piece | 226,034 |
| numeric field piece (`h.1` → `And.left`, `.2` → `Iff.mpr`, `Subtype.val`, `Prod.fst`, …) | 39,352 |
| notation token | 16,997 |
| leading dot | 6,902 |
| `_root_.` | 1,145 |
| alias | 69 |

The 69 aliases, all read:
- 64 `export`ed names, e.g. `Finset.mem_antidiagonal` → `Finset.HasAntidiagonal.mem_antidiagonal`, `MeasureTheory.volume`.
- 4 escaped names: `«h»`, `«forall»` ×2, `«exists»`.
- 1 renaming open: `max'` from `open IsFiltered renaming max → max'` (row 143959).

**For view decoders:** numeric pieces and escaped names are `field_notation` and `alias` references. A decoder has to write them back as `.1` and `«h»`.

### REFS-09 — Item 1 distributions (MEASURED)

**Statement renders of ok rows:**

| span kind | count | carries a const_id |
|---|---|---|
| head | 1,817,820 | yes |
| notation | 744,666 | yes |
| label | 4,371 | never |
| node | 2,596,898 | no |
| bvar | 4,102,365 | no |
| other | 504 | no |
| head_abbrev | 0 | — |
| binder | 0 | — |

So statements carry **2,562,486 references** (head + notation).

**Proof occurrences inside ok proof spans:**

| provenance | count |
|---|---|
| fvar | 1,282,579 |
| term | 1,217,283 (984,818 original) |
| field | 8,741 |
| auxlocal | 831 |
| syntax | 792 |
| option | 5 (all `const: null`) |
| docelab | 0 |

- `term` by syntax kind: ident 922,816; identProj 268,700; dotIdent 7,977; other notation syntax kinds 17,790.
- Top `syntax` parents: app 385, Aesop `featIdent` 279, proj 26, `term_*_` 23, `simpLemma` 21, `typeAscription` 13.

**Whole database** (`occ` records): term 5,181,231; fvar 8,845,821; auxlocal 244,052; field 78,436; option 16,968; syntax 1,495; docelab 0. The total, 14,368,003, equals VALIDATE `n_occ`.

**Written-out notation** (`row_refs`):
- 5,812 stored in 162 rows: 5,799 term, 12 field, 1 syntax.
- 619 are placed by the reader inside written-out notation, which equals VALIDATE `n_placed`.

**View kinds in ok proofs:**

| view kind | count |
|---|---|
| term | 689,125 |
| field_notation | 265,386 |
| notation | 249,388 |
| label | 14,668 |
| leading_dot | 6,852 |
| option | 1,323 |
| auxlocal | 826 |
| alias | 69 |

That is 1,227,637 proof references, of which 961,432 are denoting.

### REFS-11 — Item 5: v5c's pointer defects are gone

All MEASURED over every ok proof, except where noted.

| v5c defect | v5d result |
|---|---|
| (a) `rfl` in an rcases/obtain/rintro **pattern** recorded as a constant | **0**, by a precise pattern-part test. 11,008 pattern `rfl` tokens carry no span, which is correct. |
| (b) a local read as a constant (`v` ↦ `Valued.v`) | **0** constant occurrences at a local's position. 12 term occurrences match a local name written elsewhere in the proof; I read all 12, and each is Lean's own constant TermInfo. |
| (c) structure-instance field labels | all 8,741 proof occurrences have `prov: field` and become `label`. The 4,371 statement `label` spans never carry a const. **0 recorded as term.** |
| (d) case labels | 5,927 `prov: term` occurrences inside case-alternative spans, as documented (FORMAT.md:313-317). The view makes **all 5,927 `label`; 0 denoting.** |

Configuration-option labels such as `(occs := [1])` and `(castMode := .all)`: 7, all classified `option`.

The only residue is REFS-04's 9 `intro rfl`-type binders.

---

## What I could not check, and why

- **No Lean.** I did not test whether rows with REFS-01/02 defects, or REFS-03's half-renamed proofs, still decode and elaborate after a view rewrites them. The brief does not allow `rowcheck`.
- **REFS-03 is a lower bound.** It counts only `fvar` records. A local whose uses carry no record is missed; so is `this`, by design.
- **NC-11 recall (REFS-07c) is approximate.** It uses `binder_names(proof)` only and the first atom of each reference's text.
- **The render scan relies on exact-name lookup.** That is right for renders, which print full names in the root namespace with no opens. It would miss an abbreviated name, but ok statements have 0 `head_abbrev` spans.
- **REFS-01's breakdown by producer is partial.** 145 of 195 are adjacent arrow repeats. I read 13 of the other 50, and the share of regroups versus double ascriptions among them is not counted.
- **The dup copies' missing `locals` spans** are recorded but not measured downstream.
- **Slot exposure counts GOLD and reference slots only.** Distractor slots (any constant) were not counted.
- **Syntax-pass occurrences:** 21 read in full, 38 of the other 771 sampled. The remaining 733 are unread.

## Files

**Scripts** (`/data/scmd/scratch/v5d/ml-review/lanes/refs/scripts/`):
- `consts_table.py`
- `hit_renders.py`, `classify_target_hits.py`, `classify_proof_hits.py`
- `render_scan.py`, `proof_scan.py`, `details.py`
- `nc11_crosscheck.py`, `bundle150_hits.py`
- `exposure.py`, `gold_exposure.py`, `row_counts.py`
- `debug_row.py`, `debug_locals.py`
- `write_findings.py`

**Outputs** (`/data/scmd/scratch/v5d/ml-review/lanes/refs/out/`):
- `target_hit_classes.json`, `proof_hit_classes.json`
- `render_scan.json`, `render_unref.jsonl`, `proof_scan.json`, `details.json`
- `nc11_crosscheck.json`, `test_database_bundle150.log`, `bundle150_hits.txt`
- `exposure.json`, `gold_exposure.json`, `row_counts.json`
- `kernel_gap_rows.jsonl`, `stmt_refs.jsonl`, `proof_examples.jsonl`

**Findings:** `/data/scmd/scratch/v5d/ml-review/lanes/refs/findings.json` (12 entries).
