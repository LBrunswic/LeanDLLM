# V-view: verifier report on lane `view`

2026-10-03, host `node1`. Database `258bae4d…` (`release/`). Dev view `f73df992…` (ms16k, Lt 128, Ly 384, Lp 80, K ≤ 64). I used the lane's verified shard copy; it re-hashed clean, 14 + 6 files against both manifests.

View code: `/home/maxbrain/LeanDLLM-v5d-view` at `9616663` plus the option-null patch, which is present in that tree.

**Constraints kept.** Read-only. One process at a time, in a `MemoryMax=8G` scope (peak 0.94 GB). No Lean, no git, no reader whole-table helper. Writes only under `verify/V-view/`.

Evidence labels: **MEASURED** means a script under `verify/V-view/scripts/` counted it (outputs in `out/`). **JUDGED** means I read rows or code and decided.

## Verdicts

| finding | lane severity | verdict | one line |
|---|---|---|---|
| VIEW-01 | major | CONFIRMED | Exact class; a full-shard decode gives 127/102; Lean rejects 102/102 |
| VIEW-19 | major | CONFIRMED-WITH-CORRECTION | Counts exact. 280 erasures / 153 negations. 146 of 260 emitted occurrences absent from BASE; 22 rows lose a kernel-used constant |
| VIEW-18 | major | CONFIRMED | The official entry point gives exactly 0.736448 / 0.595708; the cause is occurrence-weighted gold against constant-uniform distractors |
| VIEW-03 | major | CONFIRMED | Re-derived exactly; my seed: 96.3% of within-class draws fail |
| VIEW-12 | good | CONFIRMED-WITH-CORRECTION | Byte equality holds; the replay is the builder's own code, not independent. A separate fidelity check passes |
| VIEW-07 | minor | CONFIRMED-WITH-CORRECTION | 135 false-positive rows (129 for nothing + 6 real Article-4 locals); database-gap rows 460 |
| VIEW-11 | major | CONFIRMED | All six limbs hold in code; 102/102 shows the samples had about a 50% (1,089 rows) or 86% (240 rows) chance of missing a 0.065% failure class |

## Method: where my routes differ from the lane's

- **Constant names.** I built my own streamed projection of `names.jsonl` and `constants.jsonl` (`v00_proj.py`), printed with the reader's `display_parts`/`user_parts`.
- **VIEW-19.** The lane reads proof coordinates through `proof_records_of`. I read every module's `occ` records in **source** coordinates against `text/src/<M>.lean`. I never used ProofAlignment, and my config-option shape test is my own re-statement of the rule.
- **VIEW-01.** As a second path I decoded **all** shard rows with the view's decoder and searched the decoded text. This uses no database kinds and no audit join.
- **VIEW-18.** I ran LeanDLLM's **unmodified** `python -m scmd.data.view.probes` entry point. I then rebuilt its training path for the mechanism and added a control.
- **VIEW-03.** I re-derived everything from the shard's own `gold.u16`/`prov.u16` and universe `meta.jsonl`. The rank test is my own Mann-Whitney over precomputed average ranks, and the seed is my own.
- **VIEW-12.** I recomputed the lane's digest from the shard arrays. I also added a decode-and-align fidelity check against `text/rows.jsonl` and `text/renders.jsonl`, which is not the builder's code path.

I read the lane's scripts only after I had my own numbers. The exceptions are `s01_replay.py`, whose independence is itself the claim, and the shape regex in `s05c`, which I read to explain a split difference.

## VIEW-01: CONFIRMED

