# S15 · M7 (eval) — Eval harness, five ablations, gate machinery

**Status: RED** · evidence_id `703b4dff30c1ce47` · git `6b06564fa411` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: Eval harness, five ablations, gate machinery

## Why not green

- measurement eval.gold_oracle_pass1 failed: 0.985 vs 1.0 (tol >=)
- 1 required measurement(s) not reported: ['eval.verify_per_s']. gates.toml declares them for this stage, so the stage is INCOMPLETE until they are measured.

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 1479 | 0 | 0 | 0 | 15.1 |
| cpu | 193 | 0 | 0 | 0 | 33.3 |
| lean | 121 | 0 | 2 | 0 | 911.4 |
| gpu | 10 | 0 | 1 | 0 | 72.1 |
| **total** | **1803** | **0** | 3 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'lean', 'gpu']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'lean', 'gpu']` (declared `['unit', 'cpu', 'lean', 'gpu']`)
- python 3.13.14 · Linux-7.0.0-28-generic-x86_64-with-glibc2.43
- pytest -q · 1075.2s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 2.78s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- gpu: NVIDIA GeForce RTX 4090 · 25.28 GB · 151.0 TFLOPS bf16 4096² · torch 2.10.0+cu128+cu12.8
- cpu: 13 fixture(s) hashed

### Known gaps (xfail-strict)

- `tests/integration/test_int_eval_oracle.py::test_the_gold_proof_oracle_is_one_through_the_pointer_path` → GAP-M7-001
- `tests/integration/test_int_eval_oracle.py::test_a_localising_verifier_reports_a_position_inside_the_candidate` → GAP-M7-003
- `tests/unit/test_model_scmd.py::test_bf16_joint_argmax_agreement_at_the_shipped_tier[main]` → GAP-M3-003

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- gpu24/tier-not-selected: 6
- measure/tier-not-selected: 24

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `eval.gold_oracle_pass1` | 0.985 | 1.0 | >= | 197/200 human proofs verify AFTER a round trip through the model's own label alphabet [node1] — `dep_occurrences` -> `gold_labels` -> `render_proof` -> M1's two-stage `verify`, in the target's true prefix environment. Verdicts: inadmissible 1, incorrect 2, ok 197. 52 session recycles, 319.4s. This is a strictly larger claim than [S3]'s `verify.gold_oracle`, which verifies `proof_source` directly: it asserts that render -> verify is not silently rejecting valid proofs, which is why it is a `do_not_proceed_if` and not a threshold with a tolerance. Gold proofs AS EXTRACTED — the R4 layer; no rewritten targets, no minted prelude, no randomised name in the verified text | fail |
| `eval.corrupted_gold_pass1` | 0.0 | 0.0 | <= | the same 200 proofs with an `exact scmd_absurd_nonsense_xyz_not_a_lemma` line appended [node1], through the same path. The oracle is only evidence if it can say no: a verifier that accepted everything would score 1.000 on the positive half and make every pass@k number afterwards free. Appended rather than truncated, so the candidate still PARSES and the failure is an elaboration failure — which is the failure a sampled proof actually makes | pass |
| `eval.oracle_render_exact_frac` | 1.0 | 1.0 | >= | 200/200 gold proofs re-derived through the model's own label alphabet and compared to `canonical_text` [node1], at ms16k in 0.032s — the half of the oracle that needs no elaborator. A joint assertion about `dep_occurrences`, `gold_labels`, `render_proof` and the layout codec: if this were below 1.0 the oracle would fail for a reason having nothing to do with Lean, and finding that out on node1 after a REPL pass would be the expensive way. The comparison is the CANONICAL text, not the source, because one premise gets one slot serving every occurrence and mathlib writes the same premise two ways in one proof | pass |
| `eval.naive_estimator_in_passk_rows` | 0 | 0 | <= | all three enforcement points exercised [node1]: `pass_at_k` raises at n <= k (True), `pass_at_k_naive` returns a NaiveEstimate rather than a float (True), and a real `MetricStore` refuses estimator='naive' on a pass@k row (True; accepted=False). Three points for one rule, deliberately, because this is the number that gets quoted out of context — and the store is the layer a campaign actually writes through, so it is measured against a store rather than read off the source. Rows counted in no store yet | pass |
| `eval.ablation_arms_complete` | 5 | 5 | == | §9's five arms — headline, gold_only, deps_removed, base_shuffled, names_opaque — each traversing assemble -> sample -> render -> verify -> record at protocol 'probe' with n=4 [node1], from a MINTED tiny checkpoint (step 0) round-tripped through `scmd.train.ckpt`, because `ckpt_tiny` does not exist yet and blocking on it would stop the criterion being checked at all. The verifier is a stub deciding §3's admissibility rule over the pointer ids, so no pass@k figure from this probe is emitted as a row. All 15 emitted rows carry their protocol (15) and all 5 pass@k rows carry the Codex estimator (5); `deps_removed` was reached only through an explicit acknowledgement. 4 distinct DATA conditions over the five arms ({'base_shuffled': '9466452722f7ddca', 'deps_removed': 'd29209916169af22', 'gold_only': '49a2a3282fa54a72', 'headline': '49a2a3282fa54a72', 'names_opaque': 'cc99a738932c4c53'}) — `gold_only` is the identity at this layer by construction (distractors arrive at assembly, which this probe does not run), so four is the expected count and five would mean something else moved. R1's floor is checked on the WIRING here: 5/5 gold proofs rendered through the pointer path are inadmissible against an emptied BASE. A random-init model's own candidates cannot test that — they name nothing — so the arm's own rejection rate is not the evidence and is not quoted | pass |
| `eval.deps_removed_stage1_frac` | 0.9362 | — | report-only | 132/141 gold proofs are refused by `verify.py` STAGE 1 against an emptied BASE [node1] (59 of 200 targets cite nothing and cannot test R1 at all — 25.8% of mathlib, so not a corner). REPORT-ONLY, and the reason is the finding: the exit criterion is `admissible = False` on EVERY candidate, and stage 1 rejects only on names that resolved UNAMBIGUOUSLY — it may fail to reject, never wrongly reject, and defers the rest to the elaborator. So the gated form of this criterion is a stage-2 claim. The 9 that survive stage 1 are named: CochainComplex.mappingCocone.inl_v_fst_f, CochainComplex.mappingCocone.inl_v_snd_v, Filter.hasBasis_cobounded_norm', Finsupp.sum_nonneg', Matrix.mulVecᵣ_eq, Matrix.vecMulᵣ_eq …. Measured against synthetic universe from the fixtures' own dependency sets; the figure and the residue are identical against the real 488,820-name table, which is what makes it a property of stage 1 rather than of the table | pass |

## Open gaps

- **GAP-M7-001** (high) blocks ['S15'] — `eval.gold_oracle_pass1` is MEASURED and FAILS: **0.9850 over 200 targets** (197/200) against a pre-registered 1.0, on node1 with the pinned REPL, 560.7 s, 52 session recycles. That is `[S15]`'s `do_not_proceed_if` clause firing — "every pass@k number afterwards measures the harness rather than the model" — so P8's R4 gate does not proceed on this harness. The render half is EXACT at 1.0000 over the same 200, which localises all three failures downstream of M4: tokenise -> `render_proof` is not what is losing them.
- **GAP-M7-002** (medium) blocks ['S15'] — `eval.verify_per_s` is NOT MEASURED and is deliberately unimplemented. It is a throughput claim about 16 concurrent REPL workers against the K-slot substrate, which is a node1 measurement in the same sense §5.4's ms/step is: the dev laptop has 45 GB against node1's 94 and a different core split, so a number taken here would not be the number the gate asks for.
- **GAP-M7-003** (medium) blocks [] — §6's repair loop needs two things from a failed verdict — WHERE Lean complained and the candidate's tactic spans — and `scmd.lean.verify.Verdict` carries neither. Both are REPL products the reply already contains and `verify()` drops. C3's whole claim is the locality of the edit, so a repair arm driven from a verdict alone cannot localise anything and would report a flat curve for an infrastructural reason that looks exactly like preservation bias (`yu2026revise`).
- **GAP-M7-004** (low) blocks [] — The `names_opaque` arm has not been inverted for v1.2 and currently measures the v1.1 question. `plan/P7-eval/caveats.md` §7: randomised names are now the DEFAULT, so the informative arm is REAL names and is expected to show ≈ no change. `scmd.data.ablate.OpaqueNames` still does the v1.1 thing — it replaces each premise name with `P{j}` and keeps the type — which under v1.2 replaces one meaningless surface with another, and M2 has no wrapper for the real-name arm at all.
- **GAP-M7-005** (low) blocks [] — R1's floor is only 0.9362 checkable without a REPL. `plan/P7-eval/objective.md`'s exit criterion is that deps-removed on gold gives `admissible = False` on every candidate; measured through `verify.py` stage 1 over the 200 committed gold triples it is 132 of 141 eligible (59 targets cite nothing at all and cannot test R1 — 25.8% of mathlib, so not a corner). The nine survivors are not a floor failure: stage 1 rejects only on names that resolved UNAMBIGUOUSLY and defers the rest to the elaborator, by design and for the reason its own docstring gives.
- **GAP-M7-006** (low) blocks [] — `plan/P7-eval/grounding.md` lists `ckpt_tiny` (S12) among the fixtures this stage consumes and it does not exist. The exit criterion "the five §9 ablations run end to end on `ckpt_tiny`" would otherwise be unrunnable, and an unrunnable criterion is one nobody notices is unchecked.

## Do not proceed if

> The gold-proof oracle is below 1.000 (`gold_oracle_pass1`). If gold proofs do not verify, every
> pass@k number afterwards measures the harness rather than the model.

## Tier budget violations

- lean: 911.4s > 720s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
