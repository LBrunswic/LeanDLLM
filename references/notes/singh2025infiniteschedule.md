# singh2025infiniteschedule — Beyond Cosine Decay: On the effectiveness of Infinite Learning Rate Schedule for Continual Pre-training

Vaibhav Singh, Paul Janson, Paria Mehrbod, Adam Ibrahim, Irina Rish, Eugene Belilovsky,
Benjamin Thérien
(Mila – Quebec AI Institute · Concordia University · Université de Montréal)
CoLLAs 2025 · arXiv:2503.02844 · fetched 2026-08-03 · `pdf/2503.02844.pdf`

## Substantiates
- **whitepaper §8.1 LR schedule** — the direct successor to `ibrahim2024continual` (held, same group),
  and the only schedule comparison in the library with a **masked-objective (MAE) arm** beside its
  language arm. It is the source for the claim that a schedule which never decays to its floor beats
  a repeated cosine, and — importantly for SCMD — it reports an advantage **during the initial
  pre-training phase**, not only across a domain shift.
- **P5's restart behaviour** — it prices re-warming, which is what a resumed run does if its schedule
  state is not restored.

## Verified quotes

The comparison and the verdict:

> "we systematically compare the widely used cosine schedule with the recently proposed infinite
> learning rate schedule and empirically find the latter to be a more effective alternative." — Abstract

> "Our extensive empirical evaluation across diverse image and language datasets demonstrates that
> the infinite learning rate schedule serves as a flexible and robust alternative without being
> restricted to a fixed iteration budget." — Abstract

> "in a small-scale Masked AutoEncoder (MAE) pre-training setup, it performs competitively against
> several strong baselines from the literature." — Abstract

> "maintaining knowledge retention and adaptability across tasks, while eliminating the need to know
> the total training iterations in order to fix a termination point." — Abstract

The two mechanisms it charges the cosine schedule with:

> "This implicitly assumes a terminal point in the training process, which severely limits the future
> pre-training on new datasets without undergoing significant forgetting." — §1

> "Secondly, re-warming the learning rate from its minimum value causes instability and exacerbates
> forgetting" — §1

The result that reaches beyond the continual setting — measured on the **first** dataset, i.e. from
random initialisation:

> "We begin pre-training on the DCLM dataset and observe that even in this pre-training phase, rapid
> annealing in the case of infinite schedule yields a lower validation loss compared to the cosine
> schedule, offering a competitive advantage." — §5.3

A configuration rule-of-thumb, which is the operational part:

> "Define the constant learning rate for Inf-Cos as the midpoint between" — §D

> "These insights allow practitioners to configure Infinite Schedules without exhaustive search, and
> makes it a more flexible and robust scheduler as compared to repeated cosine." — §D

## Caveats
- **The paper's subject is continual pre-training under distribution shift** (ImageNet → Places →
  FireRisk → MRI; DCLM → Stack). SCMD has **no** distribution shift — one fixed corpus, reshuffled
  and re-drawn per epoch. Almost every number here is a forgetting/retention measurement that has no
  SCMD referent. The §5.3 sentence about the *initial* phase is the exception, and it is one sentence.
- **The language model is a 440M-parameter GPT-NeoX-family decoder-only AR transformer** (24 layers,
  hidden 1024, GeGLU, rotary, batch 1024 × 2048 tokens, AdamW `β = (0.9, 0.95)`, wd 0.1, clip 1.0).
  The masked arm is a **ViT-B/16 MAE over images**, not a masked LM over text. Neither is masked
  diffusion, and neither repeats a small corpus.
- No seed replication is reported for the schedule comparisons.
- The infinite schedule introduces two new hyperparameters (`η_const` and the cooldown fraction `P`),
  and the paper's own results show the best configuration depends on whether a replay buffer exists —
  a knob SCMD does not have.

## What it settles for SCMD
**Very little that `ibrahim2024continual` did not already say — and that is worth recording, because
it means Finding 6's answer has not moved.** The second pass concluded that nobody has measured
cosine vs WSD-style schedules at ≤150M on a fixed corpus over many epochs. This paper is the closest
new candidate and it is still not that experiment: its axis is *distribution shift*, SCMD's is
*repetition*.

Two things it does add:

1. **The one non-continual sentence (§5.3) is the only evidence in the library that a
   constant-then-anneal schedule beats a cosine on the *first* dataset, from random init.** That is
   the direction SCMD would care about. It is one dataset, one seed, one model size — not enough to
   move a spec line, but enough that P4 should not assume the flexibility is bought at a loss cost.
   Read beside `ibrahim2024continual`'s *"all methods reach similar final validation loss"*, the two
   together say the schedule choice is roughly free in loss and strictly better in optionality.
2. **Re-warming is priced twice now** — here as forgetting, and in `gupta2023rewarm` (held) as a loss
   transient with the data held fixed. On a host that has been crash-looping, a schedule whose
   restart re-enters a *constant* phase has nothing to re-warm, which is the second pass's Finding 12
   arriving from a different direction.

**Read together with `shen2024powerscheduler`**, the operational picture is: a constant-plateau
schedule removes the re-warm penalty and the step-count commitment on the *shape*, but not on the
*peak*. Both halves belong in the same P4 paragraph.
