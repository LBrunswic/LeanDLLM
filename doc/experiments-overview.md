# SCMD — every experiment to date, and what each one adds

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every result is QUOTED from the campaign's own write-up, which is named on the
> slide; this deck re-derives nothing and reads no result its campaign has not read.*

**2026-09-22 · orchestrator · node1; v5e slides ([S43f], X-064, X-062) added 2026-10-12.** Slides older than 2026-09-22 are not re-reconciled. One slide per experiment, always in the same five parts —
**Question** · **What is varied** · **Metric that was pre-registered to matter** · **Result** ·
**What it adds to the picture** — plus its **status**. Experiment ids are the shared register's
(`plan/EXPERIMENTS.md`); X-049…X-053 are on an unmerged branch and are marked so.

---

## 0 · The picture in one slide

**The number that measures proving is 0.070565** — the pilot's verified pass@32 on the 502-target
held-out complement, i.e. the held-out 600 minus the 98 targets a zero-parameter 15-tactic battery
already closes (`doc/ceiling-review-2026-09.md` §0–§1). On the full held-out 600 the model scores
**0.1637** and the tactic battery **0.1633**: without the complement, a model and a list of tactic
names are indistinguishable. The long-quoted "30%" is the shape of the pinned 200 (26.5% of it is
closed by a one-word tactic, 8.5% is unwinnable), not a capability (§4 there).

**What has been ruled out, each by an experiment below:**

| lever | verdict | slide |
|---|---|---|
| more parameters (47M → 145M) | buys nothing measurable on the 502 | A4 |
| the sampler (temperature, steps, top-k/p) | nothing moves; only checkpoint choice, +1.4 pp | A3 |
| a better premise representation (signature channel) | ranks premises better, proves *fewer* | A5 |
| a higher peak LR / a lower LR along the run | worse on every seed | A7, P3 |
| held-out loss as the checkpoint-selection signal | 0.028 nats better bought **zero** proofs | P6 |
| the P17 objective knobs (`cart`, `eos`, pad weight) | `cart` wins its loss key and emits 2–3× longer proofs; killed | P5 |
| fewer slots at training (K8/K16), corpus_v3 | no effect detectable within capacity (corpus_v3, 2 seeds) | X-020, X-021 |

**What is still open:** the schedule itself at run length (X-029…X-032, running), how the noise
level is scheduled during training (X-049…X-053, running), regularisation under 100× repetition
(X-031 running; X-033…X-035, X-046, X-047 designed or proposed), and the corpus — 31.5% zero-gold
rows, 12% single-atom golds, ~6% BASE-incomplete, which `doc/ceiling-review-2026-09.md` §5 ranks
as the binding constraint and which **no experiment on this list touches**.

---

## Index — all experiments, by the question they serve

