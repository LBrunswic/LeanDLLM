# sun2023difusco — DIFUSCO: Graph-based Diffusion Solvers for Combinatorial Optimization

Zhiqing Sun, Yiming Yang
NeurIPS 2023 (spotlight) · arXiv:2302.08224 · fetched 2026-07-29 · `pdf/2302.08224.pdf`

## Substantiates
- **whitepaper §5.3 / Appendix B** — "the subset-selection precedent" for a diffusion model whose
  output space is a selection over presented elements. This is the closest structural analogue to
  SCMD's pointer head in the diffusion literature.

## Verified quotes
> "casts NPC problems as discrete {0, 1}-vector optimization problems and leverages graph-based
> denoising diffusion models to generate high-quality solutions"

Results: TSP-500 optimality gap improved from 1.76% to 0.46% vs prior neural solvers.
Problems: Travelling Salesman (TSP) and Maximal Independent Set (MIS).

## Caveats
- DIFUSCO diffuses over a **{0,1} indicator vector of fixed, known dimension** (edges/nodes of a
  given graph). SCMD diffuses over a **token sequence** and only *emits pointers* into the set. The
  precedent is conceptual — "discrete diffusion can do subset selection" — not architectural; SCMD's
  pointer head is not DIFUSCO's formulation.
- TSP/MIS have cheap, dense, differentiable-ish objective signal and permit heuristic decoding
  (2-opt, greedy). Lean has a **binary, expensive verifier**. The optimisation-guided decoding that
  makes DIFUSCO work does not transfer directly.
