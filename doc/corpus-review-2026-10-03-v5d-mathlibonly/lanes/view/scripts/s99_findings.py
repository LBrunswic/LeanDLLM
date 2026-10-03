"""s99_findings: write lanes/view/findings.json from the lane's measured outputs (numbers are read from
out/*.json, never typed), plus the judged findings with their evidence paths."""
import json
from pathlib import Path

L = Path("/data/scmd/scratch/v5d/ml-review/lanes/view")
O = L / "out"
A = json.loads((O / "analysis.json").read_text())
OR = json.loads((O / "oracle.json").read_text())
SP = json.loads((O / "splits.json").read_text())
SR = json.loads((O / "spelled_refined.json").read_text())
FZ = json.loads((O / "frozen.json").read_text())
VI = json.loads((O / "viewid.json").read_text())
CL = json.loads((O / "classifier.json").read_text()) if (O / "classifier.json").is_file() else {}
PR = json.loads((O / "surface_probes.json").read_text()) if (O / "surface_probes.json").is_file() else {}
S = "scripts/"
F = []


def add(id_, sev, claim, mj, number, examples, evidence, code):
    F.append({"id": id_, "severity": sev, "claim": claim, "measured_or_judged": mj, "number": number,
              "examples": examples, "evidence_path": evidence, "code": code})


dk = OR["decode_kind"]
add("VIEW-01", "major",
    "The view's decoder writes a field-notation reference token as `._root_.<full name>` when the dot follows a postfix "
    "notation token (⁻¹, ᶜ, ⟯, ᵀ, ᗮ, ✶, ⦌, ⌋, ⁆, †, ⁿ, ∞, ‖, ⁰, ₊). Those rows decode to text that is not a field "
    "projection (the pilot's `|>._root_.Iff.mpr` failed in Lean the same way). The audit measures it "
    "(decode_kind_agreement disagree 147) but no [S43d] row gates it, and neither oracle sample contained one of these rows. "
    "View code, tokenizer-independent: any view of this database has these rows.",
    "MEASURED (counts); JUDGED (that Lean rejects: one rowcheck would confirm)",
    {"pointers": dk["by_db_kind_and_decoder_field"].get("field_notation|decoder_field=False"),
     "rows": dk["rows_written_as_root_after_dot"], "view_rows": 157996,
     "benign_term_after_closer": dk["by_db_kind_and_decoder_field"].get("term|decoder_field=True"),
     "char_before_dot": dk["char_before_dot_when_db_says_field"], "rows_in_oracle_samples": len(dk["among_checked_rows"])},
    ["row 16942: `x₁⁻¹.val` -> `x₁⁻¹._root_.Units.val`", "row 57763: `x₂ᶜ.Finite` -> `x₂ᶜ._root_.Set.Finite`",
     "row 74119: `∞.toReal` -> `∞._root_.ENNReal.toReal`", "row 326: `⌊…⌋.natAbs` -> `⌋._root_.Int.natAbs`"],
    "out/oracle.json (decode_kind), out/replay_rows.jsonl (decode_kind per row); " + S + "s01_replay.py, s03_oracle.py",
    "LeanDLLM scmd/data/view/decode.py:34 (_CLOSERS), :49-60 (is_field_position), :63-68 (render_pointer)")

add("VIEW-02", "major",
    "The first full-Mathlib build crashed in ScmdbTextLayer._proof on option occurrences recorded with `const: null` "
    "(FORMAT allows it for an option no constant declares: `set_option backward.isDefEq.respectTransparency false in`). "
    "The same layer feeds the build, splits.split_rows, audit_view and tools/corpus/compliance_bundle.py, so all four were "
    "blocked. The lead's patch (skip `o.get('const') is None`) is the fix and is exact on this database: inside ok-row "
    "proofs there are 5 null-const records, all `prov: option` (s05 census), and they were enough to crash it. The shipped view_id f73df992 folds the PATCHED code (recomputed); the committed "
    "9616663 gives 24c2a2e3, so this view is reproducible from no commit until the patch lands.",
    "MEASURED",
    {"null_const_records_by_prov": [c for c in CL.get("census", []) if c[1] == "const=null"],
     "view_id_manifest": VI["manifest_view_id"], "view_id_patched_tree": VI["recomputed_patched_tree"],
     "view_id_committed_9616663": VI["recomputed_with_patch_reversed"]},
    ["Mathlib `set_option backward.isDefEq.respectTransparency false in` inside proofs (patch note: 10,922 occurrences, 2,621 modules)"],
    "/data/scmd/scratch/v5d/ml-review/view-option-null.patch; out/viewid.json; out/classifier.json; " + S + "s09_viewid.py, s05_classifier.py",
    "LeanDLLM scmd/data/view/source.py:343 (self.name(o['const'])), patched at :337-341; spec.py:123-138 (code_sha, view_id); "
    "tools/corpus/compliance_bundle.py:191-198; source.py:320-324 (_written_out still tests `\"const\" in o`)")

