# joshi2020spanbert — SpanBERT: Improving Pre-training by Representing and Predicting Spans

Mandar Joshi, Danqi Chen, Yinhan Liu, Daniel S. Weld, Luke Zettlemoyer, Omer Levy
TACL 2020 · arXiv:1907.10529 · fetched 2026-08-03 · `pdf/1907.10529.pdf`

## Substantiates
- **whitepaper §6 — the origin of span-vs-token masking as a controlled ablation**, and the source of
  the geometric span-length distribution every later system (BART, T5, UL2) either copies or
  deliberately departs from. SCMD's `p_tac = 0.5` is a span/token *mixture*; SpanBERT is the arm of
  that mixture measured alone, against the token arm, with everything else held.
- **§6 — the one result that argues for the mixture rather than for spans.** Span masking is *not*
  uniformly better: it loses to subword-token masking on the task requiring long-range referential
  binding. A 50/50 mixture is a hedge against exactly that, and this is the evidence it hedges against
  something real.
- **§7.1 — random spans beat *linguistically informed* spans**, which is a mild challenge to the
  premise that a tactic is the right masking unit.

## Verified quotes

> "At each iteration, we first sample a span length (number of words) from a geometric distribution"
> — §3

> "which is skewed towards shorter spans. We then randomly (uniformly) select the starting point for
> the span to be masked. We always sample a sequence of complete words (instead of subword tokens) and
> the starting point must be the beginning of one word." — §3

> "and also clip" — §3

> "This yields a mean span length of" — §3

**`p = 0.2`, clipped at 10 words, mean span 3.8 words** — chosen from `p ∈ {0.1, 0.2, 0.4}` in
preliminary trials. Note the span length is in **words, not subword tokens**, and the mask budget is
15% of tokens. SCMD's tactic spans are *not* sampled from a distribution at all: they are the tactic
boundaries S5's alignment already produces, at `span_separable_frac = 1.000000`. That is a strictly
stronger construction than SpanBERT's random spans, and the next table is why that matters.

### Table 6 — masking scheme ablation (dev sets; F1 for QA, accuracy for MNLI/QNLI)

| scheme | SQuAD 2.0 | NewsQA | TriviaQA | Coreference | MNLI-m | QNLI | GLUE avg |
|---|---|---|---|---|---|---|---|
| Subword Tokens | 83.8 | 72.0 | 76.3 | **77.7** | 86.7 | 92.5 | 83.2 |
| Whole Words | 84.3 | 72.8 | 77.1 | 76.6 | 86.3 | 92.8 | 82.9 |
| Named Entities | 84.8 | 72.7 | 78.7 | 75.6 | 86.0 | 93.1 | 83.2 |
| Noun Phrases | 85.0 | 73.0 | 77.7 | 76.7 | 86.5 | 93.2 | **83.5** |
| **Geometric Spans** | **85.4** | **73.0** | **78.8** | 76.4 | **87.0** | **93.3** | 83.4 |

> "With the exception of coreference resolution, masking random spans is preferable to other
> strategies." — §6.1

> "On coreference resolution, we see that masking random subword tokens is preferable to any form of
> span masking." — §6.1

> "Although linguistic masking schemes (named entities and[11] noun phrases) are often competitive
> with random spans, their performance is not consistent; for instance, masking noun phrases achieves
> parity with random spans on NewsQA, but underperforms on TriviaQA" — §6.1

*(`[11]` marks a footnote marker that `pdftotext` drops mid-sentence.)*

**These are the two rows SCMD should look at, and they point in opposite directions.**

1. **Geometric spans beat subword tokens by +1.6 F1 on SQuAD 2.0** and win 6 of 7 columns. That is
   the direct evidence for the span half of `p_tac`.
2. **Token masking wins coreference by 1.3 F1 over geometric spans** — and coreference is the one
   task in the table whose solution requires binding a mention to a *distant* antecedent rather than
   completing a local phrase. **A Lean proof is full of coreference**: `h₁` introduced by an early
   `intro` and consumed by a late `exact`, a `have` named at line 2 and cited at line 9. If the
   granularity effect is task-shaped in the way this table suggests, SCMD's token half is not
   redundant — it is the half that trains cross-tactic binding, and `p_tac = 0.5` is closer to
   right than either extreme. **Nothing measures this on Lean; the transfer is by analogy.**
3. **Linguistically-informed spans (entities, noun phrases) do not beat random spans.** SCMD's
   tactic spans *are* linguistically informed. The counter-argument is that a Lean tactic is a real
   syntactic constituent with an exact boundary, whereas a spaCy noun phrase is a noisy guess — but
   §6 should not claim "semantic units are the right unit" as if the literature supported it, because
   at this scale it does not.

## Caveats
- **Encoder-only BERT-large configuration (24 layers, `d = 1024`), 40 epochs over Wikipedia +
  BooksCorpus**, ablations at 1.2M steps. That is ~2.3× `main-150M`'s parameters, a single stack, and
  a fixed 15% masking budget — SCMD's diffusion objective sweeps the entire mask-rate range, so
  "which granularity is better" may itself be `t`-dependent. `li2026granularity` argues it is.
- **Downstream fine-tuned accuracy, not generation.** SpanBERT is never asked to generate; its span
  objective is bidirectional infilling scored by fine-tuning transfer.
- The headline SpanBERT model bundles span masking with the **span boundary objective (SBO)** and
  single-sequence training. Table 6 isolates masking alone; only that table is cited here.
- Span lengths in **words** presuppose whitespace-delimited words. Lean has none in the relevant
  sense, and SCMD's ms16k tokenizer is at 3.82 chars/token — the analogue of "whole word" is
  "whole tactic", which is what SCMD already does.
