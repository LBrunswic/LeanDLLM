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

## 4 · What Phase 0e cannot settle

The *defining* catapult claims are that **curvature drops** and the endpoint is **flatter**. Both
need the Hessian at the branch endpoint, and `lr_branches.py` saves no endpoint weights. The traces
are the catapult's **signature, not its mechanism**. A sharpness pass — endpoint weights plus the
existing SLQ machinery — is the natural Phase 0f, and is deliberately not bolted onto the end of a
remote overnight run.

Two further limits worth stating. `zhu2024catapultssgd`'s "catapults improve generalization" is
**not** licence to train SCMD in the catapult phase: Phase 0c measured held-out loss rising
monotonically with the multiplier (0.239 at m=0.3 → 0.533 at m=30), and the two claims live at
different horizons. And every threshold in §1 is stated for squared loss and plain GD at
initialisation; SCMD is masked-diffusion cross-entropy under AdamW from mid-training checkpoints, so
what transfers is the ordered structure, not the constants.
