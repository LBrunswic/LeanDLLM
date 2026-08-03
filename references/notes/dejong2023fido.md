# dejong2023fido — FiDO: Fusion-in-Decoder optimized for stronger performance and faster inference

Michiel de Jong, Yury Zemlyanskiy, Joshua Ainslie, Nicholas FitzGerald, Sumit Sanghai, Fei Sha,
William W. Cohen
Findings of ACL 2023 · arXiv:2212.08153 · fetched 2026-08-03 · `pdf/2212.08153.pdf`

## Substantiates
- **whitepaper §5.2 / §5.4** — where the cost actually sits in a K-passage encoder + cross-attending
  decoder, with closed-form FLOP and operational-intensity expressions that can be evaluated at
  SCMD's exact shape.
- **§5.1 / P4 depth allocation** — the measured argument for an *asymmetric* encoder/decoder split
  in retrieval-augmented models, which SCMD's 4/6 and 6/8 already lean towards and could lean
  harder.
- **R5 / sampling cost** — layer-sparse cross-attention is the single largest available cut to
  SCMD's 32–64-step denoising loop.

## Verified quotes

> "FiD allocates the bulk of FLOPs to the encoder, while the majority of inference time results from
> memory bandwidth constraints in the decoder." — abstract

Figure 1 (40 passages, batch 24): encoder/decoder splits are **86/14 of FLOPs**, **85/15 of training
time**, **13/87 of inference time**.

> "Since the size of each retrieved passage np ≪ d, computation of the attention score is negligible
> and we can approximate total FLOPs in the encoder as" — §2.2

> "The output length nt ≪ ns , d, so the only non-negligible term for decoder FLOPs originates from
> the cross-attention key and value projections, which cost the same FLOPs as encoder key and value
> projections. We see that the decoder consumes roughly 16 the FLOPs of the encoder." — §2.2

(`16` is `1/6` mangled by `pdftotext`.) Eq. (1) `FLOPs_enc ≈ 12·n_s·d²·L` and eq. (2)
`FLOPs_dec ≈ 2·n_s·d²·L`.

**Redone at SCMD's pilot shape** (`d=512, L_enc=4, L_dec=6, n_s=5248, n_t=384`), counting
multiplications as the paper does:

| term | expression | GFLOP/example |
|---|---|---|
| encoder MLP + attn projections | `12·n_s·d²·L_enc` | 66.0 |
| decoder MLP + self-attn projections | `12·n_t·d²·L_dec` | 7.2 |
| cross-attn KV projections | `2·n_s·d²·L_dec` | 16.5 |
| cross-attn QO projections | `2·n_t·d²·L_dec` | 1.2 |
| cross-attn score+value ops | `2·n_t·n_s·d·L_dec` | 12.4 |
| **total** | | **103.4** |

**Two of the paper's premises break at SCMD's shape and the consequences are opposite.**
(i) `n_t ≪ n_s` is *false* — SCMD's 384 decoder positions are not 32 answer tokens, so the
cross-attention *score* term (12.4 GFLOP, 12% of the forward pass) is not negligible, and
cross-attention in total is **30.1 GFLOP = 29% of the forward pass**. LSA-6 (cross-attention in one
decoder layer of six) would cut **24% of forward FLOPs**, before any quality question.
(ii) At *sampling* the memory is encoded once and the decoder runs 32–64 times (TARGET/BASE are
never corrupted, so the encoder output is constant across denoise steps): 32 steps cost
`66.0 + 32×37.4 = 1263` GFLOP, **95% decoder**, and LSA-6 would remove `5/6 × 32 × 30.1 = 803`
GFLOP — **64% of sampling FLOPs**. That is the largest single lever in this lane.

> "RS-MHA = 1 b + nt d , RC-MHA = 1 b + ns d" — §2.4, eq. (4)

> "Because the source input length ns is extremely long for FiD, the cross-attention operational
> intensity is very low, which bottlenecks inference." — §2.4

**This diagnosis does NOT transfer to SCMD, and that is the useful part.** FiDO's `R_C-MHA = 1/b +
n_s/d` is derived for *incremental* decoding — one query token per step, so the whole cached KV must
be reloaded to serve a single position. SCMD denoises all 384 positions in parallel every step, so
the same load is amortised over `n_t` queries: `R = 1/(b·n_t) + n_s/(n_t·d)`. At `n_s=5248, d=512,
n_t=384` that is `5248/(384·512) = 0.027` against FiD's `5248/512 = 10.25` — **~385× higher
operational intensity**. SCMD's decoder is **compute-bound, not bandwidth-bound**. Therefore:
**adopt LSA (a FLOPs cut, which SCMD needs), do not bother with multi-query attention** (a bandwidth
cut, which buys SCMD nothing), and **cache the memory's cross-attention K/V projections across
denoise steps** — that removes the 16.5 GFLOP KV-projection term from 31 of 32 steps.

> "Layer-sparsity over a factor of 6 incurs greater performance penalties." — §5.3

Table 3 (FiDO base-XL, dev EM): removing LSA changes NQ 48.2→47.9, TriviaQA 67.3→67.4, WebQ
46.8→46.3 — i.e. LSA-6 costs ≈0.2 EM on average while cutting decoder time 5.4→2.0 ms.
**A 24%/64% FLOP cut for ~0.4% relative quality is the best trade in this note.**

> "We propose to partially redress this imbalance through massively scaling the decoder up, by as
> much as 15x. Because the decoder is applied to fewer tokens, and because increased decoder
> dimension improves operational efficiency, such scaling only modestly increases inference cost.
> For example, Figure 2 shows that replacing the Base-sized decoder with an XL-sized decoder
> increases the total inference time per sample by only 21%." — §3.3

Table 3's `no Asym (base-base)` row is the ablation: shrinking the decoder back to encoder size
costs **NQ 48.2→46.3, TQA 67.3→64.9, WebQ 46.8→41.0** — a mean −3.4 EM. In a retrieval-augmented
model the decoder is where the work is. SCMD's 4/6 and 6/8 splits are in the right direction but
timid by this paper's standard; the arithmetic above says the SCMD encoder is 64% of forward FLOPs
at 4 layers, so a 3/8 pilot split would be roughly FLOP-neutral and move capacity to the harder job.

## Caveats
- **T5.1.1 base→XXL (250M–11B), pretrained on C4, measured on TPUv4.** SCMD is 47M/145M from scratch
  on one RTX 4090. The roofline *shape* is hardware-independent; the specific ms/sample and
  "7× speedup" are not, and the asymmetric-decoder gains were measured across a 15× decoder scaling
  range that a 24 GB card cannot reach.
- **Autoregressive greedy decoding with 32 output tokens.** Every bandwidth conclusion in §2.4
  assumes this. SCMD's parallel bidirectional denoising inverts it, as computed above — do not
  import MQA or the "7× inference speedup" headline.
- **LSA-6 was tuned with 24-layer decoders** (cross-attention at layers 6/12/18/24). SCMD's decoder
  is 6 or 8 layers; LSA-6 there means *one* cross-attention layer, which is a far more aggressive
  ratio than the paper validated. LSA-2 or LSA-3 is the honest transfer, and the FLOP saving scales
  accordingly (LSA-3 on an 8-layer decoder: ~19% of forward, ~43% of sampling).
- **The FLOP accounting counts multiplications only** and ignores normalisation, activation and
  embedding costs — fine as a ratio, wrong as an absolute against a measured TFLOPS figure.
