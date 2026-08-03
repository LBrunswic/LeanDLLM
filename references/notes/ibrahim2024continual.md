# ibrahim2024continual — Simple and Scalable Strategies to Continually Pre-train Large Language Models

Adam Ibrahim, Benjamin Thérien, Kshitij Gupta, Mats L. Richter, Quentin Anthony, Timothée Lesort,
Eugene Belilovsky, Irina Rish
TMLR (06/2024) · arXiv:2403.08763 · fetched 2026-08-03 · `pdf/2403.08763.pdf`

## Substantiates
- **whitepaper §8.1 — `cosine peak → 3e-5`, and the property of a cosine that SCMD cannot afford.**
  §7.3 is the only measurement in the library comparing **cosine against a constant-then-anneal
  ("infinite") schedule in ordinary single-dataset pretraining from random initialisation**, at
  405M on 300B tokens, and the answer is that they reach the same final loss while only one of them
  is committed to a step count in advance.
- **P5 — the schedule's interaction with an interruptible run.** SCMD's main run is 2.39 days and
  ~284,800 steps on a machine that is currently crash-looping. A cosine fitted to a token budget
  cannot be shortened, lengthened, or resumed at a different budget without invalidating the
  schedule; the alternative measured here can.
- **§8.1 warmup and `gupta2023rewarm`'s transient** — this is the same group's fuller treatment,
  with the forgetting cost of re-warming quantified and a schedule that removes the need for it.

## Verified quotes

> "we show that a simple and scalable combination of learning rate (LR) re-warming, LR re-decaying,
> and replay of previous data is sufficient to match the performance of fully re-training from
> scratch on all available data" — Abstract

> "a cosine decay schedule requires us to know the total number of tokens we want to pre-train on in
> advance. This limits the ability to continue to pre-train a converged checkpoint." — §7.3

> "we observe that re-warming the learning rate can exacerbate forgetting" — §7.3

> "we explore “Infinite Learning rate schedules” (Zhai et al., 2022) which keep the learning rate at
> a constant value across all new tasks. This can help prevent forgetting by avoiding re-warming the
> learning on new tasks. Additionally, this schedule is independent of the total number of tokens"
> — §7.3

> "since a high constant learning rate is also suboptimal, we opt to perform a fast annealing of the
> learning rate at the end of pre-training, over a limited amount of tokens." — §7.3

> "We observe that all methods reach similar final validation loss showing that infinite learning
> rate schedules can be used for the common case of pre-training as well. These schedules
> additionally have the advantage that one can start annealing at any time in the constant phase to
> efficiently improves the loss when deciding to finalize pre-training, and a pre-annealing
> checkpoint can be loaded to continue pre-training." — §7.3

> "The checkpoint obtained at the end of this phase is the one one should resume from when
> continuing to pretrain on a new dataset." — §7.3, phase 3

> "Re-warming and re-decaying the learning rate from [O(η_max)] to [O(η_min)] improves adaptation to
> a new dataset" — §1, key findings

## The schedule question, stated for SCMD

The four phases — linear warm-up, cooldown to `η_const`, a **constant** phase of arbitrary length,
then a short anneal to `η_min` — are WSD with the middle phase explicitly unbounded. Against
`hagele2024cooldown` and `hu2024minicpm` (both held, both WSD advocates) and `bergsma2025d2z`
(held, linear-to-zero), this paper adds the arm none of them ran: **cosine vs constant-then-anneal
from random initialisation on one fixed dataset, matched final loss at 405M.** That is the closest
the literature gets to question (b), and the honest answer to (b) is:

- **On final loss, nothing distinguishes them at 405M/300B**, and no source measures the comparison
  at ≤150M on a *fixed corpus over many epochs*, which is SCMD's actual setting.
  `chen2026augmentation` runs WSD at 150M/100 epochs but has no cosine arm; `bergsma2025d2z`
  argues for linear-to-zero at ≥1B on single-pass data. **The gap is real and this note says so.**
- **On everything else, the constant-then-anneal shape strictly dominates for SCMD**, for reasons
  that are operational rather than statistical: the run length need not be committed in advance;
  the pre-anneal checkpoint is reusable, so a decision to extend the pilot from 100 epochs does not
  discard the run; and a restart re-enters a *constant* phase, where `gupta2023rewarm`'s
  optimizer-dynamics transient has nothing to re-warm from.
- **The cost is a decision SCMD would have to make anyway**: where to put `η_const` and how long to
  anneal. `hagele2024cooldown` (held) measures the cooldown fraction; ~10–20% of the run is the
  standard answer and is what `chen2026augmentation` uses.

## Caveats
- **Decoder-only AR, Pythia-style, 405M and 10B parameters, Pile / SlimPajama / German web text,
  single-pass.** No masked diffusion, no encoder-decoder, no repetition, no model below 405M.
- **The paper's subject is continual pretraining across dataset boundaries.** SCMD has one dataset
  and one task; the *replay* half of the recipe (5–25% of previous data) is inapplicable, and the
  re-warm/re-decay half applies to SCMD only through the schedule-shape argument in §7.3. Citing
  its headline for SCMD would be an error.
- **§7.3's single-dataset comparison is explicitly preliminary** ("preliminary experiments", "we
  leave the weak and strong shift cases to future work") and is three curves at one model size. It
  is evidence that the shapes tie, not a scaling law.
- **`zhai et al. 2022` is the origin of the infinite schedule**, for vision transformers; this paper
  is the LLM transposition. Neither is a diffusion LM.
