# lewkowycz2021decay — How to decay your learning rate

Aitor Lewkowycz (Google / Blueshift)
arXiv:2103.12682 · fetched 2026-09-18 · `pdf/2103.12682.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 3. Same author as `lewkowycz2020catapult` (Tier M),
one year later, on the decay half — which is why it is the natural bridge between this round's
catapult lane and its schedule lane.)*

## Substantiates

- **It gives a measurable TRIGGER for when to decay, from a quantity SCMD already logs.** Its claim
  is that well-tuned schedules decay after the weight norm bounces, and its scheduler (ABEL) decays
  by tracking the weight norm. SCMD's `step_metric` store already records per-step quantities and
  `references/train/notes/hyperparameters.md` records that nothing has ever chosen SCMD's decay point
  by measurement — this is a candidate criterion that costs one series, not a sweep.
- **Its negative result is the more useful half here.** Where the weight norm does not bounce, a
  complex schedule performs like a constant learning rate with a decay at the end — i.e. WSD.
  Combined with `luo2025multipower`'s discovered schedule and `bergsma2025d2z`'s ranking, that is a
  third independent route to "the stable-then-decay shape is what matters, the curve is detail".
- **It is the cited precedent for reading Phase 0c's noise-floor measurement as a schedule fact.** At
  m=1 held-out loss is flat over 3000 steps at epoch 49 while lower multipliers reach 0.2387: on this
  trajectory the remaining gain lives entirely in the decay term, which is what this paper's
  constant-plus-final-decay result predicts.

## Verified quotes

> "We find empirically that common fine-tuned schedules decay the learning rate after the weight norm
> bounces. This leads to the proposal of ABEL: an automatic scheduler which decays the learning rate
> by keeping track of the weight norm." — Abstract

> "Through extensive experiments in vision, NLP, and RL, we show that if the weight norm does not
> bounce, we can simplify schedules even further with no loss in performance." — Abstract

> "In such cases, a complex schedule has similar performance to a constant learning rate with a decay
> at the end of training." — Abstract

## Caveats

- **Preprint (March 2021), not a refereed venue as of this note.**
- **The weight-norm bounce is coupled to weight decay and to normalisation placement.** SCMD ships
  `weight_decay = 0.1` torch-coupled (so it anneals with the cosine — a known inconsistency recorded
  in `references/train/notes/hyperparameters.md`) and is pre-norm with tied embeddings; whether the
  bounce even occurs on this configuration is unmeasured. Adopting ABEL's trigger would require
  measuring that first.
- Experiments are vision (CIFAR/ImageNet), NLP and RL at 2021 scales under SGD-with-momentum and
  Adam; nothing at SCMD's epoch count, and nothing on a masked-diffusion objective.

Quotes re-derive with: `pdftotext -q references/pdf/2103.12682.pdf - | grep -n '<phrase>'`.
