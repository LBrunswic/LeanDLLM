# sardana2024beyond — Beyond Chinchilla-Optimal: Accounting for Inference in Language Model Scaling Laws

Nikhil Sardana, Jacob Portes, Sasha Doubov, Jonathan Frankle (Databricks MosaicML)
ICML 2024 (PMLR 235) · arXiv:2401.00448 · fetched 2026-12-23 · `pdf/2401.00448.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md` — the inference-aware regime.** The source for
  "practitioners expecting large inference demand should train smaller and longer than
  Chinchilla-optimal", and the only controlled sweep in the report that runs a fixed model size out
  to **10,000 tokens per parameter** without finding a saturation point.
- The report's "practice band": it explains *why* production models (Llama, Qwen, SmolLM) sit at
  hundreds to thousands of tokens per parameter — the objective is total (train + inference) cost,
  not training compute alone.

## Verified quotes

> "find that LLM researchers expecting reasonably large inference demand (~1B requests) should train
> models smaller and longer than Chinchilla-optimal." — Abstract

> "we train 47 models of varying sizes and parameter counts to validate our formula and find that
> model quality continues to improve as we scale tokens per parameter to extreme ranges (up to
> 10,000)." — Abstract

> "In inference-heavy regimes, our modification predicts that it is optimal to train a model far
> smaller and longer than Chinchilla predicts, up to thousands of tokens per parameter." — §1

> "Our models range from 150M to 6B parameters, and our data budgets from 10 to 10,000 tokens per
> parameter. Due to resource constraints, we could not complete a full sweep for all model sizes
> (e.g. we train our 2.5B model up to 500 tokens/parameter)." — §3

> "Although it takes exponentially more tokens to reduce loss at large ratios, loss does not plateau
> as we scale to 10,000 tokens per parameter for our 150M model. For models larger than 150M, we
> only test up to a maximum of 1,000 tokens per parameter due to resource constraints" — §4

> "Our results also confirm that training at low (< 20) token-per-parameter ratios is less
> computationally efficient, in line with the results from the Chinchilla paper." — §4

> "developing scaling laws only from data collected at typical token/parameter ratios overestimates
> the impact of additional tokens at these extreme ranges." — Abstract

> "For all experiments, we train for only a single epoch and do not repeat data." — §3

> "Other related work includes Muennighoff et al. (2023), which adapts the Chinchilla scaling laws for
> the data-constrained regime, where we have to repeat training tokens." — §1

## Caveats
- **Every point is single-epoch, unique data.** Its 10,000 tokens/param are 10,000 *fresh* tokens
  per parameter. Applied to a domain with a fixed unique corpus (Lean), it says nothing about how far
  past a few epochs one may go — that is `muennighoff2023scaling`'s question, not this paper's. As a
  rule for "the largest model one can pretrain on U unique tokens", it is a *lower* band: N = U/M
  with M in the hundreds to thousands gives very small models.
- Its prescription depends on an assumed inference demand (requests × tokens). There is no single
  ratio; the paper gives a family indexed by demand. The report uses it only to justify a band.
- The ablation finding (fits from typical ratios *overestimate* the value of extra tokens at extreme
  ratios) means the Chinchilla form is optimistic out there; loss still falls, but more slowly than
  the fit says.
- **Scale:** MPT decoder-only AR, 150M–6B parameters, web text + code, a 4-page workshop-length
  main body. Nothing about masked diffusion, encoder-decoders or formal languages.