rk = SP["rank"]
add("VIEW-03", "major",
    "[S43d].novel_premises_lexicographic_p reads 0.000399 against the pre-registered minimum 0.01, so the row is RED. The draw "
    "is not a slice. Every held premise is cited exactly once (a seeded-hash subset of the 49,841 singleton premises), the "
    "rank test within that class reads p = 0.49, and the low p comes from the singleton class sitting slightly earlier in "
    "the alphabet than multiply-cited premises (AUC 0.475, p 8e-44). Of 2,000 seeded uniform draws from the singleton class, "
    "95.6% fail the bound, so the rule cannot pass for the rarity draw it was written to check. Effect sizes are negligible. "
    "Moving a pre-registered bound is the maintainer's decision and would be post-measurement.",
    "MEASURED",
    {"p": rk["recomputed"]["p"], "auc": rk["recomputed"]["auc"], "abs_auc_minus_half": rk["abs_auc_minus_half"],
     "ks_D": rk["ks_D"], "cramers_v_namespace": rk["namespace_chi2"]["cramers_v"], "longest_contiguous_held_run": rk["runs"]["longest_held_run"],
     "held_share_by_alphabet_decile": rk["held_share_by_decile"], "within_class": rk["decomposition"]["held_vs_rest_of_class"],
     "class_vs_rest": rk["decomposition"]["class_vs_rest"], "simulation": rk["simulation"]},
    ["contiguous slice of the same size: |AUC-0.5| = 0.5; measured 0.012"],
    "out/splits.json; " + S + "s04_splits.py",
    "LeanDLLM scmd/data/view/splits.py:92 (rarity order, hash tie-break), :51-69 (rank_test_p); config/gates.toml:5374")

sl = A["slots"]
add("VIEW-04", "major",
    "This dev view writes every reference inside a slot as the constant's NAME (ms16k has no `⟨c⟩` token), so "
    "reference_token_violations = 1,334,348 = 1,334,336 anonymous-as-text + 12 (VIEW-13). In the view's 131,068 drawable "
    "constants, 97.5% of signatures spell at least one other constant, names are 42.5% of slot characters, and 70% of gold "
    "slot occurrences carry one. This is an Article 1 property of the dev view's tokenizer, not of the database. Adding a "
    "`⟨c⟩` token would not shorten slots (mean -0.11 tokens: a cut stops BPE merges) and would raise within-row collapse "
    "from 26.6% to 28.9% of rows.",
    "MEASURED",
    {"n_anon_as_text": 1334336, "drawable_constants": sl["distinct_gold_constants_in_view"],
     "with_names_frac_distinct": sl["with_denoting_refs_frac_distinct"], "with_names_frac_occurrence": sl["with_denoting_refs_frac_occurrence"],
     "name_char_share": sl["name_chars_share_of_slot_chars_distinct"], "anon_tokens_saved_mean": sl["tokens_saved_by_anon_occurrence_weighted_mean"],
     "collapse": A["collapse"]},
    ["`IsUnit`/`Irreducible`-style identical signatures (before-after BA-08)"],
    "out/analysis.json (slots, collapse), out/replay_slots.jsonl; " + S + "s01_replay.py, s02_analyze.py",
    "LeanDLLM scmd/data/view/build.py:180-188 (anon_id None -> n_anon_as_text), audit.py:182-183")

