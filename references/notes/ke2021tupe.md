# ke2021tupe — Rethinking Positional Encoding in Language Pre-training

Guolin Ke, Di He, Tie-Yan Liu
ICLR 2021 · arXiv:2006.15595 · fetched 2026-08-03 · `pdf/2006.15595.pdf`

## Substantiates
- **whitepaper §5.1 / §8.1** — SCMD adds a learned absolute positional embedding to the token
  embedding, in a **bidirectional** stack, at fixed known length. That is precisely BERT's
  formulation and precisely what this paper measures and beats. It is the closest setting in the
  literature to SCMD's encoder.
- **§8.1 / P5 budget** — the headline is a *training-step* saving, which is the currency of a
  budget-bound 100-epoch run.

## Verified quotes

> "First, we show that in the absolute positional encoding, the addition operation applied on
> positional embeddings and word embeddings brings mixed correlations between the two heterogeneous
> information resources. It may bring unnecessary randomness in the attention and further limit the
> expressiveness of the model." — abstract

> "In the self-attention module, TUPE computes the word contextual correlation and positional
> correlation separately with different parameterizations and then adds them together. This design
> removes the mixed and noisy correlations over heterogeneous embeddings and offers more
> expressiveness by using different projection matrices." — abstract

The mechanism: expanding `(w_i + p_i)ᵀ W_Qᵀ W_K (w_j + p_j)` yields two cross terms that use a word
to query a position and vice versa. TUPE computes `wᵀW_Qᵀ W_K w + pᵀU_Qᵀ U_K p` instead, with the
positional term **shared across layers** (so it is computed once, not per layer — the added cost is
one `L×L` bias matrix, negligible at SCMD's `L ∈ {80, 128, 384}`).

> "TUPE-A (TUPE-R) can even achieve a better GLUE average score than the baselines while only using
> 30% pre-training steps." — §4

Table 1, BERT-Base (110M), 16 GB data, GLUE dev average:

| | steps | GLUE avg |
|---|---|---|
| BERT-A (absolute, added to word embedding — **SCMD's formulation**) | 1M | 82.96 |
| BERT-Ad (absolute, separate projection matrices only) | 1M | 83.64 |
| BERT-R (relative) | 1M | 83.66 |
| TUPE-A (untied absolute) | 1M | **84.47** |
| TUPE-R | 1M | **85.04** |
| TUPE-R**mid** | **300k** | 83.68 |

**Two numbers matter for P4/P5.** (i) *Untying alone* — same absolute positional information, just
not summed into the token embedding — is worth **+1.51 GLUE** (82.96 → 84.47), more than switching
to relative positions (+0.70). Of that, +0.68 comes from merely using separate projection matrices
(BERT-Ad), which is a two-line change. (ii) `TUPE-R` at **300k steps scores 83.68, above BERT-R's
83.66 at 1M** — **a 3.3× reduction in pretraining steps for equal quality**, from a positional-
encoding change alone. SCMD's pilot is budgeted at 21.5 h and the main run at 2.39 days on one
4090; a 3.3× step saving is not a rounding error, it is the difference between running the R4
comparison twice and running it once.

> "we notice that the BERT model does not only handle natural language words. A special symbol [CLS]
> is usually attached to the sentence." — abstract

TUPE's second change (untying `[CLS]`) has **no SCMD analogue and should not be copied**: SCMD has
no pooled classification token in the sequence. Its measured contribution is separable —
`TUPE-Atie-cls` (untying removed) scores 83.81 against TUPE-A's 84.47, so the `[CLS]` half is
+0.66 of the +1.51 and **only ~+0.85 of it transfers** to a model with no `[CLS]`. Still ≈ BERT-R's
entire relative-position gain, for a cheaper change.

## Caveats
- **BERT-Base 110M, 16 GB of English text, sequence length 512, one epoch-ish over a large unique
  corpus.** SCMD is 47M/145M from scratch over 31.6M tokens repeated ~100×. Nothing here speaks to
  heavy data repetition, and an inductive-bias improvement that mostly buys *sample efficiency* may
  behave differently when the samples are seen 100 times.
- **The objective is BERT's MLM at a fixed 15% mask rate.** SCMD's objective is a `1/t`-weighted
  NELBO with `t ~ U(0.001, 0.999)`, i.e. mask rates from ~0 to ~100%. `lasri2022wordorder` is the
  paper suggesting that positional information matters *more* as the mask rate rises, which if
  anything strengthens the case here — but it is an inference, not a measurement in this paper.
- **Not tested in a decoder or with cross-attention.** TUPE's positional term lives inside
  self-attention. SCMD's decoder cross-attends from 384 proof positions into a 5,248-position
  memory with *deliberately no relative geometry between them*; the untying trick applies cleanly to
  the three self-attention stacks and **not at all** to the cross-attention.
- **GLUE average is a finetuning metric.** SCMD's gate is verified pass@1 after 4 repair rounds.
  A +1.5 GLUE inductive-bias gain is a weak prior for a +x% pass@1.
