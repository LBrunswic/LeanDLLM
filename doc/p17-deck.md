# P17 — the learning-rate campaign

**What was measured, what it settled, and what it says about the 30% barrier**

2026-09-18 · node1 · `p17/lit-round2`

*Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
emits a report. Every figure names the artifact it was reduced from.*

---

## Slide 0 · How to read this deck

Three passes, in order:

1. **§1 Notation** — every symbol used later is defined once, here. No symbol appears in a
   later slide that is not in the table.
2. **§2–§7 The campaign** — what P17 asked, what the literature predicted, what each phase
   measured, and where the two disagree.
3. **§8–§10 The barrier** — the 30% figure decomposed, and an honest account of which sweeps
   move it and which do not.

**The question this phase was launched on, and the answer — both stated before anything else,
because the campaign spent three days on instruments and nearly lost the question:**

> **Asked** (amendment 2, 2026-09-16): *is the descent ODE-like — drift-dominated — or
> random-walk-like?*
>
> **Answered** by `drift² = D − S/2`, the model-free split, measured 2026-09-17: **it is a
> continuum in η, not a phase.** At matched SDE-time the directed fraction of the motion runs
> **0.750 at m = 1 down to 0.212 at m = 20**, monotonically. At the shipped learning rate roughly
> **half** of every step's displacement is unproductive diffusion.
>
> **And that is why lowering η wins at less proper time.** Lower η buys fewer SDE-time ticks but a
> larger directed share of each — a race the drift side wins in the measured range, worth
> **+0.0134 nats** at epoch 49 and **+0.0146** at epoch 10.

**The one-sentence summary, so nothing below is a surprise:**

> **The peak learning rate is right. The SCHEDULE IS TOO LONG.**
>
> At a **fixed epoch**, lowering η improves held-out loss — **+0.0134 nats** at epoch 49,
> **+0.0146** at epoch 10, both ~100 SE. But **along the run**, held-out loss bottoms out at
> **epoch 68** and gets **0.0092 worse** over the last 32 epochs — *while η is falling by 3.1×
> across exactly that span*. Lower η helps; more epochs hurt; the cosine only reaches the useful
> low-η region by spending the repetition that ruins it.
>
> **So anneal over ~68 epochs, not 100.** Upward the axis is closed — 3e-4 beats every arm tried,
> and the headroom to instability is not headroom to benefit.

**And the campaign's own central hypothesis is refuted.** H-CAT held that the SDE-collapse
breakdown *is* the catapult — one threshold, "which is the whole hypothesis". Phase 0d says they
are two thresholds in a definite order. **Two of the campaign's metrics were also corrected after
the fact**, each for the same reason: a statistic averaged over an axis it was not valid on.

> **So the headline of this deck is a failed prediction and two corrected metrics, not a result.**
> That is stated here, on the first slide, because a campaign whose refutations are easier to find
> than its confirmations is the one worth trusting. Slides 9, 10 and 15 are where they live.

---

## Slide 1 · Notation — every symbol used in this deck

### Training and optimiser

| symbol | definition | SCMD's shipped value |
|---|---|---|
| **η** | learning rate (step size) at the current step | — |
| **η₀** | the learning rate *at the branch point* — the cosine schedule's value at the checkpoint a branch resumes from | 1.6662e-4 @ step 131900 (epoch 49); 2.9426e-4 @ step 26380 (epoch 10) |
| **peak LR** | the cosine schedule's maximum, reached after warmup | 3e-4 |
| **warmup** | steps of linear ramp from 0 to peak LR | 2000 |
| **β₁, β₂** | AdamW's gradient and squared-gradient decay rates | 0.9, 0.95 |
| **B** | batch size in examples (micro-batch × accumulation) | 64 = 16 × 4 |
| **clip_norm** | global gradient-norm clipping threshold | 1.0 |
| **‖g‖** | gradient norm, *before* clipping (`grad_norm_preclip`) | — |
| **‖Δθ‖** | per-step update norm, ‖θ_t − θ_{t−1}‖ — added as a trace column at `cb681e1` | — |
| **θ** | the full parameter vector; **θ₀** is its value at the branch point | — |
| **d** | the number of trainable parameters (so `√d` is the norm of a vector with unit entries in every coordinate) | 47.2M (pilot-40M) |

### The branch experiment — the instrument all of Phases 0b–0e use

A **branch** resumes training from a frozen checkpoint θ₀ with the learning rate multiplied by a
constant **m**, runs **n** steps, and is repeated over **replicas** r that differ only in their
data-order seed.

| symbol | definition | why it is the right quantity |
|---|---|---|
| **m** | **multiplier** — the branch's LR as a multiple of η₀. `m = 1` is the trajectory the run would have taken | isolates the LR axis with everything else held fixed |
| **n** | **steps taken** since the branch point | — |
| **t** | **SDE-time**, `t = m·n` | the natural clock of the stochastic-differential-equation description: doubling η and halving the steps is the same amount of diffusion |
| **r** | **replica index** — same θ₀, same m, same n, different data order | replicas are the only source of spread |
| **S(m,n)** | mean pairwise squared replica distance, `⟨‖θ_r − θ_r'‖²⟩` | **pure diffusion by construction** — the drift is identical across replicas sharing a schedule, so it cancels in the difference |
| **D(m,n)** | mean squared displacement from the branch point, `⟨‖θ_r − θ₀‖²⟩` | total motion: drift *and* diffusion |
| **drift²** | `D − S/2` | a **model-free** split of D into directed and random motion — no fitted parameter |
| **drift²-frac** | `drift² / D` | the fraction of the branch's motion that is productive |

### Exponents — all are log-log slopes, all dimensionless

| symbol | definition | reference values |
|---|---|---|
| **β_S** | `d log S / d log n` at fixed m | **1** = ordinary diffusion (random walk); **0.3** = "classical", the relaxing/ODE-like regime the campaign pre-registered as `classical_beta` and searched for |
| **γ_D** | `d log D / d log n` at fixed m | **1** = pure diffusion; **2** = ballistic (drift-dominated) |
| **α_S** | `d log S / d log m` at fixed n | tied to β_S by the Itô identity `α_S − β_S = 1` |
| **collapse spread** | `max(S/m) / min(S/m)` over cells at matched t | **1.0** = the SDE description holds exactly. Phase 0c's acceptance was **≤ 1.125** |

### Curvature and noise

| symbol | definition | value measured |
|---|---|---|
| **λmax** | largest eigenvalue of the loss Hessian | 405,985.24 @131900 |
| **adam_threshold** | `38/η₀` — `cohen2022adaptive`'s stability limit for AdamW at β₁ = 0.9 (the analogue of plain GD's `2/η`) | 228,063.9 @131900 |
| **SLQ** | Stochastic Lanczos Quadrature — estimates the *spectral density*, not just the top eigenvalue | — |
| **mass_above_adam_cutoff** | fraction of the Hessian's **spectral mass** above `adam_threshold` | 1.5268e-07 (against an `edge` trigger of 0.7) |
| **B_simple** | McCandlish *et al.*'s gradient-noise-scale estimate of the critical batch size | 775–2326 examples (against B = 64) |

### The catapult ladder — Phase 0e's metric, stated in full

| symbol | definition |
|---|---|
| **peak/loss₁** | the **maximum training loss over the first 50 steps** of a branch, divided by the loss at step 1. **The 50-step window is part of the definition**, not a caveat: searched over the full 300-step trace instead, the low-m absolute peaks rise by up to **1.42×** (m=6 r1: 0.375 at step 49 against 0.531 at step 134), because there the global maximum is the noisiest step of a long random walk rather than an excursion. At m ≥ 14 the two readings agree exactly — the excursion dominates the walk |
| **rise count** | the number of *consecutive increasing* steps immediately preceding the peak. The **coherence** check: a catapult is a monotone climb, noise is a single spike. **It saturates above onset** — past onset the whole excursion fits inside one step, so rise falls back to 1 |
| **onset** | the smallest m at which a branch shows a coherent rise-and-recover excursion |

### Conventions

- A backticked `authorYEARword` is a **BibTeX key** in `references/scmd.bib`, with an archived PDF
  at `references/pdf/` and verbatim quotes at `references/notes/<key>.md`.
- `m ∈ {15, 20}` is ordinary set membership. `S/m` at "matched t" means the two cells have equal
  `t = m·n`, reached with different (m, n).
- An **arm** is one configuration in a sweep; every arm is named in the table that first reports it.

### Evaluation

| symbol | definition |
|---|---|
| **pass@k** | probability that at least one of k sampled proofs verifies in Lean, Codex's unbiased estimator, requiring n > k draws |
| **NELBO** | negative evidence lower bound — the masked-diffusion training/held-out objective. **Lower is better** |
| **ΔNELBO** | an arm's held-out NELBO minus *its own seed's control*. **Negative = the arm won** |
| **MRR** | mean reciprocal rank of the gold premise under the pointer head. **Higher is better.** *Not* proving — three arms have gained MRR and lost proofs |
| **ambient floor** | the pass@k a **zero-parameter** 15-tactic battery scores on the same targets |
| **complement** | the targets the ambient battery does **not** close — the population where proving is actually measured |
| **EMA** | the exponential moving average of the weights, decay 0.999 (`scmd/train/ema.py`). §8.1 evaluates it, so it — not the trained parameters — is a run's deployable artifact. A number is **raw-scored** or **EMA-scored**, and the two are different objects |
| **`design_sha`** | the hash of a held-out evaluation's population, epoch, draw grid and batching. Two numbers are comparable only if theirs agree |
| **`[m]`** | a figure measured by this repo, never edited once committed |

---

## Slide 2 · What P17 was launched to explain

**The trigger** (`tests/fixtures/p17_prereg.json`, 2026-09-16). A wiring audit found no wiring
error — configs reached training, pointer→slot resolved 1.000 in every band, each model scored from
its own checkpoint. So the failure is real, not plumbing.

**The number any fix must move:**

> full-output pointer top-1 at t = 1 on 3–8-premise **train** rows: **0.053** — chance —
> while the model picks *a* gold slot **88%** of the time.

The model knows which slots are gold. It cannot say *which one*. Five hypotheses were
pre-registered:

