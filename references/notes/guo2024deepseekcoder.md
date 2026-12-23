# guo2024deepseekcoder — DeepSeek-Coder: When the Large Language Model Meets Programming - The Rise of Code Intelligence

Daya Guo, Qihao Zhu, Dejian Yang, Zhenda Xie, Kai Dong, Wentao Zhang, Guanting Chen, Xiao Bi, Y. Wu,
Y.K. Li, Fuli Luo, Yingfei Xiong, Wenfeng Liang (DeepSeek-AI · Peking University) · arXiv:2401.14196 ·
fetched 2026-12-23 · `pdf/2401.14196.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, practice section, code models** — one 2T-token
  budget shared by three sizes, and the **only report found that states a Lean share of a code
  pretraining corpus**: 0.52 GB of Lean, 0.07% of the source code.
- It is also the root of the DeepSeek prover lineage: DeepSeek-Coder-v1.5 7B → DeepSeekMath 7B
  (`shao2024deepseekmath`) → DeepSeek-Prover V1/V1.5 (`xin2024deepseekprover`,
  `xin2024deepseekproverv15`).

## Verified quotes

> "a range of open-source code models with sizes from 1.3B to 33B, trained from scratch on 2
> trillion tokens." — Abstract

> "The training dataset of DeepSeek-Coder is composed of 87% source code, 10% English code-related
> natural language corpus, and 3% code-unrelated Chinese natural language corpus." — §2

> "We provide the statistical summary of source code in Table 1, which includes a total of 87
> languages, detailing the disk size, number of files, and percentage for each language. The total
> data volume is 798 GB with 603 million files." — §2

> "we perform additional pre-training from the general language model DeepSeek-LLM-7B Base
> (DeepSeek-AI, 2024) on 2 trillion tokens, resulting in DeepSeek-Coder-v1.5 7B." — §5

**Table 1 (transcribed from the `pdftotext -layout` rendering, not a checked quote):** the Lean row
reads **Size 0.52 GB · Files 68 k · Prop. 0.07%**; the Total row reads 797.92 GB · 603,173 k · 100.00%.

**[d] tokens / parameter** at 2T tokens: 1.3B → ~1,540; 6.7B → ~300; 33B → ~61. **[d]** Lean seen:
the paper gives disk size, not tokens, and does not state epochs or unique tokens, so the Lean token
count is not derivable from the paper without assuming a bytes-per-token ratio and an epoch count. At
0.07% of the 87% code share of 2T tokens, the Lean *presentation* budget is ~1.2B tokens **[d]**
(0.0007 × 0.87 × 2T), which implies several passes over 0.52 GB — but the number of passes is not
stated.

## Caveats
- **Scale line:** 1.3B–33B decoder-only AR, 2T tokens, 87 languages; Lean 0.07% of source code.
- The paper reports neither unique tokens nor epochs, so it cannot be read as a data-constrained data
  point — only as "how small the Lean slice of a code corpus was in late 2023".
- The Lean 0.52 GB predates the 2024–26 growth of public Lean 4 code and likely mixes Lean 3/4; the
  paper does not say which.
