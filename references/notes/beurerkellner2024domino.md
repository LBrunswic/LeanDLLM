# beurerkellner2024domino — Guiding LLMs The Right Way: Fast, Non-Invasive Constrained Generation

Luca Beurer-Kellner, Marc Fischer, Martin Vechev (ETH Zurich)
ICML 2024 · arXiv:2403.06988 · fetched 2026-08-17 · `pdf/2403.06988.pdf`

## Substantiates

- **The token-misalignment problem, named — and SCMD has already paid for the Lean version of it.**
  The key challenge in constrained decoding is that an LLM's **subword** tokens do not align with a
  syntactic constraint's units, and methods that get the alignment wrong *significantly impair task
  accuracy*. That is S5's problem exactly: BPE merged a tactic's final character with the following
  `)`, `;` or `⟩` often enough that span alignment sat at 0.9609, and isolating a pre-token-final
  `)` cost **3.40% of the token budget** to reach 0.9967. Any grammar constraint over `ms16k` would
  have to be defined against those same merges.
- **It is the entry that says the overhead is not inevitable.** DOMINO enforces constraints in a
  fully subword-aligned fashion using pre-computation and speculative decoding, at *virtually no
  overhead* and sometimes ~2× **faster** than unconstrained decoding. Set beside `jin2026epic`'s
  "up to four times slower" for the diffusion CFG methods, it shows the cost is an engineering
  property of the implementation, not of the idea.
- **It is context, not a candidate.** DOMINO is autoregressive; SCMD would take the alignment
  discipline, not the algorithm.

## Verified quotes

The problem, abstract:

> "methods incur performance overhead during generation, but many of them also significantly impair task accuracy, if they do not correctly align the underlying LLM sub-word vocabularies with external constraints." — abstract

The result, abstract:

> "we present a novel decoding algorithm, DOMINO, that can enforce constraints in a fully subword-aligned fashion, while leveraging pre-computation and speculative decoding to achieve virtually no overhead and in some cases even almost 2" — abstract

> "speedup over unconstrained decoding" — abstract

**Stated as the key challenge**, §2:

> "Since LLM subword token do not align directly with most given syntactic constraints, the key challenge in constrained decoding is to interface the LLM vocabulary with a syntactic constraint" — §2

## Caveats

- **Scale and setting: autoregressive LLMs, ICML 2024, JSON/regex-class constraints.** Not
  diffusion, not code-scale grammars, not proofs.
- **Speculative decoding is an autoregressive acceleration** and has no direct analogue in a
  denoiser that already emits many positions per step. The transferable part is subword alignment,
  which is a *property the constraint must have*, not a speed trick.
- **SCMD's alphabet is its own.** `ms16k`/`ms32k` are trained on Lean with a Metaspace pre-tokenizer
  and a layout codec, and `ms16kt`/`ms32kt` add the 83 frozen base tactics as single tokens (S26,
  `tactic_single_frac` 83/83). That last artifact is a *lucky* starting point for a
  subword-aligned Lean constraint and is the concrete asset the dossier should point at.
- **Same group as `muendler2025constraineddiffusion`**; treat the two as one lab's line.
