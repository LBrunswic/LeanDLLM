# V-ba — verifier report on lane `before-after` (corpus_v5c vs v5d-mathlibonly)

2026-10-03 · host node1 · read-only.
- Release: database `258bae4d…` (v5d-ml), `ml-review/release/`.
- Shard: corpus_v5c `d8edcd75…` (`/data/scmd/shards/corpus_v5c`).
- Outputs, all under `/data/scmd/scratch/v5d/ml-review/verify/V-ba/`: scripts in `scripts/`, results in `out/`, verdicts in `verdicts.json`.
- Limits: every run used a capped scope (MemoryMax=6G, one process at a time; peak RSS 4.83 GB in s2). No Lean, no git, nothing written outside V-ba.

## Verdicts

| claim | verdict | one line |
|---|---|---|
| BA-08 (major) | CONFIRMED-WITH-CORRECTION | Numbers exact; the increase is BASE composition, not a worse slot text |
| BA-04 (good) | CONFIRMED-WITH-CORRECTION | ~99% repaired, but 30 non-reference pointers in 26 matched OK rows |
| BA-11 (good) | REFUTED | The regex tell is gone; length/role still separate gold (probe AUC 0.82 vs v5c's 0.80) |
| BA-02 (major) | CONFIRMED | 13,722 `instance` commands, no check record, all with a v5c proof |
| BA-09 (major) | CONFIRMED-WITH-CORRECTION | inferInstance is 1,364 (not 1,421); the dev view's 3,385 reconciles exactly |
| BA-12 | CONFIRMED | Every size, the containment and the totals re-derive |
| 30-row side-by-side | CONFIRMED | 12 rows re-judged blind; faithfulness 12/12, readability 9/12 + 2 compatible |

## Method: how my route differs from the lane's

**The join (s1_match.py).**
- corpus_v5c keys: the shard's own `atlas.npz` (module, library and keyword columns) plus `decls.txt`. Not the review's per-row pickles.
- v5d-ml keys: `rows.jsonl` `module`/`name` with the `_private.<module>.<n>.` prefix stripped; status from `text/rows.jsonl`.
- No key repeats on either side.
- Result: 193,195 matched (178,070 ok, 13,722 not_written, 1,403 refused). This is identical to the lane, and so is the refused breakdown.

**The v5d-ml depth-1 set (s2_v5d.py).**
- I did not use the lane's scripts, `proof_records_of` or ProofAlignment.
- Proof references come straight from `text/modules/<M>.jsonl`, in SOURCE coordinates: the `occ` records of the declaration's command inside [value region start, command end).
- Each one is classified by my re-typing of the view's rule (`source.py` occurrence_kind / case_label_spans; re-typed, not imported).
- Statement references are the stmt render's `head`/`head_abbrev` spans.
- The slot text is the `sig` render, else the `stmt` render, when its status is accepted (source.py:285-294).
- Everything is streamed. I never called `row_text`, `render`, `constants` or `names`.
- Check against the view: on the 3,497 rows run through the view's own code (s5), my depth-1 equals the view's gold in all but 4 rows. Those 4 differ by config-option context: the view uses proof coordinates, I use source coordinates.

**The v5c side (s3_v5c.py).**
- Slots are read straight from the shard arrays (`premise.off`, `premise_len.off`, `premise_len.u16`, `premise.u16`) and hashed per slot.
- The deps list comes from `deps_ilean_v5c.jsonl`, keyed (module, full_name). The deps count equals the slot count in all 193,195 matched rows.
- A seeded sample of 6,000 matched OK rows (seed 20261003) was decoded with ms16k `PureTokenizer.decode`.

**The v5d → v5c name join for constants.** v5c dep names were mapped to v5d const ids through a full-name/display-name index; there were 3 ambiguous names out of 30,935 in the sample.

## BA-08 — CONFIRMED-WITH-CORRECTION

**Re-derived numbers (s4).** Same rows and pairs as the lane, by an independent route.

| corpus | rows with a collision | share | pairs | share of within-row pairs |
|---|---|---|---|---|
| v5d-ml | 50,998 / 178,070 | 28.64% | 74,499 | 0.592% (12.59 M pairs) |
| corpus_v5c | 10,385 | 5.83% | 12,948 | 0.299% (4.32 M pairs) |

**Are the two notions comparable?** The real question is whether the per-row increase reflects v5d's slot text being worse, or something else.

- **Same constants, each corpus's own text (s14, full population).** Restricting each row to the constants BOTH corpora put in its BASE (4,220,112 within-row pairs):
  - v5d-ml's signature text collides in 10,076 rows / 12,283 pairs;
  - corpus_v5c's slot text collides in 10,215 rows / 12,704 pairs;
  - so v5d-ml is NOT worse on a like-for-like basis.
  - The seeded 6,000-row sample agrees: 5.27% vs 5.90% of rows.
- **Where the 74,499 v5d-ml colliding pairs come from.**

  | pair type | pairs | share |
  |---|---|---|
  | neither constant in v5c's gold for that row | 46,214 | 62.0% |
  | one constant in v5c's gold | 16,002 | 21.5% |
  | both in v5c's gold, v5c text identical too | 8,008 | 10.75% |
  | both in v5c's gold, v5c text different | 4,275 | 5.74% |

  - By role: class/class 53.7%, class/definition 26.6%, definition/definition 10.9%.
  - One signature, `(x₀ : Type u) : Type u`, accounts for 55,947 pairs (75%). It is shared by 132 distinct depth-1 constants (Add, AddCommGroup, Ring, CommRing, TopologicalSpace, Set, …).
  - These are the section-variable classes and type formers that the now-closed statements carry. The per-row increase is a by-product of BA-07's repair: BASE composition, not slot text.
  - At equal BASE size v5d-ml still collides more (sample, BASE 8–11: 37.3% vs 13.4%), because its added slots are exactly those classes.
- **Is it an artefact of v5c's names, bodies or comments?** No. The only place v5c's text did better is the 5.74% of pairs where it separated two constants that v5d-ml merges. In the sample there are 128 such pairs, and v5c's texts differ because of (s16):
  - typeless slot: 59;
  - bank form vs source form: 41;
  - empty slot: 11;
  - body, docstring or keyword+name: 6;
  - binder names only: 7;
  - other: 4.

  The review condemned all of these except the binder names. Examples:
  - Ring vs Set: `: Type u_1 → Type u_1` vs typeless `(α : Type u)`.
  - Filter.atBot vs atTop: bank form vs source form.
  - Irreducible vs IsUnit: Irreducible's fields with docstrings.
  
  The lane's added mechanism ("canonical binder names remove the variable names that sometimes told v5c's slots apart") is real but negligible: 7 of 2,553 sample pairs.
- **The reverse direction.** Of v5c's 451 colliding pairs in the sample, 196 are told apart in v5d-ml (empty and typeless v5c slots, among others) and 253 stay identical.
- **Not measured by the lane.** Under the view's default `depth2 = anonymous` (view.toml; build.py:169-196, each denoting span inside a signature written as `⟨c⟩`), collisions rise to 56,128 rows (31.52%) and 99,040 pairs (s12).

**Examples checked by hand.**
- v5d row 238333: IsUnit and Irreducible both read `{x₀ : Type u_1} [Monoid x₀] (x₁ : x₀) : Prop`.
- v5d row 202648: CommSemiring and Semiring both read `(x₀ : Type u) : Type u`.
- Side-by-side row 20: PositiveCompacts and Compacts are identical in BOTH corpora (v5c bank form `: (α : Type u_1) → [TopologicalSpace α] → Type u_1`).

**Correction.** Keep "major" for concepts-by-signature (the maintainer's reason 3 is unrepaired). Replace "distinct concepts collide more often per row" with: per row, BASE now carries the classes v5c's open targets omitted, and 132 of them share one signature; per pair on common constants, the text is not worse.

## BA-04 — CONFIRMED-WITH-CORRECTION

**The lane's classifier, reproduced.** Its counts reproduce exactly with my extraction: 611 case-label-shaped and 396 notation-token-shaped denoting hits on matched OK rows (720 and 413 on all OK rows; s7).

**What I read.**
- Case-shaped, by governing construct (s7): equation compiler 513, match 161, fun 31, other 11, "rcases" 3, induction 1.
  - A seeded 25 of them: 24 are match, equation-compiler or `fun |` constructor patterns and 1 is set-builder `{ x | IsBot x }`. All genuine.
  - All 15 outside equation/match/fun: set-builder, `|abs|` bars, a `let f : … | .inl x =>` pattern, a `where mpr | .inl … =>` pattern (all genuine), and 1 induction alternative (below).
- Notation-token, a seeded 20: all genuine. They are `=ᶠ[atTop]` and `=O[atTop]` arguments, and field-notation pieces followed by `⁻¹`, `⟮` or `[` (e.g. `(n + 1).factorial⁻¹`, `x.carrier⟮s⟯`).
- `rfl` on rcases/obtain/rintro lines, a seeded 20: all are term `rfl`, or a term pattern `intro ⟨rfl, …⟩` with provenance `term`.

**What the classifier could not see (exhaustive scans; each confirmed denoting by the view's own code in s15).** 30 denoting references in 26 matched OK rows name no reference:

1. **12 induction/cases alternative names in 9 rows, in alternatives written without `=>`** (s7b).
   - Lean records a `null` tactic record such as `| cons h p` with no arrow. The view's rule (`case_label_spans`, LeanDLLM-v5d-view `scmd/data/view/source.py:160-166`) requires `endswith("=>")`, so the name stays a `term`.
   - `cases q with | div n d hd` points at the unrelated constant `Rat.div` (row 16657).
   - `| oadd a m b iha ihb` (last arm without `=>`) points at `ONote.oadd` (157904). It is the one case the lane's classifier did flag; the lane did not sample it.
   - `induction n … with | zero | succ n IH <;>` points at Nat.zero/Nat.succ (61564, 61629).
   - `cases p with | nil => rfl | cons h p` points at SimpleGraph.Walk.cons (197645, 198054, 198066).
   - Others: `Fin.snoc` (169653 ×2) and `strictMap.map` (43160).
2. **9 pattern-position `rfl`s in 9 rows, provenance `syntax`** (s7c/s7d).
   - `intro rfl` ×5, `intro _ rfl t ht`, `intro i _ rfl`, `filter_upwards … with _ hτ τ rfl`, `contrapose hs0 with rfl`.
   - Rows: 82449, 148839, 149520, 156830, 229328, 187019, 222964, 141620, 223311.
3. **9 namespace names in `open … in` / `open scoped … in` inside proofs, 8 rows, provenance `syntax`**, resolved to the same-named constant.
   - ContinuousFunctionalCalculus (58480, 251656, 228780), NonUnitalContinuousFunctionalCalculus (58484, 251657), UniformSpace and TopologicalSpace.vietoris (213441), IntermediateField (250351), IsSimpleOrder (239124).
   - Cause of (2) and (3): scmd-bench `lean/scmd-export/ScmdExport/Render.lean:279-284` (`notReferenceParents`). It omits `Lean.Parser.Tactic.intro`, `Mathlib.Tactic.filterUpwards`, `Mathlib.Tactic.Contrapose.contrapose`, and `Lean.Parser.Command.openScoped`/`openSimple`.

After decoding, (1) and (3) cannot elaborate: "invalid alternative name", or an unknown namespace. (2) round-trips as text but is the review's pattern-`rfl` class. The lane's classifier missed all three by construction: its case test needs `=>` on the line, and its pattern test treats `intro` as term context.

**Correction.** About 30 pointers in 26 rows against corpus_v5c's 2,702 in 1,497 rows: ~99% repaired, not "none". The same 12 alternative names also contradict BA-05's "label pointers … repaired" at that count.

## BA-11 — REFUTED (as stated)

**Same-basis regex rates (s8).** v5d-ml, 5,867 usable rows of the seeded 6,000-row matched-OK sample, 55,769 gold occurrences.
- The universe is the 150,646 depth-1 constants of rows the view would not refuse for unrenderable gold or K>64.

| population | regex rate |
|---|---|
| gold occurrences | 51.7% |
| distinct gold | 62.5% |
| distinct non-gold universe | 66.2% |
| universe, occurrence-weighted | 52.1% |
| uniform distractors | 65.5% |
| same-module distractors | 69.8% |

The regex is no longer a gold tell: AUC 0.43. On corpus_v5c, same rows, it is 31.45% vs 0.64%, AUC 0.65 (s10).

**Other surface features DO separate gold from distractors.** AUCs, gold vs uniform distractors; values below 0.5 mean gold is lower on the feature.
- Length 0.234 (gold median 76 vs 180 characters).
- Line count 0.246.
- Binder count 0.308.
- Theorem-like type 0.340.
- Ends in Type/Sort 0.628.
- On the anonymised slot actually written: token count 0.247 (medians 29 vs 60 ms16k tokens; s12).
- A 14-feature logistic probe, trained on half the pairs and tested on the other half: AUC 0.819 against the random tier, 0.858 against same-module distractors.
- The same probe on corpus_v5c's gold slots over the same rows: 0.798 (0.708 with bank-rendered gold left out).

**Mechanism.**
- Gold occurrences are 21.7% classes, 27.2% definitions and 7.3% inductives: short type-former signatures.
- The uniform universe is 77.2% theorems (1.2% classes).

So the tell moved from a render asymmetry to a role/length asymmetry. Its size did not change. The database cannot fix it; the view's assembly needs distractors matched on role or length.

**Correction.** "The view renders gold and distractor slots from one cache, so the bank-form asymmetry cannot recur" holds. "Gold can no longer be recognised by form" does not.

## BA-02 — CONFIRMED

**Counts.** 13,722 matched rows are `not_written`.
- All carry v5c keyword `instance`.
- All are declared by a `Lean.Parser.Command.instance` decl record: 13,681 instance-flagged, plus 41 `local instance`s with no global flag.
- All have 0 check records.
- All have a v5c proof (0 empty; median 10 tokens).
- Database-wide: 16,955 instance-flagged rows are not_written and 112 are ok.

**Code read.**
- `Elab.lean:1121` (stmt budget) and `:1199` (row-check loop) skip every command whose kind is not *theorem/lemma.
- `text.py:141-143` turns "no check" into `not_written`.
- FORMAT.md line 223 and `text.py:19` call that status an "attribute's twin", which is wrong for these rows.

**Examples read.** v5d rows 11562, 92642 and 236665 are all `instance … :=` commands with author proofs; their v5c proofs are 4, 11 and 10 tokens.

**Side note.** 942 further unflagged not_written rows declared by `instance` commands are genuine `@[simps]` twins, correctly not_written. Severity "major" is proportionate: 7.1% of matched theorems.

## BA-09 — CONFIRMED-WITH-CORRECTION

**Counts.** My route gives 3,315 rows / 4,143 occurrences on matched OK rows; the lane has 3,313 / 4,140. My extra 3 occurrences are config options (e.g. `Lean.Meta.Simp.Config.contextual`) that my source-coordinate context mis-kinds; the lane's figure is the view-consistent one.

**Causes.**

| cause | occurrences |
|---|---|
| internal auxiliaries in statements | 1,944 |
| internal auxiliaries in proofs (mostly `eq_N`) | 28 |
| text-only constants, no render | 626–629 |
| mismatch | 78 |
| too_long | 43 |
| inferInstance | **1,364** |
| elab_error refusals of OTHER constants | 57 |

- The lane's "(b) inferInstance, 1,421" is its `other_name|refused:elab_error` bucket: 1,364 inferInstance plus the 57 others (SimplexCategory.Truncated.Hom.tr ×26, CochainComplex.isStrictlyGE_iff ×6, CategoryTheory.Bundled.of ×6, …). "Other refused renders" is therefore 178, not 121.
- Citation correction: the refusal is at build.py:245-248, not 237-240.

**Reconciliation with the dev view's 3,385 (view/build.log). It is exact (s5).**
- 3,497 OK rows (matched + unmatched; 3,315 + 182) carry a depth-1 constant with no accepted signature.
- Running the view's own checks in the view's order (`_written_out`, `unreferenced_occurrences`, the dedup key, `gold_of`, K_max = 64 from view.toml):
  - spelled_outside_reference: 17;
  - gold_over_k_max: 93;
  - written_out / duplicate: 0;
  - renderable under the view's gold: 2 (my config-option mis-kinding).
- Result: 3,385.

**Hand reads.**
- Row 87494 prints `Finset.prod_apply_dite._proof_1 x₁₂` and `_proof_2`. Neither has a render, and neither is in the kernel references.
- Row 490 prints `continuous_toFun := AbstractMeasure.contractFst_apply._proof_3 x₄ x₅`.
- Row 123093: `↓reduceIte` has no render and is not in the kernel references.
- inferInstance c=720343: render `{x₀ : Sort u} [x₁ : x₀] : x₀`, elab_error at all 7 rungs.

**Severity.** As a row loss this is 1.8% of OK rows. "Major" is defensible only for the statement/kernel disagreement on internal auxiliaries.

## BA-12 — CONFIRMED

On all 178,070 matched OK rows (s4, s11):

| | v5d-ml depth-1 | corpus_v5c gold |
|---|---|---|
| mean | 9.6145 | 5.1001 |
| median | 8 | 4 |
| p90 | 17 | 10 |
| max | 159 | 114 |
| rows with none | 136 | 3,622 |

- 98.67% of v5c gold occurrences (896,149 of 908,183) are in v5d-ml's depth-1.
- The sets are identical in 12,423 rows; v5d-ml's is larger in 163,626.
- v5d-only occurrences 815,902; v5c-only 12,034.
- Sample: 9.77 vs 5.16, containment 98.66%.
- The only difference is the statement/proof split, which depends on precedence. With statement-first I get 629,236 statement-side and 179,791 proof field-notation, against the lane's 619,151 / 189,520. The lane's statement sub-items sum to 614,529.

## The 30-row side-by-side — CONFIRMED

I judged 12 rows before opening `judged30.json`: rows 1, 4, 5, 10, 11, 13, 16, 17, 20, 23, 29 and 30, drawn by `random.Random(20261003).sample`.

**Agreement with the lane.**
- More faithful: v5d-ml in 12/12 (agree).
- v5c target open: 11/12; row 29's untyped binders still bind everything (agree).
- More readable: I found v5c in 4 (4, 11, 16, 29), v5d-ml in 2 (13, 23) and similar in 6. Of these, 9 agree with the lane. Rows 1 and 17 are compatible (my "similar" vs the lane's "v5c target, v5d slots"). Row 5 mildly disagrees: I find `⇑(LieAlgebra.ad x₀ x₁) = …` as readable as v5c's open target.
- The lane's "v5c's target, or mixed, 17" bucket merges mixed cases into v5c.

**Per-row notes.**

| row | corpus_v5c | v5d-ml |
|---|---|---|
| 4 | — | prints `≫` and `.hom` as `CategoryTheory.CategoryStruct.comp (CategoryTheory.Iso.hom …)` |
| 5 | Module.End typeless; mulLeft carries `where __ :=` | CommRing/Ring identical |
| 10 | Tendsto typeless | — |
| 13 | five untyped hypotheses; `def ofFinitaryCardAugment` leaks keyword and name | types them all |
| 16 | `:= by simpa using` in a slot | L1 `Eq (α := …)` |
| 17 | map_pow and pow_card_sub_one_eq_one carry proof text | — |
| 20 | PositiveCompacts/Compacts identical | PositiveCompacts/Compacts identical |
| 23 | lacks `hp hp1 hxy hx` | all four, at L1 |
| 29 | — | 70-line L5 statement with `match_1`, refused by the view |
| 30 | Filter.comap's structure body | Group/TopologicalSpace identical |

## What the lane missed

1. **30 non-reference pointers in 26 matched OK rows (BA-04).** Two causes:
   - LeanDLLM view `source.py:164` (alternatives without `=>`);
   - scmd-bench `Render.lean:279-284` (`intro`/`filter_upwards`/`contrapose` patterns and `open … in` namespaces resolved as constants).
2. **The role/length gold tell (BA-11):** probe AUC 0.82, no lower than corpus_v5c's 0.80.
3. **Collisions under the view's default anonymous depth-2:** 31.5% of rows. 75% of all colliding pairs are one signature, `(x₀ : Type u) : Type u`.
4. **BA-09 label and citation slips** (inferInstance count, build.py lines).

## What I could not check, and why

- **corpus_v5c's 2,702 unbacked pointers (BA-04).** The lane reused the review's instruments; I re-derived only the v5d-ml side.
- **BA-08's per-constant rates** (3.5% vs 4.7%) were not re-derived.
- **Whether decoded rows still elaborate.** That needs Lean or `scmdb rowcheck`, which is out of bounds. The consequences stated for the 30 pointers are inferred from Lean's alternative/namespace rules and FORMAT.md, not run.
- **BA-11 tiers.** I modelled only the uniform (`random`) and same-module tiers; not the exact tier mixture or the retrieval-hard tier.

## Reproduction

| script | what it does | output |
|---|---|---|
| s1_match.py | the join | match.pkl, match_summary.json |
| s2_v5d.py | v5d-ml depth-1 and signatures | v5d.pkl |
| s3_v5c.py | v5c slots | v5c.pkl |
| s4_analysis.py | BA-08, BA-12, BA-09, BA-02 | s4.json, s4_examples.json |
| s5_reconcile.py | view-order reconciliation (BA-09) | s5_reconcile.json |
| s6_show.py | hand checks | — |
| s7_ba04.py, s7b_alts.py, s7c_syntax_parents.py, s7d_false_syntax.py | BA-04 scans | s7_*.json, s7b/c/d_*.json |
| s8_ba11.py | BA-11, v5d-ml | s8_ba11.json |
| s9_v5c_universe.py + s10_v5c_ba11.py | BA-11, corpus_v5c | s10_v5c_ba11.json |
| s11_ba12.py | BA-12 decomposition | s11_ba12.json |
| s12_anon.py | anonymous depth-2 | s12_anon.json |
| s13_ba02_examples.py | BA-02 examples | — |
| s14_ba08_full.py | BA-08, full population | s14_ba08_full.json |
| s15_view_check.py | the view's own classification | — |
| s16_ba08_why.py | why v5c's texts differ | s16_ba08_why.json |

All runs: `systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 nice -n 15 ionice -c2 -n7 env PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python <script>`.
