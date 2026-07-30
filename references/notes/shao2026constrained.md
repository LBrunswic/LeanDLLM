# shao2026constrained — Constrained Code Generation with Discrete Diffusion

Lize Shao, Michael Cardei, Zichen Xie, Ferdinando Fioretto, Wenxi Wang
arXiv:2605.16829 (submitted 2026-05-16) · fetched 2026-07-29 · `pdf/2605.16829.pdf`

Method name: **CDC** (Constrained Diffusion for Code).

## Substantiates
- **whitepaper Appendix B** — "constraint enforcement inside the denoising loop — path to
  type-correct intermediates".

## Verified quotes
> "constraint-aware denoising operators that combine mathematical optimization with program analysis"

> "a global program state at each denoising step, which provides a natural intervention point for
> enforcing program-level functionality and security constraints"

That last quote is the load-bearing one for SCMD: it is the general form of the argument in
whitepaper §6 that the denoising loop is the right place to inject verifier feedback.

## Caveats
- **The whitepaper's Appendix B calls this "Constrained Diffusion for Code".** That is the method
  acronym (CDC); the paper's title is "Constrained Code Generation with Discrete Diffusion".
- Constraints enforced are functionality/security properties amenable to **program analysis and
  optimisation** (solver-encodable). Lean type-correctness requires **elaboration**, which is not
  encodable as the kind of constraint CDC intervenes with. So this supports the *intervention-point*
  argument, not the claim that type-correct intermediates are achievable this way.
