# The catapult phenomenon: literature, application to SCMD, and Phase 0e's design

**2026-09-18, node1 (experiments on hyperlolipop).** Written on request, before Phase 0e's results
exist. Three sources added to the library as Tier M with archived PDFs and verified quotes;
`cohen2022adaptive` (Tier K) and the Tier L collapse literature are the bridges.

---

## 0 · Why this question, and why now

Phase 0c measured the SDE collapse `S = m·g(t)` holding to m=10 and **breaking at m=30**. Three
facts about that breakdown, all from the committed records:

| observation | value |
|---|---|
| non-finite steps at m=30 | **zero** — it ran to completion, nothing for the divergence guard to catch |
| held-out loss at m=30 | 0.565 at n=100, then **falling**: 0.546, 0.533 |
| `S/m` at matched SDE-time | **1800** against the 2950–3230 plateau — replicas diffuse *less* than predicted |

A step size that were merely "too noisy" would give *more* spread, not less, and a step size past a
stability limit would diverge. Neither happened. That pattern — loss up, then down, no divergence,
and a trajectory that ends up somewhere the continuous description does not reach — is a described
phenomenon with a name, and the question is whether SCMD found something new or re-found it.

## 1 · The literature

### `lewkowycz2020catapult` — the mechanism and the phase structure

The founding result. A solvable model with three regimes, and the middle one is the claim:

> "In the catapult phase, the loss initially grows, while the weight norm and curvature decrease.
> Once the curvature is low enough, optimization converges. In the divergent phase, both the loss
> and parameter magnitudes diverge."

Read against §0: SCMD's m=30 matches the catapult sentence clause by clause and matches the
divergent sentence not at all. The paper also claims the *destination* differs —

> "the minima that SGD finds in the catapult phase are flatter than those it finds in the lazy
> phase."

— which is the one claim Phase 0e cannot test (see §4).

### `zhu2023quadraticcatapult` — the thresholds, as an ordered structure

Gives the phases explicit boundaries: monotone convergence below `ηcrit`, catapult between `ηcrit`
and `ηmax`, divergence above.

> "quadratic models Eq. (3)) can additionally observe a catapult phase when ηcrit < η < ηmax ."

Two things follow for us. The catapult is a genuinely **non-linear** effect — a *linear* model has
no catapult phase at all — which matters because the SDE/collapse description that held to m=10 is
itself a locally-linear picture, so its breakdown is exactly where a non-linear effect belongs. And
because the structure is *ordered*, the hypothesis is falsifiable by order alone: bracket from both
sides and the phases must appear in sequence.

### `zhu2024catapultssgd` — the bridge to mini-batch

Every P17 branch is mini-batch, and the founding result is full-batch GD. This ICML 2024 paper
closes that gap:

> "evidence that the spikes in the training loss of SGD are “catapults”, an optimization phenomenon
> originally observed in GD with large learning rates"

It adds two things that bear directly on SCMD. Catapults live in a **low-dimensional top-eigenvector
subspace** — which is why Phase 0b's SLQ could find negligible spectral *mass* above the Adam cutoff
while isolated eigenvalues sat far above it; a phenomenon confined to a few directions is exactly
what a mass-weighted statistic averages away. And **smaller batches give more catapults**: SCMD
trains at batch 64, small by this literature's standards, so the phenomenon should be *more*
available here, not less.

### `cohen2022adaptive` (Tier K) — the optimiser bridge

SCMD trains with AdamW, and every threshold above is stated for plain GD. This paper reports that
for adaptive methods instability resolves when sharpness and preconditioned sharpness drop,
behaving similarly to the catapult effect studied for non-adaptive optimizers. Its `38/η`
preconditioned bound is the one SCMD's SLQ pass already reads against — so the *structure*
transfers while the *numbers* do not.

## 2 · Why nobody could have seen it — an instrument story

**Phase 0b and 0c could not have detected a catapult even if every branch had one.** A catapult is
a transient over tens of steps. `lr_branches.py` computed the per-step loss and stored only
`train_loss_mean_since_last` — a mean over 100 to 1000 steps. `StepOutcome` already carried `loss`,
`grad_norm_preclip` and `clipped` on *every* step, and all of it was discarded.

