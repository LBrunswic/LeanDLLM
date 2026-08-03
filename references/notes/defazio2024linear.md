# defazio2024linear — Optimal Linear Decay Learning Rate Schedules and Further Refinements

Aaron Defazio, Ashok Cutkosky, Harsh Mehta, Konstantin Mishchenko
(Fundamental AI Research Team, Meta · Boston University · Google Research)
arXiv:2310.07831 · fetched 2026-08-03 · `pdf/2310.07831.pdf`

## Substantiates
- **whitepaper §8.1 `cosine peak → 3e-5`** — the theory side of `bergsma2025d2z`'s linear-to-zero
  result, plus the only measurement in the library that resolves a schedule comparison **against the
  number of epochs**, which is the axis SCMD is extreme on (100).
- **whitepaper §8.1 and P5's supervisor** — the *Refined* schedule is constructed from the run's own
  logged gradient-norm sequence, which makes the schedule an instrument rather than a guess.

## Verified quotes

The schedule hierarchy over ten problems:

> "The Stepwise schedule is dominated by the Cosine schedule, and the Linear schedule matches or
> outperforms the Cosine schedule on all problems except ViT. The refined schedule further
> outperforms the Linear schedule on 5 of the 10 problems, but shows mixed results on ViT and
> RCNN." — §3.3

The epoch-count ablation, which is what makes this entry earn its place:

> "Our premise was that the cosine schedule is heavily over-fit to long training duration computer
> vision problems. As shown in Table 4a, the cosine schedule begins to under-perform the linear decay
> schedule and the refined schedules when training for less than 30 epochs." — §3.4

The language-model arm, at SCMD's parameter scale:

> "we validate our insights on Language Models by performing an additional set of experiments
> directly comparing to the setting explored in Chinchilla" — §3.5

> "contrary to popular wisdom, linear decay performs better than cosine decay across all model sizes.
> The Refined schedule further outperforms linear decay for all but the 3.5B sized model." — §3.5

The instrument, and why it is cheap:

> "Given the ease of logging" [ℓ]"1 norms compared to the internal Adam state, we advocate for weights
> to be the inverse of the" [ℓ]"1 norm (no squaring) when using Adam." — §3.2

Two honest limits the authors state themselves:

> "The refinement process produced degenerate schedules that fail on the CIFAR problems" — §3.3

> "Although our theoretical analysis assumes that the underlying optimization problems are convex, as
> we have demonstrated, our method appears to work well for non-convex deep learning problems in
> practice." — §4

## Numbers, transcribed
Table 4a — **CIFAR-10 test error % by training duration** (the epoch-resolved comparison):

| schedule | 1 epoch | 5 epochs | 30 epochs |
|---|---|---|---|
| Cosine | 35.80 ±0.27 | 15.07 ±0.11 | **6.08 ±0.03** |
| Linear decay | **33.84 ±0.17** | **14.36 ±0.07** | 6.12 ±0.08 |
| Refined | 34.04 ±0.19 | 14.59 ±0.08 | 6.24 ±0.06 |

Table 4b — **C4 validation loss, transformer LM, 10k steps, batch ≈ 524k tokens, LR 2e-4**:

| schedule | 117M | 284M | 1B | 3.5B |
|---|---|---|---|---|
| Cosine | 3.089 | 2.891 | 2.729 | 2.631 |
| Linear decay | 3.087 | 2.888 | 2.725 | **2.625** |
| Refined | **3.075** | **2.884** | **2.722** | 2.634 |

## Caveats
- **The epoch-resolved result (Table 4a) is CIFAR-10 image classification**, not language modelling,
  and its "epochs" are epochs over a 50k-image dataset with augmentation. It is evidence that *the
  schedule ranking depends on training duration*, not evidence about SCMD's 100 epochs of a 31.6M-token
  Lean corpus.
- **The LM arm (Table 4b) is single-pass, 10k steps, Chinchilla-style, decoder-only AR.** The margins
  at 117M are 0.002–0.014 nats with **no error bars reported**, i.e. at or below the seed noise floor
  that `picard2021seed` and `sellam2022multiberts` (both held) would predict. Read it as "linear does
  not lose", not as "linear wins".
- The refinement procedure needs a gradient-norm sequence from a *previous* run of the same problem,
  and it **failed outright on CIFAR** — the authors say so. It is a second-run tool.
- The theory is a convex last-iterate bound; the authors are explicit that the non-convex case is not
  covered and, citing Drori & Shamir, cannot be.

## What it settles for SCMD
**It supplies the one thing the second pass's Finding 6 said the literature did not have — a
schedule comparison resolved on the epoch axis — and it points the *opposite* way from the
token-axis evidence.**

`bergsma2025d2z` (held) ranks Linear-D2Z above Cosine-D2Z at ≥1B on single-pass data, with the margin
*growing* as batch size falls, which reads as a straightforward case against SCMD's cosine→3e-5. This
paper agrees on the token axis (its 117M–3.5B LM table has linear ≥ cosine everywhere) but its
duration ablation says **cosine's advantage is what long training buys**: at 30 epochs cosine wins,
at 5 and 1 it loses. SCMD runs **100**.

So the honest state after this pass is: **the two axes disagree, SCMD is extreme on both, and the
crossover has never been measured in SCMD's cell.** That is a finding, not a decision. What it rules
out is treating "linear-to-zero is better" as settled — the epoch axis is a live confound, and the
one measurement of it runs the other way.

Two concrete carry-overs:
- **Log the gradient-norm ℓ1 sequence per step from the pilot.** It costs nothing (the norm is
  already computed for `grad_clip 1.0`), it is what the Refined schedule is built from, and it is
  independently the input `wortsman2023proxies` (held) and `kumar2025zclip` want for divergence
  detection. One logged series serves three purposes.
- **If P4 wants a schedule change, the cheap decisive experiment is inside the pilot**: cosine→3e-5
  against linear→0 at matched peak LR and matched steps, ≥2 seeds per arm, read on verified pass@1
  rather than validation loss. At 117M the published margin is smaller than the seed spread, so a
  single-seed schedule comparison would be uninterpretable.
