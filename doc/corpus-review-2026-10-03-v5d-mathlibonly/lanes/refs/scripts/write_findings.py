"""Write lanes/refs/findings.json from this lane's measured outputs (out/*.json) and its judged readings."""
import json

LANE = "/data/scmd/scratch/v5d/ml-review/lanes/refs"
O = f"{LANE}/out"
F = []


def add(**k):
    F.append(k)


add(id="REFS-01", severity="major",
    claim=("A delaborator position printed more than once gets a span on ONE copy only, so every constant in the "
           "other copies is spelled in the render with no reference span. Not a recorded gap (not in "
           "UNRECORDED_SHAPES, not in FORMAT). It is 195 of NC-11's 503 unrecorded ok-target hits. The main "
           "producer is Lean's arrow fold: `A → A → B` reuses one `stxT` for the grouped binders. The defect "
           "also reaches BASE-slot texts (`sig` renders), which no check reads: 1,040 ok rows have a GOLD "
           "constant (the view's depth-1 set) whose slot text spells a constant with no span, e.g. "
           "`List.Perm`'s `List x₀ → List x₀ → Prop`."),
    measured_or_judged="measured (counts: render_scan.py, row_counts.py, exposure.py); mechanism judged from code and from 13 + 8 cases read",
    number={"ok_row_statements": 150, "ok_occurrences": 195, "not_written_rows": 46, "refused_rows": 4,
            "other_sig_renders": 436, "sig_occurrences": 1482,
            "adjacent_arrow_repeat_share_ok": "145/195",
            "referenced_constants_whose_slot_text_has_it": 293, "ok_rows_referencing_one": 3882,
            "ok_rows_referencing_one_as_premise": 233, "ok_rows_referencing_one_as_constructor": 2460,
            "nc11_ok_target_hits_of_this_class": 195,
            "ok_rows_with_gold_slot_affected": 1040, "gold_constants_affected": 248},
    examples=["row 80667 Filter.lift_lift'_same_eq_lift': `{x₃ : Set x₀ → Set x₀ → Set x₁}`; the 2nd `Set x₀` at [66,72) has no span (1st copy: node pos 21828, head pos 87312)",
              "row 104756 Int.bitwise_bit: `(x₀ : Bool → Bool → Bool)`; the 2nd `Bool` at 13 has no span (1st: pos 324, 3rd: pos 325)",
              "row 19934 BoxIntegral.Prepartition.biUnion_assoc: `BoxIntegral.Box x₀ → (x₆ : BoxIntegral.Box x₀) → …` (regroup at a dependency change)",
              "row 183628: `((↑… : WithZero.{0} (Multiplicative.{0} ℤ)) : WithZero.{0} (Multiplicative.{0} ℤ))`: the outer ascription's copy is unspanned",
              "sig renders of Mathlib.Tactic.BicategoryLike.* (`NormalExpr → NormalExpr → …`), CategoryTheory.Limits.WalkingParallelPairHom, Bool.xor"],
    evidence_path=[f"{O}/render_scan.json", f"{O}/render_unref.jsonl", f"{O}/row_counts.json", f"{O}/exposure.json",
                   f"{O}/gold_exposure.json", f"{O}/target_hit_classes.json", f"{LANE}/scripts/render_scan.py"],
    code=["scmd-bench lean/scmd-export/ScmdExport/Render.lean:840-858 (one span per position for a head: `best` is the shortest text, then a single `out.push`; only `notation` keeps every minimal span)",
          "docs/FORMAT.md:366-368 ('A name keeps one span, its shortest text') does not say that a position can print twice",
          "Lean v4.33.1 src/Lean/PrettyPrinter/Delaborator/Builtins.lean:1071-1072 (`curNames.foldrM (fun _ stxBody => `($stxT → $stxBody))` reuses `stxT`), :1031-1033 (regroup: the next binder's domain is delaborated for the previous group and again for its own)"])