A mean is the wrong summary for a transient. This is the same error shape as
`zhu2024catapultssgd`'s subspace point (§1) and as reading `ptr_frac_pred` off a single step row
(`[S16]`'s pre-flight): the statistic is fine, and it is averaging over exactly the structure being
looked for. `--trace` now keeps the per-step series, including skipped steps — a catapult that goes
too far shows up as precisely those.

**The first smoke run, m=30, 25 steps:**

| step | loss | ‖grad‖ pre-clip | clipped |
|---|---|---|---|
| 1 | 0.199 | 0.37 | no |
| 3 | 0.442 | 1.66 | yes |
| 5 | 1.079 | 4.00 | yes |
| **6** | **25.302** | **216.11** | yes |
| 7 | 0.562 | 2.32 | yes |
| 12 | 0.730 | 1.22 | yes |

Loss rises 127× over six steps and falls straight back, settling near 0.7. The Phase-0c held-out
value of 0.565 at n=100 is the *aftermath* of that, and the mean over steps 1–100 would have shown
nothing unusual. Note also that this happens **despite gradient clipping** (`clip_norm = 1.0`,
active from step 3): clipping bounds the step, not the loss excursion.

## 3 · Phase 0e's design

Pre-registered in amendment 7 before any run. Four parts, on hyperlolipop, branching from
`s37-v2-control` — a host licensed for this because `lr_branches.py` opens no run record and makes
no throughput/MFU/VRAM claim, which is how Phase 0b's whole @131900 grid ran there.

| run | what | why |
|---|---|---|
| **A** | ladder m ∈ {6,10,14,20,28,40,56,80,110}, 3 reps, `--at 100,300`, traced | locate the onset; ~1.4× spacing across the suspected transition, short horizon because catapults resolve fast |
| **B** | m ∈ {10,30} at `--at 100,300,1000`, traced | the two multipliers Phase 0c already measured — so the per-step shape *explains those cells* rather than telling a separate story |
| **C** | m ∈ {160,240,360} | bracket `ηmax` from above; diverged branches record and continue |
| **D** | ladder at **@26380** (epoch 10) | curvature sets the threshold and curvature moves — an onset that does *not* move is evidence against the account |

**Predictions, stated before the data.** (1) At some m between 10 and 30 the trace acquires a rise
then a fall, absent at m ≤ 10. (2) That same m is where `S/m` departs the plateau — *onset and
collapse-breakdown are the same threshold*, which is the whole hypothesis. (3) Above onset the
settled loss is higher but still falling, until a second threshold where branches go non-finite.
(4) The gradient-norm trace spikes and recovers with the loss. (5) The onset multiplier differs
between the two checkpoints.

**What would refute it:** a breakdown with no loss rise anywhere in the trace; or a rise that never
recovers (that is divergence, not a catapult); or onset and collapse-breakdown at clearly different
multipliers.

## 4 · What Phase 0e measured

**Completed 2026-09-18, 12/12 jobs, no thermal reboot.** Artifacts at
`$data_root/data/lr_catapult/s37-v2-control@{131900,26380}/` — synced to node1 on 2026-09-18, so
these re-derive on either host rather than resting on a commit body.

**The onset, and the discriminator that finds it.** Peak height alone does not separate a catapult
from minibatch noise; *coherence* does — a catapult is a monotone climb then a collapse, noise is a
single spike. Counting consecutive rising steps into the peak (first 50 steps, @131900):

| m | peak/loss₀ | peak @step | rising steps | reading |
|---|---|---|---|---|
| 6–14 | 3.0–5.1 | 32–41 | 1.0–1.3 | noise |
| 20 | 6.7 | 16 | 2.0 | transitional |
| **28** | **56.7** | **9** | **3.0** | **catapult** |
| 30 | 135.3 | 6.5 | 3.0 | catapult |
| ≥40 | 194–89,575 | 6.5–21 | 1.0–3.5 | catapult, but faster than one step |

**The metric's definition includes its window, and that is not a detail.** Peak/loss₀ is taken over
the **first 50 steps, as a ratio to step 1**. Searched over the full 300-step trace instead, m=6
reads 3.9 at step 230 and m=10 reads 4.6 at step 165 — and the ladder appears not to reproduce. The
cause is that at m ≤ 14 the global maximum over 300 steps is *the noisiest step of a long random
walk*, not an excursion: the same error the rise count exists to avoid, one level up. An unwindowed
peak is a different statistic with a different meaning.

**The metric also saturates above onset** and that limit must travel with it: by m≥40 the excursion
completes *inside* a single step, so the rising-step count falls back to 1 while peak/loss₀ is
194×–89,575×. A rise count of 1 at high m must never be read as "no catapult". It discriminates at
the boundary, which is where it is needed.

This refuted a counter-prediction made before the traces existed (that m=10 catapults too, which
would put onset *below* the breakdown): m=10 peaks at 0.52 on **one** rising step at step 26, inside
ordinary 0.15–0.35 variance. Its elevated held-out loss is a 10× larger step landing further into a
worse region — which the drift/diffusion picture already said.

### The result that matters most is not the onset

**Nothing diverged. Anywhere. 0 of 45 records.** Including m=360 — 360× the checkpoint's own η,
loss peaking 89,575× — which still recovered to 7.12. That is **60× of multiplier above onset with
the third phase never reached.**

Tier M's structure is *ordered*: monotone → catapult → divergent. SCMD reaches the second and never
the third. And the likely reason is not that our constants differ — it is that **the divergent phase
may not exist for AdamW at all.** Every `ηmax` in §1 is derived for plain GD, where the update is
unbounded in the gradient; AdamW's per-coordinate normalisation bounds the step to ~η whatever the
gradient does, so "parameter magnitudes diverge" may be unavailable to it by construction.
`cohen2022adaptive` is the only adaptive bridge in the library and it names this mechanism for the
*stability* threshold, not the divergence one. That is a materially stronger claim than "the
constants do not transfer", and it is **untested**: nothing here measures the update norm. Logging
‖Δθ‖ per step alongside Phase 0f's sharpness probe is nearly free and would settle it.

### Onset vs breakdown: REFUTED — they are different thresholds

**Phase 0d completed 2026-09-18 and the campaign's central prediction fails.** Amendment 7 predicted
the catapult onset and the collapse breakdown are *the same threshold* — "which is the whole
hypothesis". They are not:

| | bracket | from |
|---|---|---|
| collapse breaks | **10 < m\* ≤ 15** | Phase 0d, `S/m` at t=3000 |
| catapult onset | **probabilistic, ~20** | incidence 0/13 at m≤15, 1/4 at m=20, 3/3 at m=28 |

> **Corrected 2026-09-18: the onset is not sharp, and "a 9× jump between m=20 and m=28" was a metric
> artifact.** `peak/loss₁` divides by the loss at *step 1*, evaluated before any update — a
> **per-replica constant** (spread 1.0000 within a replica across all 14 multipliers) that varies
> **1.89×** *between* replicas (0.1053–0.1994). It cancels in a paired comparison across m, which is
> what the ladder was built for, but it inflates cross-replica scatter, so averaging the ratio over
> replicas is the wrong operation — the same multiplier read 6.7 in Phase 0e and 17.2 in Phase 0d.
> On the **absolute** peak the structure is a smooth band (0.37 → 0.96 through m=20) with excursions
> an order of magnitude above it. Catapulting is a per-replica **event** whose probability rises
> with m: at m=20 the peaks are 0.96, 0.78, 0.92 and **5.42** — one replica fires, three do not.
> Phase 0e read m=20 as "marginal" because all three of its replicas happened not to fire.
> **This strengthens the refutation rather than softening it:** the collapse breaks at m≤15, where
> *zero of thirteen* replicas catapult at all.

`S/m` at t=3000 — the group amendment 6 pre-committed to, and the only one with in-regime anchors:
m=1 **2950.4**, m=3 **3226.8**, m=10 **3191.1** (the plateau), then m=15 **2368.8**, m=20 **1737.8**,
m=30 **1799.8**, all three below it. Nested against the pre-registered bound of 1.30: m≤10 passes at
1.0937, **m≤15 fails at 1.3622**, m≤20 fails at 1.8568.

**So the SDE description stops holding well before the catapult fires**, leaving a region around
m≈15–20 where the collapse is gone and no catapult has started.

**What survives, and it is not nothing.** This is *positive* evidence for §2's own position — that
edge-of-stability/catapult and the diffusive/ballistic split are **different axes**. §2 predicted
exactly this disagreement, and Phase 0e had already shown the m=30 breakdown happening with zero
non-finite steps, i.e. off the instability axis entirely. Two distinct thresholds with a region
between them is a *stronger* structural result than the coincidence would have been. The framework
survives; the unification claim does not. What was wrong was the prediction, not the reading it was
built on.

**Two things that complicate a clean boundary, neither suppressed.** m=15's failure is **marginal**
— 1.3622 against a 1.30 bound, where m=20's 1.8568 is decisive — so a slightly looser
pre-registered bound would have passed it, and the departure looks *graded* rather than sharp. And
at the higher-t groups, which have **no in-regime anchor**, m=15 and m=20 agree with *each other*
while m=30 does not: t=9000 gives 7124.6 / 5927.5 / 3899.8, and t=30000 gives 20298.3 / 20571.3 /
13331.9 — m=15 and m=20 agreeing to **1.4%**. "15 and 20 are both outside" and "15 and 20 behave
alike" are both true; which boundary you quote depends on which t-group you read. t=3000 is the one
amendment 6 pre-committed to, so it is the one that counts.

**A reduction caveat that bites.** m=15/20's n values (200/600/2000 and 150/450/1500) are off the
√10 lattice, so a combined reduction goes ragged and `lr_branches_read` returns `beta_S = None` for
every multiplier and `sde_residual_rms = None`. **The combined reduction speaks only to the
collapse**; the β_S table and the 0.1561 identity residual must be quoted from the lattice-only
reduction. `sde_valid_v2_from_branches` refuses the ragged readout outright rather than scoring a
partial one — the "refused, never defaulted" rule catching the case it was written for.

### Prediction (5) is NOT supported — corrected 2026-09-18

**This section previously claimed "at matched absolute η the epoch-10 checkpoint catapults harder"
and cited it as evidence that the mid-training-checkpoint axis is real. An independent
re-derivation refuted it, and the refutation reproduces here.** Interleaving both checkpoints by
absolute η (peak/loss₁, first 50 steps):

| η | 2.33e-3 | **2.94e-3** | 3.33e-3 | 5.00e-3 | **5.89e-3** | 6.67e-3 | **8.24e-3** | 9.33e-3 | **1.18e-2** | 1.33e-2 | **1.65e-2** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ckpt | 131900 | **26380** | 131900 | 131900 | **26380** | 131900 | **26380** | 131900 | **26380** | 131900 | **26380** |
| peak/l₀ | 5.1 | **9.2** | 6.7 | 135.3 | **96.3** | 194.1 | **182.9** | 902.7 | **1116.3** | 4010.7 | **2810.7** |

@26380 is above its neighbours at the **lowest** matched point and **below** them at every higher
one — 96.3 under 135.3 which sits at *lower* η, 182.9 under 194.1 likewise, 2810.7 under 4010.7
likewise. One point up, four down: not a consistent ordering.

**And the surviving half dissolves under unit conversion.** The onset brackets are disjoint in
multipliers (10 < m ≤ 20 at @26380, 20 < m ≤ 28 at @131900) — but η₀ differs by **1.766×**
(2.9426e-4 vs 1.6662e-4), and converting @26380's bracket into @131900 multiplier units gives
**(17.7, 35.3], which contains (20, 28] entirely.** A multiplier difference of exactly the size the
cosine schedule already implies is not evidence that curvature moved.

**What this is and is not.** It is *not* a refutation of `jastrzebski2020breakeven`, and not
evidence that the checkpoint axis is flat. It is a statement about **this design**: @26380's
multipliers were never chosen to land on @131900's absolute η values, so the grid cannot resolve
the axis. @26380 also carries 2 replicas over 5 multipliers against @131900's 2–3 over 13, so its
bracket is twice as wide by construction.

**The fix is cheap and specific**: run @26380 at multipliers that land on @131900's absolute η —
m ∈ {7.9, 11.3, 15.9, 17.0, 22.6}, being {14, 20, 28, 30, 40} ÷ 1.766. Five short branches. Worth
doing precisely because lane 1 found *no* literature measuring the catapult from a mid-training
checkpoint, so this is the row where a clean measurement buys most and the current one supports
least.

## 4b · Phase 0e-b — the matched-η ladder, and a third outcome neither branch predicted

Phase 0e-b ran on hyperlolipop 2026-09-18 14:10–16:08Z: @26380 at m ∈ {7.9, 11.3, 15.9, 17.0,
22.6}, three replicas, `--at 100,300`, traced. Every branch completed; none diverged. Read on
**absolute peak loss** (amendment 11's corrected metric), first 50 steps, against @131900 at the
matching absolute η:

| η | @131900 (epoch 49) | | @26380 (epoch 10) | |
|---|---|---|---|---|
| 2.33e-3 | 0.62 0.63 0.71 | 0/3 | 0.47 0.53 0.54 | 0/3 |
| 3.33e-3 | 0.72 0.97 0.98 | 0/3 | 0.64 0.65 0.67 | 0/3 |
| **4.67e-3** | 5.20 6.69 12.56 | **3/3** | 0.84 0.92 11.05 | **1/3** |
| **5.00e-3** | 15.25 25.09 | **2/2** | 1.09 1.27 4.17 | **1/3** |
| 6.66e-3 | 8.14 24.83 55.17 | 3/3 | 16.36 23.73 52.14 | 3/3 |

**"Matched η" means matched to within 0.35%, not exactly.** The multipliers were computed as
{14, 20, 28, 30, 40} ÷ 1.766 and then *rounded to one decimal* — the exact values are 7.9273,
11.3247, 15.8546, 16.9870, 22.6494 — so each pair differs by 0.078% to **0.343%** in η (worst case
m=14 ↔ 7.9: 2.3327e-3 against 2.3247e-3). Immaterial against a magnitude spread of 2.35× at fixed
initial condition, and the rows above are sorted by η so the offset is visible rather than hidden.
Recorded because someone re-deriving this later will find the two ladders do not share an η value
exactly, and should not conclude they have the wrong grid. Raised by the peer review session from
`lr_trace_read.py`'s own output.

**The prediction was stated before the run and is refuted in its direction.** The queue note
predicted that if the onset is set by curvature and curvature falls over training, @26380 should
catapult *harder* at every matched η and its onset in η should sit *below* @131900's 4.67e-3.
Measured: the two agree at the bottom (0/3, 0/3) and at the top (3/3, 3/3) and **@26380 catapults
LESS in the transition band** — 1/3 against 3/3 at 4.67e-3, 1/3 against 2/2 at 5.00e-3. Its onset
in η is at or *above* the later checkpoint's, not below.

**The stated alternative is not supported either, and that is the third outcome.** The note's other
branch was "if the two ladders agree within scatter at matched η, the onset is a function of η
alone and the checkpoint axis is flat across epochs 10–49". They do not agree within scatter in the
transition band. So the checkpoint axis appears real and points *opposite* to the curvature-decay
account — which is the one reading the design was not set up to distinguish from noise.

**Under-powered, and the number says so rather than the prose.** Pooling the two transition-band
rows gives 5/5 against 2/6, Fisher exact two-sided **p = 0.0606**. That does not clear 0.05. The
honest statement is: the predicted direction is excluded at this power, the opposite direction is
suggested and not established, and resolving it needs replicas rather than cleverness.

**Robust to the threshold, because the peaks are bimodal.** Incidence is identical at every
threshold in [1.5, 3.0] and moves by one cell at 5.0. Over the 68 traced records — equivalently the
**65 distinct initial conditions**, and the statistic is the same either way — there is **no peak
between 1.269 and 3.943**, a 3.108× empty gap and the largest multiplicative gap anywhere in *that*
distribution. The invariance was checked rather than assumed: all three duplicated cells sit in the
clean band, so neither population moves the bound. It would not have been safe to assert one
silently — the next set of duplicates to land near a boundary would break it.

**And the band has since been filled, by the very phase whose write-up quotes it.** Exactly one
record falls strictly inside 1.269–3.943: Phase 0g's m=28 r1, at **2.216**. (@26380's 3.943 is the
band's own upper *endpoint* — the record that defines it — and its 4.172 sits above the band
entirely; both were already in the 68 and neither fills it. A first draft of this paragraph called
all three "inside it", which is wrong on two of the three.) Over all **98** traced records the
largest multiplicative gap is 2.328× between 6551.582 and 15253.822 — up in the sparse m=360 tail,
with no bearing on the clean/catapult boundary. So the
3.108× gap is a property of the 68-record snapshot and **not of the phenomenon**, and the sentence
above must be read with its scope attached.

**The argument it was supporting does not need it.** An incidence is the right summary because the
quantity is a *threshold crossing* whose magnitude varies by 1.98× at fixed initial condition
(§4d) — a mean over that reports a value no single draw predicts, bimodal or not. That form was
always the stronger one and it survives the band being populated. A branch either stays under ~1.3 or lands
above ~4. The catapult is a discrete event in the data, not a peak that grows continuously with η,
and that is why an incidence is the right summary and a mean would have been the wrong one.

### Every catapult fires by step 26 and peaks by step 42, which retires the exposure confound

The pooled incidences in §4 draw on two grids with very different horizons — `lr_catapult` runs 300
steps, `lr_branches` runs 1500 (m=20) and 2000 (m=15). A longer branch has proportionally more
chances to catapult, so pooling them is only legitimate if the event window is short. It is:

| branch | horizon | peak | at step | first > 2.0 |
|---|---|---|---|---|
| @131900 m=20 r3 | 1500 | 5.42 | 9 | 9 |
| @131900 m=28 r1 | 300 | 5.20 | 10 | 6 |
| @26380 m=10 r0 | 300 | 3.94 | 26 | 26 |
| @26380 m=15.9 r0 | 300 | 11.05 | 26 | 13 |
| @26380 m=17 r2 | 300 | 4.17 | 18 | 18 |

**Scanned over all traced records on both hosts, not sampled** — 68 records, **65 distinct initial
conditions** (Phase 0d and Phase 0e share three m=20 cells), and the counts below are the same under
either population because all three duplicates sit in the clean band: 38 cross 2.0, the
*latest first crossing* is **step 26** and the latest *peak* is **step 42** (m=110 r2, peak
1063.67); 37 of 38 cross by step 22. Both bounds sit inside amendment 9's pre-registered 50-step
window with room to spare. The five rows above were a sample, and the peak-step bound is the one a
sample missed — flagged by the peer review session, confirmed here by the full scan.

**The one m=20 event fires at step 9 of 1500 available.** The m=15 branches had 2000 steps and 6.7×
the exposure of the 300-step ladder and produced zero. So the extra horizon is not where the events
are, the pooled counts are comparable, and restricting the metric to amendment 9's 50-step window
changes no incidence at any threshold — it only lowers the *clean* branches' maxima (m=6: 0.49 →
0.37), widening the bimodal gap.

