# zhang2024tinyllama — TinyLlama: An Open-Source Small Language Model

Peiyuan Zhang, Guangtao Zeng, Tianduo Wang, Wei Lu (Singapore University of Technology and Design)
arXiv preprint, 2024 · arXiv:2401.02385 · fetched 2026-12-23 · `pdf/2401.02385.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, Practice** — the first deliberate small-model
  over-training run with an **explicit unique/presented split**: 1.1B parameters, ~950B unique
  tokens, ~3 epochs, 3T presented — **~2,700 presented tokens/param, ~860 unique tokens/param [d]**.

## Verified quotes

> "We present TinyLlama, a compact 1.1B language model pretrained on around 1 trillion tokens for up
> to 3 epochs" — Abstract

> "After merging these two datasets, we obtained a combined total of approximately 950 billion tokens
> for pre-training, processed using the Llama tokenizer" — §2.1

> "TinyLlama is then trained on these tokens across approximately three epochs, cumulatively
> processing 3 trillion tokens." — §2.1

> "this work focuses on exploring the behavior of smaller models when trained with a significantly
> larger number of tokens than what is suggested by the scaling law (Hoffmann et al., 2022)." — §1

> "Our latest model, TinyLlama v1.1, is only trained for 2 trillion tokens." — §1 (footnote)

> "We reduced the total number of pre-training tokens from 3 trillion to 2 trillion." — §5 (v1.1)

## Caveats
- ~3 epochs over ~950B unique tokens sits inside Muennighoff's "up to ~4 epochs ≈ fresh" window, so
  this run is consistent with, not a test of, the data-constrained rule.
- The data are SlimPajama (natural language) plus StarCoder code; no formal-math corpus.
- Scale: 1.1B, decoder-only AR, Llama-2 architecture and tokenizer.
