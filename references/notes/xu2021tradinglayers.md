# xu2021tradinglayers — Probing Word Translations in the Transformer and Trading Decoder for Encoder Layers

Hongfei Xu, Josef van Genabith, Qiuhui Liu, Deyi Xiong
arXiv:2003.09586 (v2, 2021) · fetched 2026-08-03 · `pdf/2003.09586.pdf`

## Substantiates
- **whitepaper §5.2 — the depth split between two stacks, measured as a *quality* curve rather
  than a speed one.** `kasai2021deepshallow` asks whether a 1-layer decoder is fast; this asks
  whether trading decoder layers for encoder layers at *constant total depth* helps or hurts, and
  reports the whole 6-6 → 11-1 sweep in one table.
- **§5.1 — what the encoder is actually doing.** Its probe finds word translation already happening
  in the encoder and in the input embeddings, which is the mechanism behind
  `tay2022scale`'s `32EL` row and behind SCMD's premise encoder being asked to do selection work.

## Verified quotes

> "translation already happens progressively in encoder layers and even in the input embeddings.
> More surprisingly, we find that some of the lower decoder layers do not actually do that much
> decoding." — Abstract

> "we can increase speed by up to a factor 2.3 with small gains in translation quality, while an
> 18-4 deep encoder configuration boosts translation quality by +1.42 BLEU (En-De) at a speed-up of
> 1.4." — Abstract

> "This suggests that there might be more" — §4.1

> "layers in the decoder than in the encoder, which means that it might be easier to compress the
> decoder than the encoder, and further we conjecture that simply removing some decoder layers
> while adding the same number of encoder layers may even improve the translation" — §4.1

> "while the acceleration of trading decoder layers for encoder layers in training is small, in
> decoding it is significant" — §4.2

### Table 4 — WMT14 En-De, the whole trade at constant total depth (24 layers of context: base geometry)

| Enc | Dec | BLEU | Params | Decode (/s) | speed-up |
|---|---|---|---|---|---|
| 6 | 6 | 27.96 | 62.37M | 44 | 1.00 |
| 7 | 5 | 28.07 | 61.32M | 38 | 1.16 |
| **8** | **4** | **28.61** | 60.27M | 31 | 1.42 |
| 9 | 3 | 28.53 | 59.22M | 25 | 1.76 |
| 10 | 2 | 28.47 | 58.17M | 19 | 2.32 |
| **11** | **1** | **27.02** | 57.12M | 13 | 3.38 |
| 18 | 4 | **29.38** | 91.77M | 32 | 1.38 |

The curve is not monotone. It rises to `8-4` (+0.65 BLEU over `6-6`), stays flat through `10-2`,
and then **falls off a cliff at `11-1` (−0.94 BLEU against `6-6`, −1.59 against `8-4`)**. The paper's
own headline configuration keeps **four** decoder layers and spends the savings on 18 encoder layers.

## Caveats
- **Autoregressive NMT, WMT14 En-De, base geometry, single pass.** Same objection as
  `tay2022scale` and `kasai2021deepshallow`: the decoder reads a prefix. SCMD's decoder does not.
  Read this table with `kasai2021deepshallow`'s NAR result attached — the `11-1` collapse here is
  the AR-side warning, and the NAR side collapses earlier.
- **A single seed and a single dataset for Table 4.** The 0.65-point `6-6` → `8-4` gain is inside
  the range other papers report as seed noise (`portes2023mosaicbert` runs 5 seeds precisely
  because of this); the 1.59-point `8-4` → `11-1` drop is not.
- **These are not iso-parameter rows.** Encoder layers are cheaper than decoder layers (no
  cross-attention block), so trading 1-for-1 *reduces* parameters monotonically down the table —
  the `11-1` model is 5.25M smaller than `6-6`. The 18-4 row is the only one that adds parameters.
- **Probing methodology, not causal.** The "lower decoder layers do not do much decoding" claim
  comes from projecting frozen intermediate representations through the trained output classifier.
  It licenses the architecture experiment, which is the part that stands on its own.

## What it settles for SCMD
**The trade is real but it has an interior optimum, and the optimum keeps a substantial decoder.**
SCMD's current split is 4+6 (pilot) and 6+8 (main) — decoder-heavier than every configuration in
this table. Moving toward `8-4`-style allocation is what the AR literature recommends; moving all
the way to `32EL`/`12-1` is what this table says breaks even in AR and what
`kasai2021deepshallow` says breaks *earlier* under parallel decoding.

Combined with `kasai2021deepshallow` and `wang2019deeptransformer`, the safe reading for P4 is:
**add encoder layers; do not remove decoder layers to pay for them.** SCMD's data-constrained
regime makes added depth cheap in tokens and expensive only in wall clock, which is the trade the
21.5-hour pilot budget is there to price.
