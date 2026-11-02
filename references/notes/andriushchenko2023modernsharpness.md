# andriushchenko2023modernsharpness — A Modern Look at the Relationship between Sharpness and Generalization

Maksym Andriushchenko, Francesco Croce, Maximilian Müller, Matthias Hein, Nicolas Flammarion
(EPFL · University of Tübingen)
ICML 2023 · arXiv:2302.07011v2 (14 Feb 2023) · fetched 2026-09-18 · `pdf/2302.07011.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 2. The large-scale empirical half, and the only entry
in this lane that includes TRANSFORMERS.)*

## Substantiates

- **It answers the obvious rebuttal to `dinh2017sharpminima`.** That objection is repaired in
  principle by reparametrisation-invariant sharpness — `kwon2021asam`'s adaptive sharpness, already
  in the library as Tier K. This paper tests the repaired quantity at scale and reports that it still
  does not correlate with generalisation. So the flatness objection survives its own fix.
- **It names the confound that is exactly SCMD's situation**: sharpness correlates not with
  generalisation but with training parameters *like the learning rate*, which can be positively or
  negatively correlated with generalisation depending on setup. Every P17 branch varies precisely the
  learning rate; so a post-hoc "the high-m endpoints are flatter" reading would be measuring the
  multiplier, not a property of the solutions.
- **It reports the sign SCMD measured.** Its "sharper minima can generalize better" observation on
  out-of-distribution error is the same direction as Phase 0c's held-out loss rising monotonically
  with m — flatter (by the catapult account) and worse.
- **It is the only lane-2 entry covering transformers**, which is what makes the lane applicable to a
  47M encoder-decoder rather than only to vision CNNs.

## Verified quotes

> "However, standard sharpness is not invariant under reparametrizations of neural networks, and, to
> fix this, reparametrization-invariant sharpness definitions have been proposed, most prominently
> adaptive sharpness (Kwon et al., 2021). But does it really capture generalization in modern
> practical settings?" — Abstract

> "We focus mostly on transformers for which little is known in terms of sharpness despite their
> widespread usage." — Abstract

> "Overall, we observe that sharpness does not correlate well with generalization but rather with
> some training parameters like the learning rate that can be positively or negatively correlated
> with generalization depending on the setup." — Abstract

> "Interestingly, in multiple cases, we observe a consistent negative correlation of sharpness with
> out-of-distribution error implying that sharper minima can generalize better." — Abstract

> "Finally, we illustrate on a simple model that the right sharpness measure is highly
> data-dependent" — Abstract

## Caveats

- **Settings are ImageNet/CIFAR-10 from scratch plus CLIP and BERT FINE-TUNING** — a pre-trained
  model adapted on a downstream task, not a from-scratch encoder-decoder trained ~100 epochs on a
  21M-token corpus. The transformer coverage is real but it is not SCMD's regime.
- **It is a correlational study over many trained models**, so it bounds what sharpness *predicts*,
  not what sharpness *does*. It is not evidence that SAM does not work — `foret2021sam` and
  `bahri2022samlm` (Tier K) stand, and P17's SAM arm is admitted on a gradient-gap branch, not on a
  sharpness branch.
- Its own closing caveat is that the right sharpness measure is data-dependent and poorly understood;
  this note carries that forward rather than reading the paper as a negative result about curvature
  measurement in general.

Quotes re-derive with: `pdftotext -q references/pdf/2302.07011.pdf - | grep -n '<phrase>'`.