| | hypothesis | prior at registration |
|---|---|---|
| **H1** | `<pad>` over-weighting distorts the Adam-preconditioned update direction | null-leaning |
| **H2** | CART's context-adaptive `t_weight` re-weights toward content | the maintainer's reading |
| **H3** | `<pad>` doing double duty as filler *and* terminator costs proofs at sampling | open |
| **H4** | **the learning rate is set without reference to the stability limit or the critical batch** | open |
| **H5** | Adam under-learns tail classes; Muon or SAM is the lever | open |

**This deck is H4's answer.** H1 and H2 are answered in Slide 5; H3 and H5 are unrun.

---

## Slide 3 · Theoretical grounding — four reference tiers, 45 entries

Every entry has an archived PDF and verbatim quotes checked mechanically by
`tests/unit/test_refs_quotes.py`. **Nothing in any tier is adopted**, and no number from them
reaches `whitepaper.md` or `config/gates.toml`.

| tier | n | added | surface | doc |
|---|---|---|---|---|
| **K** | 19 | 2026-09-16 | `<pad>`/`<eos>` in diffusion LMs, schedules under repetition, measurement instruments, optimisers | `doc/p16-literature.md` |
| **L** | 7 | 2026-09-17 | Langevin/SDE models of SGD, edge-of-stability, the noisy quadratic model | `doc/p17-langevin-eos-literature.md` |
| **M** | 3 | 2026-09-18 | the catapult / large-LR phase | `doc/p17-catapult.md` |
| **N** | 16 | 2026-09-18 | round two — five lanes K/L/M left open | `doc/p17-literature-round2.md` |

**The claims that made predictions, and where they come from:**

- `cohen2021eos` — full-batch GD drives λmax to **2/η** and holds it there ("edge of stability").
- `cohen2022adaptive` — the adaptive analogue: AdamW's *preconditioned* sharpness equilibrates at
  **38/η** at β₁ = 0.9. **This is the constant every P17 curvature rule was written against.**
- `andreyev2024eoss` — mini-batch SGD stabilises **Batch Sharpness**, not λmax, so λmax is
  *suppressed below* the threshold. Predicts exactly the pattern SCMD's SLQ found.
- `mandt2017sgdbayes` — constant-η SGD circulates a **stationary distribution**. Lowering η gives a
  *smaller floor*, not a slower walk to the same one.
- `lewkowycz2020catapult` — above a critical η the loss **grows**, curvature **drops**, and the
  trajectory **re-converges** to a flatter region. Distinct from divergence.
- `zhu2023quadraticcatapult` — the phases are **ordered**: `η_crit < η < η_max` is catapult,
  above `η_max` is divergence.
- `zhang2019nqm` — the noisy quadratic model; its `g(t)` **saturates** past a critical scale.
- `jastrzebski2018three` — **η/B** is the control variable; schedules can be swapped for batch schedules.
- `kunin2023limitingdynamics` — long after performance converges, networks keep moving by
  **anomalous diffusion** with exponent c ∈ [1.075, 1.616]. *Measures SCMD's γ_D, under another
  name, with the same estimator, from the same kind of resumed checkpoint.*

**A scale caveat that applies to all of them.** Every entry is single-pass, most are
autoregressive decoder-only, and the catapult tier is derived for **squared loss under plain
gradient descent at initialisation**. SCMD is a 47M masked-diffusion encoder–decoder branching
from **mid-training AdamW checkpoints** at ~100 epochs over 21M tokens. Round 2 searched
specifically for a mid-training-checkpoint catapult study and **found none** — recorded as a
negative result in `references/SOLUTIONS.md`'s house form.

---

## Slide 4 · The phase map

| phase | what it did | host | status |
|---|---|---|---|
| **0** | gradient/curvature diagnostics at 7 checkpoints; the pad, CART, ε and peak-LR rules | node1, ws-rtx4090, ws-rtx5080 | **done — two sanity gates FAILED** |
| **0b** | SLQ spectral density + Monte-Carlo noise; the first branch grid (m ≤ 3) | hyperlolipop | **done** |
| **0c** | the (m, n) lattice: m ∈ {0.1, 0.3, 1, 3, 10, 30} × n ∈ {100, 300, 1000}, + m=1 to n=3000 | node1 | **done** |
| **0d** | m ∈ {15, 20} at n chosen to hit the *same* SDE-times — narrows the breakdown; **gains `--trace`** | hyperlolipop | **done — reduced in this deck for the first time** |
| **0e** | the catapult ladder: 13 multipliers from m=6 to m=360, per-step traces | hyperlolipop | **done, 45 records** |
| **0e-b** | @26380 at multipliers matched on **absolute η**, 3 replicas, + the ‖Δθ‖ column | hyperlolipop | **queued** |
| **0f** | endpoint sharpness — the catapult's *mechanism* | — | **scoped, unstarted** |
| **1** | 10 arms × 3 seeds at 8 epochs (pad, `<eos>`, CART, spread, cycle) | 3 hosts | **not started** |

---

## Slide 5 · Phase 0 — three answers before any arm ran

**Two pre-registered sanity gates FAILED, and the consequence is the most important single fact
in the campaign.**

| gate | bound | measured | diagnosis |
|---|---|---|---|
| tail-mass fraction | [0.005, 0.030] | **0.012–0.041** | a **band mis-set**, not a fault — `pad_share.py`'s 1.2% used t midpoints 0.125–0.875 while the diagnostics draw t ~ U(0.001, 0.999), and tail mass *rises* with t (0.65% → 3.1%). Records are USED |
| finite-difference vs autograd Hessian-vector product | ≤ 5% | **16.6%** | it compared the *shifted raw* λmax after a dominant negative eigenvalue. The preconditioned value the rules read agrees to **0.014%**. FD is fine — **but the 20-iteration power iteration is unreliable in itself**: S jumps 16.7 → 2.2 → 8.9 across *adjacent* checkpoints, several runs hit the iteration cap, some are negative |

> ### ⇒ Every rule reading curvature is VOID
> `peak_lr` stays at `base_peak` 3e-4 · `wsd_cooldown_beta2` is not admitted · SAM's sharpness
> branch is dead. **Three of P17's levers were designed to be admitted by an instrument that
> cannot currently produce a reading.** The 38/η constant is untouched as a fact; it is void as a
> *trigger*.

**And the hypothesis P17 was named for returned null before any arm ran:**

- **H1 (pad direction) — REFUTED as predicted.** `1 − cos(θ) ≤ 4.4e-4` between the re-weighted and
  baseline update directions **even at w = 0.01**, a 100× down-weight. The cosines are
  essentially 1: AdamW's per-coordinate normalisation absorbs the reweighting. `byrd2019importance`'s
  prior was right.
- **H2 (CART) — REFUTED on the measured channel.** *Every* p lowers content alignment, gain
  −0.052 to −0.065.
- **H5 (Muon) — NOT ADMITTED**, a narrow miss: pointer share 0.525 → 0.288, ratio 0.55 against a
  0.5 trigger. SAM was admitted on its gap branch (0.0136 → 0.0428, 3.2×).
- **`B_simple` = 775–2326 examples against a batch of 64** ⇒ `batch_x4_malladi` **admitted, and it
  has never run.**

---

## Slide 6 · Phases 0b/0c — the SDE picture, and where it breaks

**The design.** `S` is pure diffusion *by construction* — replicas share one schedule and one data
stream per r, so the drift cancels in `θ_r − θ_r'`. That makes `drift² = D − S/2` a model-free
split with no fitted parameter. If the stochastic-differential-equation description is valid, the
whole grid collapses onto **`S = m · g(t)`** with `t = m·n`: one curve, not one per multiplier.

**It does collapse — and it stops.** Iso-SDE-time groups, `S/m` at matched t
(`/data/scmd/data/lr_branches/s37-v2-control@131900`, reduced by `tools/measure/lr_branches_read.py`):

| t | multipliers present | spread |
|---|---|---|
| 300 | 0.3, 1, 3 | **1.040** |
| 1000 | 1, 10 | **1.036** |
| 3000 | 1, 3, 10 *(Phase 0c)* | **1.094** |

Three decades of SDE-time, multipliers spanning 100×, agreeing to ≤ 1.125×. **The SDE description
is not assumed here — it is verified directly on the real trajectory**, which `li2021sdevalidity`
calls infeasible. The replica-spread design routes around its infeasibility argument, which is
about *simulating* an SDE.

### The question was about DRIFT, and the campaign tested it with a statistic that has no drift in it

**The framing this phase was launched on** (`p17_prereg.json`, amendment 2, 2026-09-16, verbatim):

> *"SGD/Adam is **ODE-like along directions where η × (preconditioned) curvature is small and
> random-walk-like where it is not**; the training-loss curve cannot show which … so the regime is
> measured directly."*

That is a question about the **composition** of the motion — how much of it is directed, how much is
noise. **The instrument that answers it was built one day later** (amendment 3, 2026-09-17):
`drift² = D − S/2`, a **model-free** split with no fitted parameter, valid because `S` is pure
diffusion by construction. It was measured on both checkpoints and read correctly at the time —
*"at the shipped peak LR, roughly half of every 1000-step branch's displacement is unproductive
diffusion."*

**And then the arbiter stayed `classical_beta = 0.30`, a threshold on `β_S` — the growth exponent of
`S`, the quantity from which the drift has been algebraically removed.** The campaign asked whether
the descent is drift-dominated and tested it with the one statistic that cannot see drift.

> ### What the right instrument says, on data in hand since 2026-09-17
>
> | m | 0.1 | 0.3 | 1 | 3 | 10 | 15 | 20 | 30 |
> |---|---|---|---|---|---|---|---|---|
> | `drift²/D` at n = 1000 | **0.696** | 0.635 | **0.538** | 0.458 | 0.499 | 0.631 | 0.407 | 0.397 |
> | at matched `t = 3000` | — | — | **0.750** | 0.458 | 0.283 | 0.227 | 0.212 | 0.231 |
>
> **The regime is a continuum in η, not a phase transition.** At matched proper time the directed
> fraction runs **0.750 → 0.212** as η rises 20×, monotonically. There is no threshold to cross;
> there is a ratio to price. **`classical_beta = 0.30` could never have fired** — not because SCMD
> sits in one regime, but because `β_S` is blind to the axis the question is about.

