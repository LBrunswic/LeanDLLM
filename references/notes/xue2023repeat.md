# xue2023repeat — To Repeat or Not To Repeat: Insights from Scaling LLM under Token-Crisis

Fuzhao Xue, Yao Fu, Wangchunshu Zhou, Zangwei Zheng, Yang You
(National University of Singapore · University of Edinburgh · ETH Zürich)
NeurIPS 2023 · arXiv:2305.13230 · fetched 2026-08-03 · `pdf/2305.13230.pdf`

## Substantiates
- **whitepaper §8.1, `dropout 0.0 encoder / 0.1 decoder`** — the closest setting in the literature to
  SCMD's: **T5 encoder–decoder, masked-LM objective, limited data repeated for many epochs**. It is
  the direct evidence that dropout should be *on* when data is repeated.
- **§8.1, `wd 0.1`** — the one ablation found that adds weight decay on top of dropout in the
  repeated-data regime, and reports it destabilised training.
- **whitepaper §2.3 / C2** — the counterweight to `prabhudesai2025diffusion`'s repetition tolerance:
  the failure mode of repetition is *memorisation*, and it is a function of parameter count.

## Verified quotes

> "we explore whether widely used regularization can alleviate multi-epoch degradation. Most
> regularization techniques do not yield significant improvements, except for dropout, which
> demonstrates" — Abstract

> "(8) While most existing transformer regularization techniques struggle, dropout proves to be
> highly effective, despite its infrequent usage in LLM pre-training; (9) Dropout can be introduced
> only at the later stage of pre-training (after a few epochs) to ensure faster learning at the early
> stage of pre-training;" — §1

**Table 4 (§4), the numbers.** Validation MLM accuracy, `2²⁷` tokens × `2⁸` epochs where "Limited
Data" is ✓:

| Limited data | Dropout | DropPath | Label-smooth | Weight decay | Val Acc |
|---|---|---|---|---|---|
| ✗ | ✗ | ✗ | ✗ | ✗ | **64.5** |
| ✗ | ✓ | ✗ | ✗ | ✗ | **63.6** |
| ✓ | ✗ | ✗ | ✗ | ✗ | **61.7** |
| ✓ | ✓ | ✗ | ✗ | ✗ | **62.9** |
| ✓ | ✓ | ✓ | ✗ | ✗ | 63.0 |
| ✓ | ✓ | ✗ | ✓ | ✗ | 62.6 |
| ✓ | ✓ | ✗ | ✗ | ✓ | **Nan** |

**The sign of dropout flips with the data regime**: −0.9 points with plentiful data (64.5 → 63.6),
**+1.2 points** with repeated data (61.7 → 62.9). This is exactly the reversal SCMD's spec has not
accounted for — encoder dropout 0.0 is the plentiful-data setting.

> "Our findings indicate that using dropout alone is highly effective in alleviating the multi-epoch
> degradation. Adding additional regularizations on top of dropout does not lead to further
> performance improvements. In fact, introducing weight decay can even make the training process
> unstable." — §4

The `Nan` row is what "unstable" means. This is a **single T5 configuration and no diagnosis is
given**, so it is a flag to instrument rather than a reason to drop weight decay — but SCMD runs
`wd 0.1` *and* is about to add dropout in the repeated-data regime, which is the exact cell that
NaN'd here.

> "In the first 215 steps, we did not employ dropout, and for the remaining 219 − 215 steps, we
> applied dropout with a rate of 0.1. The results show that the model with dropout introduced at a
> later stage performs comparably to the model with dropout from the beginning. Upon closer
> examination, we also observed that the model using dropout later outperforms the model with dropout
> from the start during the early stages of pre-training." — §4, Insight (9)

(superscripts are lost: the schedule is **no dropout for the first 2¹⁵ ≈ 32k steps of a 2¹⁹ ≈ 524k
step run**, then dropout 0.1 — i.e. dropout off for the first **6.25%**.) Directly implementable for
SCMD and it costs nothing: a `dropout_start_step`.

> "they indicate that setting the dropout rate to 0.2 or 0.3 yields the optimal performance." — §4,
> Insight (11)

Swept over {0.1, 0.2, 0.3, 0.4, 0.5} at Large/XL scale. **SCMD's decoder 0.1 is at the bottom of
that range and its encoder 0.0 is outside it.**

> "we observe that the model with less parameters is less influenced by the usage of repeated tokens,
> indicating a reduced impact of multi-epoch degradation." — §3.2

> "although the model with more computation achieves slightly better performance when scaling the
> FLOPs alone, we do not observe a clear increase in degradation." — §3.2

Parameter count, not FLOPs, drives multi-epoch degradation — so SCMD's 47M pilot is *less* exposed
than its 145M main, and a dropout rate tuned on the pilot will under-regularise the main.

> "Training LLM with a larger dataset for multiple epochs can alleviate the multi-epoch degradation;
> (4) The use of high-quality data5 does not" — §1

> "Even when employing a suitable dropout rate, there is still a substantial gap between models
> trained" — App. A.4

Dropout mitigates, it does not remove, the penalty for repetition.

## Caveats
- **T5 v1.1 encoder–decoder with a span-corruption MLM objective** — architecturally the closest
  match in this lane to SCMD, and the objective is a masked one, but it is **not** a diffusion
  objective: there is no `t`-dependent mask rate and no `1/t` weighting, and the corruption rate is
  fixed at T5's 15%. Whether dropout's benefit survives an objective whose *own* noise level already
  varies per step is untested.
- Scales are **Base (250M) to XL (2.8B)** — above SCMD's 47M/145M. Insight (5) says smaller models
  suffer *less* multi-epoch degradation, so SCMD's need for dropout is plausibly smaller than these
  numbers imply, and the dropout-rate optimum of 0.2–0.3 was found at XL.
- Repetition here is **literal**: the same tokens in the same spans. SCMD **resamples distractor
  premises every epoch**, so each epoch presents a different `BASE` set for the same target — a real
  augmentation that nothing in this paper measures. It plausibly shifts SCMD toward the
  plentiful-data end and therefore toward *less* dropout; this is unquantified and is the single
  biggest gap between this paper's setting and SCMD's.
- The weight-decay `Nan` is one cell of one table with no follow-up. Do not read it as
  "weight decay is unsafe"; read it as "instrument the run if you enable both".
- The paper's repetition factor is 2⁸ = 256 epochs at the extreme; SCMD plans 100. Same order.
