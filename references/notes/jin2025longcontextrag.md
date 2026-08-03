# jin2025longcontextrag — Long-Context LLMs Meet RAG: Overcoming Challenges for Long Inputs in RAG

Bowen Jin, Jinsung Yoon, Jiawei Han, Sercan Ö. Arık (Google Cloud AI Research / UIUC)
ICLR 2025 · arXiv:2410.05983 · fetched 2026-08-03 · `pdf/2410.05983.pdf`

## Substantiates
- **whitepaper §7.1 — how quality scales with the number of retrieved items, beyond `hsia2025ragged`
  and `izacard2021fid`.** This is the paper that finds the curve is **non-monotone**, names the
  cause (hard negatives), and — crucially for SCMD — shows the shape **depends on which retriever
  produced the negatives**. SCMD's `retrieval_hard` tier is BM25, which is this paper's *weak*
  retriever arm, and that is the arm with no inverted U.
- **§10 R2 / GAP-M2-002** — it is direct evidence for the gap's own conclusion that `k1`/`b` should
  be re-decided against end-to-end performance rather than a retrieval proxy.
- **§8.1 — it validates SCMD's training regime.** SCMD trains on `K = 64` with ~61 distractors from
  step 1; this paper's "implicit robustness fine-tuning" is that idea applied post-hoc, and it works.

## Verified quotes

> "our empirical findings demonstrate that for many long-context LLMs, the quality of generated
> output initially improves first, but then subsequently declines as the number of retrieved passages
> increases. This paper investigates this phenomenon, identifying the detrimental impact of retrieved
> "hard negatives" as a key contributor." — abstract

> "1) Strong Retriever (e5): Across all LLMs, increasing the number of retrieved passages initially
> improves performance, but then leads to a sharp decline or plateau. 2) Weak Retriever (BM25):
> Performance generally exhibits a continuous increase or a slight decrease as the number of
> retrieved passages increases." — §3.1

> "The effectiveness of increasing retrieved context size in RAG depends on the strength of the
> retriever. With a strong retriever, performance exhibits an "inverted-U pattern", while a weak
> retriever shows more consistent, albeit potentially limited, improvement." — §3.1

> "This degradation is more pronounced using a retriever (e5) that exhibits higher recall@k on NQ
> compared to BM25 (Recall@40 is 0.90 with e5 and 0.73 with BM25)." — Figure 1 caption

**This is a *favourable* re-pricing of two SCMD decisions at once, and it should be read carefully
because the mechanism is inverted relative to intuition.**

1. **A better retriever produces worse end-to-end performance at large `K`.** The e5 arm has
   Recall@40 = 0.90 against BM25's 0.73 and *degrades harder*. GAP-M2-002 chose `k1 = 20, b = 1` on
   mean-rank-of-true-deps and recorded that recall@10 disagreed (peaks at `k1 = 3.0`, 0.2609, falling
   to 0.2356 at the selected `k1 = 20`). **This paper says the disagreement may not be a defect
   at all**: the head of the ranking is where hard negatives concentrate, and a tier tuned to
   maximise head recall is a tier tuned to maximise hard negatives.
2. **SCMD is structurally outside the failure mode.** The inverted U appears because raising `K`
   raises recall *and* introduces negatives that displace the gold. **SCMD's `BASE` carries a
   sufficiency guarantee — the gold premises are in the slot set by construction, not by retrieval
   luck.** Raising `K` in SCMD adds negatives at zero recall benefit, which is the *pure* negative
   arm this paper isolates in §3.3 ("holding the golden passage constant and intentionally
   excluding" the rest). That arm still degrades. **So `K = 64` is a cost SCMD pays for deployment
   realism, and this paper is where its price is measured, not a free parameter.**

> "Even when relevant information is available, the presence of hard negatives can mislead the LLMs
> and hinder their ability to generate accurate answers." — §3.2

> "The contrasting performance trends observed with e5 and BM25, despite the former's higher
> precision, reveal that precision alone is an inadequate measure of retrieval quality in this
> context, when the end-to-end performance is considered." — §3.2

### The training arm, which is SCMD's default

> "This approach aims to implicitly enhance the LLM's robustness to hard negatives by exposing it to
> a diverse range of retrieved contexts during fine-tuning, thus enabling it to learn to effectively
> identify and utilize relevant information even in the presence of noise." — §5.1

> "Robustness to hard negatives: the curve of RAG FT is generally flatter than that of the chat
> model, which demonstrates that our finetuned LLM is more robust to the hard negatives as the number
> of retrieved passages increases." — §5.1

**Training with the distractors present flattens the inverted U.** SCMD does this from step 1, on
every example, with a per-epoch redraw. That is the strongest form of the intervention this paper
measures, and it is the reason the inverted-U result should be read as "here is why `K` has a cost"
rather than "here is why `K = 64` is wrong".

> "an LLM trained with BM25 generalizes better to Contriever, while an LLM trained with e5
> generalizes better to BGE. This observation suggests that "hard negatives" exhibit different
> characteristics depending on the employed retriever, and training with a specific retriever
> implicitly equips the LLM to better handle similar types of hard negatives." — §5.3

**A robustness caveat for §9's ablations, and a note for the deployment-realism arm (R12/R15):**
robustness to hard negatives is *retriever-specific*. A model trained against BM25-hard distractors
learns BM25's failure modes. If SCMD is ever deployed behind a dense premise retriever
(`mikula2024magnushammer`, `zhu2025premise`), this paper predicts the distractor robustness will not
fully transfer, and the fix it measures is **mixed-retriever training data** — which is a corpus
decision, not a model one.

## Caveats
- **Off-the-shelf and fine-tuned LLMs at 9B–12B plus Gemini-1.0-Pro/1.5-Flash**, in-context, causal.
  No from-scratch arm, no encoder-decoder arm, nothing below 9B.
- **Passages are Wikipedia paragraphs; queries are open-domain QA.** SCMD's items are Lean
  statements and its query is a theorem. Whether a mathlib lemma that is lexically close to the
  target is a "hard negative" in this paper's sense is exactly what GAP-M2-002's **negative** gold↔hard
  gap (−21.8217 at `k1 = 20, b = 1` over 1,920 targets [m]) says is *not* answerable lexically.
- `K` ranges over roughly 5–100 passages depending on model context; the curve's peak is
  model-dependent and no single `K` is recommended.
- Single-seed fine-tuning runs; the flatness claim in §5.1 is read off curves, not a fitted slope
  with an interval.
