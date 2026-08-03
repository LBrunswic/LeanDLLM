# chang2023pointer — Revisiting the Architectures like Pointer Networks to Efficiently Improve the Next Word Distribution, Summarization Factuality, and Beyond

Haw-Shiuan Chang, Zonghai Yao, Alolika Gon, Hong Yu, Andrew McCallum
Findings of ACL 2023 · arXiv:2305.12289 · fetched 2026-08-03 · `pdf/2305.12289.pdf`

## Substantiates
- **whitepaper §5.3 and R9 — the one-softmax-vs-gate question, answered.** The second pass recorded
  "*Nobody has ablated one-softmax against a gate, in either direction*". That was wrong, and this
  is the paper that settles it: Table 2 puts CopyNet-style **logit merging**, Pointer-Sentinel-style
  **probability merging** and Pointer-Generator's explicit `p_gen` **gate** in one controlled table
  at matched parameter counts, on the same base model, twice (133M and 371M).
- **§5.3 — why a pointer helps at all.** Its stated mechanism is the *softmax bottleneck*, not
  copying: the pointer's contribution is extra rank in the output distribution.
- **§5.3 — the taxonomy.** Table 1 names SCMD's design directly: an **encoder partition** whose
  member scores come from encoder states.

## Verified quotes

> "we merge their logits while PS merges their probabilities" — §3.1.1

> "In our experiments, we would show that these pointer network variants all have very similar
> improvements in modern LMs." — §3.1.1

> "the context partition (Softmax + C + Mi) is better than the reranker partitions (Softmax +
> R:20,100 + Mi) while performing similarly compared to local decoder word embedding (Softmax + P +
> Mi), Pointer Generator (PG + Mi) (See et al., 2017), and Pointer Sentinel (PS + Mi) (Merity et
> al., 2017)." — §4.1.1

> "Their similar performances indicate that the improvement of pointer networks come from breaking
> the softmax bottleneck." — §4.1.1

> "The softmax bottleneck sometimes prevents the LMs from predicting the desired distribution"
> — Abstract

> "one advantage of context partition is that the LM can still leverage the learned global word
> similarity when estimating the probabilities of context words." — §3.1.2

> "Notice that the pointer networks from the previous work were originally designed for RNN. To add
> them on top of the transformer based LMs and make it more comparable to our methods, we simplify
> their architectures a little." — footnote 2

### Table 2 — the ablation, GPT-2 small and medium, matched parameters

| method | mechanism | #Params | OWT ppl | Wiki ppl | #Params | OWT ppl | Wiki ppl |
|---|---|---|---|---|---|---|---|
| Softmax + Mi (no pointer) | — | 130.9M | 18.74 | 24.08 | 366.4M | 15.71 | 20.07 |
| **PG + Mi** | explicit `p_gen` **gate**, encoder/context states | 133.3M | **18.43** | **23.43** | 370.6M | **15.60** | 19.89 |
| **PS + Mi** | sentinel gate, merges **probabilities** | 133.3M | 18.48 | 23.53 | 370.6M | 15.60 | 19.87 |
| **Softmax + P + Mi** | merges **logits** — one softmax, CopyNet-style | 133.3M | 18.58 | 23.66 | 370.6M | 15.63 | 19.90 |
| Softmax + C + Mi | one softmax, *global* embeddings for context words | 132.1M | 18.48 | 23.56 | 368.5M | 15.60 | 19.83 |

(*Column labels corrected 2026-08-03, Tier G.1 review*: an earlier edition of this note printed the
two perplexity columns as `Wiki | OWT`. The paper's Table 2 heads them **`OWT (↓) | Wiki (↓)`** in
that order — the lower number is OpenWebText, the higher is Wikipedia-2021. The values were
transcribed correctly; only the headers were swapped. `pdftotext -q -layout
references/pdf/2305.12289.pdf - | sed -n '375,392p'`.)

**Spread across the three mechanisms: 0.15 perplexity at 133M and 0.03 at 371M on OWT** (0.23 and
0.03 on Wiki), against a 0.31/0.11 OWT gap between *any* of them and the no-pointer baseline. The
choice of merging rule is an order of magnitude smaller than the choice of having a pointer at all.

### Table 1 — the taxonomy, with SCMD's row in it

| abbr. | partition `S` | word embedding `e_x` |
|---|---|---|
| C — Context Partition | decoder context | global word emb |
| **E — Encoder Partition** | **encoder input** | **global word emb** |
| P — PS (LD) | decoder context | decoder state |
| **PG (LE)** | **encoder input** | **encoder state** |
| R — Reranker Partition | top `k` | global word emb |

SCMD's pointer is the `PG (LE)` row's *partition* (encoder input) with the *shared normaliser* of
the `Softmax + …` family — a combination that is in this taxonomy but not in this table's rows.

## Caveats
- **GPT-2 small/medium (decoder-only, autoregressive) continued-pretrained on Wikipedia-2021 and
  OpenWebText, plus T5-Small/T5-Base and BART finetuned for summarisation.** No from-scratch
  training, no masked or diffusion objective, and no parallel emission — every pointer decision is
  one token at a time.
- **The "context" being pointed at is the model's own prefix**, not a separate encoder memory of
  64 independently-encoded premise slots. The encoder-partition row exists in Table 1 and the T5/BART
  experiments use it, but the controlled perplexity table is the decoder-context version.
- **The variants are re-implementations.** Footnote 2 says PG and PS were "simplified a little" to
  sit on a transformer. The comparison is internally consistent, which is what an ablation needs,
  but these are not the 2017 architectures verbatim.
- **Perplexity, not a generation metric.** The summarisation arm reports factCC/MAUVE gains for the
  authors' own method; it is not a gate-vs-shared-softmax comparison.
- **SCMD's pointer competes against a *tied* vocabulary head.** None of these rows ties the output
  embedding to a pointer whose scores come from a different parameter set entirely, which is the
  specific asymmetry R9 is about (`stollenwerk2026oec`, held, is the closest source on that).

## What it settles for SCMD
**The one-softmax-vs-gate choice is measured, and it does not matter.** At matched parameters, on
the same base model, the explicit gate, the sentinel gate and the shared-normaliser logit merge land
within 0.15 perplexity of each other at 133M and within 0.03 at 371M, while all three beat the
no-pointer baseline by 2–10× that margin. **SCMD ships one softmax; this says the decision is not
worth revisiting and not worth an ablation slot in the pilot.**

Two things it *does* change:
1. **It reframes what the pointer buys.** `gu2016copying`'s framing (held) is *copying*, and R9's
   worry is the competition through the shared `Z`. This paper's evidence — that a variant with no
   copy semantics at all (context partition, global embeddings, just a separate normalisation
   partition) matches the copy-based ones — says the gain is **extra rank in the output
   distribution**, i.e. the softmax bottleneck. For SCMD, whose pointer selects among 64 premises
   rather than copying surface tokens, that is the more plausible mechanism and a better story for
   why the joint head should work.
2. **It gives R9 a cheap instrument.** If the mechanism is rank rather than copying, then the
   diagnostic is the *rank* of the emitted distribution over the joint `[vocab ; pointer]` space,
   not the pointer's accuracy in isolation — and `stollenwerk2026oec`'s z-loss finding (default
   1e-4 sitting 1000× below its measured optimum of 1e-1) is about the same softmax.
