# P17 round two: the accumulated literature, read against the accumulated results

**2026-09-18, node1. Scored the same day** — §4's counter-prediction and §6's scorecard were
written before Phase 0e reported and are now filled in; the counter-prediction is **refuted**, and
the original text is kept above the result rather than edited away.

Three literature passes exist — `doc/p16-literature.md` (Tier K, 19 entries,
2026-09-16), `doc/p17-langevin-eos-literature.md` (Tier L, 7, 2026-09-17) and `doc/p17-catapult.md`
(Tier M, 3, 2026-09-18) — each written *for* a measurement phase, and none of them written *against*
the whole measured record. This document does both halves: §1 scores every load-bearing claim in
those three tiers against what the campaign has actually measured, and §3 reports a second search
over the five surfaces they left open (Tier N, 16 entries).

**Nothing here is adopted.** No `config/gates.toml` threshold moved, no config value changed, no
`[m]` figure was edited. `git diff config/gates.toml` over this commit is empty by construction.

**Every figure quoted below was re-derived from the raw records, not copied from prose** — the
Phase 0b/0c grid through `tools/measure/lr_branches_read.py` on
`/data/scmd/data/lr_branches/s37-v2-control@131900`, the SLQ record from
`/data/scmd/data/grad_diag_p0b/s37-v2-control/step_131900.p0b.json`, and the S37 deltas from
`reports/S37-runs-runs.md`. §4 records the two places where re-derivation and the committed prose
disagree.

---

## 0 · The headline, stated once

> **The instability boundary is not the binding bound on SCMD's learning rate. The noise floor is.**

Three measurements say so and no document has put them on one page:

1. **S37's twelve-arm × three-seed screen** — the first sweep this project ran with a *completed*
   cosine, after GAP-RUNS-013 retired the earlier two — ranks every learning-rate arm worse than the
   shipped 3e-4, on every seed: `lr1e4` +0.010646, `lr6e4` +0.010479, `lr1e3` +0.020041 mean ΔNELBO,
   all three with sign agreement across s0/s3/s4.
2. **Phase 0c** puts the SDE-collapse breakdown at `10 < m* ≤ 30` — η between 1.67e-3 and 5.0e-3,
   i.e. **5.6×–16.7× above the shipped peak**, and 5× above the highest arm S37 measured as worse.
3. **`references/OPEN.md` R-5** still records the library's contrary view that the peak is *"2–10×
   low"*: `li2025steplaw`'s fit gives 1.4e-3–5.8e-3 for the pilot, and `wen2025optimizers` names
   *"AdamW w/ lr 6e-4"* — SCMD's own §8.2 spec — as its under-tuned baseline. That predicted range
   lands almost exactly on the regime where the SDE description *fails*, and its lower edge was
   measured worse on three seeds. **R-5's first row is contested by measurement and the file does
   not say so.**

There is real headroom to instability and none of it is headroom to benefit. What the branch grid
instead shows is a floor: at m=1 — the checkpoint's own η — held-out loss is flat across the whole
sweep (0.251998 → 0.252625 → 0.252168 → 0.251988 over n = 100…3000) while m=0.1 and m=0.3 are still
falling and reach 0.239437 / 0.238742. At epoch 49 the run sits on its stationary-distribution floor
and the remaining held-out gain is reachable only by lowering η. That is `mandt2017sgdbayes`'s noise
ball, measured on this trajectory rather than cited at it.

---

## 1 · Tiers K, L and M, claim by claim

`CONFIRMED` · `REFUTED` · `UNTESTED` · `N/A` (scale or regime) · `VOID` (the instrument failed)