| id | experiment | serves | status | one-line result |
|---|---|---|---|---|
| A1 | R4 — SCMD vs matched AR (S17) | C1/C2, the project gate | **done · gate retired** | AR ahead on pass@1 (0.181 vs 0.108, p = 0.035) |
| A2 | pass@256 saturation (X-025) | evaluation | done | baseline saturates at 45/200 — what `by aesop` alone closes |
| A3 | sampler screen (X-024) | inference | done | nothing moves but checkpoint choice (+1.4 pp) |
| A3b | accuracy by model × denoising steps | inference | table | 64 steps ≤ 32 steps on main-150M; nothing else was run at another count |
| A4 | main-150M (X-023, S18/S29) | scale | done | first run invalid; corrected run ≈ pilot |
| A5 | encoder kinds / signature channel (X-028, S30/S34) | architecture | done | micro gains shrink 3.5× at pilot; proving gets worse |
| A6 | depth ladder (X-027) | architecture | 5 of 6 arms | shallower ranks best at micro; one arm blocked |
| A7 | S37 twelve-arm screen | training recipe | done | β₂ 0.999 and ptraux promoted; LR up, dropout, p_tac worse |
| P1 | P17 Phase 0 (X-001) | optimiser diagnostics | done | both sanity gates FAILED — curvature rules void |
| P2 | P17 0b/0c/0d/0j (X-002…X-004, X-010) | LR regime | done | SDE picture holds approximately; late LR drop helps raw weights |
| P3 | P17 0e/0e-b/0g/0h/0i (X-005…X-009) | stability | done | two thresholds, not one — the campaign's hypothesis refuted |
| P4 | P17 0k (X-014) | LR | done | the LR gain does not survive EMA — **withdrawn** |
| P5 | P17 Phase 1 (X-011) | objective | done | `cart` wins its key, killed by the termination guard |
| P6 | P17 Phase 2 / D2 gate | checkpoint selection | done | held-out loss does not select proving checkpoints |
| X-020 | fixed-K capacity re-score | evaluation | done (corpus_v3 pair) | corpus_v3: no effect within capacity, 2 seeds |
| X-021 | K8 / K16 training arms | data (slot count) | trained; pass@k never measured | held-out scored 21–22 Sep, unread |
| X-022 | off-the-shelf reference arms | external floor | **dead** | a 6 h timeout cascaded into 50 of 55 jobs skipped |
| X-054 | held-out re-scoring family | measurement | v2 8/8 done, v3 1/3 done, 2 running | β₂ 0.999 wins at epoch 10 and 50, loses at 100 |
| X-029…X-032 | schedule round | training recipe | **running** (node1) | arm 4 trained; scoring now |
| X-049…X-053 | noise curriculum *(unmerged)* | objective | **running** (screen) | — |
| X-012, X-013, X-048 | P17 Phase 2 optimiser arms, Phase 3 | optimiser | designed, blocked | one admitted arm rests on a voided quantity |
| X-033…X-035 | weight negation | regularisation | designed (X-035 deferred by you) | — |
| [S43f] / X-063 | the first v5e pilot | named core | **measured** — D7 = none | — |
| X-064 | tree-structured proofs | sampler / representation | M0–M5 **measured**; `l1seq160` **running** | tree vs sampler is yours |
| X-062 | v5e foundation arm | named core | **superseded** by [S43h] | — |
| [S43h] / X-079 | show the core / deepen the view | named core, view | arms 1–2 **scored at e100** (scorer: neither qualifies) · arm 3 **training**, e100 ~Tue | min-loss draws; arm 3 |
| X-040…X-047 | proposals and infrastructure | — | proposed / superseded | see the last slide |

---

## A1 · R4 — pilot SCMD against a matched autoregressive arm

**Question.** Does masked diffusion beat autoregression on this task at matched size and data —
the claim (C1/C2) the project was founded on?
**What is varied.** The model family only: `s17-pilot40m-scmd` vs `s17-pilot40m-ar`, both 47M,
same corpus, 100 epochs each, same card (node1).
**Pre-registered metric.** Verified pass@1 on the held-out split, paired McNemar (`[S17]`).
**Result.** AR **0.18125** vs SCMD **0.10750** at 200 targets × 4, McNemar **p = 0.0347** — against
SCMD; p = 0.0002 at AR's held-out best. Separately, a zero-parameter one-word-tactic policy closes
**53/200 = 0.265** of the same targets (GAP-M7-007). *Source: `config/gates.toml` retirement block
above `[S17]`; `doc/pass1-audit.md`.*
**What it adds.** The gate was **retired as mis-specified on 2026-08-11** by your decision
(single-success pass@1 mismeasures a diversity method; pass@32+ is the ranking key). What stands:
R4 did not pass, and every later headline must be read against the ambient floor, not zero.
**Status.** Done; gate retired.

---

## A2 · pass@256 saturation (X-025)

**Question.** Where does sampling saturate — does drawing more buy more proofs?
**What is varied.** Draw count, up to 256 per target, on `s17-pilot40m-scmd`, two sampler variants
(baseline and `C1_quota_over_eligible`); 102,400 Lean-verified candidates.
**Pre-registered metric.** Ever-solved targets out of 200, against intervals committed before the
run: baseline in [38, 40], C1 in [52, 59] (`tests/fixtures/scmd_passk_saturation_prereg.json`).
**Result.** Baseline **45** (saturated — flat over the last 128 draws), C1 **64** (still rising;
Chao1 74). Both landed above their intervals. `by aesop` alone closes **45** of the same 200; the
best-of 15-tactic battery **53**. *Source: `doc/pass256-audit.md` §0, §0.4.*
**What it adds.** The baseline sampler's entire 256-draw reach equals one tactic call. C1 is the
first number above the battery — with the caveat that 256 samples vs one deterministic try is a
budget mismatch. The matched AR arm's pass@256 (X-026) was queued on 2026-09-12; **its result is
not located in any committed write-up.**
**Status.** Done (SCMD arm); AR half not located.

---

## A3 · The sampler screen (X-024) and the sampler branch

