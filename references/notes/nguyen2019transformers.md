# nguyen2019transformers — Transformers without Tears: Improving the Normalization of Self-Attention

Toan Q. Nguyen, Julian Salazar
IWSLT 2019 · arXiv:1910.05895 · fetched 2026-08-03 · `pdf/1910.05895.pdf`

## Substantiates
- **whitepaper §5.2 — "LayerNorm, pre-norm", in the low-resource regime.** Encoder-decoders of
  **5.99M–8.09M parameters** trained from scratch on 100k–200k sentence pairs, i.e. the smallest
  and most data-starved setting anywhere in Tier G.1, and the closest in *spirit* to SCMD's
  31.6M-token corpus. It is also the only source that runs the *same* normalisation comparison at
  low and high resource and gets **opposite answers**.
- **`references/DISCREPANCIES.md` G-2 — the standing correction.** The audit found
  `henry2020qknorm` quoting *"each technique contributes about 0.3 BLEU for an average improvement
  of 1.1 BLEU"* as QK-Norm's own result when it is a §2 *Background* description of **this paper**.
  The sentence is quoted below from its actual source, which closes the provenance.

## Verified quotes

> "First, we show that pre-norm residual connections (P RE N ORM) and smaller initializations
> enable warmup-free, validation-based training with large learning rates." — Abstract

> "On five low-resource translation pairs from TED Talks-based corpora, these changes always
> converge, giving an average +1.1 BLEU over state-of-the-art bilingual baselines and a new 32.8
> BLEU on IWSLT '15 English-Vietnamese." — Abstract

> "Surprisingly, in the high-resource setting (WMT '14 English-German), S CALE N ORM and F IX N ORM
> remain competitive but P RE N ORM degrades performance." — Abstract

> "Upon aggregating all changes, our final model with S CALE N ORM and F IX N ORM improves over our
> strong baseline with P OST N ORM on all tasks by an average of +1.1 BLEU (p < 0.01), with each
> change contributing an average of at least +0.3 BLEU." — §3.2

> "In our implementation, training with S CALE N ORM is around 5% faster than with L AYER N ORM,
> similar to the speedups on NMT observed by Zhang and Sennrich (2019)'s RMSN ORM (which can be
> viewed as S CALE N ORM with per-unit scales; see Section 4.2)." — §3.2

> "In Table 6, S CALE N ORM and F IX N ORM achieve equal or better results than L AYER N ORM. Since
> S CALE N ORM is also faster, we recommend using both as drop-in replacements for L AYER N ORM in
> all settings. Surprisingly, in this task P OST N ORM works notably better than P RE N ORM; one
> observes similar behavior in Wang et al. (2019)." — §3.4

> "As seen in Table 5, P OST N ORM often fails without warmup even with 5 or 6 layers. Even at 4
> layers, one achieves a subpar result compared to P RE N ORM. This reaffirms Section 3.1 in showing
> that P RE N ORM is more stable than P OST N ORM under different settings." — §3.3

> "With default initialization, P OST N ORM fails to converge on this dataset even with a long warmup
> of 16k steps, only reaching 5.76 BLEU." — §3.1

### Table 6 — WMT '14 En→De (Transformer base, ~65M), tokenized BLEU on newstest2014

| configuration | BLEU |
|---|---|
| PreNorm + LayerNorm | 26.83 |
| PreNorm + FixNorm + ScaleNorm | 27.07 |
| **PostNorm + LayerNorm** | **27.58** |
| PostNorm + FixNorm + ScaleNorm | 27.57 |

### Table 5 — dev BLEU on en→vi with NO warmup, by layer count

| | 4 layers | 5 layers | 6 layers |
|---|---|---|---|
| PostNorm | 18.31 | fails | fails |
| **PreNorm** | **28.33** | **28.13** | **28.32** |

## What it settles, and what it costs SCMD to know

1. **The `henry2020qknorm` misattribution is fully resolved.** The +1.1 BLEU / ≥+0.3-per-change
   figure belongs here, to the PreNorm→FixNorm→ScaleNorm ladder on five low-resource pairs. It was
   never a QK-Norm result, and it never was a Transformer-base result either — it is 6–8M-parameter
   models on ≤200k sentence pairs. **The standing finding stands: nothing in the library isolates
   QK-Norm's effect.**
2. **`ScaleNorm ≈ LayerNorm` is a third independent confirmation of question (a)** — ±0.24 BLEU
   at 65M, ~5% faster — alongside `zhang2019rmsnorm` (which the paper itself identifies as
   ScaleNorm with per-unit scales), `geiping2023cramming` and `warner2024modernbert`.
3. **Pre-norm's cost is a real number, and it is not zero: −0.75 BLEU** (26.83 vs 27.58) in the
   *high-resource* arm. Its benefit is that it is the only configuration that trains at all without
   warmup past 4 layers, and the only one robust to initialisation. **SCMD is in the low-resource
   arm, where pre-norm is +0.27 and post-norm is the fragile one**, so the spec line is right — but
   it is right for a reason (stability under a small corpus and a large LR) that P4 should keep in
   mind if it ever considers post-norm for the extra 0.75.

## Caveats
- **NMT BLEU on 6–8M-parameter models, causal decoder, single-pass.** The absolute effects do not
  transfer; the *direction reversals* between compute regimes are what makes the paper worth
  holding, and they are the same phenomenon `tay2022scale` reports for depth.
- **The high-resource arm is a single fairseq Transformer-base run per cell**, no seeds, so
  −0.75 BLEU is one measurement.
- **SmallInit is confounded with the norm comparison** in §3.1: PostNorm is only rescued by a
  √(2/5) ≈ 0.63 scaling on the attention weights, and all later experiments use SmallInit for both
  arms. Any "PostNorm works" reading must carry that initialisation with it.
- Warmup-free training is agent D's territory. What is claimed here is only that **pre-norm is what
  makes it possible**, which is an architecture fact about where the LayerNorm sits.