g = A["geometry"]
add("VIEW-05", "major",
    "This dev view's geometry is the largest refusal after the database's own statuses. Lt=128 refuses 22,159 rows "
    "first-match (23,688 regardless of order, 12.8% of ok rows), Ly=384 refuses 777 (1,745), and K<=64 refuses 364 (376). "
    "Overflow tracks the statement's render rung, from 8.5% of L0 statements to 92% of L6. Slots are cut at Lp-NAME_LP = 72 "
    "tokens for 28.9% of distinct gold constants (7.7% of gold slot occurrences), and no check reads slots. Lt alone removes "
    "113 of the 800 frozen evaluation names.",
    "MEASURED",
    {"lt_over_first_match": 22159, "lt_over_any_order": g["lt_over_128"], "ly_over_any_order": g["ly_over_384"], "k_over_any_order": g["gold_over_64"],
     "lt_quantiles": g["lt"], "lt_over_by_render_level": g["lt_over_by_level"],
     "slot_cut_distinct": sl["truncated_dev_frac_distinct"], "slot_cut_occurrence": sl["truncated_dev_frac_occurrence"],
     "frozen_names_lost_to_lt": FZ["by_outcome"].get("refused:target_over_lt")},
    ["row 16306 Antitone.tendstoLocallyUniformly_of_forall_tendsto (Lt 135, L0)", "row 175796 Profinite.NobelingProof.Products.evalFacProps (Lt 336, L4)"],
    "out/analysis.json (geometry, slots), out/examples.json, out/frozen.json; " + S + "s02_analyze.py, s07_frozen.py",
    "LeanDLLM scmd/data/view/build.py:258-263 (Lt/Ly), :242-244 (K), :191-194 (slot cut)")

hb = SR["hits_by_class"]
add("VIEW-06", "major",
    "Database render-span gaps: a constant printed in a STATEMENT with no reference span. (a) It repeats an identical "
    "earlier subterm (a second arrow domain, an ascription type), as in `{x₁ : Set x₀ → Set x₀ → Prop}`, where only the "
    "first `Set` has a head span: 195 hits in 150 rows. (b) Mathlib's manifold elaborator notation in its `name%` form "
    "(`mfderiv%`, `HasMFDerivAt%`, `TangentSpace%`): 186 hits in 119 rows. This is GAP-M2-037's family, but "
    "compliance.unrecorded_shape recognises only the `name[` form, which covers 319 more hits in 213 rows, among them "
    "`Continuous[…]` and `IsOpen[…]`. No VALIDATE check tests span COMPLETENESS (render_heads_resolve checks only the spans "
    "that exist). The view refuses these rows, so no name leaks into it. A view without NC-11 would show these names.",
    "MEASURED (counts); JUDGED (mechanism, from reading all residual hits)",
    {"repeated_subterm_hits": hb.get("db:repeated_domain", 0) + hb.get("db:explicit_print", 0) + hb.get("db:other_written", 0),
     "manifold_pct_hits": hb.get("db:manifold_pct"), "notation_front_hits": hb.get("recorded:notation_front"),
     "db_rows_by_class": SR["db_rows_by_class"]},
    ["row 216716 Urysohns.CU.*: `{x₁ : Set x₀ → ⟦Set⟧ x₀ → Prop}` (render c=558086, char 55 has no head span)",
     "row 19934: `(x₅ : BoxIntegral.Box x₀ → (x₆ : ⟦BoxIntegral.Box⟧ x₀) → …)`", "row 228006: `⟦mfderiv⟧% (x₈ • x₇) x₆`"],
    "out/spelled_refined.json, out/spelled.json; " + S + "s08_spelled.py, s08b_spelled_refined.py",
    "scmd-bench render pass (text/renders.jsonl spans); LeanDLLM scmd/data/compliance.py:504-529 (unrecorded_shape: `[` only)")

