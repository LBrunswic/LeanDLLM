# S16 · runs (runs) — 20-epoch pilot smoke, SCMD and AR

**Status: RED** · evidence_id `1c35bee7447daca2` · git `440adf1aaff4` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: 20-epoch pilot smoke, SCMD and AR

## Why not green

- measurement run.grad_norm_settled failed: 189.49870449872108 vs 5.0 (tol <=)

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 2005 | 0 | 1 | 0 | 59.3 |
| cpu | 200 | 0 | 0 | 0 | 35.4 |
| lean | 126 | 0 | 1 | 0 | 953.6 |
| gpu | 10 | 0 | 1 | 0 | 71.9 |
| gpu24 | 6 | 0 | 0 | 0 | 178.9 |
| measure | 25 | 0 | 0 | 0 | 13.5 |
| **total** | **2372** | **0** | 3 | 0 | |

Required tiers (gates.toml): `['all']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'lean', 'gpu', 'gpu24', 'measure']` (declared `['unit', 'cpu', 'lean', 'gpu', 'gpu24', 'measure']`)
- python 3.13.14 · Linux-7.0.0-28-generic-x86_64-with-glibc2.43
- pytest -q · 1388.7s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 3.84s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- gpu: NVIDIA GeForce RTX 4090 · 25.28 GB · 152.0 TFLOPS bf16 4096² · torch 2.10.0+cu128+cu12.8
- cpu: 14 fixture(s) hashed
- measure: 5 $data_root artifact(s) hashed on node1

### Known gaps (xfail-strict)

- `tests/integration/test_int_eval_oracle.py::test_a_localising_verifier_reports_a_position_inside_the_candidate` → GAP-M7-003
- `tests/unit/test_model_scmd.py::test_bf16_joint_argmax_agreement_at_the_shipped_tier[main]` → GAP-M3-003
- `tests/unit/test_train_run.py::test_the_shard_the_runner_reads_is_the_train_side_of_a_split` → GAP-RUNS-004

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `run.epochs_per_day` | 62.07356921241634 | 63.57 | ±15% | [m] node1 run s16-scmd-lr3e4: 19 complete epochs (1–19, 3014 steps each) in 26446.0 s. Epoch 0 dropped (compile warm-up) and short epochs none dropped | pass |
| `run.peak_vram_gb` | 10.841939456 | 11.533 | <= | [m] node1 run s16-scmd-lr3e4: `torch.cuda.max_memory_allocated` high-water mark over 60280 logged steps, never reset — §5.4's peak is a property of the run and the peak often falls outside a step | pass |
| `run.grad_norm_settled` | 189.49870449872108 | 5.0 | <= | [m] node1 run s16-scmd-lr3e4: worst bucket maximum 45.3668 over the median post-warm-up bucket mean 0.2394 (past step 5000). Computed by `StoreView.r8_baseline`, the same call the grad-norm chart's band is drawn from | fail |
| `run.grad_norm_sustained_report_only` | 3.5540531634028607 | None |  | [m] node1 run s16-scmd-lr3e4: worst bucket MEAN 0.8509 over the median post-warm-up bucket mean 0.2394 (past step 5000) — 0 of 547 post-warm-up buckets have a mean above 5x baseline. This is the quantity `[S16]`'s `do_not_proceed_if` names; `run.grad_norm_settled` above is a PEAK ratio and is the gated row. Both from `StoreView.r8_sustained`, which calls `r8_baseline` | pass |
| `run.ptr_frac_pred` | 0.004792055975399378 | 0.006216288236343462 | ×[0.2, 5.0] of gold | [m] node1 run s16-scmd-lr3e4: predicted 0.004792 against gold 0.006216 — 0.77×. R9's named failures are collapse to ~0 and to ~100%, so the band is a factor of five either side of the arm's own gold rate | pass |
| `run.pass1_nonzero` | 0.1075 | 1e-07 | > | [m] node1 run s16-scmd-lr3e4: 86 of 800 sampled proofs verified over 200 `file`-split targets at n=4, Lean 0cc6026. Any non-zero value proves the pipeline end to end | pass |
| `run.ar_epochs_per_day` | 59.83949451272819 | — | report-only | [m] the matched AR arm, run s16-ar-lr3e4: 19 complete epochs. Reported beside the gated arm rather than gated itself — `[S16.thresholds]` pre-registers no bound for it | pass |
| `run.ar_peak_vram_gb` | 11.039593984 | — | report-only | [m] the matched AR arm, run s16-ar-lr3e4 | pass |
| `run.ar_grad_norm_settled` | 8.871675415872181 | — | report-only | [m] the matched AR arm, run s16-ar-lr3e4: R8 read on BOTH arms — `plan/P8-gate/caveats.md` §3, an ablation run only where it will pass 'looks like diligence' | pass |
| `run.ar_ptr_frac_pred` | 0.006407238188244048 | 0.00636170402405754 | report-only | [m] the matched AR arm, run s16-ar-lr3e4: predicted against its own gold rate. The AR arm scores every position including the `<pad>` tail, so its denominator differs from the diffusion arm's and the two rates are not comparable across arms | pass |
| `run.lr6e4_epochs_per_day` | 62.16643756085879 | — | report-only | [m] the peak-LR 6e-4 arm (WR-60), run s16-scmd-lr6e4: 19 complete epochs. Reported beside the gated arm rather than gated itself — `[S16.thresholds]` pre-registers no bound for it | pass |
| `run.lr6e4_peak_vram_gb` | 10.844036608 | — | report-only | [m] the peak-LR 6e-4 arm (WR-60), run s16-scmd-lr6e4 | pass |
| `run.lr6e4_grad_norm_settled` | 41943.32532078568 | — | report-only | [m] the peak-LR 6e-4 arm (WR-60), run s16-scmd-lr6e4: R8 read on BOTH arms — `plan/P8-gate/caveats.md` §3, an ablation run only where it will pass 'looks like diligence' | pass |
| `run.lr6e4_ptr_frac_pred` | 0.004588945316264488 | 0.006216288236343462 | report-only | [m] the peak-LR 6e-4 arm (WR-60), run s16-scmd-lr6e4: predicted against its own gold rate. The AR arm scores every position including the `<pad>` tail, so its denominator differs from the diffusion arm's and the two rates are not comparable across arms | pass |
| `run.arms_matched_fields_differ` | 0 | 0 | == | the two runs that ACTUALLY happened, not the two config files — `scmd/train/run.py` says 'S16 should call it again' and until this row nothing did. Differs: nothing. Checked 11 of 18 matched fields; NOT checkable from a run's own record: ['autocast', 'compile_model', 'flex_cross_attention', 'model_tier', 'shard', 'source', 'tokenizer'] — `RunRow` stores a `config_hash` and not the config, and the checkpoint carries `TrainConfig`'s resolved view rather than `RunSpec`'s | pass |

