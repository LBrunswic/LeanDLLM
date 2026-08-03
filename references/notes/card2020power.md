# card2020power — With Little Power Comes Great Responsibility

Dallas Card, Peter Henderson, Urvashi Khandelwal, Robin Jia, Kyle Mahowald, Dan Jurafsky
EMNLP 2020 · arXiv:2010.06595 · fetched 2026-08-03 · `pdf/2010.06595.pdf`

## Substantiates
- **R4** — SCMD plans **McNemar's test**; this is the paper that specifies what McNemar's power
  depends on (`∆acc` and the agreement rate `Pa`) and shows empirically that NLP's habitual test-set
  sizes are too small for the effects people claim.
- **§9** — the same argument applies to each of the five ablations.

## Verified quotes

> "if an experiment's test set is small, the minimum detectable effect (MDE) size may be large: only
> large improvements will yield sufficiently powered comparisons (i.e., ≥ 80% power). If an
> experiment is badly underpowered, it cannot provide useful evidence that one model achieves
> slightly better performance than another for the underlying data distribution." — §3

> "The standard statistical test for comparing classifiers on paired data is McNemar's test
> (Dietterich, 1998; Dror et al., 2018), which uses the numbers of items where the models disagree
> (i.e., the offdiagonal elements in Table 1)." — §3.1

**The two parameters McNemar's power depends on:**

> "for McNemar's test, the relevant data generating process for simulations can be specified in terms
> of the expected difference in accuracy between the models, ∆acc, and Pa, the expected proportion of
> examples for which the models will have the same outcome (i.e., both correct or both incorrect)."
> — §3.1

**This is the piece SCMD's design is missing.** Power is not a function of pass@1 alone — it depends
on how *often the two arms agree*. Two provers trained on the same corpus with the same encoder will
agree on the easy targets and the impossible ones; the discordant cell is small; and a small
discordant cell is exactly what starves McNemar's test. Figure 3 plots power against `n ∈ {100, 250,
500, 1000, 5000}` at `Pa = 0.70` — at SCMD's plausible agreement (much higher than 0.70, because the
arms share a corpus, a tokenizer and an encoder) the required `n` moves *up* from those curves.

> "Unpaired data (i.e., if two models are evaluated on different data drawn from the same
> distribution) requires a different approach, such as using a binomial test." — §3.1, fn. 5

**The empirical meta-analysis:**

> "As can be seen in Table 2, the mean reported effect size (|∆acc|) is well below the estimated
> MDE for the three smallest test sets – WNLI, MRPC, and SST-2." — §3.3

> "This procedure reveals that only 46% would have predicted adequate power (using estimates for
> expected improvement and agreement), and approximately 51% would have been significant" — §3.3

> "For any comparisons which are likely to be underpowered, we should refrain from placing much
> emphasis on obtaining small improvements over the previously reported best model." — §3.3

> "for several tasks in the popular GLUE benchmark, small test sets mean that most attempted
> comparisons to state of the art models will not be adequately powered" — Abstract

> "For machine translation, we find that typical test sets of 2000 sentences have approximately 75%
> power to detect differences of 1 BLEU point." — Abstract

**Type-M error is the one that bites a kill gate:**

> "If an experiment does show significant improvement on a dataset such as MRPC, the potential for
> Type-M error should make us skeptical that this improvement will generalize to new data from the
> same domain." — §3.3

An underpowered experiment that *does* clear its threshold has, conditionally, **overestimated** the
effect. R4 is a go/no-go on a multi-day run: an underpowered pass is as dangerous as an underpowered
fail, and in the opposite direction.

> "Using the observed outcome from a single experiment to compute power falls into the trap of
> post-hoc power analysis and is not recommended." — §2, fn. 2

> "Importantly, proper experiment design requires specifying these parameters in advance of data
> collection, or otherwise using a valid stopping rule." — Appendix A

The paper's frame is prospective: the parameters are fixed before the data exists. ("Power analysis
should be done prospectively" was this note's own gloss in its first edition, presented as a quote;
the word *prospectively* occurs in this PDF only in a bibliography entry's title. The two quotes
above are the paper's own statement of the same position.)

## Caveats
- Classification accuracy on GLUE/SQuAD, and BLEU on MT. No generative functional-correctness metric,
  no theorem proving. What transfers is the *machinery* (McNemar, MDE, simulation-based power), not
  any specific `n`.
- The MDEs in Table 2 are estimated by regressing reported improvements against baseline accuracy —
  a literature-meta-analysis method that has no analogue for SCMD, which has no literature of prior
  SCMD results to regress.
- 2020, pre-LLM. The paper's own framing ("performance on many of these tasks is now so good") is
  the opposite of SCMD's regime, where a from-scratch 47M prover will be far from ceiling and effect
  sizes may be *large*, which helps power.
- SCMD's eval is not i.i.d. within a benchmark: targets cluster by mathlib file. McNemar's test as
  stated assumes independent items; the clustered correction is in `miller2024errorbars` Appendix C,
  not here.