| claim | source | our record | verdict |
|---|---|---|---|
| Adam's preconditioned sharpness equilibrates at `38/η` (β1 = 0.9) | `cohen2022adaptive` | Phase 0's FD gate failed at 16.6% and the 20-iteration power iteration is unreliable in itself — S jumping 16.7 → 2.2 → 8.9 across adjacent checkpoints, several runs at the iteration cap, some negative. **Every rule reading S or λ is void**: `peak_lr` stayed at `base_peak`, `wsd_cooldown_beta2` was not admitted on S, SAM's S branch is dead | **VOID** as a trigger; untouched as a fact |
| Mini-batch SGD stabilises *Batch Sharpness*, not λmax, so λmax is suppressed | `andreyev2024eoss` | The pattern is exactly what Phase 0b's SLQ found: λmax/threshold 1.78–3.38× while `mass_above_adam_cutoff` reads 1.5267950441758668e-07 at η = 3e-4 against an `edge` of 0.7 | **CONFIRMED in pattern.** Its own Batch-Sharpness-vs-λmax test needs a per-minibatch curvature probe and is **UNTESTED** |
| Curvature is *forced* toward the threshold from arbitrary initialisation | `litman2026originofeos` | Nothing measures it here; it is cited to license reading a small SLQ mass as a real fact rather than estimator noise, and Phase 0's own gate failure is the reason that licence matters | **UNTESTED** (single-author, unrefereed; held for mechanism) |
| The NQM's `g(t)` saturates past a critical scale | `zhang2019nqm` | β_S sits at 0.807–1.042 over 11 valid segments with `g(t) ≈ t^0.9` across three decades of SDE-time. The regime `classical_beta = 0.30` was built to detect does not exist at any LR or any horizon in reach | **REFUTED in reach** — and §3's lane 5 says this null is the expected result, not a failure |
| Constant-η SGD circulates a stationary distribution; lower η is a *smaller floor*, not a slower walk to the same one | `mandt2017sgdbayes` | Measured directly: m=1 flat over 3000 steps at 0.2520 while m=0.1/0.3 reach 0.2387 | **CONFIRMED** |
| η/B is the control variable; schedules can be swapped for batch schedules | `jastrzebski2018three` | Every branch holds B = 64 and sweeps m, so the grid *is* an η/B sweep. Phase 0 measured `B_simple` 775–2326 against batch 64 and admitted `batch_x4_malladi` — **which has never run** | **CONFIRMED in framing, UNTESTED as a lever** |
| The SDE picture is only justified at tiny η and direct verification is infeasible | `li2021sdevalidity` | Phase 0c verified it directly on the real trajectory and located where it stops holding. The paper's "infeasible" is about simulating an SDE; the replica-spread design sidesteps that | **CONFIRMED, and the infeasibility routed around** |
| Catapult = loss grows, curvature drops, then re-converges; distinct from divergence | `lewkowycz2020catapult` | m=30 matches the first clause and not the second: zero non-finite steps, held-out 0.565220 → 0.545565 → 0.532755, `S/m` 1799.78 against a 2950–3227 plateau. **The curvature half is unmeasured** — `lr_branches.py` saves no endpoint weights | **PLAUSIBLE on the signature, UNTESTED on the mechanism** |
| Catapults are a non-linear effect; a linear model has none | `zhu2023quadraticcatapult` | Consistent: the SDE collapse is a locally-linear description and it breaks precisely where the effect is claimed to live | **CONSISTENT, not a test** |
| The phases are ORDERED, with a divergent phase above `ηmax` | `zhu2023quadraticcatapult` | **Nothing diverged anywhere on Phase 0e's ladder, up to m = 360** — peak 72,055×, recovering to 7.12. Across 60× of multiplier above onset the third phase was never reached. Candidate mechanism: AdamW's per-coordinate normalisation bounds the update to ~η whatever the gradient does — untested, and the whole tier is derived for plain GD where the update is unbounded in the gradient | **NOT REACHED** (see §6) |
| SGD's loss spikes *are* catapults; smaller batches give more | `zhu2024catapultssgd` | Phase 0e's ladder found them and **located the onset at 20 < m ≤ 28** (`c5212b7`). The discriminator is coherence, not peak height: m ≤ 14 shows one rising step, m = 28/30 shows three at step 6–9 and 57–135× | **CONFIRMED** on the first clause; the batch-size clause is untested (B is fixed at 64 throughout) |
| Catapults find flatter minima / improve generalization | `lewkowycz2020catapult`, `zhu2024catapultssgd`, `phunyaphibarn2024largecatapults` | Held-out loss rises monotonically in m at every fixed n: 0.238742 (m=0.3) → 0.252168 (m=1) → 0.301113 (m=3) → 0.371751 (m=10) → 0.532755 (m=30) at n = 1000 | **REFUTED here as a payoff** — and §3's lane 2 says the flatness→generalisation step was never sound |
| Catapults live in a low-dimensional top-eigenvector subspace | `zhu2024catapultssgd` | Explains why SLQ's mass-weighted statistic reads ~1e-7 while isolated eigenvalues sit far above the cutoff — a coherent account, measured on neither side here | **CONSISTENT, UNTESTED** |
| Warmup length should be `2/(1−β2)` | `ma2021warmup` | Measured at S37, not at P4: both consistent corners beat the shipped `warmup 2000 / β2 0.95` pair on all three seeds, and `w2000b999` wins at −0.027016. The 50× inconsistency the project shipped since S9 is **resolved by measurement** | **CONFIRMED** |
| Decay-to-zero beats a 10× floor, margin growing as batch falls | `bergsma2025d2z` | Untested directly, but corroborated sideways: Phase 0c's noise-floor measurement says the remaining gain at epoch 49 is *only* available from lowering η | **UNTESTED; corroborated indirectly** |
| Raising β2 during cooldown helps | `dremov2025cooldown` | `cooldown_beta2` is landed inert at 0.0 and its admission trigger is one of the VOID curvature rules. Never run | **UNTESTED, and currently unadmittable** |
| Pad reweighting will move the gradient direction | `doc/p16-literature.md` §5, D1 | Phase 0 measured `1 − cos ≤ 4.4e-4` even at w = 0.01 — cosines essentially 1, no conflict — and the pad grid was **predicted null before it ran** | **REFUTED (predicted null)**; `byrd2019importance`'s prior was right |
| CART's `t_weight` down-weights the bloated tail usefully | `ye2025dream` + the maintainer's reading | Phase 0: **every p lowers content alignment**, gain −0.052 to −0.065 | **REFUTED on the measured channel** |
| Muon learns tail classes better | `wang2025muontail` | Not admitted: pointer share 0.525 → 0.288, ratio 0.55 against a 0.5 trigger — a narrow miss | **NOT ADMITTED**, untested |
| Gradient clipping bounds the excursion | (`clip_norm = 1.0`, project default) | **False as stated.** The m=30 trace clipped from step 3 onward and the loss still rose 127×. Clipping bounds the *step*, not the loss | **REFUTED** |