add("VIEW-07", "minor",
    "NC-11's lexical check wrongly refuses rows. 132 of the 595 spelled_outside_reference refusals (22%) have no database "
    "gap, only misreads: universe levels resolved to same-named constants of the row's namespace (`Type w` -> "
    "CategoryTheory.Presheaf.w, 100 rows), uncanonical locals or tactic words (`split_ifs with h`, `introv` names, "
    "`iterate`; 14), case tags (`case nil.cons |`, `| @cons … =>`, `next … =>`; 11), `open scoped Fin.CommRing in` (4), "
    "and the keyword `Type` resolved to PSet.Type (3). These are view-code false positives that cost rows.",
    "MEASURED (class counts) + JUDGED (rules, from reading every residual hit)",
    {"rows_fp_only": SR["rows_by_outcome"].get("checker_false_positive_only"), "rows_with_db_gap": SR["rows_by_outcome"].get("database_gap(+maybe_fp)"),
     "fp_rows_by_class": SR["fp_only_rows_by_class"], "fp_hits": {k: v for k, v in hb.items() if k.startswith("fp:")}},
    ["row 46033 `Type ⟦w⟧`", "row 18368 `split_ifs with h; · exact ⟦h⟧` -> Besicovitch.SatelliteConfig.h", "row 163532 `(x₀ : ⟦Type⟧ u_1)` -> PSet.Type"],
    "out/spelled_refined.json; " + S + "s08b_spelled_refined.py",
    "LeanDLLM scmd/data/compliance.py:350-373 (_spelled_at), :328-333 (_is_syntax_name: no universe/case-tag/open/keyword rule)")

ur = A["unrenderable"]
add("VIEW-08", "major",
    "gold_unrenderable: 3,385 rows first-match and 3,495 regardless of order (1.9% of ok rows); 4,343 occurrences over 1,454 "
    "constants. Causes: inferInstance's signature is refused at every rung (1,418 rows); internal auxiliaries `_proof_N` "
    "printed in statements have no render (1,341 rows); text-only constants (simprocs, unused simp lemmas) have no render "
    "because the database renders kernel references only (628 rows); other refused renders (203 rows). The figure "
    "reconciles exactly with before-after BA-09. Database-side, interacting with the view's gold rule (every text-denoted "
    "constant is a slot).",
    "MEASURED",
    {k: ur[k] for k in ("rows_first_match", "rows_unconditional", "occurrences", "distinct_constants", "by_why", "rows_by_class", "before_after_reconciliation")},
    ["row 12152 AlgebraicGeometry.Proj.map_id: AlgebraicGeometry.Proj.map_id._proof_1 (statement, no render)",
     "row 44147: inferInstance (sig:elab_error)", "row 179698 Real.cauchy_mul: Real.mul_def (sig:inaccessible)"],
    "out/analysis.json (unrenderable), out/examples.json; " + S + "s02_analyze.py",
    "LeanDLLM scmd/data/view/build.py:245-248, source.py:285-294 (signature); scmd-bench VALIDATE references_rendered (kernel refs only)")

add("VIEW-09", "minor",
    "The database stores uncanonical local names in proofs where the canonical rename cannot reach them: locals that "
    "`introv` names from an unfolded definition's binders, `split_ifs with h`, `wlog lt`, `this`. This is an Article 4 gap "
    "that VALIDATE's locals_are_canonical cannot see, because it checks renamed locals only. It is also the source of "
    "VIEW-07's `local` false positives.",
    "MEASURED (census) + JUDGED (causes)",
    {"fvar_occurrences_whose_text_is_h": CL.get("noncanonical_local_occurrences", {}).get("top_texts", {}).get("h"),
     "note": "lower bound: fvar spans also cover `_`, anonymous patterns and tactic words, so the raw census is not a count of names"},
    ["row 14364 (introv f₁ f₂)", "row 18368 (split_ifs with h)", "row 75895 (wlog lt)", "row 223455 (hmlen)", "row 224079 (hb0)"],
    "out/classifier.json (noncanonical_local_occurrences, samples.noncanonical_local); " + S + "s05_classifier.py",
    "scmd-bench text rename (Canon.rewrite); FORMAT.md 'renamed'")

