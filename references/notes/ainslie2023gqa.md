# ainslie2023gqa — GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints

Joshua Ainslie, James Lee-Thorp, Michiel de Jong, Yury Zemlyanskiy, Federico Lebrón, Sumit Sanghai
(Google Research)
EMNLP 2023 · arXiv:2305.13245 · fetched 2026-08-03 · `pdf/2305.13245.pdf`

## Substantiates
- **whitepaper §5.2 — attention head design.** Answers the brief's question "does GQA help at all
  when the decoder is 384 queries and the cost is cross-attention over 5,248 keys?" — and the answer
  is **no, for reasons the paper itself states**.
- **§5.4 throughput** — it is the reference for what MQA/GQA actually buys, which is *decode-time
  memory bandwidth*, not training FLOPs.

## Verified quotes

> "We apply MQA and GQA to decoder self-attention and cross-attention, but not encoder
> self-attention." — §3.1

Notable: this **is** an encoder-decoder study (T5.1.1 Large and XXL) and it **does** apply the
technique to cross-attention — so it is directly on-point rather than an analogy.

> "Going from MHA to MQA reduces H key and value heads to a single key and value head, reducing the
> size of the key-value cache and therefore amount of data that needs to be loaded by a factor of H."
> — §2.2

> "Moreover, larger models suffer relatively less from memory bandwidth overhead from attention, as
> the KV-cache scales with model dimension while model FLOPs and parameters scale with the square of
> model dimension." — §2.2

**This sentence is why GQA does not transfer to SCMD, stated by the authors in the opposite
direction.** The benefit is largest for *large* models with a *long, growing* KV cache under
*autoregressive decoding*. SCMD is 47M–145M, and its decoder is **bidirectional masked diffusion**:
there is no incrementally-grown KV cache at all. The cross-attention K/V over the 5,248-position
memory is computed **once per example** and reused across all 32–64 denoising steps whether or not
K/V heads are shared — so GQA saves nothing on the dominant cost.

### Table 1 — T5 on summarisation/translation/QA, `Tinfer` = inference time per sample

| Model | Tinfer (s) | Average |
|---|---|---|
| MHA-Large | 0.37 | 46.0 |
| MHA-XXL | 1.51 | 47.2 |
| MQA-XXL | 0.24 | 46.6 |
| **GQA-8-XXL** | **0.28** | **47.1** |

GQA-8 recovers 47.1 of MHA's 47.2 at **5.4× faster inference** — but that is 11B parameters, an
*uptrained* checkpoint (5% of original pretraining steps after mean-pooling K/V heads), and an
autoregressive decode.

## Caveats
- **T5 Large (770M) and XXL (11B), uptrained, not trained from scratch.** The paper's headline
  method is *conversion* of an existing MHA checkpoint. SCMD trains from scratch, where the
  uptraining evidence says nothing.
- **The whole benefit is inference-time memory bandwidth under AR decoding.** SCMD's sampler makes
  32–64 full bidirectional passes over 384 positions with a fixed, pre-computed memory. Sharing K/V
  heads reduces parameters slightly and reduces nothing else.
- At `d_model = 512` with 8 heads, GQA's parameter saving is small in absolute terms and comes
  straight out of attention capacity — `liu2024mobilellm` found 4 KV heads out of 16 acceptable at
  125M/350M, but that was again justified on *memory*, in an on-device deployment setting SCMD does
  not have.
- **Recommendation for SCMD: keep full MHA.** The only reason to revisit is if P4's measured VRAM at
  `Lp = 80` (5,248-token memory, 24 GB card) turns out to be K/V-bound — in which case the relevant
  saving is on the *encoder memory tensor*, and that is a different lever (see `dejong2023fido`'s
  layer-sparse cross-attention, which cuts the same cost by ~4× more).
