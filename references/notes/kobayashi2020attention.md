# kobayashi2020attention — Attention is Not Only a Weight: Analyzing Transformers with Vector Norms

Goro Kobayashi, Tatsuki Kuribayashi, Sho Yokoi, Kentaro Inui (Tohoku University · Langsmith · RIKEN)
EMNLP 2020 · arXiv:2004.10102 (v2) · fetched 2026-08-03 · `pdf/2004.10102.pdf`

## Substantiates
- **whitepaper §5.4 / P4 instrumentation — *what to measure* when asking whether SCMD's decoder
  sinks into the ~2,600 `<pad>` encoder positions.** The G.2 second pass's F6 asked for "per-layer
  cross-attention mass on `<pad>` versus content positions". This paper is the reason that
  instrument, as stated, would be misleading, and it supplies the corrected one.
- **§5.1 — reading attention as evidence at all.** SCMD's §9 ablations and R2 both plan to read
  premise selection off attention/pointer behaviour; this is the primary source on the difference
  between an attention *weight* and an attention *contribution*.

## Verified quotes

> "This paper shows that attention weights alone are only one of the two factors that determine the
> output of attention and proposes a norm-based analysis that incorporates the second factor, the
> norm of the transformed input vectors." — abstract

> "contrary to previous studies, BERT pays poor attention to special tokens" — abstract

> "Herein, we propose the measurement of the norm of the weighted transformed vector" — §3

> "Unlike in previous studies, we analyzed the behaviors of the norms" — §3

### The re-examination of Clark et al.

> "Clark et al. (2019) reported that input vectors for separator tokens [SEP] tend to receive
> remarkably large attention weights in BERT, while changing the magnitudes of these weights does not
> affect the masked-token prediction of BERT. Such results can be attributed to the aforementioned
> issue of focusing only on attention weights." — §2.3

> "The weight-based and norm-based analyses exhibited entirely different trends (Figure 3). The
> vectors for specific tokens—[CLS], [SEP], and punctuations—have remarkably large attention weights,
> which is consistent with the report of Clark et al. (2019). In contrast, our norm-based analysis
> demonstrated that the contributions of vectors corresponding to these tokens were generally small
> (Figure 3b)." — §4.2

> "Our norm-based analysis demonstrates that the amount of information from the vectors corresponding
> to [SEP] is small (Figure 3b). This result supports the interpretation that BERT conducts "no-op,"
> in which attention to [SEP] is considered a signal that does not collect anything." — §4.2

### The mechanism: the two factors cancel

> "It remains unclear how attention collects only a little information while assigning a high
> attention weight to a specific token, [SEP]. Here, we demonstrate an interesting trend of α and …
> cancelling each other out on the tokens." — §4.2

Table 2, Spearman rank correlation between the attention weight `α` and the transformed-vector norm
`‖f(x)‖`, by token category: **`[CLS]` −0.34, `[SEP]` −0.69, periods/commas −0.25, other tokens
−0.06.** The cancellation is specific to the content-free categories and essentially absent
elsewhere.

> "The weight α and the norm … have a negative correlation in terms of [CLS], [SEP], periods, and
> commas. This cancellation manages to collect a little information even with large weights." — §4.2

> "For most of the heads, α and … clearly negate the magnitudes of each other. A similar trend was
> observed in [CLS], periods, and commas. Conversely, no significant trend was observed in the other
> tokens" — §4.2

### And the correction is not negligible in size

> "Table 1 shows that the average CV is 0.22. Typically, the value of the norm … varies from 0.78 to
> 1.22 times the average value" — §4.1

## Caveats
- Analysis of a released `BERT-base` checkpoint (12 layers × 12 heads) on **992 Wikipedia sequences
  of up to 128 tokens, average 122**, reusing Clark et al.'s data. Descriptive, single checkpoint,
  no ablation, no training intervention.
- Encoder **self**-attention plus an NMT system's cross-attention for the word-alignment half; the
  `[SEP]` result is the self-attention half. SCMD's question is encoder–decoder cross-attention over
  a memory that is half padding, which is neither setting exactly.
- `‖αf(x)‖` measures the contribution of the *attention sub-layer* before the residual add and the
  output projection; Appendix A extends it to the full multi-head block. It is not an attribution
  method and the paper does not claim causality.
- `[SEP]`/`[CLS]`/punctuation are learned embeddings carrying real function. A `<pad>` embedding in
  SCMD is trained only through this channel, so its `‖f(x)‖` is free to collapse *further* than
  `[SEP]`'s — the cancellation mechanism should be at least as available.

## What it settles for SCMD

1. **It rewrites F6's instrumentation ask, which is the concrete P4 deliverable of this question.**
   The proposed instrument was "log per-layer cross-attention mass on `<pad>` versus content
   positions". On this evidence that number is *expected* to be large in a healthy model and
   therefore cannot be read as a defect. **The instrument P4 should add is the pair
   `(Σα over pad positions, Σ‖α·f(x)‖ over pad positions)`, both normalised by the same sums over
   content positions, per decoder layer.** Both are one line each in the cross-attention forward —
   `α` is already materialised and `f(x)` is the value projection — and together they distinguish
   the two cases:
   - large `α`, small `‖αf‖` → the pads are serving as a no-op sink. **Leave them alone**; masking
     them to −∞ would remove the escape valve (see `clark2019bertattention` #4).
   - large `α` *and* large `‖αf‖` → padding is genuinely entering the decoder state. Then varlen /
     un-padding (F2, `zeng2022boosting`, `ivanov2021datamovement`) becomes a **quality** fix, not
     only a throughput one.
2. **It bounds the size of the correction: `‖f(x)‖` has a coefficient of variation of 0.22**, i.e.
   ±22%, so weight and contribution are not wildly decoupled in general — the decoupling is
   concentrated precisely on the content-free tokens (Spearman −0.69 for `[SEP]` against −0.06 for
   ordinary tokens). Reading raw attention is fine for content, wrong for padding.
3. **It supplies the reason `gu2025attentionsink`'s "SCMD is below the data scale where sinks emerge"
   conclusion is not the end of the question.** The sink literature studies where the softmax mass
   goes; this paper studies whether that mass moves any information. They are different failure
   modes and SCMD can have the first without the second — which is the benign case, and the one the
   pair of numbers above is designed to detect.
