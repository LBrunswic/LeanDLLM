# qu2021rocketqa — RocketQA: An Optimized Training Approach to Dense Passage Retrieval for Open-Domain Question Answering

Yingqi Qu, Yuchen Ding, Jing Liu, Kai Liu, Ruiyang Ren, Wayne Xin Zhao, Daxiang Dong, Hua Wu,
Haifeng Wang · NAACL 2021
arXiv:2010.08191 · fetched 2026-08-01 · `pdf/2010.08191.pdf`

## Substantiates

- **whitepaper §7.1 — the `retrieval-hard` tier, and a failure mode it does not currently name.**
  §7.1 mines BM25 top-scoring non-dependencies as distractors, the same construction DPR uses
  (`karpukhin2020dpr`). RocketQA is the follow-up that measured what that construction gets wrong:
  the top-ranked non-labelled items are disproportionately *unlabelled positives*.
- **§9 / R2 — the reading of `premise_precision`.** A distractor that would in fact serve is a
  label error, and it lands specifically on the hardest examples.

## Verified quotes

> "we manually examine the top-retrieved passages that were not labeled as positives in the original
> MSMARCO dataset, and we find that 70% of them are actually positives. Hence, it is likely to bring
> false negatives when sampling hard negatives from the top-k retrieved passages." — §1

> "To obtain hard negatives, a straightforward method is to select the top-ranked passages
> (excluding the labeled positive passages) as negative samples. However, it is likely to bring
> false negatives (i.e., unlabeled positives), since the annotators can only annotate a few
> top-retrieved passages" — §4.2

> "our idea is to utilize a well-trained cross-encoder to remove top-retrieved passages that are
> likely to be false negatives. Because the cross-encoder architecture is more powerful for
> capturing semantic similarity via deep interaction and shows much better performance than the
> dual-encoder" — §4.2

> "We make three major technical contributions in RocketQA, namely cross-batch negatives, denoised
> hard negatives and data augmentation." — abstract

## How the failure mode transfers to SCMD, and how it does not

**It does not threaten sufficiency, and that is worth stating first.** §3's guarantee is
`gold_deps ⊆ BASE`; adding a premise that happens to be *usable* cannot falsify it, and
`sufficiency_frac = 1.0` stays true. Nothing about the corpus becomes unsound.

**What it does threaten is the label and the diagnostic.** A `retrieval-hard` distractor is drawn
from the non-dependencies of *this* target, which means "not cited by this proof", not "not usable
in any proof of this target". mathlib routinely carries several routes to the same fact — a `_iff`
form beside its `_le` sibling, a `Nat` and an `Order` version — and a lexically top-ranked
non-dependency is exactly where those live. When one is drawn:

- the gold label points at the cited premise, so the model is trained to prefer one of two correct
  answers on the tier built to be hardest — RocketQA's false-negative case, arriving by the same
  route;
- **§9's `premise_precision` is measured against the gold dep set**, so a model that pointed at the
  alternative and produced a *verifying* proof is scored as imprecise. R2's detection is
  *"near-100% premise precision with low pass@1"*, and this failure pushes the two apart for a
  reason that has nothing to do with the model.

**SCMD has a denoiser RocketQA did not: the REPL.** RocketQA needed a trained cross-encoder because
"is this passage relevant?" has no oracle. "Does a proof of TARGET exist from `BASE` with this
premise substituted?" is a Lean question, and `scmd.lean.verify` already answers a harder version of
it. The cheap instrument is `nearmiss.py`'s battery, already built and already REPL-pooled: run it
on `TARGET` with the *distractor added and the gold premise removed*, and a success is a
demonstrated false negative.

**Do not "denoise" the tier by dropping them — measure the rate.** Removing every retrievable
alternative would make the tier easier in precisely the direction §7.1 says is already the risk, and
would delete the examples where premise choice is genuinely non-unique. What is worth having is a
number: what fraction of `bm25_top` draws are provable substitutes, on a sample. That figure is what
tells a reader whether `premise_precision` is a measurement or an artifact.

## Caveats

- **Open-domain QA, not formal mathematics.** The 70% is MSMARCO's annotation sparsity (1.1 labelled
  positives against 8.8M passages) and does not transfer as a rate. mathlib's dep sets are extracted
  from the proof rather than annotated by sampling, so the analogous rate should be far lower —
  which is a hypothesis, not a finding, until it is sampled.
- **The three RocketQA contributions are for *training a retriever*.** SCMD trains no retriever;
  cross-batch negatives and data augmentation have no analogue here. Only the false-negative
  analysis transfers.
- **`karpukhin2020dpr` is the tier's precedent and stays so.** This bounds it rather than replacing
  it, the same way `first2023baldur` bounds C3.
