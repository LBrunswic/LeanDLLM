# touvron2023llama — LLaMA: Open and Efficient Foundation Language Models

Hugo Touvron, Thibaut Lavril, Gautier Izacard, Xavier Martinet, Marie-Anne Lachaux, Timothée
Lacroix, Baptiste Rozière, Naman Goyal, Eric Hambro, Faisal Azhar, Aurelien Rodriguez, Armand Joulin,
Edouard Grave, Guillaume Lample (Meta AI)
arXiv preprint (2023) · arXiv:2302.13971 · fetched 2026-12-23 · `pdf/2302.13971.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md` — "practice" table.** The first widely cited
  open model family to train deliberately past Chinchilla-optimal, with the inference-budget argument
  stated explicitly; and one of the few production reports that gives **per-source epoch counts**,
  i.e. how much repetition a frontier lab tolerated on its highest-quality data.

## Verified quotes

> "this objective disregards the inference budget, which becomes critical when serving a language
> model at scale." — §1

> "a smaller one trained longer will ultimately be cheaper at inference. For instance, although
> Hoffmann et al. (2022) recommends training a 10B model on 200B tokens, we find that the performance
> of a 7B model continues to improve even after 1T tokens." — §1

> "LLaMA-33B and LLaMA65B were trained on 1.4T tokens. The smaller models were trained on 1.0T
> tokens." — Figure 1

> "Overall, our entire training dataset contains roughly 1.4T tokens after tokenization. For most of
> our training data, each token is used only once during training, with the exception of the
> Wikipedia and Books domains, over which we perform approximately two epochs." — §2.1

**Transcribed from Table 2** (not a checked quote): parameters 6.7B, 13.0B, 32.5B, 65.2B; tokens
1.0T, 1.0T, 1.4T, 1.4T. Tokens per parameter **[d]**: 149, 77, 43, 21.5.

**Transcribed from Table 1** (sampling proportion · epochs over the subset at 1.4T tokens):
CommonCrawl 67.0% · 1.10; C4 15.0% · 1.06; Github 4.5% · 0.64; Wikipedia 4.5% · 2.45; Books 4.5% ·
2.23; ArXiv 2.5% · 1.06; StackExchange 2.0% · 1.03. The highest repetition in the mix is **~2.5
epochs**, on the smallest high-quality sources; code (Github) was *under* one epoch.

## Caveats
- The 65B model at 21.5 tokens/param is Chinchilla-optimal to within rounding; the over-training is
  concentrated in the small models (7B at ~149).
- Epoch figures are per source within a mixture whose total is ~1.4T unique-ish tokens; they bound
  how much repetition the authors chose, not how much would have hurt.
- **Scale:** decoder-only AR, 6.7B–65.2B, natural language + public code. No formal mathematics.
