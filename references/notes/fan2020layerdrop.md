# fan2020layerdrop — Reducing Transformer Depth on Demand with Structured Dropout

Angela Fan, Edouard Grave, Armand Joulin
ICLR 2020 · arXiv:1909.11556 · fetched 2026-08-03 · `pdf/1909.11556.pdf`

## Substantiates
- **whitepaper §5.2/§8.1 — depth as a regularised, not merely a purchased, resource.** The one
  source that makes an *asymmetric* encoder-decoder (6+8, 12+6) trainable where the unregularised
  version diverges, and reports the delta.
- **§8.1 regularisation under repetition.** LayerDrop is stated as a regulariser and is measured on
  Wikitext-103, the paper's own example of a small dataset a deep model overfits — the closest
  published analogue to SCMD's 31.6M tokens × 100 epochs.
- **R8 — training stability.** It reports a divergence that LayerDrop removes.

## Verified quotes

> "we explore LayerDrop, a form of structured dropout, which has a regularization effect during
> training and allows for efficient pruning at inference time" — Abstract

> "it is possible to select sub-networks of any depth from one large network without having to
> finetune them and with limited impact on performance" — Abstract

> "Very deep Transformers are typically hard to train because of instability and memory usage, and
> they are prone to overfitting on a small dataset like Wikitext-103. LayerDrop regularizes the
> network, reduces the memory usage, and increases training stability as fewer layers are active at
> each forward pass." — §5.1

> "In neural machine translation on newstest2014, our 12 encoder layer Transformer model with
> LayerDrop further improves the state of the art, reaching 30.2 BLEU. In comparison, a standard
> Transformer trained without LayerDrop diverges with 12 encoder layers." — §5.1

> "to target a pruning size of r groups, the optimal drop rate is" — §3

> "we observe that networks are more robust to pruning than their expected ratio but higher pruning
> rates leads to better performance for smaller models. We use a LayerDrop rate of p = 0.2 for all
> our experiments, but we recommend p = 0.5 to target very small inference time models." — §3

### The asymmetric-stack rows

| task | Enc | Dec | metric |
|---|---|---|---|
| WMT newstest2014 | 6 | 6 | 29.6 BLEU |
| WMT newstest2014 | **12** | **6** | **30.2 BLEU** (unregularised baseline *diverges* at 12 enc) |
| CNN-DailyMail summarisation | 6 | 6 | 40.5 / 17.9 / 37.1 ROUGE |
| CNN-DailyMail summarisation | **6** | **8** | **41.1 / 18.1 / 37.5 ROUGE** |

## Caveats
- **Autoregressive: NMT, LM, summarisation, QA, plus a RoBERTa-large bidirectional arm at 24
  layers.** No masked-diffusion arm and no from-scratch model below ~100M — the RoBERTa results are
  at 355M and the pruned "small BERT-like models" are distilled *from* it, which is the opposite of
  SCMD's from-scratch setting.
- **`p = 0.2` is used everywhere without a sweep at small sizes.** The one tuning statement — higher
  `p` for smaller inference models — is about pruning targets, not about the regularisation optimum,
  and SCMD does not want to prune at inference at all.
- **The divergence claim is a single observation** and the paper explicitly says better
  initialisation would also fix it (naming Zhang et al. 2019, i.e. the DS-Init family;
  `huang2020tfixup` is the strongest member and it fixes exactly this). LayerDrop is *a* way to
  train a deep encoder, not the only one.
- **It interacts with SCMD's own dropout line.** `xue2023repeat` (held) measures dropout going from
  −0.9 with plentiful data to **+1.2 under repetition** and puts the optimum at 0.2–0.3; SCMD's spec
  is 0.0 encoder / 0.1 decoder. LayerDrop is a *third* dropout axis on top of that, and nobody has
  measured the three together.

## What it settles for SCMD
**Depth in the encoder is reachable at SCMD's scale, and the cheapest enabler is a regulariser
rather than an initialisation scheme.** The `12+6` row is the direct precedent for the asymmetric
stack `wang2019deeptransformer` and `tay2022scale` both recommend, and it comes with the warning
attached: at 12 encoder layers the *unregularised* model did not train.

Two P4 readings, in tension and both worth writing down:
1. **If P4 deepens the encoder, budget for a stability mechanism.** The three candidates in this
   library are LayerDrop (measured here), pre-norm (`wang2019deeptransformer`, `xiong2020onlayernorm`
   — both held) and T-Fixup-style initialisation (`huang2020tfixup`). SCMD already has pre-norm,
   which `wang2019deeptransformer` says is sufficient to L = 20; LayerDrop is the fallback, not the
   first move.
2. **LayerDrop is independently attractive for C2.** SCMD revisits 31.6M tokens 100 times, which is
   the overfitting regime this paper's Wikitext-103 sentence names. It is the only *structured*
   regulariser in the library that acts on depth, and `xue2023repeat`'s sign flip is the reason to
   expect its value under repetition to be higher than its single-pass value — i.e. higher than what
   this paper measured.
