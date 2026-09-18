# The stochastic-to-classical LR phase transition: a literature review for P17 Phase 0c

**2026-09-17, node1.** Written on request, alongside Phase 0c's pre-registration (amendment 3,
`tests/fixtures/p17_prereg.json`) and its queue (`plan/queue/2026-09-17-node1-p17-phase0c.toml`).
Seven sources added to the library as Tier L (`references/INDEX.md`), with notes, verbatim quotes
and archived PDFs. **Nothing here is adopted and no number from it reaches `whitepaper.md` or
`config/gates.toml`** — Phase 0c's own measured `gammaD(m, n)` grid is the evidence; this document
is the vocabulary for reading it, matching how `doc/p16-literature.md` relates to Phase 0/0b.

## 0 · What Phase 0b/0c already measured, restated as the question this literature answers

| Fact | Source |
|---|---|
| At the shipped peak LR (m=1), the raw-distance-from-init exponent (`√D` vs `n`) is 0.525-0.598 across both checkpoints and both segments — statistically indistinguishable from the pure-diffusion value 1/2 | `lr_branches_read.py` on `s37-v2-control@{26380,131900}` |
| At m=0.1 the same exponent climbs to 0.613-0.667, monotonically | same |
| `drift² = D - S/2` (S is pairwise replica distance, pure diffusion by construction since the shared drift cancels between replicas) gives a signal fraction of ~0.45-0.54 at m=1 rising to ~0.69-0.70 at m=0.1, at n=1000, both checkpoints | same |
| `gammaD` is ALSO rising with `n` at fixed m=1 within one branch's own window (1.085 → 1.197, @131900) | same |
| Phase 0b's rule (`spread_from_branches`, `classical_beta = 0.3`) found no m in 0.1-3x "classical" at either checkpoint → `spread_ratio = 0.1` fallback | `tools/p17_rules.py` |
| SLQ `mass_above_adam_cutoff` at η = peak LR is ~5.6e-8 to 1.5e-7 — far below the `edge = 0.7` threshold, even though raw λmax/threshold sits at 1.8-3.4x | Phase 0b job C, `/data/scmd/data/grad_diag_p0b/` |
| **Phase 0c:** the collapse holds to m=10 (≤1.125× at matched t, m over 100×) and breaks at m=30 (t=3000 group 1.793×, → 1.094× with m=30 removed). **Boundary 10 < m\* ≤ 30**, i.e. 5.6–16.7× over the shipped peak | `lr_branches_read.reduce`, `p17_rules.sde_valid_v2_from_branches` |
| **Phase 0c:** m=30 broke the collapse with **zero non-finite steps** — the breakdown is off the instability axis entirely | `m30_r*.json`, `diverged: null` |
| **Phase 0c:** β_S = 0.81–1.04 out to t=10⁴ — **scoped 2026-09-18: this says nothing about a classical regime, and the earlier reading "no classical regime in reach" is withdrawn** | `beta_S`, all multipliers |
| **Why**: `S` is the pairwise *replica* spread and the shared drift **cancels between replicas by construction** — stated three rows above as the design's virtue for isolating diffusion. So β_S is **blind to drift**, and an ODE-like descent does not require the replica spread to stop growing. Every drift-*sensitive* statistic in the same records moves monotonically toward classical as η falls: `drift²/D` at n=1000 reads **0.458 → 0.538 → 0.635 → 0.696** for m = 3, 1, 0.3, 0.1, and `gammaD` over 100→300 reads **0.975 → 1.092 → 1.186 → 1.232**. Only the drift-blind statistic says nothing moves. `classical_beta = 0.30` may have been the wrong pre-registration rather than a null result. | recomputed 2026-09-18, @131900 |
| **And the window bottoms out at m=0.1.** Amendment 3 registered m = 0.03 and 0.01; amendment 4 cancelled them because the pooled fit put them at β_S 1.03–1.12; amendment 6 then found that exact fit *"was FITTING SCATTER AS A TREND … across three decades it is flat"*. **The premise was withdrawn and the arms were never reinstated**, so "nothing in reach" has been quoted over a range whose floor was set by a cancelled pre-registration. | amendments 3, 4, 6 |