## Open gaps

- **GAP-RUNS-001** (minor) blocks nothing — disclosed, and the gated row is unmoved — `[S16].peak_vram_gb_max = 11.533` is derived from a measurement that had no EMA, and every real run has one. The 10.485 GB micro-16 figure comes from `scmd.model.cli.throughput` (scmd/model/cli.py:330), which builds the model and a fused AdamW and no `Ema`; `scmd.train.loop.Trainer.__init__` (loop.py:673) constructs `Ema(model, decay=cfg.ema_decay)` with NO device argument, so the shadow — float64 by decision, `ema.py:83` — is a `clone()` of CUDA parameters and lands on CUDA. At pilot-40M's 47.216M parameters that is 0.378 GB of resident VRAM against 1.048 GB of headroom above the measurement: 36% of the margin, from a mechanism written down in neither the gate block nor the report it was pinned from. Predicted real peak 10.86 GB, so the row should still clear.
- **GAP-RUNS-003** (minor) blocks nothing — both arms identical — The smoke does not exercise §6's tactic-granularity masking. `configs/base.toml` declares `[objective].p_tac = 0.0` and every config inherits it, because `MdlmObjective.draw` RAISES on a non-zero `p_tac` without per-example `spans` and `scmd.data.dataset.collate` ships none (GAP-M5-007). So all three arms train token-wise. This is the feature S5 spent 3.40% of the token budget on — isolating a pre-token-final `)` moved `span_align_frac` 0.9609 -> 0.9967 — and its only consumer is the masking this run does not use.
- **GAP-RUNS-004** (major) blocks S17 conditions 1 and 3; S18's two required measurements — The training loop holds nothing out. `scmd/data/splits.py` defines all three splits and `cmd_build` writes `splits.json` beside the shard, but the shard itself is ONE — `corpus_v2/manifest.json` reads `"split": "all"` with `n_examples = 192836` — and `ShardSource.from_host` builds a `ScmdDataset` over the whole of it. `grep -n split scmd/train/run.py` returns two hits and neither is a split. So the pilot smoke, and the 100-epoch pilot pair after it, train on the test side of `file`, `temporal` and `novel_premises` alike. S6 and S8b measured zero leakage BETWEEN the splits, which is a different property and remains true; what is absent is the loop ever using them.
- **GAP-RUNS-005** (major) blocks nothing at S16 — disclosed. The outside-`BASE` class (GAP-RUNS-006) should be understood before S17 reads pass@1 as a result. — THE GOLD CONTROL DOES NOT READ 1.0, SO `run.pass1_nonzero` HAS A HARNESS CEILING AND EVERY pass@1 IN THIS PROJECT SITS UNDER IT. `s16-pass1 --gold-control` substitutes the gold proof block for the sampler; its only correct answer is 1.0, and it reads **366/400 = 0.915** over `[S16]`'s 200 `file`-test targets [m] node1 (2 draws, deterministic, so 17 distinct targets fail). It read 0/42 before the `value_sep: None` repair and 354/400 = 0.885 before `value_sep` was recovered from the source; the second fix took the whole `unexpected token ':='` class (5 targets) plus one elaboration failure, and `incorrect` fell 20 -> 8. **THE RESIDUAL IS NOT MOSTLY A HARNESS DEFECT — 13 of the 17 are the corpus, and 10 of those 13 are zero-gold-slot rows (GAP-RUNS-006).** By mechanism: **10 cite a name outside `BASE`** and **3 more do so while Lean is HAPPY** (`correct_but_inadmissible`); of 12 examined, 8 have NO record in `deps_v3` at all and carry 0 gold slots in the shard, and 3 more cite a name S3's extraction genuinely missed (`CategoryTheory.Category.assoc`, `MonoidalCategory.whiskerLeft_rightUnitor`) — R7's gap end to end, where a `simp` proof consumes constants its source never names. **2 are a case-ALTERNATIVE label expanded to its full name** (`| basic u hu =>` -> `| TopologicalSpace.GenerateOpen.basic u hu =>`, 'Invalid alternative name'), GAP-M4-001's first named defect still live after `03442e7`. **2 are elaboration** ('Fields missing: `mpr`', 'Unknown constant `MvPolynomial.R`'). SEPARATELY MEASURED, and it is the lead for the name classes: only **99 of 200 gold blocks render back to mathlib's own proof source exactly**, 0 raise, and **85 of the 101 differences are pure name QUALIFICATION** — `simp [tensorHom]` -> `simp [CategoryTheory.CartesianMonoidalCategory.ofChosenFiniteProducts.tensorHom]` — which is BY DESIGN (the eval decodes pointers to real names because it verifies in real Lean) and mostly harmless, since a fully-qualified name usually resolves from inside its own namespace. Mostly.
- **GAP-RUNS-007** (major) blocks S16's status — the stage is RED on this row and on nothing else. It does NOT fire `[S16].do_not_proceed_if`, which names the sustained quantity, measured 3.55 against 5.0. — **S16 IS RED ON `run.grad_norm_settled` — 189.499 against a bound of 5.0 [m] node1 — AND THE ROW IS NOT MEASURING THE QUANTITY ITS OWN CLAUSE NAMES.** `[S16].do_not_proceed_if` reads *'R8 fires (SUSTAINED grad norm > 5x the post-warm-up baseline, `r8_sustained_ratio_max`)'* and the threshold key carries the word. `StoreView.r8_baseline` returns the worst post-warm-up bucket MAXIMUM over the median post-warm-up bucket MEAN — a PEAK ratio, which one clipped step is enough to set — and its docstring defends that numerator on its own terms: 'R8's signature is a spike train and a ratio of two smoothed series reports 1.0 straight through an instability'. Both readings are defensible and they are not the same number. They have disagreed since before any run existed, which is what makes this a pre-existing mismatch surfaced rather than a threshold argued with after the fact. Measured over all three smoke arms, `past step 5000`, 547 buckets each [m] node1: SCMD @ 3e-4 peak **189.50** / sustained **3.55** / **0 of 547** buckets whose MEAN exceeds 5x baseline (worst bucket max 45.3668, median bucket mean 0.2394); AR @ 3e-4 peak 8.87 / sustained 1.31 / 0 of 547; SCMD @ 6e-4 peak 41943.33 / sustained **429.31** / **19 of 547**. So the sustained measure is not merely the smaller number — it separates an arm whose spikes are isolated and clipped from one that is genuinely unstable, and the isolated-spike arm is the one `configs/pilot40m.toml` runs. Read on the clause's own quantity the pre-registered `do_not_proceed_if` does NOT fire on the pilot arm: loss decreases (0.1973 final), sustained R8 is 3.55, R9 is 0.771x of gold.
- **GAP-RUNS-006** (major) blocks nothing mechanically. `[S17]`'s pass@1 should not be read as a test of C1 until this is decided, because a third of its targets do not pose C1's question. — **31.50% OF `corpus_v2` HAS NO GOLD PREMISE IN `BASE` AT ALL — 60,746 of 192,836 rows carry ZERO gold slots**, so every one of their K slots is a distractor [m] node1, one pass over the shard. That the rows EXIST is not new: S3 measured 25.8% zero-dependency proofs and `references/lean/` explains the mechanism (a `simp` proof whose source names zero premises consumes 16 constants, one an ordinary mathlib lemma — R7). What was never written down is the consequence for the gate. **C1 is 'with `BASE` given and sufficient, proving becomes selection and arrangement over a finite presented set', and on a third of the corpus there is nothing to select** — the pointer head has no correct answer, which is also the direct explanation of `ptr_frac_gold ~ 0.6%`. Worse, these rows are not simply 'provable from the ambient theory `A`': their gold proofs cite real premises anyway, so they are UNSOLVABLE-BY-CONSTRUCTION under §3's admissibility conjunct. Measured on the gold control, which is the cleanest possible probe of exactly this — the proof is right by definition, so any failure is the corpus: **zero-gold rows 53/63 = 0.8413 against has-gold rows 130/137 = 0.9489**, a 10.8-point gap, and 10 of the 17 failing targets are zero-gold. Sufficiency was measured 1.0 at S6/S8b and remains true as defined ('every resolved dep is in `BASE`'); a row whose resolved dep set is EMPTY is vacuously sufficient and is not. The probe's own draw is 63/200 = 0.3150, matching the corpus rate exactly, so the draw is representative and `[S17]`'s FULL eval will inherit the same third.
- **GAP-M3-004** (major) blocks nothing — R10's `<pad>` exclusion keyed off the SAMPLED token rather than the argmax, contradicting `scmd/model/sample.py`'s own stated rule ('a masked position whose ARGMAX is `<pad>` does not compete in the ranking', module docstring line 19). At `temperature = 0` the two tensors are identical, which is the only regime the suite exercised — `SamplerConfig` defaults to 0.0 and `[S10]`'s overfit gate runs there. Above zero they diverge, and §9 draws every candidate at 0.7 because `EvalProtocol.__post_init__` refuses `n > 1` at temperature 0. Measured on the pilot checkpoint [m] node1: the argmax is `<pad>` at 1.0000 of masked tail positions with p50 P(pad) 0.9994, so a tail position becomes rankable exactly on the ~1.5e-3 of draws that leak — and because every non-leaking tail position is held at -inf, those leaks are the ONLY rankable positions left and win the slots. Over ~12,000 draws that is 18.2 expected leaks (predicted 18.2-22.9, observed 20.9), each permanent because the process is absorbing, each dragging ~15 further tokens the model then genuinely wants given the corrupted context: 326.3 predicted tokens against a gold 10.6, 31x over, 314.84 junk per example, 96.6% of emitted tokens not gold content. `references/notes/kim2025rainbowpadding.md` predicted this in writing on 2026-08-03 and asked for exactly this measurement.

