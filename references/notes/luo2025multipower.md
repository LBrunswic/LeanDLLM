# luo2025multipower — A Multi-Power Law for Loss Curve Prediction Across Learning Rate Schedules

Kairong Luo, Haodong Wen, Shengding Hu, Zhenbo Sun, Zhiyuan Liu, Maosong Sun, Kaifeng Lyu,
Wenguang Chen (Tsinghua · Zhipu · IIIS)
ICLR 2025 · arXiv:2503.12811 · fetched 2026-09-18 · `pdf/2503.12811.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 3. The strongest available answer to "which schedule"
that does not require running the schedules: it predicts the whole loss curve for an unseen schedule
from a handful of fitted runs.)*

## Substantiates

- **It is the method that would make SCMD's schedule question cheap.** The project's schedule
  evidence is thin for a structural reason: `doc/training-retrospective.md` §5 retired both of the
  early sweeps because `--steps` capped the run and not the cosine (GAP-RUNS-013/019), so every arm
  finished at >=99.98% of peak; and S37's twelve-arm screen, the first with a completed cosine, swept
  the peak LR and beta2 but not the schedule SHAPE. A law fitted on a few runs and then minimised
  over schedules is the shape of a cheap answer.
- **Its optimisation result is the independent corroboration for a WSD move.** The schedule it
  discovers by minimising predicted final loss resembles WSD and beats cosine — reached by curve
  fitting rather than by `hu2024minicpm`'s or `hagele2024cooldown`'s direct arms, and independent of
  `bergsma2025d2z`'s decay-to-zero ranking. Three unrelated methods pointing away from cosine is a
  different weight of evidence from one.
- **It formalises what Phase 0c measured at m=1.** The law's second term is a loss reduction induced
  by LR *decay* specifically, over and above the sum of learning rates. Phase 0c measured exactly
  that residual on SCMD's own trajectory: at the checkpoint's own eta the held-out loss is flat over
  3000 steps (0.251998 → 0.251988) while m=0.1/0.3 reach 0.2387 — a gain available only from lowering
  eta, not from more steps at the same one.

## Verified quotes

> "Our proposed law takes a multi-power form, combining a power law based on the sum of learning
> rates and additional power laws to account for a loss reduction effect induced by learning rate
> decay." — Abstract

> "We extensively validate this law on various model sizes and architectures, and demonstrate that
> after fitting on a few learning rate schedules, the law accurately predicts the loss curves for
> unseen schedules of different shapes and horizons." — Abstract

> "Moreover, by minimizing the predicted final pretraining loss across learning rate schedules, we
> are able to find a schedule that outperforms the widely used cosine learning rate schedule." —
> Abstract

> "Interestingly, this automatically discovered schedule bears some resemblance to the recently
> proposed Warmup-Stable-Decay (WSD) schedule" — Abstract

> "Figure 1: Optimizing the LR schedule induces a schedule (Opt) better than cosine and WSD
> schedules." — Fig. 1 caption

## Caveats

- **Single-pass decoder-only AR pretraining**, 25M–1B, on web-scale corpora. SCMD is a 47M
  encoder-decoder trained ~100 epochs over a 21M-token corpus; the law is fitted where each token is
  seen once, and nothing here says the decay term survives repetition. `chen2026augmentation` (Tier
  K) is the only repeated-data decay evidence the library has, and it measures decay gains <=0.017
  except under objective interference.
- **The law predicts pretraining LOSS**, which for SCMD is the quantity `[S17]`'s own retirement
  record says mismeasures the thing being optimised. A schedule chosen by minimising predicted loss
  is a schedule chosen on a proxy.
- Fitting needs "at most 3 pretraining runs" of the target configuration. At pilot tier that is
  ~3 x 1.4 days of node1 before any schedule is chosen — cheap against the alternative, not free.

Quotes re-derive with: `pdftotext -q references/pdf/2503.12811.pdf - | grep -n '<phrase>'`.
