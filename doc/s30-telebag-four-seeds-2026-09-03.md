# `tele-bag` over four seeds: `[S30]` authorises no `[S31]` arm — and the interval that said otherwise

**2026-09-03 · ws-rtx5080-bottom card 1 (all four seeds, deliberately) · NOT A GATED MEASUREMENT.**

## The rule, quoted from the queue header that pre-registered it

> `tele-bag` clears the floor only if its paired delta is positive with a CI excluding zero in ALL
> FOUR seeds AND the four-seed mean exceeds 0.0074. Otherwise `[S30]` authorises NO `[S31]` arm,
> and that is the finding rather than a disappointment.

`tele-bag` was the only representation arm `[S30]`'s seven-arm screen authorised: every other arm
either flipped sign with both intervals excluding zero (`gnnlib`, `bag-gnn`) or landed at or below
the control (`tele-tok`, `d8-tok`). Its two-seed deltas were +0.007443 and +0.007126 against a
run-to-run floor of 0.0074 — an effect equal to the floor to three decimals, which is exactly the
shape two seeds cannot settle. Seeds 2 and 3 were run to settle it.

## The result

| seed | paired delta (`tele-bag − ctl`, pointer MRR) | 95% CI | n | sign |
|---|---:|---|---:|:--:|
| 0 | +0.007443 | [+0.001097, +0.013796] | 3,104 | + |
| 1 | +0.007126 | [+0.001463, +0.012879] | 3,104 | + |
| 2 | **−0.041920** | [−0.048912, −0.034896] | 3,104 | − |
| 3 | **−0.010365** | [−0.016783, −0.003879] | 3,104 | − |

Four-seed **mean −0.009429** against a bar of **+0.0074**. The signs disagree two-and-two. **Both
pre-registered conditions fail, so `[S30]` authorises no `[S31]` arm.** All four arms share
`design_sha e86cd61a4de12e93`, so this is not the cross-design scoring defect that voided `[S34]`'s
first numbers; the comparison is valid and the answer is negative.

### It is not an artifact of the card reclaim

Seed 2's `tele-bag` was SIGKILLed at 6,622 of 25,000 steps when another tenant took both 5080 cards
on 2026-08-31, and re-ran from its own checkpoint at step 6,500 — so it is the one arm whose
training crossed a resume, and it is also the most negative. The obvious confound is a restarted LR
schedule, and it did not happen: the resumed arm's `lr` is continuous across the boundary
(2.753016e-04 at 6,500, 2.752909e-04 at 6,501) and **identical to the clean control's at every
step sampled, down to 3.000001e-05 at 24,999**, with comparable terminal loss (0.25160 vs 0.25680).
Seed 3 then ran fresh, with no kill and no resume, and is **also negative** (−0.010365). The
resume hypothesis is dead on both counts.

## The finding that outlives the verdict: the interval was the wrong one

**Every one of the four per-seed 95% CIs excludes zero, and the signs still disagree.** That is not
a paradox, it is a diagnosis:

| quantity | value |
|---|---:|
| typical within-seed 95% half-width | ~0.006349 |
| sd of the delta ACROSS seeds | **0.023204** |
| ratio | **3.7×** |
| four-seed mean ± SE | −0.009429 ± 0.011602 |
| t (3 df) | −0.813 |

The per-seed interval is sampling precision over 3,104 pointer positions **within one training
run**. It is blind to the variance between training runs, which here is 3.7× larger and dominates.
Across seeds the effect is indistinguishable from zero (t = −0.813); within any single seed it is
"significant" — twice in each direction. This is pseudo-replication, and it is the reason a
two-seed screen with both intervals excluding zero was never evidence of anything.

The control's own level makes the same point without any arm to compare: `ctl`'s pointer MRR reads
**0.150735 / 0.167946 / 0.187814 / 0.170927** across the four seeds — a range of 0.037, five times
the +0.0074 effect the screen was built to resolve.

`[S34.promotion]`'s `null_floor = 0.0074` is described there as *"simultaneously the noise floor and
the instrument's resolution, so a null result here cannot later be waived as underpowered"*. That
sentence is right about what it claims and the number is calibrated on the wrong variance
component: it is the v2 duplicate-pair maximum and the realised within-seed half-width, and neither
sees between-run spread. **No change to any threshold is proposed here** — proposing one having
just seen a screen come out negative is the move WR-20 refuses. It is recorded, with the arithmetic,
as a question for the maintainer: every two-seed conclusion in the `[S30]`/`[S33]`/`[S34]` screens
rests on this same interval.

## Provenance

`$data_root/data/s30_v1/s30_screen.json`, `s30_screen_s1.json`, `s30_telebag_s2.json`,
`s30_telebag_s3.json` and the `*-mrr.json` beside them (ws-rtx5080-bottom card 1, all four seeds —
splitting seeds across cards would price the card along with the seed). Deltas re-derive with
`tools/measure/pointer_mrr_delta.py --arm-json … --control-json …`; the LR trace is
`step_metric` in that host's `metrics.sqlite3`.
