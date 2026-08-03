# warner2024modernbert — Smarter, Better, Faster, Longer: A Modern Bidirectional Encoder for Fast, Memory Efficient, and Long Context Finetuning and Inference

Benjamin Warner, Antoine Chaffin, Benjamin Clavié, Orion Weller, Oskar Hallström, Said
Taghadouini, Alexis Gallagher, Raja Biswas, Faisal Ladhak, Tom Aarsen, Nathan Cooper, Griffin
Adams, Jeremy Howard, Iacopo Poli
arXiv:2412.13663 · fetched 2026-08-03 · `pdf/2412.13663.pdf`

## Substantiates
- **whitepaper §5.2 — the whole block design, for a bidirectional encoder at 149M.**
  ModernBERT-base is **149M parameters at `hidden = 768`** — SCMD's `main-150M` parameter budget
  and width *exactly* — and it spends them on **22 layers**. Its architecture ablations were run at
  the **8–20 billion token scale**, which is within a factor of ~6 of SCMD's 3.16B total token
  presentations (31.6M × 100 epochs), rather than the 1T+ scale most of Tier G assumes.
- **§5.2 normalisation and activation** — the LayerNorm-vs-RMSNorm and GeGLU-vs-SwiGLU ablations
  are stated as results, not preferences.
- **§5.3 tying** — the one source that names a *mechanism* for tying's cost and a cheap mitigation.
- **§5.4 / node1** — its hardware-shape rules were fitted on a GPU basket that **includes the
  RTX 4090**.

## Verified quotes

> "We use a pre-normalization block (Xiong et al., 2020) with the standard layer normalization
> (Lei Ba et al., 2016), which is known to help stabilize training (Xiong et al., 2020). Similar to
> CrammingBERT (Geiping and Goldstein, 2023) which also uses pre-normalization, we add a LayerNorm
> after the embedding layer. To avoid repetition, we remove the first LayerNorm in the first
> attention layer." — §2.1.1

> "We adopt GeGLU (Shazeer, 2020), a Gated-Linear Units (GLU)-based (Dauphin et al., 2017)
> activation function built on top of the original BERT's GeLU (Hendrycks and Gimpel, 2016)
> activation function." — §2.1.1

> "Following (Dayma et al., 2021), we disable bias terms in all linear layers except for the
> [column break] final decoder linear layer[2]. We also disable all bias terms in Layer Norms (Xu
> et al., 2019). These two changes allow us to spend more of our parameter budget in linear
> layers." — §2.1.1

> "While many efficient BERT training recipes disable the bias term in the decoder, e.g. Geiping
> and Goldstein (2023), we hypothesized a decoder bias might help alleviate weight tying's negative
> effects (Gao et al., 2019; Welch et al., 2020)." — footnote 2

> "At the same parameter count, models with more narrow layers (Deep & Narrow) have different
> learning patterns than models with fewer wide layers (Shallow & Wide) (Nguyen et al., 2021). Tay
> et al. (2022) and (Liu et al., 2024) have shown that Deep & Narrow language models have better
> downstream performance than their shallower counterparts, at the expense of slower inference."
> — §2.1.3

> "ModernBERT has 22 and 28 layers for the base and large models, for a total parameter count of
> 149 and 395 million, respectively, striking the balance between downstream performance and
> hardware efficiency. ModernBERT base has a hidden size of 768 with a GLU expansion of 2,304"
> — §2.1.3

> "most ablations where ran at the 8-20 billion token scale" — App. D

> "We compared two GLU layers, GeGLU and SwiGLU. We find close to no difference between the two and
> choose to use GeGLU layers." — App. D

> "Both LayerNorm and RMSNorm yielded very similar results. While RMSNorm is theoretically faster,
> at the time this work was conducted, PyTorch did not have a native RMSNorm implementation,
> leading to eager-mode RMSNorm being the default implementation used for many users." — App. D

> "Weight matrix dimensions should be divisible by 64" — App. B

> "we selected a basket of GPUs (NVIDIA T4, A10, L4, RTX 3090, RTX 4090, A100, and H100) and
> calculated the approximate SM utilization for each by dividing the modulus blocks by the number
> of SMs." — App. B

## What it says about SCMD's spec lines

