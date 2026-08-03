# wang2026blockwise — On the Trainability of Masked Diffusion Language Models via Blockwise Locality

Yuxiang Wang, Yu Xiang, Baojian Zhou, Qifang Zhao, Keyue Jiang, Yanghua Xiao, Xiaoxiao Xu
Fudan University, Shanghai / Alibaba Group · arXiv:2604.24832 · fetched 2026-08-03 ·
`pdf/2604.24832.pdf`

## Substantiates
- **R8 (diffusion training instability)** and **R4 (matched-AR comparison)** — the only paper found
  that trains MDMs **from scratch at 4M–134M**, i.e. spanning SCMD's exact parameter range, on
  structured tasks, with **8 seeds**, and reports the seed variance rather than a single number.

## Verified quotes
> "Masked diffusion language models (MDMs) have recently emerged as a promising alternative to
> standard autoregressive large language models (AR-LLMs), yet their optimization can be substantially
> less stable." — abstract

> "We find that standard random-masking MDMs fail to reliably learn linear regression, exhibit
> high-variance training dynamics on graph path-finding, while outperforming AR-LLMs on Sudoku." — abstract

> "standard random-masking MDMs are substantially less stable, exhibiting high variance across seeds
> and frequent optimization failures." — §4

> "The training loss and accuracy as a function of training steps for 8 independent runs with
> different random seeds on standard MDM. The divergence across runs where some succeed while others
> stagnate, highlights sensitivity to initialization and the stochasticity of discovering the
> reverse-planning trajectory." — Figure 6 caption

> "seeds that fail to discover the reverse trajectory early can collapse into an AR-like
> forward-guessing mode. This highlights the need for inductive biases that prune the search space." — §4.2

> "A key implication is that isotropic random masking is likely a suboptimal inductive bias for
> ordered generation. When only a small subset of generation trajectories provides a strong learning
> signal, training under uniform random masking effectively forces the model to average over many
> incompatible orders, turning optimization into a stochastic search." — §4

> "Crucially, all models are trained from scratch without pre-trained weights." — Appendix A

> "We evaluate three scales: Small (22M), Medium (67M), and Large (134M)." — Appendix C.6
> (Sudoku scaling); Table 5's main controlled-task grid is ~4M / 10M / 30M (ICL & path-finding) and
> ~12M / 30M / 60M (Sudoku), and the LM1B check reuses BD3-LM's 110M configuration unchanged.

> "The AR baseline (gray) remains at 0% accuracy regardless of scale, proving that the ”Factorization
> Curse” is a structural deficiency. In contrast, diffusion paradigms (MDM, Jigsaw) exhibit clear
> scaling laws" — Figure 15 caption

**Why this is the most regime-matched paper in the lane.** Everything else here is 1B–8B, adapted or
fine-tuned, single-seed. This is 4M–134M, from scratch, 8 seeds, and it reports the thing SCMD's R4
gate is exposed to: **a from-scratch MDM at this scale can succeed or stagnate depending on the seed,
on the same data and hyperparameters.** The tasks are also the right shape — Sudoku is global
constraint satisfaction (MDM wins), in-context linear regression is a tight prompt→response binding
(MDM fails, AR succeeds), and SCMD's proof assembly sits somewhere between.

> "Jigsaw matches AR-LLM stability on linear regression and remains strong on Sudoku, while Scatter
> retains diffusion's planning advantage on path-finding." — abstract

Both fixes inject **left-to-right locality inside blocks** while keeping iterative refinement between
blocks — the same axis as `arriola2025blockdiffusion` (already in the library).

## Caveats
- **The tasks are synthetic controlled probes** (in-context linear regression, graph path-finding,
  9×9 Sudoku), not language and not code. The instability is real at this scale but the task
  distribution is far narrower than mathlib proofs, and the "MDM fails at linear regression" result is
  about numeric regression in-context — a mode SCMD does not have.
- The proposed fixes (Jigsaw, Scatter) are **architectural** — custom attention masks that impose
  intra-block causality — and therefore conflict with SCMD's fully bidirectional decoder and with its
  tactic-granular masking. Adopting them is a P4 architecture change, not a hyperparameter.
- No result on `p_tac`-style semantic-unit masking; "random masking is a suboptimal inductive bias"
  is evidence *for* imposing structure on the mask, which is arguably what `p_tac = 0.5` already does
  — but the paper's structure is positional (left-to-right within a block), not semantic, and it does
  not test the semantic variant.
- The seed-variance finding argues that **SCMD's R4 gate must be run on ≥3 seeds per arm.** A
  single-seed 47M MDM vs single-seed matched AR is, on this evidence, capable of producing either
  verdict.
- 2026 preprint; no venue as of fetch.
