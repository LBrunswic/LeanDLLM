# ajroldi2025averaging — When, Where and Why to Average Weights?

Niccolò Ajroldi, Antonio Orvieto, Jonas Geiping
(ELLIS Institute Tübingen · MPI for Intelligent Systems · Tübingen AI Center)
arXiv:2502.06761 · fetched 2026-08-03 · `pdf/2502.06761.pdf`

## Substantiates
- **whitepaper §8.1, `EMA 0.999` (the EMA weights are what gets evaluated)** — the largest controlled
  evaluation of weight averaging found, on AdamW/NadamW rather than SGD, and it answers the exact
  question SCMD's spec leaves open: *is EMA redundant with the LR decay?*
- **§8.1, LR schedule row** — measures the EMA/decay interaction directly, on a **124M transformer**.

## Verified quotes

> "Averaging checkpoints along the training trajectory is a simple yet powerful approach to improve
> the generalization performance of Machine Learning models and reduce training time." — Abstract

> "We show that averaging can significantly accelerate training dynamics across seven different
> models and architectures and estimate a 12% reduction in GPU-hours to train the entire AlgoPerf
> suite up to the validation target compared to our baseline." — §1, contribution 1

> "Beyond efficiency gains, we demonstrate how averaging achieves improved generalization across all
> the considered workloads, and show that combining WA with learning rate annealing yields optimal
> results." — §1, contribution 2

> "Finally, we demonstrate how averaging checkpoints can act as a proxy for a shorter learning rate
> decay, but that it cannot fully replace learning rate schedules, at least within the explored
> variants, addressing an important question about the role of these techniques (Hägele et al.,
> 2024; Defazio et al., 2024b)." — §1, contribution 3

**The answer to "is EMA redundant with a WSD/D2Z decay": no, and neither replaces the other.**
This corroborates `hagele2024cooldown` Takeaway 5 (SWA reduces the gap but does not close it) from a
much broader benchmark, and on AdamW rather than SGD.

> "Averaging horizon. We further investigate the relationship between the optimal averaging window
> and training efficiency. Figure 3 reveals a consistent trend across workloads: whereas moderate
> weight averaging significantly reduces the number of steps required to reach the validation target,
> both excessively small and excessively large horizons can be suboptimal, resulting in minor
> speed-ups." — §4

> "Whereas AdamW reaches the target validation loss in about 3200 steps at best, both LAWA and EMA can
> shorten this time by roughly 30% (Figure 9; Figure 14a; Table 4). The magnitude of this speed-up
> clearly dependends on the predefined target, and although the validation loss of the averaged
> checkpoints is dominated by AdamW's, the gap between the two shrinks as training proceeds—or more
> precisely, as the learning rate decreases. Indeed, we observe only minimal benefits in terms of
> final validation perplexity when comparing the final model obtained with AdamW with the one from
> LAWA and EMA" — §7

**This is the finding that should change how SCMD reports its numbers.** The EMA's advantage is
*large mid-run and small at the end*, and it shrinks precisely as the LR decays. SCMD evaluates the
EMA weights; the honest reading is that this buys a lot during the run — including at the
intermediate pass@1 checks that gate the 2.4-day launch — and near-nothing at the final checkpoint
if a proper decay is used.

> "Weight Averaging on top of a finely tuned AdamW when training a 124M transformer on 5B FineWebEdu
> tokens." — Fig. 9 caption

> "Small values of ν pair well with large β, and vice versa. Many configurations outperform the
> baseline (AdamW, ≈ 3200 steps to target), but extreme values of β or ν might hinder performance
> gains." — Fig. 9(b) caption

> "In our setting, the choice of ν = 1, β = 0.9 from Sanyal et al. (2023) is indeed suboptimal, and a
> higher" — §7

(continues: "*value of β is needed when collecting checkpoint at every step*".) `ν` is the checkpoint
**sampling frequency** and `β` the EMA decay. SCMD updates its EMA every step (`ν = 1`), so this
sweep says it needs a **high β** — 0.999 is on the correct side, and the paper's own grid runs β up
to 0.99 with ν up to 1024. Worth noting that `β = 0.999` at `ν = 1` gives a horizon of ~1,000 steps,
which is **1/3 of one epoch** for SCMD (3,013 steps/epoch) — a very short averaging window relative
to the data.

> "we find that, when properly tuned, EMA can match LAWA's" — §7

> "Unlike Sanyal et al. (2023), we show that an Exponential Moving Average of model parameters can
> successfully match the performance gains of LAWA when appropriately tuned. We further investigate
> the role of averaging hyperparameters, and comment on the connection between sampling frequency,
> rolling window length, and discount factor in LAWA and EMA." — §7, opening

Relevant because `hagele2024cooldown` reported EMA *worse* than windowed SWA; this paper says the two
match **once β and ν are tuned jointly**, which is the more likely reading of that one-line negative.

> "We limit our analysis primarily to NadamW and AdamW as the baseline optimization algorithms." —
> §8, Limitations

## Caveats
- The benchmark is **AlgoPerf**: DLRM/Criteo, U-Net/FastMRI, ViT/ImageNet, GNN/OGBG,
  Transformer-Big/WMT, Conformer and DeepSpeech/LibriSpeech, plus a 124M decoder-only transformer on
  5B FineWebEdu tokens. **Single pass throughout.** None of these is a masked-diffusion model and
  none repeats data 100×.
- AlgoPerf's evaluation is *time-to-a-fixed-validation-target*, which flatters any method that helps
  mid-run. SCMD's gate (R4, verified pass@1 at the end) is the *other* framework — option (B) in the
  paper's own taxonomy — and the paper is explicit that final-performance gains are "minimal".
- The 124M-transformer study "deviates from AlgoPerf, neither a well-defined target nor a strong
  baseline" is available, so the authors construct one; it is the smallest and least controlled arm
  but the closest to SCMD.
- The β/ν grid tops out at β = 0.99. SCMD's 0.999 is extrapolated from it, not measured in it.
- Nothing here addresses whether averaging interacts with **memorisation** under repetition, which is
  the mechanism `xue2023repeat` says dominates SCMD's regime.