The question these numbers raise, and the one every source below was chosen to speak to: **is
"m=1 already diffusive" a fact about the learning rate, a fact about how many steps have elapsed,
or both — and what is the theoretical object that would let a future rule target a REGIME rather
than a fixed multiplier?**

> **Correction, 2026-09-17 (same day, before any Phase-0c measurement).** The commit that first
> landed this document reported the Itô identity `α_S − β_S = 1` and the `S/m`-vs-`t` collapse as
> two confirmations. They are **one test rendered two ways**: writing `u = log m`, `v = log n`,
> `f = log S`, the identity is `f_u − f_v = 1`, whose general solution is `f = u + F(u+v)`, i.e.
> `S = m·g(m·n)` — exactly the collapse. The earlier write-up therefore counted one fact twice.
> The identity is also satisfied by a **saturating** `g`, so it establishes that SDE-time is the
> right parameterisation and says *nothing* about whether the descent is diffusive or relaxed.
> Locating the trajectory on that curve remains `β_S`'s job alone. Neither correction changes the
> conclusion below; both change what the evidence is allowed to be cited for.

## 1 · Langevin / SDE models of SGD — the "stochastic" half

- **Constant-LR SGD does not converge; it circulates a stationary distribution.**
  `mandt2017sgdbayes` §1-4: constant SGD "simulates a Markov chain with a stationary
  distribution", and the paper "quantif[ies] the approximation errors due to finite learning
  rates" for Langevin Dynamics directly. This is the textbook account of WHY a smaller constant
  multiplier ends a fixed-length branch at lower held-out loss — not a slower walk toward the same
  floor, a smaller floor (η-proportional noise-ball radius). It describes the DESTINATION of a
  branch that has settled; it is not itself a claim about the APPROACH, which is what `gammaD(m,
  n)` measures.
- **The diffusion picture is only formally justified at "tiny LR", and testing it directly is
  "computationally infeasible".** `li2021sdevalidity` states this as the paper's own motivation
  for building a separate simulator (SVAG) rather than checking real training runs directly. Phase
  0c's branch-replica design is exactly the alternative this paper says was infeasible for them:
  instead of simulating an SDE and comparing, it reads the discrete trajectory's own spread
  statistic (`S`, `gammaD`) against the diffusive/ballistic exponents directly, on SCMD's actual
  loss surface, at the actual shipped η — no SDE simulated, no LR assumed tiny.
- **The regime is set by η/B (LR over batch), not η alone.** `jastrzebski2018three` §1: "the ratio
  of learning rate to batch size is a key determinant of SGD dynamics", and "learning rate
  schedules can be replaced with batch size schedules". Every P17 branch holds batch fixed, so
  sweeping the multiplier `m` is sweeping exactly this ratio — which is the justification for
  reading a `spread`/`cycle` LR arm (Phase 1's arms, gated on Phase 0b/0c's `spread_ratio`) as the
  same KIND of intervention as a batch-size change, not a separate axis needing its own theory.

## 2 · Discretization stability / edge-of-stability — the "classical" half

- **Full-batch GD drives the top Hessian eigenvalue to 2/η and Adam's preconditioned sharpness to
  38/η at β1=0.9** — `cohen2021eos` and `cohen2022adaptive`, already in the library (Tier K,
  2026-09-16) and the numbers Phase 0b/0c's SLQ threshold computation reads against directly.
- **Mini-batch SGD does NOT stabilize the same quantity.** `andreyev2024eoss` is the load-bearing
  new citation here: it shows mini-batch SGD instead stabilizes *Batch Sharpness* (expected
  directional curvature along the stochastic gradient) at 2/η, with the full Hessian's λmax
  "generally smaller than Batch Sharpness" and correspondingly suppressed. This is a
  literature-level account of the exact pattern Phase 0b's SLQ found: λmax/threshold sits at
  1.8-3.4x (an outlier eigenvalue above the naive cutoff) while `mass_above_adam_cutoff` is
  ~1e-7 (negligible spectral WEIGHT there) — because full-batch EoS's own quantity is not what
  mini-batch training self-regulates, and the mass-weighted reading is closer to the quantity that
  actually matters.
