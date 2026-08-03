# lu2022fantastically — Fantastically Ordered Prompts and Where to Find Them: Overcoming Few-Shot Prompt Order Sensitivity

Yao Lu, Max Bartolo, Alastair Moore, Sebastian Riedel, Pontus Stenetorp (UCL / Mishcon de Reya)
ACL 2022 · arXiv:2104.08786 · fetched 2026-08-03 · `pdf/2104.08786.pdf`

## Substantiates
- **whitepaper §5.1 — question (b), the price side.** SCMD's premise encoder is structurally
  permutation-invariant and `BASE` is shuffled per example. The whitepaper argues this is worth
  having; this paper is what it is worth *not* having, measured on the same object (an unordered set
  of items presented in some order to a model that has positions).
- **§9's shuffled ablation** — it defines what the ablation's variance should be compared against,
  and supplies the fully-supervised reference (< 1% std) that makes an order-induced swing legible.
- Complements `chen2024premiseorder` (Tier E): that paper shows *logical* premise order matters for
  reasoning; this one shows *arbitrary* order matters even when the items are i.i.d. and unordered.

## Verified quotes

> "We demonstrate that the order in which the samples are provided can make the difference between
> near state-of-the-art and random guess performance: essentially some permutations are "fantastic"
> and some not. We analyse this phenomenon in detail, establishing that: it is present across model
> sizes (even for the largest current models), it is not related to a specific subset of samples, and
> that a given good permutation for one model is not transferable to another." — abstract

> "As can be seen in Figure 1, some permutations have comparable performance (over 85% accuracy) to
> supervised training for sentiment classification, while others perform close to random (around
> 50%). This order sensitivity is universal across models, and although increasing the model size
> somewhat addresses it, the problem is still present for some text classification tasks (Subj in
> Figure 1) for models with billions of parameters." — §1

> "The same model can exhibit nearly perfect behaviour given one sample order, but then fall back to
> be on par with a random baseline for another. While increasing the model size (by a few order of
> magnitudes) can sometimes alleviate the issue, it still cannot resolve it entirely (especially if
> we consider tasks other than SST-2). In contrast, different initialisations of supervised
> fine-tuning approaches typically result in less than 1% standard deviation for their test set
> performance" [Gao et al., 2020] — §3

**The reference point is the sentence to keep: order variance for a set of 4 i.i.d. examples spans
~35 accuracy points (85% → 50%), against < 1% for seed variance in a fine-tuned model.** SCMD's
`BASE` is 64 items assigned to slots by an assembler; `64!` orderings exist. If slot index were
readable, this is the scale of the sensitivity the architecture would be inviting — and unlike model
size, it does not go away:

> "In Figure 3, we can observe that increasing the number of training samples leads to increases in
> performance. However, a high level of variance remains, even with a large number of samples and can
> even increase. Based on this, we draw the conclusion that order sensitivity is likely to be a
> fundamental issue of In-context Learning regardless of the number of training samples." — §3

**"Can even increase" is the part that bears on `K = 64`.** More items is not a mitigation; adding
items adds orderings.

> "In our analysis, we find no common denominator between performant sample orders and that they are
> not transferable across different model sizes and tasks." — §1

**No structure to exploit, so there is nothing to learn from ordering.** This is the argument against
the counterfactual SCMD gave up — ordering `BASE` by BM25 score, which `wang2025blockattention` §3.5
prices at ~2 points *when the order is informative*. Lu et al. say that when it is not informative,
what a position-sensitive model extracts from order is noise, and expensive noise.

> "Experimental results show that we can achieve on average 13% relative improvement across eleven
> different established text classification tasks across all different sizes (four orders of
> magnitude) of PLMs." — §1

## Read in the direction SCMD needs, and the objection to it

**The objection is real and should be recorded**: these models were never *trained* to be
order-robust. SCMD trains with `BASE` shuffled every epoch, which is order augmentation — the
standard mitigation, and a strong one. So this paper does not prove SCMD's *structural* invariance
beats a *trained* invariance; it proves that an untrained model given an arbitrary order is
catastrophically sensitive. **The case that structure beats augmentation is made elsewhere and is
weaker than it looks**: `wang2025blockattention` shows training recovers all but 1.3 points of what
the mask costs, and `ruoss2023randomized`'s sorting ablation shows that after randomisation there is
no extractable order signal left anyway. **What structure buys over augmentation is a guarantee
rather than a rate** — zero variance across the `64!` orderings by construction, versus an empirical
variance that has to be measured at each checkpoint. For a project whose gate is a single pass@1
comparison against a matched baseline (`miller2024errorbars`, `card2020power`), removing a variance
component rather than shrinking it is worth more than the point estimate suggests.

## Caveats
- **GPT-2 (0.1B–1.5B) and GPT-3 (2.7B–175B), in-context, no training.** Causal decoders, prompted.
  SCMD is a from-scratch bidirectional encoder-decoder.
- **Four examples, 24 permutations, mostly on SST-2** for the headline figure; five random example
  sets are summarised for variance. The 13% relative improvement is across eleven classification
  tasks and is the paper's *method* result, not the sensitivity result.
- The items here are *labelled demonstrations*, which the model must both read and imitate. SCMD's
  slots are *candidate premises*, which the model must select among. The tasks are different enough
  that the 35-point figure is an order-of-magnitude analogy, not a transferable estimate.
- Published 2022; "the largest current models" means GPT-3 175B.
