"""Writes lanes/renders/findings.json from the measured artifacts in out/ (numbers are re-read from
the JSON files, not typed by hand, wherever a script produced them)."""
import json
from pathlib import Path
O = Path("/data/scmd/scratch/v5d/ml-review/lanes/renders/out")
L = "/data/scmd/scratch/v5d/ml-review/lanes/renders/"
R = "/home/maxbrain/scmd-bench-v5d-reader/lean/scmd-export/ScmdExport/"
cen = json.load(open(O / "census.json")); c2 = json.load(open(O / "census2.json"))
rj = json.load(open(O / "rowsjoin.json")); col = json.load(open(O / "collapse.json"))
rc = json.load(open(O / "row_collisions.json")); sj = json.load(open(O / "source_join.json"))
sm = json.load(open(O / "summary.json")); sf = json.load(open(O / "served_flags.json"))
ref = json.load(open(O / "refusals.json")); cl = json.load(open(O / "closure_check.json"))
slc = json.load(open(O / "subject_loss_cite.json")); md = json.load(open(O / "mdata_probe.json"))
un = json.load(open(O / "untagged_notation.json")); zs = json.load(open(O / "zero_spans.json"))
pk = col["per_kind"]
F = []
def add(i, sev, claim, mj, number, examples, ev, code=None):
    F.append({"id": i, "severity": sev, "claim": claim, "measured_or_judged": mj, "number": number,
              "examples": examples, "evidence_path": ev, "code": code})

add("RND-01", "major",
    "Concepts are still shown by bare type: a sig render is the constant's TYPE, so distinct classes/structures/inductives/definitions share one text. "
    "The corpus_v5c exhibits recur verbatim: Group, CommGroup, AddCommGroup, Ring, Field, Monoid = `(x₀ : Type u) : Type u` (a group of 152 concepts); "
    "Function.Injective = Function.Surjective; Antivary = Monovary; Real.sin = Real.cos = 32 other `(x₀ : ℝ) : ℝ`. A view that presents a concept slot by its sig "
    "shows two or more IDENTICAL slots in 58.3% of ok rows. Classes/structures can be told apart by their constructor's rendered sig (97.4% of collapsed members, all unique within their group); "
    "definitions cannot: only 439 of 57,674 definitions with a sig have a rendered equation lemma, and no value is ever rendered as text (Article 12(a)1 asks for a transparent definition's body).",
    "measured",
    {"class_sharing_text": f"{pk['class']['shares_text_with_any']}/{pk['class']['constants']}",
     "structure_sharing_text": f"{pk['structure']['shares_text_with_any']}/{pk['structure']['constants']}",
     "inductive_sharing_text": f"{pk['inductive']['shares_text_with_any']}/{pk['inductive']['constants']}",
     "def_sharing_text": f"{pk['def']['shares_text_with_any']}/{pk['def']['constants']}",
     "ok_rows_with_identical_concept_slot_texts": f"{rc['rows_with_identical_slot_texts_concept_roles']}/{rc['ok_rows']}",
     "concept_citations_on_shared_text": rc["concept_citations_on_shared_text"], "concept_citations": rc["concept_citations"],
     "class_structure_ctor_disambiguation": col["class_structure_ctor_disambiguation"],
     "defs_with_rendered_equation_lemma": col["all_defs_equation_lemma"]},
    ["Group/CommGroup/AddCommGroup/Ring/Field: `(x₀ : Type u) : Type u`",
     "Function.Injective = Function.Surjective: `{x₀ : Sort u_1} {x₁ : Sort u_2} (x₂ : x₀ → x₁) : Prop`",
     "Real.sin = Real.cos: `(x₀ : ℝ) : ℝ`", "row 4917 cites AddCommGroup, AddCommMonoid, AddMonoid, Semiring (one text)",
     "Group.mk sig: `{x₀ : Type u} [x₁ : DivInvMonoid x₀] (h₀ : ∀ (x₂ : x₀), x₂⁻¹ * x₂ = 1) : Group x₀` (distinguishes Group)"],
    L + "out/collapse.json; out/row_collisions.json (scripts/collapse.py, scripts/row_collisions.py)")

