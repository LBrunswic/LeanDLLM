# sellam2022multiberts — The MultiBERTs: BERT Reproductions for Robustness Analysis

Thibault Sellam, Steve Yadlowsky, Ian Tenney, Jason Wei, Naomi Saphra, Alexander D'Amour,
Tal Linzen, Jasmijn Bastings, Iulia Turc, Jacob Eisenstein, Dipanjan Das, Ellie Pavlick
ICLR 2022 · arXiv:2106.16163 · fetched 2026-08-03 · `pdf/2106.16163.pdf`

## Substantiates
- **R4 — the kill-gate, which is currently a single-seed comparison.** This is the only source in
  the library that repeats a *pretraining* run many times (**25 seeds**) rather than a fine-tuning
  run, and it does so on a **110M-parameter bidirectional masked-LM encoder** — the closest
  architecture and scale in the whole library to SCMD's decoder stack, and the same class of
  objective family (masked prediction, not next-token).
- **R4's statistics.** `card2020power` (held) supplies the power analysis for McNemar's test on one
  pair of models; `miller2024errorbars` supplies eval-set sizing; `mollersen2025multiplicity` the
  multiplicity correction. **None of them handles the pretraining seed as a source of variance**,
  which is the one SCMD's design has exactly one draw from. The Multi-Bootstrap is that missing
  piece, and it ships as a library.
- **§9's five ablations** — every one of them is read off a single pretraining run per arm.

## Verified quotes

> "Experiments with pre-trained models such as B ERT are often based on a single checkpoint. While
> the conclusions drawn apply to the artifact tested in the experiment (i.e., the particular instance
> of the model), it is not always clear whether they hold for the more general procedure which
> includes the architecture, training data, initialization scheme, and loss function." — Abstract

> "Recent work has shown that repeating the pre-training process can lead to substantially different
> performance, suggesting that an alternate strategy is needed to make principled statements about
> procedures." — Abstract

> "we introduce the MultiB ERTs, a set of 25 B ERT-Base checkpoints, trained with similar
> hyper-parameters as the original B ERT model but differing in random weight initialization and
> shuffling of training data." — Abstract

> "We also define the Multi-Bootstrap, a non-parametric bootstrap method for statistical inference
> designed for settings where there are multiple pre-trained models and limited test data."
> — Abstract

> "we propose a more principled and standardized method to compare training procedures. We recommend
> a non-parametric bootstrapping procedure, the “Multi-Bootstrap”, which enables us to make inference
> about model performance in the face of multiple sources of uncertainty: the randomness due to the
> pre-training seed, the fine-tuning seed, and the finite test data." — §3

> "the method could be applied in all setups that involve a set of checkpoints pre-trained with the
> same method, a finite test set, and (possibly) multiple rounds of fine-tuning" — §3

> "On most tasks, original B ERT’s performance falls within the same range as MultiB ERTs (i.e.,
> original B ERT is between the minimum and maximum of the MultiB ERTs’ scores). However, original
> B ERT outperforms all MultiB ERTs models on QQP, and under-performs them on SQuAD." — §2.2

> "As we were not able to reproduce original B ERT exactly using either 1M or 2M steps" — §2.2, fn. 2

## What it costs SCMD to ignore, and what it costs to comply

- **The Multi-Bootstrap's three variance sources map onto R4 exactly**: pretraining seed
  (SCMD: **one draw per arm**), fine-tuning/sampling seed (SCMD: pass@1 sampling), and finite test
  data (SCMD: the held-out target set). A McNemar test over one diffusion checkpoint and one AR
  checkpoint conditions on both pretraining seeds and therefore **estimates a property of two
  artifacts, not of two procedures** — which is the first sentence of this paper's abstract, written
  about exactly this mistake.
- **The paper's own headline demonstrates the failure size.** Original BERT — a legitimately
  trained checkpoint of the same procedure — falls *outside* the 25-seed range on two of ten tasks,
  in both directions. A single-checkpoint comparison that had drawn original BERT would have
  reported a significant win on QQP and a significant loss on SQuAD, from seed alone.
- **Compliance is not 25 seeds.** SCMD's pilot is 21.5 h on one GPU; 25 seeds per arm is 45 days and
  is not on the table. What *is* on the table, and what this paper makes concrete: **run the pilot
  arm 2–3 times per side and report the between-seed spread beside the McNemar p-value.** Three
  seeds per arm is ~5.4 days of the pilot budget and converts "diffusion beat AR" into "diffusion
  beat AR by X, against a seed spread of Y". If Y ≳ X the gate has not fired, and that is a
  conclusion R4 currently cannot reach at any p-value.
- **`zhao2026stilltransfer` (held, G.1) is the modern statement of the same point** — a measured
  multi-seed noise floor rather than a loss threshold — and reaches SCMD from the architecture side.
  These two agree, from 2022 and 2026, on encoder and decoder, at 110M and 1–3B.

## Caveats
- **BERT-Base, 110M, masked-LM + NSP on BooksCorpus/Wikipedia, evaluated on GLUE, SQuAD and a
  coreference bias case study.** No generation metric anywhere; every number is classification
  accuracy or F1. SCMD's R4 metric is verified pass@1, a sequence-level generation metric whose
  seed sensitivity is measured nowhere in this library.
- **The 25 seeds vary weight initialisation *and* data order jointly.** They do not decompose the
  two, so the paper cannot say whether SCMD's per-epoch reshuffling and per-epoch distractor
  resampling — a much larger data-order perturbation than BERT's — would widen or narrow the spread.
- **The paper reports no single summary standard deviation**; the distributions are shown as
  histograms per task (Figs. 1–2) and the quantitative machinery is the bootstrap, not a variance
  estimate. Anyone wanting "the seed noise floor is N points" will not find it here — that is
  `picard2021seed`'s and `zhao2026stilltransfer`'s contribution, and both are outside SCMD's
  architecture.
- **Its own reproduction failed**: the authors could not reproduce original BERT at either 1M or 2M
  steps, which is a footnote and also the best available evidence that "same procedure" is a weaker
  relation than it sounds.
