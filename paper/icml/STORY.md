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
- **Theorem 1 — explicit crossover** (`thm:crossover`, Lean `Paper.crossover_explicit`): if
  sampler q proves strictly more targets with positive probability than p, and its per-draw
  success on those targets is at least δ, then q beats p at pass@k for every k past an explicit
  threshold — whatever their pass@1. Practitioner reading: coverage, not pass@1, ranks samplers
  at large budget; diversity is coverage.
- **Theorem 2 — cost-matched crossover** (`thm:costmatched`, Lean `Paper.crossover_cost_matched`):
  at matched budget, the sampler with larger coverage wins for every large enough budget,
  whatever the price ratio between one draw of each. This is the frame for comparing a 48M
  model at pass@3000 with one frontier call.

## 6. The headline result (figures pending)
Both assemblers beat every cheap baseline (tactic floor, LeanHammer, open-weight provers) on
held-out v6b targets. AR leads up to pass@256; diffusion overtakes beyond, as Theorem 1 predicts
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