add("RND-02", "major",
    "Readability is decided by the ladder level, and every rung above L0 is noisy. L0 statements read like the source (98.8% carry none of: universe annotations, named arguments, `@`, `_scmdb` names, prefix-notation heads, internal names). "
    "From L1 the printer adds named arguments (`Eq (α := …)`, 78% of stmt L1), from L2 universes on every constant, and because the rungs are CUMULATIVE (lvl ≥ 2 keeps pp.universes) L3–L5 also print `Eq.{u+1}`, `HAdd.hAdd.{0,0,0}`, `Membership.mem.{u,u} s x` (argument order reversed against `x ∈ s`) instead of infix notation: at L2-L6 equality is NEVER printed infix (0 of 14,634 statements write ` = `; 10,286 write `Eq.{…}`), against 66,325 infix and 1 prefix at L0. "
    "17.2% of SERVED statements (ok rows) carry such noise; the median conclusion is 1.6× the source's at L0, 2.2× L1, 3.7× L3, 6.2× L4, 67× L6. The lead's AlgHom.coe_coe (L4) is representative of L4 (0.56% of statements), not of the corpus (L0 = 83.5%).",
    "measured",
    {"served_ok_rows": sf["ok_rows"], "served_flag_share": sf["served_flag_share"], "stmt_level_share": {k: v for k, v in sm["level_share"].items() if k.startswith("stmt")},
     "sig_level_share": {k: v for k, v in sm["level_share"].items() if k.startswith("sig")},
     "clean_share_by_level": {k: round(v.get("clean_short", 0) / v["_n"], 3) for k, v in c2["flags_by_level"].items()},
     "conclusion_inflation_median_by_level": {k: v["p50"] for k, v in sj["conclusion_ratio_by_level"].items()},
     "eq_forms_by_level": json.load(open(O / "eq_forms.json"))},
    ["c=24382 AlgHom.coe_coe L4: source `⇑(f : A →ₐ[R] B) = f` → `Eq.{max (v + 1) (w + 1)} (α := x₁ → x₂) (DFunLike.coe.{…} (F := AlgHom.{u, v, w} x₀ x₁ x₂) (β := fun (x_scmdb1 : x₁) ↦ x₂) …)`",
     "c=732133 locallyConvexSpace_iff_exists_convex_subset_zero L2: `Membership.mem.{u_2, u_2} (nhds.{u_2} 0) x₂` for the source `U ∈ (𝓝 0 : Filter E)`",
     "c=174988 EReal.coe_sub_bot L3: `Eq.{1} (HSub.hSub.{0, 0, 0} (↑x₀ : EReal) Bot.bot.{0}) Top.top.{0}`",
     "c=527523 Submodule.bot_orthogonal_eq_top L1: `Eq.{u_2 + 1} (α := Submodule x₀ x₁) ⊥ᗮ ⊤` for `(⊥ : Submodule 𝕜 E)ᗮ = ⊤`",
     "c=748674 zero_lt_four L3: source `(0 : α) < 4` → `… [NeZero.{u_1} (1 : x₀)] … : LT.lt.{u_1} (0 : x₀) (4 : x₀)` (one untyped numeral sends the whole statement through universes)",
     "c=412493 PSet.notMem_empty L5: `Not (Membership.mem.{u + 1, u + 1} (γ := PSet.{u}) EmptyCollection.emptyCollection.{u + 1} x₀)` for `x ∉ (∅ : PSet.{u})`"],
    L + "out/census2.json, out/served_flags.json, out/source_join.json, out/eq_forms.json, out/samples_level.md, out/faithful_packets.md",
    R + "Render.lean:79-120 (levelOptions: `if lvl ≥ 1` analyze, `if lvl ≥ 2` universes, inherited by L3-L5)")

