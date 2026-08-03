# lewis2020bart — BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension

Mike Lewis, Yinhan Liu, Naman Goyal, Marjan Ghazvininejad, Abdelrahman Mohamed, Omer Levy,
Ves Stoyanov, Luke Zettlemoyer
ACL 2020 · arXiv:1910.13461 · fetched 2026-08-03 · `pdf/1910.13461.pdf`

## Substantiates
- **whitepaper §6 — the span-vs-token comparison run on SCMD's own architecture.** BART's §4 ablation
  is a **6-encoder + 6-decoder denoising seq2seq**, i.e. the same family and nearly the same shape as
  `main-150M` (6 + 8, `d = 768`), with six corruption schemes trained under identical conditions and
  scored on **generation** perplexity as well as classification. `joshi2020spanbert` measures span
  masking on an encoder; this measures it on an encoder-decoder that has to generate.
- **§6 — the distinction SCMD's span masking silently takes a side on**: BART's text infilling
  replaces a whole span with **one** `[MASK]`, so the model must infer *how many* tokens are missing.
  SpanBERT and SCMD replace a span with **one mask per token**, so the length is given.

## Verified quotes

> "For our base model, we use 6 layers in the encoder and decoder, and for our large model we use 12
> layers in each." — §2.1

> "In total, BART contains roughly 10% more parameters than the equivalently sized BERT model." — §2.1

> "Text Infilling A number of text spans are sampled, with span lengths drawn from a Poisson
> distribution" — §2.2

> "Each span is replaced with a single [MASK] token. 0-length spans correspond to the insertion of
> [MASK] tokens. Text infilling is inspired by SpanBERT (Joshi et al., 2019), but SpanBERT samples
> span lengths from a different (clamped geometric) distribution, and replaces each span with a
> sequence of [MASK] tokens of exactly the same length. Text infilling teaches the model to predict
> how many tokens are missing from a span." — §2.2

### Table 1 — pre-training objectives, identical data and codebase, 1M steps

| corruption | SQuAD 1.1 F1 | MNLI acc | ELI5 PPL | XSum PPL | ConvAI2 PPL | CNN/DM PPL |
|---|---|---|---|---|---|---|
| Token Masking | 90.4 | **84.1** | 25.05 | 7.08 | 11.73 | 6.10 |
| Token Deletion | 90.4 | **84.1** | 24.61 | 6.90 | 11.46 | 5.87 |
| **Text Infilling** | **90.8** | 84.0 | 24.26 | **6.61** | **11.05** | 5.83 |
| Document Rotation | 77.2 | 75.3 | 53.69 | 17.14 | 19.87 | 10.59 |
| Sentence Shuffling | 85.4 | 81.5 | 41.87 | 10.93 | 16.67 | 7.89 |
| Text Infilling + Sentence Shuffling | **90.8** | 83.8 | 24.17 | 6.62 | 11.12 | **5.41** |

> "Performance varies considerably across tasks, but the BART models with text infilling demonstrate
> the most consistently strong performance." — Table 1 caption

> "Token masking is crucial Pre-training objectives based on rotating documents or permuting
> sentences perform poorly in isolation. The successful methods either use token deletion or masking,
> or self-attention masks. Deletion appears to outperform masking on generation tasks." — §4.2

> "Performance of pre-training methods varies significantly across tasks The effectiveness of
> pre-training methods is highly dependent on the task." — §4.2

**These are the rows SCMD should look at.** Span-level infilling beats i.i.d. token masking on
**every generation column** — CNN/DM 5.83 vs 6.10 PPL (−4.4%), XSum 6.61 vs 7.08 (−6.6%), ConvAI2
11.05 vs 11.73 (−5.8%) — and by +0.4 F1 on SQuAD, at a 6+6 encoder-decoder on 1M steps. It is the
cleanest same-architecture evidence for `p_tac`'s span half in the library, and it is on **generation
perplexity**, which is closer to SCMD's objective than SpanBERT's fine-tuned accuracies.

**But the mechanism BART credits is one SCMD structurally cannot use.** Text infilling wins *because*
it hides the span's length ("teaches the model to predict how many tokens are missing"). SCMD's
decoder is a fixed `Ly = 384` canvas with one `MASK` per position: masking a 7-token tactic emits 7
masks, so the model is told the tactic's exact token length before it predicts a single character.
**That is a leak with a Lean-specific shape** — `rfl` and `linarith [sq_nonneg (a - b)]` are
distinguishable by mask count alone, so the model can prune the tactic space by length before
reading anything. It is also, unavoidably, what absorbing-state masked diffusion is: `kim2025flexmdm`
(held) is the only route to length-free spans and it changes the forward process. **§6 should record
that SCMD's span masking is SpanBERT-shaped, not BART-shaped, and that the difference is the whole
mechanism BART's gain is attributed to.**

The second-order reading is more encouraging: **token *deletion* also beats token masking on
generation** (5.87 vs 6.10 CNN/DM) and deletion is exactly "the position itself is unknown". Both
winning schemes withhold positional/length information that plain masking gives away. The
consistency of that direction across three generation datasets is the strongest available argument
that SCMD's mask-count leak is a real cost rather than a curiosity.

## Caveats
- **Fixed 30% corruption in the final recipe and 15%-scale schemes in the ablation; no rate sweep.**
  BART is a single-rate denoiser; SCMD sweeps `t`.
- **Autoregressive decoder.** BART's decoder is left-to-right and its objective is
  teacher-forced cross-entropy over the *whole* document, not a masked-position NELBO. The
  corruption-scheme ranking is about what the encoder is asked to encode, which transfers; the
  decoding results do not.
- Books + Wikipedia, 1M steps, single-pass. Perplexities are on English generation tasks with no
  correctness oracle.
- The ablation entries are "of comparable size" but the paper does not print per-row parameter
  counts, so small differences (e.g. 90.4 vs 90.8 SQuAD F1) should not be over-read; the generation
  perplexity gaps are the larger and more consistent signal.
