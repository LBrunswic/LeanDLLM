# hofstatter2023fidlight — FiD-Light: Efficient and Effective Retrieval-Augmented Text Generation

Sebastian Hofstätter, Jiecao Chen, Karthik Raman, Hamed Zamani
SIGIR 2023 · arXiv:2209.14290 · fetched 2026-08-03 · `pdf/2209.14290.pdf`

## Substantiates
- **whitepaper §5.2** — the *latent-bottleneck-per-premise* option: keep only the first `k` encoder
  vectors of each slot in the decoder's memory. This is the cheapest possible way to shrink SCMD's
  5,248-position memory, and this paper plus `dejong2023fido` bracket what it costs.
- **§5.3 pointer head** — FiD-Light's "source pointers" are a text-emitted provenance index over the
  retrieved set, i.e. the same job as SCMD's pointer head done through the vocabulary. Its failure
  mode under compression is directly relevant.

## Verified quotes

> "Our FiD-Light model constrains the information flow from the encoder (which encodes passages
> separately) to the decoder (using concatenated encoded representations)." — abstract

> "Compressing the encoded vectors per passage, before concatenating and feeding them through the
> decoder" — Figure 2 caption

The compression `f` is literally "the first k vectors of each sequence" — a truncation of the
*representation*, not of the input text. SCMD's analogue: keep the first `k` of each premise's 80
encoder positions in the memory while the encoder still sees all 80.

> "the FiD-LightSP model with T5-XL and only a single encoded vector per passage shows a larger drop
> in effectiveness than" — §4.4

**The compression ratio that survives is a function of model size, and it moves the wrong way for
SCMD.** The paper's own Pareto-selected configurations on the KILT test set (Table 3, rows 8–10; 40
passages of 256 tokens) are `T5-Base k=64` (4× compression), `T5-Large k=32` (8×), `T5-XL k=8`
(32×). The larger the model, the
more aggressively each passage can be squeezed. SCMD at 47M is *below* T5-Base, so the honest
extrapolation is that SCMD tolerates **less** than 4× per-slot compression — i.e. no better than
`Lp=80 → 20` memory positions per slot, and probably worse.

**And the independent replication is much less kind.** `dejong2023fido` Table 4 re-measures
FiD-Light against a matched layer-sparse baseline at equal speedup on T5-Base: **FiD 46.5 NQ /
65.8 TQA / 41.83 WebQ at 101.8 ms; FiD-Light 36.3 / 54.5 / 30.8 at 28.3 ms; FiD-LSA 45.8 / 65.3 /
41.0 at 29.5 ms.** Token-sparse compression of the encoder output costs **−10.2 EM on NQ**; layer
sparsity buys the same 3.5× speedup for −0.7. FiDO §5.3 attributes the discrepancy to FiD-Light's
large-scale multi-task finetuning, which SCMD does not have either.

**Conclusion for SCMD: do not compress the per-slot memory.** SCMD currently pools each premise only
for the pointer head and keeps full per-token memory for cross-attention — this note says keep it
that way, and take the cost reduction from layer sparsity (`dejong2023fido`) instead.

## Caveats
- **T5-Base/Large/XL finetuned on KILT with heavy multi-task data.** SCMD is 47M from scratch on
  192,836 examples; the setting that made FiD-Light's compression survive is exactly the one SCMD
  lacks, and FiDO's independent measurement without it lost 10 EM.
- **Passages are 256-token Wikipedia prose.** The first `k` vectors of a prose passage still carry
  the topic. The first `k` positions of an 80-token Lean binder type are the *head* of the type — a
  premise truncated at position 20 may be `∀ {α : Type u_1} [inst : CommMonoid α]` and nothing else.
  Prefix compression is far more destructive on formal statements than on prose.
- **The source-pointer analogy is loose.** FiD-Light emits a passage index as text through the
  vocabulary head; SCMD emits it through a separate bilinear pointer head in a joint softmax (R9).
  The observation that source-pointer precision degrades faster than answer quality under
  compression is suggestive for R9, not evidence about it.