add("RND-03", "major",
    "`defeq_inst` accepts a text that states a DIFFERENT proposition when instance unfolding makes the two defeq. The core coe lemmas of subobjects are stored with their subject erased: "
    "Subgroup.coe_top, Submonoid.coe_top, Subring.coe_top, Subfield.coe_top, Submodule.top_coe, TopologicalSpace.Opens.coe_top, Closeds/Compacts/Clopens, LowerSet, BooleanSubalgebra… all read "
    "`Eq (↑Top.top : Set x₀) Set.univ` — the text never names the structure (it is hidden, no span), so the read-back can only be `(⊤ : Set G) = univ`; the row check passes (`rfl`) as defeq_inst. "
    "Pattern scan: 75 such renders (65 ok rows; 84 ok rows cite them). The firstDiff that would show it is discarded for accepted statuses. In a seeded hand sample of 50 other defeq_inst renders (25 stmt + 25 sig) 50/50 stated the same proposition as the source, so the failure is rare but unbounded by any check.",
    "measured (pattern scan, citations) + judged (50-render hand sample)",
    {"class_a_subject_lost": slc["class_counts"].get("a"), "ok_rows_citing": slc["ok_rows_citing_class"].get("a"),
     "own_rows": "65 stmt ok rows (defeq_inst) + 10 sig of not_written twins", "stmt_defeq_inst_total": 6841, "ok_rows_check_defeq_inst": 6666,
     "hand_sample_benign": "50/50"},
    ["c=49663 BooleanSubalgebra.coe_top (row 19022, ok): source `(⊤ : BooleanSubalgebra α) = (univ : Set α)` → `{x₀ : Type u_2} [BooleanAlgebra.{u_2} x₀] : Eq.{u_2 + 1} (↑Top.top.{u_2} : Set.{u_2} x₀) Set.univ.{u_2}`; BooleanSubalgebra hidden",
     "c=525056 Subgroup.coe_top L3", "c=543385 TopologicalSpace.Opens.coe_top L3", "c=145269 CompleteSublattice.coe_bot L1: `Eq (α := x₀) ↑⊥ ⊥` (binder x₁ unused)"],
    L + "out/subject_loss.json, out/subject_loss_list.tsv, out/subject_loss_cite.json, out/defeq_review.md",
    R + "Render.lean:565-575 (defeqInst at .instances), 580-602 (compareTypes returns defeq_inst), 938-950 (acceptedStatus), 1040 (err dropped for accepted)")

add("RND-04", "major",
    "Statement texts name constants that are NOT references of their row. (a) INTERNAL auxiliaries printed by name (`_proof_N`, `_auto_N`, `match_N`, `_autoParam`): 32,499 spans in 5,793 accepted renders; 1,366 ok rows; in 898 ok rows the name is the TARGET'S OWN auxiliary (`AbstractMeasure.contractFst_apply._proof_3`), so the target's name is written inside its own statement. "
    "(b) Type ascriptions the printer inserts (pp.analyze / L3 `(↑x : Set α)`) mention constants absent from the kernel type: 1,110 ok rows have a statement span to a non-internal constant outside the row's `references` (inductive 591, definition 535 spans). FORMAT.md says a statement's references ARE its render's spans; with these, statement spans ⊄ row references.",
    "measured",
    {"internal_spans": c2["internal_spans"], "internal_renders": c2["internal_renders"],
     "ok_rows_internal_span": rj["ok_rows_with_internal_span_const"], "ok_rows_own_name_aux": rj["ok_rows_whose_statement_names_own_internal_aux"],
     "ok_rows_span_not_in_references": rj["ok_rows_with_span_const_not_in_references"], "by_role": rj["span_const_not_in_references_by_role"]},
    ["row 490 AbstractMeasure.contractFst_apply: `continuous_toFun := AbstractMeasure.contractFst_apply._proof_3 x₄ x₅`",
     "c=67249 CategoryTheory.ComposableArrows.homMk₅_app_one: `_proof_449` … `_proof_454` (private internals) in binder types",
     "c=653 Absorbent.submodule_eq_top L3: span `Set.{u_3}` from `(↑x₂ : Set.{u_3} x₁)`; Set is not in the type's constants",
     "row 1336 AddCircle.coe_zero: span to HasQuotient.Quotient, not a reference"],
    L + "out/census2.json, out/rowsjoin.json (scripts/census2.py, scripts/rowsjoin.py)",
    R + "Render.lean:84 (pp.proofs true prints abstracted proofs), 102 (L3 pp.coercions.types)")

add("RND-05", "minor",
    "5,217 ok rows (2.8%) cite a constant whose render was refused, so its slot has no text. 4,573 of them are `inferInstance`: its sig `{x₀ : Sort u} [x₁ : x₀] : x₀` fails the read-back with `invalid binder annotation, type is not a class instance` (the read-back keeps checkBinderAnnotations on). `Equiv.mk` (189 rows) fails because its autoParam tactic `by intro; first | rfl | ext <;> rfl` is printed across lines and does not parse. Overall 587 renders are refused (0.16%), 119 of them cited.",
    "measured",
    {"ok_rows_citing_textless_constant": rj["ok_rows_with_a_referenced_constant_without_text_any"],
     "by_role": rj["ok_rows_with_a_referenced_constant_without_text_by_role"], "refused_renders": ref["n"], "refused_cited_constants": ref["constants_cited"]},
    ["c=720343 inferInstance sig L6 elab_error, cited by 4,573 ok rows", "c=178285 Equiv.mk sig L6 elab_error `unexpected identifier; expected ')'`, 189 rows"],
    L + "out/rowsjoin.json, out/refusals.json, out/refusals.md",
    R + "Render.lean:155-157 (rtOptions: no checkBinderAnnotations false), 376-382 (autoParam tactic syntax printed in a binder)")