Two rows deserve their own sentence. **`cohen2022adaptive` being VOID as a trigger is the single
most consequential fact in the table**: three of P17's levers — the WSD cooldown-β2 arm, SAM's
sharpness branch, and any raise of `peak_lr` — were all designed to be admitted by a curvature
reading that the instrument cannot currently produce. And **the pad hypothesis, which is what P17
was launched to test, returned null on the only channel AdamW leaves open to it** before any arm
ran.

---

## 2 · Instruments, and one lesson stated three times

`doc/p17-catapult.md` §2 records that Phase 0b and 0c could not have detected a catapult if every
branch had one: `lr_branches.py` computed the per-step loss and stored only
`train_loss_mean_since_last`, a mean over 100–1000 steps, while `StepOutcome` already carried
`loss`, `grad_norm_preclip` and `clipped` on every step. That is now the *third* time this project
has paid for the same error shape:

| where | the statistic | what it averaged away |
|---|---|---|
| `[S16]` pre-flight | `ptr_frac_pred` read off one step row | a rare class at ~0.6%: 0.51× from one row against 0.774 from the bucketed series |
| Phase 0b/0c | `train_loss_mean_since_last` | a six-step, 127× transient |
| Phase 0 sanity gate | the tail-mass band, set from `pad_share.py`'s held-out `t` midpoints | a quantity that rises with `t` — 0.65% at t=.125 to 3.1% at t=.875 |
| this review, §4 | held-out loss per branch, read along `n` | the difference between a transient and a displacement — refuted by run B's per-step traces |
| the rise-count ladder | peak loss, with the 50-step window in the code and not in the definition | at m ≤ 14, the difference between an excursion and the noisiest step of a 300-step walk |

A fourth instance arrived while this document was being written, and it was **this review's own**:
§4 read held-out loss along `n` — an endpoint summary per branch — and inferred a transient from
it. Phase 0e's per-step traces refuted it. The repair in every case is the same shape, and Phase 0e
supplies the cleanest version of it: **rise count**, the number of consecutive increasing steps
before the peak, which separates a catapult (a coherent climb) from noise (a single spike) where
peak height cannot. It carries its own stated limit — it saturates above onset, because past there
the whole excursion fits in one step.

`huang2026instabilitymonitors` (Tier N) states the general form: *"Loss, gradient norms, and weight
norms are the most delayed indicators."* The rule this suggests, which no test currently enforces:
**a summary statistic must be justified against the timescale of the thing it is summarising**, and
where a series already exists in memory, discarding it to store a mean is a decision that should be
recorded rather than defaulted.

---

## 3 · Round two: five lanes

Tier N, 16 entries, all with archived PDFs and quotes checked by `test_refs_quotes.py`. Two of the
sixteen are closures rather than discoveries: `roulet2024steppingedge` and `yu2020pcgrad` were
already load-bearing in `doc/p16-literature.md` §3 and were cited there by arXiv id alone, with no
bib key, no note and no archived PDF.

### Lane 1 — catapults from a mid-training checkpoint

**The negative result first, because it is the finding.** Every threshold in Tier M is derived for
squared loss under plain gradient descent **at initialisation**. SCMD branches from epoch-10 and
epoch-49 AdamW checkpoints. **No study was found that measures the catapult phenomenon from a
mid-training checkpoint of a language model.** Searched: catapult × mid-training, catapult ×
pretrained checkpoint, loss-spike × continued pretraining, re-warmup × instability. The nearest
neighbours are continual-pretraining re-warmup work, which is about adaptation to a new corpus and
measures no curvature, and LLM loss-spike reports, which are about faults rather than a deliberately
raised step size. Recorded here in `references/SOLUTIONS.md`'s *"nothing does, and here is why"*
form: **Phase 0e run D is not a confirmation of something published — it is the measurement.**

What the lane did find:

- `jastrzebski2020breakeven` is the mechanism that makes run D's prediction non-trivial. SGD's early
  hyperparameters set the curvature and gradient-covariance conditioning the rest of the trajectory
  inherits, so two checkpoints of one run are not two draws of one experiment. It reaches the `2/η`
  threshold independently of, and two years before, `cohen2021eos`.
- `phunyaphibarn2024largecatapults` closes Tier M's momentum gap: momentum makes catapults *larger*,
  by "prolonging" self-stabilization. SCMD runs AdamW at β1 = 0.9, and `cohen2022adaptive`'s `38/η`
  is stated *for* that β1 precisely because momentum moves the constant.
- `li2024lossspike` gives a mechanism for the *shape* — a lower-loss-as-sharper region, exponential
  rise, stabilisation on finding a flat region — which is `lewkowycz2020catapult`'s clause structure
  reached from the spike side, with the descent attributed to low-frequency components.
