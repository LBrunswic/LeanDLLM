# so2021primer — Primer: Searching for Efficient Transformers for Language Modeling

David R. So, Wojciech Mańke, Hanxiao Liu, Zihang Dai, Noam Shazeer, Quoc V. Le
NeurIPS 2021 · arXiv:2109.08668 · fetched 2026-08-03 · `pdf/2109.08668.pdf`

## Substantiates
- **whitepaper §5.2 — the MLP activation, and the only *parameter-free* alternative to a GLU.**
  Primer's headline modification is squaring the feed-forward ReLU, and the paper argues it is
  algebraically the same object as a GLU variant **without the extra gate matrix**. That is exactly
  the trade SCMD faces at question (d): `shazeer2020glu` says GEGLU is better but costs a third
  matrix, and every bidirectional recipe at ~150M resolves the parameter accounting differently.
- **§5.2 — architecture-search results validated *down to 20M parameters*.** `pilot-40M` is inside
  the validated range, which almost nothing else in Tier G.1 can say.
- **It also supplies the sharpest available warning against importing decoder-only architecture
  results into SCMD**, from the authors of the result.

## Verified quotes

> "These benefits are robust and hold across model sizes (20M to 1.9B parameters), across compute
> scales (10 to 105 accelerator hours), across datasets (LM1B, C4, PG19 [22]), across hardware
> platforms (TPUv2, TPUv3, TPUv4 and V100), across multiple Transformer codebases using default
> configurations (Tensor2Tensor, Lingvo, and T5)" — §1 (the compute range is 10 to 10⁵ hours)

> "Our main finding is that the compute savings of Primer over Transformers increase as training
> cost grows, when controlling for model size and quality." — §1

> "The two that produce the most robust improvements are squaring feed forward ReLUs and adding
> depthwise convolution to attention multi-head projections (Figure 4). We refer to a Transformer
> with just these two easy modifications as Primer-EZ; this is our recommended starting point for
> language modeling practitioners interested in using Primer." — §3

> "Squared ReLU: The most effective modification is the improvement from a ReLU activation to a
> squared ReLU activation in the Transformer's feed forward block." — §3

> "Squared ReLU does have significant overlap with ReGLU and in fact is equivalent when ReGLU's U
> and V weight matrices are the same and squared ReLU is immediately preceded by a linear
> transformation with weight matrix U . This leads us to believe that squared ReLUs capture the
> benefits of these GLU variants, while being simpler, without additional parameters, and
> delivering better quality" — §3

> "In Appendix A.12, we perform encoder-decoder masked language modeling comparisons in T5, but do
> not study the results in significant depth. The main finding there is that, although Primer
> modifications improve upon vanilla Transformer, they perform only as well as Transformer++. This
> result suggests that architectural modifications that work well for decoder-only auto-regressive
> language models may not necessarily be as effective for encoder-based masked language models."
> — §5

> "Our treatments demonstrate that the Primer-EZ modifications have the capacity to improve
> encoder-decoder MLM models, but perhaps to a lesser degree, when compared to Transformer++. We
> believe this indicates that decoder-only LM and encoder-decoder MLM benefit from different
> modeling decisions" — App. A.12

## What it gives SCMD, and what it takes away

**Gives:** a third option on question (d) that costs *nothing*. `x → max(x,0)²` in place of GELU
keeps the FFN at two matrices and 4×d, changes one line, and the paper's own argument is that it
recovers what the gate was buying. Against an **uncompensated** GEGLU — MosaicBERT's policy, which
keeps `d_ff = 4d` and adds the gate matrix — it saves one `d × d_ff` matrix per layer: **at
`main-150M` (14 layers, `d = 768`, `d_ff = 3072`) that is 33.0M parameters, 22.8% of the model**
[d], and it is FLOP-neutral where the uncompensated GEGLU is 1.5× the FFN's matmuls. Against a
**2/3-corrected** GEGLU (`shazeer2020glu`'s rule, `d_ff → 2048`) the parameter counts match and
the saving is only the third kernel launch — but the corrected variant is the one nobody has
measured at ≤150M on a bidirectional model.

**Takes away:** the paper is the clearest published statement that **decoder-only autoregressive
architecture results do not automatically transfer to encoder-decoder masked language models** —
and it says so about *its own* modifications, having run the comparison. That warning applies with
full force to `liu2024mobilellm`, `levine2020depthwidth`, `shleifer2021normformer` and every other
decoder-only AR source in this tier, and it should be quoted whenever one of them is used to move
an SCMD spec line.

## Caveats
- **The MLM/encoder-decoder arm (App. A.12) is a single run per cell**, explicitly *"not the focus
  of this work"*, on Narang et al.'s T5 configuration. Its verdict — Primer ≈ Transformer++ on
  encoder-decoder MLM — is weak evidence, but it is evidence, and it points *against* adopting
  squared ReLU for SCMD on Primer's authority alone.
- **Everything else is decoder-only autoregressive**, single-pass, on LM1B/C4/PG19.
- **Squared ReLU replaces ReLU, not GELU**, in the paper's baselines. No arm compares squared ReLU
  to GELU directly at any size, and SCMD's spec line is GELU. `geiping2023cramming` reports *"no
  benefits from changing to another activation than GELU"* at BERT-base on one GPU, which is the
  closest thing to that comparison and is a null.
- **The depthwise-convolution half of Primer-EZ is not recommended for SCMD** and is not assessed
  here: it imposes a token-order prior along the sequence axis, which is exactly what SCMD's
  permutation-invariant premise encoder is built to avoid on the slot axis, and its interaction
  with a 64×80 block-structured encoder memory is unstudied.
