# gong2025astfim — Structure-Aware Fill-in-the-Middle Pretraining for Code

Linyuan Gong (UC Berkeley), Alvin Cheung (UC Berkeley), Mostafa Elhoushi, Sida Wang (FAIR at Meta)
2025 · arXiv:2506.00204 · fetched 2026-08-17 · `pdf/2506.00204.pdf`

## Substantiates

- **The scaled-up successor to `gong2024astt5`, and the one that supplies an effect size for
  structure-aligned masking.** AST-FIM masks *complete subtrees* rather than random character spans,
  at 1B and 8B parameters, and reports up to **5 points** over standard random-character FIM on FIM
  benchmarks. That is the number the review can quote when it says structure-aligned masking is
  worth measuring — and it is the only such number in this tier.
- **Its justification is a distributional argument SCMD can make in its own terms.** Real code edits
  involve complete syntactic units, so a masking distribution that mimics them matches deployment.
  SCMD's analogue is exact: a *repair* is a re-mask of one tactic span (claim **C3** of the
  project), and `[S25]`'s tactic-granular masking exists to make training's mask distribution match
  it. AST-FIM is the outside evidence that aligning the two is worth points rather than merely
  tidy.
- **Language-agnostic implementation via Tree-sitter, at scale, across 100+ languages** — which
  matters because it establishes that the parser dependency is an engineering cost rather than a
  research problem. SCMD already has the harder version of this: S5's measured span alignment
  (0.9967) and separability (1.000000) over real Lean, re-measured above their bars at S26.

## Verified quotes

The construction and the result, abstract:

> "evaluate AST-FIM, a pretraining strategy that leverages Abstract Syntax Trees (ASTs) to mask complete syntactic structures at scale, ensuring coherent training examples better aligned with universal code structures and common code editing" — abstract

> "experiments on 1B and 8B parameter models show that AST-FIM is particularly beneficial for real-world code editing as it outperforms standard random-character FIM by up to 5 pts on standard FIM benchmarks." — abstract

The distributional argument, §1:

> "which aligns pretraining with universal code structures and real-world code edits through syntax-aware masking at scale. Real-world code edits" — §1

> "often involve complete syntactic units. AST-FIM leverages Abstract Syntax Trees (ASTs) to mask entire subtrees (Figure 1), preserving structural coherence while mimicking developer actions." — §1

Implementation, §1:

> "implement AST-FIM through a language-agnostic masking algorithm based on Tree-sitter" — §1

> "outputs, enabling support for 100+ programming languages" — §1

The comparison, Figure 1:

> "for FIM training. Left: Rand-FIM treats code as a character sequence, masking a random span." — Figure 1 caption

> "Right: AST-FIM respects code structure by masking complete subtrees. This syntax-aware masking aligns more closely with typical developer-code interactions." — Figure 1 caption

## Caveats

- **Scale and setting: 1B and 8B decoder models, general code corpora, FIM benchmarks, 2025.** SCMD
  is 47M/145M, encoder-decoder, masked diffusion over Lean. The 5-point figure is a benchmark delta
  at 20–170× the parameter count and must never be quoted as what SCMD would gain.
- **FIM is not masked diffusion.** FIM masks one contiguous middle span and generates it
  autoregressively; masked diffusion masks a schedule-determined fraction of positions and denoises
  iteratively. The transferable claim is about the *mask distribution*, not the objective.
- **"Up to 5 pts" is the best case across benchmarks**, and the paper reports a range. Cite the
  bound with its qualifier.
- **This entry, like `gong2024astt5`, is about the objective and not about the input encoding.** It
  is filed in this tier because P13 needs it and because the review's §4 answer to "should the
  signature be a channel or a mask boundary" has to weigh both; it contributes nothing to the
  candidate menu's C0–C8.
