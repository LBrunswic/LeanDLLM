# ren2025deepseekproverv2 — DeepSeek-Prover-V2: Advancing Formal Mathematical Reasoning via Reinforcement Learning for Subgoal Decomposition

Z.Z. Ren, Zhihong Shao, Junxiao Song, et al. (DeepSeek-AI) · arXiv:2504.21801 · `pdf/2504.21801.pdf`

## Substantiates
- **whitepaper §1.1 / §9 context** — the AR state of the art that Diffusion-Proof measures itself
  against, and the reference point for "what a large AR prover achieves on Lean 4".

## Verified facts
- DeepSeek-Prover-V2-671B reaches **88.9% pass ratio on MiniF2F-test** and solves **49/658
  PutnamBench** problems.
- Cold-start via recursive proof pipeline: DeepSeek-V3 decomposes theorems into subgoals, subgoal
  proofs are synthesised into chain-of-thought, then RL.

## Caveats
- **This is the number that puts SCMD's 43.0% target in perspective.** 88.9% on MiniF2F vs
  LeanHammer's 43.0% on Mathlib-test-with-ground-truth-premises are *different benchmarks* —
  MiniF2F is competition problems, Mathlib-test is library lemmas — so they are not comparable, and
  neither is a ceiling on the other. The whitepaper is careful about this for LeanHammer; it should
  be equally explicit that a 671B AR prover already exists at high MiniF2F accuracy, so SCMD's
  contribution is efficiency/architecture, not absolute SOTA.
- Uses **subgoal decomposition**, i.e. it manufactures its own intermediate structure rather than
  being handed a premise set — an orthogonal strategy to SCMD's.

## Added 2026-12-23 (tokens-per-parameter pass)

For `doc/tokens-per-parameter-literature-2026-12.md`: neither V2 model is a Lean-pretrained model —
the 671B is SFT+RL on a general base, and the 7B is distilled into V1.5's base.

> "We perform supervised fine-tuning on DeepSeek-V3-Base-671B (DeepSeek-AI, 2024) using a constant
> learning rate of 5e-6 within a context window of 16,384 tokens." — §2.3, Training Details

> "We extend the maximum context length of DeepSeek-Prover-V1.5-Base-7B" — §2.3, distillation

The paper states no token count for its Lean SFT corpus (non-CoT expert-iteration data plus
cold-start CoT data), so no Lean tokens/parameter figure is derivable from it.
