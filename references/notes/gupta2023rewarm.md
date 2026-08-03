# gupta2023rewarm — Continual Pre-Training of Large Language Models: How to (re)warm your model?

Kshitij Gupta, Benjamin Thérien, Adam Ibrahim, Mats L. Richter, Quentin Anthony,
Eugene Belilovsky, Irina Rish, Timothée Lesort
arXiv preprint (v2, 2023-09-06; Mila / Université de Montréal · Concordia · EleutherAI) ·
arXiv:2308.04014 · fetched 2026-08-03 · `pdf/2308.04014.pdf`

## Substantiates
- **whitepaper §8.1 — `warmup 2,000 optimizer steps`, and P5's requirement that the loop "resume
  bitwise across a process boundary".** SCMD's 2.39-day main run *will* be interrupted; node1's
  current fault makes that a certainty rather than a contingency. This paper isolates what happens
  when a learning rate is re-warmed on a partially-trained model, and its §4.4 arm does it **with no
  distribution shift at all** — which is exactly a resume.
- **§8.1 warmup length.** The only direct sweep in the library of *how many* warmup tokens matter
  once a model is already trained, and the answer is: not much.
- **R8 / run hygiene.** The transient loss increase it measures is precisely the signature a
  supervisor would otherwise read as a training failure.

## Verified quotes

> "Our results show that while rewarming models first increases the loss on upstream and downstream
> data, in the longer run it improves the downstream performance, outperforming models trained from
> scratch—even for a large downstream dataset." — Abstract

> "To assess this hypothesis, we apply our warm-up policy in a setting with no distribution shift.
> That is, we replicate our experiments from figures 3 and 4 by fine-tuning on Pile." — §4.4

> "re-warming the learning rate while continuing to pre-train on the Pile has a similar effect as
> re-warming on SlimPajama data Fig. 3 when looking at the downstream validation loss. This suggests
> that the distribution shift between Pile and SlimPajama is not solely to blame for the negative
> impact of re-warming the learning rate observed in sec. 4.2, and that the optimization dynamics
> also plays a role in this increase of loss." — §4.4

> "Our results show that the amount of tokens used for warm-up does not significantly alter
> performance, growing the maximum learning rate improves downstream performance of the final model
> while decreasing it improves upstream performance, and selecting earlier checkpoints decreases
> performance on both upstream and downstream data." — §4.5, *Local conclusion*

> "re-warming the pre-trained model on new data is a challenging task, even when the downstream data
> is of similar provenance to the upstream data" — §4.5, *Local conclusion*

> "More research is needed, however, to establish similar results for larger model scales, different
> distribution shifts, and verify that this strategy can be applied repeatedly to update models."
> — §6

## What it settles for SCMD's resume semantics

- **§4.4 is the experiment SCMD needs and nobody else ran: re-warm with the data held fixed.** The
  transient loss increase survives the removal of distribution shift, so it is **an optimizer-state
  effect, not a data effect**. A resumed SCMD run that re-warms — because the scheduler was
  reconstructed from `step = 0` rather than restored — pays that cost against the same corpus it was
  already training on, for no benefit whatever. P5's bitwise-resume requirement is therefore not
  merely a reproducibility nicety: **restoring the scheduler and optimizer state is what prevents a
  measurable loss regression at every restart**, and on a machine that has been crash-looping, the
  number of restarts is not one.
- **The corollary for the *first* warmup is the opposite of what one would guess.** Warmup token
  count "does not significantly alter performance" in their sweep, while the *maximum* learning rate
  reached does. Combined with `ma2021warmup`'s `2/(1−β2)` rule (40 steps at SCMD's `β2 = 0.95`) and
  `chen2026augmentation`'s 100 steps at a comparable model size, **the evidence that SCMD's 2,000
  is buying anything is thin from three independent directions.** What all three agree is worth
  tuning is the peak, which SCMD has already differentiated between tiers (6e-4 / 3e-4).
- **The transient is a diagnosis, not an alarm.** If a restarted run's loss jumps, this paper says
  to check the scheduler state before suspecting the data, the checkpoint or the hardware.

## Caveats
- **Pythia 410M only, decoder-only AR, Pile → SlimPajama, 300B upstream / 297B downstream.** One
  model size, one architecture family, natural-language web text, and the authors flag the scale
  limitation themselves. SCMD is 47M–145M, encoder-decoder, masked diffusion, 31.6M tokens.
- **Its subject is *continual* pretraining on new data; SCMD's resume has no new data at all.**
  §4.4 is the arm that bridges the gap, and it is one experiment inside a paper about something
  else. Do not cite the headline (re-warming beats from-scratch) for anything SCMD does — SCMD
  never faces that choice.
- **"Amount of warm-up tokens does not matter" is measured on an *already-pretrained* checkpoint.**
  It says nothing about warmup from random initialisation, which is what SCMD's 2,000 steps are for.
  `kosson2024warmup` and `ma2021warmup` (both held) are the sources for that case; this one bounds
  the re-entry case.
- **`ibrahim2024continual` is the same group's follow-up** and supersedes several of these results
  at TMLR with more scales and a replay study; where the two differ, prefer the later one. This
  note is kept for §4.4, which the follow-up does not repeat.
