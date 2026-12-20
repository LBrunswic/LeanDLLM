# The story — Proving from what you are shown

*DRAFT 2026-12-19, written with the author while drafting the Introduction. NOT YET AGREED.
Rulings so far (2026-12-19): AR only, diffusion is the next submission; Brunswic 2026 cited as
v1; A5 results used directly; competitors to be benchmarked on v6 held-out.
The body is written from this file; a change of story is made here first.*

## 1. The reader's problem
Language models now write mathematics at the scale of whole libraries (FLT, RH, openai/math,
the Stacks Project). That makes it practical to prove, systematically, the many statements that
were provable "in principle" but never worth a mathematician's time: an algorithm terminates, a
BLAS routine or a PDE solver meets its error bound. Such theorems are not hard; they matter in
their context (JPmHC, TensorLean, Brunswic 2026).

## 2. The gap
Two kinds of prover serve this today. Frontier models: capable, at a cost only a lab pays
(Navier–Stokes: "order $10 million", Altman, Oct 2026). Open provers of a few billion
parameters: trained on mathlib, evaluated where mathlib supplies the premises, and weaker on
code outside it. The applied setting is the opposite case — the target rests on definitions
written last week, in the same project — and public Lean grew ~100× in 2026 (85 MB → ~9 GB).
A prover whose premises live in its weights must be retrained to follow that growth.

> *Can a small model, trained only on open-source Lean, learn to prove a target from the
> premises it is shown rather than the premises it has memorised?*

## 3. The idea, in one sentence
Recast every theorem of the open corpus as a closed problem — the target plus the premises its
proof uses, presented by reference and guaranteed sufficient — so that a model learns to select
and arrange what it is shown, rather than to recall what exists.

## 4. Why it works — one picture in words
A row of the database: a target statement, a BASE of premise slots (gold dependencies plus
distractors), each constant a reference token with a randomised slot name; the model emits a
proof whose every constant is a pointer into BASE or the shown ambient core; Lean's kernel
checks it. Names carry no memory, so the only route to a proof is through the slots.

## 5. The anchor theorem(s), in words
**OPEN — to settle with the author.** The previous draft's anchors were `Sufficiency` and
`Crossover` (`paper/icml/lean/Paper/`). `Crossover` is dropped: diffusion is out of this
submission (author, 2026-12-19 — "diffusion is next submission").
Candidate: soundness of scmd-bench's sufficiency check (a row the checker accepts has a proof
from BASE + A), drawn from scmd-bench `certify/`.

## 6. The headline result
A5: 47.7M-parameter autoregressive model trained only on this task (v6b view, 529,986 rows).
Final model (epoch 90), v6 held-out complements, 160 draws/target, citations checked:
mathlib (843) pass@1 0.302, pass@32 0.496, pass@128 0.551; init (784) pass@32 0.638; std (1,062)
pass@32 0.768. p2m (702) and ns_euler (267): drawn, verification running.
Comparator: local open provers benchmarked on the v6 held-out set, on node1 and the remotes
(author, 2026-12-19) — to be run. A5's results are all in hand and used directly (author,
2026-12-19); diffusion (A0) is not a comparator in this submission.

## 7. The teaser (page 1, right column)
Diagram of a row: TARGET + BASE slots (gold highlighted, distractors grey, randomised names) →
model → proof with pointers into BASE → kernel check. To be drawn once the story is agreed.

---

## For the Limitations section
- The overfitting-to-mathlib claim rests on external evidence (SorryDB) until our benchmark
  (X-094) runs; competitors have seen mathlib, so their mathlib-slice numbers are upper bounds.
- Provenance of A5's epoch-90 reads: mathlib verified (17 Dec) but scored only by a scratch
  Codex-estimator script that reproduces every published A5 figure to 6 digits; init/std scored
  post-close under draft gates without --r9. The official re-score (score-s50b-postclose-a5/)
  waits on p2m and ns_euler verification.
- Raw pass@k counts gold copies; non-gold mathlib pass@32 is 0.356 at epoch 90.
- openai/math and Axiom Stacks are admitted or reviewed but not in the v6 views.
- The 100× growth figure is bytes of `.lean` on GitHub, measured once (18 Dec 2026), baseline
  mathlib alone; most of the 2026 code is machine-written and kernel-checked, not human-read.