**Question.** Can inference settings recover proofs the default sampler loses?
**What is varied.** Temperature (0.9, 1.1), denoising steps (64), top-k/top-p families, and the
checkpoint (epoch 1 → 100) on `s29-main150m`, pinned 200, 64 draws.
**Pre-registered metric.** pass@32, read by the three decision rules fixed in
`doc/ceiling-review-2026-08.md` §4 before the arms drew.
**Result.** Temperature and steps sit **at or below** the terminal baseline (0.2436, 0.2498, 0.2380
vs 0.2564). Only checkpoint choice moves anything: held-out-best epoch 67 reads **0.2700**, +1.4 pp.
Epoch 16 already reaches 81% of that. The pre-registered third branch fires: *"the data/objective
ceiling stands: the next round is corpus-side and config-side, not parameter scale."*
*Source: `doc/ceiling-review-2026-09.md` §2.*
**What it adds.** Closes the sampler as a lever and points the project at data and training recipe.
**Status.** Done.

---

## A3b · Accuracy by model and denoising steps

Verified pass@k, `C1_quota_over_eligible` sampler, T 0.7, terminal EMA checkpoints, the pinned 200
`file`-split targets. Each cell is **pass@1 · pass@8 · pass@32**; the second line is the same on the
147-target **ambient complement** (the targets a one-word tactic does not already close).

| model | 32 steps | 64 steps |
|---|---|---|
| pilot-40M `s17-pilot40m-scmd` (47.2M) | **0.1403 · 0.2024 · 0.2452**<br>compl. 0.0365 · 0.0745 · 0.1027 | not measured |
| main-150M `s29-main150m` (145.4M) | **0.1541 · 0.2245 · 0.2564**<br>compl. 0.0484 · 0.0828 · 0.1040 | **0.1473 · 0.2100 · 0.2380**<br>compl. 0.0480 · 0.0774 · 0.0935 |

- **32 steps is the only step count any other model was ever sampled at.** 64 steps was run once, on
  main-150M, as the H11 arm of the sampler branch (A3); no count below 32 or above 64 was ever run.
- At 64 steps every cell is **at or below** its 32-step value, on the aggregate and on the complement.
  That is A3's "H11 answered negatively".
- **Why the two columns are not exactly comparable.** At Ly = 384, 64 steps halves the unmasking quota,
  and the quota then *starts* to limit how many positions unmask per step. So 64 steps is a different
  unmasking policy, not a finer version of the 32-step schedule, and 32-step and 64-step draws cannot
  be paired (`doc/ceiling-review-2026-08.md` §2). The 32-step cells come from 256 draws per target;
  the 64-step cells from 64 draws. The estimator is unbiased at both sizes, but the 64-step cells
  are noisier.

*Sources: 32 steps: `doc/ceiling-review-2026-08.md` §0 (`ceiling_v1/{s29,pilot}-file-strata.json`).
64 steps, pass@32 aggregate 0.2380: `doc/ceiling-review-2026-09.md` §2. **The other five 64-step
figures were scored for this slide on 2026-09-22** by `tools/measure/passk_strata.py` over the
already-verified `ceiling_v1/steps64/verdicts.jsonl` (no new draws, no new Lean checks). They are
written to `ceiling_v1/steps64-strata.json`, and the scoring reproduces 0.2380.*

---

## A4 · main-150M (X-023; S18, S29)

**Question.** Does 3× the parameters (47M → 145M) prove more?
**What is varied.** Model size; same corpus and recipe.
**Pre-registered metric.** Protocol, comparison basis and ranking key in
`tests/fixtures/main150m_eval_prereg.json`, committed before any candidate was drawn.
**Result.** The first run, **S18, is invalid**: its config read the ms32k tokenizer while the corpus
is ms16k-encoded, so every pointer label was read as an ordinary token for all 263,800 steps
(GAP-RUNS-016; the gold-control falsification clause fired at pass@1 0.30). The corrected run S29,
on the 502-target complement: **42** targets vs the pilot's **41**, while two same-tier pilots differ
by 3. *Source: the prereg's 2026-08-16 amendments; P17 results deck slide 12.*
**What it adds.** Scale buys nothing measurable at this data size — consistent with C2's premise
that data, not parameters, binds.
**Status.** Done.

---

## A5 · Encoder kinds — the signature channel (X-028; S30, S34)

