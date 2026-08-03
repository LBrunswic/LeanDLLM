# wang2025pine — Eliminating Position Bias of Language Models: A Mechanistic Approach

Ziqi Wang, Hanlin Zhang, Xiner Li, Kuan-Hao Huang, Chi Han, Shuiwang Ji, Martin Wattenberg,
Sham Kakade, Heng Ji
ICLR 2025 · arXiv:2407.01100 · fetched 2026-08-03 · `pdf/2407.01100.pdf`

## Substantiates
- **whitepaper §5.1** — the size of the position bias SCMD's structural invariance buys out, *and*
  the measured cost of buying it out the way SCMD does. This is the one paper in the lane that
  compares two *different* invariant architectures head to head.
- **§9's `shuffled` ablation** — the baseline magnitude a non-invariant model shows.

## Verified quotes

> "Position bias is quite common in RewardBench, and can be up to 48.0%. Larger models have less
> position bias, however, the position bias could still on average affect up to 10% data." — §4.2

The bias magnitude, and the scale trend: **smaller models are more position-biased.** SCMD is
47M–145M — far below anything in this paper — so if SCMD's invariance were learned rather than
structural, this is the regime where it would be learned worst.

> "Both bidirectional attention mask and position re-assignment" — §3.3, *takeaways*

> "Previous work PCW (Ratner et al., 2023) adopts a different way: it masks the inter-document
> attention instead of making it bidirectional (Figure 3, middle and right). Accordingly, it adopts
> a simplified position re-assignment method of ours: putting all documents in the same positions.
> However, masking all inter-document attention loses contextual information" — §3.4

**This is SCMD's architecture, named and measured.** SCMD encodes each `BASE` slot independently:
inter-premise attention is masked and every slot gets the same positions `0…79`. That is PCW.
Table 2 (RewardBench, Reasoning / Full Set):

| | LLaMa-3-8B-Instruct | Qwen1.5-7B-Chat |
|---|---|---|
| NIA (no inter-document attention) | 55.9 / 61.9 | 51.4 / 56.8 |
| **PCW** (NIA + shared positions — invariant, **= SCMD**) | 56.5 / 61.7 | 53.4 / 55.2 |
| SP | 55.4 / 60.8 | 52.4 / 55.4 |
| **PINE** (bidirectional inter-doc attention + attention-ranked positions — also invariant) | **73.4** / **66.7** | **63.0** / **61.5** |

> "Results on Table 2 show that PINE achieves the best performance and largely outperforms the best
> baselines by ∼ 5%, and outperforms NIA even if NIA is placed in the extreme case. On the reasoning
> subset, this performance gap becomes much even greater. The results reveal that masking
> inter-document attention mask is much less effective than bidirectional inter-document attention
> mask applied in PINE." — §4.2

**The contradiction, stated plainly: permutation invariance is not the same thing as independent
encoding, and SCMD has conflated them.** Both PCW and PINE are provably invariant over document
order (Theorem 1); PINE reaches it by letting documents attend to each other bidirectionally and
removing position-dependence from the *ordering* instead, and beats PCW by **+16.9 on the reasoning
subset and +4.8 on the full set** at 8B. If SCMD wants invariance, blocking inter-premise attention
is one way to get it and — on this evidence — the weaker one.

> "the extra big O computation complexity to obtain hidden states is [O(nk log k)], where n and k
> denote text length and the number of input documents, respectively." — §3.4, *Inference Cost*

(The PDF's math font maps the delimiters of `\mathcal{O}(...)` to `p`/`q`, so `pdftotext` returns
`Opnklogkq`; the formula is restored in brackets.)

The price of PINE's route. At SCMD's `k=64`, `k log k = 384` — a 64× blow-up over the `k`-linear
independent pass, which on a single 24 GB card is almost certainly out of reach. The
**invariance-preserving middle option is the one to take instead: condition each slot on the TARGET
(`izacard2021fid`, §3) without letting slots see each other.** That recovers the "documents are not
encoded in a vacuum" half of PINE's advantage at 2.6× encoder FLOPs rather than 64×, and keeps the
permutation-invariance proof intact.

## Caveats
- **Training-free, on pretrained causal instruction-tuned LMs at 7B–72B.** NIA and PCW are applied
  to models that were *pretrained with full causal attention*, so their low scores conflate "masking
  inter-document attention is bad" with "this model was never trained for it".
  **`wang2025blockattention` is the decisive counter-evidence**: block attention averages 49.9% over
  four RAG benchmarks when imposed on a full-attention model and **70.0% after 500–1,000 steps of
  adaptation, against 71.3% for the matched full-attention model** — a −1.3 residual instead of a
  −16.2 collapse. SCMD trains from scratch with independent encoding, i.e. it is in
  Block-Attention's adapted condition, not PINE's mismatched one. The +16.9 should therefore be
  read as an **upper bound that is probably mostly train/test mismatch** — but the two papers
  measure different things (Block-Attention never allows inter-block attention *in the adapted
  model* either, so it cannot rule out that inter-block attention would have been better still).
  Neither paper runs the experiment SCMD needs: *trained-from-scratch* block vs full inter-item
  attention at matched compute. That is a real gap.
- **RewardBench with k=2 candidates and retrieval QA with k=20.** SCMD has k=64 with ~2.6 relevant
  slots. The `O(nk log k)` cost the paper calls "acceptable since k is usually small" is not small
  at 64.
- **Everything is decoder-only and causal.** SCMD's encoder is already bidirectional, so PINE's
  first ingredient (make it bidirectional) is free; only the sorting/re-assignment is the cost.