add(id="REFS-02", severity="major",
    claim=("GAP-M2-037's residual (a notation whose own delaborator tags no token, so its constant is hidden) is "
           "larger and broader than FORMAT says, and NC-11 sees only part of it. FORMAT names manifold notation "
           "in 3 of 8,355 rows (0.04%) of the compliance subset. On full Mathlib, 550 of 185,361 ok statements "
           "(0.30%) have an unspanned notation front, and Mathlib's topology delaborators (`Continuous[`, "
           "`IsOpen[`, `IsClosed[`, `closure[`) behave the same way. NC-11 flags only fronts spelled like a "
           "constant (297 rows); the view refuses only those rows, so the other 253 pass with the constant "
           "hidden. It files the `%` forms (`mfderiv%`, `HasMFDerivAt%`: 169 "
           "ok-target + 17 proof hits) as UNRECORDED, because `unrecorded_shape` only knows `[`. Fronts such as "
           "`MDiffAt[`, `MDiff[`, `T%`, `UniqueMDiffAt[` (628 ok-statement occurrences) are invisible to it. "
           "For `mfderiv[s]` the hidden constant is `mfderivWithin`, not the constant the hit names."),
    measured_or_judged="measured (exposure.py, row_counts.py, classify_target_hits.py); mechanism from Mathlib/scmd-bench code",
    number={"ok_statements_with_unspanned_front": 550, "of_which_nc11_visible": 297, "not_written": 47, "refused": 3,
            "other_renders": 22,
            "ok_statement_occurrences_by_front": {"MDiffAt[": 243, "mfderiv%": 133, "MDiff[": 115, "mfderiv[": 113, "T%": 88,
                                                  "UniqueMDiffAt[": 72, "HasMFDerivAt[": 70, "UniqueMDiff[": 51, "HasMFDerivAt%": 46,
                                                  "Continuous[": 43, "IsOpen[": 39, "d%": 32, "d[": 27, "IsClosed[": 12, "closure[": 3},
            "nc11_ok_target_pct_hits_filed_unrecorded": 169, "nc11_proof_pct_hits_filed_unrecorded": 17,
            "premises_whose_slot_text_has_it": 218, "ok_rows_referencing_one": 564,
            "ok_rows_with_gold_slot_affected": 563},
    examples=["row 63009 ContMDiff.mpullback_vectorField: `(mfderiv% x₉ x₁₅)`, only node spans",
              "row 107815 IsClosed.mono: `IsClosed[x₁] x₃`, node spans [98,113) and [98,110) and no head/notation span",
              "row 2689 AddGroupTopology.coinduced_continuous: `Continuous[_, …] x₃`",
              "bundle150 row 243957: the 2 `mfderiv[` hits that drive the suite's strict xfail"],
    evidence_path=[f"{O}/exposure.json", f"{O}/row_counts.json", f"{O}/target_hit_classes.json", f"{O}/proof_hit_classes.json"],
    code=["scmd-bench docs/FORMAT.md:365-370 (scope stated as manifold notation, 3 of 8,355 rows)",
          "LeanDLLM scmd/data/compliance.py:473 (comment: 'the notation's span sits on another token'; there is no span) and :507-508 (`notation_front` only when the next character is `[`)",
          "Mathlib Topology/Defs/Basic.lean:212-224 (app_delabs printing `IsOpen[$x]`, `Continuous[$x, $y]`, …); Geometry/Manifold/Notation.lean:827-923 (`scoped elab` `MDiffAt[`, `mfderiv[u] f x` elaborates to `mfderivWithin`)"])

add(id="REFS-03", severity="major",
    claim=("Article 4 fails in 938 ok rows, and neither validator can see it. 2,354 local occurrences, 287 distinct "
           "names, keep the author's name in the stored proof (`h`, `f`, `hn`, `h'`, `S`, `hab`, `lt`, `le`, `f₁`…). "
           "The rename (`proofRename`) only gives a written name a canonical one when a binder record inside the "
           "proof carries exactly that text and a plain user name. Two shapes miss. (a) No binder record carries "
           "the written name, only its uses are recorded: `wlog lt : …` (row 75895), `split_ifs with h1` "
           "(85797), a term-mode match-pattern variable `| (r : ℝ≥0), (s : ℝ≥0) =>` (74311), and names "
           "`introv` takes from the goal (52752). (b) The binder record's name has macro scopes: "
           "`generalize_proofs … h1 h2` (48721, `pf._@…_hyg.101`). Such names ""never enter its table, so their uses stay as written. The proof is half-renamed, which is the "
           "outcome Canon.lean says the rename refuses. These are 11 of NC-11's 74 unrecorded proof hits (`lt` → "
           "`Equiv.lt`, `h` → `Besicovitch.SatelliteConfig.h`, `f₁` → another module's private `f₁`)."),
    measured_or_judged="measured (details.py: fvar occurrences, original, kind ident, one identifier, not canonical, not `this`); mechanism judged from Elab.lean",
    number={"occurrences": 2354, "ok_rows": 938, "distinct_names": 287, "top": {"h": [643, 326], "f": [85, 23], "hn": [67, 31], "h'": [57, 28], "S": [57, 23], "hab": [55, 18]},
            "lower_bound": True},
    examples=["row 85797: `split_ifs with h1 <;> simp [h₀, h1]`", "row 75895: `wlog lt : x₂ < x₃ generalizing x₂ x₃` … `cases lt`",
              "row 74311: `| (r : ℝ≥0), (s : ℝ≥0) => mod_cast Nat.ceil_add_le r s`", "row 18368: `split_ifs with h; · exact h`",
              "row 52752: `introv h₀ h₁` then `x₄ f₁`"],
    evidence_path=[f"{O}/details.json", f"{O}/proof_hit_classes.json", f"{LANE}/scripts/details.py"],
    code=["scmd-bench lean/scmd-export/ScmdExport/Elab.lean:923-937 (`proofRename`: a binder enters `names` only if recorded inside the proof with `text a b == n.toString` and no macro scopes, :926), :939-941 (uses are renamed only when their text is in `names`)",
          "Canon.lean:24-25 ('The whole rename is refused instead, because a half-renamed proof is worse than none')",
          "reader/scmdb_reader.py:803-806 (`locals_are_canonical` checks render locals and `renamed` targets only); LeanDLLM tests/compliance/test_database.py `noncanonical` reads only `locals` (render locals ∪ renamed)"])

