# choi2019comparisons — On Empirical Comparisons of Optimizers for Deep Learning

Dami Choi, Christopher J. Shallue, Zachary Nado, Jaehoon Lee, Chris J. Maddison, George E. Dahl
arXiv preprint (v3, 2020-06-16; Google Brain · Vector Institute · DeepMind) · arXiv:1910.05446 ·
fetched 2026-08-03 · `pdf/1910.05446.pdf`

## Substantiates
- **R4 — the matched-baseline methodology, which is the gate's weakest joint.** SCMD's kill-gate
  compares a masked-diffusion arm against "a matched autoregressive baseline". This paper's central
  finding is that comparisons of this shape are dominated by the **hyperparameter tuning protocol**,
  not by the thing being compared, and it shows the ranking flipping when only the search space
  changes.
- **whitepaper §8.1 — `eps 1e-8`.** It is the only source in the library that argues about Adam's
  `ε` at all, and it argues that the default is a choice requiring defence rather than a neutral
  value. SCMD carries `1e-8` unexamined.
- **§8.1 optimizer choice** — the inclusion hierarchy is why "AdamW never loses to SGD when both
  are tuned" is a structural claim, not an empirical one, and why `liu2025muon`'s and
  `wen2025optimizers`' comparisons must be read with the tuning protocol in hand.

## Verified quotes

> "Our findings suggest that the hyperparameter search space may be the single most important factor
> explaining the rankings obtained by recent empirical comparisons in the literature. In fact, we
> show that these results can be contradicted when hyperparameter search spaces are changed."
> — Abstract

> "As tuning effort grows without bound, more general optimizers should never underperform the ones
> they can approximate (i.e., Adam should never perform worse than momentum), but recent attempts to
> compare optimizers either assume these inclusion relationships are not practically relevant or
> restrict the hyperparameters in ways that break the inclusions." — Abstract

> "By comparing to previous experimental evaluations, we show how easy it is to change optimizer
> rankings on a given workload (model and dataset pair) by changing the hyperparameter tuning
> protocol, with optimizer rankings stabilizing according to inclusion relationships as we spend more
> and more effort tuning." — §1

> "Our findings raise serious questions about the practical relevance of conclusions drawn from these
> sorts of empirical comparisons." — §1

> "all empirical comparisons of neural network optimizers depend heavily on the hyperparameter tuning
> protocol, perhaps far more than we are used to with comparisons between model architectures." — §5

> "Just because two hyperparameters have a similar role in two different update rules doesn’t mean
> they should take similar values— optimization hyperparameters tend to be coupled and the optimal
> value for one may depend on how the others are set." — §5

> "Our results also confirm that the optimal value of Adam’s [ε] is problem-dependent, so the onus is
> on empirical studies that fix [ε = 10^−8] to defend that choice." — §5

> "Both Zaheer et al. (2018) and De et al. (2018) found that non-default values of [ε] outperformed
> the default." — §2

> "we should be skeptical of empirical comparisons of [optimizers] in papers, especially if an
> optimizer underperforms any of its specializations. When we do inevitably compare optimizers, we
> should report search spaces and highlight decisions about what hyperparameters were tuned when
> interpreting results." — §5

The word *optimizers* is split across a page break by `pdftotext` (`opti-` / running header /
`mizers`), which is why it is bracketed above rather than transcribed inline.

> "the first major caveat is that we did not measure the effects of varying the batch size" — §5

## Why this is an R4 paper, not just an optimizer paper

The result is about *comparisons under a shared tuning protocol*, and R4 is exactly one of those.
Read against SCMD's plan, three things follow and none of them is about optimizers:

- **A matched AR baseline that inherits the diffusion arm's hyperparameters is not matched.** SCMD's
  `peak LR`, `wd`, `warmup`, `β2` and `EMA` were chosen for a masked-diffusion objective whose
  supervised-token count per step is roughly half the AR arm's, and whose loss is `1/t`-weighted.
  The paper's demonstration — same workload, same optimizers, ranking flips when the search space
  moves — is the direct warning. `xue2025anyorder` and `xu2026dataconstrained` (both held) make the
  same objection about the AR arm's *regularisation* specifically, and this is the general form.
- **The honest cost of complying is one tuning axis per arm, not a full grid.** SCMD cannot run
  "tens to hundreds of trials" per arm at 21.5 h each. What it can do is sweep the **peak learning
  rate** independently for each arm — the one hyperparameter every source in this tier agrees
  dominates — and report that both arms were tuned on the same axis with the same budget. Anything
  less makes the gate a statement about SCMD's hyperparameter transfer, not about diffusion vs AR.
- **`ε = 1e-8` is a defended-or-not choice.** The paper's own survey found published work using `ε`
  up to eight orders of magnitude from the default, with non-default values winning where anyone
  looked. SCMD's spec sets it and never revisits it; that is fine, and the paper's requirement is
  simply to say so rather than to treat it as neutral. Where it plausibly bites for SCMD is the
  interaction with `β2`: a short second-moment memory (`β2 = 0.95` at 24,576 tokens/step, see
  `marek2025smallbatch`) makes `√v̂` noisier, and `ε`'s role is to bound the resulting step.

## Caveats
- **Image classification and language modelling at 2019 scale**: ResNet-50/ImageNet, VGG and
  ResNet-32 on CIFAR-10, a Transformer and LSTM on LM1B. No model at SCMD's scale trained from
  scratch on a repeated corpus, and no diffusion objective.
- **Batch size is explicitly not varied, and the authors flag it as their first caveat**, citing
  work showing the optimizer gaps *widen* with batch size. `marek2025smallbatch` closes that gap
  from the other end and finds the gaps close as batch shrinks — which is favourable for SCMD at
  batch 64, and is a later result, not this paper's.
- **The inclusion-hierarchy result is an argument for *not* switching optimizers**, not for
  switching. AdamW is a general case; the paper predicts it will not lose to its specialisations
  once tuned. It says nothing about Muon or Adafactor, which are not in its hierarchy.
- **"Tens to hundreds of trials, uniform quasi-random over hypercube search spaces"** is the
  protocol every conclusion is conditioned on. SCMD's budget is single-digit trials. The paper's
  own framing — rankings *stabilise* as tuning effort grows — implies that at SCMD's budget the
  rankings are in the unstable regime, which is the reason to report the protocol rather than to
  pretend the budget was adequate.
