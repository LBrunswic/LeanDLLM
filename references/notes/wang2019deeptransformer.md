# wang2019deeptransformer — Learning Deep Transformer Models for Machine Translation

Qiang Wang, Bei Li, Tong Xiao, Jingbo Zhu, Changliang Li, Derek F. Wong, Lidia S. Chao
ACL 2019 · arXiv:1906.01787 · fetched 2026-08-03 · `pdf/1906.01787.pdf`

## Substantiates
- **whitepaper §5.2 — encoder depth scaling in a from-scratch encoder-decoder, with the decoder
  held at 6 layers.** The second independent measurement of this (after `tay2022scale`'s `32EL`),
  in a different family (NMT, not T5) and — crucially — **at 144M parameters**, which is
  `main-150M`.
- **§5.2 pre-norm.** The empirical half of `xiong2020onlayernorm`'s (held) derivation: post-norm
  *fails to train at all* past a depth threshold, pre-norm does not. That is the concrete reason
  SCMD's pre-norm line is not merely a preference.

## Verified quotes

> "We show that the proper use of layer normalization is the key to learning deep encoders." — §1

> "When increasing the encoder depth, e.g. L = 20, the vanilla Transformer failed to train, which is
> consistent with Bapna et al. (2018). We attribute it to the vanishing gradient problem based on
> the observation that the gradient norm in the low layers (e.g. embedding layer) approaches 0."
> — §5.1

> "While it slightly underperforms the post-norm counterpart in shallow networks, pre-norm
> Transformer benefits more from the increase in encoder depth." — §5.1

> "pre-norm Transformer achieves optimal result when L=20" — §5.1

> "outperforming the 6-layer baseline by 1.8 BLEU points. It indicates that pre-norm is easier to
> optimize than post-norm in deep networks." — §5.1

> "we successfully train a 30-layer encoder by our method, resulting in a further improvement of
> 0.4 BLEU points." — §5.1

### Table 3 — NIST'12 Zh-En, the row that matters at SCMD's size

| model (pre-norm) | Params | Average (MT04/05/08) |
|---|---|---|
| Transformer (Base), 6 enc | 84M | 49.72 |
| Transformer (Big), 6 enc | 257M | 51.66 |
| **Transformer-deep (Base, 25 enc layers)** | **144M** | **51.68** |
| DLCL-deep (Base, 25L) | 144M | **52.11** |

**A 144M model whose extra parameters all went into encoder depth matches a 257M model whose extra
parameters went into width** — 51.68 vs 51.66, at 56% of the parameters, with an identical 6-layer
decoder. This is `tay2022scale`'s `Small 32EL` result (143M beating 223M Base) reproduced in an
unrelated codebase, on an unrelated task, at the same parameter scale.

## Caveats
- **Autoregressive NMT**, WMT En-De (4.5M pairs) and NIST Zh-En, single pass, post-2017 base/big
  geometry (`d_model` 512/1024). Not masked diffusion, not repeated data. Read the decoder-side
  implication through `kasai2021deepshallow`, which says parallel decoders need their layers.
- **The 30-layer result requires DLCL**, the paper's own dynamic-linear-combination-of-layers
  mechanism (extra weighted residual connections between blocks). *Plain* pre-norm tops out at
  L = 20 in their sweep — a measured ceiling, not an asymptote. SCMD would get the L ≤ 20 result
  for free and the rest only by adopting an unrelated architecture change.
- **Depth costs training time**: the deep models are 144–177M against 84–102M and train
  correspondingly longer; the paper's efficiency claim is against Transformer-Big, not against
  Base. SCMD's 21.5-hour pilot budget must re-price this on node1.
- **Post-norm's failure is a training failure, not a quality one.** If SCMD ever revisits norm
  placement, this is the datum that says the choice interacts with depth — a shallow post-norm model
  is fine and slightly better; a deep one does not converge.

## What it settles for SCMD
Two things, both durable:

1. **Encoder depth at ~144M is corroborated twice, independently.** `tay2022scale` (T5, span
   corruption, 143M vs 223M) and this paper (NMT, 144M vs 257M) agree that spending a fixed
   parameter budget on encoder depth beats spending it on width, in an encoder-decoder, at exactly
   `main-150M`'s size. That is now the best-supported architecture recommendation in Tier G.1.
2. **The pre-norm line needs no further defence and has a depth-dependent justification.** SCMD's
   spec already says pre-norm; this is the measurement showing the alternative *does not train* at
   the depths the first point recommends. If P4 deepens the encoder, pre-norm becomes load-bearing
   rather than incidental.