add(id="REFS-04", severity="minor",
    claim=("scmd-bench's syntax pass (`U` records) records 21 of its 792 ok-proof occurrences at positions that name "
           "no constant, and the view makes each one a denoting `term` reference. They are 9 namespaces in `open "
           "[scoped] X in`, 2 aesop rule-set names (`Sym2`), 1 universe name in `.{w}`, and 9 `rfl` binders "
           "(`intro rfl`, `contrapose … with rfl`, `filter_upwards … with … rfl`). I read a seeded sample of 38 "
           "of the other 771, and all 38 are real references (`‹T›`, `(by tac : T)`, aesop rules, `simp? … says`, "
           "pattern ascriptions)."),
    measured_or_judged="measured (all 792 listed by details.py); the 21 read in full, 38 of 771 others read (seed 20261003)",
    number={"syntax_occurrences_ok_proofs": 792, "non_reference": 21, "open_namespace": 9, "aesop_rule_set": 2, "universe": 1, "rfl_binder": 9},
    examples=["row 58480 `open scoped ContinuousFunctionalCalculus in` → ContinuousFunctionalCalculus",
              "row 213441 `open UniformSpace TopologicalSpace.vietoris in` → 2 constants",
              "row 209198 `aesop (rule_sets := [Sym2])` → Sym2", "row 46186 `isSheaf_iff.{w}` → CategoryTheory.Presheaf.w",
              "row 82449 `intro rfl` → rfl"],
    evidence_path=[f"{O}/details.json", f"{O}/proof_scan.json"],
    code=["scmd-bench lean/scmd-export/ScmdExport/Elab.lean:404-415 (`unattributed`) excludes only Render.notReferenceParents (Render.lean:279-284): no openScoped/openSimple, Aesop ruleSetSpec, level syntax, or intro/contrapose/filterUpwards binders (the rename's own `levels` list, Elab.lean:947-949, has them)"])

add(id="REFS-05", severity="good",
    claim=("The lead's NC-11 run reproduces exactly from inputs I built myself on a seeded sample. I streamed the "
           "release, built target spans from the renders, took proof references from `proof_records_of` with the "
           "view's classification, and ran the same instrument calls. All 2,777 rows are identical: 2,000 random "
           "(seed 20261003) plus all 787 hit rows, 1,510 hits each. On bundle150 the database suite gives 6 "
           "passed and 1 xfailed (strict); the xfail comes from row 243957's 2 `mfderiv[` hits, the same as the "
           "full run. The view patch cannot change any hit. 0 hits involve an option name. Of the 10,922 "
           "null-const option occurrences (6,909 + 3,980 `backward.isDefEq.respectTransparency[.types]`, 26 + 7 "
           "linter options), 10,913 are command-level `set_option … in` and only 5 lie inside ok proofs."),
    measured_or_judged="measured",
    number={"rows_compared": 2777, "rows_identical_full_table": 2777, "hits": 1510, "random_rows_with_hits": 10,
            "suite_bundle150": "6 passed, 1 xfailed", "option_null_total": 10922, "option_null_in_ok_proofs": 5},
    examples=["out/nc11_crosscheck.json", "out/test_database_bundle150.log", "out/bundle150_hits.txt"],
    evidence_path=[f"{O}/nc11_crosscheck.json", f"{O}/test_database_bundle150.log", f"{O}/bundle150_hits.txt", f"{LANE}/scripts/nc11_crosscheck.py"],
    code=[])

