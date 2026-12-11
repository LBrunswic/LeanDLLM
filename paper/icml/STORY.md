# The story — Proving from What Is Known

*Story as briefed by the author on 2026-12-11. The method carries the paper; result figures are
`\pending` and will move. v6 only (corpus v6b, gen-1 arms). A change of story is made here first.*

## 1. The reader's problem
Lean is becoming the standard medium for AI-assisted mathematics, and its libraries grow every
week. Practitioners increasingly ask one question of a new statement: *is it provable from results
we already have?* Answering it with today's provers costs a frontier-model call per attempt, which
does not scale to a library.

## 2. The gap
- Large Lean provers (DeepSeek-Prover, Goedel, Kimina): billions of parameters, trained against
  one mathlib snapshot; they recall lemma names rather than use lemmas they are handed.
- Frontier LLMs: strong, priced per call.
- Hammers: cheap per target, bounded by what automation reaches.
The missing capability: a cheap model that, given the relevant lemmas, concepts and tactics from a
search engine, *assembles* them into a proof — and a dataset to train one.

> *Given a target and a sufficient list of lemmas from a search engine, how much can a small,
> cheap model prove by assembling them — and how should cheap samplers be compared with an
> expensive one?*

## 3. The idea, in one sentence
We train small models whose only job is to assemble a proof from a presented set of lemmas, on a
dataset manufactured from Lean's own kernel dependency DAG, in which every premise is a reference
and never a name — so the model learns arrangement, not recall.

## 4. Why it works — one picture in words
A library (mathlib + FLT + Navier–Stokes/Euler + Lean core) → `scmd-bench` reads the built
`.olean`s and extracts, for each theorem, the constants its kernel proof term cites → a row is
(TARGET, BASE = cited lemmas ∪ confounders, proof), names replaced by slot pointers → a 48M
model (autoregressive or masked diffusion) emits a proof that points into BASE → Lean verifies.
Draws are cheap, so the model is used at large k.

## 5. The anchor theorems, in words
*(Revised 2026-12-11 while drafting: the dataset guarantee became anchor 1, the cost-matched
crossover a supporting proposition.)*
- **Theorem 1 — confounders never break sufficiency** (`thm:sufficiency`, Lean
  `Paper.view_sufficient`, ported from scmd-bench's constitution): certifying a row once over its
  own kernel dependencies certifies every instance built from it, whatever true-theorem confounders
  and slot order a load draws. Practitioner reading: a failure is the model's, never an impossible
  instance; the gate runs once per row, not once per load.
- **Theorem 2 — coverage decides the large-budget ranking** (`thm:crossover`, Lean
  `Paper.crossover_explicit`): if q proves strictly more targets with positive probability than p,
  with per-draw success ≥ δ on those, q beats p at pass@k past an explicit threshold, whatever their
  pass@1. Supporting: the same at matched cost, whatever the price ratio (`prop:costmatched`) —
  the frame for comparing a 48M model at pass@3000 with one frontier call.

## 6. The headline result (figures pending)
Both assemblers beat every cheap baseline (tactic floor, LeanHammer, open-weight provers) on
held-out v6b targets. AR leads up to pass@256; diffusion overtakes beyond, as Theorem 2 predicts
from its larger coverage. At matched cost (≈ 3,000 draws per Opus 5.5 call) the comparison to the
frontier model is made at pass@3000.

## 7. The teaser (page 1, right column)
The idea as a diagram: library → kernel DAG → (TARGET, BASE with confounders) → assembler → Lean,
with the k-draw loop. (Alternative once measured: pass@k vs log k, AR and diffusion crossing, with
Opus's cost-matched point.)

---

## For the Limitations section
- Every competitor has seen mathlib; our targets are held out by whole module (leakage asymmetric).
- Open-weight provers trained at Lean 4.9–4.20 vs our v4.34.0.
- Theorems assume independent draws with fixed per-target success probabilities; the threshold
  depends on δ, which is unknown and estimated; coverage at finite k is estimated from draws.
- Retrieval is assumed to return a sufficient BASE; retrieval quality is not evaluated.
- One seed per arm; draw costs measured on different cards; cost parity assumes a GPU price.
- Held-out pass@k partly measures short template recall (twin strata reported).
- Slices outside mathlib (p2m, ns_euler) are much harder.
- Figures at 160 draws per target; larger k extrapolated or on subsets.
- Proof length caps (Lt/Ly) exclude long targets (mostly FLT).
- *Interim read, 2026-12-11 (unsigned, population not final, epoch 30, one seed; 843-target
  complement):* AR (A5) leads diffusion (A0) at every k measured — pass@1 0.243 vs 0.074, pass@32
  0.462 vs 0.176, pass@128 0.517 vs 0.220 — and proves 442 vs 192 targets in 160 draws. Entry 6's
  crossover ("diffusion overtakes beyond pass@256 from its larger coverage") is not observed up to
  k = 160 on this read. **Open for the author:** keep entry 6 pending the signed 3× reads, or
  change the story here first.
- Interim ablations vs A0 (pass@32, paired): tree proofs (A4) −0.023 [−0.045, −0.002]; curriculum
  (A8) +0.015 [−0.004, +0.034]; content-normalised loss (A2) +0.022 does not survive Holm
  (p = 0.065); the best mathlib arm (A1, +0.038) drops FLT and NS/Euler from training.
- The 3× (epoch-90) reads are formally UNREAD: the [S50b] bridge fails (A1 vs v5e `none` +0.033
  [+0.007, +0.059] against a 0.02 tolerance). The FLT / NS–Euler figures in Limitations come from
  those reads.