| SCMD spec | ModernBERT | verdict |
|---|---|---|
| pre-norm LayerNorm | same, **plus a LayerNorm after the embedding block** | adopt the extra embedding LN — it is free, and both Cramming and ModernBERT ship it |
| GELU MLP at 4×d | **GeGLU** | change candidate; see (d) below |
| LayerNorm (not RMSNorm) | LayerNorm, **for kernel-availability reasons, not quality** | keep; the choice is now defended rather than inherited |
| tied vocab head | tied, **with a decoder bias kept specifically to soften the tie** | a one-line, ~V-parameter change SCMD has not considered |
| 6 enc + 8 dec = 14 layers at d=768, 145M | **22 layers at d=768, 149M** | the sharpest single contradiction of SCMD's depth in the library |
| d=768, vocab 32,768 | all dims multiples of 64, vocab 50,368 | SCMD already complies |

**The depth row is the one to argue about.** ModernBERT is the same width, the same parameter
count, the same family (bidirectional, masked-LM, from scratch) and has **57% more layers**. It
arrived there by citing `tay2022scale` and `liu2024mobilellm` — the same two sources — and by
running its own small-scale ablations rather than trusting them.

### Resolving `"GLU expansion of 2,304"` from the parameter count [d]

The phrase is ambiguous in prose, but only one reading reproduces the stated 149M. Take 2,304 as
the **pre-gating projection width**, so the FFN's inner dimension is `h = 1,152 = 1.5 × d`:

- FFN per layer: `W_i` is `768 × 2,304` = 1.769M, `W_o` is `1,152 × 768` = 0.885M → **2.654M**
- Attention per layer: 4 × `768 × 768` → **2.359M**
- Layer total 5.013M × **22 layers** = 110.3M; embedding `50,368 × 768` = 38.7M (tied)
- **Total = 149.0M**, matching the paper's "149 million" exactly.

The other reading (`h = 2,304`) gives 22 × 7.67M + 38.7M = 207M and is ruled out.

**So ModernBERT's FFN inner dimension is `1.5 × d` — smaller than a 4×d GELU FFN (3,072) *and*
smaller than `shazeer2020glu`'s 2/3-corrected GeGLU (2,048).** It bought its 22 layers by making
every FFN narrow, not by growing the model.

**This is the sharpest comparison in the tier, because SCMD's `main-150M` is the same budget spent
the other way.** Reconstructing SCMD's 144.8M [d]: 6 encoder layers at 2.359M (attn) + 4.719M (4×d
GELU FFN) = 7.078M each, 8 decoder layers at 7.078M + 2.359M (cross-attention) = 9.437M each, plus
a tied `32,768 × 768` = 25.2M embedding → 42.5 + 75.5 + 25.2 = **143.2M**, i.e. the stated figure
before positional tables. **Same width, same parameter count, same family: ModernBERT spends it on
22 narrow-FFN layers, SCMD on 14 wide-FFN ones.** Neither paper nor SCMD has measured which is
better under a masked-diffusion objective on repeated data — but only one of the two was arrived
at by ablation.

**The tying row is the one to act on cheaply.** SCMD's output head is tied *and* competes with an
untied K=64 pointer head in one softmax. ModernBERT keeps a decoder bias precisely because tying
has "negative effects" — and a per-vocabulary-entry bias is exactly the degree of freedom a tied
head lacks and a pointer head implicitly has. At vocab 16,384 that is **16,384 parameters**, 0.03%
of `pilot-40M`.

## Caveats
- **2 trillion training tokens, 8×H100, 194 hours for base.** The *final* models are far outside
  SCMD's budget; only the App. D ablations (8–20B tokens) are near it, and those are reported as
  one-line verdicts with no numbers, no seeds and no tables. Treat them as direction, not effect
  size — the note quotes them in full for that reason.
- **The paper never states a parameter-matching policy for GeGLU**, which is the same gap
  `portes2023mosaicbert` and `geiping2023cramming` leave, in opposite directions. `"a GLU expansion
  of 2,304"` is ambiguous in prose — but the parameter count settles it (below).
- **RoPE, alternating local/global attention, unpadding and sequence packing are agent B's
  territory** and are not assessed here.
- Dropout in Table 6: **0.1 on attention output, 0.0 everywhere else** — the mirror image of SCMD's
  0.0 encoder / 0.1 decoder split. Neither is ablated.