**Question.** Does giving the premise encoder structural information (WL-signature channels,
dual keys) improve premise selection, and does selection turn into proofs?
**What is varied.** Encoder kind (`d8`, `cdepth`, `tele-bag`, …), screened at micro tier (11M),
promoted arms trained at pilot tier.
**Pre-registered metric.** Held-out gold-premise pointer MRR at micro (the screen); pass@k at pilot.
**Result.** The micro screen's ~84% MRR gains shrink **~3.5× at pilot scale** (+83.6% → +23.5%,
+78.6% → **+3.7%**), the micro ranking does not reproduce, and on the informative complement the
best-MRR arm solves **3** targets where the control solves **10**. *Source:
`doc/ceiling-review-2026-09.md` §0, §3.*
**What it adds.** "Better premise ranking, fewer proofs" — and the micro-tier screen itself is
implicated: it over-promises by ~3.5×, so every micro-screen promotion needs a pilot transfer check.
**Status.** Done.

---

## A6 · The depth ladder (X-027)

**Question.** At equal body capacity, is the model too shallow or too deep?
**What is varied.** Layer count (5, 7 ×3 seeds, 14, 20) at micro tier, 5,276 steps each.
**Pre-registered metric.** Held-out union loss, ranked (`tests/fixtures/arch_ladder_prereg.json`).
**Result.** l5 **0.431710** best; l7 seeds 0 and 2 0.457; l14 0.489; l20 0.490. The seed-1 l7 arm
stopped at 4,000 steps on 2026-08-19 and its resume is **refused by `ProvenanceDrift`**.
*Source: the batch's own ranking in `data/sweeps/arch.json` on hyperlolipop.*
**What it adds.** Little, by the row's own caveat: micro-tier rankings are measured **not** to
transfer to pilot (A5). It ranks; it cannot measure.
**Status.** 5 of 6 arms; the fork is yours (re-run one arm, re-run six, or publish 5 of 6).

---

## A7 · S37 — the twelve-arm training-recipe screen

**Question.** Which training knobs improve held-out loss when the cosine schedule is actually
completed (every earlier LR/warmup sweep was invalid — GAP-RUNS-019)?
**What is varied.** 12 single-knob arms × 3 seeds, 8 epochs: warmup, β₂, peak LR, dropout, p_tac,
pointer auxiliary loss.
**Pre-registered metric.** ΔNELBO against each seed's own control, promoted only if the sign holds
on 3/3 seeds.
**Result.** **Promoted**: warmup 2000 + β₂ 0.999 (−0.027), warmup 40 + β₂ 0.999 (−0.021), pointer
auxiliary loss (−0.003), each 3/3. **Worse** on every seed: peak LR 6e-4 and 1e-3, p_tac 0.5,
dropout 0.2. Peak LR 1e-4 was worse at 8 epochs but its deficit was **still closing**.
*Source: P17 results deck slide 11; `reports/S37-runs-runs.md`.*
**What it adds.** Produced the `-tuned` recipe every current arm starts from — and, because the
screen is only 8 of 100 epochs, the schedule round (X-029…X-032) exists to test the knobs a
screen that short cannot rank.
**Status.** Done.

---

## P1 · P17 Phase 0 — diagnostics (X-001)

**Question.** Measure curvature and gradient noise at 7 checkpoints so the LR and optimiser knobs
can be chosen from measurements instead of guessed.
**What is varied.** Nothing is trained; instruments read existing checkpoints.
**Pre-registered metric.** Two sanity gates on the instruments themselves (tail-mass band; finite
difference vs autograd Hessian-vector product ≤ 5%).
**Result.** **Both gates FAILED** (tail mass 0.012–0.041 against [0.005, 0.030]; FD vs autograd
16.6%), so **every rule that reads curvature is void**. Pad reweighting (H1) is null on the update
direction (AdamW normalises it away). *Source: P17 results deck slide 5.*
**What it adds.** A negative that bounds the rest of the campaign: nothing downstream may be
chosen from curvature, which is why X-048 blocks one of Phase 2's arms today.
**Status.** Done.

---

## P2 · P17 LR branch ladder — 0b / 0c / 0d / 0j (X-002, X-003, X-004, X-010)

**Question.** Is training in a stochastic-differential-equation (SDE) regime, and would a different
LR train better from a mid-run checkpoint?
**What is varied.** From a frozen checkpoint, constant LR multipliers m ∈ {0.01 … 30} × step
counts n; replicas differ in data order.
**Pre-registered metric.** Collapse of diffusion S(m,n) onto SDE-time m·n (acceptance ≤ 1.125×);
held-out loss per branch.
**Result.** The collapse holds approximately but not to the acceptance everywhere (5 of 8 matched
groups read 1.12–1.15). A one-time drop to ~0.3× the LR lowered **raw-weight** held-out loss by
0.0134 nats at epoch 49 and 0.0146 at epoch 10 — **later withdrawn** (P4). *Source: P17 results
deck slides 6–7.*
**What it adds.** The descent is approximately SDE-like, and a late LR drop helps the raw weights
— but that is not the object a run ships.
**Status.** Done.