add(id="REFS-06", severity="minor",
    claim=("NC-11 false positives. They are 703 of the 1,164 unrecorded hits (all statuses), and every "
           "unrecorded hit outside the dup class (254), the `%`-notation class (196) and the 11 missed-rename "
           "locals (REFS-03) is one. Universe names resolved through the declaration's namespace: 662 (136 ok target, "
           "509 not_written target, 5 refused, 12 proof), e.g. `w` → CategoryTheory.Presheaf.w, `u` → "
           "WeierstrassCurve.VariableChange.u, `v` → Valued.v. Sort/level keywords and a Name literal: 7 "
           "(`Type` → PSet.Type, `max` → Equiv.max). Case tags and alternative names: 22 (`case cons.left =>`, "
           "`| @cons x =>`, `next x =>`). The tactic word `iterate`: 6. Namespaces in `open … in`: 4. A `where` "
           "helper's name: 2. Inside recorded shapes, 3 aesop rule-SET names (`Sym2`). Private constants of "
           "other modules resolve anywhere by their user name (`f₁`, `aux`). The view refuses every row with "
           "any NC-11 hit (scmd/data/view/build.py:222-226): that is 595 ok rows, and 135 of them carry only "
           "false-positive hits (100 universe-only), so those 135 are dropped for nothing."),
    measured_or_judged="measured (classify_target_hits.py, classify_proof_hits.py; every hit classified, 0 left over); universe and dup samples read (12 + 8)",
    number={"universe": 662, "keyword_or_literal": 7, "case_tag": 22, "tactic_word": 6, "open_namespace": 4, "where_aux": 2,
            "missed_rename_locals": 11, "aesop_rule_set_names": 3,
            "view_refused_ok_rows": 595, "view_refused_ok_rows_false_positive_only": 135},
    examples=["row 218979 `{x₀ : Type u}` → WeierstrassCurve.VariableChange.u", "row 163498 `Type` → PSet.Type",
              "row 46068 proof `uliftYonedaEquiv.{max w v₂}` → CategoryTheory.Presheaf.w", "row 123286 `case cons.left =>` → List.cons",
              "row 152131 `iterate 4 …` → Nat.iterate", "row 14364 `f₁` → _private.Mathlib.Combinatorics.Additive.ErdosGinzburgZiv.0.f₁"],
    evidence_path=[f"{O}/target_hit_classes.json", f"{O}/proof_hit_classes.json"],
    code=["LeanDLLM scmd/data/compliance.py:350-373 (`_spelled_at`: no universe / sort / case-tag rule), :66-71 (TACTIC_WORDS lacks `iterate`, `next`), :578-580 + tools/corpus/compliance_bundle.py:221-226 (every constant by its user name, private ones included, with no private-module restriction); scmd/data/view/build.py:155-166 and :222-226 (the view applies the same instrument with the whole name table and refuses on any hit)"])

add(id="REFS-07", severity="minor",
    claim=("NC-11 false negatives, a bundle-dependent result, and limited recall. (a) `binder_names` reads a type "
           "ascription `(mfderiv% x₉ x₁₀ : T)` as a binder group and blocks `mfderiv` for the whole row. That "
           "hides 10 real hits in 4 ok rows, which my independent render scan finds. (b) The bundle's name-table "
           "slice is built from whole atoms, but `resolve` falls back to dotted prefixes. So a row's hits depend "
           "on which other rows are in the bundle: in my 2,777-row bundle the `image_nonempty.mpr` hit of rows "
           "84968 and 84970 vanishes. (c) Views carry no `opens`. Had their spans been missing, NC-11 would have "
           "named the right constant for only 539,583 of 689,125 (78.3%) term-kind proof references. It never "
           "reads field-notation pieces (265,386) or leading dots (6,852). Of 40 unspanned NON_IDENTIFIER_TOKENS I "
           "read at non-head positions, none was a missing reference."),
    measured_or_judged="measured (render_scan.py vs hits; nc11_crosscheck.py slice vs full table; proof_scan.py sensitivity); 40 blind-token cases judged",
    number={"missed_by_ascription_blocking": 10, "slice_dependent_rows": 2, "term_refs": 689125, "nc11_would_name_same": 539583,
            "unresolved_without_opens": 108171, "other_constant": 9368, "skipped_non_identifier_token": 31914},
    examples=["rows 243973, 243982, 243983, 244000 (`mfderiv%` in ascriptions)", "rows 84968, 84970 (`image_nonempty.mpr`)"],
    evidence_path=[f"{O}/render_unref.jsonl", f"{O}/nc11_crosscheck.json", f"{O}/proof_scan.json", f"{LANE}/scripts/debug_row.py"],
    code=["LeanDLLM scmd/data/compliance.py:79 + :87-93 (`_GROUP` matches `(f x : T)`), :569-574 (RowView with opens=(), prefix_source='')",
          "tools/corpus/compliance_bundle.py:220-226 (slice by whole atoms) vs scmd/lean/deps.py:617-622 (prefix fallback)"])