- **The 2/η threshold is a forced attractor, not a coincidence to be fitted.** `litman2026originofeos`
  derives a step recurrence and a telescoping loss-change formula that force curvature toward 2/η
  from arbitrary initialization, rather than merely characterizing self-regulation once already
  near it. This grounds reading Phase 0b's small `mass_above_adam_cutoff` as informative about the
  actual dynamical regime rather than an artifact of an under-converged SLQ estimator — if
  curvature is mechanically forced toward the threshold, a measurement that reads far below it is
  a real fact about where the step currently sits, not sampling noise. (Single-author, 2026-04,
  unrefereed — held for the mechanism, not as an established result.)
- **Together, sections 1 and 2 explain why the two readings did not contradict each other.**
  β_S ≈ 1 (diffusive/random-walk) says the process is noise-dominated; SLQ mass ≈ 1e-7 (far below
  edge) says it is not curvature-unstable. These are different axes — `andreyev2024eoss` and
  `litman2026originofeos` together supply the vocabulary for why "noise-dominated" and "not at the
  edge of stability" are simultaneously true: EoS/EoSS governs whether an outlier direction is
  OSCILLATING; the diffusive/ballistic split governs whether the BULK of the motion is directed.
  SCMD's shipped peak LR is (so far as Phase 0b/0c measured it) noise-dominated in the bulk and
  stable at the edge — a "high-SNR-deficit, low-instability" regime, not a "borderline unstable"
  one. A decay/cooldown lever (which fixes edge-of-stability bouncing) is therefore not obviously
  the right tool for the noise-floor problem the branch data shows; a lever that reduces effective
  diffusion (packing more signal per step, or averaging across steps) is the more targeted
  candidate, and this is the open question `[S38] P17's optimiser arms` should read against, not
  resolve by citation alone.

## 3 · The noisy quadratic model — the theoretical form of `drift² = D − S/2`

- **`zhang2019nqm` is the single most mechanistically relevant citation in this review.** The
  Noisy Quadratic Model solves EXACTLY, on a quadratic loss with additive gradient noise, for the
  expected trajectory under constant-step SGD — which decomposes into a deterministic
  (curvature-driven) term and a noise-floor term set by the step size. That is the theoretical
  object Phase 0c's `drift² = D − S/2` split estimates empirically, model-free, directly from
  branch replicas: no quadratic loss assumed, no NQM parameters fitted, but the same two-term
  decomposition read off the data.
- **Its "critical batch size" is the analytic version of asking where `gammaD(m, n)` would
  plateau.** Past the NQM's critical scale, further reduction in step size (or increase in batch)
  yields diminishing returns — the closed-form answer to exactly the question Phase 0c's m=0.03/
  m=0.01 arms probe empirically rather than assume. And "optimization algorithms that employ
  preconditioning, specifically Adam and K-FAC, result in much larger critical batch sizes than
  stochastic gradient descent with momentum" is the specific, citable reason SCMD's AdamW-trained
  branches should not be read against plain-SGD intuitions about where the crossover sits — the
  crossover for a preconditioned optimizer is expected further out than a bare-SGD reader would
  guess.

## 4 · What this means for "dynamically tuning the learning rate"

The maintainer's stated goal — isolate the classical-saturation LR, fit `v(m)` (drift) and `σ(m)`
(diffusion) across a real grid, and use that to tune LR dynamically rather than on a fixed
schedule — has a name in this literature and a caution attached to it:

- **μTransfer** (`yang2022mutransfer`, already in the library) is the existing precedent for
  deriving a hyperparameter rule from a small proxy measurement and transferring it, but it
  transfers ACROSS SCALE (width), not across TRAINING TIME within one run — a different axis from
  what Phase 0c measures, and not a substitute for it.