---

## P3 · P17 stability — the catapult and the repeats (X-005…X-009)

**Question.** Where does training become unstable, and are the loss spikes at high LR a property of
the LR or of the data order? The campaign's central hypothesis (H-CAT): SDE breakdown and catapult
onset are **one** threshold.
**What is varied.** 13 LR multipliers up to 360× (0e/0e-b), per-step update norms (0g), and six
repeats at fixed multiplier (0h/0i).
**Pre-registered metric.** Onset multiplier of each phenomenon; amendment 14 stated its
determinism prediction before the data.
**Result.** The instability limit is bracketed at **240 < m ≤ 360** — far above the shipped rate;
breakdown of the SDE picture sits at 10 < m* ≤ 15. **H-CAT is refuted**: two thresholds in a definite
order (p = 0.0018). The determinism prediction failed at the first repeat — determinism is local.
*Source: P17 results deck slides 0, 8, 9.*
**What it adds.** The shipped peak LR is nowhere near unstable; "raise it to the stability limit"
and "it is too high" are both closed.
**Status.** Done.

---

## P4 · P17 Phase 0k — does the LR gain survive EMA? (X-014)

**Question.** P2's gain was measured on raw weights; runs deploy the EMA (exponential moving
average) weights. Does it survive?
**What is varied.** Same LR ladder, scored on EMA weights.
**Pre-registered metric.** Amendment 25's rule: an EMA gain of m = 0.3 over m = 1 below 0.004 nats
**withdraws** the headline.
**Result.** EMA gain **−0.000783** at n = 1000 (6.0 SE) — negative. **The headline is withdrawn.**
*Source: P17 results deck slide 0; `doc/p17-lr-schedule.md`.*
**What it adds.** Removes the one actionable LR claim P17 produced. EMA and a lower LR do
overlapping work, which is why `ema_decay` (X-046) is now a proposal.
**Status.** Done.

---

## P5 · P17 Phase 1 — the objective screen (X-011)

**Question.** Do objective changes — pad weighting, `<eos>` termination, CART, LR spread — improve
the model?
**What is varied.** 8 arms × 3 seeds, 8 epochs, each against its own seed's control.
**Pre-registered metric.** Δ held-out content loss < 0 **and** pointer top-1 not lower, on all three
seeds; then a termination guard (emitted length, splicing) on any promoted arm.
**Result.** `cart` lowers content loss by **0.196** on every seed — and its proofs are **2.0–2.8×
longer** relative to gold than its control's on 3/3 seeds, so the guard **kills it** and every
promoted arm. LR `spread` and `cycle` are the two worst arms (+0.22, +0.31 nats). `eos` fails.
*Source: P17 results deck slides 5b, 19b.*
**What it adds.** The loss key could not see the failure the guard caught — a loss gain can buy
worse proofs. The pulled `cart` pilot saved 1.5 card-days.
**Status.** Done — no objective change adopted.

---

## P6 · P17 Phase 2 — the D2 gate: does held-out loss select the proving checkpoint?

**Question.** If held-out loss bottoms at epoch 49 and rises after, should runs ship the loss-best
checkpoint?
**What is varied.** Checkpoint (epochs 30/50/74/100 of `s37-tuned-pilot`), drawn and Lean-verified.
**Pre-registered metric.** Complement pass@32 and ever-solved, paired McNemar.
**Result.** Epoch 50 (loss minimum, 0.2223) vs epoch 100 (terminal, 0.2499): **40 vs 40 targets,
p = 1.0000**, with 36 of 502 flipping each way. A 0.028-nat improvement bought **zero** proofs.
*Source: P17 results deck slide 19b.*
**What it adds.** **Held-out loss is not a model-selection signal for proving at pilot tier.** Every
loss-keyed experiment still running (the schedule round, the noise curriculum) must be read with
this in mind — which is why the schedule round's pass@32 secondary key is not optional.
**Status.** Done.

---

## X-020 · Fixed-K capacity re-score