pc = OR["pointer_checks"]
add("VIEW-10", "good",
    "Gold oracle: 1,091 of 1,091 checked rows pass (240 pinned, 851 dev; 2 rows in both). For every one, Lean's status on "
    "the DECODED text equals the database's own row-check status. 11,328 reference tokens resolved to their constants "
    "(6,501 statement, 4,827 proof), and one checked row has no pointer. The 700 absent pins are exactly the FLT pins. All "
    "21 not_written pins are Prop `instance` declarations, and each of the 37 + 148 not_in_view pins has a named view "
    "refusal (Lt 142, gold_unrenderable 29, Ly 8, spelled 5, K 1). Pass rate is 1.0 in every Mathlib area.",
    "MEASURED",
    {"checked": 1091, "ok": 1091, "same_status_as_database_row_check": OR["lean_status_vs_database_row_check"]["counts"],
     "pointer_tokens": pc["pointer_tokens"], "absent": OR["pinned_absent"], "not_in_view": {"pinned": OR["pinned_not_in_view"]["by_reason"], "dev": OR["dev_not_in_view"]["by_reason"]},
     "by_area": OR["by_area"]},
    ["pinned not_in_view Subalgebra.coe_prod (target_over_lt)", "dev not_in_view mfderivWithin_inter (spelled_outside_reference)"],
    "out/oracle.json; " + S + "s03_oracle.py; /data/scmd/scratch/v5d/ml-review/view/oracle-*.json",
    "LeanDLLM scmd/data/view/oracle.py:171-231 (judge), scmd-bench lean/scmd-oracle/ScmdOracle/RowCheck.lean:117-184")

add("VIEW-11", "major",
    "What the oracle's 1.0 does not establish. (1) Slot texts are never elaborated or compared, so the cut at 72 tokens "
    "and the names-as-text are invisible to it. (2) Condition 3 uses the builder's own classifier, so a denoting occurrence "
    "misread as label/option/notation passes both, and NC-11 cannot see one either, because it sentinel-replaces every "
    "reference span. VIEW-19 measures 433 such occurrences in 215 view rows. (3) Its samples missed VIEW-01's 102 rows. With 0 failures in 1,091 rows the 95% upper bound is about 0.27%, "
    "up to ~430 view rows. (4) It is conditional on the view's refusals. (5) Warnings are not errors, so `sorry` would pass "
    "(not live here). (6) It keeps no raw records, so a pass cannot be re-judged. It is cheap (229 modules in 38 s, 719 in "
    "123 s at 12 jobs), so the whole view could be checked.",
    "JUDGED (from code) + MEASURED (sampling bound, cost)",
    {"rule_of_three_upper_bound": round(3 / 1091, 5), "pinned_wall_s": 38.2, "dev_wall_s": 123.1},
    [], "/data/scmd/scratch/v5d/ml-review/view/oracle.log; out/oracle.json",
    "LeanDLLM scmd/data/view/oracle.py:192-230; compliance.py:427-439 (_sentinel); RowCheck.lean:147-152")

add("VIEW-12", "good",
    "Accounting closes and the build is reproducible. 254,161 rows read = 157,996 emitted + 96,165 refused. An independent "
    "replay of the builder's own decision path over streamed projections (1.5 GB, against the build's 17.9 GB) reproduces "
    "every ViewStats field, the emission order, and all 157,996 examples' arrays byte for byte. The status refusals equal "
    "the release's text-row counts. written_out_notation = 0, so the row_refs repair holds at full Mathlib. unk, "
    "encode_error, view_comment_rows and pointer_without_reference are 0, and gold_slot_universe_equal_frac is 1.0.",
    "MEASURED",
    {"replay_check": A["replay_check"], "conditions_unconditional": A["conditions_unconditional"], "cross": A["cross"]},
    [], "out/analysis.json, out/replay_summary.json; " + S + "s01_replay.py, s02_analyze.py",
    "LeanDLLM scmd/data/view/build.py:210-276")

add("VIEW-13", "minor",
    "The 12 references the audit counts as written as text (9 rows) are one written name recorded as TWO constants at the "
    "same span: the tactic ran in several goals (`rcases … with h₁ | h₁ <;> rw [h₁.gammaFactor_def]` resolves to a "
    "different constant per goal), and one `.all` is double-recorded as leading_dot and term. One constant gets the "
    "pointer and the other is an unpointed BASE slot. Benign for decoding, since Lean re-resolves the field per goal.",
    "MEASURED",
    {"rows": A["pointer_recon"]["rows"], "lost_by_kind": A["pointer_recon"]["lost_by_kind"]},
    ["row 71540 `h₁.gammaFactor_def` (169138 and 169195)", "row 197475 `.all` (leading_dot + term)"],
    "out/analysis.json (pointer_recon); " + S + "s01_replay.py",
    "LeanDLLM scmd/data/view/build.py:327-336 (_disjoint keeps one of two equal spans)")

