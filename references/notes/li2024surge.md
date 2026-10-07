# li2024surge — Surge Phenomenon in Optimal Learning Rate and Batch Size Scaling

Shuaipeng Li, Penghao Zhao, Hailin Zhang, Xingwu Sun, Hao Wu, Dian Jiao, Weiyan Wang, Chengjun Liu,
Zheng Fang, Jinbao Xue, Yangyu Tao, Bin Cui, Di Wang (Tencent Hunyuan · Peking University · University of Macau)
NeurIPS 2024 · arXiv:2405.14578 · fetched 2026-09-16 · `pdf/2405.14578.pdf`

*(Added 2026-09-16 with Tier K.)*

## Substantiates
- **P17's LR-multiplier cap from a measured noise scale.** `mccandlish2018noisescale` gives
  `ε_opt(B) = ε_max / (1 + B_noise/B)` for SGD; this paper derives the Adam-style ("sign of
  gradient") counterpart, Eq. (2), and its small-batch limit, Eq. (4): `ε_opt(B) ≈ (2ε_max/√B_noise)·√B`
  when `B ≪ B_noise`. P17 D2 reads a measured `B_simple` against SCMD's batch 64 through this form.
- **The surge**: for Adam the optimal LR is **non-monotone** in batch size, peaking at `B = B_noise`,
  and the peak moves to larger batch as training progresses (because `B_noise` grows).

## Verified quotes

> "we prove that the optimal learning rate first rises and then falls as the batch size increases.
> Moreover, the peak value of the surge will gradually move toward the larger batch size as training
> progresses." — Abstract

> "When the batch size is equal to Bnoise , the optimal learning rate reaches a local maximum in
> accordance with Eq 2." — §1

> "while for Adam, the relationship transitions into square root scaling, aligning with previous
> approximations" — §1 (introducing Eq. 4, the `B ≪ B_noise` limit)

(Eq. (2) is flattened by `pdftotext` into stacked fragments; its content is
`ε_opt(B) = ε_max / ( ½·(sqrt(B_noise/B) + sqrt(B/B_noise)) )`, which equals `ε_max` at `B = B_noise`.)

## Scale validated at
A 5-layer CNN on Fashion-MNIST, ResNet-18 on Tiny-ImageNet, a simplified DistilGPT2 on ELI5-Category,
and a fine-grained MoE on RedPajama-v2 (batch counted in tokens for NLP). Single-pass data; Adam
analysed as sign descent, i.e. the `β → 0`-style idealisation the paper states.

## Relevance to SCMD P17
- The derivation treats Adam as sign-of-gradient; SCMD's AdamW at `β2 = 0.95/0.999` is not that
  idealisation, so Eq. (4) is a cap on the LR multiplier, not a setting.
- `B_noise` grows through training (here and in `mccandlish2018noisescale`), so a noise scale measured
  at one checkpoint of a 100-epoch run prices the LR only near that checkpoint.

Quotes re-derive with: `pdftotext -q references/pdf/2405.14578.pdf - | grep -n '<phrase>'`.
