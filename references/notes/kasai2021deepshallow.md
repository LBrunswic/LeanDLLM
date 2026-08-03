# kasai2021deepshallow — Deep Encoder, Shallow Decoder: Reevaluating Non-autoregressive Machine Translation

Jungo Kasai, Nikolaos Pappas, Hao Peng, James Cross, Noah A. Smith
ICLR 2021 · arXiv:2006.10369 · fetched 2026-08-03 · `pdf/2006.10369.pdf`

## Substantiates
- **whitepaper §5.2 — how to split a depth budget between two stacks.** The only paper that runs
  the *same* deep-encoder/shallow-decoder experiment under **autoregressive** and under
  **parallel, iterative-refinement** decoding and reports both. CMLM (`ghazvininejad2019maskpredict`,
  held) is one of its two NAR baselines, and CMLM is the direct ancestor of SCMD's decoder.
- **§5.4 — the cost model.** Table 1 gives closed-form operation counts and parallel-time
  complexities for AR and iterative-NAR decoders as functions of encoder depth `E`, decoder depth
  `D` and iteration count `T`. SCMD's `T` is 32–64.
- **R4 / §9 — how to measure the speed side of a matched comparison.** Its `S1` vs `Smax`
  distinction is the reason a per-sentence latency win can coexist with a large-batch throughput
  loss.

## Verified quotes

> "given a sufficiently deep encoder, a single-layer autoregressive decoder can substantially
> outperform strong non-autoregressive models with comparable inference speed" — Abstract

> "Interestingly, using a deep encoder and a shallow decoder in NAR models fails to retain the
> original translation accuracy by using 6 layers each" — §1

> "This suggests that departure from AR decoding necessitates more capacity in the decoder; the
> strategy is effective specifically for AR models." — §1

> "our analysis demonstrates that an NAR decoder requires more layers to learn target word
> ordering" — §1

> "AR decoders are much more robust to using fewer layers than NAR decoders." — §2.2.2

> "In contrast, NAR 12-1 models generally suffer in BLEU compared to the 6-6 configuration; e.g.,
> 26.75 (DisCo 12-1) vs. 27.35 (DisCo 6-6) in EN" — §4.1

> "[AR 12-1] lands on a balanced middle ground: it yields similar BLEU to AR 6-6, but its S1 is more
> than 2.5 times faster." — §4.1

(A footnote and a page header fall between the model name and *lands* in the PDF's text layer,
hence the bracket.)

> "an NAR decoder needs to learn target word ordering from scratch" — §5

> "AR gains the same improvement regardless of the layer configuration; in contrast, NAR 12-1
> benefits more than NAR 6-6. This result supports our hypothesis that word reordering is one
> reason why NAR models need a deeper decoder." — §5

> "an NAR decoder with T decoding iterations needs T times more computation" — §2.2.2

> "under the Smax evaluation where the GPU is running close to its maximum flop/s, NAR can actually
> be slower since it needs more operations due to its iterative decoding" — §2.2.2

### The two numbers that matter, side by side (WMT14 EN→DE test, distillation applied to all arms)

| model | 6-6 | 12-1 | Δ |
|---|---|---|---|
| AR (left-to-right decoder) | 28.34 | ≈ 6-6 (see §4.1) | ~0 |
| **DisCo (parallel, iterative)** | **27.35** | **26.75** | **−0.60** |

Depth moved out of the decoder is free for an AR decoder and costs 0.6 BLEU for a parallel one, in
the same codebase, on the same data, at the same total layer count.

## Caveats
- **Transformer-base geometry: 8 heads, `d_model = 512`, `d_ff = 2,048`, both stacks** — SCMD's
  `pilot-40M` width exactly, but trained on 0.6M–36M sentence pairs of WMT bitext, single pass, and
  every arm uses sequence-level knowledge distillation from a large teacher. SCMD has no teacher and
  repeats 31.6M tokens 100×.
- **Its NAR arms are conditional masked LMs, not masked diffusion.** CMLM/DisCo run `T = 4–10`
  refinement iterations with a mask-and-repredict rule; SCMD runs 32–64 denoising steps under a
  `1/t`-weighted NELBO. The mechanism the paper names — a parallel decoder must *learn target
  ordering* rather than read it off a prefix — carries over intact, and is arguably stronger for
  SCMD, whose canvas is a `Ly = 384` Lean proof with no monotone source alignment at all.
- **Its "shallow" is 1 layer.** Nothing here says a 6-layer decoder is too shallow; it says
  1 layer is enough for AR and not enough for NAR. The interior of the curve is unmeasured.
- **Speed conclusions are V100, fairseq, half precision.** SCMD's §5.4 figures are RTX-4090 and
  already PENDING; do not transport the speedup factors.

## What it settles for SCMD
**It reverses the one recommendation the library previously had on this question.**
`tay2022scale`'s `Small 32EL` row — 32 encoder layers, 6 decoder layers, beating a 1.6× larger model
at 143M — is a **T5 encoder-decoder with an autoregressive decoder**. Kasai runs the identical
manipulation with a *parallel* decoder and finds the sign flips: `12-1` is free for AR and
−0.60 BLEU for the iterative NAR model, with a stated mechanism (target ordering must be *computed*,
not read off a prefix) that applies to SCMD more strongly than to MT.

So the encoder-heavy allocation is **not** transferable to SCMD on the strength of `32EL` alone.
What survives is the weaker and still useful claim: encoder depth is *cheap* (its cost is
parallelised over source positions, `O(EN)` time against the decoder's `O(DTN)`), so adding encoder
layers is the low-risk half of any depth increase — but the decoder layers SCMD already has should
not be traded away to pay for them.

Two concrete P4 consequences:
1. **Any depth reallocation must be tested on pass@1, not assumed from `32EL`.** SCMD is on the NAR
   side of this paper's own dividing line.
2. **`T` multiplies the decoder, not the encoder.** At `T = 32–64` the decoder is executed 32–64×
   per sample and the encoder once — which is `dejong2023fido`'s (held) accounting arriving from a
   second direction, and is why the ~29% cross-attention share of *forward* FLOPs understates the
   decoder's share of *sampling* cost.
