# xiao2019sharedattention — Sharing Attention Weights for Fast Transformer

Tong Xiao, Yinqiao Li, Jingbo Zhu, Zhengtao Yu, Tongran Liu
IJCAI 2019 · arXiv:1906.11024 · fetched 2026-08-03 · `pdf/1906.11024.pdf`

## Substantiates
- **whitepaper §5.2/§5.4 — cross-attention *frequency*.** The one measurement of "how often does
  the decoder actually need to recompute its attention over the encoder memory", run as a
  controlled sweep with the self-attention and cross-attention sharing rates varied independently.
- **§5.4** — it also shares the encoder-produced value tensor `V` across decoder layers, which is
  the FiD-style memory SCMD's 5,248 encoder positions produce.

## Verified quotes

> "we observe that the attention model shares a similar distribution among layers in weighting
> different positions of the sequence" — §1

> "We propose a method to share attention weights in adjacent layers" — §1

> "Experimental results on ten WMT and NIST OpenMT tasks show an average of 1.3X speed-up with
> almost no decrease in BLEU." — §1

> "The idea is that we just compute the weight matrix once and reuse it for upper-level layers."
> — §3

> "In encoder-decoder attention, keys and values are from the" — §3.1

> "we see that the system prefers a smaller" — §4.2

> "for self-attention than the encoder-decoder counterpart. This is reasonable because the
> encoder-decoder attention captures the correspondence of two languages and needs more states in
> modeling than a single language." — §4.2

> "Table 4 shows that sharing the context contributes half of the speed improvement. This agrees
> with our design that weight sharing is more beneficial to the decoder because attention is heavier
> on the decoder side." — §4.2

### Table 3 — WMT14 En-De, uniform sharing (the row SCMD should read)

| model | BLEU | ΔBLEU | speed | Δspeed |
|---|---|---|---|---|
| baseline (6 decoder layers, attention recomputed every layer) | 27.52 | — | 1.03K tok/s | — |
| **SAN, uniform `{π_i}`** — self-attention shared over all 6, **cross-attention recomputed only every 3 layers** | **27.58** | **+0.06** | 1.43K | **+38.83%** |
| SAN, learned policy θ = 0.30/0.50 | 27.69 | +0.17 | 1.44K | +39.81% |
| SAN, learned policy θ = 0.30/0.40 | 26.89 | −0.63 | 1.55K | +50.26% |

Recomputing cross-attention twice in a 6-layer decoder instead of six times is **+0.06 BLEU and
+38.8% throughput**. Push the sharing further (θ = 0.30/0.40) and it costs 0.63 BLEU for another
11 points of speed — the trade has an interior optimum, and it is not at the aggressive end.

## Caveats
- **Autoregressive NMT, Transformer base, ten WMT/NIST directions, single pass, 2019 kernels.** The
  speed figures are pre-FlashAttention and pre-`flex_attention`; the *quality* figures are what
  transfers, the throughput figures are not.
- **It shares the attention *weight matrix* `S`, not the projection parameters.** This is a
  compute-sharing result, not a parameter-sharing one — it saves FLOPs and leaves the model size
  unchanged. `takase2021sharing` and `reid2021subformer` cover the parameter axis.
- **The decoder is 6 layers and the source is one sentence.** SCMD's memory is 64 independently
  encoded slots of 80 positions with a block-diagonal structure; whether a cross-attention
  distribution over *that* is as layer-stable as one over a 25-token sentence is untested. The
  measured direction is "cross-attention needs *more* distinct states than self-attention", which is
  the conservative reading for SCMD.
- **Its own sensitivity table shows the aggressive setting losing 0.63 BLEU.** The headline is the
  1.3× average with a *tuned* per-task sharing rate, not a free lunch at a fixed rate.

## What it settles for SCMD
**Cross-attention frequency is a real, measured, cheap knob, and the safe setting is "every other
layer or every third", not "every layer" and not "once".** This is the closest thing the literature
has to an answer for SCMD's largest unsourced architecture line, and it is a *compute* answer rather
than a parameter one — which is the right shape, because at SCMD's geometry cross-attention is ~29%
of forward FLOPs (`dejong2023fido`, held) and the decoder runs 32–64 times per sample.

Two P4-actionable readings:
1. **Recomputing the cross-attention *distribution* only every k-th decoder layer is free at k = 3
   in MT.** For SCMD the equivalent saving lands on a `384 × 5,248` attention, i.e. the largest
   single matmul in the decoder. Worth a pilot ablation before the model is sized.
2. **The paper's own tuning says cross-attention tolerates *less* sharing than self-attention** —
   the same asymmetry `michel2019heads` and `yang2020sublayer` find from two other directions.
   Three independent measurements now say the same thing: in an encoder-decoder, the cross-attention
   path is where the capacity has to be.