**Question.** Are method differences invisible because models are scored with more premise slots
than they can handle?
**What is varied.** The number of slots at evaluation (K = 4, 8, 16, 32) and `gold_only`, across
model pairs.
**Pre-registered metric.** Ever-solved McNemar at fixed K per pair (`tests/fixtures/kcap_prereg.json`).
**Result.** corpus_v3 vs control: **no effect detectable**, seed 0 and seed 1 (k8 p = 0.76), with
the direction flipping between seeds. *Source: commit `bf95226`.* Verdicts for the other pairs
(tuned vs control, AR vs SCMD, main vs pilot) exist on disk but **are not located in a committed
write-up**.
**What it adds.** corpus_v3's extra 66 libraries do not move proving even where the model has
capacity to use them.
**Status.** Drawn and verified; partly reduced.

---

## X-021 · K-capacity training arms (K8, K16)

**Question.** Proving falls as BASE grows to 32 slots — does *training* with fewer slots help?
**What is varied.** Training slot count: K = 8 (seed 0) and K ~ U{8,16} (seeds 0 and 1), 100 epochs.
**Pre-registered metric.** Pass@k at the terminal checkpoint, within-card pairs.
**Result.** The terminal draws ran as a **pathology taxonomy** screen, which cannot produce pass@k;
the Lean verification that would is **not scheduled**. Held-out loss for all three arms was scored
21–22 Sep (X-054) and **is not yet read**.
**What it adds.** Nothing yet. One arm per configuration also confounds seed with configuration.
**Status.** Trained; its question is unanswered.

---

## X-054 · The held-out re-scoring family

**Question.** Put every completed 100-epoch pilot arm on one paired held-out design, so arms from
different campaigns compare.
**What is varied.** The arm (tuned, controls, K8, K16, corpus_v3 variants).
**Pre-registered metric.** EMA held-out loss, 8 draws, design `6400b145b6c84fa5` (v2 corpus) or
`310bafee303fa203` (v3).
**Result.** The one read so far (`doc/lr-review-2026-09-20.md` §6): **β₂ = 0.999 wins at epochs 10
and 50 and loses at epoch 100**, while the β₂ = 0.95 control does not turn — S37's 8-epoch ranking
inverts at run length. The other six v2 curves are complete and **unread**.
**What it adds.** The reason the schedule round exists: the tuned recipe overfits after epoch ~49.
**Status.** v2 8/8 done; v3 1 of 3 done (`s37-v3-pilot-s1`, 22 Sep 11:22Z, unread), 2 running.

---

## X-029…X-032 · The schedule round — four arms, one knob each

**Question.** Can the post-epoch-49 degradation be removed by the schedule, by regularisation, by
the budget, or by a lower peak LR — without giving the early gain back?
**What is varied.** One knob each off `pilot40m-tuned`: **X-029** WSD instead of cosine · **X-030**
peak LR 1e-4 · **X-031** decoder dropout 0.1 · **X-032** 50 epochs instead of 100.
**Pre-registered metric.** Primary: held-out loss paired against `s37-tuned-pilot` (design
`6400b145b6c84fa5`). Secondary, **required**: verified pass@32 on the complement with the ambient
floor beside it — because of P6.
**Result.** None yet. X-032 trained (2026-09-21) and is being scored now; the secondary key is
**scheduled nowhere**.
**What it adds.** The first test of the schedule at the length a run actually uses.
**Status.** Running on node1, sequentially by design; last arm ~26 Sep.

---

## X-049…X-053 · The noise curriculum *(unmerged branch)*

**Question.** Does moving the distribution of training noise levels over training change what the
model learns, beyond its end state? Your direction is low-noise-first (P1, P3, P4); the literature's
is the mirror (P2). X-053 asks whether "noisy first" protects against memorisation only when the
conditioning is noised too.
**What is varied.** The mask-rate distribution and its path: controls (C1), static endpoints
(E1–E4), paths (P1–P4); X-053 adds conditioning noise.
**Pre-registered metric.** Screen: EMA held-out loss vs the same seed's control. An arm is
**eliminated** if worse on all 3 seeds, or if its pointer top-1 is below control on all 3. **The
screen promotes nothing** — X-052's 100-epoch pair decides (`tests/fixtures/tcurr_prereg.json`).
**Result.** None yet.
**What it adds.** The only running experiment on the objective since P5 closed its line.
**Status.** Screen running: seed 0 on third:0 (since 07:41Z), seed 2 on the 4090 (since 11:23Z); seed 1 starts on top:0 ~14:25Z today.

---

## [S43f] / X-063 · The first v5e pilot — does a named core beat `none`?