This sharpens what "event rate" means. It is a rate over **initial conditions** — the first few
minibatches after the learning rate jumps — not a hazard accumulating along the trajectory. That is
`lewkowycz2020catapult`'s picture read literally: the spike is the response to the sudden change in
η, and it resolves within tens of steps or not at all.

### The m=20 cells are not seven independent replicas — and why that matters twice

Phase 0d (`lr_branches`) and Phase 0e (`lr_catapult`) both ran m=20 r0–r2 at @131900, so a naive
pool reads seven replicas where there are **four** distinct initial conditions. The peer review
session flagged the duplication; the mechanism turns out to be sharper than "the same trajectory
twice". Step 1 is **bit-identical** across the two runs (0.199423319 in both), so they share the
initial weights *and* the first minibatch — but they then diverge chaotically: 1.6e-4 at step 2,
4.6e-2 by step 9, **1.5e-1 by step 11**, three orders of amplification in ten steps. The peaks agree
to ~1% (0.9692 vs 0.9604) only because every m=20 replica sits in the same narrow clean band; that
agreement is a property of the band, not evidence of identity.

**The count correction stands and is conservative for §4b.** With all four distinct replicas,
@131900 at η = 3.33e-3 reads 1/4 rather than 0/3, which puts its onset in η *lower* and makes the
"@26380's onset is at or above" reading **stronger**, not weaker. §4b's table deliberately uses the
matched 3-replica set from the single grid that has one at every matched η.