add(id="REFS-08", severity="good",
    claim=("Item 3: across ALL ok proofs, every original constant occurrence (prov term or syntax, not a binder; "
           "985,605) reads as one of the allowed shapes. None is outside them. Shapes: exact name 381,562; "
           "dotted suffix 313,544; field piece 226,034; numeric field piece 39,352 (`h.1` → And.left, `.2` → "
           "Iff.mpr…); notation token 16,997; leading dot 6,902; `_root_.` 1,145; alias 69. The 69 aliases are "
           "64 `export`ed names (e.g. `Finset.mem_antidiagonal` → Finset.HasAntidiagonal.mem_antidiagonal), 4 "
           "escaped names (`«h»`, `«forall»`×2, `«exists»`) and 1 renaming open (`max'` → "
           "CategoryTheory.IsFiltered.max). Every ok proof aligned, and `proof_records_of` raised nothing over "
           "185,361 rows."),
    measured_or_judged="measured (proof_scan.py, details.py); the 69 aliases read in full",
    number={"original_occurrences": 985605, "outside_categories": 0, "numeric_field_pieces": 39352, "alias": 69},
    examples=["alias: row 143959 `max'` (source line 35: `open IsFiltered renaming max → max'`)", "escaped: row 96627 `«h»` → GrpCat.SurjectiveOfEpiAuxs.h"],
    evidence_path=[f"{O}/proof_scan.json", f"{O}/details.json"],
    code=["view note: a decoder must write a numeric piece back as `.1`/`.2` (or the field name) and re-escape `«h»`/`«forall»`; scmd/data/view/source.py:217-221 classifies both as `field_notation`/`alias`"])

add(id="REFS-09", severity="good",
    claim=("Item 1 distributions, ok rows. Statement spans: head 1,817,820 and notation 744,666, the only kinds "
           "with a const_id (2,562,486 statement references). Also label 4,371 (never with a const), node "
           "2,596,898, bvar 4,102,365, other 504, head_abbrev 0, binder 0. Proof occurrences in ok proof spans: "
           "fvar 1,282,579; term 1,217,283 (984,818 original); field 8,741; auxlocal 831; syntax 792; option 5 "
           "(all const null); docelab 0. Database-wide `occ` records: term 5,181,231, fvar 8,845,821, auxlocal "
           "244,052, field 78,436, option 16,968, syntax 1,495, docelab 0; the total 14,368,003 equals VALIDATE "
           "n_occ. Row references: 5,812 stored in 162 rows (5,799 term, 12 field, 1 syntax); 619 placed by the "
           "reader inside written-out notation, equal to VALIDATE n_placed. View kinds in ok proofs: term "
           "689,125; field_notation 265,386; notation 249,388; label 14,668; leading_dot 6,852; option 1,323; "
           "auxlocal 826; alias 69."),
    measured_or_judged="measured",
    number={"statement_reference_spans": 2562486, "proof_view_references": 1227637, "proof_denoting": 961432, "db_occ_total": 14368003},
    examples=[], evidence_path=[f"{O}/render_scan.json", f"{O}/proof_scan.json"], code=[])

