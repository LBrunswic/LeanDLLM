# hernandez2022repeated — Scaling Laws and Interpretability of Learning from Repeated Data

Danny Hernandez, Tom Brown, Tom Conerly, Nova DasSarma, Dawn Drain, Sheer El-Showk, Nelson Elhage,
Zac Hatfield-Dodds, Tom Henighan, Tristan Hume, Scott Johnston, Ben Mann, Chris Olah,
Catherine Olsson, Dario Amodei, Nicholas Joseph, Jared Kaplan, Sam McCandlish (Anthropic)
arXiv preprint (2022-05-21) · arXiv:2205.10487 · fetched 2026-08-03 · `pdf/2205.10487.pdf`

## Substantiates
- **whitepaper §2.3 / C2 — the shape of the repetition penalty, and the one free diagnostic for
  it.** `muennighoff2023scaling` (held) fits *how much value* repeated tokens retain;
  `prabhudesai2025diffusion` (held) fits the diffusion-vs-AR crossover. Neither says what the
  damage *looks like from inside a run*. This one does, and it is the source both of them cite for
  the mechanism.
- **§8.1 / P5 run hygiene — a stopping and monitoring criterion SCMD can implement for free.** The
  peak degradation coincides with training loss on the repeated data approaching zero. SCMD's
  entire corpus is repeated data, so this is a metric SCMD already computes.
- **R1 (memorisation) and §7.3's `novel_premises` split.** The mechanism the paper reverse-engineers
  is a shift from generalisation to memorisation, with induction heads and copying disproportionately
  damaged — which is what §7.3's split is designed to detect and what randomised slot names were
  chosen to make unexpressible.

## Verified quotes

> "We find a strong double descent phenomenon, in which repeated data can lead test loss to increase
> midway through training. A predictable range of repetition frequency leads to surprisingly severe
> degradation in performance." — Abstract

> "performance of an 800M parameter model can be degraded to that of a 2x smaller model (400M
> params) by repeating 0.1% of the data 100 times, despite the other 90% of the training tokens
> remaining unique." — Abstract

> "data repeated a few times does not cause much damage to language model performance, data repeated
> very many times also does not cause much damage, but there is a peak in the middle where damage is
> surprisingly large." — §1, summary of results

> "Figure 2 on the right shows that the peak performance hit coincides with where the train loss on
> the repeated data approaches zero, similar to previously observed double-descent phenomena. This
> also provides a practical diagnostic for when repeated data is likely to be harming the model."
> — §1, summary of results

> "In the extreme case of 90% repeated data and the correct frequency of repetition (100x-10,000x),
> we confirm the presence of a literal double descent curve in which the loss decreases, increases,
> and then decreases again" — §2

> "We suspect there is a range in the middle where the data can be memorized and doing so consumes a
> large fraction of the model’s capacity, and this may be where the peak of degradation occurs."
> — §2

> "Repeated data causes a disproportionately large performance hit to copying, a mechanism for
> in-context learning." — §1, summary of results

> "We observe that using 3% repeated data at the worst number of repeated epochs caused on average a
> 32% reduction in effective model size on this task whereas it only caused at most a 15% reduction
> in effective model size on test loss." — §1, on induction heads

> "Repeated data can cause a divergence from power-law scaling." — §1, summary of results

## What it says about SCMD's 100 epochs

- **The non-monotonicity is the finding, and it cuts both ways.** "A few times" is safe and "very
  many times" is safe; the damage is a **peak in the middle**. SCMD sits at 100 repeats of 100% of
  the corpus, and the paper's closest measured cell — 90% repeated, 100×–10,000× — is where it
  reports a *literal* double descent at 800M. SCMD is 3–17× smaller than that, and the paper reports
  the harmful region moving with model size. **So the honest reading is: SCMD's configuration is
  inside the region this paper found dangerous for a larger model, and outside every region it
  measured for a smaller one.** That is a reason to instrument, not a prediction.
- **The instrument is free and SCMD should take it.** *"the peak performance hit coincides with
  where the train loss on the repeated data approaches zero"* — for SCMD, train loss **is** the loss
  on repeated data. **Train loss approaching zero while held-out loss turns up is the signature**,
  and P5's metric store already emits both. It costs nothing to add the crossing as a supervisor
  condition, and it is the only published early-warning for this failure.
- **`chen2026augmentation` measures the same turn at SCMD's scale**: an unaugmented 150M AR model
  on a fixed corpus bottoms out at **epoch 16** of 100. Read together, the two say the turn is real,
  arrives early, and is deferred by corruption of the input — which is the mechanism C2 rests on.
- **The copying/induction-head result is the sharpest one for a pointer-head model.** Repetition
  damages copying **3× more** than it damages test loss (in effective-model-size terms), and
  induction heads 32% against 15%. SCMD's pointer head over K=64 slots is, mechanically, a copying
  head: it selects a presented premise rather than generating it. **If repetition damage in SCMD
  concentrates the way it does here, it lands on the pointer head, and validation loss will
  understate it by roughly 2×.** Nothing in the library measures this for a diffusion model, and
  R4's gate is pass@1, not loss — which for once cuts in SCMD's favour, since pass@1 would see the
  damage that loss hides.

## Caveats
- **AR decoder-only transformers, 800K to 800M parameters, natural-language web text, single-pass
  on the *unique* portion.** The experimental design is "mostly unique data with a small repeated
  subset", which is the *opposite* of SCMD's "one corpus, everything repeated". The paper's own
  100%-repeated cell is not its subject; 90% is as far as it goes.
- **No diffusion arm.** Every mechanism here is measured on next-token prediction, and the whole
  case for C2 is that a masked-diffusion objective does not degrade this way. This paper is what
  the diffusion literature is claiming to escape, not evidence about the escape.
- **`DISCREPANCIES.md` risk (j) applies with full force**: this is C4-style English, and SCMD's
  corpus is Lean source, which is far more templated and self-similar. If anything that should make
  the memorisation regime *easier* to enter, not harder.
- **Extrapolation warning in the paper itself**: "Extrapolating the region of large degradation in
  Figure 4 predicts meaningful degradation of repeating data only 2 times for large (GPT-3 size)
  models" — an extrapolation the authors flag as shifting under compute-optimal training. Do not
  transport the numeric boundaries; transport the shape and the diagnostic.