**Everything the catapult phases measured is downstream of that null**, and remains true — the onset,
the non-divergence, the cell-dependence. But the null itself was an instrument artifact, and the
question it was standing in for had already been answered by the split in the same records.

---

**The classical regime was not found — and the search was too narrow to exclude it. Both halves
matter and the campaign has been reporting only the first.**

`β_S` over the 11 valid segments at m ≤ 10: **0.8066 … 1.0418**. `g(t) ≈ t^0.9` across three
decades. `classical_beta = 0.30` is not reached anywhere in the grid that ran.

> ### Three reasons that is a weak null
>
> **1 · The low-η arms were cancelled, on a premise the campaign later withdrew.** Amendment 3
> registered **m = 0.03 and 0.01**. Amendment 4 cancelled them because *"the pooled fit puts them
> at β_S 1.03–1.12"* — and amendment 6 then found that exact fit *"was **fitting scatter as a
> trend** … across three decades it is flat."* **The justification did not survive and the arms
> were never reinstated.** The sweep bottoms out at m = 0.1 (η = 1.67e-5), so the hypothesis is
> untested below that.
>
> **2 · `β_S` may be the wrong instrument for the question.** `S` is the pairwise *replica* spread,
> and the drift cancels between replicas **by construction** — so `S` measures the diffusive part
> alone and will keep diffusing however dominant the drift becomes. An ODE-like descent does not
> require the spread to stop growing.
>
> **3 · The drift-based statistics DO move toward classical as η falls, monotonically.** At
> n = 1000, `drift²/D` reads 0.458 (m=3) → **0.538 (m=1)** → 0.635 (m=0.3) → **0.696 (m=0.1)**;
> `γ_D`'s first segment reads 0.975 (m=3) → 1.092 (m=1) → 1.186 (m=0.3) → **1.232 (m=0.1)**, rising
> toward the ballistic value of 2. **Every statistic that can see drift says the trajectory becomes
> more ODE-like at lower η. Only the one that cannot see drift says otherwise.**

> **What survives, and it is real.** `kunin2023limitingdynamics` reports anomalous-diffusion
> exponent **c = 1.075, 1.370, 1.401, 1.616** for pre-trained CNNs whose training is *resumed*;
> SCMD's `γ_D` at m=1 is **1.0915 / 1.1917 / 1.3676**, same estimator, same kind of checkpoint. The
> parameters keep diffusing long after the loss is stationary. That is measured and it is not in
> dispute. **What is not established is that no lower learning rate reaches a relaxing regime** —
> that was a search over 2.5 decades of η, truncated at the bottom, read through a statistic blind
> to the quantity the hypothesis is about.

---

## Slide 7 · The measured gain — lowering η improves held-out loss, and nothing collected it

**This is the actionable result of the whole campaign.** Held-out loss by (m, n) at the epoch-49
checkpoint — every row is 1000 steps of the *same compute* from the *same weights*, differing only
in the learning rate:

| m | n = 100 | 300 | 1000 | 3000 | shape |
|---|---|---|---|---|---|
| 0.01 | 0.250477 | 0.249099 | 0.246616 | — | falling, slowly |
| 0.03 | 0.249253 | 0.247040 | 0.243349 | — | falling |
| 0.1 | 0.247340 | 0.244025 | 0.239437 | — | falling |
| 0.3 | 0.245913 | 0.242745 | **0.238742** | — | falling |
| **1** | 0.251998 | 0.252625 | 0.252168 | 0.251988 | **FLAT — the floor** |
| 3 | 0.294903 | 0.301226 | 0.301113 | — | rose, then flat |
| 10 | 0.421183 | 0.401725 | 0.371751 | — | jumped, then falling |
| 15 | 0.446517 | 0.413879 | 0.381136 | — | jumped, then falling |
| 20 | 0.472524 | 0.449445 | 0.420754 | — | jumped, then falling |
| 30 | 0.565220 | 0.545565 | 0.532755 | — | jumped, then falling |

> ### **η at 0.3× buys 0.013426 nats. η at 1× buys nothing.**
> At m = 1 — the trajectory the run would actually have taken — 3000 further steps move held-out
> loss from 0.251998 to **0.251988**. At m = 0.3, 1000 steps reach **0.238742**.

**And it REPLICATES on the other checkpoint.** At `@26380` (epoch 10), n = 1000:
m=0.1 **0.280697**, m=0.3 **0.280626**, m=1 **0.295268** — a gain of **+0.014642**, slightly larger
than epoch 49's. Two checkpoints, four replicas each, same sign and same magnitude. This is not one
checkpoint's quirk.

> ### Which weights these numbers are a property of — and why it changes what may be compared
>
> **Every number in the table is scored on the RAW weights.** `lr_branches.py` restores with
> `ema=None` and scores with `ema=None`; a run's deployable artifact is the **EMA** shadow, and
> `heldout_loss.py` scores that and stamps `"ema": true`. The two are different objects.
>
> **What that does and does not touch.** The **gain is safe**: m = 0.3 and m = 1 are the same
> object, the same 2,000-row held-out design (`design_sha 62628cff…`) and the same eval settings,
> so the 0.013426 is a within-design, within-object difference. What is **not** licensed is
> comparing any branch number here to any *checkpoint* number anywhere else in this deck — the
> calibration on Slide 11 reads EMA-scored checkpoint losses, and the branch table reads raw ones.
>
> **Phase 0k asks whether the gain transfers to the EMA object**, and it can withdraw this slide's
> headline: an EMA at decay 0.999 averages ~1,000 steps of trajectory and lowering η reduces that
> same trajectory's variance, so the two may do overlapping work. Its decision rule is registered
> before the data (amendment 25): gain ≥ 0.010 the finding stands, 0.004–0.010 it is requoted at
> the measured value, **below 0.004 the headline is withdrawn**. Not yet run.

**For scale: S37's best arm over twelve, `w2000b999`, won −0.027016 ΔNELBO.** This is half that,
measured directly on the trajectory in 1000 steps rather than inferred from an 8-epoch screen — and
against a replica SE of ~1.3e-4 the gain is **~100 SE**. It is not a marginal effect.

> **Is it an interior optimum? At epoch 49 YES, and now on both sides — Phase 0j ran the arms that
> were missing.** m = 0.1 is *worse* than m = 0.3 by 0.000695 — **4.7 SE** — and m = 0.03 is worse
> by **0.004607**, which against a replica SE of 1.1e-4 is **≈ 43 SE**. The two arms cancelled by
> amendment 4, on a fit amendment 6 later withdrew, have been run: the ladder turns over between
> m = 0.1 and m = 0.03 and **"lower is always better" is refuted at `@131900`**. The prediction it
> was run against — that the bracket would hold — is the one that carried the phase, and it held.
>
> **At `@26380` (epoch 10) the question is still open.** There the m = 0.1 vs m = 0.3 comparison is
> 0.000071, **0.5 SE**: tied, and nothing says the optimum has been located. The low-η arms have
> not been run at that checkpoint (Slide 16, question 7).

> ### And the shipped cosine passes straight through it — derived from the code, exactly
>
> `scmd/train/loop.py:267` is `floor + 0.5·(peak − floor)·(1 + cos(π·progress))`, with
> `peak_lr = 3e-4` and **`floor_lr = 3e-5`** in `configs/base.toml`. At the branch step 131,900 that
> returns **1.6661995733e-04** against a measured `η₀` of **1.6661995733e-04** — agreement to
> **0.000%**, so the shape, the 2,000-step warmup and the 263,800-step total are all confirmed and
> this is a derivation rather than an estimate.
>
> | epoch | 50 | 70 | 80 | **82.6** | 90 | 100 |
> |---|---|---|---|---|---|---|
> | η as a multiple of the epoch-49 value | 1.000× | 0.519× | 0.337× | **0.300×** | 0.220× | **0.180×** |
>
> **The shipped 100-epoch cosine reaches the measured optimum at epoch 82.6 and spends its last
> seventeen epochs below it**, ending at the floor — `3e-5`, 0.180×, never zero.
>
> **And the 100-epoch runs DO arrive.** `s37-v2-control`'s terminal checkpoint records
> `lr = 3e-05` — the floor, exactly — so the cosine completes. **The truncation defect
> (GAP-RUNS-013/019) was the short SWEEPS**, capped by `--steps` while the schedule still spanned
> 263,800; `configs/pilot40m-screen.toml` repaired it and `tools/sweep.py:342` injects
> `schedule_total_steps` into every arm, which is why S37 is the first *valid* sweep. **An earlier
> version of this slide said no run had ever finished its cosine. That is false and is corrected
> here.**

### Why lower η can win at LESS proper time — the race, measured

The collapse says `S = m·g(t)` with `t = m·n`: lowering η at fixed steps **reduces proper time**, so
a naive reading predicts *less* effective training and a *higher* loss. The opposite happens. The
resolution is that **proper time clocks the diffusion and not the loss.**

**Held-out loss does not collapse on `t`, and the same grid that establishes the collapse refutes it
as a clock:**

| matched t | cells (m, n) | `S/m` spread | **loss spread** |
|---|---|---|---|
| 300 | (0.3,1000) (1,300) (3,100) | **1.040×** | 1.24× |
| 1000 | (1,1000) (10,100) | **1.036×** | **1.67×** |
| 3000 | (1,3000) (3,1000) (10,300) … (30,100) | 1.09× *(m ≤ 10)* | **2.24×** |

Two branches at **identical proper time**, whose diffusive spread per unit η agrees to **3.6%**,
differ in held-out loss by **67%**.

**What separates them is the composition of the motion.** At matched `t = 3000`:

| m | 1 | 3 | 10 | 15 | 20 | 30 |
|---|---|---|---|---|---|---|
| `D/m` — displacement per unit η | **5910** | 2976 | 2226 | 1533 | 1103 | 1170 |
| **`drift²/D`** — directed fraction | **0.750** | 0.458 | 0.283 | 0.227 | 0.212 | 0.231 |
| held-out loss | **0.251988** | 0.301113 | 0.401725 | 0.446517 | 0.472524 | 0.565220 |

> **At the same proper time, the low-η branch travels ~5× further per unit η and spends 3.5× more
> of that motion on directed progress.** The clock runs slower; the *useful* distance per tick runs
> faster; and in the measured range the second effect wins.
>
> **The sharpest single instance:** m = 0.3 at n = 1000 reaches **0.238742** at `t = 300`. m = 1 at
> n = 3000 reaches **0.251988** at `t = 3000`. **One tenth the proper time, one third the compute,
> and a better model.** Proper time is not the resource being spent.