**Selection (MEASURED, `v01_select.py`).**
- In `out/replay_rows.jsonl`, the `decode_kind` entries with `db_kind == field_notation` and `decoder_field == false` give **127 pointers in 102 rows**.
- That row set equals `view/pins-view01.json`'s 102 rows exactly.
- Its const ids equal `view/oracle-view01.json`'s 102. That file's view_id `f73df992…` and database_id `258bae4d…` match.
- The other entries are 20 benign term-after-`).` cases and 9 count-mismatch texts (VIEW-13's rows).

**Second path (MEASURED, `v01_decode_scan.py`, 42 s).** I decoded all 157,996 rows and looked for pointers written `_root_.X` immediately after a single `.`.
- Result: **127 in 102 rows**, the same const ids and the same tally of the character before the dot: ¹ 37, ᶜ 31, ⟯ 19, ᵀ 13, ᗮ 10, ✶ 4, ⦌ 3, ⌋ 2, ⁆ 2, and † ⁿ ∞ ‖ ⁰ ₊ 1 each.
- None of the 15 characters satisfies the reader's `_idrest`, and none is in `_CLOSERS`.
- 9 further `_root_.` pointers follow `..` (a range token). These are correct terms.
- The 9 count-mismatch texts hide no extra case.

**Code (JUDGED).**
- `decode.py:34` defines `_CLOSERS = ")]}⟩»›·"`.
- `decode.py:49-60` (`is_field_position`) accepts only an identifier character, a closer, or `|>.`.
- `decode.py:63-68` (`render_pointer`) otherwise writes `_root_.<full name>`.

**Rows read.**
- `AbsoluteValue.exists_partition_int`: `⌋._root_.Int.natAbs`, twice.
- `ArithmeticFunction.isUnit_iff_isUnit_apply_one`: `x₁⁻¹._root_.Units.val`.
- `CofiniteTopology.nhds_eq`: `x₂ᶜ._root_.Set.Finite`.
- `ENNReal.toReal_pos_iff_ne_top`: `∞._root_.ENNReal.toReal`.

**Lean (the lead's run).**
- 102/102 rows are `elab_error`.
- 101 report "Invalid field `_root_`" first.
- 1 row, `Matroid.map_dual`, reports "`simp` made no progress" at its earlier `apply _root_.Matroid.ext_isBase (by simp)`. Its defect `x₃✶._root_.Matroid.E` sits later, inside `simp_rw`. Attributing that row to the decoder is an inference; Lean's first message does not show it.

## VIEW-19: CONFIRMED-WITH-CORRECTION

**Counts (MEASURED, `v19_scan.py`, `v19_analyze.py`).** I scanned 3,688,563 original, non-binder term/syntax constant occurrences.
- The config-option shape fires on **1,323** occurrences inside ok-row proofs.
- **890** are genuine fields of `*Config` structures, over **25** constants: Simp.Config 712, ApplyConfig 48, DecideConfig 42, DSimp.Config 30, Push.Config 29, Grind.Config 20, others 9.
- **433** occurrences name **235** real constants, in **320** ok rows, of which **215** were emitted.
- No occurrence maps to more than one row, and none lies inside a case alternative. Joins are by const id.
- All six numbers equal the lane's.

**Correction (a), shapes.** The split is **280 simp-lemma erasures and 153 negations**, with no named-argument form.
- The lane's regex looks only at the 3 characters before the occurrence.
- Its 3 "named_arg" are negations that end a step, e.g. `have : (z : ℂ) ≠ -I := by`.
- It filed 6 line-broken erasures (`,⏎ -decompose_mul`) as "minus".
- It filed 3 negations as "simp_erase": two vector-literal `-X 0` and `refine ⟨K, -ιK f₃ α, …⟩`.
- Totals are unaffected.

**Correction (b), "absent from BASE" (MEASURED; join to `gold.u16`).**
- The 215 emitted rows hold **260** of the occurrences.
- **114** (in 93 rows) name a constant the row denotes elsewhere. It is in BASE, and only this occurrence is spelled as text.
- **146** occurrences (97 constants, **122 rows**) name a constant **absent** from BASE.

**Correction (c), sufficiency (MEASURED, `v19_kernel.py`, joined to `rows.jsonl` `references`).** Of those 146:
- **27 negations** in 19 rows are kernel references (26 proof side, 1 both sides).
- **3 erasures** name a lemma the proof uses through another path.
- So **22 emitted rows lose a constant the proof term uses.** Examples:
  - `linear_combination (norm := ring1) -Y_sub_Y_add_Y_sub_negY h₁ + h₂ + h₃` (`WeierstrassCurve.Jacobian.Y_eq_negY_of_Y_eq`);
  - `refine ⟨-floor x₃ x₄, ?_, …⟩` (`ZSpan.exist_unique_vadd_mem_fundamentalDomain`);
  - `𝐞 (-inner ℝ v x)` (`Inner.inner`);
  - `Q.comp (-X)` (`Polynomial.X`).
- The other 116 erasures (100 rows) are not kernel references.

**Read in context (JUDGED, 32 occurrences).** These were:
- a seeded sample (20261003) of 15 erasures and 12 negations;
- the lane's rows 58471, 168101 and 116524;
- rows 222186 and 218482.

Four were also read in the shard's own decoded text: `simp [-cons_eq_insert, _root_.add_assoc]`, `x₂.comp (-X)`, `-floor x₃ x₄`, `-Y_sub_Y_add_Y_sub_negY h₁`. My call per shape:
- **Negation (`-X`, `-I`, `-floor b x`, `-inner ℝ v x`, `-h` inside `linear_combination`).** A term the proof elaborates; it denotes, unambiguously. Misreading it puts a needed constant outside BASE.
- **Simp erasure `simp [-foo]`.** It names one specific constant. Lean refuses an unknown name there, and an erasure of a non-simp lemma. So the stored text cannot be reproduced or elaborated unless that name is spelled.
  - It is a reference the **text** needs: under Article 1, never a spelled name.
  - It is not a premise the **proof term** needs.
  - Whether it earns a slot is the row-7 ruling the lane names.
  - Either way it is not configuration syntax, the only thing the rule was written for (`source.py:16-18`, `35-37`: `simp +contextual`).

**Blindness (JUDGED from code).**
- `audit.py:103-106` reads the same layer's kinds.
- `oracle.py:214` calls the same `occurrence_kind`.
- NC-11 replaces **every** reference span with a sentinel, option spans included (`compliance.py:427-439` and `:554`). The view passes it `row.proof.refs` (`build.py:163-165`).

**Severity.** Major is proportionate. Few rows are affected, but a constant the proof needs leaves BASE silently in 22 rows, and no check can see it.

## VIEW-18: CONFIRMED

**Not run by the build (JUDGED).**
- `cmd_build` (`cli.py:25-70`) calls `build_view`, the splits, `audit_view` and the tokenizer fit check. It never calls `probes.py`.
- Its own docstring (`cli.py:3-9`) says it does, and that it writes `surface_probes.json`.
- The gate reads the row only from `s43d-gate --surface-probes` (`report/cli.py:745-747`). Absent, the row is dropped and `[S43d]` renders INCOMPLETE, not green.

**The official entry point (MEASURED).** `python -m scmd.data.view.probes <shard copy> ms16k … 20000` ran in 17 s at 0.8 GB. Its output is byte-equal to the lane's numbers, over 636,800 slots (182,041 gold, 454,759 distractor):

| probe | raw AUC | separation |
|---|---|---|
| slot_len | 0.263552 | 0.736448 |
| bank_regex | 0.404292 | 0.595708 |
| rest_begins_colon | 0.503354 | 0.503354 |
| n_reference_tokens | 0.5 | 0.5 |

max_separation is 0.736448 against a bound of 0.55.

**Mechanism (MEASURED, `v18_mechanism.py`, same training path).**
- A view has **no retrieval_hard supply** (`hard_by_decl = {}`, disclosed at `scmd/train/run.py:1235` and `1240-1241`). The endpoint's 0.65 BM25 share therefore goes to sibling, then random: **62% sibling / 38% random** in the first 20,000 rows. Both are uniform over distinct drawable constants.
- Gold vs sibling AUC 0.242; gold vs random 0.298.
- Popularity AUC 0.906 (0.913 on a random 20,000, seed 99173).
- Role mix: gold 24.9% premise, 27.8% definition, 24.2% class. Distractors: 72.4% premise.
- On the random 20,000, slot_len AUC is 0.237, separation 0.763 (the lane had 0.766).
- **Control.** I kept the same gold slots and drew distractors from the gold **occurrence** distribution. That reads **0.498** on the random sample, and 0.565 on the alphabetical first 20,000 (44.3% CategoryTheory modules). So the tell comes from occurrence-weighted gold against constant-uniform distractors, as the lane says.
- V-ba's independent BA-11 refutation agrees: length AUC 0.234 in characters, 0.247 in tokens, regex AUC 0.43, and a 14-feature probe at 0.819.

**Note on the fold (JUDGED).**
- The `gates.toml` comment reads "AUC of gold vs distractor slots".
- `max(AUC, 1−AUC)` entered `probes.py` at `1f8e0a1` (2026-10-01 07:07). That is after the pre-registration `60af9c9` (2026-09-30 23:48) but before any v5d view existed, and the docstring discloses it as stricter.
- Gold sits **low** on both failing probes. A raw-AUC reading would therefore pass both; the RED rests on the fold.
- The fold is the faithful reading of "gold cannot be told apart by form".

## VIEW-03: CONFIRMED (MEASURED, `v03_splits.py`)

- **Candidates.** 101,323 premise-role gold constants, 49,841 of them cited once.
- **The draw.** Ordered by (citations, blake2b(20261001, "premise:p"), p) until 7,900 rows are covered. It gives **8,341** premises, all singletons, equal to `splits.json` element by element.
- **The rank test.** AUC 0.488317, z −3.5409, **p 0.0003988305**, equal to the stats.
- **Decomposition.**
  - Held vs the other 41,500 singletons: AUC 0.5024, p 0.488.
  - Singletons vs the 51,482 multiply-cited premises: AUC 0.4748, p 7.9e-44.
- **My seed (77003, 3,000 draws each).**
  - A uniform draw over all candidates fails 1.2% of the time.
  - A uniform draw within the singleton class fails **96.3%**, median p 2.1e-5. The lane had 95.6% and 2.4e-5.
- **Effect sizes.** KS D 0.02289. Held share by alphabet decile 11.7, 9.9, 9.2, 10.3, 10.1, 10.0, 10.1, 9.7, 10.3, 8.8%. Longest contiguous held run 4.
- **Not mentioned by the lane.** Two distinct candidate premises print as `Real.b_pos`. That is a tie in the rank test and immaterial.
- Moving the bound is the maintainer's decision, and it would be post-measurement.

## VIEW-12: CONFIRMED-WITH-CORRECTION

**What the replay shares (JUDGED, from reading `s01_replay.py`).** It calls `ViewBuilder.example()` unchanged. It runs over `ScmdbTextLayer.rows()`, `_proof()` and `_written_out()`, using the same vendored reader (`proof_records_of`, `proof_alignment`), `gold_of`, `encode`, the ms16k `PureTokenizer`, and NC-11 through `b._spelled`.
- Only `name`, `constant`, `signature`, `_statement` and `name_table` are served from streamed projections of the same files.
- It therefore proves **determinism**, and that those projections equal the reader's helpers.
- It cannot detect a wrong build decision: VIEW-01 and VIEW-19 are reproduced byte for byte by construction.
- `report.md` says this. The finding's "independent replay" overstates it.

**Byte equality (MEASURED, `v12_fidelity.py`).**
- I recomputed the lane's `exdigest` from the shard copy's arrays.
- **0 mismatches in all 157,996 rows**, 0 in the seeded 5,000 (seed 424242).
- Emission order is equal.
- All 11 ViewStats fields are equal.
- The status refusals equal MANIFEST `text.rows`: not_written 67,276, refused 1,463, elab_failed 61, ok 185,361.

**Independent fidelity, on the seeded 5,000 (MEASURED).** I decoded the shard's streams and aligned them against the database's own statement render and stored proof.
- Text between pointers is equal character for character in **5,000/5,000** targets and **5,000/5,000** proofs.
- All 29,053 target pointers, and 19,555 of 20,335 proof pointers, stand where the database spells their gold constant.
- The other 780 are numeric projections (`h.1` → `h.left`, `h.2` → `h.mpr`), which the decoder writes by name on purpose (`decode.py:10-11`).
- Gold order equals the order in which pointer constants first appear, in 5,000/5,000 rows.
- Of **40,657** gold slots, 37,419 decode exactly to `" " +` their accepted sig/stmt render, and 3,238 are 72-token prefixes of it. 0 are other.

## VIEW-07 vs V-refs REFS-06: CONFIRMED-WITH-CORRECTION (MEASURED, `v07_reconcile.py`)

**Reconciliation.**
- The lane's 132 rows are a subset of V-refs' 135 (129 pure + 6 kept-local).
- The difference is exactly rows **209075, 209076 and 209214**, each `aesop (rule_sets := [Sym2])`. The lane booked them as a recorded aesop-rule database gap.
- `Sym2` there is an aesop **rule-set** name (`declare_aesop_rule_sets [Sym2]`, `Mathlib/Data/Sym/Sym2/Init.lean:19`), not the constant. These are instrument false positives.
- By contrast, row 178373 (`aesop (add simp [sqrt, …])`) is a genuine aesop rule, the recorded GAP-M2-036 shape.

**The 6 kept-local rows.** Rows 14364, 18368, 52752, 75895, 153289 and 153294 lie inside the lane's 14 `fp:local` rows.
- They are refused for author-named locals: `f₁`, `f₂`, `h`, `lt`, `le`. These are false positives as constants but real Article-4 defects (VIEW-09 / REFS-03).
- The lane's other 8 `fp:local` rows are pure false positives: `next`, a `| empty =>` alternative, `iterate`, and `where aux`.

**Corrected numbers.** 135 rows have no database span gap: 129 dropped for nothing, 6 with real non-canonical locals. Database-gap rows are **460**, not 463 (this also changes VIEW-06 and the accounting table).

**Read by hand.**
- 46033: `Type ⟦w⟧` → `Presheaf.w`.
- 163532: `(x₀ : ⟦Type⟧ u_1)` → `PSet.Type`.
- 18368: `split_ifs with h; · exact ⟦h⟧`.
- 209075: as above.

**Severity.** Minor stands.

## VIEW-11: CONFIRMED (JUDGED from code; the sample figures MEASURED)

**The six limbs.**
1. Requests carry only `{id, module, const, stmt, sep, proof}` (`oracle.py:126-143`). Lean checks the row in its module's environment, where every gold constant is real (`RowCheck.lean:117-133`). Slots are never seen.
2. `judge` classifies Lean's recorded occurrences with the builder's own `occurrence_kind` (`oracle.py:49`, `214`). NC-11 sentinel-replaces the same spans. VIEW-19's misses pass both by construction.
3. 240 pinned + 851 dev = 1,091 checks, 2 shared, 1,089 distinct rows. 0 of the 102 VIEW-01 rows are among them.
4. A refused row is reported `not_in_view` and never checked (`oracle.py:119-122`).
5. Lean rejects only when the message log has an error (`RowCheck.lean:147-152`). A `sorry` warning passes.
6. Output keeps only `ok`, `lean`, `detail`, `unresolved` and `unpointed` per pair (`oracle.py:278-281`). A missing `src` or result fails (`oracle.py:178-181`, `269`).

The costs are confirmed from the outputs: 229 modules in 38.2 s and 719 in 123.1 s at 12 jobs.

**What 102/102 implies for sampling.**
- At least 102 view rows (0.0646%) fail condition 1, so the whole-view pass fraction is at most **0.99935**. Classes that condition 3 cannot see (VIEW-19) come on top.
- That is inside the lane's rule-of-three bound (3/1,091 ≈ 0.275%, about 434 rows). The bound was right, and the samples' 1.0 is worth no more than that bound.
- If 1,089 rows were drawn uniformly, they would miss all 102 with probability **0.495**.
- The pre-registered pinned set's 240 checkable rows would miss them with probability **0.856**.
- So `[S43d].gold_render_oracle_frac` can read 1.0 while 102 view rows fail. A whole-view oracle run closes that; the lead's 102-row run took 15.1 s over 82 modules.

## What the lane missed, seen along the way

1. **VIEW-19's sufficiency break.** 22 emitted rows lose a constant the kernel proof uses (premises inside `linear_combination`, `-floor`, `-inner`), not just a text spelling.
2. **`[S43d]`'s surface-probe RED depends on the fold.** A raw-AUC reading of the pre-registered comment passes. Separately, `cli.py`'s docstring promises probes that `cmd_build` never runs.
3. **No retrieval_hard tier in a view.** The probe and training both see 62/38 sibling/random at the endpoint, not §7.1's 0.10/0.25/0.65.
4. **VIEW-01's Matroid.map_dual** fails with a different first Lean error.
5. **Decoded proofs differ from the stored text** at numeric projections: 780 of 20,335 proof pointers in my sample. This is by design and preserves meaning, but "decoded = stored" holds only modulo it.
6. **Two candidate premises share the printed name `Real.b_pos`.** This matters only to name-keyed consumers.

## Could not check, and why

- **Why Matroid.map_dual's first Lean error is a `simp` failure.** That needs Lean, and this verifier runs none.
- **That the 215 emitted VIEW-19 rows pass the oracle.** Code reading says they would (common mode). I ran no Lean.
- **VIEW-04's ⟨c⟩ length simulation**, which VIEW-18's "not the tokenizer" leans on. I did not re-run it; I relied on the tokenizer-free popularity and role probes and on the control instead.
- **Erasure-to-slot.** Whether an erased simp lemma must be a BASE slot is a row-7 ruling, not a measurement.

## Instruments

All under `/data/scmd/scratch/v5d/ml-review/verify/V-view/`, with outputs in `out/`:
- `v00_proj.py`: constant projection.
- `v01_select.py`, `v01_decode_scan.py`, `v01_show.py`: VIEW-01.
- `v19_scan.py`, `v19_analyze.py`, `v19_kernel.py`: VIEW-19.
- `v18_mechanism.py`, plus `out/v18_official_probes.json` (the unmodified LeanDLLM entry point): VIEW-18.
- `v03_splits.py`: VIEW-03.
- `v12_fidelity.py`: VIEW-12.
- `v07_reconcile.py`: VIEW-07.
- `verdicts.json`: the verdicts.
