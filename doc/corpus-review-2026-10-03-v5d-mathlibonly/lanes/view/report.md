# Lane `view`: is the database trainable? The dev view and the gold oracle

2026-10-03, host node1. The lane is read-only. Lane directory: `/data/scmd/scratch/v5d/ml-review/lanes/view/` (scripts in `scripts/`, outputs in `out/`, shard copy in `shard/`).

**What was reviewed**

- **Database:** `258bae4d0f4e1d05…` (`release/`).
- **Dev view:** `f73df992…` (`view/`): ms16k, Lt 128, Ly 384, Lp 80, K ≤ 64, `depth2 = anonymous`, split spec `config/views/splits/v5d.toml`.
- **View code:** LeanDLLM `/home/maxbrain/LeanDLLM-v5d-view` at `9616663`, plus the lead's option-null patch. The patch is present in that working tree.
- **Oracle:** scmd-bench `3fe533f` `scmdb rowcheck`. node1's checkout is at the same commit.
- **The view's code on node1 equals the build's code.** The manifest's `view_id` recomputes from it exactly (`out/viewid.json`).

**Evidence labels.** MEASURED means a script counted it. JUDGED means I read rows or code and decided. All numbers come from the scripts named.

## Verdict

**The database is trainable through views:**
- Accounting is exact.
- The emitted examples are reproducible byte for byte.
- On 1,091 rows the decoded gold reproduces the database's own row check exactly.

**What blocks a training view are view-side defects and two gate rules:**
- **The decoder** writes invalid text for 102 rows (VIEW-01).
- **The classifier** spells 433 real constants as text in 215 rows, and all three checks share it (VIEW-19).
- **The surface probes** read RED for reasons of design, not tokenizer (VIEW-18).
- **The `novel_premises` rank rule** cannot pass under its own rarity draw (VIEW-03).

**What the database owes:**
- render-span completeness (VIEW-06);
- renders for text-only constants and internal auxiliaries, and an `inferInstance` signature (VIEW-08);
- a few uncanonical locals (VIEW-09).

Nothing is a blocker for the database itself.

## Properties of the database vs properties of this dev view

| number | whose property |
|---|---|
| text statuses: `not_written` 67,276, `refused` 1,463, `elab_failed` 61 | **database** (text-row status; `elab_failed` is one module that timed out) |
| render-span gaps: 463 of the `spelled_outside_reference` rows | **database** (render and occurrence records), found by the view's lexical NC-11 check |
| NC-11 false positives: 132 rows | **view code** (`compliance.py` lexical check) |
| `gold_unrenderable` 3,385 (3,495 in any order) | **database** render coverage × the view's gold rule; tokenizer-free |
| duplicates 85 | database content (genuine Mathlib twins) × the view's dedup policy |
| `gold_over_k_max` 364 | **view geometry** (K ≤ 64); tokenizer-free |
| `target_over_lt` 22,159 and `proof_over_ly` 777 | **dev view**: ms16k lengths × Lt 128 / Ly 384 |
| `reference_token_violations` 1,334,348 and `tokenizer.fit_violation` | **dev view**: ms16k has no `⟨c⟩` and no `fit_text`. 12 of the violations are view-code effects (VIEW-13) |
| slot truncation (28.9% of constants) and collapsed slots (26.6% of rows) | database signatures × **dev view** tokenizer and Lp |
| decoder failures (102 rows) and classifier misfires (215 view rows) | **view code**, tokenizer-independent: every view of this database has them |
| surface-probe separation 0.74–0.77 | **view design** (text depth-1 gold vs a uniform per-constant universe) × database; it moves by about 0.1 token with `⟨c⟩` |
| `novel_premises_lexicographic_p` 0.0004 | the split rule × Mathlib's citation structure |
| oracle 1.0 | database + view code, on a sample conditioned on the dev view's refusals |

## [S43d] view rows as this dev view reads them

| row | bound | dev view | reads | whose |
|---|---|---|---|---|
| accounting_identity | holds | 254,161 = 157,996 + 96,165 | green | |
| depth1_in_base_frac | 1.0 | 1.0 | green, but blind to VIEW-19 | |
| gold_render_oracle_frac | 1.0 | 240/240 (dev 851/851) | green, but see VIEW-11 | |
| reference_token_violations_max | 0 | 1,334,348 | **RED** | dev tokenizer |
| pointer_without_reference_max | 0 | 0 | green | |
| view_comment_rows_max | 0 | 0 | green | |
| tokenizer_fit_certified | true | false | **RED** | dev tokenizer, as expected |
| unk_rows_max | 0 | 0 | green | |
| unassemblable_rows_max | 0 | 0 | green | |
| train_exact_alpha_dups_max | 0 | 0 | green | |
| cross_split_exact_twins_max | 0 | 0 | green | |
| frozen_eval_population_leak_max | 0 | 0 | green | |
| gold_slot_universe_equal_frac | 1.0 | 1.0 | green | |
| surface_probe_auc_max | 0.55 | 0.736 (random sample 0.766) | **RED** | view design, not tokenizer |
| novel_premises_lexicographic_p_min | 0.01 | 0.000399 | **RED** | rule vs rarity draw |

