# ainslie2023colt5 — CoLT5: Faster Long-Range Transformers with Conditional Computation

Joshua Ainslie, Tao Lei, Michiel de Jong, Santiago Ontañón, Siddhartha Brahma, Yury Zemlyanskiy,
David Uthus, Mandy Guo, James Lee-Thorp, Yi Tay, Yun-Hsuan Sung, Sumit Sanghai
EMNLP 2023 · arXiv:2303.09752 · fetched 2026-08-03 · `pdf/2303.09752.pdf`

## Substantiates
- **whitepaper §5.2 / §5.4** — the one architectural idea in this lane that is aimed at exactly
  SCMD's data property: **61 of SCMD's 64 slots are distractors on average** (S3: mean `|deps|`
  2.5955), so spending the same encoder FLOPs on every slot is spending 95% of the encoder on
  premises that will not be cited. CoLT5 is the measured version of "give the important items more
  compute".
- **§5.4 / P4 throughput** — a 35–75% training and 50–100% inference speedup at equal or better
  quality, on the *encoder*, which is where 64% of SCMD's forward FLOPs sit.

## Verified quotes

> "We propose C O LT5, a long-input Transformer model that builds on this intuition by employing
> conditional computation, devoting more resources to important tokens in both feedforward and
> attention layers. We show that C O LT5 achieves stronger performance than L ONG T5 with much
> faster training and inference" — abstract

> "especially for larger models, the feedforward and projection layers actually make up the
> majority of [the author-contributions footnote and Figure 1's caption fall here in the PDF's text
> layer] the computational burden and can render processing long inputs intractable." — §1

This is true of SCMD too and is worth internalising: the whitepaper's "426k attention pair-ops
instead of 27.5M" framing accounts only for the *attention* term. Per `dejong2023fido`'s
decomposition, SCMD's encoder cost is `12·n_s·d²·L` — MLP and QKVO projections, applied to every one
of the 5,248 tokens — and the attention score computation is the small part. **Independent encoding
made the attention cheap; it did not make the encoder cheap.**

> "We set the light and heavy ratios as rL = 1/2 and rH = 4, half and quadruple the standard T5
> hidden dimension respectively." — §3.1

> "a fraction 1/16 of tokens are routed to the [Figure 3's caption falls here in the PDF's text
> layer] heavy branch." — §3.1

(The fractions are set as stacked numerals, so `pdftotext` renders `1/2` as `12` and `1/16` as `16`;
a footnote marker also lands inside "experiments" in the sentence's opening clause, which is why
the second sentence is quoted from "a fraction" rather than from its start.) Light branch at `d/2`, heavy at `4d`,
1/16 of tokens routed heavy. For attention, §3.2: light/heavy head ratio 1/4 and 3/4, with
`q = n/16` routed queries attending to `v = n/8` routed key-value tokens.

> "with 35-75% training speedup and 50-100% inference speedup on top of the order-of-magnitude
> inference speedup from MQA. Encoder speedups" — §5

**The SCMD mapping is unusually clean and is worth an experiment.** CoLT5 routes 1/16 of *tokens*;
SCMD's natural unit is the *slot*, and its gold fraction is `2.5955/64 = 1/24.7` — the same order.
A slot-level router (score each of the 64 pooled premise vectors against the target, send the top-8
through the full encoder stack and the rest through a light branch) would cut encoder FLOPs by
roughly `1 − (8/64 + 56/64 × light_ratio)`; at CoLT5's `rL = 1/2` that is ≈ 44% of the encoder,
i.e. ≈28% of the forward pass. **But note the tension with SCMD's own thesis:** C1 says the model's
job *is* selection over the presented set, so a router that pre-selects is doing the task the
decoder is supposed to do, with a much weaker model, and it would leak a training signal that
deployment does not provide unless the router is trained end-to-end (which CoLT5's is).

## Caveats
- **LongT5-based encoder-decoder at Base/Large/XL (up to 3B), inputs of 4k–64k tokens, on TPU.**
  SCMD's encoder input is 5,248 tokens split into 65 sequences of ≤128 — CoLT5's speedups grow with
  input length and were measured where the light/heavy contrast is largest. At SCMD's shape the
  ceiling is much lower.
- **Routing is over *tokens within one long sequence*, learned end-to-end with a multiplicative
  score on the routed branch.** SCMD's slots are separate sequences; slot-level routing is a
  different (and simpler) object that this paper does not evaluate. Nothing here validates it.
- **All gains are reported against LongT5, whose local+global attention pattern SCMD does not have.**
  The correct SCMD baseline is a dense encoder over 65 short sequences, which is already cheaper
  than LongT5's regime; the honest expectation is that CoLT5's percentage gains shrink.
- **`dejong2023fido` is by three of the same authors and is the better-matched paper**: layer-sparse
  cross-attention is a simpler, non-learned cut with a measured quality cost of ≈0.2 EM, and it
  attacks SCMD's *decoder*, which dominates sampling. Do that first.
