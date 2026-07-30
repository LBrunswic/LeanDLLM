# kapur2024syntaxtrees — Diffusion On Syntax Trees For Program Synthesis

Shreyas Kapur, Erik Jenner, Stuart Russell
arXiv:2405.20519 · fetched 2026-07-29 · `pdf/2405.20519.pdf`

## Substantiates
- **whitepaper Appendix B** — "CFG-valid diffusion + value-guided search — scale-up path for typed
  denoising". Relevant to the §6 repair loop and to any future type-aware denoising.

## Verified quotes
> "iteratively edit[s] [code] while preserving syntactic validity, which makes it easy to combine
> this neural model with search"

The model observes program **execution output** and debugs toward a goal; demonstrated on inverse
graphics / hand-drawn sketch → program.

## Caveats
- Operates on **syntax trees of a small CFG** for a graphics DSL, not on a dependently-typed
  language with elaboration. Lean's well-formedness is not a CFG property — `simp` closing a goal is
  not decidable from the parse tree — so "CFG-valid" does not extend to "typechecks".
- The feedback signal is a **cheap, differentiable rendering loss**. SCMD's is a slow binary kernel
  verdict. The value-guided search here depends on cheap partial evaluation SCMD does not have.
- Best read as motivation for the *scale-up path* the whitepaper assigns it, not as support for the
  pilot design.
