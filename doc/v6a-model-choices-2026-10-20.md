# V6a: the fourteen choices that determine the model

*Report, 2026-10-20, written on node1. It is decision support for the maintainer before generation 1 is
settled. It does not move a `config/gates.toml` threshold, edit an `[m]` figure, re-open a ruling or emit a
stage report.*

## Snapshot

| item | state at writing |
|---|---|
| code and records | `v6/gen1` @ `ae91ddb` (`~/LeanDLLM-v6`). WP-K is merged (`0522774`): R9's H = 2,048, A8's config, A1b's instrument, R1's verifier default |
| A6's data half | merged at `ae91ddb` (18:45Z): phase 1 done, \|D\| = 2,048 provisional, and Q5 blocks A6 (§II.4) |
| orchestrator register | `d677b02` |
| release | `v6a-59a84fd0825ec6e1` |
| fitted-id encode view `v6a-ml-cst2k-encode` | rows pass finished: 554,686 emitted at row 980,000 of 981,826. Its universe pass was at 200,000 of 526,401 at 19:00Z |
| not yet run | the view's `splits`, `cores`, `audit`, `probes` and `shape` steps, and the tokenizer `measure`. Every figure they will produce is marked **owed** |

## Marks and paths

**Marks.**
- `[m]`: measured; the artifact is named.
- `[d]`: derived; the derivation is shown or cited.
- `[prop]`: proposed, not ruled.
- `[r date]`: ruled by the maintainer on that date.

**Paths.** Code paths are relative to `~/LeanDLLM-v6` at `ae91ddb`. The A6 merge after `0522774` changed no line this report cites except REC's line 29. Abbreviations:

| short | path |
|---|---|
| `REC` | `doc/v6-gen1-implementation-2026-10-19.md` |
| `DECK` | `~/Dropbox/LeanDLLM-literature/scmd-v6beta-arms-2026-10-19-r5.md`; its `-r5-CHANGES.md`, `-r4-CHANGES.md` and `-r3-review.md` sit beside it |
| `VB` | `doc/v6-view-build-2026-10-19.md` |
| `LOGS` | `/data/scmd/scratch/v6/view/logs/` |
| `REG` | `plan/EXPERIMENTS.md`, v6 block X-080…X-089 |
| `OREG` | the orchestrator's `plan/EXPERIMENTS.md` (this branch), X-064…X-079 |
| `TR` | `~/Dropbox/LeanDLLM-literature/scmd-v5e-training-review-2026-10-18.md` |
| `PM` | `doc/v5e-postmortem-2026-10-12.md` @ `d154bab` |
| `G5` | `doc/v5e-review-2026-10-05.md` @ `631dd72` |

Documents cited with an `@ ref` live on another branch: `git -C ~/LeanDLLM show <ref>:<path>`.

**How to answer.**
- Every open decision is numbered **MC-01 … MC-15**. §8 collects them with lettered options.
- Answer in text, e.g. "MC-06 B".
- An item marked RULED is reported here, not re-opened.

---

## The lens: when a choice locks in, and what changing it costs

| locks at | choices | cost to change afterwards |
|---|---|---|
| **view build** | vocabulary and word floor; Lt/Ly refusals; cutoff and companions (depth); distractor draw; slot segment boundaries; core list | A new encode view. The rows pass alone took **15.3 h** this time against **3.3 h** for the base view [m] (`LOGS/pipeline.log`; `build-encode` from 02:16:53Z to row 980,000 at 17:37:47Z). Then splits, cores, audit and a new `view_id` |
| **trunk launch** | geometry (layers, width, H, core); peak LR; warmup; β1/β2; batch; weight decay; objective; data, subset or curriculum | A new 3× trunk of 756,900 steps: about 6–8 card-days at v5e's step time (r4), and about 1.3× that at v6's slot mix [d, §II.1] |
| **branch** | cooldown fraction and shape; floor LR; cooldown β2; read point | Only the cooldown steps, 16,820–50,460 ≈ 0.2–0.6 card-day [d]. `BRANCH_ALLOWED` (`scmd/train/ckpt.py:705`) admits exactly these keys behind an LR-prefix check. Peak LR, warmup, seed, batch, data and objective stay refused |
| **draw** | sampler; steps; temperature; pointer knobs; tree print policy; verifier policy | No training. An arm's whole l1seq draw budget (160 draws on mathlib at the 1× and 3× endpoints, 32 per other slice at 3×) is about 408k candidates ≈ 61–87 h ≈ 2.5–3.6 card-days [d] (DECK slide 2, "Draw budget"). One 1× read on mathlib alone is about 160k candidates ≈ 1.0–1.4 card-days |

Eight of the fourteen choices are ruled outright. Four more are ruled in their main part but carry a provisional detail: I.1's cooldown fraction, II.1's and II.2's lengths, and II.4's channel. Two, the batch and β2/warmup, were never decided. The open items fall into three groups:

1. **Values never decided, pinned only by a default:** β2 and warmup, and the batch.
2. **Geometry measured only on the stand-in view:** Lt, Ly, Lp and the slot rule. All of these lock at the view build that is finishing now.
3. **Protocol details of the reads:** sampler `steps`, draws per slice, the in-loop eval sample, and the knob values of the pointer diagnosis.

---

## §0 · The fourteen choices on one page