On the `surface_probe_auc_max` row, the audit did not measure it; the value is mine.

## Findings, by severity

### Blocker
None.

### Major

**VIEW-01 · The decoder breaks field notation after postfix notation (MEASURED counts; JUDGED that Lean rejects).**
- **What goes wrong.** `decode.is_field_position` (`decode.py:49-60`) treats a dot as a field position only after an identifier character or one of `_CLOSERS = ")]}⟩»›·"` (`decode.py:34`).
- After a postfix token, the decoder writes the pointer as `_root_.<full name>`. Examples:
  - `x₁⁻¹.val` becomes `x₁⁻¹._root_.Units.val` (row 16942);
  - `x₂ᶜ.Finite` becomes `x₂ᶜ._root_.Set.Finite` (row 57763);
  - `∞.toReal` becomes `∞._root_.ENNReal.toReal` (row 74119);
  - `⌊…⌋.natAbs` becomes `⌋._root_.Int.natAbs` (row 326).
- **Size.** 127 pointers in 102 view rows. The character before the dot is `¹` 37, `ᶜ` 31, `⟯` 19, `ᵀ` 13, `ᗮ` 10, `✶` 4, `⦌` 3, `⌋` 2, `⁆` 2, and `† ⁿ ∞ ‖ ⁰ ₊` 1 each.
- The audit counts it as `decode_kind_agreement.disagree = 147`. That figure also includes 20 benign `term`-after-`).` cases. No [S43d] row gates it, and none of the 102 rows was in either oracle sample (`out/oracle.json`).
- **Why Lean very likely rejects these rows (JUDGED).** The pilot's `|>._root_.Iff.mpr` failed in Lean (`decode.py:55-56`). One `rowcheck` call on these rows would confirm it.
- This is view code and tokenizer-independent. It also affects every model output decoded at such a position.
- **Evidence:** `scripts/s01_replay.py` (audit's check, rerun per row), `s03_oracle.py`.

**VIEW-19 · The config-option rule spells real constants as text (MEASURED; JUDGED that erasures denote).**
- **The rule.** `_is_config_option` (`source.py:169-176`) calls `-name`, `+name` and `(name :=` an `option` when `name` is the constant's last component. The rule was written for `simp +contextual` and `(config := …)`.
- **Size.** It fires on 1,323 proof occurrences. 890 of them (25 constants) are genuine `*Config.*` fields. 433 occurrences, over 235 constants, are real constants.
- **The 433 by form:** 277 simp-lemma erasures (`simp [-cons_eq_insert, add_assoc]`, row 58471), 153 minus forms (`x₂.comp (-X)` for `Polynomial.X`, row 168101; `Complex.I` 36 times), and 3 named-argument forms.
- **Effect.** They sit in 320 ok rows, 215 of them emitted.
- Each such constant is written as text, so it is neither a pointer nor in BASE.
- **Why nothing catches it.** The audit's `depth1_in_base` and the oracle's condition 3 use the same classifier. NC-11 replaces every reference span with a sentinel (`compliance.py:427-439`), so it never reads them.
- **Evidence:** `s05_classifier.py`, `s05b_leaks.py`, `s05c_option_misfires.py`, and `out/option_misfires.json`.

**VIEW-18 · Surface probes: gold is distinguishable from distractors (MEASURED). The audit never ran them.**
- `cmd_build` never calls `probes.py`, and the shard has no `surface_probes.json`. I ran the pre-registered procedure: training-path assembly, endpoint epoch 99, seed 0, the first 20,000 rows, and the default K draw. My loop equals `probes.surface_probes` exactly on the first 300 rows.

| probe (separation = max(AUC, 1−AUC)) | first 20,000 | random 20,000 | strided 20,000 | gold vs distractor mean |
|---|---|---|---|---|
| slot_len (pre-registered) | **0.736** | **0.766** | **0.768** | 37.1 vs 56.0 tokens |
| bank_regex (pre-registered) | **0.596** | **0.570** | **0.573** | 32.7% vs 51.8% match |
| rest_begins_colon (pre-registered) | 0.503 | 0.500 | 0.500 | |
| n_reference_tokens (pre-registered) | 0.5 | 0.5 | 0.5 | vacuous: ms16k has no `⟨c⟩` |
| role is premise (mine) | 0.737 | 0.730 | 0.732 | 24.9% vs 72.4% |
| names in slot (mine) | 0.761 | | | 3.7 vs 8.2 |
| slot cut at Lp (mine) | 0.620 | | | 12.5% vs 36.6% |
| log popularity (mine) | **0.906** | | | |

- **Mechanism.** Gold is the occurrence-weighted text depth-1 set, mostly popular concepts: definition 28%, class 24%, projection 14%. Distractors are drawn per constant from the universe, so they are mostly long premises.
- **Not the tokenizer.** `⟨c⟩` changes slot length by about 0.1 token (VIEW-04), and role and popularity do not depend on the tokenizer.
- It contradicts before-after BA-11. BA-11 compared gold occurrences with distinct constants, not with the training draw.
- **Evidence:** `s06_probes.py`, `s06b_probes_resample.py`.

**VIEW-03 · `novel_premises_lexicographic_p` = 0.000399 reads RED, but the draw is not a slice (MEASURED).**
- **The draw.** All 8,341 held premises are cited exactly once. They are the seeded-hash subset of the 49,841 singleton premises (`splits.py:92`).
- **The rank test, decomposed:**
  - within the singleton class: AUC 0.5024, p = 0.49;
  - the singleton class against multiply-cited premises: AUC 0.4748, p = 8e-44. Rarely cited names sit slightly earlier in the alphabet.
- **Seeded simulations (2,000 draws each):**
  - a uniform draw over all candidates fails p ≥ 0.01 1.05% of the time;
  - **a uniform draw from the singleton class fails 95.6% of the time**, with median p 2.4e-5.
- So the rule effectively cannot pass under the rarity draw it was written to check.
- **Effect sizes:**
  - |AUC − 0.5| = 0.012 (a contiguous slice reads 0.5);
  - KS D = 0.023;
  - namespace Cramér's V = 0.058;
  - runs z = −2.9;
  - the longest contiguous held run is 4 names;
  - held share by alphabet decile: 11.7, 9.9, 9.2, 10.3, 10.1, 10.0, 10.1, 9.7, 10.3, 8.8%.
- An effect-size criterion such as |AUC − 0.5| ≤ 0.05 would read green.
- **Changing the pre-registered bound is the maintainer's decision, and it would be post-measurement.**
- **Evidence:** `s04_splits.py`.

**VIEW-02 · The first full-Mathlib build crashed on `const: null` option occurrences. The patch is the fix (MEASURED).**
- **The crash.** `ScmdbTextLayer._proof` called `self.name(o["const"])` with `None` (`source.py:343`). FORMAT allows `const: null` for an option no constant declares (`set_option backward.isDefEq.respectTransparency false in`).
- **Size.** Only 5 such records lie inside ok-row proofs, all `prov: option` (s05 census), and they were enough.
- **Reach.** The same layer feeds the build, `splits.split_rows`, `audit_view` and `tools/corpus/compliance_bundle.py:191-198`, so all four were blocked.
- **The patch** (skip `o.get("const") is None`) is exact on this database. It is broader than needed, since it would also skip a null-const record of any other provenance; there are none here.
- **Provenance.** The shipped `view_id f73df992…` recomputes from the patched tree. Commit `9616663` alone gives `24c2a2e3…` (`s09_viewid.py`). The id did its job, but the view is reproducible from no commit until the patch lands.
- `_written_out` still tests `"const" in o` (`source.py:320-324`). It is harmless here: `written_out_notation` = 0.

**VIEW-06 · Database render-span gaps: statements print constants that have no span (MEASURED counts; JUDGED mechanism).**
- **(a) Repeated subterms.** When a subterm repeats an identical earlier one (a second arrow domain, or an ascription type), only the first copy carries a span.
  - Example: `{x₁ : Set x₀ → Set x₀ → Prop}`, where the second `Set` at char 55 has no node or head span (render `c=558086`, row 216716).
  - Size: 195 hits in 150 rows. In 150 of the 195 the same constant appears within the 40 characters kept before the hit, and every hit I read repeats an earlier subterm.
- **(b) Manifold notation.** Mathlib's manifold elaborator notation in its `name%` form (`mfderiv%`, `HasMFDerivAt%`, `TangentSpace%`) leaves 186 hits.
  - This is GAP-M2-037's family. `compliance.unrecorded_shape` recognises only the `name[` form (`compliance.py:507`), which accounts for 319 more hits, including `Continuous[…]` and `IsOpen[…]`.
  - Together the notation forms are in 305 rows.
- **No completeness check.** VALIDATE has no span-completeness check; `render_heads_resolve` checks only the spans that exist.
- **Effect here.** The view refuses these rows, so no name leaks into it. A view without NC-11 would leak these names.
- **Evidence:** `s08_spelled.py`, `s08b_spelled_refined.py`.

**VIEW-08 · gold_unrenderable: 3,385 first-match, 3,495 in any order (1.9% of ok rows) (MEASURED).**
- **Size.** 4,343 occurrences over 1,454 constants.

| cause | rows | occurrences |
|---|---|---|
| `inferInstance`: signature refused at every rung (`sig:elab_error`) | 1,418 | 1,418 |
| internal auxiliaries `…._proof_N` printed in statements, no render | 1,341 | 1,777 |
| text-only constants (simprocs `reduceIte`, `Nat.reduceAdd`; unused simp lemmas `ite_true`), no render because the database renders kernel references only | 628 | 925 |
| other refused renders (`stmt:mismatch` 79, `sig:inaccessible` 47, too_long 45, elab_error 20) | 203 | 223 |

- **Reconciliation with before-after BA-09, exact:**
  - on the 178,070 matched OK rows the order-independent count is **3,313 rows and 4,140 occurrences**, their figures to the unit;
  - adding 182 unmatched rows gives 3,495;
  - 110 of those are refused earlier in first-match order (spelled 17, gold_over_k_max 93), which leaves the build's **3,385**.
- **Evidence:** `s02_analyze.py`, `out/analysis.json`.

**VIEW-04 · This dev view spells every in-slot reference as text (MEASURED).**
- **Cause.** ms16k has no `⟨c⟩` token, so `build.py:180-188` writes every denoting reference inside a signature as text.
- **The violation count** is 1,334,348 = 1,334,336 anonymous-as-text + 0 pointers without a span + 12 references without a pointer (VIEW-13). This confirms fact (a).
- **Spread among the 131,068 drawable constants:**
  - 97.5% of signatures name at least one other constant (888,745 names in all);
  - names are 42.5% of slot characters (per distinct constant);
  - 70% of gold slot occurrences carry a name.
- This is an Article 1 property of the dev tokenizer, not of the database.
- **Simulating one `⟨c⟩` token per span:**
  - slots do **not** shorten (mean −0.11 tokens, because a cut stops BPE merges);
  - truncation changes from 28.9% to 27.9% of distinct constants;
  - within-row collapse rises from 26.6% to 28.9% of rows (mean 0.613 to 0.707).

**VIEW-05 · The dev geometry is the largest view-side loss (MEASURED).**
- **Refusals by constraint:**
  - Lt 128 refuses 22,159 rows first-match (23,688 in any order, 12.8% of ok rows);
  - Ly 384 refuses 777 (1,745);
  - K ≤ 64 refuses 364 (376).
- **Lt overflow tracks the statement's render rung.**
  - Share of statements over Lt by rung: L0 8.5%, L1 23%, L2 43%, L3 41%, L4 70%, L5 72%, L6 92%.
  - Most refusals are still L0: 13,092 of 23,688.
  - Statement length p99 is 470 tokens, p99.9 6,738, max 53,601.
- **Slots.** Slots are cut at Lp − NAME_LP = 72 tokens for 28.9% of distinct gold constants (7.7% of gold slot occurrences). No check reads slots.
- **Frozen names.** Lt alone loses 113 of the 800 frozen evaluation names.

**VIEW-11 · What the oracle's 1.0 does not establish (JUDGED from code; sampling bound MEASURED).**
1. **Slot texts are never elaborated or compared.** The cut at 72 tokens and the names written as text are invisible to it.
2. **Common-mode classifier.** Condition 3 uses the builder's own classifier, so a misclassified denoting occurrence passes both. VIEW-19 measures 433 such occurrences in 215 rows.
3. **Sampling.** The samples missed VIEW-01's 102 rows. With 0 failures in 1,091 rows the rule-of-three 95% bound is 0.27% failing, up to about 430 view rows.
4. **Selection.** It is conditional on the view's refusals.
5. **Warnings are not errors** (`RowCheck.lean:147-152`), so a decoded `sorry` would pass. This is not live here: SORRY exclusions are 0, and the decoded proof is the stored proof.
6. **No raw records are kept.** The output keeps verdicts only (no `src`, `refs` or per-pointer results), so a pass cannot be re-judged offline.

**Can a decode bug cancel itself out?** Mostly no:
- Condition 2 needs Lean's own occurrence at the token's exact start, naming the gold constant. A misplaced or misnamed pointer therefore fails rather than passes.
- The one residual is a database span naming the wrong constant: the decoded `_root_.Wrong` would still resolve to `Wrong` and could still elaborate. Only the database's `.ilean` agreement guards that.

**Cost.** The oracle is cheap: 229 modules in 38 s and 719 in 123 s at 12 jobs. It could run on the whole view rather than a sample.

### Minor

**VIEW-07 · NC-11 wrongly refuses 132 rows, 22% of spelled_outside_reference (MEASURED counts + JUDGED rules; every residual hit read).**
- **Classes, by rows** (overlapping; together 132 rows):
  - universe levels resolved to same-named namespace constants (`Type w` → `CategoryTheory.Presheaf.w`, `.{max w v₂}`): 100 rows;
  - uncanonical locals and missing tactic words (`split_ifs with h`, `introv`, `iterate`, `next`): 14 rows;
  - case tags (`case nil.cons | …`, `| @cons … =>`): 11 rows;
  - `open scoped Fin.CommRing in`: 4 rows;
  - the keyword `Type` resolved to `PSet.Type`: 3 rows.
- **Cause.** These are view-code false positives (`compliance.py:328-333`, `:350-373`).

**VIEW-09 · Uncanonical locals in stored proofs (census MEASURED as a lower bound; causes JUDGED).**
- **Examples:** names `introv` takes from an unfolded definition's binders (`f₁ f₂`, row 14364), `split_ifs with h` (row 18368), `wlog lt` (row 75895), `hmlen` (row 223455), `hb0` (row 224079). The text `h` appears 643 times as a local occurrence.
- This is an Article 4 gap. VALIDATE's `locals_are_canonical` cannot see it, because it checks renamed locals only.
- **Lower bound only.** fvar spans also cover `_`, patterns and tactic words.

**VIEW-13 · The 12 references written as text in 9 rows are benign (MEASURED).**
- **Field cases.** One written name is recorded as **two** constants at the same span, because the tactic ran in several goals. Example: `rcases … with h₁ | h₁ <;> rw [h₁.gammaFactor_def]` records 169138 and 169195.
- **Leading-dot case.** One `.all` is double-recorded, as `leading_dot` and as `term`.
- **Effect.** One constant gets the pointer and the other becomes an unpointed BASE slot. Decoding is unaffected, since Lean re-resolves the field per goal.

**VIEW-15 · A held-out premise can still appear as a distractor in training (JUDGED).** The view training path builds pools from the whole universe with no split filter (`scmd/train/run.py:1225`). That is consistent with LeanDojo's `novel_premises`, but evaluation should say so.

**VIEW-16 · Duplicates (MEASURED).**
- The view refuses 85 text-twins, which are genuine Mathlib aliases. Examples: `BialgEquiv.coe_toBialgHom` = `BialgEquiv.coe_coe`; `Subgroup.smul_def` = `MulAction.subgroup_smul_def`.
- 124 statement-key duplicates remain (report-only).

### Good

**VIEW-12 · Accounting and reproducibility (MEASURED).**
- **The replay is independent of the reader's whole-table helpers.** It inherits `ScmdbTextLayer.rows()`, `_proof` and `_written_out`, and calls `ViewBuilder.example()` unchanged, with names, constants and renders served from streamed projections.
- **It reproduces the build:**
  - every first-match count and every `ViewStats` field (`written`, `n_slot_truncated` 53,486, `n_tactic_spans`, `n_anon_refs`, `spelled_shapes`, …);
  - the emission order;
  - the arrays of all 157,996 examples (target, proof, premises, gold, spans).
- **Statuses.** The status refusals equal the release's own text-row counts.
- **Zero counts:** `written_out_notation` = 0 (so the 6810eb9 row_refs repair holds at full scale), and `unk`, `encode_error`, `view_comment_rows` and `pointer_without_reference` are 0.
- `gold_slot_universe_equal_frac` = 1.0.

**VIEW-10 · Oracle (MEASURED).**
- 1,091 of 1,091 rows pass. Two rows are in both samples.
- Lean's status equals the database row check on all 1,091:

| status | pinned | dev |
|---|---|---|
| alpha | 191 | 700 |
| alpha_univ | 29 | 84 |
| alpha_norm | 10 | 27 |
| defeq_inst | 7 | 30 |
| exact | 3 | 10 |

- 11,328 pointers resolved. The pass rate is 1.0 in all 30 areas.

**VIEW-14 · Splits (MEASURED).** The draws re-derive exactly and the guarantees hold (item 5).

**VIEW-17 · No self-references (MEASURED).** No ok-row proof denotes its own target. Lean records a recursive call as a local.

**VIEW-20 · The classifier's other non-denoting rules hold (MEASURED).**
- Every `@foo` (185) and `foo.{u}` (171) span wraps a pointer to the same constant.
- The 611 non-original occurrences that spell their constant are tactic macros (`rfl` → `Iff.rfl` 557, `funext` 39).
- Labels and `where` helpers are syntax by design: structure fields 8,741, case alternatives 5,927, `where` helpers 826.

## Item 1. Accounting

254,161 rows are read; 157,996 are emitted and 96,165 refused. Refusals are listed in first-match order (`build.py:210-266`); "any order" evaluates every condition on every ok row (`s02_analyze.py`).

| reason | first-match | any order | whose |
|---|---|---|---|
| status:not_written | 67,276 | — | database: attribute twins, aliases, and Prop `instance` rows (BA-02) |
| status:refused | 1,463 | — | database row check: elab_error 960, uses_local_notation 232, no_render 150, aux_proof_not_standalone 107, no_split 10, mismatch 4 |
| status:elab_failed | 61 | — | database: one module, `CategoryTheory.Bicategory.Product`, timed out |
| spelled_outside_reference | 595 | 595 | database span gaps (463 rows) or NC-11 false positives (132) |
| duplicate | 85 | 85 | the view's dedup choice on database twins |
| gold_over_k_max | 364 | 376 | view geometry |
| gold_unrenderable | 3,385 | 3,495 | database render coverage × the view's gold rule |
| target_over_lt | 22,159 | 23,688 | dev geometry |
| proof_over_ly | 777 | 1,745 | dev geometry |
| written_out_notation, filtered_module, unk, encode_error | 0 | 0 | — |

**Masking between conditions.**
- **Totals.** Of the ok rows, 4,073 have a database condition and 24,691 a geometry condition. 1,473 have both, 2,600 a database condition only, and 23,218 geometry only.
- **Hidden database defects.** Only 93 database-defect rows are hidden behind an earlier geometry refusal (K checked before gold_unrenderable).
- **Geometry behind database refusals.** 298 of the 595 spelled rows would also fail Lt.

**Ten seeded examples per reason** (seed 20261003, `out/examples.json`):
- **not_written:** AddSubsemigroup.map_strictMono_of_injective, CategoryTheory.Adjunction.unit_app_unit_comp_map_η_assoc, CategoryTheory.Hom.smul_def, CategoryTheory.Presieve.regular.single_epi, CategoryTheory.ReflPrefunctor.id_map, CategoryTheory.StructuredArrow.mapNatIso_inverse_obj_hom, Eq.le, IsSquare.exists_mul_self, SimpleGraph.deleteUniversalVerts_adj, zmultiples_abs.
- **refused:**
  - Affine.Simplex.acuteAngled_reindex_iff (elab_error; the raw form was `exact`);
  - AlgebraicGeometry.Flat.isIso_of_surjective_of_mono (elab_error);
  - …SpectralObject…homologyIso_eq_left_homologyIso (aux_proof_not_standalone);
  - CategoryTheory.associator_inv_apply_1_2 (elab_error);
  - Coalgebra.TensorProduct.lid_toLinearEquiv (mismatch);
  - HomologicalComplex.preservesColimitsOfShape_of_eval (elab_error);
  - SSet.stdSimplex.not_hasDimensionLT (no_render);
  - FermatLastTheoremForThreeGen.a_cube_b_cube_congr_one_or_neg_one, lp.inner_single_left, norm_torusIntegral_le_of_norm_le_const (uses_local_notation).
- **elab_failed:** rows 24515, 24516, 24520, 24526, 24527, 24532, 24540, 24759, 24765, 24774, all in `CategoryTheory.Bicategory.Product`.
- **spelled:**
  - 46033 (`Type w`, false positive);
  - 63089 (`mfderiv%`, database gap);
  - 108111 (`IsOpen[…]`);
  - 171558, 216697 and 209510 (repeated subterm);
  - 178373 and 209075 (aesop rules);
  - 228857 and 228951 (`Continuous[…]`).
- **duplicate:** 18435→18429, 18854→18853, 63965→63957, 76599→76597, 126465→126464, 146173→146172, 158859→158841, 204195→146439, 208287→208180, 218887→218619. Names are in VIEW-16.
- **gold_over_k_max:** Algebra.Generators.Cotangent.exact (73 gold constants), …Proj.mk_mem_toSpec_base_apply (74, L6), BoxIntegral.integrable_of_bounded_and_ae_continuousWithinAt (115), CFC.posPart_negPart_unique (74), …exists_decomposition_of_monotoneOn_hasDerivWithinAt (66), …exists_ne_zero_mem_ringOfIntegers_of_norm_le (98), Turing.ToPartrec.Code.exists_code (81), ZLattice.exists_finsetSum_norm_rpow_le_tsum (84), groupHomology.H1CoresCoinf_exact (94), isQuotientCoveringMap_npow (71).
- **gold_unrenderable:** the causes are in VIEW-08. The ten are:
  - AlgebraicGeometry.Proj.map_id (`_proof_1` in its statement);
  - …homMk₅_app_four (`_proof_449` and following);
  - CategoryTheory.NormalEpiCategory.hasColimit_parallelPair (text-only `…NormalEpiCategory.Q`);
  - four rows naming `inferInstance` (44147, 53110, 132377, 156786);
  - List.getLast_concat';
  - Real.cauchy_mul (`Real.mul_def`, inaccessible);
  - SSet.Truncated.liftOfStrictSegal.hσ'₀.
- **target_over_lt:** Antitone.tendstoLocallyUniformly_of_forall_tendsto (135 tokens), Finsupp.prod_option_index (152), LinearMap.coe_comp (170), …submartingale_of_condExp_sub_nonneg_nat (277, L3), Profinite.NobelingProof.Products.evalFacProps (336, L4), Quotient.map₂'_mk'' (134), RatFunc.eq_C_of_minpolyX_coeff_eq_zero (146), SSet.Truncated.tensor_map_apply_snd (248), Set.image2_iInter₂_subset_left (135), WeierstrassCurve.Jacobian.addX_of_Z_ne_zero (165).
- **proof_over_ly:** Algebra.Presentation.span_range_relation_eq_ker_baseChange (430 tokens), Algebra.TensorProduct.not_isField_of_transcendental (566), Finset.all_card_le_biUnion_card_iff_exists_injective (519), IsDiscreteValuationRing.exists_lift_of_le_one (456), MeasureTheory.Measure.inf_apply (849), MeasureTheory.ProbabilityMeasure.continuous_pi (567), Real.lt_tan (405), TopologicalSpace.vietoris.isCompact_aux (880), exists_norm_eq_iInf_of_complete_convex (1,525), spectrum_star_mul_self_nonneg (471).

## Item 2. The audit's rows

| row | value | reading |
|---|---|---|
| depth1_in_base_frac | 1.0 | Re-derived without `gold_of`, but through the same source layer and classifier, so blind to VIEW-19. |
| pointer_without_reference | 0 | Every pointer has a span. |
| reference_without_pointer | 12 in 9 rows (field_notation 11, leading_dot 1) | One written name recorded as two constants (VIEW-13). |
| reference_token_violations | 1,334,348 | 1,334,336 from the dev tokenizer, plus 12 (VIEW-04, VIEW-13). |
| decode_kind_agreement | 1,589,749 agree / 147 disagree | 127 break decoding (VIEW-01); 20 are benign. |
| view_comment_rows | 0 | |
| unk_rows | 0 | ms16k covers the character set. |
| unassemblable_rows | 0 | The 364 rows over K were refused at build time. |
| gold_slot_universe_equal_frac | 1.0 | |
| train_exact_alpha_dups | 0 | Holds by construction: 85 rows refused. |
| train_structural_dups | 124 | Report-only. The α-closure keeps each class on one side. |
| collapsed_concepts_per_row | mean 0.613, 42,060 rows (26.6%) | Reproduced exactly. With `⟨c⟩`: 0.707, 45,674 rows (28.9%). Without truncation: 0.590 (26.1%). |
| role_composition | 1,305,017 gold slots | premise 35.2%, definition 27.8%, class 21.8%, projection 7.7%, inductive 6.9%, other 0.6%. |
| tokenizer fit_violation | ms16k card has no fit_text | Dev tokenizer, as expected. |

## Item 3. The oracle

**Populations.**
- **Pinned:** 1,000 pins. The 700 `absent_from_database` are exactly the FLT pins (roles 1–4: P2M 450, Theorems 125, Definitions 125). No Mathlib pin is absent and no FLT pin is present.
- **The 300 Mathlib pins:**
  - 240 checked;
  - 21 `not_written`, all of them Prop `instance` declarations (fixture keyword `instance`);
  - 2 refused by the database: `Algebra.Smooth.DescentAux.coeffs_q_subset` and `Ordinal.IsFundamentalSequence.trans`;
  - 37 `not_in_view`: Lt 29, gold_unrenderable 6, Ly 2.
- **Dev sample:**
  - 999 pins. The `Util` area has one ok row against a floor-2 quota, hence 999, not 1,000.
  - 851 checked.
  - 148 `not_in_view`: Lt 113, gold_unrenderable 23, Ly 6, spelled 5 (manifold rows and `ZFSet.Definable₂.out_equiv`), K 1.
  - This matches the view's refusal mix over ok rows (Lt 81% of refusals).
- **Failures:** none, so there is nothing to classify.

**Pass rate by area.** 1.0 in all 30 areas: Algebra 168, Analysis 140, Data 128, Topology 97, Order 74, RingTheory 71, CategoryTheory 63, MeasureTheory 60, …

**What a pass means, checked in code.** All three conditions are evaluated.
- **Inputs.** Requests come from the shard's token streams through `decode_stream` (`oracle.py:136-141`), so Lean reads the **decoded** text, not the database text.
- **What Lean elaborates** (`RowCheck.lean:117-184`):
  - the text is `{universes}{mods}theorem {written} {escaped stmt}{sep}{proof}`;
  - `written` is the module's own declId;
  - the environment is the state just before the declaration, plus its own auxiliary proofs;
  - the scope is the declaration's namespace, opens and options, with no `variable`s.
- **The verdict** (`oracle.py:230`): `ok = accepted ∧ no unresolved pointer ∧ no unpointed denoting occurrence`.
- **Missing output fails.** A missing `src` or result counts as a failure (`oracle.py:178-181`, `:269`).
- **Condition 2 is exercised.** It ran on 11,328 pointers, and only 1 checked row has none.
- **Options are read safely.** Option `R` records carry the option's name (`Elab.lean:492`), so `judge` does not hit VIEW-02's crash.
- The limits of a 1.0 are in VIEW-11.

## Item 4. Surface probes

The audit did not run them; my run is VIEW-18. Two pre-registered probes exceed 0.55 on every sample. The procedure reads the first 20,000 rows, which in a name-ordered view are an alphabetical slice (`ADEInequality…` to `CategoryTheory.unmop_comp`, 44% CategoryTheory). On a random or strided sample the separation is the same or higher.

| probe | what it measures | property of |
|---|---|---|
| slot_len | slot length, gold vs distractor | the view design (tokenizer changes it little) |
| bank_regex | slot form | the view design (tokenizer changes it little) |
| n_reference_tokens | count of `⟨c⟩` tokens | dev tokenizer: vacuous here |

## Item 5. Splits

**Family hold-out.**
- 343 of 6,844 families are held out, re-derived identical to `splits.json`.
- All 8,121 rows of held families are test-side.
- Mean held family size 23.7 rows (all families 23.1). The test share by area runs from 3.2% (RingTheory) to 7.4% (MeasureTheory).

**Rarity draw.**
- 8,341 held premises, re-derived identical to `splits.json`.
- The draw marks exactly the target of 7,900 rows.
- **No held-out premise is gold in any train-side row.**

**Test fractions.**

| split | test rows | of 157,996 | composition |
|---|---|---|---|
| file | 8,703 | 5.51% | 8,088 draw + 611 frozen + 4 α-closure |
| novel_premises | 8,479 | 5.37% | 7,859 draw + 611 frozen + 9 α-closure |

- 141,795 rows are train-side in both splits, and 981 are test-side in both.
- The audit reads `cross_split_exact_twins` = 0 and `frozen_eval_population_leak` = 0.

**Frozen populations.**
- 800 names (heldout600 + pinned200, no overlap).
- 611 match view rows. All 611 are Mathlib, each name matches one row, and all are test-side in both splits.
- **The 189 non-rows:** Lt 113, not_written 40, gold_unrenderable 22, refused 8, spelled 3, Ly 1, and 2 names absent at this pin (`CategoryTheory.CardinalFilteredPoset.instHasCardinalFilteredColimits`, `WithBot.toDual_symm_apply`).

**Rank test.** See VIEW-03. A change to the pre-registered bound is the maintainer's decision, and post-measurement.

## Method and instruments

- **Replay** (`s01_replay.py`): the build's own `ViewBuilder.example()` over a light layer that subclasses `ScmdbTextLayer`. It ran in 1:05:48 at 1.52 GB peak, under `MemoryMax=8G`.
- **Validation** (`s02_analyze.py`): against the build's stats and the shard's bytes.
- **Analyses:**
  - accounting and slots: `s02_analyze.py`;
  - oracle: `s03_oracle.py`;
  - splits: `s04_splits.py`;
  - classifier census and leak follow-ups: `s05_classifier.py`, `s05b_leaks.py`, `s05c_option_misfires.py` (streamed by module);
  - surface probes: `s06_probes.py`, `s06b_probes_resample.py`;
  - frozen populations: `s07_frozen.py`;
  - spelled-hit classes: `s08_spelled.py`, `s08b_spelled_refined.py`;
  - view_id: `s09_viewid.py`;
  - findings: `s99_findings.py`, which reads its numbers from the `out/` files.
- **Shard copy.** The shard was rsynced read-only from the remote and verified against every manifest sha256.
- **Constraints kept.** One capped process at a time; no Lean, no git, no whole-table reader helpers. Nothing was written outside the lane directory (one `/tmp` scratch file was removed).

## Could not check, and why

- **Whether Lean rejects VIEW-01's 102 rows.** This lane runs no Lean. One `scmdb rowcheck` call over those rows would settle it.
- **Re-judging oracle passes, or counting Lean's recorded occurrences.** The oracle keeps no raw `rowcheck` output.
- **The render pass's mechanism for repeated-subterm span loss.** I did not read scmd-bench's Lean render code; the mechanism is judged from the pattern.
- **A certified `⟨c⟩` tokenizer.** None exists yet. Its effect is simulated as one token per span.
- **The uncanonical-local count** is a lower bound: fvar spans are not always names.
- **Whether an erased simp lemma must be a slot.** That is a row 7 ruling. I judged that it denotes.
- **The α-closure's statement keys** need the database text, so I checked the closure only by its consequences: 4 and 9 rows, and 0 cross-split twins.
