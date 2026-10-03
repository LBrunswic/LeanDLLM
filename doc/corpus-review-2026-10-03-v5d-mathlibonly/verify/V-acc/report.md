# V-acc: verification of lane `accounting` (corpus_v5d-mathlibonly, database_id 258bae4d…11316)

Verifier V-acc, on node1, 2026-10-03.
- **What was read:** the release at `/data/scmd/scratch/v5d/ml-review/release/`, the builder at `/home/maxbrain/scmd-bench-v5d-reader` (3fe533f) and Mathlib at the pin (`db584cd6`, the workspace checkout).
- **What was copied:** three files from the remote build dir, by read-only `cat`, into `V-acc/out/`. Each is byte-identical to its stage file:
  - `roundtrip-9dd75b5f003ad5d3/sufficiency.jsonl` (sha256 a0179e81…, equal to that stage's `_MANIFEST.json` digest);
  - `elab-56732a01783d10aa/_RUNINFO.json` (identical to the lane's copy);
  - `render-ac98abd0d3d65c6b/_RUNINFO.json` (identical to the lane's copy).
- **How things were run:** every database-reading Python process ran alone in `systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 nice -n 15 ionice -c2 -n7`. Peak RSS was 4.7 GB. No Lean, no `verify()`, no `row_text`/`render`/`constants`, no git, nothing written outside `verify/V-acc/`.
- **Independence:** I derived every number below before reading any lane script. I read the lane's `out/not_written.tsv` only after I had my own ACC-01 count, to reconcile the two.
- **Labels:** MEASURED means a script counted it, JUDGED means I read rows. Seeded samples use seed 20261004.

## Verdicts at a glance

| claim | verdict | one-line reason |
|---|---|---|
| ACC-01 | CONFIRMED-WITH-CORRECTION | mechanism right, severity right; count 14,989, not 14,802 (twin/primary misfiling both ways) |
| ACC-02 | CONFIRMED | exact per row against the kernel's own per-row file; risk bounded to 1,358 rows |
| §2 "≥605 of 1,463 builder-caused" | CONFIRMED | every term re-counted, disjoint by construction; 12/12 heuristic rows read are genuine |
| ACC-07 | CONFIRMED | 41 OfNat; cause pinned to `no_index` mdata; one more non-OfNat case |
| ACC-12 | CONFIRMED-WITH-CORRECTION | the render stage does have a (flat 7,200 s) timeout; everything else exact |
| ACC-G1 | CONFIRMED | identity exact from constants.jsonl; reasons re-derived from flags |
| ACC-G6 | CONFIRMED | all counts exact; Mathlib defect verified at the pin |
| ACC-03, ACC-04, ACC-08 | CONFIRMED | verified while checking the attribution sum |

---

## 1. ACC-01: authored proofs filed as `not_written`

**Claim.** 14,802 `not_written` rows carry an author-written proof: 14,783 Prop-valued `instance` commands, 11 `where` auxiliaries and 8 mutual theorems. FORMAT.md:223 calls `not_written` "an attribute's twin, with no source proof". The cause is Elab.lean:1198-1199 and :213-217.

**Code (read).**
- Elab.lean:1198-1199 skips every target command whose kind does not end in `theorem` and is not `lemma`.
- `declKind` (213-217) returns the wrapper kind `Lean.Parser.Command.mutual` for a mutual block.
- text.py:141-143 gives `not_written` to any row without a check record.
- FORMAT.md:223 says exactly what the lane quotes. text.py's docstring (19-20) repeats it.

**Independent route (MEASURED, `scripts/v3_acc01.py`).**
- **Binding position.** I classified every one of the 67,276 `not_written` constants by where Lean's info tree binds its name: the `occ` record with `binder: true` for that constant inside its declaring command. I read whether it sits at the command's declId, at the `instance` keyword (an anonymous instance), inside the command's `where` region, at an attribute (a twin), or nowhere. I joined that to the binding `decl` record's command kind and to `constants.jsonl` (`kind` thm, `is_instance`).
- **The rule this gives.** Exploring `Mathlib.Topology.Algebra.Group.Basic` first showed how a `@[to_additive] instance` looks. The original is bound at its declId (or the `instance` keyword) and its `range` is the whole command. The twin is bound at the `to_additive` attribute token, and its `range` is that token.
- **Data check of the code claim.** Over all 8,310 modules, every one of the 186,833 check records binds to a `theorem` command (127,872) or a `lemma` command (58,961). There are 0 elsewhere and 0 with a null constant.

**Result.** The authored rows (the full 50-class table is in `out/v3_acc01.json`):

| command kind @ binding position | rows |
|---|---|
| `instance` @ `instance` keyword (anonymous) | 8,264 |
| `instance` @ declId (named) | 6,706 |
| `definition`/`instance`/`theorem`/`lemma` @ `where` region | 3 + 3 + 2 + 1 = 9 |
| `lemma` @ `let rec` (`SimpleGraph.Reachable.mem_subgraphVerts.aux`, `Nat.stabilises_of_monotone.strictMono`) | 2 |
| `mutual` @ declId | 8 |
| **total** | **14,989** |

- Of the 14,970 instance-command constants, 14,925 carry `is_instance`. The other 45 are 44 `local instance` commands plus 1, all still authored Prop-instance proofs.
- One `structure @ instance` keyword row (`Mathlib.Tactic.ClickSuggestions.instNonemptySectionState`) is a `deriving` handler. I excluded it, as the lane did.
- The 571 `not_written` instances that no `decl` record binds are class parent projections (434+), `deriving` handlers (72+) and similar (`out/v3b_nodecl_instances.txt`). None is authored. That supports the lane's "generated".

**Reconciling with the lane's 14,783 (after my number; `scripts/x2_*`, `x3_*`, `x4_*`).** The lane's "Prop-valued instance" class is `anon_primary (sole const)` 7,843 + `named_primary` 6,940. Its rule fails on `@[to_additive]`/`@[to_dual]` instances in both directions:
- **Twins counted as primaries (234).** These are namespace-only twins such as `AddAction.IsPreprimitive.isQuasiPreprimitive`, the twin of `MulAction.…`, whose last name component equals the declId's. 233 of them sit beside their own declId-bound original, which the lane also counted, so those commands are counted twice. Elab.lean:227-230 warns about exactly this: "a last-component match cannot tell them apart when the namespace alone was translated".
- **Primaries counted as twins (421).** These are anonymous own instances: 363 the lane filed `anon:to_additive` and 58 `anon:to_dual`, e.g. `CommGrpCat.instFullGrpCatForget₂MonoidHomCarrierCarrier`, whose body is the authored `fullyFaithfulForget₂ToGrp.full`.
- **Net.** 14,783 − 234 + 421 = 14,970.

**Corrected shares.**
- 14,989 / 67,276 = 22.3% of `not_written`, and 14,989 / 254,161 = 5.9% of all rows.
- Authored proofs total 186,833 + 14,989 = 201,822, so the 185,361 `ok` rows cover 91.8%.
- CategoryTheory holds 3,700 of them (lane 3,635).

**Bodies (MEASURED, `scripts/v4_acc01_bodies.py`, `v4b_empty_where.py`).**
- Of the 14,970 instance bodies, 7,751 are `:= term`, 4,646 are `where`, 2,567 are `:= by` and 6 are equations.
- 771 (5.2%) are pure plumbing (`inferInstance`, `inferInstanceAs`, `by infer_instance`, `⟨⟩`).
- 659 (4.4%) are an empty `where` (all fields by default or auto-param) with no proof text at all.
- 4,449 (29.7%) are 3 or more lines long. Median body is 57 characters, p90 234, max 6,357.

**Reading (JUDGED).**
- **Seeded sample.** I read 20 seeded instance rows (`out/v4_acc01_sample.txt`). All 20 are author-written `instance` commands of Prop-valued classes, and 19 carry proof text.
  - About half are real multi-line proofs: `AlgebraicGeometry.Scheme.Cover.instIsIsoFromGlued`, `SecondCountableTopology (E →L[𝕜] F)`, `WithZero.instMulLeftReflectLT` (three inductions), `instIsOrderedModule`, `IsConnected (StructuredArrow X inclusionWalkingReflexivePair)` (case analysis), `Group.IsPerfect.subsingleton_of_isMulCommutative`, `PreservesLimit (cospan f g) Scheme.forgetToTop`, `CompleteSpace 𝒪[K]`.
  - Three are near-trivial: `SheafOfTypes.finitary_extensive := inferInstance`, `Pi.continuousMul' := Pi.continuousMul`, `small_set_zero := small_single _`.
  - One is an empty `where` (`CategoryTheory.Comma.isEquivalenceMap`).
- **Auxiliaries and mutual theorems.** I also read all 11 `where`/`let rec` and all 8 mutual rows. Every one is an authored tactic or term proof, e.g. `ZMod.algebraOfModule.proof` and `LucasLehmer…sModNatTR_eq_sModNat.helper`, an induction.
- **Lane examples.** I checked the lane's examples by hand: rows 46737 (a 12-line tactic proof), 73463, 165862, 221741 and 55835.

**Severity (JUDGED).** Yes, a prover should train on these.
- They are kernel theorems, and the authored body is the same kind of object as a `theorem`'s.
- Their binders (instance-implicit hypotheses) are what a BASE-conditioned prover consumes anyway.
- They are 7.4% of all authored proofs, spread across every area.
- The caveats are surface ones: anonymous instances have generated names, and 31% use structure-instance `where` syntax.
- "Major" is proportionate as a coverage loss plus a documentation error (FORMAT.md:223 and the text.py docstring mislabel them). It is not a correctness defect: nothing wrong is served.

## 2. ACC-02: the sufficiency check axiomatises only premises in the top-level proof term

**Claim.** 321,068 of 1,865,303 premise references (17.2%) in 52,020 rows (20.5%) are never replaced. This reconciles exactly to ROUNDTRIP's 1,544,231.

**Code (read).**
- Verify.lean:200-203: `v' := v.replace` over the target's own value `v` only.
- Verify.lean:204-206: `hits` is the number of distinct substituted axioms that occur in `v'`.
- examples.py:221-236: premise rule v1 walks `refs` (type and value) through internal auxiliaries.
- So a premise that occurs only inside `_proof_N`, `_simp_N`, matchers etc., or only in the statement, is passed to the check but never substituted. The guarantee being contradicted is FORMAT.md:133-135 and roundtrip.py:8-11.

**Independent route (MEASURED, `scripts/v2_acc02.py`).** This is a route with nothing in common with a DAG-only count.
- **The kernel's own numbers.** The roundtrip stage writes a per-row `sufficiency.jsonl` with the kernel's own `n_premises` and `n_axiomatised`. The release keeps only ROUNDTRIP.json, but the stage file sits in the remote build dir. I copied it read-only and verified its hash against the stage manifest.
  - The release ROUNDTRIP.json is byte-identical to the stage's `roundtrip.json`.
  - The kernel's targets join to rows by name with 0 misses either way.
- **My DAG walk.** For every row I walked the proof DAG through the reader's mmapped columns (my own DFS over `tag`/`F0…F3`). "Direct" premises are those whose name occurs as a const node.
- **Comparison.** The expected count is |direct|, minus the kept premise in a transparent row.
- **Reader cross-check.** A seeded sample of 400 rows was re-walked with the reader's own `Database.reachable`/`Database.const_names`. It is identical to my walker on 400/400 rows, plus the lane's 3 examples.

**Result.**
- **Per row.** The kernel's `n_axiomatised` equals the DAG-direct count on all 254,161 rows, with 0 mismatches. In all 4 transparent rows (`Acc.rank_eq`, `PFun.fixInduction_spec`, `SSet.Subcomplex.Pairing.rank'_eq` with Acc.intro; `…isCardinalFiltered_aux` with And.intro) the kept premise is a direct one.
- **Totals.** 1,865,303 premise references: 1,544,235 direct and 321,068 indirect, in 52,020 rows. Σ kernel `n_axiomatised` = 1,544,231 = 1,544,235 − 4.
- **Verdict on the reconciliation.** It survives, and in a stronger form than claimed: it holds row by row, not only in total.
- **A trap in the per-row file.** A transparent row's record is its re-check's, made with one premise removed, so Σ `n_premises` in `sufficiency.jsonl` is 1,865,299, not 1,865,303.
- **Lane examples hold.** `AbsolutelyContinuousOnInterval.neg`: 12 premises, 2 indirect (`Std.le_refl`, `eq_true`, via `_simp_N`). `Algebra.commute_of_mem_adjoin_singleton_of_commute`: 8 premises, 3 indirect. `AlgebraicGeometry.Scheme.Pullback.t_snd`: 17 premises, 6 indirect, via `_proof_N`.

**Where the indirect references are (MEASURED).**
- **Statement-only: 11,877.** These are not in the proof term at all, not even through its auxiliaries. That falsifies a second sentence, FORMAT.md:133's "Every premise literally occurs in this proof term (reachable through the theorem's own auxiliaries)", for those references.
- **Behind proof auxiliaries: 309,191, in 49,422 rows (19.4%).** The builder's side field agrees exactly: side 2 293,666 and side 3 15,525, against side 1 11,877.
- **Auxiliaries leading there** (a premise can count under several): `_proof_N_N` 109,763, `_simp_N` 77,840, `_proof_N` 52,028, `_simp_N_N` 48,246, `_f` 9,920, `match_N_N` 8,137, `eq_N` 6,010.
- **Kinds of the proof-aux premises:** thm 264,549, axiom 20,239, ctor 15,976, def 8,387.
- **So the scope is:** the proof-side guarantee is untested for 49,422 rows; 2,598 rows have only statement-only unreplaced premises, where the guarantee is vacuous rather than untested.

**Risk (MEASURED bound plus a reduction argument; `scripts/v2b_acc02_risk.py`).** Can a premise reached only through `_proof_N` or a matcher make a row's claim false? Yes in principle, but only in a narrow class.
- **The narrow class.** Under proof irrelevance the kernel needs a Prop premise's body only for iota reduction of a large-eliminating Prop inductive whose major premise must be a real constructor. That is exactly the class of the 4 transparent rows (Acc.intro ×3, And.intro ×1). K-like inductives (Eq, HEq, True) are rebuilt from the type, so their constructors are safe.
- **Rows exposed (1,358, 0.53%):**
  - 1,349 rows have such a constructor reached only via an auxiliary: 75 constructors, 1,396 references, mainly And.intro 1,098, Iff.intro 54, `NormNum.IsNat.mk` 42, `IsInt.mk` 18, `Equivalence.mk` 15.
  - 10 rows have an Acc/WellFounded lemma reached only via an auxiliary.
- **Base rate.** The same constructor class used directly and axiomatised (30,496+ references: And.intro 14,480, Iff.intro 13,189, …) produced only those 4 transparent rows. That predicts about 0.2 false claims among the aux-only references.
- **The single best re-check candidate.** `Acc.intro` drove 3 of the 4 transparent rows and is reached only through an auxiliary in exactly one row: `_private.Mathlib.SetTheory.ZFC.PSet.0.PSet.mem_wf_aux`.

**Severity (JUDGED).** "Major" is fair as a published-contract defect: FORMAT.md and roundtrip.py state a check that is not performed for 1 row in 5. As a data-quality risk it is minor and bounded as above.

## 3. The refusal attribution: "at least 605 of 1,463 (41%) builder-caused"

**Collection (MEASURED, `scripts/v5_refused_collect.py`, then `v6_refusal_terms.py`, `v6b_aux_kinds.py`, `v6c_ofnat_and_mismatch.py`).** For every refused row I gathered its `check` record (`status`/`raw`/`err`), its `stmt` render, its declaration's source and its tags.
- The status counts re-derive: elab_error 960 (869 with raw elab_error; 91 with raw accepted: alpha 38, exact 31, alpha_univ 12, alpha_norm 6, defeq_inst 4), uses_local_notation 232, no_render 150, aux_proof_not_standalone 107, no_split 10, mismatch 4.
- That reconciles with ELAB.json's `row_checks`.

**Term by term.**

| term | lane | V-acc | how |
|---|---|---|---|
| aux_proof_not_standalone | 107 | 107 | check status; missing constant in the kernel error: `_auto_N` 81, private `_simp_N` 23, private `_proof_N` 2, `congr_simp` 1 |
| rename-broken | 91 | 91 | elab_error with an accepted raw status |
| mismatch | 4 | 4 | check status |
| ofNat comparator | 41 | 41 (42) | no_render, stmt `mismatch`, err "(no structural difference found)": 42, of which 41 OfNat |
| adaptation_note | 66 | 66 | err "Adaptation notes must be followed by a /-- comment -/", all in raw-fail |
| namespace capture (heuristic) | 193 | 193 | my own test: a printed `head` name t where ⟨prefix of the theorem's namespace⟩.t is another constant; 193 within the 869 raw-fail rows, set-disjoint from adaptation and wrapper |
| anonymous binder (heuristic) | 103 | 101 (106 set-wise) | `(_ :` / `[_ :` before the signature's top-level colon; 101 by the lane's first-match order; regex boundary |

**Double counting: none.**
- aux, mismatch and no_render are distinct check statuses.
- Rename-broken is the raw-accepted half of elab_error.
- Adaptation, capture and anonymous binder are a first-match partition of the 869 raw-fail rows. My first-match partition: adaptation 66, wrapper 124, capture 193, self_recursive 67, anonymous 101, other 318.
- Set-wise my detectors overlap on 6 rows only (capture∩mismatch 4, capture∩rename 1, capture∩anonymous 1), and the lane's sum counts none of them twice.
- My totals are 603 by first match and 608 as a set union (41.2-41.6%), against the lane's 605.

**Reading (JUDGED; `out/v6_samples.txt`, 6 seeded rows per class).**
- **Capture, 6/6 genuine.**
  - Four rows print `Prod.fst`/`Prod.snd`, which inside `CategoryTheory` read back as the functors `CategoryTheory.Prod.fst/snd`. The errors are exactly the predicted "expected to have type `Type ?u`": `PullbackCone.IsLimit.equivPullbackObj_apply_fst`, `Functor.prod'_δ_fst`, `Presieve.isSheafFor_sigmaDesc_iff`, `PreGaloisCategory.fiberPullbackEquiv_symm_snd_apply`.
  - `List.pairwise_disjoint_of_coe_toFinset_pairwiseDisjoint`: the author wrote `_root_.Disjoint`, which became `List.Disjoint`.
  - `ContinuousAlgHom.coe_id'`: `_root_.id` became an ambiguity with `Algebra.id`. That is a capture through `open`; my test named the wrong capturing constant but the right class.
- **Anonymous binder, 6/6 genuine.** The source binds `(_ : P)` before the colon; the render prints `P → …` after it; the proof then fails exactly as predicted:
  - `Finite.false` ("failed to synthesize Finite x₀");
  - `isArtinian_of_submodule_of_artinian`;
  - `alexandrovDiscrete_iSup`;
  - `WfDvdMonoid.of_wfDvdMonoid_associates` (`⟨…⟩` against a function type);
  - `ShortExact.mk'` (`where` against a function type);
  - `Mathlib.Tactic.Ring.Common.nsmul_congr` (`subst_vars; rfl` with nothing to substitute).
- **Adaptation note, 6/6.** All carry the same parse error.
- **Rename-broken, 6/6 rename signatures.** "Invalid argument name `x₃`" (a named-argument label), "`h₂` is not a field of structure", "Unknown identifier `x₇`", "Function expected at h₁".
- **Mismatch, 4/4.** Each is `_root_.X` written by the author, printed bare and read back as the namespaced constant: `associator`, `TensorProduct.comm`, `TensorProduct.lid` ×2.

**Verdict.** CONFIRMED. "At least about 605 (41%)" stands.

## 4. ACC-07: 41 `ofNat` statements refused by the comparator

- **Counts (MEASURED).** 47 `no_render` rows have a `stmt` render `mismatch`. 42 of them say "(no structural difference found)", and 41 of those are OfNat (`Nat.ofNat_le`, `RCLike.norm_ofNat`, `AddConstMapClass.map_ofNat`, `Complex.cpow_ofNat_inv_pow`, …).
- **Code (read).** `compareTypes` (Render.lean:580-602) accepts only on `Expr.equal`/`eqv` variants or `defeqInst`. `firstDiff` (Render.lean:492-501) skips `mdata` on both sides. So a refusal with no structural difference can only come from an mdata-level difference.
- **Test of that prediction (MEASURED, `scripts/v7_acc07_mdata.py`).** All 42 kernel statements contain an mdata node, and the only payload is `[["noindex"],"bool",true]`, Mathlib's `no_index`. 0 of 400 seeded `ok` statements contain any mdata.
- **Conclusion.** The comparator refuses an annotation the render cannot print, not a different statement. The lane's reading is right, and the mechanism is now pinned.
- **Extra case.** One more row has the same mechanism but no OfNat: `Quiver.Hom.unop_op'` (row 177409). The comparator-caused total is therefore 42.
- **Not determinable without Lean:** why `defeqInst` also failed.

## 5. ACC-12: Bicategory.Product timeout is render-ladder cost, not memory

**Measured from V-acc's own copies of both RUNINFO files (`scripts/v9_acc12.py`).**
- **The timeout.** 629.4 s = 3 × 9.8 + 600 (elab.py:241; weights tsv:4359 reads 9.800).
- **Not memory.** Both attempts ended with rc −9 at wall 629.4 s:
  - first attempt: 12 GB cap, peak RSS 1,420 MB;
  - retry: 24 GB cap, peak RSS 1,361 MB.
- **The retry could not help.** It reuses the same weight timeout (elab.py:252-255), so a bigger memory cap could not rescue a CPU-bound run.
- **Where the time goes.**
  - Retry slow jobs are `sig` renders: `snd_mapComp_hom` 319.9 s, `snd_mapComp_inv` 319.7 s, `snd_mapId_inv` 312.4 s.
  - Rungs L2-L5 took 76.6-78.7 s each at 25-32k characters, and the ladder continued past each one. L6 produced 0.51-1.97 M characters, `too_long`.
  - The render stage spent 5,721.1 s on 16 `Bicategory.Prod` constants; `swap_mapId_hom/inv` took 1,580.6 s and 1,581.4 s, with rungs about 393 s each.
- **Code (read).** `renderLadderTimed` (Render.lean:958-988) stops only on accepted or `too_long` (line 987); there is no time check.
- **Cost.** The module has 61 rows (60 `shares_range`, plus the Prop instance `instStrictProd`) and 55 exclusions, and every one of the database's 61 `elab_failed` rows is in this module. The Mathlib source has 0 `theorem`/`lemma`: only `@[simps!]` on `instance prod` and the defs `sectL/sectR/fst/snd/swap`, plus `instance … : Strict (B × C) where`.
- **Correction.** "The render stage, which has no timeout" is wrong. render.py:193-194 runs each batch process under `rs["elab_timeout_s"]`, default 7,200 s (spec.py:59, not overridden by `corpora/v5d-mathlibonly.toml`); its batch finished in 2,263 s. What is missing is a weight-scaled or per-render time cap.
- **Note.** `instStrictProd` is itself an authored Prop instance, the ACC-01 class, lost here to elab_failed.

## 6. ACC-G1: rows ∪ exclusions = the 439,949 target theorems

**MEASURED (`scripts/v1_coverage.py`), from `constants.jsonl` alone.**
- There are 439,949 constants with `zone == target` and `kind == thm`.
- Rows (254,161, all distinct) ∪ exclusions (185,788, all distinct) equals that set exactly; the intersection is 0.
- Both exclusion reasons re-derive from the constants' own flags (`is_internal` → AUX_OF_PARENT, `range` null → GENERATED) with 0 mismatches.
- No row is internal, range-less or value-less.
- Per-module counts agree in all 7,932 modules that have a target theorem. The rest of the 8,311 agree vacuously: 8,173 modules have any target-zone constant.
- Scope note: the identity is over the export's constants. FORMAT's two same-named non-public instances share one constant by design.

## 7. ACC-G6: duplicates few and genuine

**MEASURED (`scripts/v8_dups.py`) from the stored α-digests (`dag/alpha.b16`) of statement and proof roots, and separately from the served text.**
- **Kernel α-equal statement and proof.** 245 groups, 640 rows, 395 excess (428 `not_written`, 210 `ok`, 2 refused).
  - 437 rows share both node ids, 388 of them `not_written`.
  - Statement-only α-groups: 4,005 groups, 8,343 rows.
- **Text-identical `ok` rows.** 89 groups, 179 rows, 90 excess; 16 groups are not kernel-identical.
- All match the lane.
- **Largest group checked in source.** It is the deprecated alias `@[deprecated (since := "2026-07-10")] alias coe_smul := FunLike.coe_smul` (Analysis/Normed/Group/Seminorm.lean:465, 652, 707; ModularForms/Basic.lean:253, 275, 426; …).
- **The upstream defect, checked at the pin `db584cd6`.** Mathlib/Analysis/Convex/Basic.lean:378 `Monotone.convex_lt` and :384 `Monotone.convex_gt` both state `Convex 𝕜 { x | f x ≤ r }` with `convex_le`'s proof, while `Antitone.convex_lt/gt` (:390, :396) use `<`. Rows 145577 and 145575 share statement and proof α with `Monotone.convex_le` (145576), and the database serves them faithfully.
- **Nuance.** The 16 kernel-distinct text groups are text collisions (ACC-17, e.g. `Closeds.coe_bot`/`Opens.coe_bot`), not copies. "Genuine redundancy" holds for the other 73.

## 8. Also checked

- **ACC-03.** The 4 `mismatch` rows are 4/4 `_root_` captures (§3). The capture count of 193 reproduces. The lane's 0.8% `ok`-row base rate was not re-measured.
- **ACC-04.** The 107/107 breakdown reproduces exactly: 81 / 23 / 2 / 1. `ownAuxProofs` (Elab.lean:681-700) carries only own `_proof_*`/`match_*` constants.
- **ACC-05 / ACC-06.** The counts 91 and 66 reproduce, and their error messages match the stated mechanism (§3).
- **ACC-08.** 101-106 by my regex against the lane's 103; 6/6 sampled are genuine.

## 9. What the lane missed

1. **ACC-01's twin/primary rule fails on `@[to_additive]`/`@[to_dual]` instances.** It counts 234 twins as primaries (233 of them beside their originals) and 421 primaries as twins. Info-tree binder positions separate them exactly. Also, 2 of the "11 where-clause auxiliaries" are `let rec`.
2. **659 of the authored instance rows are an empty `where`,** with no proof text, and 771 are plumbing. About 13.5k carry real authored proof text.
3. **ACC-07's cause is a `no_index` mdata node,** in 42/42 cases against 0/400 controls. One of the 42 is not OfNat (`Quiver.Hom.unop_op'`).
4. **ACC-02's exposure is 1,358 rows,** and exactly one aux-only `Acc.intro` exists (`PSet.mem_wf_aux`). FORMAT.md:133 "every premise literally occurs in this proof term" is false for 11,877 statement-only premise references.
5. **The per-row kernel sufficiency output exists** at `roundtrip-9dd75b5f003ad5d3/sufficiency.jsonl` in the build dir, though it is not released. Summing its `n_premises` gives 1,865,299, because the 4 transparent rows record their re-check with one premise removed.
6. **ACC-12: the render stage has a flat 7,200 s timeout,** and the elab retry cannot help a CPU-bound module because it reuses the same weight-based timeout.

## 10. Could not check

- **Nothing was run under Lean.**
  - ACC-02's exposure is an upper bound by a reduction argument, not a re-check with premises axiomatised inside auxiliaries.
  - Why `defeqInst` fails on the `no_index` cases is not determined.
  - The heuristic refusal classes rest on reading 6+6 rows, not on re-elaboration.
- **Not re-measured:** the lane's `ok`-row base rates for its heuristics (0.8%, 0.5%).
- **Checked only through the attribution sum, or not at all:** ACC-09, 10, 11, 13, 14, 15, 16, 17, 18.
- **The empty-`where` test** is a whitespace-normalised text test.

## 11. Scripts and evidence (all under `/data/scmd/scratch/v5d/ml-review/verify/V-acc/`)

| script | output | what |
|---|---|---|
| `scripts/v1_coverage.py` | `out/v1_coverage.json`, `out/proj.pkl` | ACC-G1 identity, reasons from flags, status counts, constants projection |
| `scripts/x1_join.py` | (stdout) | kernel file ↔ rows join, Σ n_axiomatised |
| `scripts/v2_acc02.py` | `out/v2_acc02.json`, `out/v2_acc02_sample.jsonl` | ACC-02 full walk vs kernel per row; 400-row reader cross-check |
| `scripts/v2b_acc02_risk.py` | `out/v2b_acc02_risk.json` | ACC-02 risk class and rows |
| `scripts/v3_acc01.py` | `out/v3_acc01.json`, `out/v3_authored_candidates.jsonl` | not_written by binding position; check records by command kind |
| `scripts/v3b_nodecl_instances.py` | `out/v3b_nodecl_instances.txt` | the 571 instances with no decl record |
| `scripts/v4_acc01_bodies.py`, `v4b_empty_where.py` | `out/v4_acc01_bodies.json`, `out/v4_acc01_sample.txt`, `out/v4b_empty_where.txt` | instance bodies; seeded reading sample |
| `scripts/x2_cmp_acc01.py`, `x3_cmp_acc01b.py`, `x4_cmp_acc01c.py` | `out/x*_cmp*.txt` | reconciliation with the lane's table (run after my count) |
| `scripts/v5_refused_collect.py` | `out/v5_refused.jsonl` | every refused row's check, render, source |
| `scripts/v6_refusal_terms.py`, `v6b_aux_kinds.py`, `v6c_ofnat_and_mismatch.py` | `out/v6_refusal_terms.json`, `out/v6_samples.txt`, `out/v6b_aux_kinds.txt`, `out/v6c_ofnat_and_mismatch.txt` | attribution terms, overlaps, samples |
| `scripts/v7_acc07_mdata.py` | `out/v7_acc07_mdata.json` | mdata in the no-diff statements vs 400 `ok` controls |
| `scripts/v8_dups.py` | `out/v8_dups.json` | duplicate groups |
| `scripts/v9_acc12.py` | `out/v9_acc12.json` | Bicategory.Product timings |
| remote copies | `out/remote_sufficiency.jsonl`, `out/remote_elab_RUNINFO.json`, `out/remote_render_RUNINFO.json` | read-only `cat`; hashes match the stage manifests and the lane's copies |