- `huang2026instabilitymonitors` is §2's lesson as a general result.

### Lane 2 — the payoff was never sound

`doc/p17-catapult.md` §4 flagged that the defining catapult claims are a curvature drop and a
flatter endpoint, and that Phase 0f would be needed to test them. **This lane says Phase 0f should
be built to test the mechanism and not the payoff**, because three independent lines say flatness
does not deliver generalisation:

- `dinh2017sharpminima` — Euclidean flatness is not invariant under function-preserving
  reparametrisation, so a `λmax` is a fact about coordinates as much as about the surface. This is a
  caveat to write down *before* Phase 0f produces a number someone wants to compare.
- `kaur2023maxhessian` — scaling batch and learning rate together changes `λmax` without changing
  generalisation. Second author is `cohen2021eos`/`cohen2022adaptive`'s author: this is the
  edge-of-stability line's own qualification of its flatness reading.
- `andriushchenko2023modernsharpness` — tests the *reparametrisation-invariant* repair
  (`kwon2021asam`, already Tier K) at scale including transformers, and finds sharpness correlating
  with the learning rate rather than with generalisation, with sharper minima sometimes generalising
  better out of distribution.

The last of those is the confound that matters most here: every P17 branch varies precisely the
learning rate. A post-hoc "the high-m endpoints are flatter" reading would be measuring the
multiplier. And SCMD's own data already has the sign — held-out loss rising monotonically with m.

### Lane 3 — schedule laws, and a third route to WSD

Tier K left cosine-vs-WSD *"unsettled at 100 epochs"*. The 2024–2025 literature answers a nearby
question much more cheaply: predict the loss curve for an unseen schedule from a handful of fitted
runs, then minimise over schedules.

- `luo2025multipower` — a multi-power law combining a term in the *sum* of learning rates with a
  separate term for the reduction induced by *decay*. Minimising predicted final loss discovers a
  schedule that "bears some resemblance to" WSD and beats cosine.
- `tissue2024annealing` — the same split in closed form (`S1` the area under the LR curve, `S2` the
  annealing area), fitted from one or two curves.
- `lewkowycz2021decay` — from `lewkowycz2020catapult`'s own author: decay after the weight norm
  bounces, and where it does not bounce, a complex schedule matches a constant rate with a decay at
  the end.

**Why this matters for SCMD specifically.** The decay term these laws isolate is the same quantity
Phase 0c measured directly on this trajectory: at m=1, extra steps buy nothing (0.2520 flat over
3000) while lowering η buys 0.013426 nats. So `bergsma2025d2z`'s ranking, `hagele2024cooldown`'s
cooldown arms, `luo2025multipower`'s discovered schedule and SCMD's own branch grid now point the
same way from four directions.

**Two traps that survive, and neither is resolved here.** `hagele2024cooldown`'s own note already
warns that a constant+cooldown run wants roughly *half* the peak LR of the cosine it replaces —
swapping the schedule while keeping 3e-4 would run ~2× hot. And `chen2026augmentation`, the
library's only repeated-data decay evidence (150M, 100 epochs, WSD), measures decay gains ≤0.017
*except* where objectives interfere. Every entry in this lane is single-pass.

### Lane 4 — η/B, and a lever that was admitted and never pulled

`jastrzebski2018three` makes η/B the control variable. Phase 0 measured `B_simple` at 775–2326
examples against a batch of 64 and **admitted `batch_x4_malladi`**, which has not run.

- `merrill2025cbsrevisited` is the direct challenge to the estimator that admission rests on: strong
  assumptions are required to justify gradient noise as a proxy for critical batch size, and it is
  unclear whether the approach should be trusted. It also measures CBS *rising through training* —
  near zero at initialisation — which means a `B_simple` taken at one checkpoint prices one
  checkpoint. Phase 0 took it at two, and they differ.
- `shallue2019dataparallelism` is the 35-workload study behind `zhang2019nqm`'s model, naming the
  three regions (perfect scaling → diminishing returns → no benefit) and the finding that
  batch-size disagreements in the literature are mostly metaparameter tuning. Read with
  `zhang2024criticalbatch`'s arithmetic — SCMD's batch 64 is ~9× below the fitted critical batch for
  a 47M model — SCMD is deep in the perfect-scaling region.

**The collision to record**: `malladi2022adamsde`'s κ = 4 rule sends β2 from 0.95 to **0.80**, and
S37 measured β2 = **0.999** as the single best knob on three seeds. A `batch_x4` arm that applies the
κ rule runs the β2 axis backwards from the only thing this project has measured about it. Nothing
here says which wins; the arm must carry the choice explicitly.

### Lane 5 — β_S ≈ 0.9 is a known phenomenon, and the null is the expected result

This lane was the lowest-priority one and returned the strongest match in the round.