**And it qualifies the mechanism claim above.** Identical initial conditions plus identical data,
perturbed only at the 1e-4 level by floating-point nondeterminism, produce visibly different
trajectories within ten steps at m=20. So "a rate over initial conditions" is the right *contrast*
with "a hazard along the trajectory", but it must not be read as *determined by* the initial
condition: at these multipliers the dynamics amplify 1e-4 to 1e-1 inside the event window. Whether
the same initial condition can flip clean↔catapult at the onset is unmeasured, and is the cheapest
remaining test in the campaign — repeat one initial condition N times under nondeterminism alone.

**That test is Phase 0h and its cell is m=20, not m=28**
(`plan/queue/2026-09-18-hyperlolipop-p17-phase0h.toml`, pre-registered at amendment 14). This
paragraph first named m=28, which is the weaker experiment and was corrected by the peer review
session before it was corrected here: at m=28 three of three replicas fire, so a repeat can only
fail to flip. m=20 is the campaign's only **mixed** cell — three clean at 0.96/**0.78**/0.92 and one
firing at 5.42 — so a flip is visible in *both* directions there and nowhere else. (This line first
read 0.85, which is r1's peak over its **full 1500-step trace**; the metric is the 50-step window
and the windowed value is 0.775. §4b line 202 and amendment 11 had it right; `[phase0h]`'s queue
note and amendment 14 carry the 0.85 and are left uncorrected in place, because a pre-registration
is append-only — the correction is amendment 17.)

**The margins are what make this cell worth running**, and they are the quantity 0g showed to be
decisive. Over all seven existing m=20 records the multiplicative distance from the 2.0 threshold
runs **2.037× to 2.781×** — every one under 3× — against nine of ten cells in Phase 0g sitting
3.8× to 7,627× away. m=20 is the first cell in the campaign where a concordance would carry
information.

### Row 3 was not delivered by this run, and the reason is worth recording

`4667608` created a second worktree so 0e-b would inherit the per-step **‖Δθ‖** column without
checking out a live job's tree. The worktree was created at `862559a`; the `cwd` fix landed one
commit later, in `4667608` itself, and never reached the working copy. The queue file that ran
still pointed at the old tree, so 0e-b produced `trace_cols` of width 4. Row 5 above is unaffected
and complete. **A fix whose target is a working copy is not delivered by committing it** — and
`trace_cols` being *in* the record is what turned this into a one-command check instead of an
inference from a plot. Phase 0g re-runs the ladder that needs the column
(`plan/queue/2026-09-18-hyperlolipop-p17-phase0g.toml`).

## 4c · Phase 0g — row 3, and the divergent phase is unreachable by construction

Phase 0g ran on hyperlolipop 2026-09-18 16:11–17:36Z: m ∈ {10, 28, 56, 160, 360} at @131900, two
replicas, `--at 100,300`, traced with the per-step **‖Δθ‖** column. Ten branches, none diverged.
Records at `$data_root/data/lr_catapult/s37-v2-control@131900-unorm` on both hosts.

**The prediction was stated in the queue note before the run and is confirmed by an order of
magnitude more than it asked for.** Over a 36× span in η:

| | low end | high end | span |
|---|---|---|---|
| loss peak | 0.498 | 15,254 | **30,638×** |
| gradient norm (pre-clip) | 1.57 | 13,660 | **8,705×** |
| **‖Δθ‖ / η** | **1874** | **2107** | **1.124×** |

The prediction was "flat within 3× end to end". It is flat within **12%** while the gradient that
drives it moves nearly four orders of magnitude.

| m | η | loss peak | grad max | ‖Δθ‖ max | ‖Δθ‖/η | median/η |
|---|---|---|---|---|---|---|
| 10 | 1.666e-3 | 0.50 / 0.51 | 1.6 / 5.2 | 3.133 / 3.123 | 1880 / 1874 | 1551 / 1514 |
| 28 | 4.665e-3 | 12.03 / 2.22 | 250 / 62 | 9.197 / 8.986 | 1971 / 1926 | 1076 / 917 |
| 56 | 9.331e-3 | 204 / 75 | 996 / 259 | 18.61 / 18.47 | 1995 / 1980 | 838 / 684 |
| 160 | 2.666e-2 | 791 / 2101 | 939 / 1634 | 53.64 / 55.23 | 2012 / 2072 | 526 / 562 |
| 360 | 5.998e-2 | 6552 / 15254 | 4664 / 13660 | 126.4 / 117.8 | 2107 / 1964 | 399 / 372 |

