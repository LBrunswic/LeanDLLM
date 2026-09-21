# The 150M ceiling — why main gives ~nothing over pilot, and the 10-day program

**2026-08-22 · node1 · analysis, not evidence** — nothing here satisfies a `required_measurement`;
every figure is quoted from a named artifact or derived with the arithmetic shown. Companion
artifacts: `/data/scmd/data/ceiling_v1/` (strata, solve-set diff, anatomy, loss normalisation —
each re-derivable by the command in its `_doc`). The maintainer's directive (2026-08-22):
**the ceiling diagnosis has priority over everything else**, the `[S31]` WL campaign is deferred
behind it, and the default spend for the freed GPU-days is a corrected-config pilot arm.

**DIRECTIVE UPDATE, 2026-08-22 (maintainer, on reading this review): ALL TRAINING IS ON HOLD**
until (1) the sampler is ablated over the SCHEDULE on pilot and main — the maintainer's reading:
the shipped schedule makes short complex proofs effectively one-step while the rest is pad, so
proof variations are mangled at birth, and a sequential-prefix schedule (single unmasking over the
first 10–20% of the proof, multi-unmasking after) is the proposed repair and the likely explanation
for the achieved proof range — and (2) s29's overfitting is measured. Consequences taken the same
day: `SamplerConfig.seq_prefix_frac` implemented (inert at 0.0), variants `E1_seq_prefix_10` /
`E2_seq_prefix_20` pre-registered in `scmd/eval/variants.py` + `tests/fixtures/sampler_screen_prereg.json`,
the Phase-1 queue amended before arming (E arms on both terminals ahead of the temperature/
checkpoint sweeps, controls = first 64 draws of the existing per-draw-seeded C1 campaigns), and
`s28-pilot40m-repro` paused resumably at its last checkpoint — the hold is what frees the card.
The corrected-config pilot arm and every other training spend wait behind the two answers.

---

## 0 · The result, stated precisely

s29-main150m (145.35M params, corrected run, `ptr_frac_gold` 0.005480, all gated rows green) versus
s17-pilot40m-scmd (47.22M), same 200 pinned `file`-split targets, 256 draws × 2 sampler variants,
T 0.7, 32 denoise steps, terminal EMA checkpoints:

| C1 variant | pass@1 | pass@32 | pass@128 | ever-solved |
|---|---:|---:|---:|---:|
| pilot aggregate | 0.140254 | 0.245224 | **0.291383** | **64**/200 |
| main aggregate | 0.154102 | 0.256415 | 0.276159 | 58/200 |
| pilot complement-147 | 0.036485 | **0.102709** | 0.140118 | 24 |
| main complement-147 | 0.048390 | **0.103966** | 0.118918 | 19 |

(`/data/scmd/data/ceiling_v1/{s29,pilot}-file-strata.json`; the s29 aggregate reproduces the
committed `eval.pass32_file_c1 = 0.256415` exactly.)

**On the pre-registered primary key — C1 pass@32 on the 147-target ambient complement
(`tests/fixtures/main150m_eval_prereg.json` `ranking_key.primary`) — 3.08× the parameters and
2.78× the wall-clock bought +0.19 targets.** At pass@128 and on coverage the main model reads
*worse*. The prereg's own branch for this outcome, now selected: *"the gain is inside the
reachable-53 — a larger model learning the default simp set's reach faster is not learning to
prove."*

The scored population is itself part of the answer. The 200 targets partition
(`doc/gold-control-ceiling.md` §5b, measured): **53 ambient-trivial** (a zero-parameter one-word
tactic closes them at 1.000; both models sit at ~0.68–0.71 there — *worse than a policy they could
imitate*) + **17 unwinnable** (the gold proof itself fails the harness; s29 scored 0.0000 on all 17
over 102,400 draws) + **130 informative**. The ambient floor is 0.2650 **at every k**. The
gold-control ceiling is 0.92. Everything a scale comparison can show lives in 130 rows scored
between those bounds.

---

## 1 · The five questions, answered with what exists

### 1.1 Is there a defect in the sampler? — YES, measured, *shared*, and worse at main

