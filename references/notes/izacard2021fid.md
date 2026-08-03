# izacard2021fid — Leveraging Passage Retrieval with Generative Models for Open Domain Question Answering

Gautier Izacard, Edouard Grave
EACL 2021 · arXiv:2007.01282 · fetched 2026-08-03 · `pdf/2007.01282.pdf`

## Substantiates
- **whitepaper §5.1 / §5.2** — SCMD's premise encoder *is* Fusion-in-Decoder: K statements encoded
  independently by a shared encoder, concatenated into one memory, fused only by decoder
  cross-attention. This is the paper that architecture comes from, and the only one that measures
  how quality scales with K.
- **§5.4 / P4 throughput** — the *train at small K, finetune at full K* recipe, a measured 2.9×
  training-compute saving.
- **§8.1** — the per-item truncation budget (`Lp`) has a precedent value here.

## Verified quotes

> "Processing passages independently in the encoder allows to scale to large number of contexts, as
> it only performs self attention over one context at a time. This means that the computation time
> of the model grows linearly with the number of passages, instead of quadratically." — §3, *Reading*

This is exactly SCMD's 64×80² + 128² ≈ 426k attention pair-ops against a joint 5,248² ≈ 27.5M.
The whitepaper states this as a design fact; here it is the published rationale.

> "we observe that increasing the number of passages from 10 to 100 leads to 6% improvement on
> TriviaQA and 3.5% improvement on NaturalQuestions. On the other hand, the performance of most
> extractive models seems to peak around 10 to 20 passages" — §4, *Scaling with number of passages*

**The K-scaling number.** A 10× increase in K buys 3.5–6 EM points, i.e. roughly +1.1–1.8 points per
doubling of K, and the curve (Fig. 3) is still rising at K=100. FiD is the only architecture in this
lane that does not saturate by K≈20. SCMD's K=64 sits inside the range where FiD still improves.

> "In Table 2, we report the performance obtained by training with different numbers of passages,
> while testing with 100 passages. We observe that reducing the number of training passages leads
> to a decrease of accuracy. Further, we propose to finetune the previous models using 100 passages
> for 1000 steps. This allows to reduce the accuracy gap, while using significantly less
> computational resources: we can reach 46.0 EM on NaturalQuestions, using 147 GPU hours, compared
> to 425 GPU hours when training on 100 passages." — §4, *Impact of the number of training passages*

**The most actionable result in this lane.** Table 2 (NQ dev, all tested at 100 passages):

| training passages | 5 | 10 | 25 | 50 | 100 |
|---|---|---|---|---|---|
| w/o finetuning | 37.8 | 42.3 | 45.3 | 45.7 | 46.5 |
| + 1000 steps @ 100 | 45.0 | 45.3 | 46.0 | 46.0 | — |

Training at K=25 then finetuning at K=100 for 1,000 steps reaches **46.0 vs 46.5** — 98.9% of full
quality for **147/425 = 34.6%** of the GPU hours, a **2.89×** saving. Mapped onto SCMD: the encoder
is 5,248 of the 5,632 tokens per example and is ~64% of forward FLOPs (see `dejong2023fido`), so
training the pilot at K=16 and finetuning at K=64 would cut most of a 21.5-hour pilot. Note the
*untuned* K=5 → 100 gap is 8.7 EM, so the finetune is not optional — without it, training-K must
equal test-K.

> "More precisely, each retrieved passage and its title are concatenated with the question, and
> processed independently from other passages by the encoder. We add special tokens question:,
> title: and context: before the question, title and text of each passage." — §3, *Reading*

**SCMD diverges from FiD here, and the divergence is free to reverse.** FiD prepends the *question*
to every passage, so each passage is encoded **conditioned on the query**; SCMD encodes the TARGET
as a 65th independent sequence and the premises with no knowledge of what is being proved. The
encoder therefore has to produce one representation of a premise that serves every possible target.
Prepending TARGET to each slot — `[τ ; β_i]`, one encoder pass per slot as now — **preserves
permutation invariance over `{β_i}` exactly** (the added prefix is the same object in every slot, so
permuting slots still permutes the memory identically) while giving the encoder the one piece of
context that determines whether a premise is relevant. The cost is real and must be priced: each
slot grows from `Lp` to `Lt + Lp = 208`, so encoder attention pair-ops go `64×80² + 128² ≈ 426k` →
`64×208² ≈ 2.77M` (6.5×) and the memory grows 5,248 → 13,312 positions unless the target's copies
are dropped from the memory after encoding (they can be: keep only the `Lp` premise positions of
each slot, which restores the 5,248-position memory at 2.6× encoder FLOPs). `wang2025pine` Table 2
is the evidence that letting the retrieved items see *something* beyond themselves is worth a great
deal; conditioning on the target is the invariance-preserving half of that.

> "For both training and testing, we retrieve 100 passages (unless said otherwise), and truncate
> them to 250 word pieces." — §4, *Technical details*

100 passages × 250 word pieces = a 25,000-token memory, ~4.8× SCMD's 5,248, at d=768 (T5-base).
Per-item budget 250 against SCMD's `Lp=80`; but a Wikipedia passage is prose with redundancy, and a
truncated Lean signature loses a binder outright.

## Caveats
- **220M/770M T5, *finetuned from a pretrained checkpoint*, on 64 V100s.** SCMD is 47M/145M
  **from scratch** on one 4090. The K-scaling curve is a property of a model that already has a
  language prior; a from-scratch 47M model has to learn to use 64 slots from 192,836 examples, and
  nothing here says it can. Treat "+1.1–1.8 EM per doubling of K" as an upper bound on the shape,
  not a transferable magnitude.
- **The decoder is causal and autoregressive** (greedy decoding, 32-token answers). SCMD's decoder
  is bidirectional over 384 positions and runs 32–64 denoising passes. The FLOP and
  memory-bandwidth balance is therefore completely different — see `dejong2023fido` for the
  arithmetic redone at SCMD's shape.
- **One passage is sufficient by construction in FiD's setting** (the answer is a span in one of
  them). SCMD's BASE carries a *sufficiency guarantee over the set* — several premises are jointly
  required — so the aggregation demand on the decoder is strictly higher, which cuts in favour of
  the FiDO asymmetric-decoder prescription.
- **No permutation-invariance claim.** FiD's passages arrive in retriever-rank order and the encoder
  sees a rank-correlated ordering; nothing here tests order-invariance. `wang2025blockattention` and
  `wang2025pine` are the papers that do.
