# byrd2019importance — What is the Effect of Importance Weighting in Deep Learning?

Jonathon Byrd, Zachary C. Lipton (Carnegie Mellon University)
ICML 2019 (PMLR 97) · arXiv:1812.03372 · fetched 2026-09-16 · `pdf/1812.03372.pdf`

*(Added 2026-09-16 with Tier K. Keyed to the ICML year, as the P17 design cites it.)*

## Substantiates
- **The prior against P17's pad-weight sweep.** A per-class loss weight is importance weighting, and
  this paper's finding is that on a network able to separate its training data the weighting's
  effect **fades over epochs**. SCMD trains for ~100 epochs on data it fits (`<pad>` tail CE 0.003,
  learned by epoch 1), which is the regime where the paper predicts a pad weight stops mattering.
- **L2 restores some of the effect, dropout does not** — relevant because SCMD's arms carry weight
  decay; the paper's objection is that this is "the wrong abstraction", not that it fails.

## Verified quotes

> "We present the surprising finding that while importance weighting impacts deep nets early in
> training, so long as the nets are able to separate the training data, its effect diminishes over
> successive epochs." — Abstract

> "Moreover, while L2 regularization and batch normalization (but not dropout), restore some of the
> impact of importance weighting, they express the effect via (seemingly) the wrong abstraction: why
> should practitioners tweak the L2 regularization, and by how much, to produce the correct weighting
> effect?" — Abstract

## Scale validated at
Two-dimensional toy datasets with logistic regression and MLPs trained for 1,000–10,000 epochs, and
binary CIFAR-10 subsets (cats vs dogs, automobile vs truck) with deep conv nets. Classification with
minibatch SGD — no Adam, no sequence output.

## Relevance to SCMD P17
- The transfer has two gaps, both named in P17's design: SCMD runs **AdamW**, whose per-coordinate
  normalisation can partly cancel a class weight directly (`balles2018dissecting`), and SCMD's
  weighted class (`<pad>`) competes inside one **softmax** at every position rather than across
  examples. So the paper is a prior, not a prediction: it says to expect the pad-weight effect to
  shrink with epochs, and a Phase-1 arm that shows a stable late-epoch effect would be evidence
  against it.
- Its weight-decay clause is why P17 does not read a pad-weight effect in isolation from `wd`.

Quotes re-derive with: `pdftotext -q references/pdf/1812.03372.pdf - | grep -n '<phrase>'`.
