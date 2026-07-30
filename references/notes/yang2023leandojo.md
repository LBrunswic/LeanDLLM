# yang2023leandojo — LeanDojo: Theorem Proving with Retrieval-Augmented Language Models

Kaiyu Yang, Aidan M. Swope, Alex Gu, Rahul Chalamala, Peiyang Song, Shixing Yu, Saad Godil,
Ryan Prenger, Anima Anandkumar
NeurIPS 2023 (oral) · arXiv:2306.15626 · fetched 2026-07-29 · `pdf/2306.15626.pdf`

## Substantiates
- **whitepaper §1.1 / Appendix B** — ReProver as "the autoregressive incumbent".
- **§7.3 (splits)** — and this is the strongest support in the library for that section: LeanDojo
  independently identified the *exact* leakage mode the whitepaper describes.

## Verified quotes
On the leakage the whitepaper worries about:
> "In human-written Lean code, a common idiom is to have a block of similar theorems … the model can
> easily prove the other one by memorization. This shortcut enables the model to prove [them]" — §4

> "To mitigate this issue, besides the random split, we create a challenging data split named
> novel_premises. It requires testing proofs to use at least one premise that has never been used in
> [training]" — §4

> "if [one] is in the training set of the novel_premises split, the other one must also be in
> training." — §4

> "performance degradation on the challenging data split (comparing novel_premises to random)."

Benchmark scale: > "a new benchmark consisting of 98,734 theorems and proofs extracted from Lean's
math library". Training cost: > "needs only one GPU week of training".

## Caveats
- The whitepaper's §7.3 proposes a **file/namespace split** and a **temporal split**. LeanDojo's
  `novel_premises` is a *third*, orthogonal criterion (split on premise novelty, not on location or
  date) and is arguably stricter for a premise-conditioned model — SCMD's pointer head is exactly
  the thing that could memorise premise–goal pairs. Adopting it would strengthen §7.3, and it maps
  cleanly onto the R1 memorisation risk.
- ReProver retrieves premises for the **next tactic**; SCMD conditions on premises for the **whole
  proof**. Same mismatch flagged in `zhu2025premise`.
