# yang2020sublayer — On the Sub-layer Functionalities of Transformer Decoder

Yilin Yang, Longyue Wang, Shuming Shi, Prasad Tadepalli, Stefan Lee, Zhaopeng Tu
Findings of EMNLP 2020 · arXiv:2010.02648 · fetched 2026-08-03 · `pdf/2010.02648.pdf`

## Substantiates
- **whitepaper §5.1/§5.2 — cross-attention design in a from-scratch encoder-decoder.** The only
  source in the library that measures which decoder sub-layer is load-bearing, layer by layer, in a
  model trained from scratch. Its "Source Exploitation Module" (SEM) **is** the cross-attention
  block; its "Target Exploitation Module" (TEM) is decoder self-attention.
- **§5.2 the decoder MLP.** It removes the residual feed-forward module from *every* decoder layer
  and measures the cost — the single largest parameter line in SCMD's decoder.
- **§5.4** — the resulting speed-up, measured on both training and inference.

## Verified quotes

> "we demonstrate that the residual feed-forward module in each Transformer decoder layer can be
> dropped with minimal loss of performance - a significant reduction in computation and number of
> parameters, and consequently a significant boost to both training and inference speed."
> — Abstract

> "recent studies have shown that the boundary between the encoder and decoder is blurry, since some
> of the encoder functionalities can be substituted by the decoder cross-attention modules" — §1

> "SEM guides the representation evolution within NMT decoder" — §1, findings

> "Higher-layer SEMs accomplish the functionality of word alignment, while lower-layer ones
> construct the necessary contexts" — §1, findings

> "the trend of layer representations (i.e. IFM) is always led by that of SEM" — §3.1

> "this observation indicates TEMs do not significantly affect the" — §3.1

> "Surprisingly, Add-NormI contains a similar amount of, if not more, source (and target)
> information than Add-NormII , while the Feed-Forward curve deviates significantly from both. This
> indicates that the residual Feed-Forward operation may not affect the source (and target)
> information evolution, and one Add" — §3.3

> "We find the simplified model reaches comparable performance with only a minimal drop of 0.1-0.3
> BLEU on En-De and En-Fr, while observing 0.9 BLEU gains on En-Zh." — §3.3

> "we confirm a consistent boost of both training and inference speeds by approximately 11-14%."
> — §3.3

> "We could observe a more severe BLEU score drop with a more significant speed boosting under Big
> setting." — Appendix

## Caveats
- **Autoregressive NMT (WMT En-De, En-Fr, En-Zh), Transformer base (62.9M) and big (213.9M),
  trained from scratch, three runs averaged.** Not masked diffusion; the decoder reads a prefix, so
  "TEM" (self-attention over the prefix) is doing a job SCMD's bidirectional decoder self-attention
  does *not* do — SCMD's decoder self-attention operates over a partially-masked canvas where the
  unmasked context is the only signal about the rest of the proof. **The null result for decoder
  self-attention is the least transferable claim in the paper.**
- **The FFN-removal result gets worse with scale**: the Big setting shows "a more severe BLEU score
  drop", which the authors attribute to holding the training schedule fixed while cutting
  parameters. SCMD would be cutting ~4.7M per decoder layer at `main-150M`; a re-tuned schedule is
  part of the experiment, not an optional extra.
- **"Comparable" is 0.1–0.3 BLEU on two of three languages and +0.9 on the third**, single metric,
  three seeds. It is a well-run negative result, not a proof that the FFN is useless.
- **Probing is correlational.** The information-evolution curves motivate the ablation; only the
  ablation is causal, and only for the FFN.

## What it settles for SCMD
**Cross-attention is the decoder's load-bearing sub-layer, and it is the one SCMD has never sized.**
The probe says the layer-to-layer trajectory of the decoder is *led* by the cross-attention block,
that decoder self-attention barely moves it, and that the decoder FFN — the largest parameter line —
can be removed for 0.1–0.3 BLEU and 11–14% of both training and inference time.

For P4 this is a concrete, cheap, parameter-freeing experiment: **cut the decoder FFN, spend the
budget on decoder depth or on cross-attention width.** At `main-150M`, 8 decoder layers × 4.72M FFN
parameters is ~37.8M — 26% of the model — and the arithmetic in `notes/warner2024modernbert.md`
already says SCMD's FFN allocation is the outlier among from-scratch bidirectional recipes.

The layer-wise finding is the second half: **lower cross-attention layers build context and upper
ones do alignment.** If SCMD ever considers layer-sparse cross-attention (`dejong2023fido`, held —
which removes it from *lower* layers), this says that is the wrong end to cut for a model whose
"alignment" job is selecting which of 64 premises to cite.
