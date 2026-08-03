# xu2026dataconstrained — Data-Constrained Language Model Pretraining: Improved Regularization and Scaling Laws

Zhiwei Xu, Shihao Wu, Hanseul Cho, Wei Hu, Yixin Wang (University of Michigan · KAIST AI)
arXiv:2606.06888 · fetched 2026-08-03 · `pdf/2606.06888.pdf`

## Substantiates
- **R4 — directly, and against the current spec.** This paper re-runs the AR-vs-dLLM
  data-constrained comparison with the AR arm's regularisation *tuned* and the diffusion advantage
  largely disappears. SCMD's matched-baseline spec (`wd = 0.1`, the untuned value) is the
  configuration this paper identifies as the confound.
- **C2** — it decomposes `prabhudesai2025diffusion`'s result into "masking as regulariser" (worth
  ~1.3× unique data) and everything else.

## Verified quotes

> "MIR tests whether the random masking central to diffusion language models can benefit
> autoregressive pretraining without architectural changes or inference overhead." — Abstract

**The four-recipe comparison at 257M parameters on 100M unique tokens (§3.1, Figure 2):**

> "With wd = 0.1, we reproduce the finding that dLLM (3.60) outperforms multi-epoch AR (3.88). Large
> weight decay dramatically improves both: it reduces AR loss to 3.42 and, when ported to dLLM,
> reduces dLLM loss to 3.48." — §3.1

**The sign flips.** At `wd = 0.1` the diffusion arm wins by 0.28 nats; with weight decay tuned, the
AR arm wins by 0.06. One hyperparameter, held at the same "matched" value in both arms, decides the
direction of the headline result.

> "The two strongly regularized recipes have losses comparable at 140M, 257M, and 664M (see Table 4
> in Appendix A), implying that the previously reported AR–dLLM gap is largely explained by
> insufficient AR regularization." — §3.1

> "the optimal weight decay is consistently much larger than the standard value of 0.1, so following
> Kim et al. [2026a] we call this the strongly regularized recipe" — §4

> "Still, the fact that dLLMs avoid the repeated-epoch collapse seen in weakly regularized AR
> suggests that random input masking acts as an implicit regularizer in its own right." — §3.1

> "we estimate MIR's gain over the strongly regularized baseline to be equivalent to roughly 1.3× as
> much unique training data at the 200M–400M token budgets." — §1, Finding 2

Compare `ni2025superdata`'s ">3× data potential" for full diffusion. The residual — diffusion's
advantage *beyond* what masking-as-regularisation buys an AR model — is what SCMD's C2 actually
rests on, and neither paper isolates it.

**On the scaling law itself:**

> "The additive Chinchilla form [Hoffmann et al., 2022] fits poorly in this regime: it predicts that
> the validation-loss gap between two data budgets is independent of model size, whereas our
> experiments show that this gap grows with model size" — §1, Finding 2

> "We show that additive Chinchilla-style scaling laws do not fit the data-constrained, compute-rich
> regime, and propose SoftQ, a five-parameter scaling law that couples model and data size and
> substantially outperforms these alternatives." — §1, *Contributions*

**Independent corroboration** (§7, on `gao2025whatmakes`, i.e. arXiv:2510.04071):

> "Tuning a 0.6B model, they showed that each technique independently reduces validation loss and
> narrows the dLLM-AR gap, finding that stronger regularization (0.5 weight decay, 0.1 MLP dropout)
> or dLLM-style inputs separately make AR models competitive with dLLMs." — §7

Two groups, different scales, same conclusion: **`wd = 0.5` and MLP dropout on the AR arm**, not
`wd = 0.1`.

> "At 1.4B parameters, it also yields substantial downstream gains, including +10.2 points on BoolQ
> and +2.2 points on SciQ." — §1

## Caveats
- **Validation loss, not pass@1.** Every headline number here is cross-entropy. The paper is honest
  that dLLM loss is an ELBO and AR loss is exact NLL, so the 3.42-vs-3.48 comparison is not
  apples-to-apples in the direction that favours diffusion: "the slightly higher dLLM validation
  loss does not imply worse performance". The *methodological* point — that the AR arm's
  regularisation was the confound — survives that caveat; the specific 0.06 does not.
- Decoder-only AR / decoder-only dLLM on DCLM and Stack-V2, 72M–1.4B, 100M–400M unique tokens.
  SCMD is 47M on **31.6M** unique tokens — below the grid on both axes, though 72M/100M is the
  closest point in any of these papers.
- Stack-V2 is source code, which is the nearest thing to Lean in the grid, but the downstream
  evaluations reported (BoolQ, SciQ) are not code tasks and not functional correctness.
- MIR costs **two forward passes per batch**. As a change to SCMD's *AR baseline* that doubles the
  baseline's training cost, which reopens the question of what "matched" means (see
  `peng2025dlmefficiency`).
- The paper does not evaluate at 100× repetition. Its epoch counts are tuned per cell and not
  reported in the body.
