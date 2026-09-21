# bahri2022samlm — Sharpness-Aware Minimization Improves Language Model Generalization

Dara Bahri, Hossein Mobahi, Yi Tay (Google Research)
ACL 2022 · arXiv:2110.08529 · fetched 2026-09-16 · `pdf/2110.08529.pdf`

*(Added 2026-09-16 with Tier K.)*

## Substantiates
- **P17's case for SAM specifically under limited data.** SAM's gain on T5-family fine-tuning grows
  as the labelled training set shrinks — the closest published support for SAM in SCMD's regime,
  where the constraint is data, not compute.
- **The cost figure**: ~25% extra compute with the Brock et al. approximation (a 1/4 sub-batch for
  the adversarial point), against SAM's nominal 2×.
- **`ρ` choices for T5**: 0.05 for Small, 0.15 for Base and larger.

## Verified quotes

> "We show that SAM is able to boost performance on SuperGLUE, GLUE, Web Questions, Natural Questions,
> Trivia QA, and TyDiQA, with particularly large gains when training data for these tasks is
> limited." — Abstract

> "The improvement brought by SAM often increases with less labeled training data, making SAM
> indispensable for data-limited tasks." — §1 (contributions)

> "We've observed from wall-clock times that with these settings, SAM is all in all about 25% slower
> than standard training." — §4 (Experiments)

> "We found that 0.05 is a reasonable choice for T5.1.1 small models, and 0.15 for the Base, Large,
> and XL variants" — §4 (Hyper-parameters)

## Scale validated at
**Fine-tuning** public T5.1.1 (Small → XL) and mT5 checkpoints on NLU/QA tasks, with training splits
subsampled 2%–80%. Encoder-decoder, which matches SCMD's architecture family.

## Relevance to SCMD P17
- "Limited data" here means a small **fine-tuning** set on a pre-trained model, not a from-scratch
  pretraining corpus repeated ~100 times; no SAM study under data repetition was found
  (`doc/p16-literature.md` §4).
- SCMD's implementation computes the adversarial point on the full accumulated gradient (2×), not
  the 25% approximation; the approximation is the lever if the arm is admitted and cost binds.

Quotes re-derive with: `pdftotext -q references/pdf/2110.08529.pdf - | grep -n '<phrase>'`.