- **The NQM's critical-batch machinery (§3) is the right shape for a dynamic rule**: a criterion
  reading whether the CURRENT checkpoint's local drift/diffusion ratio has crossed a target
  fraction, re-evaluated periodically (cheaply, with fewer replicas and a shorter horizon than
  Phase 0c's full grid) rather than fixed once at the start of training.
- **The caution, from §1-2 together**: `li2021sdevalidity` warns that the SDE picture itself is
  only formally valid at small η, so a rule that assumes SDE-consistent behavior at whatever η the
  controller picks needs Phase 0c's own kind of empirical check built in, not just at η=peak but
  at whatever η the adaptive rule converges to. A dynamic-LR controller built on this evidence
  should re-measure `gammaD`, not just interpolate the curve fit once and trust it — the same
  discipline this project already applies to `wsd_cooldown_beta2`'s admission trigger.

## 5 · What Phase 0c settled

**Rewritten 2026-09-18 from "what Phase 0c is positioned to settle" — it ran, and these are its
results** (grid m ∈ {0.1, 0.3, 1, 3, 10, 30}, t = m·n from 10 to 30,000; amendment 6 carries the
full record).

- **The collapse holds to m = 10 and breaks at m = 30 — the transition is real and located.**
  `S/m` at matched `t` agrees to ≤1.125× across multipliers spanning 100×, then the t=3000 group
  reads 1.793×. Leave-one-out names the culprit: dropping m=30 gives 1.094×, dropping any other
  member leaves ~1.78×. At the top of the range t=9000 (m=30) reads 3900 where t=10⁴ (m=10) reads
  9715 — 2.5× apart across a 1.11× difference in `t`. **Boundary: 10 < m\* ≤ 30**, i.e. η between
  1.67e-3 and 5.0e-3, which is 5.6×–16.7× headroom over the shipped peak of 3e-4.
- **§2's reading is now MEASURED, not argued.** That section claimed EoS/EoSS and the
  diffusive/ballistic split are different axes. m=30 broke the collapse with **zero non-finite
  steps** — no divergence, nothing for the guard to catch, loss jumping to 0.565 and then
  flattening. The breakdown happened entirely off the instability axis, exactly as
  `andreyev2024eoss` implies when it says λmax is not what mini-batch training regulates.
- **There is no classical/saturated regime anywhere in reach — the opposite end is a null.**
  β_S sits at 0.81–1.04 for every valid multiplier out to t = 10⁴;
  `g(t) ≈ t^0.9` over three decades. The regime `rule_spread`'s `classical_beta = 0.30` was built
  to detect does not exist at low LR or at long time, which retroactively explains `spread_ratio`
  falling back to 0.1: nothing was ever going to qualify.

  > **Two corrections, 2026-09-18, from an independent re-derivation of this grid.** The bound read
  > 0.85–1.04; the 11 segments at m ≤ 10 actually span **0.807–1.042**, and the omitted point is
  > m=1's 1000→3000 segment — the longest-horizon segment on the grid, i.e. exactly the one a
  > saturation argument cares about most. 0.807 is still nowhere near `classical_beta = 0.30`, so
  > the conclusion stands and only the bound was wrong. Second, **"no trend in t" was stronger than
  > the data supports at m=1**, the only multiplier with three segments: there β_S falls
  > monotonically (0.9856 → 0.8554 → 0.8066) while `gammaD` rises (1.0915 → 1.1917 → 1.3676).
  > Whether that is trend or scatter is not resolvable from one multiplier, and this grid has
  > already been caught reading scatter as a trend once (amendment 6), so it is flagged for Phase 0d
  > rather than claimed in either direction. The phrase is struck from the claim above.
- **`mandt2017sgdbayes`'s noise floor, measured on this trajectory.** At m=1 — the checkpoint's own
  η — held-out loss is *flat* over 3000 steps (0.25200 → 0.25199) while m=0.1/0.3 reach 0.2387. At
  epoch 49 the run sits at its stationary-distribution floor and the entire remaining held-out gain
  is available only by lowering η. That is §4's decay argument turned from analogy into a
  measurement.
- **What it could not settle**, and Phase 0d addresses: the boundary is bracketed 3× wide. m ∈
  {15, 20} narrows it, with `--at` chosen so their SDE-times land on existing groups.
- Still untested: `andreyev2024eoss`'s Batch-Sharpness-vs-full-Hessian distinction directly, which
  needs a per-minibatch curvature probe rather than a branch grid.
