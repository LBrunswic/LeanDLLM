# ye2025beyond — Beyond Autoregression: Discrete Diffusion for Complex Reasoning and Planning

Jiacheng Ye, Jiahui Gao, Shansan Gong, Lin Zheng, Xin Jiang, Zhenguo Li, Lingpeng Kong
ICLR 2025 · arXiv:2410.14157 · fetched 2026-07-29 · `pdf/2410.14157.pdf`

Method name: **MGDM** (Multi-Granularity Diffusion Modeling).

## Substantiates
- **whitepaper §1 claim C1** — "combinatorial tasks are where diffusion wins", and the specific
  6M / 303M / 13B comparison.

## Verified quotes
> "Firstly, the 6M diffusion model outperforms both the 303M GPT-2 model trained from scratch and
> the pretrained 13B LLaMA model, indicating that the modeling approach sometimes outweighs the
> sheer number" — §4

This is the whitepaper's C1 sentence, essentially verbatim from the source. ✔

> "MGDM achieves 91.5% and 100% accuracy on Countdown and Sudoku respectively, while its
> autoregressive counterpart only solves 45.8% and 20.7% of the problems." — §1

> "only 32.9 with 13B parameters. In contrast, our model, which has only 6M parameters, is able to
> [perfectly solve all the problems]" — Sudoku, §4

> "model architecture fixed as the same 3-layer Transformer with approximately 6M parameters" — §4

Venue confirmed: published in the ICLR 2025 proceedings.

## Caveats
- **The margin is task-dependent.** On Sudoku it is decisive (100 vs 20.7 AR / 32.9 for 13B LLaMA).
  On Countdown-4 the numbers are **52.0 (6M MGDM) vs 51.1 (13B LLaMA)** — under one point. The
  whitepaper's "beat" is fair in aggregate but should not be read as uniform dominance.
- Countdown and Sudoku are **fixed-length, fixed-alphabet** grid/arithmetic puzzles. Lean proof
  assembly is variable-length with an open identifier space. The analogy to SCMD's task is
  structural ("select and arrange over a presented set"), not empirical.
- MGDM's gain is partly attributed to its *subgoal-imbalance* reweighting, not to diffusion alone —
  the paper frames MGDM as an improvement over vanilla diffusion. SCMD does not adopt that
  reweighting, so it does not automatically inherit this margin.
