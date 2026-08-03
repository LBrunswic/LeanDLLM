# jaegle2022perceiverio — Perceiver IO: A General Architecture for Structured Inputs & Outputs

Andrew Jaegle, Sebastian Borgeaud, Jean-Baptiste Alayrac, Carl Doersch, Catalin Ionescu, David Ding,
Skanda Koppula, Daniel Zoran, Andrew Brock, Evan Shelhamer, Olivier Hénaff, Matthew M. Botvinick,
Andrew Zisserman, Oriol Vinyals, João Carreira
ICLR 2022 · arXiv:2107.14795 · fetched 2026-08-03 · `pdf/2107.14795.pdf`

## Substantiates
- **whitepaper §5.2** — the latent-bottleneck alternative to cross-attending over a 5,248-position
  memory: compress the memory to `N ≪ 5248` latents once, then let the decoder cross-attend over the
  latents. This paper is the reference measurement of what that costs in quality and buys in speed.
- **§5.3** — Perceiver IO's *output queries* are structurally the same object as SCMD's 384 proof
  positions cross-attending into a memory, and the paper's demonstration that "even very simple
  query features" suffice is relevant to how much the decoder's own positional table has to carry.

## Verified quotes

> "Perceiver IO uses attention non-homogeneously by mapping inputs to a latent space, processing in
> that latent space, and decoding to an output space. Perceiver IO has no quadratic dependence on
> the input or output size: encoder and decoder attention modules depend linearly on the input and
> output size (respectively), while latent attention is independent of both input and output" — §3

> "this approach allows us to decouple the size of elements used for the bulk of the computation
> (the latent) from the size of the input and output spaces" — §1

**Table 1 — the number worth having.** GLUE average, masked-LM pretraining on Wikipedia + C4:

| model | tokenization | M (inputs) | N (latents) | depth | params | FLOPs | steps/s | GLUE |
|---|---|---|---|---|---|---|---|---|
| BERT Base (ours) | SentencePiece | 512 | 512 | 12 | 110M | 109B | 7.3 | 81.1 |
| Perceiver IO Base | SentencePiece | 512 | 256 | 26 | 223M | 119B | 7.4 | 81.2 |
| BERT (matching FLOPs) | UTF-8 bytes | 2048 | 2048 | 6 | 20M | 130B | 2.9 | 71.5 |
| Perceiver IO | UTF-8 bytes | 2048 | **256** | 26 | 201M | 113B | **7.6** | **81.0** |

An **8× input-to-latent compression (2048 → 256) loses 0.1 GLUE** against a 512-token BERT and beats
a FLOPs-matched full-attention model on the same 2,048 inputs by **+9.5 GLUE at 2.6× the training
throughput**. That is the case for a bottleneck.

**Redone at SCMD's shape, the case is much weaker.** SCMD's memory is 5,248 positions and its
decoder is 6–8 layers of 384 queries. Compressing to `N` latents costs one cross-attention of
`N × 5248` and then saves `L_dec` cross-attentions of `384 × 5248 → 384 × N`. At `N=256, L_dec=6`
the attention-op term goes `6 × 384 × 5248 × d` → `256 × 5248 × d + 6 × 384 × 256 × d`, i.e.
12.4 GFLOP → 1.4 + 0.6 = 2.0 GFLOP, and the cross-attention KV-projection term collapses from
`2·n_s·d²·L_dec` = 16.5 GFLOP to `2·N·d²·L_dec` = 0.8 GFLOP; the compression layer itself costs
`2·n_s·d²` = 2.8 GFLOP once. **Net saving ≈ 23 GFLOP of a 103 GFLOP forward pass (22%), and ≈ 62%
of sampling FLOPs — the same order as layer-sparse cross-attention (`dejong2023fido`), which costs
no representational capacity at all.** Take LSA first; a latent bottleneck is a second-order option
that also risks the pointer head.

> "even very simple query features can produce good results, suggesting that the latent attention
> process" — §3

Perceiver IO gets away with hand-built (Fourier / learned-positional) output queries. This supports
SCMD's plan of a plain learned positional table on the 384 decoder queries — the query does not have
to be rich.

## Caveats
- **The bottleneck is the wrong shape for SCMD's pointer head, which is the real objection.** SCMD's
  pointer head selects one of 64 *slots*; a latent array deliberately does not preserve which input
  element each latent came from ("the latent does not explicitly share the structure … of the
  inputs", §3). SCMD already computes a separate per-premise pooled vector for the pointer, so the
  pointer would survive — but the decoder would lose the ability to *read the text* of the premise
  it is about to point at, which is exactly the R9 competition the whitepaper is worried about.
- **223M/201M/425M params on TPU pods, masked-LM pretraining at BERT scale on Wikipedia+C4.**
  Perceiver IO buys its compression back with *depth* (26–40 latent layers vs BERT's 12), i.e. it
  spends parameters to save input length. SCMD at 47M on one 4090 cannot make that trade — the whole
  point of its geometry is that the input is *already* cheap because it is 65 short sequences.
- **The comparison that would matter is absent.** Nobody here compares "latent bottleneck over a
  concatenated memory" against "block-diagonal encoding of the same items" — Perceiver IO's baseline
  is a *joint* 2,048-token transformer, which SCMD never proposed. Against SCMD's actual encoder the
  bottleneck's FLOP advantage largely evaporates, as computed above.
- **GLUE finetuning accuracy, not verified pass@1.**
