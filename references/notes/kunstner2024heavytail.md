# kunstner2024heavytail — Heavy-Tailed Class Imbalance and Why Adam Outperforms Gradient Descent on Language Models

Frederik Kunstner, Robin Yadav, Alan Milligan, Mark Schmidt, Alberto Bietti
(University of British Columbia · Canada CIFAR AI Chair · Flatiron Institute)
NeurIPS 2024 · arXiv:2402.19449 · fetched 2026-09-16 · `pdf/2402.19449.pdf`

*(Added 2026-09-16 with Tier K.)*

## Substantiates
- **P17's "dominant class first, tail later" reading.** Under gradient descent the loss on
  infrequent classes falls much more slowly than on frequent ones; Adam and sign-like methods are
  far less sensitive. SCMD's decoder canvas is the extreme case of this: `<pad>` is 91.3% of scored
  positions, and the pointer class is rare — so the per-class channel a pad weight acts through is
  exactly the one this paper isolates.
- **The mechanism is not noise.** The gap appears with deterministic training too, so it is a
  property of the class distribution, not of minibatch variance — which is why P17 measures
  per-class gradients (D1) rather than only a noise scale.

## Verified quotes

> "We show that a key factor in this performance gap is the heavy-tailed class imbalance found in
> language tasks. When trained with gradient descent, the loss of infrequent words decreases more
> slowly than the loss of frequent ones." — Abstract

> "On the other hand, Adam and sign-based methods are less sensitive to this problem." — Abstract

> "SGD makes little to no progress on low-frequency classes while Adam makes progress on all
> groups." — Fig. 1 caption (GPT2-Small on WikiText-103)

> "stochasticity is not the cause of the slow performance of SGD on low-frequency" — §4, Discussion and limitations

## Scale validated at
GPT2-Small (and a larger transformer at 512 × 1,024-token minibatches) on WikiText-103; CNNs on
vision datasets re-sampled to be heavy-tailed; linear models, where the continuous-time proof lives.
Next-token AR only.

## Relevance to SCMD P17
- SCMD already runs Adam, so this paper is **not** an argument for switching away from SGD; it is
  the argument that Adam's per-coordinate normalisation is what currently rescues the rare pointer
  class, and therefore that a *pad weight* (which rescales one class's gradient contribution before
  normalisation) acts on the channel Adam is already compensating. Read with `balles2018dissecting`
  and `wang2025muontail`, which says Muon compensates further.
- The paper never measures a schedule × imbalance interaction; `doc/p16-literature.md` §2 records
  that nothing found does.

Quotes re-derive with: `pdftotext -q references/pdf/2402.19449.pdf - | grep -n '<phrase>'`.