| # | choice | v6 pin | status | locks at | evidence that matters most | recommendation |
|---|---|---|---|---|---|---|
| I.1 | LR schedule | WSD trunk of 756,900 steps, 3e-4 → 3e-5, linear decay over the last 6.67%; 1× read = branch 235,480 → 252,300 | shape and budget RULED [r 10-19 D9]; peak and floor stated, not ruled; the 6.67% never measured | trunk; cooldown at branch | X-056 (corpus_v2): WSD vs cosine pass@32 **+0.0244 [+0.0027, +0.0452]**, cooldown alone **+0.0352**. The tested cooldown was 20% | keep WSD. **MC-01**: an equal-length 1× cooldown (20%, branch at 201,840) |
| I.2 | epochs | 3× = 756,900 steps, read at 1× = 252,300; `epochs = 73` is a placeholder | RULED [r 10-19 D9] | trunk | v5e did not overfit at 100 epochs. On v6, 1× ≈ **29** and 3× ≈ **88** epochs [d] | keep; re-derive `epochs` (≈ 88) and `n_examples` from the encode view |
| I.3 | curriculum / subset | A0: six families, Definitions train-only; A1: mathlib+Init+Std; A1b: A1-sized subsample; A8: Init+Std → +mathlib → +FLT/NS | RULED [r 10-19, R2, R3, R12] | trunk | union-key read noise sd 0.103%; P2M is 59.6% of the deck tally | keep. **MC-03**: the in-loop eval draws 1,000 rows in total, not the 1,000 per slice that was designed and priced |
| I.4 | batch | 8 × 8 = 64; `k_bucket` + `len_bucket` | inherited, never swept | trunk | gradient-noise scale 1,078–3,160 (v2); v6's K = 128 share is 53.6% | **MC-04**: keep 64; full-shape pre-flight per card type |
| I.5 | warmup (+β2) | 2,000 linear; β2 = 0.95 as a **silent default** | NOT RULED | trunk | 8 epochs: β2 0.999 wins (3/3 seeds). 100 epochs: β2 0.999 is worse on loss and ties on pass@32 | **MC-05**: keep 0.95 / 2,000 and record it |
| II.1 | encoder | 2 layers, d 512; Lt 1,024; Lp 256 cut mid-segment; k_max 128; 500 shown core rows; H 2,048 | 2+9 RULED [r 10-05]; Lt/Lp/K PROVISIONAL; H RULED [R9] | trunk / view / collate | Lt refuses **6.27%** of rows [m]. K = 128 share 53.6% vs 22.7% → **≈ 1.3× step** [d]. r5: 16.1% of slot tokens lost on v5e | **MC-06**: slot rule (whole segments, Lp by r5's rule; expect ≥ 1,024). **MC-07**: accept Lt/Ly. **MC-08**: keep 2+9 |
| II.2 | decoder | 9 layers; Ly 512; joint softmax over 3,060 + 128 pointers; eos; pad_weight 0.1 | 9 layers and eos RULED [r 10-05, 10-07]; Ly 512 PROVISIONAL | trunk / view | Ly refuses **3.36%** of rows [m]; l1seq steps must be ≥ Ly | keep Ly 512 (MC-07) |
| II.3 | vocabulary | cst2k_v6: V 2,560 = 2,257 base (floor 20) + 303 merges; V_out 3,060 | RULED [r 10-19] | view | floor 20 refuses 1.26% of train proofs; templates 398 → 154; compression owed | keep. **MC-09**: what to do if Init/Std coverage is below 0.98 |
| II.4 | graph / GNN / tokenizer | no graph channel: pointers, anchored index tokens, 500 static core rows; `binder_links` stored, unused by A0 | A6 is the representation arm [r 10-19 (10)/D4]; its design R5–R7 [r 10-20]; A6's Q5 open | trunk + A6's view | graph channels null on pilot-scale pass@32 ([S34] pilot arms, [S35]) | **MC-10**: no GNN in gen-1 |
| III.1 | ancestor depth | SYM-total@64 + F, depth-1 references, companions (equations, ctors ≤ 8) | RULED [r 10-04] | view | `none_deep` loss = `none` ± 0.3%, at ~70% delivery; its pass@32 lands ~Wed 21 | **MC-11**: keep depth 1; read [S43h] arm 3 first |
| III.2 | static vs dynamic ambient | ambient500, static, shown | RULED [r 10-10, 10-19]; A6 dynamic [R5] | view (cores) + trunk | hidden cores −0.023/−0.025 ([S43f]); shown cores ≈ none ([S43h]) | keep; commit `ambient500.json` |
| III.3 | confounder count | max(8, \|G\|) popularity-matched distractors, plus up to 64 context rows (SYM-total@64); k_max 128 caps the total | RULED [r 10-04/05; tell ≤ 0.60] | view / assembly | v6 slots per load 67 / 104 vs 50 / 74 on v5e; tell not yet measured on v6 | **MC-12**: keep; gate the launch on the v6 tell |
| IV.1 | tree vs sequential | A0 flat; A4 tree (X-082), CODE PARTIAL | RULED [r 10-13; A4 read by gold length] | trunk + A4's view | sequential commitment cuts syntax failures 77–81%; K7 never drawn | **MC-13**: build the K7/K8 launcher; pin `sequential` |
| IV.2 | sampler | l1seq (l1, take 1, early exit, T 0.7); **`steps` unpinned** | RULED primary [r 10-19] | draw | l1seq complement pass@32 **0.2254** vs parallel **0.1025** | **MC-14**: steps 512, 64 draws on other slices. **MC-15**: pre-register the knob values |

## §0b · What blocks the A1 and A0 launches, in order

1. **MC-05, β2 and warmup.** These are trunk choices, and today they are silent defaults. A decision recorded in the launch commit costs nothing; discovering it later costs a trunk.
2. **MC-06, the slot rule.** r5 proposed it and nobody ruled it. It is not built: `scmd/data/view/assemble2.py:662` still cuts `toks[:lp]`, and the encode view is building under that behaviour.
   - The fitted-id slot curve comes free with the encode view's `shape` step (owed). Read it, then rule.
   - Option B of MC-06 needs no rebuild.
3. **MC-07, the Lt/Ly refusals.** 9.63% of otherwise admissible rows are refused [m]. Accept this, or rebuild (≥ 15 h).
   - The breakdown by family and slice comes with `splits-encode` (owed).
4. **Mechanical items, all planned by the configs' own comments.** None is a decision:
   - commit `ambient500.json`;
   - re-pin `view_id`, `n_examples` and `epochs` (≈ 88, not 73);
   - re-pin A1b's `n` on the encode view;
   - run a full-shape pre-flight per card type (ms/step and VRAM at v6's K mix and the chosen Lp), which re-prices every per-arm day figure.
5. **Before the first draw: MC-14.** Pin sampler `steps` and the per-slice draw counts in the [S50] block before it is signed.

---

## §1 · Training hyperparameters

### I.1 Learning-rate schedule

**Pinned.**
- `configs/pilot40m-v6.toml` `[optim]`: AdamW, peak 3e-4, floor 3e-5, linear warmup of 2,000 steps, `schedule_shape = "wsd"`, `schedule_total_steps = 756900`, `decay_frac = 0.0666667`, and `decay_shape` left at its default `"linear"` (`scmd/train/run.py:228`).
- The peak is held to step 706,440. A linear decay over the last 50,460 steps then reaches the floor at 756,900.
- **The 1× read is a branch.** It uses the arm's own config with `--set optim.schedule_total_steps=252300`, plus `--branch-from <trunk>/step_000235480 --stop-at-step 252300`.
  - The decay fraction is held: 16,820 / 252,300 = 50,460 / 756,900.
  - So the 1× cooldown is 16,820 steps (REC §WP-G).
- A8's branch has been admissible since `957de53`. Before that, `check_curriculum` refused it (REC §WP-K).

**Why it is this.**
- Cosine 3e-4 → 3e-5 is §8.1's schedule, inherited through `configs/base.toml`.
- The maintainer ruled the WSD trunk plus branch for every arm on 2026-10-19. D9 (r3-review:124) reads: "Not overfitting is a signal to train longer. A0 as written is not well designed: long training for ALL arms, with compute-fairness recovered by comparing the matched-budget checkpoint (252,300 steps, kept anyway)." r3-review F4 had shown that a WSD branch compares only against a WSD control.
- The 6.67% came from r3's A7 sketch ("~50k-step cooldown") with no derivation. 50,460 = 0.2 × 252,300 [d], which is X-029's 20-epoch cooldown expressed in steps of the v5e budget.

**Measured.** X-029 and X-056 are corpus_v2 pilot-40M at β2 0.999: the WSD arm ran 263,800 steps with `decay_frac` 0.2, the ep50 arm 131,900 steps. [S37] is an 8-epoch screen. None of it is at v5e or v6 geometry.

*X-029, held-out loss* (`doc/x029-wsd-review-2026-09-24.md` @ `66eab11` §1–2) [m]:
- WSD sits −0.014882 below cosine at epoch 100.
- The two control seeds are 0.004778 apart, so this is about 3 seed sd.
- The cooldown raises held-out loss by +0.009417 (e80 → e100) while pointer top-1 rises.

*X-056, verified pass@32 on the heldout600 complement* (n = 502, declared resolution 0.021):
- The validity re-draw was 4,096 / 4,096 identical.
- C3, WSD vs cosine at e100: **+0.0244 [+0.0027, +0.0452]** [m].
- C6, WSD's cooldown alone (e80 → e100): **+0.0352 [+0.0186, +0.0535]**, pass@1 +0.0155 [m].
- M2, what the cooldown memorises on train400: +0.0605 [m].
- Source: `/data/scmd/data/sched_passk_v1/pairs/{C3,C6,M2}.json`.
- C3 and C6 both broke X-056's own pre-registered "within floor" prediction.
- **No committed document reads X-056.** The r3 review and the r4 and r5 decks cite neither X-029 nor X-056 (0 occurrences each). The evidence for the ruled schedule exists but is not attached to it.

*Peak LR:*
- [S37]'s 8-epoch screen: 1e-4, 6e-4 and 1e-3 are all worse than 3e-4 on all three seeds (ΔNELBO +0.0040 … +0.0257) [m] (`configs/pilot40m-tuned.toml:8-18`).
- X-030 (1e-4 over 100 epochs): C5 −0.0118 [−0.0328, +0.0082], within the floor [m].

*The lesson to carry forward:* loss and proofs disagree about the cooldown. In C6, loss goes up and pass@32 goes up. Cooldown variants must therefore be read by draws, never by loss.

**Ruled.**
- WSD trunk plus 1× branch for every arm [r 2026-10-19, D9].
- `--branch-from` [r 2026-10-19 (7)].
- Peak and floor: DECK slide 2 lists them as "Unchanged, stated". That is stated, not ruled.

**Open.**
- *The 6.67% has never been measured.* The in-house evidence is at 20%.
- *The two reads differ in two things.* The 1× and 3× reads differ in plateau length, which is D9's budget question. They also differ in cooldown length: 16,820 steps against 50,460.
- *Untested but branch-admissible:* decay shape (linear vs 1−sqrt, `hagele2024cooldown`), floor (3e-5 vs decay to zero, `bergsma2025d2z`) and cooldown β2 (`dremov2025cooldown`). Each of these can be added later off any arm's trunk.

**Recommendation.**
- Keep WSD, and attach X-029/X-056 to the ruling as its evidence.
- **MC-01 B:** give the 1× read the cooldown this project has measured, 50,460 steps (20%).
  - It branches at 201,840 = 24 × 8,410, which is a checkpoint step by construction (`cooldown_recipe(201840, 50460)` gives `decay_frac` 0.2 exactly).
  - The 1× and 3× reads then differ only in plateau length.
  - Cost: +33,640 branch steps per arm ≈ 0.35–0.45 card-day [d], at r4's 6–8 card-days per 756,900 steps × 1.3 for v6's slot mix.
- **MC-02 A:** keep linear decay to 3e-5 for gen-1, and screen shape, floor and cooldown β2 later as A0 branches.

**Settled by.**
- X-081 (A0) at both endpoints.
- The gen-2 budget rule (DECK slide 9): if the mathlib min-val step falls past 252,300 AND 3× beats 1× on A0, gen-2 budgets at 3×.

### I.2 Number of epochs / total steps

**Pinned.**
- `schedule_total_steps = 756900`.
- `run.epochs = 73` (`configs/pilot40m-v6.toml:40`), computed from the placeholder `n_examples = 665003`:
  - that placeholder is r3-review F5's six-family tally;
  - 10,391 steps/epoch × 73 = 758,543 ≥ 756,900.
- The run stops at `--stop-at-step 756900`.
- `[ckpt] every_steps = 8410, keep_all = true` gives 90 checkpoints, all kept.
- A1 and A1b keep A0's budget units, so `data.n_examples` is the view's full trainable count (REC §WP-G).

**Why it is this.** v5e ran 100 epochs × 2,523 steps = 252,300 (`configs/pilot40m-v5e.toml`). D9 made every arm 3×.

**What the budget means in epochs on v6** [d].

*Rows:*
- The base view closed at 615,158 examples (`LOGS/build-base.log`, 20:11:17Z).
- At the same row (980,000), the encode view's emitted count plus its two geometry refusals equals the base view's emitted count exactly: 554,686 + 38,487 + 20,621 = 613,794 [m].
- So the encode view will close near **556k**. Less the five held-out slices (4,021 rows on the stand-in), about **552k train-side**.

*Steps and epochs:*
- About 8,625 steps per epoch.
- **1× ≈ 29 epochs; 3× ≈ 88 epochs; `epochs` must be ≈ 88.**

*Compared with v5e:*
- v5e's endpoint saw each of its 161,461 rows 100 times.
- On v6, the 3× endpoint approaches v5e's repetition (≈ 88 passes against 100). The 1× read matches v5e's steps × batch, which D9 calls compute-fairness; in FLOPs a v6 step is ≈ 1.3× v5e's (§II.1).
- A1 runs about 71 passes over its rows at 1× and about 213 at 3×, on the stand-in's 226,829 A1 rows (REC §WP-G). That is beyond anything measured here.

*`epochs = 73` is too few under every count on the table:*
- the stand-in's 628,778 trainable rows need 78 (9,825 steps per epoch);
- the encode view's count needs ≈ 88.
- A run launched at 73 would stop at about 717,225 steps (stand-in) or about 630k steps (encode view). On the stand-in that is mid-cooldown, since the decay starts at 706,440. At the encode view's count it never reaches the cooldown at all.
- The config header already says `epochs` is re-derived in the launch commit. The only guard is a test (`tests/unit/test_train_v6_configs.py`); `RunSpec` checks warmup, not this.

**Measured.**

*v5e did not overfit:*
- The held-out argmin is at epochs 90–100 on every run (TR §0; for [S43f] alone, 90–95: `doc/s43f-report-2026-10-10.md` @ `b42e920`). `none` s1 reads 0.18903 at e95, and e100 is within 0.0004 of it [m].
- Seen/unseen content loss: 1.01× at e10, 1.17× at e100, and still improving on unseen rows at the last epoch [m] (TR §0).
- pass@32 (parallel) by epoch, e16 / e50 / e100: `none` s1 .019 / .063 / .102; s2 .028 / .069 / .110 [m] (PM).

*Counter-evidence (corpus_v2):*
- At 50 vs 100 epochs, both annealed, C1 is +0.0048 [−0.0151, +0.0241] [m] (X-056 C1).
- The epoch-50 v5e reading behind D9 sat mid-cosine (η ≈ 1.67e-4) [d], and C6 prices a cooldown alone at about +0.035.
- So "+0.040 from epoch 50" mixes annealing with budget. The 1×/3× design separates the two.

*Literature:* `prabhudesai2025diffusion` gives R_D* ≈ 513 for diffusion against 31.93 for AR (`muennighoff2023scaling` fitted 15.4). Its note's "100 epochs is near-fresh" is an extrapolation from natural language, which C2 has not yet tested on Lean.

**Ruled.** D9 [r 2026-10-19].

**Open.** Nothing beyond the mechanical re-derivation. The 1× vs 3× answer is what A0 measures.

**Recommendation.** Keep. Re-derive `epochs` / `n_examples` / `view_id` from the encode view's `splits.json` in the launch commit. Have the pre-launch check refuse `epochs × steps_per_epoch < schedule_total_steps`; one line, and it closes the trap above.

### I.3 Curriculum / corpus subset

**Pinned.**

*A0 (X-081):*
- The six families of the release (P2M/FLT, Mathlib, NS, Init, Std, Euler), plus Definitions (train-only, R3).
- Text `ok` only.
- Excluded:
  - `flags.private` (155,341 rows, 150,630 of them P2M);
  - the 20,291-row `UNCERTIFIED.jsonl` (refused 14,601 here as `filter:uncertified`);
  - `Theorems.*` stubs (29,512);
  - 17 unjudged rows;
  - P2M duplicates (48,225 refused).
  - Counts [m]: 150,630 from DECK slide 2; 20,291 from VB §1; the rest from `LOGS/build-base.log`'s final record.
- Split: `"mathlib,p2m,ns_euler,init,std"`. A row trains iff it is train-side in all five slices, with alpha-twin exclusion against all train rows.

*The mix* (DECK's six-family tally, before every view-build refusal) [d]:

| family | rows | share |
|---|---:|---:|
| P2M | 396,650 | 59.6% |
| Mathlib | 186,422 | 28.0% |
| NS | 26,896 | |
| Init | 23,513 | |
| Std | 20,537 | |
| Euler | 10,985 | |

On the stand-in, after refusals, P2M is 346,969 of 614,635 = 56.5% (VB:51-53). The encode view's own mix is **owed** (`splits-encode`).

*A1 (X-080):*
- `data.train_families = ["mathlib","init","std"]`. It acts on the index stream only.
- The view, distractor pool, slices and eval are A0's, bit for bit (REC §WP-G).

*A1b (X-088):*
- `data.train_subsample = {n, seed}`: A0's population subsampled to A1's count.
- `n = 226829` is the stand-in's figure and must be re-pinned (`8400fc8`).

*A8 (X-084):* `configs/pilot40m-v6-curriculum.toml` (`957de53`).
- **Phases (cumulative):**
  1. Init + Std.
  2. + Mathlib, at floor 5,046 / cap 25,230.
  3. + FLT (P2M, Definitions, Theorems) + NS/Euler, at floor 50,460 / cap 126,150.
- **Advance rule:** advance when three consecutive reads fail to improve the phase's best **union** `heldout_content_loss` by 0.75% relative.
- **Eval cadence:** in-loop eval every 1,000 steps, against A0's 5,000. That is about 757 reads ≈ 25 h over the trunk, or 13–18% of wall-clock (REC §WP-K), priced at ~2 min per read for 1,000 rows per slice. The loop as coded draws 1,000 rows in total, about a fifth of that (MC-03).

**Why it is this.**
- Rounds 1–2, 2026-10-19: private rows out; stubs and unjudged rows skipped; `[curriculum]` authorised.
- 2026-10-20: R2 (the A8 rule), R3 (Definitions in), R12 (A1b runs on idle cards only).

**Measured.**
- Union content-key noise per read: sd 0.103%, max blip +0.129%. These are report-only figures (`doc/v6-loss-thresholds-2026-10-19.md`; 150 rows × 5 epoch checkpoints of v5e `none` s1, n = 4 changes). So 0.75% is 7.3 sd [d].
- Phase 1 puts the peak LR on about 44k rows (Init + Std). The deck names this and accepts it (ruling (13)).

**Open.**

**MC-03, the in-loop eval sample.**
- `[eval] limit = 1000, stratified = true` spreads **1,000 rows in total** over the five slices by largest remainder (`scmd/eval/heldout.py:274`).
- On the stand-in's slice sizes (978 / 744 / 253 / 1,039 / 1,007), that is about **243 / 185 / 63 / 258 / 251 rows** [d].
- What was designed and priced is 1,000 rows **per slice**:
  - `configs/pilot40m-v6.toml:85` ("1,000 rows drawn per slice");
  - A8's header (`:33`);
  - DECK slide 2: "`limit` / `draws`: 1,000 rows per slice", and "one read ≈ 2 min at 5 slices × 1,000 rows × 4 draws … ≈ 3% of wall-clock".
- **The union key is unaffected.** R2's trigger reads it.
- **Everything per slice is affected.**
  - DECK's 1% overfit rule is defined per slice: "a slice's `heldout_content_loss` … ≥ 1% for 3 consecutive reads".
  - DECK pre-registers the per-slice curves (slide 4): 'A0's curves are the generation's first answer to "where does a sound corpus turn"'.
  - On a ~80-row slice, 0.5% is 1.5–2.7 sd, and 1% clears 5 sd on only one slice of two (REC decision 7). The NS/Euler slice would be read on 63 rows.

**Recommendation.** **MC-03 B:**
- Give the loop the design it was priced at: set `[eval] limit` at or above the five slices' total. `stratified_limits` then takes every held-out row, 978 / 744 / 253 / 1,039 / 1,007 on the stand-in (about 4k per read).
- Cost at DECK's ~2 min per read: about 5 h (~3%) over A0's trunk at 5,000-step reads, and about 25 h over A8's at 1,000-step reads. That is the price A8's config already accepted. Both figures are DECK's estimate, not a measurement.
- `keep_all` keeps every checkpoint, so per-slice curves can still be recomputed offline at full size if a read is ever in doubt.

### I.4 Batch size

**Pinned.**
- micro 8 × accumulation 8 = 64 examples per step.
- `k_bucket`: one K per micro-batch, over {16, 32, 64, 128}.
- `len_bucket`: power-of-two canvases, trimmed per stream: target [32, 1,024], proof [16, 512], slot [16, Lp] (`scmd/train/v5e.py:542-544`).

**Why it is this.**
- The effective 64 is §8.1's.
- The 8 × 8 split is v5e's, chosen for 16 GB cards: 7.40 GB peak at K = 128 on an RTX 5080 [m] (`configs/pilot40m-v5e.toml`).
- Nothing was ruled for v6.

**Measured.**
- **Tokens per step:** 256,629 for v5e `none` against 502,810 for `none_deep` [m] (`scmd-s43h-curves-2026-10-17.html`, epochs 11–20).
- **Content weight per step:** 0.53 for a 16-position canvas, against 0.14–0.67 for a 512-position one [m/d] (TR D0). This is the length tilt A2 addresses.
- **Gradient-noise scale** on the corpus_v2 control: B_simple 1,078–3,160 examples (content 372–1,272; pointer 116–934) [m] (`/data/scmd/data/grad_diag/s37-v2-control/`, report-only). The batch of 64 is 17–49× below it: 6–20× below the content class, 2–15× below the pointer class.
- **What v6 changes is memory, not the step count:**
  - H = 2,048;
  - a K = 128 share of 53.6% against 22.7% (§II.1);
  - if MC-06 raises Lp, 1.11–1.39× the encoder tokens [d].
- No full-shape v6 pre-flight is recorded.

**Open.** The batch was never swept. X-012's `batch_x4_malladi` never ran.

**Recommendation.** **MC-04 A:**
- Keep 64.
- Run a full-shape v6 pre-flight per card type (4090 and 5080: ms/step, peak VRAM at K = 128 × the chosen Lp) before placement. micro/accum may then differ per card without changing the run.
- A batch arm would be a new trunk. It would also move the LR/step relation that A1's bridge to v5e assumes.

### I.5 Warmup, and β2, which decides what the warmup means

**Pinned.**
- `warmup_steps = 2000`, linear.
- **β = (0.9, 0.95) by default** (`_OPTIONAL_DEFAULTS`, `scmd/train/run.py:221-222`). No v5e or v6 config sets β.

**Why it is this.**
- §8.1.
- `ma2021warmup`'s 2/(1−β2) gives 40 steps at β2 0.95 and 2,000 at 0.999. The shipped pair is neither corner. `configs/pilot40m-tuned.toml` calls this, in capitals, a 50× inconsistency "THE PROJECT HAS SHIPPED SINCE S9".

**Measured.**

*[S37]'s 2 × 2 at 8 epochs, three seeds* [m] (`configs/pilot40m-tuned.toml:8-27`):

| arm | ΔNELBO | read |
|---|---|---|
| warmup 2,000, β2 0.999 | −0.027267, all three seeds negative | **taken** |
| warmup 40, β2 0.999 | −0.021196 | |
| warmup 40, β2 0.95 | mixed | null |

*At 100 epochs on corpus_v2 the ranking inverts:*
- Held-out Δ (β2 0.999 − 0.95): −0.023 at e10, −0.015 at e50, **+0.017 at e100**. β2 0.95 keeps improving from e50 to e100 [m] (`doc/lr-review-2026-09-20.md` §6).
- On proofs at e100: pass@32 −0.0010 (SE 0.0100), a tie. On train400: +0.0582, so 0.999 memorises more [m] (X-029 review §4).

*So the [S37] promotion never reached v5e or v6.* It was made on 8-epoch loss, and both ship the 0.95 default. The DECK lists β "(0.9, 0.95)" under "Unchanged, stated".

**Ruled.** Nothing. R1–R12, rounds 1–3 and D1–D9 were searched.

**Recommendation.** **MC-05 A:**
- Keep β2 0.95 with warmup 2,000 for gen-1, and **record it as a decision** in the launch commit. Reasons:
  - the 100-epoch evidence favours 0.95 on loss and ties on proofs;
  - warmup length is a null at 0.95;
  - A1's bridge needs v5e's optimiser.
- A higher β2 during the decay only (`cooldown_beta2`, `dremov2025cooldown`) is branch-admissible, so it can be tried later off A0's trunk.

---

## §2 · Model geometry

### II.1 Encoder

**Pinned.**
- `PILOT_V6` = `PILOT_V5E` + `n_core = 500`, `core_shown`, `index_pool = 2048` (`scmd/model/scmd.py`; R9 in `7d5b0f0`).
- **Shape:** d 512, 8 heads of 64, FFN 4× GELU without bias, pre-LN. **2 encoder layers**: one shared set encoder, run on the target and on each slot alone (`scmd/model/encoder.py:1-15`).
- **Lengths:** Lt 1,024; Lp 256; k_max 128, in buckets 16 / 32 / 64 / 128.
- **Slot handling:**
  - `slot_pack`: power-of-two widths from 16 to Lp, with compacted memory.
  - `pool_own`: the pointer key is the mean over the slot's own statement.
  - Anchor `late`; an 11-row role table.
- **View spec:** `config/views/v6a-ml-cst2k-encode.toml:21-35`. It keeps `index_pool = 1024` (`:33`) because that value is in the view_id; the contract admits the model's 2,048 ≥ 1,024.
- **Parameters:** the encoder is 6,295,552, 13.0% of 48,268,801 [d] (Appendix A).

**Why it is this.**

*The v5e geometry review* (G5):
- §5 set **Lt 1,024**. Fitted term targets were 147 / 622 / 1,732 (p50 / p90 / p99), and Lt 256 refused 31%.
- §5 set **Lp 256 with packing**: 99.7% of own statements and 93.9% of companion sets fit whole, counted per universe entry.
- §6 derived [d], from a FLOP model, a decoder layer at 13.9 GFLOP per example against 72.7 for an encoder layer: "5.2× cheaper".
- §8 records the ruling of 2026-10-05: "the decoder gets the depth", so **2+9**.

*Later additions:* option C (2026-10-19) added the shown core; R9 (2026-10-20) set H = 2,048.

**Measured on v6.**

*Lt: the refusals fall on term-rendered statements.*
- The encode view refuses `target_over_lt` on **38,487 of the 613,794** rows that pass every other filter: **6.27%** [m] (`LOGS/build-encode.log` vs `build-base.log` at row 980,000).
- About 28% of targets and 27% of universe statements are **term-rendered**, and they are about 10× longer than printed ones at the median [m] (`LOGS/shape-standin.json`, base symbols):

  | statements | n | median | p99 |
  |---|---:|---:|---:|
  | printed targets | 456,926 | 96 | 487 |
  | term-rendered targets | 175,873 | 998 | 23,786 |
  | printed universe slots | 508,866 | 115 | |
  | term-rendered universe slots | 185,692 | 1,015 | |

- Printed targets almost never reach Lt (p99 487 base symbols). **The refusals fall on term-rendered targets: roughly 22% of them** [d], if all of them are term-rendered.
- Which families those are is owed (a join on the encode view's refusal records).

*K mix: v6 is more encoder-heavy than v5e.* Measured on the stand-in, 2,048 loads, identical for `ambient500` and `none` [m] (`LOGS/shape-standin.json`; G5 §5):

| | K16 | K32 | K64 | K128 | slots per load (p50 / p90) |
|---|---:|---:|---:|---:|---|
| v6 stand-in | 0.05% | 8.7% | 37.7% | 53.6% | 67 / 104 |
| v5e | 0.9% | 16.9% | 59.5% | 22.7% | 50 / 74 |

- At v5e's per-K micro timings (20.9 / 35.4 / 77.9 / 154.7 ms, G5 §10), that mix costs **≈ 1.32× v5e's step** [d]. r4's 6–8 days per arm does not include it.

*Lp: v6's slots are longer than v5e's.*
- In base symbols, the drawn slots of 2,048 loads are 122 / 755 / 2,691 at p50 / p90 / p99, and **26.8%** of them exceed 256 [m] (`LOGS/shape-standin.json` `assembled_slot_len`).
- At v5e's fitted/base ratios (0.36 for term streams, 0.86 for proofs; G5 §5), that is 44–105 / 272–649 / 969–2,314 fitted tokens [d]. That is above v5e's drawn slots of 46 / 211 / 558 (r5 [m]) at p90 and p99; at the median it is not established.
- The fitted-id curve on v6 is **owed** (`shape-encode`).

*r5 on v5e, the treatment-delivery finding* [m] (DECK-r5-CHANGES; `/data/scmd/scratch/slot-trunc-2026-10-19/`):

| at Lp 256 | base view | deep view |
|---|---|---|
| slot tokens lost | **16.1%** | **30.2%** |
| examples with ≥ 1 cut slot | 81.0% | 94.65% |
| gold own statements cut | 1.21% | 1.21% |

- Slot tokens lost at larger Lp (base / deep): Lp 512 → 6.9% / 12.4%; Lp 1,024 → 3.1% / 3.3%.
- Encoder-token cost under `slot_pack` at Lp 512: 1.11× / 1.26× [d].

*H:* overflow at 1,024 is 0.34% of loads (0.68% under `none`) and 0 at 2,048 [m]. This is R9's basis.

*X-075* (OREG):
- The enc/dec ladder 4+7 / 6+5 / 3+4 against 2+9, on v5e, 100 epochs, read by complement pass@32.
- Pre-flight: 772.5 / 892.4 / 633.1 ms per step, against about 694 for 2+9 [m] (`doc/tree-train/proposal-arch.md` @ `65c0229`:114-120).
- Launched 2026-10-20 between 16:31 and 16:52Z. The 6+5 seed-1 run died of CUDA OOM at epoch 2 and was relaunched under `expandable_segments` at 18:31Z (`e00a166`). No read exists.

*Literature:*
- `deschenaux2025partition`: for masked-diffusion perplexity, a balanced split is best.
- `jong2023pre` (LUMEN): passages encoded without the query need query-conditioned layers. SCMD's slots never see the target.
- `kasai2021deepshallow`: deep-encoder / shallow-decoder costs 0.60 BLEU under parallel iterative decoding.
- `tay2022scale`: never select architecture on NELBO.
- The enc/dec KB's synthesis (`literature/enc-dec-depth/SYNTHESIS.md`): "the task decides the split". Its net reading, at medium confidence, points to decoder capacity.

**Ruled.**
- 2+9 [r 2026-10-05].
- 6+5 reopened for X-075 [r 2026-10-13].
- "2+9 kept until X-075 reads (~23–27 Oct); the enc:dec decision is generation 2's" (DECK slide 2).
- H 2,048 [r 2026-10-20 R9].
- Lt, Ly, Lp and K are **PROVISIONAL** (`configs/pilot40m-v6.toml:5-6`).

**Open.**
- **MC-06**, the slot rule.
- **MC-07**, the Lt/Ly refusals.
- **MC-08**, enc:dec and width.
  - X-075 reads on v5e, where K = 128 is 22.7% of loads. On v6 the encoder's share of the step is larger, so X-075's cost side transfers imperfectly.
  - d 512 has never been an arm.

**Recommendation.**
- **MC-06 B: whole-segment admission without a rebuild.**
  - Collate keeps whole segments: the own statement first, then companions until the next one would overflow.
  - Distractors and context whose own statement exceeds Lp are not drawn. This is a pool rule in the assembler.
  - A gold own statement over Lp is shown cut and counted, as on v5e (1.21%).
  - **Lp is chosen by r5's rule on `shape-encode`'s fitted-id curve:** the smallest power of two with own-statement refusals ≤ 0.1% of drawn slots and dropped companion tokens ≤ 5% [prop].
  - **Expect ≥ 1,024.** On v5e the rule fails at 512 (6.9% / 12.4% of tokens lost, base / deep) and passes at 1,024 (3.1% / 3.3%), and v6's slots are longer.
  - Lp 1,024 cost 1.16× / 1.39× the encoder tokens on v5e under `slot_pack` [d]. The encoder carries about half of a step's FLOPs: 2 × 72.7 against 9 × 13.9 GFLOP per example in G5 §6's model [d].
  - If that price is too high, MC-06 D (Lp 512, accepting the dropped share it measures) is the fallback.
- **MC-07 A:** accept the Lt/Ly refusals unless the owed breakdown shows a family or slice losing more than 15% of its rows (§II.2).
- **MC-08 A:** keep 2+9 and d 512 for gen-1.

### II.2 Decoder

**Pinned.**
- 9 layers, each self-attention + cross-attention + FFN (`scmd/model/layers.py:437-447`); `dropout_dec` 0.
- **Ly 512.** A proof is refused when length + 1 > Ly under `proof_eos` (`scmd/data/view/build2.py:620-622`).
- Training uses `len_bucket` canvases; sampling uses the full 512.
- **Output:** a joint softmax over V_out 3,060 plus 128 pointer ids. A chosen pointer is fed back as `emb(PREMISE) + ptr_in(pooled)` (`scmd/model/heads.py:1-30`).
  - R9's exchangeable pointer mass is 0.04015.
  - `ptr_gate` is off.
- **Objective:** `eos_terminator` on, `pad_weight` 0.1, `pad_norm = "base"`.
- **Parameters:** 37,776,384, 78.3% [d].

**Why it is this.**
- **Ly 512 with buckets:** G5 RV-10/11. Fitted proofs were 14 / 80 / 353, and 99.55% fit at 512 [m].
- **eos:** the emission 2 × 2 measured eos at 0.399 against 0.233 for base at 2,520 steps; the gate alone was 0.225. The 10,080-step extension reached 0.637 / 0.620 [m] (G5 §10–11) [r 2026-10-07].

**Measured on v6.**
- Ly 512 refuses `proof_over_ly` on **20,621 rows**: 3.36% of the 613,794, or 3.58% of the rows that pass Lt [m].
- Stand-in proofs in base symbols: 37 / 400 / 2,430 [m].

*Long gold proofs are near-unsolvable at this scale:*
- Solved share by gold pointer count: 1 → 64%, 2–3 → 31%, 4–7 → 3%, 8+ → 0 [m] (PM §3.3).
- DECK quotes "84% solved at 1–8 gold tokens, ≈ 1% past 16".
- So Ly refusals cost little pass@k.

*Pointer at sampling:*
- Teacher-forced top-1 within the pointer block is ≈ 0.47 at e100: 0.466–0.475 across arms, top-16 0.94–0.955, chance 0.008. TR's table gives these; its prose rounds to 0.48 / 0.95.
- The sampled pointer share is 0.014–0.036 under the **parallel** sampler, against a gold share of 0.12–0.15 [m] (TR; REC §WP-J).

**Ruled.**
- 2+9.
- eos [r 2026-10-07].
- l1seq primary [r 2026-10-19].
- Natural AR for A5 [r 2026-10-13].

**Coupled.** Ly fixes l1seq's `steps` (≥ Ly) and the A1 bridge reference, which was drawn at `steps = 512`. Moving Ly re-draws the reference (REC §WP-H).

**A2 (X-086, `pad_norm = "content"`)** is gen-1's arm on the objective.
- R8: `clip_norm` = 1.0 × the median D_base/D_content, measured on an A0 trunk checkpoint. It is owed; expect ≈ 4.3–7 [d]. `scmd/model/objective.py:115-116` says ~7× from held-out canvases, while v5e's training canvases have a non-pad share of 0.221–0.233 (TR T2), which gives ≈ 4.3–4.5.
- A2's denominator is stated differently in the deck and the code (§6).

**Recommendation.** Keep Ly 512 (MC-07 A).

### II.3 Vocabulary size

**Pinned.** `cst2k_v6` (`scmd/tok/artifacts/cst2k_v6/CARD.json`, tokenizer_id 1fe53b24…):
- **Base:** 2,257 rows at word floor 20.
- **Merges:** 303, of which 149 are pure syntax and 154 are templates. By hole count the templates split 104 / 39 / 9 / 2.
- **V:** 2,560.
- **Fit:** 611,212 rows / 76.1M texts, 74.9M of them slot segments.
- **Id layout:**
  - V_out 3,060 = 2,560 + 500 core;
  - pointers 3,060–3,187;
  - index tokens from 3,188 (`<c>` = 5,236 at H 2,048).
- `VOCAB_SIZES = (2560, 16384, 32768)`.

**Why it is this.**
- **The V rule:** "2,048, or 2,560 if the base exceeds 1,536 rows" (`doc/v5e-cst2k-adaptation-2026-10-04.md:117`; the CARD's `V_rule`).
- **v5e:** a base of 1,908 and 652 merges.
- **v6:** the floor-10 base had 3,038 rows, which left −478 merges, so the fit was refused. **Floor 20 was ruled on 2026-10-19** (VB §3; REC decision 5). Rejected alternatives:
  - floor 15 (41 merges);
  - a V rung above 2,560;
  - a label-specific floor.

**Measured.**

*The floor ladder* [m] (VB §3):

| word floor | base rows | merges at V 2,560 | train proofs refused | renders refused |
|---|---:|---:|---:|---:|
| 10 | 3,038 | −478 | 5,664 | 9,236 |
| 15 | 2,519 | 41 | 6,976 | 10,285 |
| **20** | **2,257** | **303** | **7,952 (1.26%)** | **11,009** |
| 50 | 1,812 | 748 | 11,252 | 12,935 |

*What grew from v5e to v6* [m] (the two CARDs):
- labels 367 → 490;
- named arguments 43 → 141;
- tokens 816 → 889;
- notation 15 → 35.
- **Templates fell 398 → 154 (−61%).**

*Not yet measured on v6:*
- **Fitted/base compression.** `measure` was OOM-killed at 02:15:53Z (rc 143, 40 GB cap) and re-runs after the encode chain at 48 GB (`LOGS/pipeline.log`, `after_encode.sh`). For reference, v5e had proofs 0.863 and term streams 0.357 [m].
- **Init/Std statement coverage.** On v5e's cst2k, 11.1% of Init and 2.0% of Std statements were refused (DECK). r5's bar is ≥ 0.98.

*Literature:*
- `tao2024scalingvocab`: the data-constrained optimum moves down, from 16K to 10K.
- `doc/vocab-2k-conclusions-2026-09-28.md` @ `06d8797`, N2: "V is chosen for learning, not for FLOPs".
- The tied table is 3.25% of PILOT_V6's parameters [d].

**Ruled.**
- Floor 20 [r 2026-10-19].
- H [R9].
- Definitions in [R3].

**Open: MC-09.** What happens if `measure` reports Init or Std coverage below 0.98?
- **A:** accept. Refusals are pre-registered and reported per slice.
- **B:** take the V rung above 2,560. This re-opens a ruled rejection and touches `v_rule`, `VOCAB_SIZES`, every V_out, R9's band and [S43e]'s pre-registration.

**Recommendation.** A. Bring it back to the maintainer only if Init or Std loses more than 5% of its rows. A6's |D| is measured on the same view (WP-E `c13acf7` adds `FittedCuts` for it).

### II.4 Graph encoder / GNN embedding / tokenizer: how entities are represented

**Pinned (A0).**
- **Text:** cst2k, a BPE over Lean's concrete syntax. Names are holes. Templates absorb lone names and never cross a line.
- **A constant is one of three things:**
  1. an output pointer to a BASE slot;
  2. a per-load index token η_h (h < H = 2,048). Its embedding is anchored after the slot pass to the vector of the slot that shows that constant, or to a learned `U` when no slot shows it (`scmd/model/encoder.py:152-180, 248`);
  3. one of 500 static core rows, shown (`core_shown`: anchored to its slot when it appears).
- **No graph channel in any v6 tier.** `gnn_mp`, `sig_bag` and `dual_key` exist in code but are refused together with `slot_pack` / `pool_own`.
- **`binder_links`** are built into the v6 view (`examples/proof_links`, `stmt_links` = `[first, last, binder_idx, is_binder]`; spec `:18-19`). A0 does not use them; A6 reads them.
- **Tree position encodings** (structural vs pre-order, optional ancestor bias) are A4's.

**Measured.**

*Graph and signature channels were nulls on verified pass@32 at pilot scale* [m]:
- S34's dual-vs-tok pilot arms, complement-147 stratum: cdepth 0.0170 → 0.0170 (p 1.0); d8 0.0323 → 0.0490 (p 0.219). On the reachable 53, dual fell: cdepth 0.586 → 0.467, d8 0.622 → 0.535 (`8fd11b7`; `s34-pilot-promotion-2026-09-03.md:70,73`).
- S35's appended channel: 0.1920 vs 0.1783, McNemar p = 1.0 (`fdad4d4`).
- At micro scale, the dual readout had gained +0.0778 / +0.1145 MRR (`reports/S34-runs-runs.md`). **The gains did not survive to proofs.**

*The GraphTokennizer proxy* [m, proxy task] (`doc/graph-tokenizer-wl.md` @ `0334a42`). The setting: premise pointing at K = 16, names stripped, 1.39M parameters.
- Telescope keys: +0.0414 / +0.0454 MRR.
- Keys beside the text: +0.0105. Keys instead of the text: −0.0413.
- Arity anonymisation: refuted (−0.0374 / −0.1093).
- Every structural factor: null.
- 1-WL at height 0 already separates 99.10% of statements.

**Ruled.** A6 is the representation arm, and its reason is premise presentation depth, i.e. the internal structure of declarations [r 2026-10-19 (10)/D4]. Its design [r 2026-10-20]:
- **R5:** dynamic ids for the core too. This was against the recommendation.
- **R6:** an anchor-only embedding, with pointer output over declarations.
- **R7:** |D| = the smallest power of two with ≤ 0.1% `dynamic_capacity` refusals, measured on the rebuilt view.

**A6's code and design.** Merged into gen1 at `ae91ddb`.
- Phase 1, the data half, is done: `allocate` (D1–D5, D7, D8 on one load), `cli2 dv-dump`, the |D| tool, `FittedCuts` (`8fa6ec1`, `c13acf7`, `8883e62`).
- |D| = 2,048 is pinned provisionally (`config/views/dv_capacity.json`): 0.0066% of 100,000 train rows sit above it at the encode geometry [m] (`doc/v6-dv-design-2026-10-20.md`).
- **Q5 blocks A6.** D3 as stated refuses 99,997 of 100,000 loads, because a load's shown statements name ~165 distinct constants that no entry shows [m].
  - The design note proposes Q5 = stub (a head-only declaring entry), and also proposes answers to Q6 and Q9 [prop].
  - Those are the maintainer's to rule in that note, not here.
- R5–R7 settle Q1, Q2 and Q7, and through R6 also Q4, Q8 and Q10. Q5, Q6 and Q9 remain.
- The model half has not started. A6 needs its own view. The estimate is 4–6 weeks (M7 brief).

**Recommendation.** **MC-10 A: no graph channel and no GNN in gen-1.**
- Every pilot-scale graph read was null on proofs.
- A6 already brings binder structure (`binder_links`) into the representation under R6.
- The alternatives are listed in §8. Each is either code that does not exist, or an arm whose prior the project has already measured low.

---

## §3 · The view

### III.1 Target/premise ancestor depth

**Pinned.**
- `[cutoff] policy = "sym_total", budget = 64` (spec `:45-47`; `scmd/data/view/cutoff.py:41`):
  - **depth-1 rows only**: the type references of the target and of each BASE premise, with no instances or projections;
  - dealt round-robin over {target} ∪ BASE;
  - never reads the proof.
- Draw `"F"`.
- Companions: equations and constructors ≤ 8 (spec `:53-55`).
- Every deep switch is off (`sym_deep`, fields/owner/instance equations, universe depth2 / instances / parents / late; `scmd/data/view/spec2.py:104-115`).
- Slots are cut at Lp at collate (§II.1).

**Why it is this.** The v5e ancestor study E3b (`doc/v5e-ancestor-study-2026-10-04.md` @ `e9de266`):
- SYM-total@64 + F was "the only one of 40 cells passing the 0.55 bound and the coverage rule": AUC 0.522, coverage .967 (print) / .919 (term).
- The study itself calls it "a post-hoc pick outside the rule's set" (:298), and adds "It passes the bound by 0.028 on a weak probe" (:316).
- Signed at [S43e], 2026-10-04.

**Measured.**

*Ancestor study E1 and E4* [m]:
- **E1:** the whole type cone is 24 rows / 308 term tokens at the median (p90 70 rows). Instances and premises explode at depth 2: `I_rel2` hits the cap in 43% of contexts, `P_rel2` in 96%.
- **E4:** 60.6% of proofs need a definition body shown, and 67.1% of rows need one at some level. Hence equations as companions.

*[S43h] arm 3, `none_deep`.* It adds a 96-row two-phase context, fields, owners, instances and depth 2.
- Against `none` [m]: slots per example 78 vs 51; K = 128 share 65% vs 24%; step time ×1.66.
- Held-out loss ratio (`none_deep` / `none`): 0.997–1.003 at every epoch measured, 1 through 40 (`scmd-s43h-curves-2026-10-17.html`).
- TR reads this as "28 extra context slots per row … carries no signal the loss can use".
- **But r5 measured that `none_deep` delivered only about 70% of its slot tokens** (30.2% lost at Lp 256).
- pass@32 is not scored yet. Seed 1 reached e100 and has been drawing on node1 since 16:35Z. The stanza is fully drawn around **Wed 21 Oct 09:15Z** [d] (orchestrator deck, 2026-10-20).

**Ruled.**
- cutoff_v1 + F [r 2026-10-04].
- A6's reason is presentation depth [r 2026-10-19 (10) / D4].
- No gen-1 arm varies the cutoff.

**Recommendation.** **MC-11 A:** keep depth 1 for every gen-1 arm, and read [S43h] arm 3 before any depth arm is proposed, with r5's ~70% caveat beside it. A v6 depth arm would need MC-06 first, or it repeats the truncation.

### III.2 Dynamic vs static ambient

**Pinned.** `n_core = 500`, `core_shown = True`.
- **Which constants:** the release's AMBIENT list, in its order (`build_ambient_list`, `scmd/data/view/core.py:143-182`). These 500 get static vocabulary rows.
- **What "shown" means:** nothing is hidden. A core constant can be gold, a distractor or context like any other, and is read and written as its core token (`scmd/data/view/assemble2.py:197-204`).
- **The list file:** chain2's cores step writes `ambient500.json` and copies it into `config/views/cores/`. It is not committed yet.
  - The stand-in copy resolves 413 of 500 constants; **87 are idle** [m].

**Why it is this.**
- 2026-10-10: a static foundation of at most ~500 constants in the ambient.
- 2026-10-19: option C, ambient500 as a shown core.
- `core_shown` itself is [S43h]'s fix (2026-10-13).

**Measured.**

*[S43f], hidden cores* (e100, 881-target complement, parallel 32-step sampler) [m] (`doc/s43f-report-2026-10-10.md` @ `b42e920`):

| arm | pass@32 (s1 / s2) | two-seed paired gain vs `none` |
|---|---|---|
| `none` | 0.1025 / 0.1102 | — |
| `lean_core` | 0.0895 / 0.0780 | −0.0226 [−0.0331, −0.0122] |
| `top100` | 0.0808 / 0.0828 | −0.0245 [−0.0347, −0.0144] |

- **Mechanism:** on targets that need a core constant, `none` writes it in 16–18% of draws; the named arms do so in 7–8% (`doc/v5e-d7-arms-2026-10-13.md` @ `33b37cb`).
- Under l1seq the penalty grows: −0.031 [−0.052, −0.010] (PM §4c).

*[S43h], shown cores* [m] (`/data/scmd/data/s43h_v1/score-headline/measurements.json`):

| arm | pass@32 (s1 / s2) | paired gain (s1 / s2) | CI | qualifies? |
|---|---|---|---|---|
| `lean_core_shown` | 0.1063 / 0.1030 | +0.0038 / −0.0072 | [−0.0112, +0.0080] | no |
| `init_shown` | 0.0992 / 0.1043 | −0.0033 / −0.0059 | [−0.0136, +0.0045] | no |

**Showing the core removes the hidden-core penalty and buys nothing over `none`.**

*The lists themselves:*
- X-062's foundation list (401 constants) is a subset of ambient500 and never ran.
- 46 of `lean_core`'s 164 constants are not in ambient500 [m] (`config/views/cores/lean_core.json` against the stand-in's `ambient500.json`).
  - The top two by rows, `rfl` and `Eq`, are in.
  - The most-cited absent ones are `Iff.mpr`, `Iff.mp`, `Eq.symm` and `And.left` (ranks 3, 5, 10 and 12).

*v6 stand-in* [m]:
- H overflow: 0.34% with ambient500 vs 0.68% with `none`.
- Distinct non-core constants per load (p50): 337 vs 398.

**Ruled.**
- Option C, ambient500 shown [r 2026-10-19].
- "Nothing in this generation varies the core list" (DECK).
- R5: A6 gives the core dynamic ids too [r 2026-10-20].

**Two notes for the record, no decision.**
- A0's core list has never been tested. The risk is low, since shown cores tied `none` on v5e.
- A6 now changes two things, dynamic entities AND the core's representation. It reads as a package, which is R5's own stated consequence.

**Recommendation.** Keep. Commit `ambient500.json` with the encode view.

### III.3 Confounder (distractor) number

**Pinned.**
- **Count:** |D| = max(8, |G|) distractors per load, capped at k_max − |G| (`scmd/data/view/distract.py:3-7, 71-78`; the cap at `:88-89`, its limit set at `scmd/data/view/assemble2.py:351`).
- **Draw:** popularity-matched (`draw = "F"`) within `role_len` strata. The strata are the default and cannot be set from a config.
- **The rest of the slots:** up to 64 context rows from the cutoff (SYM-total@64). k_max 128 caps gold + distractors + context together. Most slots are context, not distractors (about 40 of 50 on v5e [m], G5).
- **Refusal:** rows whose write set exceeds k_max are refused (`w_over_k_max`, `scmd/data/view/build2.py:565-567`).

**Why it is this.**
- **The draw:** in E3b (2026-10-04), F was the only draw whose within-example popularity AUC is at chance. AUC by draw: U 0.745, **F 0.494**, H_top 0.734, H_match 0.729 [m].
- **The tell bound** was amended from 0.55 to **0.60** on 2026-10-05, after a measured 0.5609 (`config/gates.toml:5473`: "a sanity bound against a gross tell, not a calibrated one").
- **k_max 128** [r 2026-10-05].

**Measured.**

*On v6* [m]:
- Slots per load p50 / p90: 67 / 104, against 50 / 74 on v5e.
- `w_over_k_max`: **1,148** rows, against 1 on v5e.
- The tell on v6 is **owed**. VB §5 reads "to be filled"; `audit-encode` will produce it.

*What the slot count does to proving:*
- PM §3.3: solved targets had a median of 50 BASE slots, never-solved targets 62 [m].
- [S38b]/[S38c] (corpus_v2, eval-time k, a pilot trained at K_MAX 64): the pass rate falls as BASE slots are added. k = |deps| 0.1319, 8 0.1113, 16 0.0913, 32 0.0586, 64 0.0629 [m] (`config/gates.toml:4851-4856`). X-021 is the training-time follow-up.

*Literature:*
- `karpukhin2020dpr`: the choice of negatives "could be decisive".
- `zhang2024raft`: the only train-time distractor-count ablation.
- `cuconasu2024powerofnoise`: random negatives help, hard ones hurt.
- `qu2021rocketqa`: BM25 hard negatives contain false negatives.

**Ruled.**
- F + SYM-total@64.
- Tell ≤ 0.60.
- k_max 128.

**Recommendation.** **MC-12 A:**
- Keep the count and the draw.
- **Gate the launch on `audit-encode`'s tell (≤ 0.60, the signed bound applied to v6).**
- Use X-087 (i) `deps_removed` (READY, eval-only) as the cheap read on how much each arm relies on the gold/distractor contrast.
- A distractor-count arm belongs to gen-2. Distractors are a minority of slots, and the count rule interacts with k_max.

---

## §4 · Generation process

### IV.1 Syntax tree vs sequential generation

**Pinned.**
- A0 generates the flat cst2k stream.
- **A4 (X-082)** is the tree arm, at priority 2 after A0 (round-2 ruling (4)). It is **CODE PARTIAL**.
  - **Missing:** `configs/pilot40m-v6-tree.toml` and a v6 tree sidecar.
  - **Running:** the full v6a tree dump (non-P2M on node1 CPUs 12–31, then P2M, light first and heavy one at a time, per R4).
  - **Done:**
    - the tree print step on Lean v4.34.0 (WP-I: gold 1,502 / 1,502 printed and kernel-accepted);
    - R1's leaf renaming (`e0e0482`).
- The trained v5e tree model uses policy `frontier` with K = 500 node kinds plus escape.
- **The sampling policy is inconsistent.** The tree-draw CLI defaults to `frontier-random` (`scmd/model/tree_sample.py:126-128`), while the tree pre-registration fixes `sequential` (`tests/fixtures/tree_train_prereg.json`).

**Why it is this.**
- X-064's feasibility study (2026-10-12).
- The code-tree block X-065…X-078, pre-registered 2026-10-13.
- D5: A4 exists for the 50–70% pass@32 **ceiling**, not for residual syntax, which l1seq already handles. So A4 is read by gold-length bin.

**Measured.**

*X-064 M0, on v5e `none` e100* [m] (`doc/tree-proofs-feasibility-2026-10-12.md`). Sequential commitment (take 1 per step):

| | seed 1 | seed 2 |
|---|---|---|
| syntax failures (decode + parse) | 0.644 → **0.125** | 0.676 → **0.154** |
| relative cut | 0.806 | 0.772 |
| pass@1 | 0.0457 → 0.1425 (×3.1) | 0.0316 → 0.1194 (×3.8) |

- Cost: 14.8–17.9× per draw. The equal-compute gain is +0.036 [−0.00005, +0.072].
- The l1 grammar constraint alone adds +0.010 / +0.013 pass@32.

*Trees* [m]:
- **M2:** R1 = R2 = 1.0 over 186,012 gold trees (v5e) and 1,502 / 1,502 on the v6 smoke.
- **M4:** a tactic tail elaborates at 0.992, a term hole at 0.474.
- A tree costs 1.29 decisions per token.

*The code-tree block today* (OREG; orchestrator deck 2026-10-20):
- X-066 (flat control): both seeds trained.
- X-067 (tree pilot): seed 1 done; seed 2 due about **Thu 22 Oct 04:00Z**.
- X-068 (tree-AR control): seed 1 training since 16:38Z.
- **No e100 read exists, because there is no K7/K8 draw launcher** (the deck's decision 1).

**Ruled.**
- K = 500 [r 2026-10-13].
- A timeout counts as rejected [r 2026-10-13].
- X-067's read informs A4 but does not gate it.
- A4 is read by length bin [r 2026-10-19].

**Recommendation.** **MC-13 A:**
1. Build the K7/K8 draw launcher now. X-066 (both seeds) and X-067 (seed 1) checkpoints exist, so the tree-vs-flat answer on v5e can land before A4's v6 trunk is placed.
2. Pin the tree sampling policy to the pre-registered `sequential`, in A4's config and in the launcher.
3. Measure A4's draw cost on its first checkpoint. Escape rows on v6 are unmeasured, and the P2M dump alone is estimated at ≥ ~335 CPU-h.

### IV.2 Sampler

**Pinned and ruled.**
- **l1seq is the primary read of every v6 arm**, with the parallel confidence sampler as its companion [r 2026-10-19, round 1].
  - l1seq means `--syntax l1 --max-take-per-step 1 --early-exit`, T 0.7.
  - This supersedes the post-mortem's §9c ruling 6: "v6 campaigns do not inherit it."

*The draft [S50] block* (`doc/v6-gates-draft-2026-10-19.toml`) pins:
- l1 syntax, take 1, early exit, T 0.7, batch 32;
- 160 draws at the final epoch;
- 64 draws at the min-val epoch, and **64 on each other slice**;
- draws ≥ 33 valid per target.
- **It has no `steps` key.**

*Defaults and knobs:*
- `v5e-draw` defaults to [S43f]'s parallel sampler: 32 steps, T 0.7, syntax off (`scmd/eval/v5e_cli.py:1263-1272`).
- `SamplerConfig` itself defaults to T 0, i.e. greedy (`scmd/model/sample.py:195, 200`).
- l1seq exists only as a flag combination.
- WP-J's knobs (`ptr_first`, `ptr_temperature`, `ptr_slots_min`) are built and bitwise inert at default, checked against a golden set. No value has been measured or pre-registered.

*The bridge reference:* `l1seq/steps=512/T=0.7`, 160 draws × 1,000 targets (`/data/scmd/scratch/v6/bridge-ref/none-l1seq-s1-e100.per_target.jsonl`).

**Measured.**

*PM §4c, `none` s1 e100, 881-target complement, n = 160* [m]:

| | parallel | l1seq |
|---|---|---|
| pass@32 | 0.1025 | **0.2254** (+0.123 [+0.102, +0.144]) |
| pass@128 | 0.135 | 0.264 |

- l1seq pass@32 for the other arms: `lean_core` 0.1947, `top100` 0.1926.
- l1seq costs 3.9–5.5× per candidate and still wins at every matched budget.
- **The pointer share under l1seq has never been measured.**

*Draw budget per arm:* about 408k l1seq candidates ≈ 2.5–3.6 card-days [d] (DECK).

*Literature:*
- `nie2025llada`; `wu2025fastdllm` (a confidence threshold, never used here); `zhong2026parallelism`.
- `dang2026automatadiffusion`: per-position masking is unsound for grammar constraints.
- `biagiola2026alignment`: an incomplete grammar can do worse than none.
- Tier H: `jazbec2025unmasking` (a GRPO unmasking policy); `zhou2026attnsampler` (order selection is NP-hard).

**Recommendation.**

**MC-14, pin the draw protocol:**
- **`steps = 512`.** This equals Ly and the bridge reference's signature, so A1's bridge reads like with like.
- **64 draws on each other slice (B).** r5's 32 cannot produce pass@32 under this project's own n ≥ k + 1 rule: draws_min is 33, and S14 refuses n = k on a variance argument. The draft's 64 costs about +0.6–0.9 card-day per arm over 32 [d]: about 3k extra targets × 32 draws ≈ 97k candidates.
- Keep r5's 64 parallel draws on mathlib at both endpoints. That is the stop-clause read and the sampler pair.

**MC-15, pre-register the pointer diagnosis (X-087 (iv)) before A0's first endpoint:**
1. First, the pointer share under l1seq. If l1seq already restores it, the knobs are moot.
2. Then one job per knob, each read by `emitted_pointer_share` against gold and by pass@32 on mathlib at 64 draws:
   - `--ptr-first`;
   - `--ptr-temperature 1.5`;
   - `--ptr-slots-min 1`.
- These values are REC's examples [prop].
- Cost: about 190k candidates, ≈ 1.2–1.7 card-days per endpoint under l1seq (≈ 2.3–3.4 at both endpoints) [d], eval-only.

---

## §5 · Couplings: the choices are not independent

- **Ly ↔ sampler `steps` ↔ the bridge reference ↔ draw cost.**
  - l1seq needs steps ≥ Ly.
  - The reference was drawn at 512. Moving Ly re-draws it, and A1 then cannot be read.
- **Lp and the slot rule ↔ ancestor depth ↔ encoder cost ↔ A6's tolerance.**
  - Companions are what truncation cuts, so a deeper view is a more truncated view.
  - Raising Lp costs 1.11× / 1.26× the encoder tokens at Lp 512, and 1.16× / 1.39× at 1,024 (base / deep view, v5e, under `slot_pack`).
  - r5's A6 condition [prop]: A6 is UNREAD "if its dropped-token share exceeds A0's by more than 2 points or more than 5% of its gold slots drop a companion".
- **The K mix ↔ every day figure.** 53.6% of v6 loads sit at K = 128, about 1.3× v5e's step [d].
  - From the K mix alone, each 3× trunk costs about 8–10.5 card-days on a 4090 rather than r4's 6–8 [d]. A larger Lp (MC-06) adds to the encoder's share of the step on top of that.
  - The pre-flight prices this.
- **`epochs` / `n_examples` ↔ the WSD horizon ↔ curriculum floors and caps ↔ checkpoint cadence.**
  - Branch points must be checkpoint steps; MC-01's 201,840 is 24 × 8,410.
  - A8's caps are in absolute steps of the 1× budget.
- **Word floor ↔ tokenizer refusals ↔ Init/Std coverage ↔ the Init/Std slices.** Those slices carry pass@k, informatively (ruling (5)).
- **H ↔ A6's |D| ↔ the core representation (R5) ↔ the index-token budget.**
- **β2 ↔ warmup ↔ cooldown β2.** 2/(1−β2) gives 40 at β2 0.95 and 2,000 at 0.999. Only the cooldown β2 can move after launch.
- **The schedule ↔ the A1 bridge.**
  - The bridge compares A1's 1× endpoint (WSD) with v5e `none` (cosine). On corpus_v2, WSD vs cosine alone was worth +0.024 pass@32 (X-056 C3).
  - So the bridge, ruled at |mean| ≤ 0.02 (R10), can **fail high** on a correct pipeline. It also reads the tokenizer, the core, H, the corpus and the Lean version at once.
  - This is a note for reading it, not a re-opening of R10.

---

## §6 · Contradictions and stale records

Each was checked at the cited file:line, on gen1 `0522774` and again at `ae91ddb`.

1. **β2.** [S37] promoted β2 0.999 (`configs/pilot40m-tuned.toml:20-27, 67-68`). v5e and v6 run the 0.95 default (`scmd/train/run.py:221-222`), and DECK lists "β (0.9, 0.95)" as "Unchanged, stated". No ruling records the choice.
2. **The in-loop eval sample.** `configs/pilot40m-v6.toml:85` and `configs/pilot40m-v6-curriculum.toml:33` say "1,000 rows per slice", and so does DECK slide 2. The code spreads 1,000 rows in total (`scmd/eval/heldout.py:274`).
3. **The draft [S50] (`doc/v6-gates-draft-2026-10-19.toml`).** It sets `draws_per_target_other_slices = 64`, against r5's 32. It has no `steps`. Its `epochs = 24` placeholder assumes about 676k rows; the encode view gives about 29.
4. **`epochs = 73`** (`configs/pilot40m-v6.toml:40`) is too few under every population now on the table (§I.2).
5. **The r5 slot amendment has no trace in the code or the records.** It appears 0 times in REC and in REG. `scmd/data/view/assemble2.py:662` still cuts `toks = toks[:lp]`, while the encode view is being built.
6. **REC contradicts itself on WP-E.** Its work-package table (line 29) has read "PHASE 1 DONE" since `ae91ddb`. Its §WP-K (line 572) still says "R5–R7 are WP-E's, still not started".
7. **X-081 contradicts itself.** The row says Definitions' "exclusion is an open ruling" and also "Definitions is in". R3 ruled it in.
8. **The tell bound.** The docstrings at `scmd/data/view/cutoff.py:11` and `scmd/data/view/distract.py:13` still say 0.55. The signed gate is 0.60 (`config/gates.toml:5473`).
9. **The cst2k_v6 CARD** records `database.corpus = "v5e-mathlibonly"` for the v6a release, and a token table "made_by … v4.33.1" (`scmd/tok/artifacts/cst2k_v6/CARD.json`).
10. **A2's denominator.**
    - DECK (A2, "What is varied") says loss and gradient are "normalised by Σ(1/t) over content positions only".
    - The code divides by content **and pointer** positions, with `<eos>` excluded (`scmd/model/objective.py:105-120`).
11. **X-056 was never read in a committed document.** The r3 review and the r4 and r5 decks cite neither X-029 nor X-056.
12. **DECK's branch command uses a key that does not exist.** It uses `--set optim.cooldown_to_step` (3 occurrences); no such key exists in `scmd/` or `configs/`. The implemented recipe is `schedule_total_steps` (REC §WP-G).

Resolved since the evidence sweep and recorded so nobody re-files them:
- R9 is now on gen1 (`7d5b0f0`).
- A8's union/relative trigger exists (`957de53`).
- A8's 1× branch is admitted (`957de53`).
- X-083 records R5–R7 (`0522774`).

## §7 · What is not claimed

- **No figure here measures a v6 model.** None has trained.
- **Corpus_v2 evidence (X-029, X-056, [S37], the LR review) informs and does not settle.** It was taken at another corpus and another geometry, mostly at β2 0.999. [S37] is an 8-epoch screen of both β2 values.
- **The ≈ 1.3× step factor is derived,** from v5e's per-K timings and the stand-in's K mix. The pre-flight measures it.
- **The epoch figures for the encode view are derived** from its build log before its splits exist.
- **main-150M is out of scope.**
- **Every recommendation is this report's author's.** The maintainer rules.

---

## §8 · Decision sheet

| MC | question | options | recommendation |
|---|---|---|---|
| **MC-01** | the 1× cooldown (I.1) | **A** keep r4's 16,820 steps (6.67%, branch at 235,480) · **B** equal length, 50,460 steps (20%, branch at 201,840 = 24 × 8,410; +0.35–0.45 card-day per arm) · **C** both on A0 only (one extra 50,460-step branch ≈ 0.5–0.7 card-day, plus one extra 1× read ≈ 1.1–1.5 card-days), then the winner everywhere | **B** |
| **MC-02** | cooldown shape, floor, cooldown β2 (I.1) | **A** keep linear → 3e-5; screen 1−sqrt, decay-to-zero and cooldown β2 later as A0 branches · **B** adopt 1−sqrt now (literature only) | **A** |
| **MC-03** | in-loop eval sample (I.3) | **A** as coded: 1,000 rows in total (≈ 243 / 185 / 63 / 258 / 251 per slice), comments corrected, per-slice curves recomputed offline · **B** the designed sample: `[eval] limit` ≥ the slices' total, so each read takes every held-out row (≈ 4k; ≈ 5 h on A0's trunk, ≈ 25 h on A8's, at DECK's ~2 min per read) · **C** as is, comments unchanged | **B** |
| **MC-04** | batch (I.4) | **A** keep 64; full-shape pre-flight per card type before placement · **B** a batch arm (new trunk) | **A** |
| **MC-05** | β2 and warmup (I.5) | **A** keep 0.95 / 2,000 and record it · **B** 0.999 / 2,000 ([S37]'s 8-epoch winner) · **C** 0.95 / 40–200 | **A** |
| **MC-06** | slot rule and Lp (II.1, III.1) | **A** keep v5e's mid-segment cut at Lp 256 · **B** whole segments at collate + pool rule (no rebuild), gold own-over-Lp shown cut and counted, Lp by r5's rule on the fitted-id curve · **C** B + refuse gold own-over-Lp rows at build (rebuild ≥ 15 h) · **D** B at Lp 512, accepting the dropped-companion share it measures (cheaper encoder) | **B** (expect Lp ≥ 1,024); **D** if its price is too high |
| **MC-07** | Lt/Ly refusals, 9.63% of rows (II.1, II.2) | **A** accept, unless a family or slice loses > 15% (owed breakdown) · **B** rebuild at Lt 2,048 (≥ 15 h; +524k params) · **C** also Ly 1,024 (draw cost ↑, bridge re-drawn) | **A** |
| **MC-08** | enc:dec and width (II.1) | **A** keep 2+9, d 512 for gen-1; X-075 informs gen-2 · **B** wait for X-075 before A0's trunk (DECK's ~23–27 Oct; later for 6+5, relaunched 18:31Z) | **A** |
| **MC-09** | Init/Std coverage below 0.98 (II.3) | **A** accept, reported per slice · **B** a V rung above 2,560 (re-opens a ruled rejection) | **A**, unless Init or Std loses > 5% |
| **MC-10** | graph channel / GNN in gen-1 (II.4) | **A** none; A6 is the representation arm · **B** X-076 signature channel on v6 (CODE NONE) · **C** a GNN over the declaration DAG / binder links (no code) · **D** X-070's tree PE, A4 only | **A** |
| **MC-11** | ancestor depth (III.1) | **A** depth 1 for every arm; read [S43h] arm 3 first · **B** a v6 depth arm in gen-1 (needs MC-06 first) | **A** |
| **MC-12** | distractor count (III.3) | **A** keep; gate the launch on the v6 tell ≤ 0.60; X-087 (i) as the cheap read · **B** a count arm in gen-1 | **A** |
| **MC-13** | tree (IV.1) | **A** build the K7/K8 launcher now and pin `sequential` · **B** wait for X-067 seed 2 and decide then | **A** |
| **MC-14** | draw protocol (IV.2) | `steps`: **512** · other slices: **A** 32 (r5; no pass@32 under n ≥ 33) / **B** 64 (draft; +0.6–0.9 card-day) / **C** 33 | 512 and **B** |
| **MC-15** | pointer diagnosis (IV.2) | **A** pre-register now: l1seq pointer share first, then one job each for `--ptr-first`, `--ptr-temperature 1.5`, `--ptr-slots-min 1` at 64 draws (≈ 1.2–1.7 card-days per endpoint) · **B** defer to after A0's 1× read | **A** |

---

## Appendix A · Parameter budget of PILOT_V6

At H = 2,048, from `expected_params` (`scmd/model/scmd.py:639-687`; REC §WP-K) [d]:

| block | parameters | share |
|---|---:|---:|
| tied token + core table, 512 × (2,560 + 500) | 1,566,720 | 3.25% |
| target/slot positions (Lt 1,024) | 524,288 | 1.09% |
| decoder positions (Ly 512) | 262,144 | 0.54% |
| role table (11) | 5,632 | 0.01% |
| index table (H + 1) + `U` | 1,049,600 | 2.17% |
| encoder, 2 × 3,147,776 | 6,295,552 | 13.04% |
| decoder, 9 × 4,197,376 | 37,776,384 | 78.26% |
| pointer head | 786,433 | 1.63% |
| final norms | 2,048 | 0.00% |
| **total** | **48,268,801** | |

- At H 1,024: 47,744,513.
- X-075's rungs with the v6 core at H 2,048: 4+7 = 46,169,601; 6+5 = 44,070,401; 3+4 = 30,429,697 [d]. Check: X-075's own v5e count for 6+5 is 43,290,113, which this formula reproduces.
- Lt 2,048 would add 524,288. Ly 1,024 would add 262,144. Lp adds nothing while Lp ≤ Lt, since the target/slot position table is max(Lt, Lp) long.

## Appendix B · Which arm varies which choice

| arm | register | varies | everything else |
|---|---|---|---|
| A0 | X-081 | — (the control, at 1× and 3×) | the pins above |
| A1 | X-080 | I.3: train families mathlib + Init + Std (the bridge) | A0's |
| A1b | X-088 | I.3: A0's population subsampled to A1's count (filler control) | A0's |
| A2 | X-086 | the objective's denominator (`pad_norm = "content"`), with R8's clip rescale | A0's |
| A4 | X-082 | IV.1: tree generation; its own tree view and tree PE | A0's |
| A5 | X-085 | generation paradigm: natural AR (`matched_ar()`, X-074's recipe) | A0's tier shape and data |
| A6 | X-083 | II.4 + III.2 (+ III.1 per D4): dynamic vocabulary, the core included; its own view | A0's |
| A8 | X-084 | I.3: cumulative curriculum, union-key advance; eval every 1,000 | A0's |
| — | X-087 | eval-only on A0: `deps_removed` (III.3), strata, pointer knobs (IV.2) | — |
| — | X-089 | A0's second seed (variance), after the arms | — |
| — | X-075 (v5e) | II.1 / II.2: the enc:dec ladder | v5e geometry |

**What no gen-1 arm varies:**
- the cooldown fraction (MC-01/02 are branches);
- batch and warmup/β2;
- the cst2k_v6 tokenizer (A6 changes how entities are represented, not the text vocabulary);
- Lt, Ly and Lp;
- the cutoff budget;
- the distractor count;
- the flat draw protocol beyond X-087's diagnosis (A4 and A5 bring their own samplers).

These are fixed for the generation by the decisions above.

## Appendix C · Evidence index

**Code and records** (`~/LeanDLLM-v6` @ `ae91ddb`):
- configs: `configs/pilot40m-v6{,-none,-a1,-a1b,-curriculum}.toml`, `configs/ar40m-v6.toml`, `configs/pilot40m-v5e.toml`, `configs/pilot40m-tuned.toml`;
- training: `scmd/train/run.py`, `scmd/train/ckpt.py`, `scmd/train/loop.py`;
- model: `scmd/model/scmd.py`, `scmd/model/sample.py`, `scmd/model/objective.py`;
- view: `scmd/data/view/{assemble2,cutoff,distract,core,build2}.py`;
- eval: `scmd/eval/heldout.py`;
- the view spec: `config/views/v6a-ml-cst2k-encode.toml`;
- records: REC, VB, `doc/v6-loss-thresholds-2026-10-19.md`, `doc/v6-gates-draft-2026-10-19.toml`, REG.

**View build:** `LOGS/{pipeline.log, build-base.log, build-encode.log, shape-standin.json, tally-standin.json}`; `/data/scmd/scratch/v6/view/encode_pipeline.sh`, `after_encode.sh`.

**Decks** (`~/Dropbox/LeanDLLM-literature/`): `scmd-v6beta-arms-2026-10-19-r5{,-CHANGES}.md`, `-r4-CHANGES.md`, `-r3-review.md`, `scmd-v5e-training-review-2026-10-18.md`, `scmd-s43h-curves-2026-10-17.html`, `scmd-orchestrator-2026-10-20.html`.

**v5e and earlier, by ref:**
- G5 @ `631dd72`
- PM @ `d154bab`
- `doc/s43f-report-2026-10-10.md` @ `b42e920`
- `doc/v5e-d7-arms-2026-10-13.md` @ `33b37cb`
- `doc/x029-wsd-review-2026-09-24.md` @ `66eab11`
- `doc/v5e-ancestor-study-2026-10-04.md` @ `e9de266`
- `doc/graph-tokenizer-wl.md` @ `0334a42`
- `doc/tree-train/proposal-arch.md` @ `65c0229`
- `doc/vocab-2k-conclusions-2026-09-28.md` @ `06d8797`
- `doc/v5e-cst2k-adaptation-2026-10-04.md`, `doc/v6-dv-design-2026-10-20.md` (on gen1)

**On disk:**
- `/data/scmd/data/sched_passk_v1/pairs/`
- `/data/scmd/data/s43h_v1/score-headline/measurements.json`
- `/data/scmd/data/grad_diag/s37-v2-control/`
- `/data/scmd/scratch/slot-trunc-2026-10-19/`
- `/data/scmd/scratch/v6/bridge-ref/`
- `doc/tree-proofs-feasibility-2026-10-12.md`
- `doc/lr-review-2026-09-20.md`
