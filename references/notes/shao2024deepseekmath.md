# shao2024deepseekmath — DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models

Zhihong Shao, Peiyi Wang, Qihao Zhu, Runxin Xu, Junxiao Song, Xiao Bi, Haowei Zhang, Mingchuan Zhang,
Y.K. Li, Y. Wu, Daya Guo (DeepSeek-AI · Tsinghua · Peking University) · arXiv:2402.03300 · fetched
2026-12-23 · `pdf/2402.03300.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, practice section, formal-math provers.** The
  base of DeepSeek-Prover V1 and V1.5. It fixes what a "Lean prover" of 2024 had actually seen in
  pretraining: a 7B model continued for **500B** tokens on top of a code model's 2T, of which the
  formal-code slice is the AlgebraicStack at 4%.
- Also a direct practice statement of the repetition penalty on small domain corpora (the "baseline
  corpora … repeated multiple rounds … plateau" quote below).

## Verified quotes

> "we introduce DeepSeekMath 7B, which continues pretraining DeepSeek-Coder-Base-v1.5 7B with 120B
> math-related tokens sourced from Common Crawl, together with natural language and code data." —
> Abstract

> "Our model is initialized with DeepSeek-Coder-Base-v1.5 7B" — §2.3

> "(Guo et al., 2024) and trained for 500B tokens. The distribution of the data is as follows: 56% is
> from the DeepSeekMath Corpus, 4% from AlgebraicStack, 10% from arXiv, 20% is Github code, and the
> remaining 10% is natural language data from Common Crawl in both English and Chinese." — §2.3

> "Proof-Pile-2 (Azerbayev et al., 2023): a mathematical corpus consisting of OpenWebMath,
> AlgebraicStack (10.3B tokens of mathematical code), and arXiv papers (28.0B tokens)." — §2.2

> "the baseline corpora are much smaller, and have already been repeated multiple rounds during
> training, with the resulting model performance quickly reaching a plateau." — §2.2

**[d] arithmetic.** AlgebraicStack presentations = 4% × 500B = 20B tokens over a 10.3B-token
corpus, i.e. ~1.9 passes. AlgebraicStack is *mathematical code in many languages*; this paper does
not break out a Lean share and the word "Lean" occurs in it only in the reference list. Total tokens
behind the 7B model: 2T (DeepSeek-Coder-v1.5's general-LLM continuation, `guo2024deepseekcoder` §5,
itself on top of DeepSeek-LLM-7B Base) + 500B here, i.e. ≥2.5T tokens **[d]** ≈ ≥360 tokens/param,
of which formal code is ≤20B presentations (≤0.8%) **[d]**. The paper's formal-maths evaluation is
**Isabelle** autoformalisation on miniF2F, not Lean.

## Caveats
- **Scale line:** 7B decoder-only AR; 500B continued-pretraining tokens; 120B-token web maths corpus;
  10.3B-token AlgebraicStack.
- No Lean token count is stated anywhere in the paper; any Lean figure for DeepSeekMath must come from
  the AlgebraicStack's own report (Azerbayev et al., Llemma), which is not in this library.
- The "≥2.5T" total relies on `guo2024deepseekcoder`'s §5 for the base and excludes DeepSeek-LLM-7B's
  own pretraining, which this paper does not state.