**And this is why the classical search could not have succeeded.** `classical_beta` is a threshold
on `β_S` — the growth exponent of the *replica spread*, which is pure diffusion by construction. The
quantity that actually orders the loss is the drift structure, and across the full grid the single
best predictor of held-out loss is **m itself (r = +0.90 in log)**, not proper time (+0.74). Each η
relaxes toward **its own stationary floor**, and the floor is what η selects: at m = 1 the loss is
flat to four decimals across a **30× range of proper time** (0.251998 → 0.251988) because the branch
is already sitting in that floor. **Lowering η does not move you faster along one path — it changes
which distribution you are sampling.**

### But the run does not keep improving — and the learning rate is falling the whole time

80 held-out checkpoints on main-150M, against the schedule's own η:

| epoch | 60 | 65 | **68** | 70 | 80 | 90 | 100 |
|---|---|---|---|---|---|---|---|
| η (× epoch-49 value) | 0.747× | 0.629× | **0.561×** | 0.519× | 0.337× | 0.220× | 0.180× |
| held-out loss | 0.177299 | 0.177054 | **0.176568** | 0.176802 | 0.177786 | 0.181408 | **0.185782** |

> **The minimum is at epoch 68, and the last 32 epochs make it 0.009214 WORSE — while η falls by
> 3.1× across exactly that span.** Lowering the learning rate does not rescue the late run.

**So the two measurements decompose cleanly, and they point the same way:**

- **At a FIXED epoch, lower η is better.** Branches at epoch 10 and epoch 49, +0.0146 and +0.0134.
- **Along the RUN, later is worse** — after epoch 68, monotonically, with η falling throughout.
- **Therefore the harm is the extra epochs, not the learning rate.** The schedule couples the two:
  it only reaches the useful low-η region by spending the repetition that ruins it.

> ### The schedule is too LONG, not too hot
> The actionable change is to reach the low-η region **earlier** — anneal over ~68 epochs rather
> than 100 — taking the learning-rate benefit without the 32 epochs of overfitting that currently
> pay for it. On the calibration below, the 0.009214 nats given back is ≈ **0.016 pass@32**, about
> **8 targets of 502**.
>
> *Confounded, and stated: epoch and η fall together within one run, so the run alone cannot
> separate them. The branch grid is what separates them, and it is why both halves are needed.*

### Does held-out loss convert to proofs? It has never been asked, and the answer is in hand

The project's standing caveat is *"NELBO is not proving"* — S37 promoted three arms on held-out
NELBO and nothing ever checked whether that converts. **It can be checked with zero new compute**:
`ceiling_v1/heldout-s29.json` carries held-out loss for 80 main-150M checkpoints and
`doc/ceiling-review-2026-09.md` §2 carries verified pass@32 for seven of them. Nobody had put the
two columns side by side.

| epoch | 1 | 4 | 16 | 40 | **67** | 70 | 100 |
|---|---|---|---|---|---|---|---|
| held-out loss | 0.343247 | 0.240102 | 0.204022 | 0.183500 | **0.176714** | 0.176802 | 0.185782 |
| verified pass@32 | 0.1348 | 0.1685 | 0.2190 | 0.2357 | **0.2700** | 0.2667 | 0.2564 |

> **Held-out loss tracks verified proving.** Over all seven, **r = −0.928**, slope **−0.795 pass@32
> per nat**. Over the five converged checkpoints (loss < 0.21) — the regime an LR perturbation
> actually moves in — **r = −0.891, slope −1.73 pass@32 per nat**. The terminal checkpoint is
> *worse on both* than epoch 67, which is the overfitting turn showing up in both metrics at once.

**So the 0.013426-nat gain carries a falsifiable prediction: ≈ +0.023 pass@32, about 12 targets of
the 502-row complement.** That is large enough to measure, which makes an eval of the m=0.3 branch
worth running rather than exploratory.

**Four caveats, and they are not small.** The calibration is across **training time on
main-150M**, not across a learning-rate change on pilot-40M — a different model and a different
axis. Its pass@32 is the **pinned 200**, where 35% of targets are pathological, not the complement.
It is five points for the local slope, on a relationship that is visibly saturating. **And the two
sides are different objects**: the seven checkpoint losses are EMA-scored, the 0.013426 is a
raw-weight delta (Slide 7). The slope is a property of the EMA curve; applying it to a raw-weight
difference assumes the two move together, which is exactly what Phase 0k has been built to test.

**What this does NOT say, stated because the distinction is easy to lose.** Every number above is a
**constant-η branch of at most 3000 steps**, not a run. It says the schedule's own *late* values
beat its epoch-49 value on held-out loss. It does **not** say a flat 0.3× beats the cosine, it does
not establish that the optimum is located (Slide 16 q7), and nothing here transfers past epoch 49
without assumption.

**And the mechanism is visible in the same records.** `drift²/D` — the fraction of motion that is
directed rather than diffusive — rises monotonically as η falls: at n = 1000 it is 0.458 (m=3),
**0.538 (m=1)**, 0.635 (m=0.3), 0.696 (m=0.1). At the shipped rate roughly half of every step is
unproductive diffusion; at the measured optimum it is a third.

---

## Slide 8 · Phase 0e — the catapult ladder, and the phase that never arrived

13 multipliers, 2–3 replicas each, per-step traces. **peak/loss₁ over the first 50 steps**
(`/data/scmd/data/lr_catapult/s37-v2-control@131900`, re-derived in this deck):

| m | 6 | 10 | 14 | 20 | **28** | 30 | 40 | 56 | 80 | 110 | 160 | 240 | 360 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **peak/loss₁** | 3.0 | 4.1 | 5.1 | 6.7 | **56.7** | 135.3 | 194.1 | 902.7 | 4010.7 | 8632.0 | 12967.1 | 33119.5 | **89574.7** |
| **rise steps** | 1.3 | 1.0 | 1.0 | 2.0 | **3.0** | 3.0 | 1.3 | 1.0 | 1.0 | 1.7 | 1.0 | 1.0 | 3.5 |
| **peak at step** | 40.3 | 41.0 | 32.0 | 16.0 | **9.0** | 6.5 | 15.3 | 13.3 | 11.3 | 20.7 | 8.0 | 6.5 | 6.5 |

An **8.5× jump between m = 20 and m = 28**, with the rise count confirming coherence. The
catapult is real and its signature is unambiguous.

> ### The unpredicted finding: the divergent phase was never reached
>
> **`diverged` is non-null in 0 of 45 records**, up to **m = 360** — η = 6.0e-2, a peak
> **89,574×** the starting loss — recovering to 7.12. Across a **60× span of multiplier above
> onset**, `zhu2023quadraticcatapult`'s ordered `η_crit < η < η_max` structure never reached its
> third phase.
>
> **Candidate mechanism:** AdamW's per-coordinate normalisation bounds the update to ~η√d whatever
> the gradient does. Every `η_max` in Tier M is derived for plain GD, where the update is
> *unbounded* in the gradient. **If it holds, the divergent phase may not exist for AdamW at all**
> — a stronger statement than "the constants do not transfer".
>
> **The instrument now exists** (`cb681e1`): `lr_branches.py --trace` logs ‖Δθ‖ per step as a fifth
> column. **The reading is pre-committed**: ‖Δθ‖ flat across a catapult while ‖g‖ moves two orders
> of magnitude ⇒ the per-coordinate bound is the mechanism. ‖Δθ‖ tracking ‖g‖ ⇒ it is not.
>
> ### It has now been read, and the prediction is CONFIRMED by more than it asked for
>
> Phase 0g, 10 branches at m ∈ {10, 28, 56, 160, 360} × 2, re-derived here from
> `lr_catapult/s37-v2-control@131900-unorm`. Over a **36× span in η**:
>
> | quantity | m = 10 | m = 360 | span |
> |---|---|---|---|
> | loss peak | 0.498 | 15,253.8 | **30,638×** |
> | ‖g‖ max (pre-clip) | 1.57 | 13,658 | **8,705×** |
> | **‖Δθ‖ / η** | **1880** | **2107** | **1.124×** |
>
> The pre-committed reading asked for *flat within 3×*. **It is flat within twelve percent while
> the gradient driving it moves nearly four orders of magnitude.** Per-m, both replicas:
> 1880/1874 · 1971/1926 · 1995/1979 · 2012/2072 · 2107/1964.
>
> **So the divergent phase is unreachable BY CONSTRUCTION, not unreached by luck of our constants.**
> AdamW's per-coordinate normalisation is the mechanism, and `zhu2023quadraticcatapult`'s ordered
> `η_crit < η < η_max` structure has no third phase here to reach.
>
> **And the ceiling binds on some coordinates, not all.** The *median* ‖Δθ‖/η falls **monotonically
> on both replica chains** — r0: 1551 → 1076 → 838 → 526 → 399, a **3.89×** fall; r1: 1514 → 917 →
> 684 → 562 → 372, **4.08×** — **across the same span over which the maximum moves 1.124×**.
> Raising η does not move the typical coordinate's update at all; it buys a **wider spread** of
> per-coordinate updates under an unchanged ceiling.
> That ceiling sits at **30.7% of √d** (max ‖Δθ‖/η = 2107 against √47.216M = 6871; the ladder *mean*
> of 1978 is 28.8%), which is what a bound binding on a subset of coordinates looks like.

**And gradient clipping is not what bounds this.** `clip_norm = 1.0` was active from step 3 of the
m=30 trace and the loss still rose 127×. **Clipping bounds the step, not the loss.**

---

## Slide 9 · Phase 0d — NEW, and it refutes the campaign's central prediction

Phase 0d ran m ∈ {15, 20} at n chosen to land on the **same SDE-times** as the existing grid
(m=15 at n = 200/600/2000; m=20 at n = 150/450/1500 ⇒ t = 3000/9000/30000), with `--trace`, so
**collapse and catapult are measured on identical trajectories** rather than compared across phases.

**It landed, and this deck is its first reduction.**

### (a) The collapse breakdown moves down, to 10 < m\* ≤ 15

The t = 3000 group, now six multipliers deep:

| m | 1 | 3 | 10 | **15** | **20** | 30 |
|---|---|---|---|---|---|---|
| n | 3000 | 1000 | 300 | **200** | **150** | 100 |
| **S/m** | 2950.4 | 3226.8 | 3191.1 | **2368.8** | **1737.8** | 1799.8 |
| ratio to the m ≤ 10 plateau | 0.945 | 1.033 | 1.022 | **0.759** | **0.556** | 0.576 |

Cumulative spread, against Phase 0c's own acceptance of **≤ 1.125**:

| keep | m ≤ 3 | m ≤ 10 | **m ≤ 15** | m ≤ 20 | m ≤ 30 |
|---|---|---|---|---|---|
| spread | 1.094 | **1.094** ✓ | **1.362** ✗ | 1.857 | 1.857 |

**m = 15 breaks the collapse.** Phase 0c's bracket `10 < m* ≤ 30` narrows to **`10 < m* ≤ 15`** —
η between 1.67e-3 and 2.50e-3, i.e. **5.6×–8.3× above the shipped peak**. Corroborated at the next
group: scaling m=10's t=10000 value by `t^0.9` predicts 8826 at t=9000 against m=15's measured
**7124.6** — the same ~24–32% deficit, at a different time.

### (b) Catapult onset is at m ≈ 20 — and it is STOCHASTIC, not sharp

The ladder metric's denominator, loss₁, is a **single minibatch loss** and is a *per-replica
constant* (r0 = 0.1994, r1 = 0.1053, r2 = 0.1162, r3 = 0.1116 at every multiplier). It cancels in
a paired comparison across m but inflates cross-replica scatter. Reading the **absolute** peak
instead, over the pooled Phase 0d + 0e replicas:

| m | r0 | r1 | r2 | **r3** | catapults |
|---|---|---|---|---|---|
| 6 | 0.374 | 0.375 | 0.428 | — | 0/3 |
| 10 | 0.523 | 0.508 | 0.573 | — | 0/3 |
| 14 | 0.627 | 0.709 | 0.621 | — | 0/3 |
| **15** | 0.624 | 0.835 | 0.636 | 0.799 | **0/4** |
| **20** | 0.969 | 0.719 | 0.982 | **5.418** | **1/4** |
| 28 | 12.560 | 5.204 | 6.694 | — | **3/3** |
| 30 | 25.092 | 15.248 | — | — | 2/2 |

**Phase 0d's fourth replica at m = 20 catapults where all three of Phase 0e's did not.** Onset is
not a threshold the trajectory crosses; it is an **event rate**, rising through m ≈ 20. Incidence
at a 2.0 threshold: **0 of 13** replicas at m ≤ 15, **1 of 4** at m = 20, **3 of 3** at m = 28. The
published "sharp 9× jump between m=20 and m=28" is an artifact of three replicas, none of which
happened to fire.

**And it is a rate over INITIAL CONDITIONS rather than a hazard accumulating along the trajectory**
— `lewkowycz2020catapult` read literally. Two facts establish the contrast, both free from the same
records (all 68 traced branches, 38 events):

- **Every event crosses the 2.0 threshold by step 26 and peaks by step 42**, with 37 of 38 crossing
  by step 22. The single m = 20 event fires at **step 9 of 1500 available**; m=28's three at steps
  6, 10 and 11.
- **The exposure confound this could have hidden is retired by measurement.** The m ≤ 14 and m = 28
  branches run 300 steps while m = 15 runs 2000, so pooling their incidences was only legitimate if
  the event window is short. It is: **m = 15 carried 8,000 step-exposures against m = 28's 900 —
  8.9× more — and produced zero events.** Restricting to the pre-registered 50-step window changes
  no incidence at any threshold. **So 0/13 and 1/4 stand for a reason rather than by luck.**

> **And Phase 0g's ten repeat-pairs do not settle it, for a reason that was pre-registered before
> they existed.** All 10 are concordant — the same initial condition fires, or stays clean, in both
> runs — but the *margin* column says nine of them were never a test: the two peaks sit **3.8× to
> 7,627×** away from the 2.0 cut, and a cell 7,627× from the cut cannot fail to agree whatever the
> dynamics do. **Only m = 28 r1 is informative** (peaks 2.216 and 5.204, margin **1.11**, spread
> **2.35×**). So "10 of 10" is one informative cell, and it is Phase 0h at the marginal multiplier
> that tests the claim.
>
> **And the trajectory itself is chaotic, which is what makes the next result strange rather than
> obvious.** Two runs of the same m = 20 branch start **bit-identical** (step 1 =
> 0.1994233194751772 in both: same weights, same first minibatch) and are then chaotically
> separated — relative difference 1.6e-4 at step 2, 9.1e-3 at step 5, **1.7e-1 at step 11**. Three
> orders of amplification *inside* an event window that closes by step 26.
>
> ### Whether it FIXES the outcome: measured twice, and the answer is CELL-DEPENDENT
>
> **Phase 0h — `@131900` m=20, 24 branches, pooled to 31 runs. The outcome IS fixed.** 7 firings,
> **sorted perfectly by initial condition**: r3 fires 7/7, r0/r1/r2 fire 0/24. Under exchangeability
> the permutation probability of all 7 landing in one cell is **25/C(31,7) = 9.5e-6**.
>
> | r | n | peaks | spread | margin |
> |---|---|---|---|---|
> | 0 | 8 | 0.960 … 1.055 | 1.10 | 1.896 |
> | 1 | 8 | 0.719 … 0.873 | 1.21 | 2.290 |
> | 2 | 8 | 0.834 … **1.723** | **2.07** | **1.161** |
> | 3 | 7 | 4.808 … 6.526 | 1.36 | 2.404 (all fire) |
>
> **And the margins are why it was a test.** r2's closest approach is 1.723 against a cut of 2.0 —
> **13.8% below, eight times.** In Phase 0g nine of ten cells sat 3.8×–7,627× away and concordance
> was guaranteed. This cell was in a position to disagree and did not.
>
> **Phase 0i — `@26380` m=17, the tightest *mixed* cell in the campaign. The outcome is NOT fixed,
> refuted on the first repeat.**
>
> | r | first draw | repeat | outcome |
> |---|---|---|---|
> | 0 | 1.269 (clean) | **14.748** — crossed at step 21 | **DISCORDANT, ×11.62** |
> | 1 | 1.086 (clean) | **6.420** — crossed at step 11 | **DISCORDANT, ×5.91** |
> | 2 | 4.172 (fired @18) | 4.772 — fired @**46** | concordant |
>
> Step 1 is **bit-identical** on all three, same η: these are the same initial conditions. **And the
> refutation is not marginal** — r0 did not creep over the cut, it went 11.6× past its own first
> draw. The same initial condition produces either a full catapult or none.
>
> > **So initial-condition dependence is a property of the cell, not of the catapult.** That is a
> > stranger claim than either half alone, and neither half is wrong: 0h stands at p = 9.5e-6,
> > scoped to where it was measured.
>
> **Two things sharpen it, both from data in hand.**
>
> - **0h's firing cell crossed at step 9 in all seven draws** — identically, while its peak varied
>   1.36×. 0i's r2 crossed at step 18, then **46 of a 50-step window**. Rigid timing against timing
>   that moved 2.6×, and r2's "concordance" is **four steps from being a window artifact**. The
>   margin cannot see this; the crossing-step column can, and exists only because the reader was
>   built to return crossing and peak as separately named values.
> - **The checkpoint axis is the natural hypothesis and the evidence for it is weaker than it
>   first looks.** `@26380` has **three** mixed cells (m = 10, 15.9, 17) against `@131900`'s
>   **one** (m = 20, which reads 7/31 once every replica is counted). But the counts track
>   **sampling density inside each onset bracket**, not demonstrably band width: `@26380` has two
>   multipliers sampled strictly inside its (11.3, 20) bracket and **both are mixed**, while
>   `@131900` has exactly **one** sampled inside its (15, 28) bracket — m=20 — and **that one is
>   mixed too**. Phase 0e-b densified `@26380`'s onset region; nothing densified `@131900`'s.
>   **So both checkpoints have mixed cells, at the same rate per sampled bracket cell**, and the
>   two 0h/0i cells differ in *both* checkpoint and multiplier. **0i settles neither axis.** The
>   cheap test is one multiplier at `@131900` m≈24, strictly inside its bracket.
>
> **What is NOT claimed.** **How big** the excursion gets is not fixed even where the outcome is —
> 0h's r2 spans 0.834 to 1.723. And the chaotic amplification is untouched: the state still diverges
> three orders inside the window in both cells, while the outcome is fixed in one and not the other.
>
> *Method note: the ranking that chose 0i's cell predicted r0 > r1 > r2 in informativeness and got
> the flip order exactly right, while predicting r0 needed ×1.58 where it moved ×11.62. The
> apparatus transfers **ordinally, not cardinally** — on three cells and two flips.*
>
> *Conditional, not asserted: if the property extends below m = 20, then "0 of 13 at m ≤ 15"
> (Slide 9b) stops meaning "no catapult occurred in thirteen draws" and starts meaning "those
> thirteen initial conditions do not catapult there". It is measured at m = 20 only, most of those
> cells carry one draw, and extrapolating a property across the threshold one is trying to locate
> is circular.*

### (d) Phase 0e-b — the checkpoint axis gives a THIRD outcome, and it is under-powered

0e-b re-measured `@26380` (epoch 10) at multipliers landing on `@131900`'s **absolute η** — matched
**to within 0.35%, not exactly** — 3 replicas. Incidence at a 2.0 threshold, absolute peak over the
first 50 steps, **re-derived here from node1's own copy of all 15 branches and reproducing cell for
cell**:

| η | 2.33e-3 | 3.33e-3 | **4.67e-3** | **5.00e-3** | 6.66e-3 |
|---|---|---|---|---|---|
| **@131900** (epoch 49) | 0/3 | 0/3 | **3/3** | **2/2** | 3/3 |
| **@26380** (epoch 10) | 0/3 | 0/3 | **1/3** | **1/3** | 3/3 |

The pre-registered prediction was that if onset is set by curvature and curvature falls over
training, the *earlier* checkpoint catapults **harder** at every matched η, with onset **below**
4.67e-3. It catapults **less** in the transition band, and its onset in η is at or **above** the
later checkpoint's. **The stated alternative fails too** — the two ladders do not agree within
scatter in the transition band, so "the checkpoint axis is flat" is not the answer either.