add("RND-06", "minor",
    "43 statements are refused as `mismatch` with err `(no structural difference found)` although nothing differs but metadata: every one of them carries an `mdata` node (`noindex`, from Mathlib's `ofNat(n)` = `no_index (OfNat.ofNat n)`) in its kernel type, which the printed text cannot reproduce; compareTypes compares with Expr.eqv without erasing mdata, while firstDiff skips mdata (hence the empty diff). Control: 0 of 300 seeded accepted stmt types carry mdata. These rows are refused (no_render); the 47 stmt mismatch refusals are cited 422 times by ok rows.",
    "measured",
    {"mismatch_no_structural_difference": 43, "with_mdata": "43/43 (+1 sig, save_info)", "control_accepted_with_mdata": md["control"]},
    ["c=390839 Nat.ofNat_pos (cited by 159 ok rows)", "c=733310 map_ofNat (75)", "c=417617 Pi.ofNat_apply", "c=4766 AddConstMapClass.map_add_ofNat'"],
    L + "out/mdata_probe.json, out/refusals.json (scripts/mdata_probe.py)",
    R + "Render.lean:580-602 (compareTypes; normLevels/projNorm keep mdata, projNorm:487), 492-501 (firstDiff skips mdata)")

add("RND-07", "minor",
    "Machine binder names `x_scmdbₖ` / `inst_scmdbₖ` appear in 14,274 accepted renders (4.0%) and in 2.4% of served statements (4,485 ok rows); they are 14.6% of all local spans (1,549,214 of 10,644,137). They come from hidden-argument binders (Canon.hideBinders) that pp.analyze (L1-L5) and explicit mode (L6) print, and the same name is reused by distinct binders in 3,945 renders. Canon.lean says levels 0-4 never print them and pp.analyze rarely does: 9.5-13.6% of L1 and 56-57% of L4 renders do. Article 4 asks for canonical xᵢ/hᵢ only; FORMAT.md documents the `_scmdb` exception. Separately, canonical numbering has gaps in 19,622 renders (documented as allowed) and is out of reading order in 160.",
    "measured",
    {"renders_with_scmdb": sm["renders_with_scmdb_name"], "served_rows_with_scmdb": sf["served_flags"]["scmdb"],
     "local_spans": cen["locals"], "scmdb_prefixes": cen["scmdb_prefixes"][:3], "gap_renders": c2["gap_renders"], "order_violations": cen["canonical_order_violations"]},
    ["c=24382 AlgHom.coe_coe: `(β := fun (x_scmdb1 : x₁) ↦ x₂)` twice, two distinct locals", "c=708850 comap_coe_Ioo_nhdsLT L1: `{ x_scmdb0 : x₀ // x_scmdb0 ∈ Set.Ioo x₁ x₂ }`"],
    L + "out/census.json, out/census2.json, out/summary.json, out/served_flags.json",
    R + "Canon.lean:136-173 (hideBinders, docstring 137-139), Render.lean:125-150 (renameHygienic `_scmdb`), Canon.lean:95-98 (gaps allowed)")

add("RND-08", "minor",
    "Scoped notation DOES print, depending on whether the module left the scope open: at L0, `≫` appears in 3,925 renders while 5,615 others write `CategoryTheory.CategoryStruct.comp …` in prefix; `𝓝` 4,991 vs `nhds` 222; `ℝ≥0∞` 3,454 vs `ENNReal` 625. The render keeps the module's activated scoped entries, so the claim that a render is printed with no opens and \"scoped notation never prints … means the same thing wherever it is read\" does not hold; the same operation has two surface forms.",
    "measured",
    {"L0": sm["scoped_surface_forms_L0"], "accepted": sm["scoped_surface_forms_accepted"]},
    ["≫ is `scoped infixr:80` (Mathlib/CategoryTheory/Category/Basic.lean:138), 𝓝 `scoped[Topology]` (Topology/Defs/Filter.lean:134)",
     "c=58680 toCycles_i L0 prints CategoryTheory.CategoryStruct.comp; c=33379 cocycle_fst_snd prints ≫",
     "c=151551 L1 prints scoped `𝓓^{x₃}_{x₄}(x₁, x₂)`"],
    L + "out/summary.json, out/faithful_packets.md",
    R + "Render.lean:33-35 (claim), 646-649 (renderEnv keeps env state); FORMAT.md:168-170")

