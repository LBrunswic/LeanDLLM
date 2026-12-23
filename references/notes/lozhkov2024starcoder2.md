# lozhkov2024starcoder2 — StarCoder 2 and The Stack v2: The Next Generation

Anton Lozhkov, Raymond Li, Loubna Ben Allal, Federico Cassano, … Leandro von Werra, Harm de Vries
(BigCode: Hugging Face · ServiceNow Research · Nvidia · et al.) · arXiv:2402.19173 (v1, under review
at TMLR) · fetched 2026-12-23 · `pdf/2402.19173.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, the "practice" section, code models.** The
  one open code model whose report states *unique* tokens, tokens trained and epochs per size, and
  which chose its epoch count by citing `muennighoff2023scaling`. That makes it the cleanest
  practice data point for "a data-constrained domain corpus repeated ~4–5×".

## Verified quotes

> "With this new training set of 900B+ unique tokens, 4× larger than the first StarCoder dataset, we
> develop the next generation of StarCoder models. We train Code LLMs with 3B, 7B, and 15B parameters
> using a two-stage training process" — §1

> "We ensure that the training process does not exceed more than 5 epochs over the dataset
> (Muennighoff et al., 2023). However, we push … the number of training tokens far beyond the
> compute-optimal number suggested by Chinchilla (Harm's law; de Vries, 2023) and train relatively
> small models within the range of 3.3 to 4.3 trillion tokens." — §1

> "Following Muennighoff et al. (2023), we repeat data for around four to five epochs." — §6.3

> "For the 3B, we use the-stack-v2-train-smol and exclude OpenWebMath, Wikipedia, and Arxiv from the
> extra data sources in §2. This leads to a dataset of 622B+ unique tokens. For the 7B, we include
> OpenWebMath, Wikipedia, and Arxiv, leading to a slightly larger dataset of 658B+ unique tokens. For
> the 15B, we include the-stack-v2-train-full dataset and all extra data sources listed in §2,
> resulting in a dataset with 913B+ unique tokens." — §4, data composition per model size

**Table 7 (transcribed, not a checked quote — table cells):** base-model training, before the 200B-token
long-context stage.

| model | n tokens | n epochs | unique tokens (§4) | tokens / param **[d]** | unique tokens / param **[d]** |
|---|---|---|---|---|---|
| StarCoder2-3B | 3.1T | 4.98 | 622B | ~1,030 | ~207 |
| StarCoder2-7B | 3.5T | 5.31 | 658B | ~500 | ~94 |
| StarCoder2-15B | 4.1T | 4.49 | 913B | ~273 | ~61 |

`n tokens / unique tokens` re-derives the epoch column to within rounding (3.1/0.622 = 4.98; 3.5/0.658
= 5.32; 4.1/0.913 = 4.49), which is the consistency check that the 622/658/913 figures are the
per-size training sets. The abstract's "3.3 to 4.3 trillion" is Table 7's 3.1–4.1T **plus** the
200B-token long-context stage ("We further pre-trained each model for long-context on 200B tokens",
§6.3). Parameter counts are the nominal 3B/7B/15B.

**Formal mathematics share.** The only Lean source named in the paper is a fine-tuning-scale extra:

> "We also include proofsteps-lean, which was extracted from mathlib 4 (mathlib Community, 2020), and
> proofsteps-isabelle, which was built on top of the PISA dataset (Jiang et al., 2021). Proofsteps-lean
> contains over 3k examples, while proofsteps-isabelle contains over 250k examples." — §2.7

The paper does not state whether Lean is among the 619 Software Heritage languages, nor a Lean token
count; `Lean` occurs in the text only in the proofsteps passage and the mathlib citation.

## Caveats
- **Scale line:** 3B–15B decoder-only AR, 3.1–4.1T tokens, ~0.6–0.9T unique tokens. Lean is a
  negligible fraction (thousands of examples against ~10^12 tokens).
- The epoch cap is a *choice justified by citation* of `muennighoff2023scaling`, not a measurement in
  this paper; no ablation over epoch count is reported.
- Tokens/param uses nominal sizes; it is a practice figure, not a fitted optimum. The 3B's ~1,030
  tokens/param shows that practice over-trains small models far past Chinchilla even under a unique-data
  cap — the cap binds through epochs (~5), not through model size.
- Unrefereed at fetch (v1 "Under review as submission to TMLR").