*(The multipliers are `{14, 20, 28, 30, 40}` divided by η₀'s 1.766077 ratio and **rounded to one
decimal** — 7.9 for an exact 7.9272, and so on — so the two ladders share **no** η value exactly.
Offsets 0.078%–0.343%, worst case the m=14 ↔ 7.9 pair. Immaterial against a 2.35× magnitude spread
at fixed initial condition, and recorded only because matching η was 0e-b's entire purpose, which
makes the precision load-bearing rather than incidental.)*

> **Say this in exactly this form.** Pooling the transition band gives 5/5 against 2/6, Fisher
> exact two-sided **p = 0.0606** — which does not clear 0.05. So: **the predicted direction is
> excluded at this power; the opposite direction is suggested and NOT established.** A third
> outcome, and precisely the one the design was not built to separate from noise.

### (c) ⇒ Prediction (2) is REFUTED and refutation condition 3 is TRIGGERED

> **Amendment 7, prediction (2):** *"the m where the trace acquires a rise-then-fall is the same m
> where `S/m` departs the plateau — onset and collapse-breakdown are one threshold, which is the
> whole hypothesis."*
>
> **Refutation condition 3:** *"onset and collapse-breakdown at clearly different multipliers."*

| quantity | bracket |
|---|---|
| **collapse breakdown** | **10 < m\* ≤ 15** (m=15 off-plateau, 0/4 replicas catapult) |
| **catapult onset** | **m ≈ 20** (1/4 replicas), universal by **m = 28** (3/3) |

**The brackets are disjoint, and the corrected metric refutes the prediction more decisively than
the original one supported it.** At the collapse breakdown, catapult incidence is not merely low —
it is **exactly zero, 0 of 13 replicas**. The SDE description fails at a multiplier where *no*
branch shows a loss excursion, and it fails on the same trajectories that were traced, so this is
not a cross-phase artifact. **They are two different phenomena with two different thresholds, and
the catapult is the higher one.**

This does **not** overturn the campaign — it sharpens it. Something breaks the continuous
description *before* anything visible happens to the loss, and that is now **measured rather than
inferred**: the collapse fails at m = 15 with 0/13 catapults, and the excursion needs a further
~1.3× in m before even one replica fires. **Two mechanisms, two thresholds, in a definite order** —
discretisation degrading the diffusion statistics silently first, the loss excursion second. The
natural candidate for the first is the step ceasing to resolve the curvature it steps over.

*Offered as a reading, not written as a claim by either session that reached it independently: the
mechanism half is exactly what Phase 0f measures and what 0e-b's update-norm column bears on.* **`β_S` at m=15 and
m=20 is 1.00/0.87 and 1.12/1.03 — still fully diffusive, no classical regime there either.**

*This row was previously scored SURVIVES on Phase 0e alone. Phase 0d's arrival re-scores it.
Recorded as a failed pre-registered prediction rather than softened.*

---

## Slide 10 · The audit — literature against measurement

Scored in `doc/p17-literature-round2.md` §1, against this project's own record:

| verdict | meaning |
|---|---|
| **CONFIRMED** | SCMD measured the effect the source predicts |
| **REFUTED** | SCMD measured the opposite, or measured its absence where the source predicts presence |
| **UNTESTED** | no instrument here reads the quantity |
| **VOID** | the instrument exists but failed its own validity check, so no reading is admissible |
| **NOT REACHED** | the regime the source describes lies outside every multiplier measured |

