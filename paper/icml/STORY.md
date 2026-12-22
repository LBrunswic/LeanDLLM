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
(Navier–Stokes: "order $10 million", Altman, Oct 2026). Open provers of 1.7–8B parameters: trained
on mathlib, and they bring mathlib with them — shown a target with sufficient premises, they reach
past the premises for library lemmas they memorised (DeepSeek-Prover-V2-7B: 71.6% of its closures
on held-out mathlib cite a lemma outside the premises shown; Goedel-V2-8B 72%, OProver-8B 77%), and
on Lean's core libraries Goedel-V2-8B writes mathlib tactics into files that cannot load them
(74–79% of its attempts). The applied setting is the opposite case — the target rests on
definitions written last week, in the same project — and public Lean grew ~100× in 2026
(85 MB → ~9 GB). A prover whose premises live in its weights must be retrained to follow that
growth.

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
Comparator (X-097 round 1, interim, same verifier, citations on): on all 961 held-out mathlib
targets A5's pass@8 is 0.488 against DeepSeek-Prover-V2-7B's 0.240 (145× larger); on the stratified
1,000-target subset (200 per slice) no open prover of 1.7–8B exceeds 0.181 at pass@8 (best: the
Qwen3-8B control, NAMED, init). Source: /data/scmd/data/x097/score/table.json (2026-12-22).

## 7. The teaser (page 1, right column)
Diagram of a row: TARGET + BASE slots (gold highlighted, distractors grey, randomised names) →
model → proof with pointers into BASE → kernel check. To be drawn once the story is agreed.

---

## For the Limitations section
- X-097 is round 1 and in progress (2026-12-22): EPFL-8, Hil-8 and the official-FP8 Qwen3-8B arm are
  unscored; OPr-8 and Kim-1.7 are scored on some slices only; DSP-nc's DB condition is not yet read.
- The competitors are scored under OUR task's rule: a proof must cite only the premises shown
  (citations on). That is the claim being tested, but it is not the rule they were trained for;
  their "closed" rates without the rule are reported beside (e.g. DSP-V2-7B mathlib closes 37.1%,
  accepts 10.5%).
- Toolchain drift: every competitor but hilbert was trained at Lean 4.9–4.15; our verifier runs
  v4.34.0, so renamed lemmas fail regardless of reasoning. Goedel's mathlib tactics in Init/Std files
  are partly this and partly the import-closure environment A5 is verified in too.
- Generation cap min(author's cap, 8,192) is below some authors' own caps; Kimina truncates ~95% of
  draws even at its own 8,096.
- Subset round: 200 targets per slice, n = 10 draws, so pass@k only for k ∈ {1, 8}; DSP-nc alone runs
  all 4,098 at n = 32.
- DB prompts over a model's context are counted as failures (prompt_too_long 8–14% on mathlib/p2m).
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
- Baselines (X-097, Appendix `app:baselines`) depart from the authors' recipes, each by a recorded rule:
  the output cap is 8,192 tokens against published maxima of 30,000–32,768 (Pythagoras, Goedel, OProver,
  EPFL, hilbert, Qwen3); 7–8B provers run with bf16 weights quantised to fp8 at load; Goedel's
  self-correction and OProver's retrieval/feedback rounds are not run; Kimina's `# Problem` section is empty
  (no natural-language statement exists); OProver's 14,000-token prompt truncation is not applied; EPFL's
  temperature is fixed at 0.7 for every n; the context is cut to 38,912 (Pythagoras) and 28,672 (Qwen3 FP8)
  on the 16 GB cards.
- Round 1 is a 1,000-target stratified subset at n = 10, so baseline pass@k stops at k = 8; only
  DeepSeek-Prover-V2 runs on all 4,098 targets (n = 32).
- The DB condition is A5's own input format; no baseline was trained on handles or S-expressions.
- Token cost (Appendix `app:tokens`), by regime (author's framing, 2026-12-21): IN DOMAIN (mathlib or a
  library the baseline was trained on; NAMED render) the baselines read a problem in 0.61x A5's tokens
  (DeepSeek 0.70x), because training already supplies what the dependencies mean; A5 is always shown it.
  OUT OF DOMAIN (a growing library; DB render, the same information A5 gets) the advantage is A5's: the
  Qwen3 tokenizer needs 4.15x, DeepSeek 4.54x. Scope: the out-of-domain cost is measured on the DB render,
  whose constants are handles (4-5 Qwen3 tokens each), not the library's real names.
