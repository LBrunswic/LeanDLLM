# cuconasu2024powerofnoise — The Power of Noise: Redefining Retrieval for RAG Systems

Florin Cuconasu, Giovanni Trappolini, Federico Siciliano, Simone Filice, Cesare Campagnano,
Yoelle Maarek, Nicola Tonellotto, Fabrizio Silvestri
SIGIR 2024 · arXiv:2401.14887 · fetched 2026-08-03 · `pdf/2401.14887.pdf`

## Substantiates
- **whitepaper §7.1** — the composition of the K=64 slot set: how many distractors, of what kind,
  and where. SCMD's `retrieval_hard` tier draws BM25 top-scoring non-dependencies; this paper
  measures exactly that class of distractor against random ones and finds the ordering it did not
  expect.
- **§10 R2** — the risk that hard negatives make the task harder rather than more discriminative.
- **§7.1 GAP-M2-002** — corroborates re-deciding `k1`/`b` against downstream accuracy rather than
  mean rank, from an independent direction.

## Verified quotes

> "One counter-intuitive finding of this work is that the retriever's highest-scoring documents that
> are not directly relevant to the query (e.g., do not contain the answer) negatively impact the
> effectiveness of the LLM. Even more surprising, we discovered that adding random documents in the
> prompt improves the LLM accuracy by up to 35%." — abstract

> "A critical observation emerging from this analysis is a clear pattern of progressive accuracy
> degradation as the number of distracting documents included in the context increases. This was
> observed across all LLMs, with accuracy deteriorating by more than 0.38 (−67%) in some cases. Even
> more importantly, adding just one distracting document causes a sharp reduction in accuracy, with
> peaks of 0.24 (−25%)" — §5.1

**The distractor-count curve, and it is steep at the near end.** One high-scoring non-answer document
costs up to 0.24 absolute accuracy; the full set costs up to 0.38 (−67%). SCMD ships **~61
distractors per example** (S3: mean `|deps|` 2.5955 against K=64). Nothing in this paper is measured
at 61.

> "we used ADORE [59], a state-of-the-art retriever trained with "dynamic hard negatives", to select
> the distracting documents. In scenarios with 1, 2, and 4 distracting documents in the [I, a, ⋆, Q]
> setting with Llama2, we obtain an accuracy of 0.4068, 0.3815, and 0.3626, respectively. This is
> significantly lower than the baseline accuracy of 0.5642, where no distracting documents were
> included, and than the results obtained with Contriever in the same settings. We conclude from
> this that distinguishing between relevant and distracting information is a hard problem that
> cannot be mitigated simply by changing the dense retrieval method at this stage." — §5.1

**The harder the negative, the worse the damage — and a better retriever makes it worse, not
better.** ADORE (hard-negative-trained) distractors cost more than Contriever's at every count.
SCMD's `retrieval_hard` tier is built from the *head* of the BM25 ranking, which is where this
effect lives, and S7 measured the gold↔hard gap as **negative** (gold 32.6674 vs 54.4892 mean rank)
— i.e. SCMD's hard negatives are lexically *closer* to the target than its gold premises are. The
whitepaper reads that as good for R2 ("the tier is not filterable by lexical score"); this paper is
the reminder that the same property is what makes the tier expensive.

> "The accuracy is higher when the gold document is near the query, lower when the gold document is
> furthest from it, and lowest when the gold document is placed in the middle of the context. For
> instance, Llama2, with 18 distracting documents, reaches an accuracy of 0.37, 0.23, and 0.17,
> respectively." — §5.2

Near/far/mid = 0.37 / 0.23 / 0.17, a **2.2× spread from position alone** at 18 distractors. Another
independent measurement of the bias SCMD's structural invariance removes (see `liu2024lostinmiddle`,
`wang2025pine`).

## Caveats
- **Training-free prompting of Llama2-7b, Phi-2, MPT and Falcon with 2k–4k context windows.** No
  model is trained with distractors present. SCMD trains with ~61 distractors in *every* example
  from step 1, which is precisely the condition under which a model can learn to ignore them — and
  is the whole point of §7.1's tiers. This paper measures the *deployment* penalty of distractors on
  an unadapted model, not the *training* effect of them on an adapted one. Confidence in transfer:
  **low for magnitudes, medium for the ordering** (hard negatives worse than random).
- **The "random documents help by up to 35%" result is the paper's headline and almost certainly
  does not transfer.** It is attributed to the LLM being jolted out of over-attending to a
  plausible-looking distractor. SCMD has no such prior and does not select its distractors from a
  general web corpus.
- **One gold document, answer-containing, span-extractable.** SCMD's `BASE` carries a *set*
  sufficiency guarantee with mean 2.6 gold premises, so "the gold document" is not a well-defined
  object and the near/mid/far geometry has no SCMD analogue at all.
- **Maximum 18–20 documents** (context-window bound). SCMD's K=64 is 3× beyond the measured range,
  and the curves were still falling.
