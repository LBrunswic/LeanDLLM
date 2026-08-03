# krell2022packing — Efficient Sequence Packing without Cross-contamination: Accelerating Large Language Models without Impacting Performance

Mario Michael Krell, Matej Kosec, Sergio P. Fonseca, Andrew Fitzgibbon (Graphcore)
arXiv preprint (v2, Oct 2022) · arXiv:2107.02027 · fetched 2026-08-03 · `pdf/2107.02027.pdf`

## Substantiates
- **whitepaper §5.2 / §5.4 — question (c): what does SCMD's padding actually cost?** SCMD's encoder
  is `K = 64` slots × `Lp = 80` = 5,248 positions, and a slot holds one rendered Lean premise whose
  SOURCE mean is **34.483 tokens [m]** against an 80-token budget. **Roughly half of the encoder is
  `<pad>` by construction**, which is the same regime this paper measures on Wikipedia-512, and it is
  the reason §5.4's PENDING ms/step figure is not simply "the old one times 5,248/2,176".
- **§5.1 — the vocabulary for what SCMD's block-diagonal encoder mask *is*.** "Cross-contamination"
  is this paper's term for tokens of one packed item attending to another; SCMD forbids it
  structurally, and this paper prices the masking scheme that enforces it.

## Verified quotes

> "We show in this paper that the variation in sequence lengths in common NLP datasets is such that
> up to 50% of all tokens can be padding. In less common, but not extreme, cases (e.g. GLUE-cola
> with sequence length 128), the ratio is up to 89%." — abstract

> "Existing methods to address the resulting inefficiency are complicated by the need to avoid
> 'cross-contamination' in self-attention, by a reduction in accuracy when sequence ordering
> information is lost, or by customized kernel implementations only valid for specific
> accelerators." — abstract

> "To put things into perspective, the sequence length 512 dataset contains 8.33 billion tokens, of
> which 4.17 billion are padding tokens." — §2

### Table 1 — packing efficiency and the price of the mask (BERT phase 2, Wikipedia-512, IPU)

| depth | algorithm | EFF (%) | packing factor `p` | OH (%) | realized speed-up |
|---|---|---|---|---|---|
| 1 | NONE (baseline) | **50.0** | 1.00 | 0.000 | 1.000 |
| ≈10 | GREEDY (T5-style concat) | ≈78 | ≈1.6 | ≈4.48 | ≈1.5 |
| 3 | SPFHP | 89.4 | 1.79 | 4.287 | 1.716 |
| 3 | **NNLSHP** | **99.7** | **2.00** | **4.287** | **1.913** |
| max | SPFHP | 99.6 | 1.99 | 4.477 | 1.905 |

> "With overhead (OH), we denote the percentage decrease in throughput due to changes to the model to
> enable packing (such as the masking scheme introduced in Section 3.2.2)." — §4.1

**The number to carry into P4 is OH ≈ 4.3%.** That is the measured throughput cost of the
*block-diagonal attention mask plus the per-item loss unpacking* — i.e. of the exact machinery SCMD's
encoder needs — against the dense-attention baseline, at BERT-base scale with 512-token sequences.
It is stable across packing depths 2, 3, 4 and 8 (4.283 → 4.481), so it is a fixed cost of the
scheme, not a function of how many items share a sequence. `zhao2024seqcomposition` independently
measures **4.0%** for the same construction at 1.3B in a different framework; two measurements, two
accelerators, two scales, the same number.

> "Thus, by avoiding processing the padding tokens one can get a 2x speed-up for phase 2." — §1

> "predictive performance is preserved as if no packing was used — but speed significantly increases,
> especially since the adjustments come with an overhead of less than 5%. We prove in our experiments
> that downstream performance is not impacted by packing and that the anticipated 2x acceleration can
> be achieved." — §5

### Why un-padding is not the free lunch it looks like

> "A stated advantage of such implementations is the ability to avoid computing the complete (512 x
> 512) attention matrix. This provides additional computational savings compared to packing, where
> the attention matrix is computed in its entirety and then masked. Because of these additional
> savings, un-padding can exceed the theoretical upper bound for speed-up from packing (2.013 on
> Wikipedia)." — §4.4

> "While un-padding implementations are highly sophisticated and are able to completely circumvent
> the processing of padding tokens, they introduce a significant overhead due to the multiple GPU
> kernel launches (i.e., one kernel per sequence rather than one kernel per batch)." — App. J

> "As a result of the dynamic nature of the approach, the processing time with un-padding is
> different for each sequence in the batch, and the amount of time required to process a batch of
> sequences will be determined by the processing time of the longest sequence in the batch" — §4.4

**The load-imbalance objection does not bind on SCMD, and that is worth stating explicitly.** It is
an argument about *many* accelerators waiting on each other; SCMD trains on **one** RTX 4090. On a
single device un-padding is strictly better than packing in this paper's own Figure 5 — it "can
exceed the theoretical upper bound for speed-up from packing". **So the right target for SCMD is
varlen/un-padded attention (`dao2024flashattention2`, `zhai2023bytetransformer`,
`dong2024flexattention`), not bin-packing**, and this paper is the source that says why the usual
objection to it is a cluster objection.

## How the numbers map onto SCMD, and where the mapping stops

- **Krell's 50% padding on Wikipedia-512 is an accident of the corpus. SCMD's is a design decision**
  — `Lp` was pre-registered as the smallest ladder rung clearing `premise_under_lp_frac_min = 0.90`,
  and clearing it at **0.9439 at `Lp = 80` [m]** necessarily means the *typical* premise is far below
  80. A coverage gate on the tail sizes the budget for the tail; the mean pays for it every step.
- **The 2× is an upper bound SCMD cannot fully collect.** Krell's speed-up is on a model whose cost
  is dominated by 512²-attention plus per-token FFN. SCMD's per-slot attention is 80², already
  negligible; almost all of SCMD's encoder cost is the per-position FFN and projections, which scale
  *linearly* in real tokens. Removing pad positions from those layers is the recoverable part, and
  it is roughly the padding fraction — i.e. the honest expectation is **"up to ~1.8× on the encoder
  stack", not "2× end to end"**, since the decoder (`Ly = 384`, dense) and cross-attention are
  unaffected.
- **The order argument is inverted for SCMD.** Krell warns of "a reduction in accuracy when sequence
  ordering information is lost". Losing order across items is precisely what SCMD wants
  (`ruoss2023randomized`, `wagstaff2019limitations`), so the one accuracy risk this paper raises
  about packing is not a risk here.

## Caveats
- **IPU (Graphcore MK2), not GPU.** SORT is reported as unusable on IPU ("OH 100%") purely because
  changing tensor shapes recompiles the graph; on a GPU sorted batching is cheap. Every throughput
  number is accelerator-specific — the *efficiency* and *padding-fraction* numbers are not.
- BERT-base/large, MLM + NSP, phase-2 pre-training only. Encoder-only, bidirectional — closer to
  SCMD's encoder than most of Tier G, and still a different objective.
- The paper never published at a peer-reviewed venue; v2 (Oct 2022) is the archived version, and the
  results were independently reproduced on Habana Gaudi per §4.1.