**Question.** On the v5e view, does naming a core of constants (`lean_core`, `top100`) raise verified
pass@32 over the no-core arm `none`, on the ambient floor's complement?
**What is varied.** The named core (none / lean_core / top100) × seed (1, 2); pilot-40M, 100 epochs.
X-063 registers the orchestrator-run evaluation (draws, Lean verification, scoring).
**Pre-registered metric.** Each named-core arm's paired gain over `none` at the same seed, pass@32
on the 881-target complement, and the three-arm rule D7 (`[S43f]` in `config/gates.toml`).
**Result.** Quoted from `doc/s43f-report-2026-10-10.md` §3: `none` s2 pass@128 **0.1411** on the
complement; `lean_core` trails `none` by **0.013–0.032 at pass@32** across the two seeds;
`top100` s2 trails by **0.0274**. The report calls these arm-level differences of means, "not the
decision". The decision, quoted from `doc/v5e-postmortem-2026-10-12.md` §0 (`2b5321a`): **"D7 = `none`"**, with
paired gains `lean_core` **−0.0226 [−0.0331, −0.0122]** and `top100` **−0.0245 [−0.0347, −0.0144]**.
The committed `score/` reads "UNREAD" because of a scorer-invocation defect (no `--population`, no
`--r9`); a scratch rescore moves no number.
**What it adds.** The verifier and floor controls (gold accepted 997/1,000, floor 119/1,000), and
the motivation for X-064: about two thirds of complement draws fail on syntax.
**Status.** MEASURED; written up in the v5e post-mortem. `score/` was replaced by the validity-complete rescore on 2026-10-13 (the original is kept).

---

## X-064 · Tree-structured proofs — feasibility (M0–M5), and the `l1seq160` re-read

**Question.** Is generating proofs as Lean `Syntax` trees worth building, given that most [S43f]
draws fail on syntax?
**What is varied.** M0: the sampler (off / seqprefix / seq / l1seq / l1) on `none` e100, within card.
M1–M4: census, round trip, goals at tactics and holes. `l1seq160`: seq+early stop vs default at
pass@128, all 1,000 targets, three arms.
**Pre-registered metric.** Report-only guide values in the plan; no `gates.toml` row.
**Result.** Quoted from `doc/x064-morning-2026-10-12.md` (`exp/tree-fullcorpus`): the tree is
exact (R1 = R2 = 1.0 over 186,012 rows); sequential commitment cuts syntax failures **0.64 → 0.125**
(seed 1) and **0.68 → 0.154** (seed 2), and pass@1 roughly triples. The erratum (`1b89808`) adds
that seq costs **14.8–17.9×** per draw, and at matched compute its gain is **not significant**.
`l1seq160`'s first 200 targets, quoted from the v5e post-mortem §4b (`750d952`, report-only, one seed): `none` complement pass@32 **0.122 → 0.215** under the sequential sampler (+0.093 [+0.050, +0.137]); the core arms still trail `none`; sequential costs 4.2–7.6× per candidate.
**What it adds.** It weakens the tree's main motivation, and makes the sampler the cheaper lever.
Tree vs sampler is the maintainer's decision (§6 of the report).
**Status.** M0–M5 MEASURED; `l1seq160` RUNNING on 4 cards (ETA Tue 13 Oct, derived).

---

## X-062 · The v5e foundation arm *(superseded by [S43h])*

**Question.** Does a static foundation core (401 Lean 4 core constants, chosen for
identifiability) raise verified pass@32 over [S43f] `none` at the same seed?
**What is varied.** The core: `foundation` vs [S43f]'s `none`, seeds 1 and 2.
**Pre-registered metric.** The [S43g] draft (spec §10, `orch/v5e-foundation-pilot`). It was never
put into `config/gates.toml`.
**Result.** None. Never run.
**What it adds.** The design pattern [S43h] reuses: no epoch fallback, draws pinned to `none`'s
cards, and an inert-first commit order.
**Status.** **SUPERSEDED by [S43h]** (maintainer, 2026-10-13). A core constant that is named but
never shown is what made [S43f]'s core arms lose, and a static foundation core repeats it. Its held
supervisors on third were stopped on 2026-10-13.

---

## [S43h] · The [S43f] follow-up — show the core, or deepen the view *(all three arms scored at epoch 100; no arm qualifies)*

