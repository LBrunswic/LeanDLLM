# sanchezstern2019proverbot — Generating Correctness Proofs with Neural Networks

Alex Sanchez-Stern, Yousef Alhessi, Lawrence Saul, Sorin Lerner (UC San Diego)
MAPL 2020 · arXiv:1907.07794 · fetched 2026-08-17 · `pdf/1907.07794.pdf`

## Substantiates

- **The engineered end of the action-space spectrum, and the one that shows how far a *small*
  structured predictor gets.** Proverbot9001 splits the prediction into a tactic head and an
  argument head — a feed-forward network for the tactic and an RNN for the argument — rather than
  generating free text, and produces proofs for **28%** of the theorem statements in its test set on
  a real verification project (CompCert). It is the cheapest member of lane C's C3 family and
  therefore the right control arm: whatever a structured decoder is worth, some of it is available
  from a very small model with the right action space.
- **It is also the entry that makes the ambient-floor discipline legible across the lane.** SCMD
  measured that a zero-parameter policy closes 53/200 of its own held-out targets (0.2650,
  GAP-M7-007) against the pilot's 0.10375. Reading Proverbot's 28% requires the same question — what
  does the prover's own automation close unaided — and the paper's setting (proof obligations from a
  verified compiler, where `auto`-style tactics are strong) makes that question sharp rather than
  rhetorical.

## Verified quotes

The system and the result, abstract:

> "In this paper we present Proverbot9001, a proof search system using machine learning techniques to produce proofs of software correctness in interactive theorem provers. We demonstrate Proverbot9001 on the proof obligations from a large practical proof project," — abstract

> "the CompCert verified C compiler, and show that it can effectively automate what were previously manual proofs, automatically producing proofs for 28% of theorem statements in our test dataset, when combined with" — abstract

Why a proof assistant is the right oracle, §1 — the property SCMD's `verified` conjuncts implement:

> "theorem prover makes sure that proofs of program properties are done in full and complete detail, without any implicit assumptions or forgotten proof obligations." — §1

The setting, §1:

> "shown that CompCert" — §1

> "a compiler proved correct in the Coq proof assistant, is significantly more robust than its non-verified counterparts." — §1

## Caveats

- **Scale and setting: Coq, CompCert's proof obligations, 2019–2020.** Software-verification
  obligations are a narrow and unusually automation-friendly domain; mathlib theorems are not that,
  and the 28% is not comparable to any SCMD figure.
- **"When combined with" is load-bearing in the headline sentence** — the 28% is for the combined
  system, not for the learned component alone. Quote it with its qualifier or not at all.
- **Separate tactic and argument heads with small networks** is an architecture choice from a
  pre-transformer era; the transferable content is the *decomposition*, which SCMD already has in a
  different form (vocabulary head + pointer head), not the models.
- **No structural representation of the goal.** This entry is in lane C for its action space, not
  for its encoder; the encoder work is `paliwal2019graphrepr` and `kogkalidis2024quill`.