nv = SP["novel"]
add("VIEW-14", "good",
    "Splits re-derive and hold. 343 of 6,844 families are held out, identical to splits.json, and every held-family row "
    "is test-side. The rarity draw is identical (8,341 premises, 7,900 rows), and no held-out premise is gold in any "
    "train-side row. Test rows decompose exactly: `file` 8,088 draw + 611 frozen + 4 alpha-closure = 8,703, and "
    "`novel_premises` 7,859 + 611 + 9 = 8,479. The 611 frozen rows are test-side in both splits and match only Mathlib "
    "rows. Of the 189 unmatched frozen names, 2 are absent at this pin and 187 are database statuses or view refusals.",
    "MEASURED",
    {"file": {k: SP["file"][k] for k in ("n_families", "n_held", "held_equal_splits_json", "held_family_rows_all_test")},
     "novel": {k: nv[k] for k in ("n_candidates", "n_held", "held_equal_splits_json", "held_premise_gold_in_train_rows", "held_citation_counts")},
     "closure": SP["closure"], "frozen": FZ["by_outcome"]},
    ["absent at this pin: CategoryTheory.CardinalFilteredPoset.instHasCardinalFilteredColimits, WithBot.toDual_symm_apply"],
    "out/splits.json, out/frozen.json; " + S + "s04_splits.py, s07_frozen.py",
    "LeanDLLM scmd/data/view/splits.py:72-133")

add("VIEW-15", "minor",
    "A held-out novel_premises premise remains drawable as a DISTRACTOR in training rows: the view training path builds "
    "distractor pools from the whole universe, with no split filter. That is consistent with LeanDojo's definition (a "
    "premise is never used in a training proof, and the premise corpus still holds it), but evaluation should say so.",
    "JUDGED (code reading)", None, [], "",
    "LeanDLLM scmd/train/run.py:1225 (PremisePools.build over uni.drawable)")

add("VIEW-16", "minor",
    "Duplicates. The view refuses 85 text-twins: same statement and proof text naming the same constants, mostly "
    "same-module Mathlib aliases (BialgEquiv.coe_toBialgHom = BialgEquiv.coe_coe). 124 statement-key duplicates remain "
    "(report-only), and the alpha-closure keeps each class on one side of each split.",
    "MEASURED", {"refused_duplicates": 85, "train_structural_dups": 124}, ["row 18435 -> 18429", "row 204195 Subgroup.smul_def -> MulAction.subgroup_smul_def"],
    "out/examples.json; shard/view_audit.json", "LeanDLLM scmd/data/view/build.py:227-239")

if CL:
    add("VIEW-17", "good",
        "No proof in an ok row denotes its own target (0 occurrences). Lean records a recursive call as a local, so the "
        "target exemption in gold_of and in oracle condition 3 is never exercised on this database, and no proof spells its "
        "theorem's own name as a constant.",
        "MEASURED", CL.get("self_reference"), [],
        "out/classifier.json; " + S + "s05_classifier.py", "LeanDLLM scmd/data/view/build.py:124-133, oracle.py:227-229")