**So `doc/p17-catapult.md` §4's explanation for Phase 0e's biggest surprise is now measured rather
than proposed.** Nothing diverged anywhere — not at m=360, where the loss peaks at 15,254 and still
recovers — because AdamW's per-coordinate normalisation pins the parameter update at ~2000·η
whatever the gradient does. `zhu2023quadraticcatapult`'s ordered structure has the divergent phase
at η_crit < η < η_max, where loss *and* parameters diverge; under AdamW the second conjunct is
**unreachable by construction**, not merely unreached by luck of our constants. The measured **ceiling**
sits at **30.7% of √N = 6871** (N = 47.2M) — that is the ladder's maximum, 2107, which is what "the
bound" means; the ladder *mean* is 1978, or 28.8%, and this paragraph first quoted the mean as
though it were the bound. Either way it is what a bound binding on some coordinates and not all
looks like.

**And the median falls while the max is pinned**, monotonically on *both* replica chains:
1551 → 1076 → 838 → 526 → 399 and 1514 → 917 → 684 → 562 → 372, a **3.89×** and **4.08×** decrease
across the same span over which the max moves 1.12×. (Pooled across both chains the range is
4.17×, which is a different quantity from either chain's fall and should not be quoted as one.) So raising η does not move the
typical coordinate's update at all in absolute terms — it buys a larger *spread* of per-coordinate
updates with the same ceiling. That is a sharper statement than "the update is bounded" and it was
the review session's reading of the two interim cells, confirmed over the full ladder.

### The ten pairs: 10 of 10 concordant, and 9 of them were never a test

Phase 0g re-runs Phase 0e's multipliers with the same `--seed` and replica indices, and replica
seeding is `(seed, r)`-derived and independent of `m`, so every branch is a **repeat of the same
initial condition and data stream** — bit-identical at step 1. That makes 0g an unplanned Phase 0h
at multipliers 0h does not cover. Read with `repeat_spread` (amendment 15, report-only):

| m | r | outcome | spread | **margin** | peaks |
|---|---|---|---|---|---|
| 10 | 0 | concordant | 1.05 | 3.82 | 0.498 0.523 |
| 10 | 1 | concordant | 1.00 | 3.94 | 0.508 0.508 |
| 28 | 0 | concordant | 1.04 | 6.02 | 12.031 12.560 |
| **28** | **1** | concordant | **2.35** | **1.11** | **2.216 5.204** |
| 56 | 0 | concordant | 1.57 | 64.9 | 129.7 204.0 |
| 56 | 1 | concordant | 1.47 | 37.7 | 75.4 111.3 |
| 160 | 0 | concordant | 1.01 | 393 | 785.9 790.9 |
| 160 | 1 | concordant | 1.10 | 1051 | 2101 2316 |
| 360 | 0 | concordant | 1.00 | 3274 | 6548 6552 |
| 360 | 1 | concordant | 1.01 | 7627 | 15254 15411 |

**Ten for ten is one informative cell, not ten.** `margin` is the multiplicative distance from the
threshold to the *nearer* of the two peaks, and nine of the ten pairs sit between 3.8× and 7627×
away from it. A cell that far from the cut cannot fail to be concordant whatever the dynamics do, so
its agreement is not evidence about determinism — it is evidence that the cell was never a test.
Only m=28 r1, at margin 1.11, was ever in a position to disagree. **The claim "whether it fires is
determined by the initial condition" therefore rests on one cell**, which is exactly why Phase 0h is
pre-registered at m=20, the marginal one.

**The spread carries a structure worth recording, reported without a reading.** It is not monotone
in m: 1.05, 1.00 at m=10 (clean), rising to **2.35** at m=28 (just past onset), 1.57 and 1.47 at
m=56, then collapsing to 1.01, 1.10, 1.00, 1.01 at m=160 and 360. Magnitude variability at fixed
initial condition **peaks at the onset and decays on both sides** — deep in the catapult regime the
excursion is reproducible to 1%, and far below it there is nothing to vary. That is what one would
expect if the chaotic window matters only where the outcome is marginal, but this measures two
replicas per cell and is not offered as more than a shape.

## 4d · Phase 0h — whether a cell fires IS fixed by its initial condition; how big it gets is not

Phase 0h ran on hyperlolipop 2026-09-18 17:29–20:2xZ: m=20 at @131900, six fresh output
directories at `--replicas 4`, `--at 100,300`, traced. Twenty-four branches, none diverged. With
Phase 0d's and Phase 0e's records that is **eight repeats of r0/r1/r2 and seven of r3** — exactly
the counts amendment 14 pre-registered, before any of them existed.

**No initial condition went both ways.** The pre-registered refutation condition — one clean repeat
of r3, or one firing repeat of r0/r1/r2 — did not fire.

| | r | n | outcome | spread | margin | peaks |
|---|---|---|---|---|---|---|
| **within-0h** | 0 | 6 | concordant clean | 1.10 | 1.896 | 0.960 … 1.055 |
| | 1 | 6 | concordant clean | 1.19 | 2.290 | 0.734 … 0.873 |
| | 2 | 6 | concordant clean | **2.07** | **1.161** | 0.834 0.868 0.949 0.968 1.466 **1.723** |
| | 3 | 6 | concordant **firing** | 1.36 | 2.404 | 4.808 4.880 5.214 5.875 6.477 6.526 |
| **pooled** | 0 | 8 | concordant clean | 1.10 | 1.896 | 0.960 0.960 0.964 0.964 0.966 0.968 0.969 1.055 |
| | 1 | 8 | concordant clean | 1.21 | 2.290 | 0.719 0.734 0.737 0.775 0.800 0.818 0.843 0.873 |
| | 2 | 8 | concordant clean | **2.07** | **1.161** | 0.834 0.868 0.916 0.949 0.968 0.982 1.466 1.723 |
| | 3 | 7 | concordant **firing** | 1.36 | 2.404 | 4.808 4.880 5.214 5.418 5.875 6.477 6.526 |

**Both tables are reported because they answer different questions, and here they agree.**
*Within-0h* is six draws under one code version; *pooled* adds Phase 0d's and Phase 0e's draws,
which were taken before the update-norm column existed. Every margin is identical to three
decimals and only r1's spread moves (1.19 → 1.21), so the code boundary does nothing at this cell —
measured within-phase, where the ten 0e↔0g pairs had only predicted it.

### The test

Thirty-one runs, seven firings, sorted perfectly by initial condition: r3 fires **7 of 7**, and
r0/r1/r2 fire **0 of 24**. Under the null that the outcome does not depend on the initial condition,
the firings are an exchangeable 7-subset of the 31 runs, and

> P(all seven firings fall within a *single* cell) = [C(8,7)·3 + C(7,7)] / C(31,7) = 25 / 2,629,575
> = **9.51e-6**.

**That is the figure to quote, not 3.80e-7.** The latter is P(*this exact* arrangement) = 1/C(31,7),
and it privileges r3 after seeing which cell fired. The "at least as extreme" form does not, and it
is still five orders below 0.05.

### Why this one counts, when 0g's ten pairs did not

r2's closest approach is **1.723 against a threshold of 2.0 — 13.8% below the cut, six times**, at
margin 1.161. Phase 0g's nine concordant cells sat 3.8× to 7,627× away, where agreement was
guaranteed whatever the dynamics did. m=20 is the first and only cell in the campaign that was in a
position to disagree, and it did not. That is the whole difference between *tested* and *not yet
contradicted*, and it is why amendment 14 chose m=20 over m=28, where three of three fire and a
repeat can only fail to flip.

### What is and is not established

**Established, and LOCAL — §4e refutes it at another cell**: at m=20 on this checkpoint, *whether* a
branch catapults is fixed by its initial condition across 31 runs, against a null at 9.51e-6, with
one cell close enough to the threshold for the test to have teeth. Phase 0i then tested the same
property at @26380 m=17 and two of three cells flipped on the first repeat, so this is a fact about
*this cell*, not about the catapult. The caveat two paragraphs below — "four initial conditions is
four, at one m, on one checkpoint" — is vindicated rather than contradicted.

**Not established, and the data argues against it**: that *how big* the excursion gets is fixed.
r2 spans 0.834 to 1.723 (2.07×) and r3 spans 4.808 to 6.526 (1.36×) at fixed initial condition. The
whether/how-big split first visible in 0g's four pairs is now measured at the marginal cell.

**Not claimed at all**: anything about other multipliers. Four initial conditions is four, at one m,
on one checkpoint. §4b's "a rate over initial conditions rather than a hazard along the trajectory"
now has its first direct support.

### The strange part, which is a finding and not a caveat

**The chaotic amplification is undiminished by this result, and that is what makes it interesting.**
At this same multiplier, two runs from an identical initial condition are bit-identical at step 1
and then separate 1.6e-4 → 4.6e-2 → **1.5e-1 by step 11** — *inside* the event window, which closes
by step 26. The state diverges by three orders of magnitude while the binary outcome does not move
at all: 31 runs, perfect sort, p = 9.51e-6.

So the picture is not "the trajectory is determined". It is that a quantity which varies by 2.07×
at fixed initial condition (r2's peak height) sits on one side of a threshold every single time,
and the sign of that comparison is settled by the first minibatch even though nothing else about
the trajectory is. A reader who takes "determinism confirmed" away from §4d without this has the
wrong picture of what was confirmed.

**A conditional worth stating and not asserting.** If whether-a-cell-fires is initial-condition
determined at m ≤ 15 as well as at m=20, then §4b's "0 of 13 at m ≤ 15" stops meaning *no catapult
happened to occur in thirteen draws* and starts meaning *these thirteen initial conditions do not
catapult at that multiplier* — a statement about the conditions rather than about the sampling, and
a stronger first limb for the two-threshold ordering. **It is not asserted**: the property is
measured at m=20 only, most of those thirteen cells carry a single draw, and extrapolating it
across the very threshold one is trying to locate is circular. Recorded as a consequence that
follows *if* the property extends. Raised by the review session, which also holds that the ordering
paragraph should stay OFFERED on this evidence — a result about one of two thresholds does not
promote a claim about the relationship between them, and the mechanism half is Phase 0f's.

**And the firing side reproduces about as reliably as the clean side**, which was not obvious in
advance. r3's spread is 1.36 over seven draws, tighter than r2's 2.07, and every draw fires. The
natural prior — that an excursion is the more variable outcome — is wrong here and was right at
m=28 r1 (2.35×). Two cells is not enough to say which is typical, and no mechanism is offered.

## 4e · Phase 0i — the property does NOT generalise, and the prediction failed at the first repeat

Phase 0i ran @26380 m=17, the campaign's tightest mixed cell, to ask whether §4d's
initial-condition determinism extends to a second checkpoint and a second multiplier. **It does
not.** Two of three cells flipped on the *first* repeat, and amendment 19's pre-registered
prediction of concordance is refuted.

| r | first draw | repeat 1 | |
|---|---|---|---|
| 0 | 1.269 clean | **14.748** fires @21 | **discordant** |
| 1 | 1.086 clean | **6.420** fires @11 | **discordant** |
| 2 | 4.172 fires @18 | 4.772 fires @46 | concordant |

Verified as genuine repeats before anything was concluded: step 1 is **bit-identical** on all three
(0.2558219671456864, 0.16643129953036306, 0.21183022628302323), same `lr` 5.002483e-03, same
multiplier.

**§4d is not wrong; its scope was.** Phase 0h's result stands exactly as measured — 31 runs, perfect
sort, p = 9.51e-6 — but it is a fact about **@131900 m=20**, not about the catapult. One cell
showing initial-condition determinism and another refuting it at the first opportunity makes the
property *local*. §4d's own "four initial conditions is four, at one multiplier, on one checkpoint"
was the right caveat and is now vindicated rather than contradicted.

**And the refutation is not marginal, which is the stronger half.** r0 did not creep over 2.0 — it
reached 14.748, a factor of **11.62** above its own first draw, and r1 reached 6.420, a factor of
5.91. So this is not a near-boundary cell tipping across a threshold: the *same* initial condition
produces either a full catapult or none, and which one is undetermined. Phase 0h's cell could never
have shown that, because at m=20 the clean replicas never came within 1.9× of the cut.

### The margin apparatus transfers ordinally and not cardinally

Amendment 21 ranked the three cells by how informative each was: **r0 > r1 > r2**. The outcome was
r0 flipped, r1 flipped, r2 did not — **the predicted order exactly**. What failed is the
*calibration*: r0 was said to need ×1.58 against a demonstrated clean ceiling of 1.797, and it moved
×11.62; r1 was said to need ×1.84, "beyond anything measured", and moved ×5.91.

So the apparatus is **valid within a cell and ordinally suggestive across cells, but its magnitudes
do not transfer at all**. A first draft of this section said "worthless across cells", which throws
away the half that worked — flagged by the review session, whose apparatus it half was. Three cells
and two flips is weak evidence for even the ordinal half, and it is recorded at that strength.

### r2's concordance is fragile in a way the margin cannot see

Phase 0h's firing cell crossed the threshold at **step 9 in all seven draws** — timing perfectly
rigid while its peak varied 1.36×. Phase 0i's r2 crossed at **step 18, then step 46**: the peak
barely moved (4.172 → 4.772) and the *timing* moved 2.6×.

**The metric window is 50 steps.** r2's second crossing is at step 46 of 50. One more step of delay
and it would read *clean* — not because its excursion shrank but because it started too late to be
inside the metric. So r2 is not rigid the way 0h's r3 was; it is a cell whose crossing time is
wandering near the window edge, and its concordance may be one draw from a window artifact rather
than a fact about the dynamics. Raised by the review session; the crossing-time column that shows it
exists because §6's `fired_at` was built to return crossing and peak as separately named values.

### The confound has partial evidence already in hand

0h's cell and 0i's differ in **both** checkpoint (epoch 49 vs 10) and multiplier, so this design
cannot say which axis carries the difference. But the two original grids already disagree in a way
that points at the checkpoint:

| | firing fraction by multiplier |
|---|---|
| @131900 | m=6 0/3 · m=10 0/3 · m=14 0/3 · m=20 0/3 · **m=28 3/3** |
| @26380 | m=7.9 0/3 · **m=10 1/2** · m=11.3 0/3 · m=15.9 1/3 · m=17 1/3 · m=20 2/2 · m=22.6 3/3 |

**This paragraph originally read that @131900 is a clean step with no mixed cell anywhere, giving
the checkpoint axis independent support. That is false and the error was mine and the review
session's jointly.** @131900 *does* have a mixed cell — **m=20 at 7 of 31** — and it is Phase 0h's
own cell, whose entire purpose was to demonstrate that it is mixed. The "0/3 · 0/3 · 0/3 · 0/3 ·
3/3" both of us quoted are **original-grid counts from before Phases 0d and 0h added replicas**.

**And once the comparison is normalised, it does not support the checkpoint hypothesis at all.**
Counting multipliers sampled *strictly inside* each onset bracket:

| | bracket | sampled inside | of those, mixed |
|---|---|---|---|
| @26380 | (11.3, 20) | 15.9, 17 | **2 of 2** |
| @131900 | (15, 28) | 20 | **1 of 1** |

Same rate. The raw 3-versus-1 mixed-cell count is **sampling density, not band width**: Phase 0e-b
densified @26380's onset region and nothing ever densified @131900's, which still has four
unsampled points inside its bracket (18, 22, 24, 26) against @26380's one. So *"the stochastic band
widens earlier in training"* is **withdrawn**, not softened. What survives is only that the
checkpoint axis remains the natural hypothesis and that Phase 0i settles neither axis.

**The cheap discriminating experiment is one multiplier**: @131900 at m ≈ 24, the point inside that
bracket whose sampling would show whether @131900's band is genuinely narrow or merely unsampled.
Three replicas would do it.

One difference does survive at its own weak strength: @26380 has a mixed cell **below** its bracket
(m=10 at 1/2, beneath an all-clean m=11.3), and @131900 has nothing comparable. That is
non-monotonicity rather than band width — and it rests on **two draws**, which is exactly the
footing §4e's own r0 observation has just shown can invert.

**It was attacked and it held, and the failed attack is the more useful result.** The review session
proposed that m=10 r0's firing draw is a noise *spike* rather than a catapult: its peak of 3.943
arrives at step 26 from 0.423 and falls back to 0.460 the next step — one step up ×9.3, down ×8.6,
and the only step above 2.0 in the whole window. If that were noise, the surviving asymmetry would
be a misclassification. **It is not.** Over all **56** firing events in the campaign, **13** have
exactly one step above 2.0 — including **all seven** firings of @131900 m=20 r3, which is the
determinism cell, fires 7 of 7, and crosses at step 9 every single time, with the same shape (up
×7.9–×10.8, down ×9.4–×12.6). A one-step excursion is the **normal** shape of a catapult near onset,
not a signature of noise, and the rise-count definition already recorded it as saturation.

**So peak isolation is useless as a catapult discriminator at these multipliers** — the second thing
this evening that looked like a discriminator and was not, after margin compared across unequal n.
The only one that has survived contact is *coherence at the boundary* (rise count at m near onset,
where the excursion still takes several steps), and it stops working exactly where its own
definition says it does.

### Final result at 18/18

| r | n | outcome | spread | margin | rate | peaks |
|---|---|---|---|---|---|---|
| 0 | 7 | **discordant** | **25.05** | 1.114 | 4/7 | 0.979 … 24.509 |
| 1 | 7 | **discordant** | **18.59** | 1.253 | 3/7 | 1.056 … 19.631 |
| 2 | 7 | concordant | **12.45** | 1.552 | 7/7 | 3.103 … 38.646 |

**Zero window-sensitive branches** across all 21 records — no branch fired only outside the 50-step
metric, so the concern raised by r2's step-46 crossing never materialised.

**The magnitude spreads are the result nobody predicted.** At fixed initial condition the peak varies
by **25.0×, 18.6× and 12.5×** here, against 1.10–2.07 at @131900 m=20. So this cell is not merely
non-deterministic in outcome — it is non-deterministic in magnitude by more than an order of
magnitude, at the same initial weights and the same data. The r2 cell is "concordant" only in the
weak sense that all seven draws happened to land above 2.0; its lowest is 3.103 at margin 1.552, so
one lower draw flips it too.

**Per-initial-condition rates (post-hoc, exploratory, as labelled before the run):** 4/7, 3/7, 7/7.
The two refuted cells are indistinguishable from coin flips, which answers the question the extra
draws were continued for: "not fixed" here means *near-even*, not *strongly biased with occasional
defection*.

### What the remaining repeats are, and are not

The pre-registered binary question was answered after one repeat. The run continues to its
pre-registered draw count, and the additional draws give **per-initial-condition firing rates** —
a strictly more informative object than the concordance test. That is reported as **post-hoc and
exploratory**: no new draws, no new metric and no choice made after the fact about what to measure,
but a hypothesis-generating statistic and not a test. The pre-registered result is the refutation
above, and the two are kept visibly apart.

## 5 · What Phase 0e cannot settle

The *defining* catapult claims are that **curvature drops** and the endpoint is **flatter**. Both
need the Hessian at the branch endpoint, and `lr_branches.py` saves no endpoint weights. The traces
are the catapult's **signature, not its mechanism**. A sharpness pass is the natural Phase 0f.

**Phase 0f must test the mechanism, not the payoff — and that is a design constraint, not a
caveat.** Lane 2 of the round-2 review (`dinh2017sharpminima`, `kaur2023maxhessian`,
`andriushchenko2023modernsharpness`) finds the flatness→generalisation step was never sound, and
that sharpness correlates with the **learning rate** rather than with generalisation. Every branch
here varies exactly the learning rate, so a post-hoc "the high-m endpoints are flatter" reading
would be measuring the multiplier and nothing else. Phase 0f should therefore ask *does curvature
drop* (the mechanism) and must not be scored on *is the endpoint better* — that question already has
an answer on our own data, and it is no: held-out loss rises monotonically with the multiplier.
While it is being built, log **‖Δθ‖ per step**: it is nearly free and it is what would settle
whether AdamW can reach a divergent phase at all (§4).

Two further limits worth stating. `zhu2024catapultssgd`'s "catapults improve generalization" is
**not** licence to train SCMD in the catapult phase: Phase 0c measured held-out loss rising
monotonically with the multiplier (0.239 at m=0.3 → 0.533 at m=30), and the two claims live at
different horizons. And every threshold in §1 is stated for squared loss and plain GD at
initialisation; SCMD is masked-diffusion cross-entropy under AdamW from mid-training checkpoints, so
what transfers is the ordered structure, not the constants.

## 6 · Six words that each selected the wrong quantity — and the rule that says when to re-read

Six figures in this campaign were corrected, none because a measurement was wrong. In every case a
word in the prose was **true of the quantity the writer had computed and silently false of a second
quantity the same records also carry**, and in every case the records could have settled it
immediately.

| word | quantity written | quantity also available | out by |
|---|---|---|---|
| "peak" | max within the 50-step window | max over the whole trace | 1.42× at m=6 |
| "peak/loss₁" | a ratio paired *within* a replica | a ratio compared *across* replicas | 1.89× |
| "fires" | first crossing of the threshold | step of the maximum | 26 vs 42 |
| "the same trajectories" | bit-identical at step 1 | identical throughout | 1e-4 → 1.5e-1 |
| "matched η" | matched by construction | matched after rounding | 0.343% |
| "replicas" | distinct initial conditions | records on disk | 4 vs 7 |
| "median" | upper median, `vals[len//2]` | true median | 0.16–4.58% |
| "the bound" | the ladder mean, 1978 | the ceiling, 2107 | 28.8% vs 30.7% |

### The general form: an enrichment makes existing prose ambiguous, retroactively

Each word was **unambiguous when written** and was made ambiguous later, by a change to the
artifact rather than to the claim:

- "peak" acquired a second reading when `--trace` added per-step rows. **Not** when the horizons
  grew to 1500 and 2000 steps: this section first said so, and it is refuted by the 300-step
  records themselves, where the window is a sixth of the trace and the two readings already diverge
  at low multipliers — m=6 r1 reads 0.375 within the window and 0.531 at step 134, a factor of
  1.42, and m=10 r1 reads 0.508 against 0.638 at step 134. They converge only from m≈14 upward,
  where the excursion is large enough to dominate the walk. At low m the unwindowed maximum is the
  noisiest step of a long flat run, which is a different quantity and not a bigger one.
- "peak/loss₁" acquired one when the grid gained replicas whose loss₁ differed; with one replica
  the normalisation is a constant and the distinction is empty.
- "fires" acquired one at **the same moment and from the same change** — before `--trace` there
  were only interval means, and neither a per-step peak nor a firing step existed to be ambiguous
  about.
- "the same trajectories" acquired one when traces could be compared step by step rather than by
  summary statistic.
- "matched η" acquired one when the multipliers were **rounded to one decimal** — the grid gained a
  precision distinct from its definition.
- "replicas" acquired one when a second output directory held the same cells.

**So the rule is about timing, not vocabulary.** Prose does not decay on its own, and re-reading it
continuously is not affordable. It becomes ambiguous at identifiable moments: *when a record gains
a field, a horizon, a precision, or a second location, the prose written before that enrichment
must be re-read — not for correctness, which is unchanged, but for words that now select between
quantities which did not both exist.* Those four events are cheap to notice; they are schema
changes, CLI flags and new directories, all of which appear in a diff.

**The seventh and eighth instances are inside the instrument written to prevent the first six**,
which is the rule's sharpest test of itself. `update_norm`'s `median` was `vals[len(vals)//2]` — the
*upper* median on a 50-step window, running 0.16% to 4.58% high — and §4c's "the bound" quoted the
ladder *mean* where a bound is a ceiling. Both were caught by the review session re-deriving §4c,
neither by reading. **And the unit test could not have caught the median**: it asserted `0.006` on a
ten-element window, which is the upper median, so it pinned the implementation's choice of quantity
rather than testing it. A test written against the implementation inherits the implementation's
ambiguity. The even-length case is now its own test, and the enrichment event was `--trace` adding
the update-norm column — the same event, a third time.

**The rule made a prediction and it has two confirmations.** If stale claims cluster behind
enrichment events rather than scattering, each event should leave *several*. `--trace` left two —
"peak" and "fires". The **second output directory** also left two, found independently in two
documents on the same afternoon: "replicas" here, and "branches" in the review session's deck,
neither noticed when the directory appeared. This section's own "68 traced branches" was a third
occurrence of the same noun and is corrected above. Two events, two stale claims each, is a small
sample going the way the rule says.

**And the trigger fires once per artifact change, not once per word.** `--trace` made *two* words
ambiguous simultaneously — "peak" and "fires" — and they were corrected six weeks apart, because
each was noticed only when someone recomputed the particular figure it carried. A reader who
checked the word they were already thinking about would have fixed one and left the other. So the
unit of re-reading is the enrichment, and the question it asks is "which claims were written before
this change", not "is this word still right".

### Why reading cannot catch it, and re-derivation can

Every one of the six was caught by recomputing from the records, never by reading the sentence —
and that is structural rather than a comment on anyone's attention. The prose is **self-consistent**
in each case: it correctly describes a real quantity, and nothing inside it points at the other one.
The second quantity exists only in the artifact, so only a computation over the artifact can
surface it. Three of the six were found by an independent session re-deriving a published figure,
which is the strongest available argument for that structure.

**The control condition is stronger evidence than any of the eight.** Phase 0h's headline p-value
had to be derived twice, independently, in two sessions within an hour — and both landed on
9.51e-6 with no discussion. `C(31,7)` has no second reading. Every failure in the table above
happened where a *word* had to choose which of several quantities was meant; not one happened where
an arithmetic identity had to be evaluated, and the two sessions agreed instantly wherever the
artifact could not be ambiguous. The eight instances show that the failure exists; the control
shows where it does not, which is what makes the rule a claim about naming rather than a claim
about carelessness.

**And what the second session supplies is a vantage, not a better reading.** The clearest case was
not a figure at all: one session reported "rep4 landed" from `ls -d …rep*/`, which counts four
directories, while the other had the source host in view and saw rep4's directory empty. Neither
read more carefully; they were standing in different places. That is the honest description of what
this arrangement buys, and it is why "have someone check it" is not a substitute — a second reader
of the same artifact from the same position inherits the same ambiguity.

### And a test derived from the code cannot catch it either

"Reading cannot catch this class" has a sibling that is worse, because it removes the mechanism one
would expect to be the safety net. `update_norm`'s upper-median defect had a unit test over exactly
the code path, and that test asserted `median == 0.006` on a ten-element window — which *is* the
upper median. It pinned the implementation's choice of quantity instead of testing it, and passed
for precisely the reason the code was wrong.

**A test written against the implementation inherits the implementation's ambiguity.** The test
author reads the code, sees which quantity it computes, and writes that number down; the assertion
is then a restatement of the behaviour rather than a constraint on it. Both of §6's in-code
instances were invisible to their own tests for this reason.

What does catch it is an **independent recomputation under a different convention** — someone
computing the same figure from the raw records without reading the code first. Every one of the
eight was caught that way, and three of the eight because a second session re-derived a published
figure with its own script. That is not a claim about diligence; it is the only method in the list
that does not route through the ambiguous artifact.

**A second practical form, from the same episode: if a reader exists for the artifact, do not count
the artifact by hand.** `ls -d …rep*/ | wc -l` answers "how many directories" and
`lr_trace_read.py` answers "how many records"; pointed at the same four paths they return **4** and
**12**, and only one of them was the question. The shell path is always available and always
faster, which is exactly why it gets used — and it returns a different quantity in a form that
looks like the same answer. This is a discipline rather than a mechanism, and therefore weak, but
it has a concrete trigger.

The practical form is narrow enough to be usable: for a statistic with more than one standard
convention — median, quantile, mean-vs-max, paired-vs-pooled — the test's expected value must be
computed **by hand or by a second implementation**, never read off the function it is testing. The
even-length median case in `test_lr_trace_read.py` is written that way and says so.

### The repair is an instrument, not a discipline

Qualifying the word works once and depends on whoever writes next remembering. Making the ambiguity
**inexpressible** works permanently: `lr_trace_read.fired_at` returns `{"crossed": …, "peaked": …}`,
so a caller cannot write "fires at" and mean whichever it happened to compute — it must name one.
`incidence` counts distinct initial conditions and prints repeat multiplicity beside them, so
pooling two directories cannot silently inflate a replica count. `has_update_norm` tests
`trace_cols` **by name** and then re-checks every row's length, so a record that gained a different
fifth column cannot be read as carrying an update norm and a record whose metadata outlived its rows
cannot return `clipped` as one.

That is the same move as `xfail(strict=True)`: the failure becomes loud at the moment it occurs
rather than surviving as a paragraph a later reader has to be warned about.