**Question.** Three questions, each against [S43f]'s reused `none`:
(1) Does a static core help once its constants are **shown** like every other constant
(`lean_core_shown`, 164)? (2) Does it help more with 1,164 Init constants (`init_shown`)? (3) Does a
deeper view help `none` (`none_deep`: structure fields, owners, instances, depth-2 ancestors)?
**What is varied.** One axis per arm; 2 seeds × 100 epochs each. Arms 1–2 present exactly `none`'s
slots, order and K (pinned on 1,000 targets).
**Pre-registered metric.** Per arm: pass@32 gain over `none` greater than 0 at both seeds, with a
95% target-bootstrap CI of the two-seed mean excluding 0. Headline on [S43f]'s ConfidenceSampler;
the sequential sampler is report-only. Launch code must carry `bd0f6dd` (CF-18).
**Result.** The owner's write-up is not located. The scorer's own pre-registered rows at epoch 100, all eight runs drawn and verified (`/data/scmd/data/s43h_v1/score-final/measurements.json`, 2026-10-22 09:16Z), quoted: `eval.s43h_qualifies.lean_core_shown` **false**, `eval.s43h_qualifies.init_shown` **false**, `eval.s43h_qualifies.none_deep` **false**. `paired_gain_ci95`: lean_core_shown [−0.011246, 0.008014], init_shown [−0.013583, 0.004535], none_deep [−0.021203, −0.005096] — the deeper view's interval lies wholly below 0. The min-validation-loss paired read is not computed (the scorer reads 16/50/last only).
**What it adds.** The direct test of the post-mortem's mechanism: named but never shown.
**Status.** Registered as **X-079**. **Arms 1–2 SIGNED** (`ae7ffc8`) and RUNNING: `lean_core_shown` on third since 2026-10-13 03:05Z, `init_shown` on top since 09:47Z / ~10:05Z. The epoch-16 stop-clause reads are armed on node1. Arm 3 (`none_deep`) signed 12:35Z and placed on the 5080s after arms 1–2. Epoch-16 stop clause, arm 1: s2 0.6891, s1 0.6938 (bar 0.5), so it does not fire. **2026-10-16:** a site power loss (Thu 15:55Z) killed every run on the three workstations. `lean_core_shown` s2 had already completed. The other three arm-1/2 runs resumed at e96/e88/e91 and end today; arm 3 `none_deep` s1 resumed at e2 (third GPU1, ETA Tue 20 Oct [m-rate]), and s2 starts on top GPU0 tonight. Headline and interim draws re-armed on `draw_hosts` (node1 s1, ws-rtx4090 s2) — the seed-2 partial draw is quarantined, not used. **2026-10-17:** the maintainer dropped e16/e50; reads are epoch 100 + each run's min-validation-loss epoch. Arms 1–2 + `none` scored at epoch 100 (13:42Z); 3 of 6 min-loss groups verified, the rest held partly by node1's driver mismatch (from 20:05Z). Arm 3 trains on top's two cards, epoch 100 ~Tue 20 Oct [d]. Curves and pass@k: `scmd-s43h-curves-2026-10-17.html` (Dropbox). **2026-10-21:** arm 3 is trained on both seeds. Its epoch-100 draws are done (node1 03:27Z, ws-rtx4090 06:17Z). Its min-loss draws (s1 e98, s2 e99) land ~14:55Z / ~17:10Z [d]. Verification and scoring follow, and nothing is read yet. **2026-10-22:** every group verified and scored (09:16Z); the min-loss paired read awaits the owner's scorer extension.

---

## Designed, not run — and proposals

| id | what | why it is not running |
|---|---|---|
| X-012 / X-048 | P17 optimiser arms: Muon hybrid, WSD + cooldown β₂, SAM, 4× batch | one admitted arm's trigger reads the voided curvature instrument (P1) |
| X-013 | P17 combined arm with verified draws | waits on X-012 |
| X-033 / X-034 | weight negation every 20 epochs, 200-epoch pilot, 2 seeds per arm | the in-loop instrument is not built (CODE NONE) |
| X-035 | AR branch with negation / weight decay / late dropout | deferred by you on 2026-09-19; node1-only |
| X-022 | off-the-shelf reference arms | dead: needs a re-priced timeout, not a retry |
| X-046 | vary `ema_decay` | proposed; worth more after the schedule round reports |
| X-047 | `weight_decay` under repetition | proposed; the matched-comparison rule may forbid adopting a result |
| X-040 | low-LR confirmation at a second checkpoint | superseded by X-030 |
| X-041…X-045 | harness fixes: GPU leases for scoring jobs, declared durations, backup-safe readers, declared resolution | infrastructure, not experiments |