add(id="REFS-10", severity="minor",
    claim=("Item 4, the kernel/text gap over ok rows. The kernel references 8,352,712 constants; the text denotes "
           "1,765,171 of them (21.1%). Surplus: 6,587,541 (mean 35.5 per row, median 23, p90 79, p99 205, max 791; "
           "999 rows have none). By role: instance 3,456,669, premise 1,012,466, definition 691,941, inductive "
           "596,654, projection 587,966. Of the surplus, 541,057 are named by a notation span; the remaining "
           "6,046,484 have no span. Most common: Eq, congrArg, OfNat.ofNat, id, Eq.mpr, DFunLike.coe, Eq.trans, "
           "Membership.mem, Nat, True, of_eq_true, Eq.refl. The other direction matters for a view: 27,231 "
           "text-denoted constants in 15,614 ok rows (8.4%) are NOT kernel references (premise 23,685, e.g. "
           "unused simp args `Function.comp_apply` 747, `smul_eq_mul`, `ne_eq`, `Set` 434). BASE cannot be "
           "derived from `references` alone, or those pointers have no slot."),
    measured_or_judged="measured (proof_scan.py, kernel_gap_rows.jsonl)",
    number={"kernel_refs": 8352712, "denoted": 1765171, "surplus": 6587541, "surplus_notation_named": 541057,
            "text_not_kernel": 27231, "rows_text_not_kernel": 15614, "rows_empty_depth1": 136},
    examples=["Function.comp_apply (747 rows)", "Set.mem_ofPred_eq (573)", "rfl (141)"],
    evidence_path=[f"{O}/proof_scan.json", f"{O}/kernel_gap_rows.jsonl"], code=["scmd/data/view/source.py:112-120 (`DbRow.depth1`)"])

add(id="REFS-11", severity="good",
    claim=("Item 5: v5c's pointer defects are gone at the database and view level. (a) `rfl` in an "
           "rcases/obtain/rintro PATTERN recorded as a constant: 0, checked precisely over all ok proofs. 11,008 "
           "pattern `rfl` tokens carry no span, which is correct. (b) A local read as a constant (`v` ↦ "
           "`Valued.v`): 0 constant occurrences at a local's position. 12 term occurrences coincide with a written "
           "local name elsewhere in the same proof, and all 12 are Lean's own constant TermInfo. (c) "
           "Structure-instance field labels: 8,741 proof occurrences are `prov: field` and all 8,741 become "
           "`label`; the 4,371 statement label spans never carry a const. 0 recorded as term. (d) Case labels: "
           "5,927 `prov: term` occurrences inside case-alternative spans (documented, FORMAT.md:313-317), and the "
           "view makes all 5,927 `label`; 0 denoting. Config-option labels `(occs := …)`: 7, all `option`. The "
           "one residue is REFS-04's 9 `intro rfl`-type binders."),
    measured_or_judged="measured (proof_scan.py, details.py); the 12 local-name coincidences read",
    number={"rfl_pattern_recorded": 0, "rfl_pattern_unspanned": 11008, "field_labels": 8741, "statement_labels": 4371,
            "case_labels_term_in_db": 5927, "case_labels_denoting_in_view": 0},
    examples=[], evidence_path=[f"{O}/proof_scan.json", f"{O}/details.json"], code=[])

add(id="REFS-12", severity="minor",
    claim=("The residuals inside recorded shapes. GAP-M2-038: 2 auto-parameter hits (`exact image_nonempty.mpr "
           "(h.imp …)`). A dotted name with a field projection is filtered out, and the tactic text keeps the "
           "author's local `h`, a non-canonical local in a statement render. GAP-M2-036: 6 `aesop_rule` hits, "
           "of which 3 are rule names the syntax pass left unresolved (`orderMonoidWithZeroHom`, `sqrt`, "
           "`im_eq_zero`) and 3 are rule-SET names (FP), plus 1 `by_ascription` (`cell`). In proofs the "
           "instrument files the 39 `mfderiv[`/`HasMFDerivAt[` hits under GAP-M2-037, a render-pass gap. No "
           "render is involved: Mathlib's custom `elab` records no TermInfo, which is GAP-M2-036's class."),
    measured_or_judged="measured; read in full",
    number={"autoparam": 2, "aesop_rule_real": 3, "aesop_rule_set_fp": 3, "by_ascription": 1, "proof_notation_front": 39},
    examples=["rows 84968/84970 (autoparam)", "rows 124141, 178373, 178393 (aesop rule names)", "rows 209075, 209076, 209214 (`rule_sets := [Sym2]`)", "row 213211 (`cell`)"],
    evidence_path=["/data/scmd/scratch/v5d/ml-review/nc11/hits.jsonl", f"{O}/proof_hit_classes.json"],
    code=["scmd-bench Render.lean:305-306 (`fs.isEmpty` drops `foo.mpr`)", "LeanDLLM scmd/data/compliance.py:466-474 (`notation_front` → GAP-M2-037 for proofs too)"])

json.dump(F, open(f"{LANE}/findings.json", "w"), ensure_ascii=False, indent=1)
print(len(F), "findings")
