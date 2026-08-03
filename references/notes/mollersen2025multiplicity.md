# mollersen2025multiplicity — Accounting for multiplicity in machine learning benchmark performance

Kajsa Møllersen, Einar Holsbø (Sámi University of Applied Sciences · UiT — The Arctic University
of Norway) · JMLR (submitted) · arXiv:2303.07272 · fetched 2026-08-03 · `pdf/2303.07272.pdf`

## Substantiates
- **§9 and R4.** SCMD reads **five ablations plus the R4 comparison** off one pilot run, on one
  eval set. Every one of those is a comparison against the same held-out targets, and the best of
  them will be reported as the headline. This paper quantifies the bias that introduces, and says
  it starts to matter at **two** models, not at twenty.

## Verified quotes

> "Multiplicity is, simply put, how the probability of an outcome changes when an experiment is
> performed multiple times. As we will show in the subsequent sections, using the maximum performance
> of an ensemble as an estimate for SOTA is a biased estimator giving overoptimistic results. The
> bias is a multiplicity effect; multiple models being applied to the same sample." — §1.3

> "There is an important distinction between best performance among a number of classifiers, and
> performance of best classifier, and this paper makes an effort to bring attention to this
> distinction." — §1

> "In Figure 4a, we see that the impact of number of classifiers is dramatic, and multiplicity
> considerations must be treated with full attention starting at m = 2." — §3.4

> "the test set" size "also has large impact on the bias, which can be traced back to the standard
> error" — §3.4

**The bias scales with `sqrt(θ(1−θ)/n)`** — so a *small* eval set makes the winner's-curse bias
*larger*, compounding with the power problem in `miller2024errorbars` and `card2020power`. The two
failure modes have the same cause and the same fix: more targets.

> "by using the sample maximum as an estimator for SOTA, we can expect that 9 out of 10 classifiers
> that are significantly better will still be naively considered worse." — §3.4

> "we argue that SOTA should instead be estimated by the expected performance of the best classifier,
> which can be done without knowing which classifier it is." — Abstract

> "Overall, Table 1 demonstrates that dependency and non-identical θs reduce the bias of the θ̂max (X)
> estimator, and assumptions regarding dependency and identicality are crucial to include in a
> model." — §4

**The last one is the good news for SCMD.** Its ablations are not independent draws — they are
variants of one model sharing a corpus, an encoder and a tokenizer, so they are *strongly*
dependent, which shrinks the multiplicity bias relative to the i.i.d. case. It does not remove it.

**Concretely for SCMD**: R4 is a *pre-registered, single, directional* comparison, which is the one
shape multiplicity does not corrupt — provided it is decided **before** the ablations are read and
is not silently replaced by "the best ablation beat AR". The failure to guard against is choosing
which arm counts as "the diffusion model" after seeing five ablation results on the same targets.

## Caveats
- Binary classification accuracy on a fixed test sample. `verified` is binary, so the model fits
  SCMD better than most; but the paper's "ensemble of classifiers" is a *public challenge* with many
  independent teams, whereas SCMD's variants are all one lab's.
- The recommended estimator (expected performance of the best classifier) requires modelling `P(θ)`
  across the classifier population — SCMD has one population of size ~6 and no prior for it. The
  usable output here is the *warning* and the direction of the bias, not the estimator.
- Statistics paper, no ML experiments of its own beyond three re-analysed public challenges. Nothing
  about generative models, diffusion, or functional-correctness metrics.
- SCMD's existing pre-registration culture (`config/gates.toml`, thresholds committed before
  instruments exist) is already the strongest available mitigation; this note's contribution is that
  the *eval set* must be fixed and sized before the ablations are read, which `gates.toml` does not
  currently record.
