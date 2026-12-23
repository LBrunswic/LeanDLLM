# bi2024deepseekllm — DeepSeek LLM: Scaling Open-Source Language Models with Longtermism

Xiao Bi, Deli Chen, Guanting Chen, et al. (DeepSeek-AI) · arXiv preprint 2024 · arXiv:2401.02954 ·
fetched 2026-12-23 · `pdf/2401.02954.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, data-quality dependence of the ratio** — §3's
  scaling-law study is the evidence that the compute-optimal allocation is not universal: the model
  exponent `a` rises from 0.450 to 0.578 as data quality improves, i.e. **higher-quality data
  favours larger models per token** (a lower optimal tokens-per-parameter ratio at scale). Relevant
  to whether a curated formal corpus such as Lean behaves like web text.
- **Model-scale accounting** — replaces `6N` by non-embedding FLOPs/token `M` (attention included,
  vocabulary excluded), noting that `6N₁` and `6N₂` err by up to 50% at small scale — the scale
  SCMD sits at.
- **Practice** — DeepSeek LLM 7B and 67B were trained on 2T tokens.

## Verified quotes

> "we discovered that the scaling laws derived from different datasets show significant
> differences. This suggests that choice of dataset remarkably affects the scaling behavior,
> indicating that caution should be exercised when generalizing scaling laws across datasets." — §1

> "We collect 2 trillion tokens for pre-training, primarily in Chinese and English." — §1

> "found that the data quality significantly influences the optimal model/data scalingup allocation
> strategy. The higher the data quality, the more the increased compute budget should be allocated
> to model scaling. This implies that high-quality data can drive the training of larger models
> given the same data scale." — §3, introduction to the section

("scalingup" is sic — a line-break hyphen in the PDF.)

> "we introduced a new model scale representation: non-embedding FLOPs/token" — §3.2

> "The results indicate that both 6 𝑁1 and 6 𝑁2 either overestimate or underestimate the
> computational cost in models of different scales. This discrepancy is particularly pronounced in
> small-scale models, with differences reaching up to 50%." — §3.2

> "as data quality improves, the model scaling exponent 𝑎 gradually increases, while the data scaling
> exponent 𝑏 decreases, which suggests that the increased compute budget should be allocated more to
> the model instead of the data." — §3.3

> "the quality of OpenWebText2 even surpasses the current in-house data, due to its smaller scale
> which allows for more meticulous processing." — §3.3

**Formulas and Table 4, transcribed from the PDF (not checked quotes):**
- Eq. (2): `6N₁ = 72·n_layer·d²`, `6N₂ = 72·n_layer·d² + 6·n_vocab·d`,
  `M = 72·n_layer·d² + 12·n_layer·d·l_seq`; compute `C = M·D`.
- Eq. (4): `M_opt = 0.1715 · C^0.5243`, `D_opt = 5.8316 · C^0.4757` (IsoFLOP fit, budgets 1e17–3e20).
- Table 4 (`a` in `N_opt(M_opt) ∝ C^a`, `b` in `D_opt ∝ C^b`): OpenAI/OpenWebText2 0.73/0.27;
  Chinchilla/MassiveText 0.49/0.51; DeepSeek early data 0.450/0.550; current data 0.524/0.476;
  OpenWebText2 0.578/0.422.

**Derived [d] — the implied ratio from Eq. (4).** `D_opt / M_opt = (5.8316/0.1715) · C^(0.4757−0.5243)
= 34.0 · C^−0.0486` tokens per (FLOP/token). With `M ≈ 6N` (ignoring the attention term), tokens per
parameter ≈ `6 × 34.0 · C^−0.0486`: ≈ 21.8 at `C = 1e20`, ≈ 14 at `C = 1e24`. So on DeepSeek's
current data the compute-optimal ratio is Chinchilla-like and *slowly falling* with compute;
on its higher-quality OpenWebText2 it falls faster (`a − b = 0.156`).
**Practice [d]:** 2T tokens / 7B ≈ 286 tokens/parameter; 2T / 67B ≈ 30.

## Caveats
- **Scale:** IsoFLOP budgets 1e17–3e20 FLOPs, extrapolated ~1000× to the 7B/67B models; Chinese and
  English web/code/books, decoder-only AR, single-epoch on the main data.
- **The OpenWebText2 arm may be repeated data.** `porian2024resolving` §5.1 conjectures that the
  larger exponent "might be due to repeating training data", given that dataset's size and the
  compute used — so the data-quality reading is contested by the one group that re-ran the same
  dataset and got `a ≈ 0.52`.
- "Data quality" is an in-house assessment, not a defined metric; the paper's own explanation
  ("logical clarity and less predictive difficulty") is labelled speculation (§3.3).
- `M` is in FLOPs/token, so the paper's ratio is not directly tokens per parameter; the `≈ 6N`
  conversion above drops the attention term, which matters most at small width and long context.
