# chen2024densex — Dense X Retrieval: What Retrieval Granularity Should We Use?

Tong Chen, Hongwei Wang, Sihao Chen, Wenhao Yu, Kaixin Ma, Xinran Zhao, Hongming Zhang, Dong Yu
EMNLP 2024 · arXiv:2312.06648 · fetched 2026-08-03 · `pdf/2312.06648.pdf`

## Substantiates
- **whitepaper §5.2 / §8.1** — the `K × Lp` budget split. SCMD spends `64 × 80 = 5,120` encoder
  positions on premises and has moved `Lp` twice (32 → 64 → 80), each time paying the cost of a
  longer encoder. This is the only paper found that holds the *total* token budget fixed and varies
  the granularity of the units filling it.
- **`Lp` / GAP-F2-001** — the framing under which the `Lp` decision is not "how much do we truncate"
  but "how do we allocate a fixed budget across a fixed number of items".

## Verified quotes

> "we follow an evaluation setup where the maximum number of retrieved tokens is capped at l = 100
> or 500, i.e. only the top l tokens from passage, sentence, or proposition level retrieval are fed
> into the language model as input." — §6

> "To fairly compare different granularity with the same computation budget, we limit the number of
> retrieved tokens for input to the language model at l = 100 or 500 tokens. Our results suggest
> that retrieval by finer-grained units enables a higher density of question-related information in
> the prompts, leading to better performance." — §6

> "Using propositions rather than passages in the prompts, the four dense retrievers—SimCSE,
> Con-Retriever, DPR, and GTR—improve by +4.1, +3.2, +2.7, and +2.8 in the EM@500 score. The
> improvements for using sentences over passages for the four retrieval models are +2.4, +2.1, +2,
> and +1.6, respectively." — §6.1

(The published PDF sets "Con-Retriever" across the line break; the retriever is **Contriever**, as
it is spelled in the other seventeen occurrences. Quoted as printed.)

**The budget-allocation result: at a fixed total token budget, more and shorter beats fewer and
longer, by +1.6 to +4.1 EM.** The mechanism the paper names is information density — a 100-word
passage carries one useful fact and 90 words of context.

**Two SCMD consequences, one of which is a live inefficiency.**
1. *SCMD's units are already atomic.* A premise statement is a proposition; there is no coarser
   packaging to break down. So the headline gain is unavailable — SCMD is already at the granularity
   this paper recommends, which is a point in favour of the current design.
2. *But SCMD pays the passage-shaped cost anyway, through padding.* `Lp = 80` is a fixed per-slot
   allocation, and S8b measured the mixed cited-premise population at **34.483 tokens mean for
   SOURCE and 78.499 for the hypothesis-style rendering**. On the SOURCE surface that is **~57% of
   the 5,120 premise positions spent on padding**; the encoder's `12·n_s·d²·L` cost is paid per
   position, padded or not, and a block-diagonal encoder over 64 independent sequences is exactly
   the architecture in which variable-length packing is easy (no cross-premise attention to mask
   around). **Actionable: measure the realised token occupancy of `corpus_v2`'s slots and, if it is
   near 43%, sort-and-bucket slots by length so the encoder's padded token count tracks the data
   rather than the worst case.** That is a throughput change with no modelling risk, and it is
   worth more than the `Lp` decision it makes cheaper.
3. *And it reframes the `Lp` ladder.* The `Lp = 64 → 80` move was decided by
   `premise_under_lp_frac_min = 0.90` on a *coverage* criterion. This paper says the objective that
   matters is downstream accuracy at a fixed budget, and that shorter-but-denser wins — which argues
   for *keeping* `Lp` low and accepting the tail loss, provided the 5.6% of premises that do not fit
   are not disproportionately the *cited* ones. S8b's citation-weighted column (0.967 at `Lp=80` vs
   0.941 at 64) is the right statistic and it is already measured.

## Caveats
- **The units are natural-language propositions produced by a fine-tuned generation model, retrieved
  by dense dual encoders, consumed by LLaMA-2-7B with four-shot prompting.** No component matches
  SCMD. The transferable content is the *experimental design* (hold the budget, vary the split) and
  the direction of the result, not the +4.1.
- **Truncation here is at the corpus-unit boundary, never mid-unit.** SCMD truncates a Lean type
  mid-expression at `Lp`, which does not produce a shorter valid premise — it produces an
  unparseable one. The paper's "finer granularity" is a *re-segmentation*, not a truncation, and
  nothing here says what truncating an atomic unit costs. **That question remains unanswered by the
  literature in this lane** and is a genuine gap: the cost of SCMD's 5.6% is not bounded by anything
  found here.
- **EM@l is measured on the retrieval + prompting pipeline, not on a trained reader.** A trained
  model can learn to use a partially-truncated slot; a prompted one cannot.
