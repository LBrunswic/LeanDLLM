# zhao2024seqcomposition — Analysing The Impact of Sequence Composition on Language Model Pre-Training

Yu Zhao, Yuanbin Qu, Konrad Staniszewski, Szymon Tworkowski, Wei Liu, Piotr Miłoś, Yuxiang Wu,
Pasquale Minervini (Edinburgh / Xiaomi AI Lab / Warsaw / Weco AI)
ACL 2024 · arXiv:2402.13991 · fetched 2026-08-03 · `pdf/2402.13991.pdf`

## Substantiates
- **whitepaper §5.1 — the direct measurement of SCMD's core structural choice on the *quality* axis.**
  `wang2025blockattention` measures block-diagonal attention over retrieved items in a *finetuned*
  8B model; this paper measures it in **pre-training from scratch at 1.3B on 150B tokens**, which is
  the setting SCMD is in (a model that never sees full cross-item attention at any point).
- **§5.4 — the second independent measurement of what the block-diagonal mask costs in throughput.**
  4.0%, against `krell2022packing`'s 4.287% on different hardware, a different framework and a
  different scale.

## Verified quotes

> "In this work, we find that applying causal masking can lead to the inclusion of distracting
> information from previous documents during pre-training, which negatively impacts the performance
> of the models on language modelling and downstream tasks. In intra-document causal masking, the
> likelihood of each token is only conditioned on the previous tokens in the same document,
> eliminating potential distracting information from previous documents and significantly improving
> performance." — abstract

> "We pre-train 1.3B parameters models using context windows of 2,048 (referred to as 2K) and 8,192
> (8K) tokens. We use the same set of documents with the difference in pre-training sequence
> composition to pre-train models" — §3.1

**A clean control: same documents, same token budget, same architecture; only the mask and the
packing strategy change.** Four arms — `MixChunk` (random concatenation), `UniChunk` (one source per
chunk), `BM25Chunk` (retrieval-grouped concatenation) and `IntraDoc` (block-diagonal per document).

### Table 2 — in-context learning accuracy, 7 classification datasets, 16 demonstration seeds

| context | MixChunk | UniChunk | BM25Chunk | IntraDoc |
|---|---|---|---|---|
| 2K | 10.33 | 11.12 | 11.34 | **11.60** |
| 8K | 7.99 | 7.92 | 8.23 | **10.99** |

**The 8K row is the one that matters for SCMD, and the gap widens with context length**: `IntraDoc`
beats every concatenation arm by **+3.00 points (+37.5% relative)** at 8K against +1.27 at 2K.
SCMD's encoder holds 64 items in 5,248 positions — deep into the regime where the paper says
cross-item contamination is most expensive.

> "We also note that intra-document causal masking significantly improves the knowledge memorisation
> ability, especially for 8K models, where I NTRADoc improves EM by +12.3%" — §4.2

> "I NTRADoc obtains the best average accuracy in" [context utilisation] — §4.3

**`IntraDoc` is best or tied-best on all three axes the paper measures** — in-context learning,
knowledge memorisation and context utilisation — and its margin *grows* with context length. That is
the strongest published statement that SCMD's no-cross-premise-attention encoder is a quality choice
and not merely a throughput or invariance concession.

### The price

> "Previous works" [Brown et al., 2020; Pagliardini et al., 2023] "argued that dynamic
> sequence-specific sparse masking reduces training efficiency. Compared to causal masking, we
> observe a 4.0% efficiency degradation on intra-document causal masking in our implementation" — §3.1

> "We show that intra-document causal masking is an effective method to improve the performance while
> decreasing the pre-training efficiency. We use FlashAttention2 (Dao, 2023) to implement
> intra-document causal masking masking without sacrificing too much efficiency (discussed in
> Appendix A). Still, we do not propose a method to solve this efficiency issue completely."
> — Limitations

**4.0% at 1.3B on a LLaMA implementation using FlashAttention-2, against `krell2022packing`'s 4.287%
at BERT scale on an IPU with a hand-written masking scheme.** Two measurements, two accelerators,
two scales, two frameworks, the same answer to within 0.3 points. **P4 can budget the encoder's
block-diagonal mask at ~4% and stop asking.** (SCMD's better option is to avoid the mask entirely by
folding the slot axis into the batch — see `dong2024flexattention` — in which case the 4% is not paid
at all, but 4% is the ceiling if the mask route is taken.)

## Where this over-reads for SCMD, and where it under-reads

- **Over-reads:** the mechanism the paper identifies is *distraction* — a token conditioning on an
  unrelated previous document. SCMD's premise slots are not unrelated: 3 of 64 are gold and the rest
  are BM25-hard, sibling or random distractors drawn against the same target. The paper's own
  `BM25Chunk` arm shows that *related* neighbours recover much of `IntraDoc`'s gain at 2K
  (11.34 vs 11.60), which is the arm closest to SCMD's slot population. So the quality margin SCMD
  should expect from independence is smaller than the 8K numbers suggest.
- **Under-reads:** SCMD's reason for independence is not distraction at all — it is **permutation
  invariance**, which this paper never tests. `IntraDoc` still gives every document a distinct global
  position; SCMD gives every slot the *same* positions. The two properties are separable, and
  `wang2025blockattention` §3.5 measures the position half (~2 points, in a setting where the order
  is informative — SCMD's is not).
- **The objective is causal next-token prediction.** SCMD's encoder is bidirectional and never
  predicts anything; "the likelihood of each token is only conditioned on the previous tokens in the
  same document" has no direct analogue. What transfers is the *masking topology*, not the likelihood
  argument.

## Caveats
- 1.3B parameters, 150B tokens of SlimPajama, single epoch. SCMD is 47–145M on 31.6M tokens repeated
  100×. Scale and data regime both differ by orders of magnitude.
- Downstream numbers carry standard deviations over demonstration seeds but **one pre-training seed
  per arm** — the ±0.4–1.5 subscripts in Tables 2–4 are demonstration variance, not training variance.
  `zhao2026stilltransfer`'s noise-floor argument applies.
- `BM25Chunk` is a *data* intervention and `IntraDoc` an *architectural* one; the paper reports them
  side by side but never combined, so their composition is unmeasured.