- **Health at the main tier** (`/data/scmd/data/s29_v1/screen/screen-scmd-summary.json` vs the
  pilot's): baseline dead_frac **0.594** vs 0.526, splice_frac **0.292** vs 0.237; under C1
  0.263/0.087 vs 0.170/0.041. Most of the 256-draw budget dies before Lean sees it.
- **The main model has a fatter length tail**: mean live tokens 38.7 vs 19.8 at identical medians
  (~10); complement-stratum C1 `len_ratio` 1.46 vs 1.23. R8/R10 as measurements: splice and
  unbalanced-delimiter buckets are ~2× the pilot's (P1 4,451 vs 2,074; P3 9,032 vs 6,608).
- **The schedule is degenerate at the shipped geometry and the code says so**
  (`scmd/model/sample.py` `_quota` docstring): under the baseline `block` domain at Ly=384 "the
  ordering orders nothing and 32 steps buy what 2 would". C1 (`schedule_domain = "eligible"`) is
  the shipped patch and is worth +4–5 pp on both tiers.
- **What is NOT the explanation**: the eval protocol is identical across arms (targets, T, steps,
  draws, EMA, variants), so no *differential* sampler confound; the ArSampler-temperature defect
  class is repaired with refuse-don't-default guards (`scmd/eval/harness.py:327-355, 702-724`);
  and the pad-splice repair A1 was measured at the pilot and *lowered* pass@k — spliced draws were
  not recoverable mass there (unmeasured at main).
- **Never tuned**: temperature (0.7) and steps (32) were fixed at pilot tier; the variant table has
  no temperature and no steps family. §8.1's spec'd 64-step "final" setting has never been drawn
  anywhere. The AFP/effective-steps diagnostic (`scmd/eval/diagnostics.py`) has never run on a real
  model.

### 1.2 Is there a defect in the training? — YES: several *shared* depressors, none differential

The config diff between the tiers is exactly five keys (shard, tokenizer, n_examples, micro/accum,
ckpt.retain); effective batch is matched at 64. Everything else is inherited — which is the
finding:

- **peak_lr 3e-4 for both** — unscaled for 3.08× params, and never validly chosen: both LR and
  warmup sweeps were invalid (`--steps` capped the run but not the cosine, so every arm ran at
  ≥99.98% of peak — `doc/training-retrospective.md`; the instrument to redo them,
  `optim.schedule_total_steps`, landed as GAP-RUNS-019 and has not been used).
- **warmup 2000 vs β2 0.95 inconsistent by 50×** (`ma2021warmup`'s `2/(1−β2)` = 40); β2 is
  hardcoded (`scmd/train/loop.py:274`), reachable only from the micro tier.
- **dropout 0.0 under 100-epoch repetition** — `xue2023repeat` measures dropout at +1.2 under
  repetition on a T5-style denoiser; SCMD's regime, never run at any value. `p_tac 0.0` against
  §8.1's 0.5 (the tactic-span masking the corpus now supports). `ptr_aux_weight 0.0`.
- **No validation signal in the loop, ever**: `eval_metric` has 0 rows for every run; every
  held-out number is post-hoc.
- Loss/grad trajectories are healthy and nearly superimposed across tiers; s29's gated rows are all
  green. Nothing indicates instability — the defect class is *unconverted capacity*, not
  divergence.

### 1.3 Is there a data bottleneck? — YES; the strongest single explanation

- **Scale arithmetic**: unique supervised (proof) tokens per parameter — pilot 0.092, main
  **0.029**, ~690× below the Chinchilla single-pass anchor, leaned on C2's repetition tolerance,
  which the project's own note records as fitted on natural language with "100 epochs is
  near-fresh" an extrapolation. Re-running whitepaper §2.3's arithmetic on the *shipped* 21.2M-token
  shard gives N ≈ 93M, not 158M — the 150M tier is 1.56× above its own design anchor on the corpus
  it actually trained on.
- **Both tiers converge to nearly the same loss** (0.10983 vs 0.10382 at ep 99). The comparison is
  legitimate per-masked-position (identical Ly=384 canvases, byte-sibling shards) and bounded
  5.5–8.2% per content byte (`/data/scmd/data/ceiling_v1/loss-normalisation.md`) — **and both
  figures are dominated by `<pad>` prediction** (median live proof ~10 tokens of 384 scored;
  `scmd/model/noise.py`'s own docstring: "most of the loss is `<pad>` prediction"). Any loss-based
  claim between these tiers mostly measures where-the-pads-are.
- **Signal dilution in the corpus** (`doc/corpus-quality-criteria.md`, measured): 31.5% zero-gold
  rows; 12% single-atom golds; pointer supervision 0.55% of scored positions; ~6% of rows
  BASE-incomplete and therefore unwinnable (C2′); corpus_v3 additionally carries a 3.1×
  pointer-label regression (a code defect, repair-before-v4).
- The S27 smoke already contained the result in miniature: at 1.2 epochs main reads pass@128
  0.180 vs pilot 0.175 — 99 further epochs moved the aggregate ~5 pp on both tiers.

### 1.4 Are there qualitative gains pass@k does not see? — YES, two, measured today; one instrument still unrun

- **Complementarity** (`/data/scmd/data/ceiling_v1/solveset-diff.json`): under C1 the ever-solved
  overlap is 45; union 77/200. Main solves 13 targets the pilot never does (8 in the complement);
  pilot solves 19 main never does. Ambient ∪ either model = **85/200 = 0.425** — the strongest
  argument that the two checkpoints are different provers, not one weaker copy of the other.
  (Exclusive sets at 256 draws are noisy; read direction, not digits.)
- **Anatomy** (`/data/scmd/data/ceiling_v1/accepted-anatomy.json`): main's accepted proofs are more
  diverse (177 distinct vs 150), longer (complement median 39 vs 28 chars), slightly less
  `rfl`-dominated, and it re-solves its complement targets on more draws (1,821 accepted complement
  draws over 19 targets vs 1,373 over 24). The capacity became *depth on a narrower set*, not
  breadth.
- **Pointer MRR has never been measured on any checkpoint** (`tools/measure/pointer_mrr.py` exists,
  zero invocations — also the WR-121 orphan family). It is the direct selection-ability metric
  pass@k cannot see, and it is Phase 1 row 6.

### 1.5 Was the evaluation conducted on an overfitted checkpoint? — for s18 YES; for s29 UNKNOWN, and cheaply answerable

- s18's held-out union NELBO bottoms at **epoch 75** and rises monotonically for 25 epochs (slope
  +5.60e-4/ep, t +20.9, R² 0.995 — 4.5× the pilot's late slope). The 150M overfits where the 47M
  plateaus. (Caveat: pointer-blind run; the loss carries a noise term.)
- The pilot's own curve bottoms at ~epoch 88 (+0.71% terminal overshoot); the true minimum is
  inside the 69-epoch checkpoint hole.
- **s29 has no held-out point at any step** — the decisive curve was never computed, while 80
  checkpoints sit on disk (`/data/scmd/runs/s29-main150m/ckpt/`, 2,644-step spacing). Cost of the
  full ladder: ~8–10 h (20 main-tier checkpoints measured at 2.03 h).
- **Every pass@k this project has ever drawn came from a terminal EMA checkpoint.** None from a
  held-out best. If s29's optimum is near s18's (~ep 75), the terminal eval under-reports the model
  — this is Phase 1 rows 1, 3 and 7.

---

### 1.6 The maintainer's mechanism (2026-08-22): mode superposition, and what already corroborates it

*The formal treatment — lemmas, the union-bound/mixture duality, the total-correlation
decomposition of schedule error, the entropy-ordering theorem, estimators and the dated
predictions register — is `doc/theory-superposition-demasking.md`.*

The per-position output of a well-trained MDLM at a masked canvas is the training mixture's
marginal, `P(t_p = x | cond) = E_{y~μ_train} 1(x = y_p)`. Tokens committed in the SAME step are
drawn independently from these marginals, so each may come from a different acceptable proof `y` —
a parallel commit of `k` tokens over `m` (near-)equiprobable proof variants decodes coherently with
probability ≈ `m^(1−k)`. Two variants and a six-token first commit: ~1/32 per draw; four variants:
~10⁻³ per glob, compounding — pass@128 cannot reach it. The shipped baseline is WORSE than that
arithmetic: the quota never binds (§3), so essentially the whole content region is one glob.

Three stored measurements read as this mechanism's signature, none of which a smooth per-token
error model predicts:

- **Per-target success is bimodal 0–1** (`doc/pass1-successes.md` Stage B): every solved target
  solves on 14–16 of 16 draws, every unsolved one on 0 of 16 — single-mode targets decode almost
  always, multi-mode targets almost never.
- **Failure is monotone in the glob size**: splice damage 0.102 → 0.448 across gold-length
  quintiles; the accepted-proof anatomy is dominated by one-glob proofs (`rfl`, median 3–8 chars).
- **C1's +4–5 pp is a partial sequentialisation** — spreading the eligible set over the remaining
  steps shrinks the first glob — and the E family is the full version of the same move.

**The confidence-vs-position corollary, and why E splits into two sub-families.** Under the
superposition, positions where the variants AGREE have sharp marginals and positions where they
DISAGREE — the mode-deciding ones — have flat marginals. A confidence-ordered sequential prefix
(E1/E2) therefore commits agreement tokens first and defers exactly the disambiguating tokens; a
POSITIONAL prefix (E3/E4, added the same day, still before any E draw) commits left-to-right, and
a Lean proof diverges at its head (`simp` vs `rw` vs `exact`). Pre-registered prediction: if the
superposition mechanism binds, E3/E4 > E1/E2 on the complement-147, with the win concentrated in
the longer gold-length quintiles; if E1/E2 ≈ E3/E4 ≫ C1, sequentialising early is enough and the
mode question is second-order; if all E ≈ C1, the mechanism is not the binding constraint and the
ceiling reverts to data/objective (§1.3).

## 2 · Hypothesis table (status after the free measurements)

| # | hypothesis | status | discriminating measurement |
|---|---|---|---|
| H1 | ambient floor dominates the headline | **CONFIRMED** | strata rows (done, §0) |
| H2 | equal loss ⇒ capacity never converted | **CONFIRMED** (pad-dominated basis noted) | loss-normalisation (done) |
| H3 | main's capacity went into length-tail instability | **CONFIRMED** | screen telemetry (done) |
| H4 | coverage shrank; models complementary | **CONFIRMED** | solve-set diff (done) |
| H5 | most pass@k learned by ~1 epoch | confirmed in direction | Phase-1 row 3 (checkpoint sweep) |
| H6/H7/H9 | LR/warmup/β2/schedule never validly chosen | open — instrument now exists | micro-tier sweeps, then corrected-config arm |
| H8 | dropout/p_tac/ptr_aux at 0 under repetition | open | corrected-config arm |
| H10 | T=0.7 under-explores a sharper model at high k | open | Phase-1 row 4 |
| H11 | 32 steps degenerate at Ly=384 | code-confirmed, unquantified | Phase-1 row 5 (AFP + 64-step) |
| H12 | splice repair recoverable at main | doubtful (refuted at pilot) | optional A1 draw at main |
| H14 | ms32k wrong direction, data-constrained | open | next round (ms16k-main arm) |
| H15 | main is a *wider* pilot; depth under-spent | open | next round (depth ladder) |
| H16 | R9 pointer/vocab competition | **REFUTED as differential** (both tiers 0.86–0.87 pred/gold) | — |
| H17 | bf16 argmax disagreement at MAIN tier | **REFUTED as a ceiling factor** (measured 2026-08-22 on the trained terminal: fp32 agree 1.0 / 0 disagreements; bf16 0.99848 — better than init's 0.99547; `ceiling_v1/invariance-s29.json`) | done |
| H18 | s29 evaluated past its held-out optimum | open — **highest value/hour** | Phase-1 rows 1, 7 |
| H19 | primary key omitted from [S29] | **CONFIRMED, now repaired as artifact** | `ceiling_v1/s29-file-strata.json` |

## 3 · Code-review findings (adversarial workflow, 2026-08-22)

Eight agents (4 finders over sampler / training / eval-path / silent-signals, one skeptic per
dimension re-deriving every claim at the cited line); **18 findings, every one CONFIRMED by its
skeptic**. The ones that bind:

**Sampler (the mechanism behind §1.1, now traced to lines):**
- **The baseline block-domain quota stops binding after step 1** (`scmd/model/sample.py:431-435`):
  at Ly=384/32 steps the quota opens at 12 and grows ~12/step while the eligible set reveals ≤~8
  positions/step, so every eligible position commits at its current T=0.7 draw — a leaked `<pad>`
  is never deferred. s29's screen confirms the mechanism: 74.7% of baseline interior pads are
  drawn-pad-against-argmax (30,907 vs C1's 5,402). **Baseline dead_frac is a sampler artifact that
  scales with a checkpoint's live-token overshoot** — so a baseline checkpoint sweep ranks
  overshoot, not proof quality, and main's worse dead_frac partly *is* its longer outputs.
- **A temperature sweep at baseline is confounded**: the per-take pad-leak probability rises
  monotonically with T and take-all commits it. Temperature arms must run under C1.
- **64 steps is a different policy, not a finer schedule** (quota halves and *starts* binding);
  AFP must be computed over the live region, and 32-vs-64 draws are never pairable.
- **C1 has its own degenerate regime** — the final-step override glob-commits late-revealed
  positions — and **GAP-M3-005's pilot verdict ("spliced draws are not recoverable") was never
  re-measured at main**, where the interior-pad mix inverts the pilot's.

**Training (what came through SOUND matters as much):** cosine completed on both runs; grad
accumulation exact; clip not differentially throttling (1.24% vs 1.78% of steps); EMA machinery
sound; pointer supervision undiluted (one joint cross-entropy); no GAP-RUNS-016-shape config key
in the loop. Three CONFIRMED cautions for Phase 1: **s29's ladder has a permanent 20-epoch hole
(epochs 17–36)** exactly where a mid-run minimum could sit; **epoch-1/2 EMA is 7.1%/0.5% random
init** (no bias correction); **NELBO levels are not unit-comparable across ms16k/ms32k** — the
ladder locates s29's optimum, it cannot rank the tiers.

**Eval path (repairs made before Phase 1):**
- **No checkpoint/temperature/seed identity anywhere in the candidate→verdict chain** — the
  resume/dedup key is (variant, decl, draw). Phase 1 therefore gives every sweep point its own
  out-dir AND its own verdicts file (merging two points silently collides their keys).
- **`pointer_mrr.py`'s per-declaration output was ALWAYS empty** (`ShardSource.__call__`'s
  keep-filter drops collate's `decls` key) — the [S31] decision rule's paired bootstrap was
  impossible from the artifact. **Repaired 2026-08-22** (decl recovered from the dataset item;
  mid-tie MRR reported beside the optimistic rank; verified on a smoke checkpoint, per_decl now
  populates).
- **`heldout_loss` resume is keyed on design_sha with no run id** — s17 and s28 share a design_sha,
  so resuming one run's ladder into another's artifact silently adopts foreign rows. Phase 1 uses
  fresh `--out` paths per run.
- Gold-control is checkpoint-independent (sound); `--at-step` + EMA loading is sound.

**Silent signals (the GAP-RUNS-016 class, next instances):** the pre-registered pad-commit
counters (`sample.py:346-350`) are computed on every draw and emitted nowhere;
`Sampled.quota_bound_steps` — the direct "did the steps buy anything" signal — is returned and
read by nothing (and counts tail-fallback steps as binding); `resolved_at` is computed per draw
and explicitly stripped before persistence (`sampler_screen.py:179`), so no stored campaign can
ever be AFP-analysed post hoc; **dead_frac/splice_frac have no band anywhere** while the gated
baseline-vs-C1 comparison spans a 1.8× live-draw gap; and **verdict `status` is read by nothing**
— 627 of s29's 102,400 rows are harness faults (error/memory-bound/empty-render) counted as model
failures. Phase-1 analyses report the status breakdown and live-draw counts beside every pass@k.

---

## 4 · Phase 1 — the discriminating measurements (≈1.2 GPU-days + 0.45 conditional)

Pre-registered in `plan/queue/2026-08-22-node1-ceiling-phase1.toml` before the card frees
(s28 releases it ~2026-08-24 00:05Z). Artifacts under `$data_root/data/ceiling_v1/`.

| # | measurement | instrument | cost | separates |
|---|---|---|---|---|
| 1 | held-out NELBO ladder, s29's 80 ckpts | `tools/measure/heldout_loss.py` | ~8–10 h | over-trained vs data-starved; locates the optimum |
| 2 | bf16 perm-invariance on s29 terminal | GAP-M3-003's named follow-up | ~15 min | precision defect at main |
| 3 | pass@32 ckpt sweep: epochs {1,4,16,40,best,100} × 64 draws × C1 | `sampler_screen.py --at-step` | ~8 h | when pass@k was learned; terminal under-report |
| 4 | temperature {0.9, 1.1} × 64 draws × C1, s29 terminal | same | ~2.6 h | H10 |
| 5 | 64-step draw + AFP diagnostic | `scmd/eval/diagnostics.py` | ~4 h | H11 |
| 6 | pointer MRR: s17, s29, (s18 control) terminals | `tools/measure/pointer_mrr.py` | ≤4 h each | selection ability pass@k can't see |
| 7 | conditional: full 256×2 re-eval at s29 held-out-best | screen ~9.9 h | ~10 h | H18, definitively |

Decision rules (fixed now, applied at the ~Aug 26 gate):

- **Held-out best ≪ terminal AND row-7 moves the complement key** → the scale question is
  confounded by over-training: next round trains with early stopping + in-loop `log_eval`, and
  re-evaluates existing checkpoints before any retrain.
- **Temperature/steps move pass@128-C1 materially** → the sampler was capping high-k: add
  temperature/steps families to `scmd/eval/variants.py`, re-screen, only then compare models.
- **Neither moves** → the data/objective ceiling stands: the next round is corpus-side (corpus_v4's
  C2′ admission, pointer-label repair, zero-gold capping) and config-side (the finally-valid
  micro-tier sweeps), not parameter scale.

Then the maintainer-chosen default spend: **one corrected-config pilot arm** (~1.6 GPU-days),
config chosen by the micro-tier screens (LR with completed cosine; warmup/β2 2×2;
dropout {0, 0.1, 0.2}; cosine vs WSD — a few GPU-hours total), trained with `p_tac 0.5`, evaluated
at its held-out best. A new lineage, not a member of any matched pair — its report must say so.
Remaining options if days survive the gate: corpus_v3 pilot ([S22], ~1.8 d) · reduced [S31]
(control+tele, ~4.2 d).

## 5 · What this changes for the next round

1. **Stop buying parameters until the corpus and the schedule can pay for them.** Every measured
   axis says the 47M model already extracts what the current corpus + objective + sampler expose.
2. **The evaluation universe needs pre-registration** (P7 of `doc/corpus-quality-criteria.md`):
   score on the informative-130 (or the C2′-clean complement), report the ambient floor and the
   0.92 ceiling beside every headline.
3. **The cheapest real gains on the table**: sampler families never tried (temperature, steps),
   config never validly chosen (LR/warmup/dropout/schedule), corpus repairs already specified
   (C2′ admission, pointer labels, zero-gold caps) — each priced at hours-to-a-day against the
   3.96-day cost of the run that motivated this review.
4. **C3 (repair) remains unmeasurable** until an error-position path lands (A3 in
   `doc/integration-candidates.md`) — substrate work, not an experiment.

## Record

- Strata: `ceiling_v1/{s29,pilot}-file-strata.json` (control: committed aggregates reproduce).
- Solve sets: `ceiling_v1/solveset-diff.json`. Anatomy: `ceiling_v1/accepted-anatomy.json`.
- Loss basis: `ceiling_v1/loss-normalisation.md`.
- `doc/main150m-eval.md` §§3–5 filled 2026-08-22 from the same artifacts.
- Gap-ledger filing for S29 (primary-key omission; missing held-out curve) requires the render-only
  propagation path in one commit (`test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from`);
  queued, next free id GAP-RUNS-023.