add("RND-09", "minor",
    "No per-render reason is recorded for a constant of the kernel type that has no span (the probe's nDirect/nExtent/nHidden are computed only with coverage=true and never written). Hidden constants are common and mostly by design (instances 99%, implicit arguments, coercion functions): 77.2% of served statements have a hidden NON-instance statement-side reference. Untagged notations are broader than FORMAT.md's single example (manifold notation): ∑/∏/⋃/⋂ leave Finset.sum/Finset.prod/Set.iUnion/Set.iInter unspanned in 96-99% of the renders that use them; ↑/⇑/↥ and numerals likewise; 9 renders have zero spans although their type uses Exists/Sigma/PSigma.",
    "measured",
    {"ok_rows_hidden_noninstance_statement_ref": rj["ok_rows_with_hidden_noninstance_statement_ref"],
     "statement_side_refs_without_span_by_role": rj["statement_side_refs_without_span_by_role"],
     "low_span_rate_constants": un["low_span_rate_constants"][:12], "zero_span_renders": zs["counts"]},
    ["c=2420 AddChar.coe_prod: `⇑(∏ x₅ ∈ x₃, x₄ x₅) = ∏ x₆ ∈ x₃, ⇑(x₄ x₆)` — Finset.prod has no span", "c=181178 Exists.elim: zero spans, type mentions Exists"],
    L + "out/census2.json, out/rowsjoin.json, out/untagged_notation.json, out/zero_spans.json",
    R + "Render.lean:240-243, 885-897 (coverage counts only when coverage=true), 1033-1043 (renderLine writes none); FORMAT.md:365-370")

add("RND-10", "minor",
    "Stale documentation of the ladder inside the renderer: the module doc says L3 adds pp.explicit and the ladder is L0..L3; renderLadderTimed's docstring says `L0, then L1, L2, L3`; the code runs seven rungs with explicit mode at L6. FORMAT.md lists the rungs without saying L3-L5 inherit universes and pp.analyze. Also 20 `head_abbrev` spans (`forget` for CategoryTheory.forget, L0) where the context exists to rule abbreviation out.",
    "judged (code read) + measured (head_abbrev)",
    {"head_abbrev_spans": c2["head_abbrev_check"]["ok"]},
    ["c=540629 sig L0 `forget` → CategoryTheory.forget"],
    L + "out/census2.json",
    R + "Render.lean:28-32, 954-957 vs 58-59, 79-120; FORMAT.md:178-185")

add("RND-11", "minor",
    "Refused renders still carry their last rung's text and spans (214 sig + 78 stmt refusals have non-empty text; too_long stores none), so a consumer that does not check `status` would serve an unfaithful text. Documented (`Anything else is a refusal`), but worth a guard in views.",
    "measured", {"refused_with_text": {"sig": cen["nonempty_text"]["sig"] - 170810, "stmt": cen["nonempty_text"]["stmt"] - 186673}},
    ["c=165945 DiffeologicalSpace.CorePlotsOn.mk.inj binder_info_mismatch, 27,791 chars stored"], L + "out/census.json")

add("RND-12", "good",
    "Render coverage and accounting: 358,070 renders = 352,434 (ELAB) + 6,227 (RENDER) − 587 reserved duplicates − 4 collisions; 357,483 accepted (99.84%), 587 refused, each with its reason. Statements: 83.5% read back at L0, 92.1% at ≤L1, 0.55% need explicit mode; signatures 75.6% L0, 4.05% explicit. Status mix (stmt): alpha 82.3%, alpha_univ 9.1%, alpha_norm 3.9%, defeq_inst 3.7%, exact 1.0%.",
    "measured", {"by_form_status": cen["status_level"]}, [], L + "out/census.json (scripts/census.py)")