## Gaps closed at this stage

- **GAP-RUNS-002** (minor) — GAP-M5-011 (S12): `supervise.loader_workers` and `loader_cpus` are declared in every config and acted on by nothing, and `Runner.fit` calls the batch source synchronously inside the optimizer step. Measured on node1 at S16's pre-flight, which is the measurement that gap asked for: assembly cost 42.68 ms median per 16-example micro-batch against a GPU step of 115.81 ms — 36.9% of the step, and 2.5x the 16.87 ms budget before `[S16].epochs_per_day` leaves its +/-15% band. Projected `epochs_per_day` 45.23 against a floor of 54.03: the smoke would have landed RED on a correct threshold after 22.8 h of GPU.
  - closed by: —

## Do not proceed if

> Loss is not decreasing by epoch 5; or R8 fires (sustained grad norm > 5x the post-warm-up baseline,
> `r8_sustained_ratio_max`) — fix it before spending 1.57 DAYS on the pilot (this clause has been
> re-pinned twice and the blocks below carry both: "21.5 h" was the `Lp = 32` figure, 2.38 days the
> unoptimised `Lp = 80` one, and 1.57 days is the adopted stack at 63.57 epochs/day); or R9 fires
> (pointer emission collapsed to ~0 or ~100%).

## Tier budget violations

- lean: 953.6s > 720s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
