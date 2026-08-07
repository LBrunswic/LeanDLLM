# zhu2025hyperconnections — Hyper-Connections

Defa Zhu, Hongzhi Huang, Zihao Huang, Yutao Zeng, Yunyao Mao, Banggu Wu, Qiyang Min, Xun Zhou
ICLR 2025 · arXiv:2409.19606 (Sept 2024) · fetched 2026-08-07 · `pdf/2409.19606.pdf`

## Substantiates

- **whitepaper §5.2 — the residual connection itself as a design variable.** Every architecture
  entry in Tier G.1 varies what happens *inside* a block (norm placement, activation, head count,
  init). This is the first entry in the library that varies the **topology between blocks**, and it
  is the origin of the residual-stream-width line that `xie2025mhc` and DeepSeek-V4 later adopt.
- **§5.2 / R8 — training stability.** The paper's stability claim (no loss spikes in any dynamic-HC
  run over 500B tokens) is the same failure mode `[S16]`'s R8 clause watches for, argued from
  architecture rather than from clipping.
- **C2 and §2.3 — capacity per parameter.** HC buys quality without adding FFN or attention
  parameters, which is the axis a data-constrained model has left once depth and width are fixed.

## The mechanism, in one paragraph

A standard residual block computes `h ← h + F(h)`: one stream, one identity path. HC replaces the
single hidden vector with a **hyper hidden matrix** of `n` rows — the *expansion rate* — and makes
the connections learnable. Each layer reads a weighted combination of the `n` streams, writes its
output back across them, and mixes the streams with each other. **Static** HC (SHC) learns the
mixing matrix as a plain parameter; **dynamic** HC (DHC) predicts it from the input. Residual
connections are the `n = 1` special case: the paper shows Pre-Norm and Post-Norm are both
recoverable as particular `n = 1` hyper-connection matrices.

> "We present hyper-connections, a simple yet effective method that can serve as an
> alternative to residual connections." — Abstract

> "This approach specifically addresses common drawbacks observed in residual connection variants,
> such as the seesaw effect between gradient vanishing and representation collapse." — Abstract

## Verified quotes — the expansion-rate sweep

This is the load-bearing table for anyone choosing `n`. All arms trained on **500B tokens**.

> "We observe that with an expansion rate of n = 1, the performance of DHC is inferior to the
> baseline. However, for n > 1, DHC significantly outperforms the baseline, achieving superior
> results at n = 4, with the increase to n = 8 providing minimal additional benefits." — §4.1

**`n = 1` is worse than a plain residual connection.** That is the sentence to carry: the gain is
not "learnable connections are better", it is specifically the *width* of the residual stream, and a
cheap implementation that keeps one stream while making its coefficients learnable reproduces the
loss and none of the benefit.

Table 1, OLMo-1B, 500B tokens (V2/V3 eval loss, lower is better):

| arm | V2 loss | V2 PPL |
|---|---|---|
| OLMo-1B baseline | 2.811 | 18.023 |
| OLMo-1B-DHC×1 w/o tanh | 2.822 | 18.270 |
| OLMo-1B-DHC×2 w/o tanh | 2.792 | 17.663 |
| OLMo-1B-DHC×4 w/o tanh | 2.779 | 17.451 |
| OLMo-1B-DHC×8 w/o tanh | 2.777 | 17.425 |

The whole spread from baseline to the best arm is **0.034 nats** on V2 and 0.029 on V3 — worth
reading against `narang2021modifications`'s 0.026-nat non-monotone depth span, which Tier G.1
already records as the null-hypothesis scale for an architecture change in an encoder-decoder.

## Verified quotes — stability

> "DHC demonstrates greater stability, with no spikes observed in any DHC experiments." — §4.1

## The cost claim, which the next paper in this line contradicts

> "The parameters and computational overhead introduced by hyper-connections is negligible" — §4

**Do not carry this sentence without `xie2025mhc` beside it.** It is a FLOP-and-parameter statement
and it is true as such: the mixing matrices are `n × n` per layer. It is not a statement about
memory traffic, and the DeepSeek team, running the same mechanism at 27B, measured the residual
stream's I/O as the binding cost and called the throughput degradation "significant". See
`DISCREPANCIES.md` G-11 — the two papers price the same mechanism on different axes, and only one
of them names the axis that binds on a single GPU.

## Scale, and what does not transfer to SCMD

**Validated at:** OLMo-1B and 7B **dense** decoder-only models, and OLMoE-1B-7B (**MoE**, 1B active
of 7B total), all autoregressive, all on 500B tokens of single-pass web text. Vision arms too.

**SCMD is none of those.** `pilot-40M` is 47.2M parameters on a 21.2M-token corpus seen ~100 times,
an **encoder-decoder** under a **masked-diffusion** objective with a pointer head. Three specific
reasons the transfer is a question rather than a deduction:

1. **Parameter count is 20–150× below the smallest arm.** `levine2020depthwidth` and
   `geiping2023cramming` are both in this library because architecture conclusions from ≥1B do not
   reliably survive the trip down; `so2021primer` states the same warning in its own authors' words
   for the decoder-only→encoder-decoder direction specifically.
2. **The data regime is inverted.** Every arm here is single-pass on 500B tokens. SCMD is C2's
   repeated-data regime, where the binding constraint is capacity per parameter rather than tokens
   — which is the direction that would make HC *more* attractive, not less, and is exactly why
   `pagliardini2024denseformer`'s data-efficiency arm is the more relevant measurement.
3. **There is no encoder-decoder arm and no cross-attention policy.** SCMD's decoder blocks carry
   three sub-layers, not two, and `yang2020sublayer` measures cross-attention as the sub-layer that
   leads the representation trajectory. HC says nothing about which streams a cross-attention layer
   should read or write.

## Where it sits in the lane

`pagliardini2024denseformer` (Feb 2024) and `xiao2025muddformer` (Feb 2025) are the same idea with
different cost profiles — aggregate across depth rather than widen the stream — and both are
validated *lower*, which is why the lane needs all three. `xie2025mhc` is the correction and the
scaling evidence; `deepseekai2026v4` is the production adoption. See `INDEX.md` Tier G.6.
