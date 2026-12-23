# xin2024deepseekproverv15 — DeepSeek-Prover-V1.5: Harnessing Proof Assistant Feedback for Reinforcement Learning and Monte-Carlo Tree Search

Huajian Xin, Z.Z. Ren, Junxiao Song, Zhihong Shao, Wanjia Zhao, Haocheng Wang, Bo Liu, Liyue Zhang,
Xuan Lu, Qiushi Du, Wenjun Gao, Qihao Zhu, Dejian Yang, Zhibin Gou, Z.F. Wu, Fuli Luo, Chong Ruan
(DeepSeek-AI) · arXiv:2408.08152 · fetched 2026-12-23 · `pdf/2408.08152.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, practice section, Lean provers.** The
  clearest stated budget for Lean-specific training in an open prover: a 7B model, a further
  pretraining stage on formal-language data **whose size the paper does not state**, then **9B
  tokens** of SFT over **9,645k** Lean sequences. Its base, `DeepSeek-Prover-V1.5-Base`, is also what
  DeepSeek-Prover-V2-7B is distilled from (`ren2025deepseekproverv2`).

## Verified quotes

> "Pre-trained on DeepSeekMath-Base with specialization in formal mathematical languages, the model
> undergoes supervised fine-tuning using an enhanced formal theorem proving dataset derived from
> DeepSeek-Prover-V1." — Abstract

> "we further pre-train our base model (Shao et al., 2024). This refinement involved training on
> high-quality datasets that include both code and natural language mathematical content. We
> specifically focused on formal languages widely used in proof assistants, such as Lean, Isabelle,
> and Metamath." — §2.1

> "This dataset includes synthetic proof code derived from a wide range of formal theorems. These
> theorems are sourced from various projects, such as the standard Lean 4 math library Mathlib4
> (Mathlib Community, 2020), synthetic theorems from DeepSeek-Prover-V1 (Xin et al., 2024) and Lean
> Workbook (Ying et al., 2024), and validation sets from the miniF2F (Zheng et al., 2022) and ProofNet
> (Azerbayev et al., 2023) benchmarks." — §2.2, Data Curation

> "The resulting proof dataset consists of 9,645k sequences." — §2.2

> "We conduct supervised fine-tuning based on the pre-trained model and train for 9B tokens, using a
> batch size of 2,048 and a constant learning rate of 1e-4." — §2.2, Training Setting

> "We present DeepSeek-Prover-V1.5, a language model with 7 billion parameters" — §5

**What is not stated.** §2.1 gives no token count, epoch count or Lean share for the further
pretraining stage. The SFT corpus sources (Data Curation) are Mathlib4, synthetic theorems from
DeepSeek-Prover-V1 and Lean Workbook, and miniF2F/ProofNet validation sets, expanded by expert
iteration; no unique-token count is given for the 9,645k sequences, so the SFT epoch count is not
derivable.

**[d]** Lean SFT tokens / parameter = 9B / 7B ≈ 1.3. The model's total pretraining exposure is
inherited from `shao2024deepseekmath` (≥2.5T tokens **[d]**), so Lean is well under 1% of what the
model has seen even counting all 9B SFT tokens as Lean.

## Caveats
- **Scale line:** 7B decoder-only AR, DeepSeekMath-Base initialisation; Lean-specific data is
  SFT-scale (9B tokens) plus an unsized continued-pretraining stage.
- The 9,645k sequences are mostly *synthetic* (autoformalised statements + model-generated proofs
  from expert iteration), not human-written public Lean — so they say nothing about how much public
  Lean code existed.
