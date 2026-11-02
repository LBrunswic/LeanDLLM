# murugan2026does — Does the LM Head Create a Harmful Gradient Bottleneck? A Causal Test

Anand Murugan
arXiv preprint 2026 · arXiv:2608.16671 (v1, 17 Aug 2026) · `pdf/murugan2026does.pdf`

**Tier: T3.** Unrefereed and single-author. The design is well controlled: five paired seeds,
seeds 4–5 registered before inspection, a separate LR search per arm, 95% CIs, and an exact-match
check of the custom backward at full rank. Against that, the scale is tiny (≤2.26M params, ≤1.23M
training tokens), so it isolates mechanism and cannot re-measure magnitude at the scale it answers.
**Relevance: 2.** Q3/Q5, plan row A2. This is the causal control of [[godey2026lost]]'s central
claim, and it tests the "more output classes" question at fixed text.
**Read:** full text, all sections through Limits and Conclusion. The reproduction appendix was
skimmed.

## Summary
[[godey2026lost]] argues that the LM head's transpose returns at most D directions, so most of the
logit-gradient norm is "lost" and the head is a harmful optimisation bottleneck. Its evidence is a
factorised low-rank *forward* head that trains worse at 2B params. Murugan separates the two
channels:
- a **backward-only** intervention keeps the full-rank logits and the exact head update, and
  low-ranks only the gradient sent into the Transformer (RMS-matched);
- a **forward** low-rank head changes the decoder itself.

On a byte-level model (width 32) and a BPE-8192 model (width 96, 2.26M params) on WikiText-2, both
interventions hurt. The forward one hurts substantially more, with every paired seed in the
predicted order. The logit-gradient component orthogonal to the head's column space is not
discarded: it updates the head, and removing it from the head update is the most damaging
intervention tested.

Three controls:
- **SpamLang.** The failure of [[godey2026lost]]'s synthetic task is explained by too few
  *independently sampled* sequences per symbol, not by repeated positions.
- **Never-correct output classes.** Adding output classes that are never targets (V/D ×16, text
  fixed) did not hurt a tuned model.
- **Projection metrics.** They did not reliably predict learning progress.

## Key points
- [V] The geometric compression is real, but it is not established as a harmful optimisation
  bottleneck (Abstract).
- [V] Half backward rank in the 2.26M BPE-8192 model: +0.0586 loss (95% CI [0.0167, 0.1005]). The
  equally ranked forward head: +0.1795 ([0.1547, 0.2042]). Forward minus backward-only: +0.1209
  ([+0.0848, +0.1569]) (§Larger Subword LM).
- [V] Removing the orthogonal logit-gradient component from the *head* update was the most damaging
  intervention (+0.6252 loss in the compact model; three seeds) (§Is the Remaining Logit Error
  Already Used?).
- [V] Adding never-target output classes (256 → 4,096 at width 32, a sixteenfold V/D) did not make
  the tuned model worse (§Increasing the Output Vocabulary Without Changing the Text).
- [V] SpamLang: at fixed supervised positions per symbol, sequence length 1 (128 independent draws)
  solves the task and length 64 (2 independent draws) does not. Repeated positions "do not provide
  independent coverage" (§SpamLang).
- [P] The projection diagnostics (retained norm, angles, singular spectrum, condition number) did
  not reliably predict final loss or short-term progress over 894 checkpoints in 37 conditions,
  judged with CIs spanning zero (§Do Projection Measurements Predict Learning?).
- [P] Tuned auxiliary feedback routes (random, adaptive, residual, multi-depth, meta-learned) did
  not beat tuned backpropagation (§Secondary Evidence).

## Verified quotes
> These results confirm strong geometric compression but do not establish that it is a harmful

> the factorized forward head increases loss by 0.1795 ([0.1547, 0.2042]).

> width 96, 2.26 million parameters, an 8,192-token vocabulary and 1.23 million supervised training tokens.

> The forward head was worse than the backward-only intervention by +0.1209 ([+0.0848, +0.1569],

> Removing half the directions from the backward path

> caused a modest loss increase: +0.0586, with 95% CI [+0.0167, +0.1005] and paired

> Removing the orthogonal component from the head update was the most damaging intervention

> +0.6252

> sixteenfold did not make the tuned model worse.

> Never-correct output classes are not the same as a natural larger tokenizer.

> they do not provide independent coverage of the symbol-to-symbol mapping.

## Methods and evidence
- **Data / setting.** WikiText-2 LM, autoregressive. Byte-level model: 4 layers, width 32, 600
  steps. BPE-8192 model: 6 layers, width 96, 2.26M params, 1,200 steps, 1.23M tokens. Synthetic
  SpamLang with a shuffled-mapping variant.
- **Baselines.** Exact backprop, with full-rank backward as an exact-reproduction check.
- **Evaluation.** Validation CE. Five paired seeds with seeds 4–5 pre-registered; paired t-CIs and
  Cohen's d_z; a sensitivity check excluding the LR-screening seed. The secondary head-update test
  used three seeds.
- **Artifacts.** A "Reproducing the Results" section is present. Code availability was not
  verified here.

## Limitations and caveats
- Scale is 10³× below [[godey2026lost]]'s 2B arm. It isolates the *mechanism*, not the effect size
  at scale (the author says so).
- In the larger model, the four-seed sensitivity CI for the standalone backward-only penalty spans
  zero ([−0.0046, +0.1108]). Only the forward-vs-backward ordering is robust.
- Never-target classes are not a natural tokenizer. They test output competition and softmax size,
  not tokenization, frequency or sequence length.
- Single author; unrefereed.

## Contradictions and tensions
- **Contradicts** [[godey2026lost]] on causation: its low-rank forward head does not isolate a
  backward bottleneck, and its SpamLang failure is confounded with independent coverage per symbol.
  It agrees on the geometry.
- **Supports** [[huang2025over]] / [[takase2024large]]'s reading that output-vocabulary effects at
  small scale come from *data per token* (frequency, coverage), not from a head-rank pathology. This
  also fits [[chung2025exploiting]]'s rare-tail loss.
- **Qualifies** [[godey2024why]]: that paper's softmax-bottleneck saturation is correlational within
  Pythia. This paper finds the projection diagnostics do not predict learning in controlled runs.
- **Consistent with** [[yu2021rare]]: the head's own update carries the orthogonal component, and
  that is where rare rows are shaped.

## Open questions
- Does forward rank (d relative to the effective rank of the next-token distribution) bind at d ≈
  512–768? This paper does not reach that scale.
- Does SpamLang's "independent draws, not repeated positions" lesson carry over to ~100-epoch
  repetition? Epochs repeat *examples*, not positions within one, but both inflate supervision
  counts without adding coverage.
- **For the regime:** at V≈2k with d≈512–768, the backward-rank concern [[godey2026lost]] raises
  is weak twice over. V/d is only ~3–4, and this causal test finds the backward channel a minor
  contributor even when V/d is large. What does carry over is a counting rule: count *independent
  occurrences* per token, not token positions, when sizing V. That is Gowda-style F95@100 on
  distinct examples, not on the 100× repeated stream. This is an extrapolation from 2.26M
  autoregressive models; nothing was measured at 50–100M or under masked diffusion.

## Leads for next round
- term: backward-only intervention; independent draws per symbol; never-target output classes
- cited: Godey & Artzi 2026 ([[godey2026lost]]); Yang et al. 2018 (mixture of softmaxes) for
  output rank beyond d
- lead: arXiv 2608.22253 (LM-head update geometry), per the round-3 diffusion/data reader