`kunin2023limitingdynamics` measures **SCMD's `gammaD`, under another name, with the same
estimator, from the same kind of checkpoint.** Its anomalous diffusion exponent is `c` in
`‖Δk‖² ∝ k^c`, read as the least-squares slope on a log-log plot of global displacement against
step count; `lr_branches_read.py`'s `gammaD` is the log-log slope of `D` against `n`, with the same
convention that ordinary Brownian diffusion is 1. It reports **c = 1.075, 1.370, 1.401, 1.616** for
standard pre-trained ImageNet CNNs whose training is *resumed* for ten further epochs. SCMD's
`gammaD` at the shipped peak LR on `s37-v2-control@131900` is **1.0915 / 1.1917 / 1.3676** across
the three segments.

Its headline is that long after performance has converged, networks keep moving through parameter
space by anomalous diffusion with a nontrivial exponent. **Phase 0c's "no classical regime anywhere
in reach" is therefore the published result, not a measurement failure** — and `classical_beta =
0.30` was looking for a regime this literature says does not arrive.

`chen2021anomalousdiffusion` adds the exponent's trajectory (superdiffusion early, attenuating to
subdiffusion at long times) and an insensitivity-to-learning-rate claim that is the literature's
version of Phase 0c's `S = m·g(t)` collapse. It also supplies a **competing, non-catapult mechanism
for the m=30 breakdown**: intermittent big jumps from the interaction of SGD with fractal-like
regions of the landscape. Phase 0e's traces distinguish them — a jump with no systematic
rise-and-recover is this mechanism; a rise that recovers is `lewkowycz2020catapult`'s.

---

## 4 · Two things the re-derivation found

Both are small, neither changes a conclusion, and both are recorded rather than quietly corrected.

**(1) The published β_S range is narrower than the data.** `doc/p17-langevin-eos-literature.md` §5
and amendment 6 both state *"β_S sits at 0.85–1.04 ... for every valid multiplier"*. Re-derived, the
11 segments at m ≤ 10 span **0.806619 to 1.041812**; the omitted point is m=1's 1000→3000 segment at
0.8066, which is the **longest-horizon segment on the grid** and therefore the one a saturation
argument would care about most. The conclusion is untouched — 0.807 is nowhere near
`classical_beta = 0.30` — but the stated bound should be 0.81–1.04.

**(2) Within the only multiplier with three segments, β_S falls monotonically with t.** At m=1:
0.9856 → 0.8554 → 0.8066 across 100→300, 300→1000 and 1000→3000. `gammaD` at the same multiplier
*rises* monotonically over the same segments (1.0915 → 1.1917 → 1.3676). "No trend in t" is
therefore stronger than the data supports for m=1 specifically, though it holds across multipliers —
and amendment 6's own lesson applies here in the other direction: three points is exactly the
sample size on which the pooled fit `β_S = 1.1405 − 0.0917·log10(t)` was already caught **fitting
scatter as a trend**. Recorded as a thing to check when Phase 0d adds cells, not as a finding.

**And one observation that bears directly on Phase 0e's central prediction.** Reading held-out loss
along `n` at each multiplier gives five distinct shapes:

| m | n = 100 | 300 | 1000 | 3000 | shape |
|---|---|---|---|---|---|
| 0.1 | 0.247340 | 0.244025 | 0.239437 | — | falling |
| 0.3 | 0.245913 | 0.242745 | 0.238742 | — | falling |
| 1 | 0.251998 | 0.252625 | 0.252168 | 0.251988 | **flat — the noise floor** |
| 3 | 0.294903 | 0.301226 | 0.301113 | — | rose, then flat |
| 10 | 0.421183 | 0.401725 | 0.371751 | — | **jumped, then falling** |
| 30 | 0.565220 | 0.545565 | 0.532755 | — | **jumped higher, then falling** |

`doc/p17-catapult.md` §0 reads the jump-then-fall at m=30 as the aftermath of a catapult. **The same
shape is present at m=10, at smaller amplitude — and the SDE collapse still HOLDS at m=10** (`S/m`
agreeing to ≤1.125× at matched t). If that reading is right, then catapult onset lies below the
collapse breakdown, and **Phase 0e's prediction (2) — that onset and collapse-breakdown are the same
threshold, "which is the whole hypothesis" — is already in trouble**, along with its third
refutation condition.

The caveat is real and the claim is deliberately weak: a held-out loss falling along `n` is not a
per-step trace, and m=10's fall is equally consistent with ordinary descent resuming from a worse
starting point. **Phase 0e run B traces m ∈ {10, 30} at exactly these horizons and settles it.** It
is written down here, before those traces exist, so that whichever way it lands it was predicted
rather than explained.

> ### It landed, and the counter-prediction is REFUTED (`c5212b7`, 2026-09-18)
>
> Run B traced exactly those two multipliers at exactly those horizons. **m=10 does not catapult**,
> and the paragraph above is wrong on its central claim. The discriminator is **coherence, not peak
> height** — a catapult is a monotone climb followed by a collapse, noise is a single spike:
>
> | m | trace | peak | rise steps | reading |
> |---|---|---|---|---|
> | 10 | 0.199 0.176 0.206 0.189 0.305 0.146 0.166 0.281 0.182 … | 0.523 at step 26 | **1** | ordinary minibatch variance in a 0.15–0.35 band |
> | 30 | 0.199 0.245 0.442 0.867 1.093 25.09 0.547 … | 25.1 at step 6 | **5**, each roughly doubling | catapult |
>
> Across the ladder the rise count separates m ≤ 14 (1 rising step, peak late, 3–5×) from m = 28/30
> (3 rising steps, at step 6–9, 57–135×). So m=10's elevated held-out loss is **a 10× larger step
> having moved further into a worse region** — which is what the drift/diffusion picture already
> said — and not a catapult aftermath. **Onset is 20 < onset ≤ 28, above the collapse breakdown's
> lower bound, and amendment 7's prediction (2) survives.**
>
> What the exchange cost and bought: the held-out-shape reading was the right *question* asked of
> the wrong *statistic*, which is this campaign's recurring error shape (§2) arriving one more time
> — a per-`n` endpoint summary cannot separate a transient from a displacement, for the same reason
> `train_loss_mean_since_last` could not. The prediction was worth making because it was cheap,
> falsifiable and pre-registered against a run already scheduled; it is recorded here rather than
> edited out because a refuted prediction is evidence and a deleted one is not.
>
> **One stated limit on the new discriminator.** Rise count **saturates above onset**: at m ≥ 40 the
> excursion completes inside a single step, so rise falls back to 1 while peak/loss₀ reaches
> 194×–33,000×. It discriminates *at* the boundary, which is where it is needed, and nowhere above
> it. Anyone scoring §6 with it should not read a rise count of 1 at high m as "no catapult".

---

## 5 · Flagged, not fixed

This review changed no config, no threshold and no `[m]` figure. What it found that someone should
decide about:

- **`references/OPEN.md` R-5 row 1 is contested by measurement.** The "peak LR is 2–10× low" reading
  now has three seeds against it on a completed cosine. Row 2 (cosine → 3e-5 is the dominated rung)
  is the opposite — *corroborated* from a second direction by Phase 0c's noise floor.
- **`references/train/notes/hyperparameters.md` — the register — is stale.** Its peak-LR row still
  cites only S16's smoke, which ran under the truncated cosine (GAP-RUNS-013); its β2 row still reads
  "nothing measured" when S37 measured it and promoted 0.999. Neither row carries Phase 0c's measured
  headroom. A refresh belongs in its own commit.
- **§8.2 specifies pilot peak 6e-4 and every config has always shipped 3e-4** (disclosed at
  `configs/pilot40m.toml:74-109`, WR-60). 6e-4 is now measured worse on three seeds, so the
  whitepaper's spec is the *dominated* value — a stronger statement than "the config disagrees".
- **β2 = 0.999 is taken in `pilot40m-tuned.toml` and `pilot40m-v3-tuned.toml` only.** `base.toml`,
  `micro.toml` and `pilot40m-screen.toml` still ship 0.95; `pilot40m-p17-screen.toml` does so
  deliberately, to match the trajectory its reference checkpoints came from. The other three are not
  deliberate as far as any record says.
- **`spread_ratio = 0.1` is a fallback with no measurement behind it.** Amendment 6 says so. Phase 0c
  withdrew its premise and the arms were kept on the maintainer's call; the record is correct and
  this is a reminder, not a finding.
- **Eight arXiv ids remain cited-but-unsourced in `doc/p16-literature.md`** after this round closed
  the two load-bearing ones: `2504.12216`, `2508.00819`, `2601.22527`, `2603.06123`, `2608.26374`,
  `2308.15419`, `2305.14342`, `2405.15682`. None currently carries a rule.
- **`MIN_KEYS` lagged twice in three tiers.** Tier K's 19 went unbumped until Tier L caught it; Tier
  M's 3 went unbumped until this round. It is invisible to every other test, so a tier lands green
  without it. Now 398, and `CLAUDE.md`'s tier table — which had no K, L or M row — carries all four.

---

## 6 · The Phase 0d / 0e scorecard, written before the results and scored after

The table below was transcribed from amendment 7 **with the result column empty** before Phase 0e
reported, so its arrival scores a pre-written table rather than being interpreted after the fact.
It is now scored.

**The provenance gap is CLOSED, and closing it changed a row.** Phase 0e ran on hyperlolipop; its
artifacts were synced to node1 at `/data/scmd/data/lr_catapult/` (370 MB, **45 records**, both
checkpoints) and every row below is now re-derived from those files by this document rather than
taken from the session that ran them. Two of the three previously-*reported* rows survive
re-derivation. **Row 5 does not.**

**The divergence claim is now a checkable count: `diverged` is non-null in 0 of 45 records.**

**The ladder reproduces exactly — under a peak window that the summary does not state.** Searching
for the peak over the **first 50 steps** and taking the ratio to step 1, every figure reproduces to
the digit:

| m | 6 | 10 | 14 | 20 | **28** | 30 | 40 | 56 | 80 | 110 | 160 | 240 | 360 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| peak/loss₁ | 3.0 | 4.1 | 5.1 | 6.7 | **56.7** | 135.3 | 194.1 | 902.7 | 4010.7 | 8632.0 | 12967.1 | 33119.5 | 89574.7 |
| rise steps | 1.3 | 1.0 | 1.0 | 2.0 | **3.0** | 3.0 | 1.3 | 1.0 | 1.0 | 1.7 | 1.0 | 1.0 | 3.5 |
| peak at step | 40.3 | 41.0 | 32.0 | 16.0 | **9.0** | 6.5 | 15.3 | 13.3 | 11.3 | 20.7 | 8.0 | 6.5 | 6.5 |

(`s37-v2-control@131900`, mean over 2–3 replicas per multiplier. The 8.5× jump between m=20 and
m=28 is the onset.)

**The metric, stated in full so it stops being implicit** (confirmed by the session that built it,
2026-09-18): the headline number is **peak/loss₀ — the maximum loss over the first 50 steps, as a
ratio to step 1**. **Rise count is the coherence check, not the headline**: it separates a
transient from noise *at the boundary*, which is the one place peak height cannot, and it saturates
above onset. Window and saturation limit are both part of the definition, not caveats on it — the
window lived in the code and not in the definition, which is exactly why this document's first
(unwindowed) pass disagreed with the ladder it was checking.

**The window is load-bearing and belongs with the metric.** Searched over the full 300-step trace
instead, the low-m rows change materially — m=6 reads 3.9 with the peak at step 230, m=10 reads 4.6
at step 165 — because at m ≤ 14 the global maximum is *the noisiest step in a long random walk*,
not an excursion. That is the same failure rise count was introduced to avoid, one level up: a
later reader re-deriving this ladder over the whole trace gets different numbers and would
reasonably conclude it does not reproduce. **State the window alongside the saturation limit, or
the metric silently changes definition.**

| # | prediction (amendment 7) | result | provenance |
|---|---|---|---|
| 1 | At some m between 10 and 30 the trace acquires a rise-then-fall, absent at m ≤ 10 | **HOLDS.** m ≤ 14 shows 1 rising step (noise); m = 28/30 shows 3, at step 6–9, 57–135× | committed (`c5212b7`) |
| 2 | That same m is where `S/m` departs the plateau — onset and collapse-breakdown are one threshold | **SURVIVES.** Onset 20 < onset ≤ 28, against a collapse breakdown at 10 < m\* ≤ 30. **Not yet a confirmation** — the two brackets overlap rather than coincide, and Phase 0d (m = 15, 20) is what narrows the collapse side to meet it | committed (onset); Phase 0d **running** |
| 3 | Above onset the settled loss is higher but still falling, until a second threshold where branches go non-finite | **HALF-REFUTED, and this is the interesting row.** The first clause holds; the second does not. **`diverged` is non-null in 0 of 45 records**, up to m=360 at 89,574× — `zhu2023quadraticcatapult`'s `ηmax` was never reached across a 60× span above onset | **re-derived on node1** |
| 4 | The gradient-norm trace spikes and recovers with the loss | **HOLDS** — already visible in the pre-campaign smoke (‖g‖ 0.37 → 216.11 → 2.32 across steps 1–7) | committed (`e9d7a9c`) |
| 5 | The onset multiplier differs between `@26380` and `@131900` | **NOT SUPPORTED**, and filed as a failed pre-registered prediction (amendment 9) rather than softened. The brackets are disjoint (10 < m ≤ 20 at `@26380`, 20 < m ≤ 28 at `@131900`) but that is what η₀'s own 1.766× ratio predicts, and in *absolute* η they overlap almost completely. **Phase 0e-b re-measures it** | **re-derived on node1 — it did not survive** |

| refutation condition | triggered? | provenance |
|---|---|---|
| A collapse breakdown with no loss rise anywhere in the trace | **No** | committed |
| A rise that never recovers (that is divergence, not a catapult) | **No — and emphatically so.** 0 of 45 records carry a non-null `diverged`, at every multiplier up to m=360 | **re-derived on node1** |
| Onset and collapse-breakdown at clearly different multipliers | **No.** §4's counter-prediction argued they would be and is refuted | committed (`c5212b7`) |

**Row 5 did not survive re-derivation, and this is what the provenance column was for.** The claim
as reported was that *at matched absolute η the epoch-10 checkpoint catapults harder* — which would
be `jastrzebski2020breakeven`'s claim (§3 lane 1) measured on SCMD's own surface, and the first
direct evidence that the mid-training-checkpoint gap lane 1 could find no literature for is a real
axis. Interleaving both checkpoints by absolute η, peak/loss₁ over the same 50-step window:

| η | 2.33e-3 | **2.94e-3** | 3.33e-3 | 4.67e-3 | 5.00e-3 | **5.89e-3** | 6.66e-3 | **8.24e-3** | 9.33e-3 | **1.18e-2** | 1.33e-2 | **1.65e-2** | 1.83e-2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ckpt | @131900 | **@26380** | @131900 | @131900 | @131900 | **@26380** | @131900 | **@26380** | @131900 | **@26380** | @131900 | **@26380** | @131900 |
| peak/loss₁ | 5.1 | **9.2** | 6.7 | 56.7 | 135.3 | **96.3** | 194.1 | **182.9** | 902.7 | **1116.3** | 4010.7 | **2810.7** | 8632.0 |

`@26380` is above its `@131900` neighbours at the *lowest* matched point (9.2 against 5.1 and 6.7)
and **below them at every higher one** — 96.3 inside 135.3/194.1, 182.9 inside 194.1/902.7, 2810.7
inside 902.7/8632.0. On this metric the ordering is not consistent and "catapults harder" is not
supported. And the surviving half is weaker than it reads: the *multiplier* brackets are disjoint
(10 < m ≤ 20 against 20 < m ≤ 28), but η₀ differs between the checkpoints by **1.766×**
(2.9426e-4 against 1.6662e-4), and converting `@26380`'s bracket into `@131900` multiplier units
gives (17.7, 35.3], which contains (20, 28] entirely. **A multiplier difference of exactly the size
the cosine schedule already implies is not evidence that curvature moved.**

Three caveats, because this is a correction and not a refutation. `@26380` carries **2 replicas per
multiplier over 5 multipliers**, against `@131900`'s 2–3 over 13 — the coarser grid is why its onset
bracket is 2× wide. Peak amplitude may not be the metric the original claim used; rise count and
onset-in-η are both defensible alternatives and this document does not know which was intended.
And nothing here argues *against* `jastrzebski2020breakeven` — it argues that **Phase 0e's grid does
not yet resolve the checkpoint axis**, which is a statement about the design, not about the
mechanism. Resolving it needs `@26380` measured at multipliers chosen to land on `@131900`'s
absolute η values.

**That run is now pre-registered as Phase 0e-b**
(`plan/queue/2026-09-18-hyperlolipop-p17-phase0eb.toml`, amendment 9): `@26380` at
m = 7.9 / 11.3 / 15.9 / 17 / 22.6 — `{14, 20, 28, 30, 40}` divided by 1.766 — so the two checkpoints
meet at the same **learning rate** rather than the same multiplier, at **three** replicas rather
than two. ~1.8 h, queued behind Phase 0d.

**Its null is pre-registered too, and that is the better outcome to have written down first.** If
the two ladders agree within scatter at matched η, then onset is a function of η alone across
epochs 10–49 and **the checkpoint axis is flat** — which is a real result precisely because lane 1
found nothing in the literature measuring the catapult from a mid-training checkpoint. A flat axis
answers that question as decisively as a moving one, and saying so before the run is what keeps it
a finding rather than a disappointment.

**The unpredicted finding is row 3's second clause, and it wants a mechanism.** Tier M's phase
structure is *ordered* — monotone convergence, catapult, divergence — and SCMD reaches the second
and, across 60× of multiplier above onset, never the third. The session that ran it proposes
AdamW's per-coordinate normalisation bounding the update to ~η whatever the gradient does. That is
plausible and it is also **exactly the kind of claim this review's lane 1 says has no literature**:
every `ηmax` in Tier M is derived for plain GD, where the update is unbounded in the gradient, and
`cohen2022adaptive` — the only adaptive bridge — reports that adaptive methods "keep advancing into
high-curvature regions, while adapting the preconditioner to compensate", which is the same
mechanism named for the stability threshold rather than for the divergence one. **If it holds, the
divergent phase may not exist for AdamW at all**, which is a stronger statement than "the constants
do not transfer" and belongs in `doc/p17-catapult.md` §1's reading of `zhu2023quadraticcatapult`
rather than in a scorecard footnote.

**The instrument for it now exists** (`cb681e1`): `lr_branches.py --trace` records
‖θ_t − θ_{t−1}‖ as a fifth trace column, beside the gradient norm already there, so the ratio is a
subtraction away. **Phase 0e-b is its first exercise, and the reading is pre-committed**: if the
update norm is flat across a catapult while the gradient norm moves two orders of magnitude, the
per-coordinate bound is the mechanism and the divergent phase is unreachable by construction; if it
tracks the gradient, it is not and something else explains 45 non-divergent records up to 360×.
**Read `trace_cols`, never a width** — Phase 0e's 45 records carry four columns and 0e-b's will
carry five, which is why the record names them.

**Phase 0f — endpoint sharpness — remains scoped and unstarted, and §3 lane 2 changes its design,
not only its framing.** Because every branch varies precisely the learning rate, and
`andriushchenko2023modernsharpness` measures sharpness correlating with the learning rate rather
than with generalisation, a post-hoc "the high-m endpoints are flatter" reading would be measuring
the multiplier. **Phase 0f should test whether curvature DROPS — the mechanism — and must not be
scored on whether the endpoint is better.** The payoff question already has an answer on this
project's own data and the answer is no.

**And one framing to keep the right way round, per the session that measured it.** Lane 5's
`kunin2023limitingdynamics` does not merely fail to contradict Phase 0c's null. It converts it:
"no classical regime anywhere in reach" stops being *our* negative result and becomes *their*
published positive one — networks continue to move by anomalous diffusion with a nontrivial
exponent long after performance has converged, at c = 1.075–1.616, against SCMD's `gammaD` of
1.0915 / 1.1917 / 1.3676 measured the same way from the same kind of resumed checkpoint.
`classical_beta = 0.30` was looking for a regime this literature says does not arrive.