| claim | source | verdict |
|---|---|---|
| AdamW's preconditioned sharpness equilibrates at 38/η | `cohen2022adaptive` | **VOID as a trigger** (instrument), untouched as a fact |
| Mini-batch training stabilises Batch Sharpness, so λmax is suppressed | `andreyev2024eoss` | **CONFIRMED in pattern** — λmax/threshold 1.78–3.38× while spectral *mass* above the cutoff is 1.5e-07 |
| Constant η circulates a stationary distribution; lower η is a smaller floor | `mandt2017sgdbayes` | **CONFIRMED** — directly, Slide 7 |
| The SDE picture is justified only at tiny η; direct verification infeasible | `li2021sdevalidity` | **CONFIRMED, and the infeasibility routed around** |
| The NQM's `g(t)` saturates past a critical scale | `zhang2019nqm` | **NOT FOUND, NOT EXCLUDED** — β_S ≈ 0.9 over the swept range, but the low-η arms were cancelled on a withdrawn premise and β_S cannot see drift (Slide 6) |
| Loss spikes are catapults; the signature is rise-then-recover | `zhu2024catapultssgd` | **CONFIRMED**, onset located |
| The phases are ORDERED, with divergence above η_max | `zhu2023quadraticcatapult` | **NOT REACHED** — 0/45 diverged to m = 360 |
| Catapult onset = SDE-collapse breakdown *(SCMD's own H-CAT)* | amendment 7 | **REFUTED by Phase 0d** — Slide 9 |
| Catapults find flatter minima / improve generalization | `lewkowycz2020catapult`, `zhu2024catapultssgd` | **REFUTED here as a payoff** — held-out rises monotonically in m: 0.2387 → 0.5652 |
| Warmup should be `2/(1−β₂)` | `ma2021warmup` | **CONFIRMED by measurement** at S37 — Slide 11 |
| Pad reweighting will move the gradient direction | P17 H1 / D1 | **REFUTED (predicted null)** |
| Gradient clipping bounds the excursion | project default | **REFUTED** — clipped from step 3, loss still rose 127× |

**A note on the flatness row, because it changes Phase 0f's design.** Round 2's lane 2 found three
independent lines saying flatness→generalisation was never sound: `dinh2017sharpminima` (Euclidean
flatness is not reparametrisation-invariant), `kaur2023maxhessian` (scaling B and η together moves
λmax without moving generalisation — *by `cohen2021eos`'s own author*), and
`andriushchenko2023modernsharpness` (sharpness correlates with the **learning rate** rather than
with generalisation, at transformer scale).

> **Every P17 branch varies precisely the learning rate.** A post-hoc "the high-m endpoints are
> flatter" reading would be measuring the multiplier. **Phase 0f must test whether curvature
> DROPS — the mechanism — and must not be scored on whether the endpoint is better.** The payoff
> question already has an answer on this project's own data, and the answer is no.

---

## Slide 11 · S37 — the twelve-arm screen, and what the LR axis is actually worth

The **first sweep this project ran with a completed cosine.** Every earlier LR and warmup sweep
was invalid: `--steps` capped the run but not the schedule, so every arm finished at **≥ 99.98% of
peak LR** and no arm ever decayed (GAP-RUNS-013). `optim.schedule_total_steps` is the repair.

12 arms × 3 seeds, 8-epoch horizon, paired on common random numbers against **each seed's own
control**. ΔNELBO, **negative = the arm won**:

| arm | what it changes | ΔNELBO | sign agreement | verdict |
|---|---|---|---|---|
| **`w2000b999`** | warmup 2000, **β₂ 0.999** | **−0.027016** | **3/3** | **PROMOTED** |
| **`w40b999`** | warmup 40, **β₂ 0.999** | **−0.020991** | **3/3** | **PROMOTED** |
| **`ptraux`** | pointer auxiliary loss on | **−0.003083** | **3/3** | **PROMOTED** |
| `w40b95` | warmup 40, β₂ 0.95 | −0.001030 | 1/3 | no |
| `drop01` | dropout 0.1 | +0.000676 | no | no |
| `drop02` | dropout 0.2 | +0.004110 | 3/3 | **worse** |
| `lr6e4` | **peak LR 6e-4** — §8.2's own spec | **+0.010479** | 3/3 | **worse** |
| `lr1e4` | peak LR 1e-4 | **+0.010646** | 3/3 | **worse** |
| `lr1e3` | peak LR 1e-3 | **+0.020041** | 3/3 | **worse** |
| `ptac50` | `p_tac` 0.5 — §8.1's own spec | +0.029732 | 3/3 | **worse** |

> ### The learning rate is already right, in both directions
> **3e-4 beats 1e-4, 6e-4 and 1e-3 on every seed.** The two consistent `ma2021warmup` corners beat
> the shipped `warmup 2000 / β₂ 0.95` pair on every seed — **resolving a 50× internal inconsistency
> the project had shipped since S9** by measurement.

**Three things this puts on one page for the first time:**

1. **S37 says every LR arm is worse than 3e-4.**
2. **Phase 0c/0d says the SDE breakdown is 5.6–8.3× above 3e-4, and the catapult ~11× above.**
3. **`references/OPEN.md` R-5 still records the library's view that the peak is "2–10× low"**
   (`li2025steplaw` fits 1.4e-3–5.8e-3; `wen2025optimizers` names 6e-4 as its *under-tuned*
   baseline). That predicted range lands almost exactly where the SDE description **fails**, and
   its lower edge was measured worse on three seeds.

> **There is real headroom to instability and none of it is headroom to benefit.**
> **R-5's first row is contested by measurement, and the file does not say so.**

---

## Slide 12 · The 30% barrier, decomposed

**`0.291383`** — pilot-40M pass@128 on the pinned 200 — has been the project's working headline.
`doc/ceiling-review-2026-09.md` §4 takes it apart:

| stratum | count | what it is |
|---|---|---|
| **ambient-trivial** | **53 / 200 = 26.5%** | closed at **1.000** by a zero-parameter one-word tactic |
| **unwinnable** | **17 / 200 = 8.5%** | the *gold* proof itself fails (0.0000 over 102,400 draws) |
| **informative** | 130 / 200 = 65% | the only rows where proving is measured |

The two screens are disjoint (P = 0.0041), so they compose: **35% of the pinned 200 is
pathological.** The union of six different S34 arms is 61/200 = **0.305** — "30%" falls out of
almost any combination.

> **30% is not a capability boundary. It is the shape of the pinned 200.**

**On an honest held-out set the model scores what a zero-parameter tactic battery scores:**

| population | n | pilot-40M pass@32 |
|---|---|---|
| held-out 600, aggregate | 600 | **0.163704** |
| — the 15-tactic **ambient floor** on the same set | 98 | **0.163333** |
| — **the complement** — where proving lives | **502** | **0.070565** |
| train-400 (memorisation control) | 400 | 0.316740 |

**The memorisation gap is 1.94×.** And **main-150M is *worse* than pilot-40M on the training
rows** (0.285560) — 3.08× the parameters converted into nothing. **Scale is refuted, three
independent times.**

> **The number to move is 0.070565**, against a gold-control ceiling of ~0.86 on that population.
> It is the number this project had never reported.

---

## Slide 13 · What actually binds the barrier — the S38 evidence

§9's ablation suite had **never once run against a trained model** (`GoldOnly.apply` was
`return ex`). It has now (`[S38]`, `reports/S38-runs-runs.md`), on the 502-target complement:

| arm | pass@32 | Δ vs headline | McNemar |
|---|---|---|---|
| **`gold_only`** — BASE cut to the target's own resolved deps | **0.131918** | **+0.061353** | b=43 / c=7, **p = 2.1e-07** |
| headline — shipped BASE | 0.070565 | — | — |
| **`deps_removed`** — the gold deps deleted from BASE | **0.026631** | **−0.043935** | b=1 / c=27, **p = 2.2e-07** |

`deps_removed` near zero is **C1 working**: the model really is selecting from the presented set.
`gold_only` nearly **doubling** proving is the finding — and the |BASE| dose curve separates the
two things it moves at once (*which* premises are present vs *how many slots*), holding membership
fixed:

| \|BASE\| slots | 8 | 16 | 32 | 64 |
|---|---|---|---|---|
| **pilot-40M** | **0.111315** | 0.091345 | 0.058558 | 0.062937 |
| **main-150M** | **0.086334** | — | 0.068296 | 0.062899 |

> **Proving falls with the NUMBER of slots, and is flat from 32 to 64 at BOTH tiers.**
> 3.08× the parameters does not move it. **This is geometry, not capacity** — and it is the same
> axis as the trigger: pointer top-1 at chance while the model picks *a* gold slot 88% of the time.

**And 45% of the supervision is absent, trivial or impossible** (`doc/corpus-quality-criteria.md`):
**31.50%** zero-gold rows · **12.01%** single-atom gold proofs · **~1.5%** BASE-incomplete after
the P3 repair.

---

## Slide 14 · How the sweeps bear on the barrier — honestly

**What P17 does NOT do: it does not break 30%.** No phase of it produced a configuration change
that is expected to move `0.070565`. Saying otherwise would be the failure mode this project's
own review discipline exists to catch.

**What it does, and why it was worth ~10 GPU-hours instead of a 100-epoch arm:**

### 1 · It closes the learning rate UPWARD and opens it DOWNWARD

| direction | evidence | verdict |
|---|---|---|
| "the peak is too low" (the library's R-5 view) | S37: 6e-4 and 1e-3 **worse on every seed** | **closed** |
| "raise it to the stability limit" | the limit is **VOID as a trigger** — the instrument cannot read it | **closed** |
| "it is too high / unstable" | the SDE breaks at 5.6–8.3× the peak; nothing diverges to 360× | **closed** |
| **"the ENDGAME rate is too high"** | **m = 0.3 beats m = 1 by 0.013426 nats in 1000 steps, same compute, interior optimum** | **OPEN — and measured positive** |

**The first three are why the campaign read as a null for most of a day. The fourth is the result.**
Had these been run as 100-epoch arms at 1.57 days each, the same four answers would have cost
~19 GPU-days against ~10 GPU-hours of branches.

### 2 · It hands three *measured* knobs to the next 100-epoch arm

`w2000b999` (−0.027016), `w40b999` (−0.020991), `ptraux` (−0.003083) — all three with sign
agreement on every seed. **β₂ = 0.999 is the single largest knob this project has measured.**
It is taken in `pilot40m-tuned.toml` and `pilot40m-v3-tuned.toml` only; `base.toml`, `micro.toml`
and `pilot40m-screen.toml` still ship 0.95, and only the last is deliberate.

*Standing caveat, now partly discharged: **MRR is not proving** — `doc/ceiling-review-2026-09.md`
§3.4 records three arms that gained MRR and lost proofs, and S37c's conversion test came back
inconclusive. **Held-out NELBO is different**: Slide 7 shows it tracking verified pass@32 at
r = −0.93 across seven checkpoints. That is a correlation across training time, not a demonstration
that a hyperparameter-driven NELBO win converts — but the two metrics are no longer in the same
box, and S37's promotions rest on the better of them.*

### 3 · It says *where* in the schedule the remaining gain is

Slide 7 is the actionable one. At epoch 49 the run is **on its noise floor**: extra steps at m = 1
buy **nothing**, lowering η buys **0.013426 nats**. The gain lives in the **decay**, not the peak.

That converges from four directions at once: `bergsma2025d2z`'s decay-to-zero ranking,
`hagele2024cooldown`'s cooldown arms, `luo2025multipower`'s discovered WSD-like schedule, and
SCMD's own branch grid. **And the mechanism that denied it is already identified**:
`optim.schedule_total_steps` — declared in `configs/micro.toml:85`, set to **0**, present in no
other config. **No run this project has ever done reached the end of its cosine.**

> **This is the single highest-value item P17 surfaces for the 30% barrier**, and it is a
> *schedule-completion* fix, not a learning-rate change.

### 4 · It re-points the next round at what is left

With scale refuted three times, the sampler branch closed negatively, and the LR axis now closed,
the August review's third pre-registered branch is the one that fires: **"the data/objective
ceiling stands: the next round is corpus-side and config-side, not parameter scale."**

The ranked residue, from S38 and the ceiling review rather than from P17:

| lever | evidence | status |
|---|---|---|
| **\|BASE\| geometry** | dose curve: 8 slots → **0.111**, 64 slots → **0.063**, flat 32→64 at both tiers | **the largest measured effect on proving** — unexploited |
| **corpus quality** | 31.5% zero-gold, 12.0% single-atom, ~1.5% BASE-incomplete | P1/P6 criteria drafted, uncosted |
| **schedule completion** | `schedule_total_steps = 0` everywhere | one-line repair, never used |
| **objective knobs at unchosen defaults** | `p_tac 0.0` vs §8.1's 0.5 *(measured worse at 0.5)*, `dropout 0.0` under 100× repetition *(measured worse)*, `ptr_aux_weight 0.0` *(measured better)* | 1 of 3 promoted |
| **no in-loop validation** | `eval_metric` has **0 rows** across 19 runs; `MetricStore.log_eval` is tested and never called | every held-out number is post-hoc |

---

## Slide 15 · The methodological yield

P17's most reusable output is not a number. It is a repeated diagnosis.

**The same error shape has now cost this project five times: a summary statistic whose timescale is
wrong for the thing it summarises.**

| where | the statistic | what it averaged away |
|---|---|---|
| `[S16]` pre-flight | `ptr_frac_pred` off one step row | a rare class at ~0.6% — 0.51× against a true 0.774 |
| Phases 0b/0c | `train_loss_mean_since_last` | a six-step, **127×** transient — *the catapult was invisible by construction* |
| Phase 0 sanity gate | tail-mass band from held-out `t` midpoints | a quantity that **rises with t** (0.65% → 3.1%) |
| round 2, §4 | held-out loss per branch, read along `n` | a **transient** vs a **displacement** — the review's own refuted counter-prediction |
| the ladder | peak loss, 50-step window living in code and not in the definition | an **excursion** vs the noisiest step of a 300-step walk |

**And Phase 0d adds a sixth, in this deck:** peak/**loss₁**, whose denominator is a *single
minibatch loss* — a per-replica constant that cancels in paired comparison across m but inflates
cross-replica scatter by up to 2×. Reading the absolute peak instead is what made the stochastic
onset visible.

**The rule this suggests, which no test currently enforces**, now in two halves because the sixth
instance was a different failure from the first five:

1. **Timescale.** A summary statistic must be justified against the timescale of the thing it is
   summarising, and where a series already exists in memory, discarding it to store a mean is a
   decision that should be **recorded** rather than defaulted.
2. **Normalisation and axis.** State what a statistic is **normalised by** and which axis it may
   be **averaged over**. `peak/loss₁` is valid *paired across m within a replica* and must not
   carry cross-replica weight; cross-replica **incidence** reads from the absolute peak. The
   metric was never wrong for what it was built for — it was read on an axis it was not valid on.

**And the data says why an incidence is right and a mean is wrong here.** The quantity being
summarised is a **threshold crossing** whose magnitude varies by **1.98× at a fixed initial
condition** (m=20 r2: 0.868 … 1.723 over five repeats). Averaging a peak height over that spread
reports a number no one can act on, while the incidence — *did this cell cross* — is stable under
it. That argument holds whatever shape the distribution has, and it is the durable form.

> **A weaker version of this slide was in the deck for four hours and the data has since refuted
> it.** It said the peaks are *bimodal*: over the 68 records available at the time there was no peak
> between 1.269 and 3.943, a 3.11× empty gap. That scoped claim is still true. **The unscoped one it
> implied is not** — Phase 0g's m=28 r1 landed at **2.216**, **the one record that falls inside that
> band**, and over all **98** records the largest gap is **2.328×** between 6,551 and 15,253, which
> is sparse sampling in the m=360 tail and says nothing about the clean/catapult boundary.
>
> **This is the slide's own trigger rule firing on the slide.** The statistic was superseded by the
> very phase whose result sits two slides earlier, and neither session noticed at the time because
> both were reading Phase 0g for the update norm. A record set gaining 30 records is an enrichment;
> the claims written before it needed re-reading, and this one did not survive.

### The second failure, and it is not about statistics

Six words in this campaign have each silently named two quantities: **peak** (50-step window or
whole trace), **peak/loss₁** (which replica normalises it), **fires** (crossing step or peak step),
**the same trajectory** (bit-identical start, then chaotically separated), **matched η** (to 0.35%),
**replicas** (records, or distinct initial conditions). None was careless. Each was *unambiguous
when written* and was made ambiguous later — **by a change to the artifact, not to the claim**.

> **The trigger, which is what makes this a rule rather than an exhortation:** when a record gains
> **a field, a horizon, a precision, or a second location**, the prose written before that
> enrichment must be re-read — not for correctness, which is unchanged, but for words that now
> select between quantities which did not both exist.
>
> Prose does not decay on its own, and re-reading it continuously is not payable. But all four of
> those events are schema changes, CLI flags and new directories — **every one appears in a diff**.
>
> **A fifth event was found by this deck and widens the trigger: a new MEASUREMENT.** Slide 9 read
> *"take that as a contrast and not as determinism"* — correct when written, because determinism
> was unmeasured — until Phase 0h measured it and supported it, at which point the sentence was
> warning a reader away from the conclusion the block beneath it now establishes. Nothing about the
> artifact's *schema* changed; what changed was what was known. **A result that settles an open
> question is an enrichment too**, and the prose that hedged against it is exactly what needs
> re-reading.

**Two consequences worth stating, because they shaped how this campaign was run.**

- **Reading cannot catch this class**, and that is structural rather than a remark about attention.
  The prose is self-consistent every time: it correctly describes a real quantity and nothing inside
  it points at the other one. The second quantity exists only in the artifact, so only a computation
  over the artifact surfaces it. **All six were caught by recomputing; none by reading** — and three
  by one session re-deriving the other's published figure.
- **The repair is an instrument, not a discipline.** Qualifying a word works once and then depends
  on whoever writes next remembering. Making the ambiguity *inexpressible* works permanently:
  `fired_at` cannot be called without naming `crossed` or `peaked`; an incidence cannot pool two
  directories without printing repeat multiplicity; `has_update_norm` cannot be satisfied by a row
  width. Same move as `xfail(strict=True)` — the failure becomes loud where it occurs instead of
  surviving as a paragraph a later reader has to be warned about.
- **And a test derived from the code inherits the code's ambiguity.** Two of the eight instances
  live *inside the instrument written to prevent the other six*, and one had a unit test over
  exactly that code path: it asserted `median == 0.006` on a ten-element window, and `0.006` **is**
  the upper median — so the assertion restated the behaviour instead of constraining it, and passed
  for the same reason the code was wrong. **The rule that follows is narrow enough to apply while
  writing a single test: for a statistic with more than one standard convention — median, quantile,
  mean-vs-max, paired-vs-pooled — the expected value must be computed by hand or by a second
  implementation, never read off the function under test.**

*The full six-instance table is `doc/p17-catapult.md` §6, which is where it belongs.*

**Two discipline results worth keeping:**

- **Refuted predictions are filed as failures, not softened.** Amendment 9 (prediction 5) and this
  deck's Slide 9 (prediction 2) are both pre-registered predictions that did not survive
  re-derivation, kept with the original text above the result.
- **A negative literature result is a result.** Round 2's lane 1 searched for a catapult study from
  a mid-training LM checkpoint and found none — so Phase 0e is *the measurement*, not a
  confirmation of something published.

---

## Slide 16 · Open, and what scores next

| # | question | instrument | status |
|---|---|---|---|
| 1 | Does ‖Δθ‖ stay flat across a catapult while ‖g‖ moves 100×? ⇒ is the divergent phase unreachable for AdamW? | `--trace` 5th column (`cb681e1`), run as **Phase 0g** | **ANSWERED — CONFIRMED.** ‖Δθ‖/η flat within **1.124×** over 36× in η while ‖g‖ moves 8,705×. Slide 8 |
| 2 | Is onset a function of η alone across epochs 10–49? | Phase 0e-b at matched **absolute η**, 3 replicas | **ANSWERED, as a third outcome** — Slide 9(d). Predicted direction excluded at this power; opposite suggested, not established |
| 3 | Does curvature actually **drop** across a catapult? | Phase 0f | **scoped, unstarted** — must test the mechanism, never the payoff |
| 4 | Is the onset event rate at m ≈ 20 replicable? | more replicas at m ∈ {15, 20, 24} | **new, from Slide 9** — and the exposure confound is already retired |
| 4b | **Can ONE initial condition go both ways at onset?** | **Phase 0h** (`@131900` m=20) and **Phase 0i** (`@26380` m=17) | **ANSWERED — AND IT IS CELL-DEPENDENT.** 0h: no flip in 31 runs, p = 9.5e-6. 0i: **refuted on the first repeat**, ×11.62. Neither is wrong; the dependence is a property of the cell. Slide 9 |
| 4c | **Which axis carries it — checkpoint or multiplier?** | **`@131900` at m ≈ 24** — the only multiplier strictly inside its (15, 28) bracket that has never been sampled | **NEW, and 0i cannot answer it** — its two cells differ in both axes, and the mixed-cell counts track how densely each bracket was sampled rather than how wide it is |
| 5 | Does `batch_x4_malladi` help? | admitted at Phase 0, never run | **unrun** — note the collision: `malladi2022adamsde`'s **κ** — the factor the batch size is multiplied by — at κ = 4 sends β₂ **0.95 → 0.80**, opposite to S37's measured 0.999 win |
| 6 | Does a completed cosine change any LR conclusion? | `optim.schedule_total_steps` | **never used in any run — and Slide 7 measures a 0.0134-nat gain sitting in the part of the schedule no run reaches.** The highest-value open item |
| 7 | **Is there a classical/relaxing regime below m = 0.1?** | the cancelled arms — **m = 0.03, 0.01** — plus a drift-sensitive statistic (`drift²/D`, `γ_D`) rather than `β_S` | **NEVER RUN.** Cancelled by amendment 4 on a fit amendment 6 withdrew; the null has been quoted as settled ever since |

> **Why question 1 is still open, recorded because the failure mode is reusable.** The update-norm
> column was committed at `cb681e1`, and a second worktree was created so Phase 0e-b would inherit
> it. The worktree was created one commit **before** the change that pointed the queue at it, so the
> running copy never had it: 0e-b produced `trace_cols` of width **4**, not 5. **A fix whose target
> is a working copy is not delivered by committing it.** **Phase 0g** re-ran the ladder from a fresh
> tree (m ∈ {10, 28, 56, 160, 360} × 2) and **delivered it** — Slide 8. The lesson is what survives:
> the deck carried no row 1 for the whole interval, because a column that a queue file cannot reach
> is not a measurement.

**Flagged, not fixed** — maintainer decisions this analysis deliberately did not take:

- `references/OPEN.md` **R-5 row 1** is contested by measurement and the file does not say so.
- `references/train/notes/hyperparameters.md` — the register — is **stale**: its peak-LR row cites
  only S16's smoke under the truncated cosine; its β₂ row still reads "nothing measured".
- **§8.2 specifies pilot peak 6e-4**; every config has always shipped 3e-4 (WR-60) — and 6e-4 is
  now *measured worse* on three seeds, so the whitepaper's spec is the **dominated** value.
- **β₂ = 0.95 still ships** in `base.toml`, `micro.toml`, `pilot40m-screen.toml`.
- `spread_ratio = 0.1` is a fallback with no measurement behind it (amendment 6).

---

## Slide 17 · In one page

1. **The learning rate IS a lever, downward, and the gain is measured.** At epoch 49, η at 0.3×
   buys **0.013426 nats** of held-out loss in 1000 steps at the same compute — half of S37's best
   config win, with an interior optimum bracketed on both sides. **A completed cosine sits at
   0.300× at epoch 82.6 and ends at 0.180× — and the 100-epoch runs DO complete it (terminal
   `lr = 3e-05`, the floor). What they do not do is stop: held-out loss bottoms at epoch 68 and
   is 0.0092 worse by epoch 100, with η falling throughout.**
2. **Upward the axis is closed.** 3e-4 beats 1e-4, 6e-4 and 1e-3 on every seed; the SDE breaks
   5.6–8.3× above the peak; nothing diverges to 360×. Headroom to instability is not headroom to
   benefit.
3. **Two thresholds, not one.** Phase 0d refutes the campaign's central prediction: the SDE
   collapse breaks at **10 < m\* ≤ 15**, the catapult begins at **m ≈ 20** and is **stochastic**.
4. **AdamW cannot diverge here, by construction.** ‖Δθ‖/η is flat within **1.124×** over a 36× span
   in η while the gradient driving it moves **8,705×** — so the divergent phase of the catapult
   literature's ordered structure has no third phase to reach. The ceiling binds on a *subset* of
   coordinates: the median update falls 3.89×/4.08× per replica chain over the same span.
5. **The 30% figure is the shape of a 200-target set**, 35% of it pathological. The number that
   measures proving is **0.070565**, and the measured levers on it are **|BASE| geometry** and
   **corpus quality** — not scale, not the sampler, not the learning rate.
6. **The single highest-value action is to let one run finish its cosine** —
   `optim.schedule_total_steps`, declared in one config, set to 0, used by nothing.
7. **The classical-phase null is weak and should not be quoted as settled — and Phase 0j has
   now run the arms it rested on.** The low-η arms (m = 0.03, 0.01) had been cancelled on a fit the
   campaign itself later withdrew; run, they confirm all three of their pre-registered predictions.
   `drift²/D` rises to **0.8371** and `γ_D` to **1.5058**, both monotone toward the classical
   corner, while the held-out ladder turns over between m = 0.1 and m = 0.03 — so the optimum is
   **located**, not merely bounded. `β_S` is blind to drift by construction and could not have seen
   any of it.

---

### Provenance

| slide | artifact | command |
|---|---|---|
| 5 | `tests/fixtures/p17_prereg.json` amendment 2 | — |
| 6, 7, 9 | `/data/scmd/data/lr_branches/s37-v2-control@131900` | `python tools/measure/lr_branches_read.py <dir>` |
| 6 | `/data/scmd/data/grad_diag_p0b/s37-v2-control/step_131900.p0b.json` | `jq .slq.mass_above_adam_cutoff` |
| 8, 9 | `/data/scmd/data/lr_catapult/s37-v2-control@{131900,26380}` | peak/loss₁ over `trace[:50]`, `trace_cols.index('loss')` |
| 11 | `reports/S37-runs-runs.md` | — |
| 12 | `doc/ceiling-review-2026-09.md` §1, §4 | `tools/measure/passk_strata.py` |
| 13 | `reports/S38-runs-runs.md`; `doc/corpus-quality-criteria.md` | — |
| 3, 10 | `doc/p17-literature-round2.md`; `references/notes/<key>.md` | `pytest tests/unit/test_refs_quotes.py` |

**Read `trace_cols`, never a width** — Phase 0d/0e records carry 4 columns, Phase 0e-b's will
carry 5.