add("RND-13", "good",
    "Head spans verified independently over ALL renders (not a sample): 5,318,384 of 5,318,384 `head` spans read exactly the constant's own name (joined components, private prefix stripped, `@` and `.{…}` removed), and all 20 `head_abbrev` spans are dotted suffixes. A table of the 9,308 distinct (notation token, constant) pairs is sane at the top (`=`→Eq, `⟶`→Quiver.Hom, `≫`→CategoryStruct.comp, `{`/`}`→the structure's `.mk`).",
    "measured", {"head_ok": c2["head_check"]["ok"], "head_bad": c2["head_check"]["bad"], "notation_pairs": c2["notation_pairs_distinct"]},
    [], L + "out/census2.json (scripts/census2.py)")

add("RND-14", "good",
    "Faithfulness by hand: 40 stmt renders drawn uniformly (seed 20261003) and compared with the source declaration and the scope lines above it. 39/40 state the same proposition, including every section `variable` the theorem uses, instance arguments, and binder kinds as declared (`variable {R}` → implicit, `variable (R) (M)` → explicit); v5c's `arguments missing` class does not occur. 1/40 (BooleanSubalgebra.coe_top) states a different proposition (RND-03). By level, L0 reads like the source; L1 adds named arguments; L2+ lose infix notation; L6 is unreadable.",
    "judged", {"same_proposition": "39/40", "different_proposition": "1/40 (c=49663)"},
    ["[0] AddMonoidHom.mulRight₃_apply L0: `((AddMonoidHom.mulRight₃ x₁) x₂) x₃ = x₁ * (x₂ * x₃)` with `[NonUnitalNonAssocSemiring x₀]` from the section",
     "[11] LinearMap.toSpanSingleton_apply_one: `variable (R) (M)` → `(x₀ : Type u_1) (x₁ : Type u_4)`",
     "[19] SSet.Truncated.HomotopyCategory.lift_obj_mk L0: faithful but `V _⦋0⦌₂` expands to 120 chars with `SSet.OneTruncation₂._proof_1`"],
    L + "out/faithful_packets.md (scripts/source_join.py)")

add("RND-15", "good",
    "No `⋯`, `✝` or `sorry` in any accepted render; every local is canonical (xᵢ/hᵢ, 85.4% of local spans) or a machine `_scmdb` name (14.6%), none other — independently of validate. Coercion chains are rare: 614 accepted renders have a run of ≥2 coercion arrows (↑↑x), 17 of ≥3.",
    "measured", {"locals": cen["locals"], "coercion_chain_ge2": sm["coercion_chain_ge2"], "coercion_chain_ge3": sm["coercion_chain_ge3"]},
    [], L + "out/census.json, out/summary.json")

add("RND-16", "good",
    "Article 12: `Database.closure(seed, k=2)` on 20 seeded rows is sane and Lean-free: depth 1 is the row's constant (20/20), depth 2 equals the row's stored statement-side references exactly (20/20, two artifacts from different code), and an independent recomputation from a streamed projection agrees (20/20). Cost: the first call loads the whole constants table (32 s, peak RSS 4.7 GB — above COMMON's default 4 GB cap, within this lane's 8 GB); each query then takes ~0.02 ms. The statement text shows 25-100% of the depth-2 set (the rest is hidden, RND-09).",
    "measured", {"results": [{k: r[k] for k in ("row", "name", "n_depth2", "depth2_equals_statement_refs", "independent_equal", "depth2_shown_in_text")} for r in cl["results"]],
                 "first_call_s": cl["first_query_including_load_s"], "peak_rss_mb": cl["peak_rss_mb"]},
    [], L + "out/closure_check.json (scripts/closure_check.py)")

add("RND-17", "good",
    "`defeq_inst` is, in the sampled cases, a printer-invisible difference: 50/50 seeded defeq_inst renders (25 stmt, 25 sig) state for a reader the same proposition as the source (instance path, coercion via ConcreteCategory.hom, a matcher from another declaration). 3.66% of statements and 3.60% of ok rows' row checks are defeq_inst. The exception class is RND-03.",
    "judged", {"benign": "50/50", "stmt_defeq_inst": 6841, "row_check_defeq_inst": 6666}, [], L + "out/defeq_review.md (scripts/defeq_review.py)")

json.dump(F, open(Path(L) / "findings.json", "w"), ensure_ascii=False, indent=1)
print(len(F), "findings")