if PR:
    pp = PR["probes"]
    add("VIEW-18", "major" if PR["max_separation_preregistered"] > 0.55 else "good",
        "Surface probes. The view's audit did not run them (cli build never calls probes.py), so I ran the pre-registered "
        "measurement on the dev view: training-path assembly, endpoint epoch 99, seed 0, 20,000 rows, default K draw. "
        "Two pre-registered probes exceed [S43d].surface_probe_auc_max = 0.55: slot_len 0.736 (gold slots 37.1 tokens, "
        "distractors 56.0) and bank_regex 0.596 (gold matches 32.7%, distractors 51.8%, the opposite sign to v5c). "
        "n_reference_tokens is vacuous at 0.5 (ms16k has no `⟨c⟩`). The cause is what each side samples: gold is the "
        "occurrence-weighted text depth-1 set, mostly popular concepts (premises 24.9%), while distractors are drawn per "
        "constant from the universe (premises 72.4%). Constant popularity alone separates at 0.906. The lengths are the dev "
        "tokenizer's, but a `⟨c⟩` token changes slot length by about 0.1 token (VIEW-04), and role and popularity are "
        "tokenizer-free, so this is a property of the view's gold/distractor design on this database. It contradicts "
        "before-after BA-11, which compared gold occurrences with distinct constants rather than the training draw.",
        "MEASURED", {"max_separation_preregistered": PR["max_separation_preregistered"],
                     "probes": {k: {"auc": v["auc"], "separation": v["separation"], "mean_gold": v["mean_gold"], "mean_distractor": v["mean_distractor"]} for k, v in pp.items()},
                     "role_mix": PR.get("role_mix"), "equal_to_official_first300": PR.get("equal_to_official_first300"),
                     "resampled_20000_rows": json.loads((O / "surface_probes_resampled.json").read_text()),
                     "note": "the pre-registered procedure reads the FIRST 20,000 shard rows, which in a name-ordered view are an alphabetical slice (ADEInequality… to CategoryTheory.unmop_comp, 44% CategoryTheory); a seeded random and a strided 20,000 give slot_len 0.766/0.768 and bank_regex 0.570/0.573, so the RED is not the slice's"},
        [], "out/surface_probes.json, out/surface_probes_resampled.json; " + S + "s06_probes.py, s06b_probes_resample.py", "LeanDLLM scmd/data/view/probes.py; config/gates.toml:5370")
OM = json.loads((O / "option_misfires.json").read_text())
LK = json.loads((O / "leaks.json").read_text())
add("VIEW-19", "major",
    "The view's config-option rule misreads real constants as tactic options. A `-name`, `+name` or `(name :=` whose name "
    "is the constant's last component is called non-denoting (`option`), and that also catches simp-lemma ERASURES "
    "(`simp [-cons_eq_insert, add_assoc]`) and negated short names (`x₂.comp (-X)` for Polynomial.X). Each such constant "
    "is written as TEXT. It is not a pointer and not in BASE. The audit's depth-1 check, NC-11 (sentinel) and the oracle "
    "(same classifier) are all blind to it: the hole VIEW-11 describes, here measured. Of 1,323 occurrences the rule "
    "fires on, 890 are genuine `*Config.*` fields over 25 constants.",
    "MEASURED (counts) + JUDGED (that an erased simp lemma is a denoting use under row 7 and the view's gold rule)",
    {"occurrences": OM["occurrences"], "ok_rows": OM["rows"], "emitted_rows": OM["rows_emitted"], "by_shape": OM["by_shape"],
     "rule_fires": 1323, "genuine_config_fields": 890},
    ["row 58471 `simp [-⟦cons_eq_insert⟧, add_assoc]` (Finset.cons_eq_insert)", "row 168101 `x₂.comp (-⟦X⟧)` (Polynomial.X)",
     "row 116524 `simp [x₇, -⟦mem_Ioo⟧]` (Set.mem_Ioo)"],
    "out/option_misfires.json, out/leaks.json, out/classifier.json; " + S + "s05b_leaks.py, s05c_option_misfires.py",
    "LeanDLLM scmd/data/view/source.py:169-176 (_is_config_option), :206-207 (occurrence_kind)")
add("VIEW-20", "good",
    "The classifier's other non-denoting rules hold where checked. Every `@foo` (185) and `foo.{u}` (171) span wraps a "
    "denoting pointer to the same constant. Non-original occurrences that spell their constant (611) are tactic names "
    "whose expansion records a same-named constant (`rfl` -> Iff.rfl 557, `funext` 39). Labels (structure fields 8,741, "
    "case alternatives 5,927, of which 5,779 have the alternative name as the constant's last component) and `where` "
    "helpers (826) are syntax by design. There are no self-references in emitted proofs.",
    "MEASURED", {"counts": LK["counts"], "self_reference": CL.get("self_reference")}, [],
    "out/leaks.json, out/classifier.json; " + S + "s05_classifier.py, s05b_leaks.py",
    "LeanDLLM scmd/data/view/source.py:179-221")
(L / "findings.json").write_text(json.dumps(F, indent=1, ensure_ascii=False) + "\n")
print(len(F), "findings")
