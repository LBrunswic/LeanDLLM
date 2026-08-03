# ghazvininejad2019maskpredict — Mask-Predict: Parallel Decoding of Conditional Masked Language Models

Marjan Ghazvininejad, Omer Levy, Yinhan Liu, Luke Zettlemoyer
EMNLP-IJCNLP 2019 · arXiv:1904.09324 · fetched 2026-08-03 · `pdf/1904.09324.pdf`

## Substantiates
- **whitepaper §5.1/§8.1 and R10 — the closest published system to SCMD's decoder, five years early.**
  A CMLM is a **bidirectional encoder–decoder** whose **encoder memory is never corrupted**, trained by
  masking a uniformly random subset of *target* tokens and decoded by **confidence-ordered iterative
  unmasking over a fixed number of rounds**. That is SCMD's §6 objective and §8.1 sampler minus the
  continuous-time weighting. It is the only source in the library that measures all three of
  (d) uncorrupted-conditioning, (e) confidence ordering, and R10 length/pad **in the same system**.
- **§5.4/§8.1 — the step-count question**, measured: BLEU vs. T for T = 1…10 with the failure mode
  named and counted (repetition rate), not inferred.
- **R4/§8.1 — the distillation dependency.** The one result SCMD's plan has no answer to.

**Why it is the right source for SCMD's regime.** Its ablations run at transformer-*base* geometry —
6 layers per stack, 8 heads, `d_model = 512`, FFN 2048 — which brackets `pilot-40M` (4 enc + 6 dec,
`d = 512`) almost exactly, on a conditional task with a hard external correctness check. Every other
confidence-decoding result in the library is a ≥1B decoder-only LM.

## Verified quotes

> "We deviate from the standard decoder by removing the self-attention mask that prevents left-to-right
> decoders from attending on future tokens. In other words, our decoder is bi-directional, in the sense
> that it can use both left and right contexts to predict each token." — §2.1

> "During training, we randomly select Ymask among the target tokens. We first sample the number of
> masked tokens from a uniform distribution between one and the sequence's length, and then randomly
> choose that number of tokens." — §2.2

> "While the architecture can technically make predictions over all target-language tokens (including
> Yobs), we only compute the loss for the tokens in Ymask." — §2.2

**The training distribution is `U(1, N)` over the masked *count*, not a per-token Bernoulli**, and the
loss is over masked positions only. SCMD's `t ~ U(0.001, 0.999)` with per-token masking is the
continuous-time version of exactly this; the difference is that MDLM's `1/t` weight makes the two
non-equivalent in gradient magnitude, and Mask-Predict has **no `t` weighting at all** — every
masking rate contributes with weight 1. It is therefore the null hypothesis against which `1/t` has
to earn its keep, and nobody has run that comparison.

> "For the first iteration (t = 0), we mask all the tokens. For later iterations, we mask the n tokens
> with the lowest probability scores" — §3.1

> "The number of masked tokens n is a function of the iteration t; specifically, we use linear decay"
> — §3.1

**The masking schedule at inference is linear in the iteration index and independent of the model's
confidence *values*** — only the ranking is used. SCMD's confidence-ordered unmasking over 32/64
steps is the same rule at a finer step granularity.

### Table 3 — why more than one round is needed (BLEU / % repeating tokens)

| T | WMT'14 EN-DE BLEU | Reps | WMT'16 EN-RO BLEU | Reps |
|---|---|---|---|---|
| 1 | 18.05 | 16.72% | 27.32 | 9.34% |
| 2 | 22.91 | 5.40% | 31.08 | 2.82% |
| 3 | 24.99 | 2.03% | 32.19 | 1.26% |
| 4 | 25.94 | 1.07% | 32.53 | 0.87% |
| 5 | 26.30 | 0.72% | 32.62 | 0.61% |

> "This problem, known as the multi-modality problem (Gu et al., 2018), often manifest as token
> repetitions in the output when the model has multiple hypotheses that predict the same word w with
> high confidence, but at different positions." — §5.1

> "Table 3 shows that, indeed, the proportion of repetitive tokens drops drastically during the first
> 2-3 iterations." — §5.1

**This is the row SCMD should look at: T = 1 → 5 buys +8.25 BLEU and cuts repetition 16.72% → 0.72%,
and 84% of the BLEU is bought by T = 3.** The failure at low T is *conditional independence across
positions*, and it has an SCMD-specific shape: two tactics that each independently look right but
that do not compose (`intro h` emitted at two positions, a `simp only [...]` whose lemma list
duplicates one already discharged). SCMD's 32 eval steps sit far into the saturated part of this
curve, so the risk is **not** too few steps — it is that the multi-modality metric SCMD would need
(a repetition/duplicate-tactic rate) is not in `gates.toml` at all, and Mask-Predict shows it is the
diagnostic that moves first and fastest.

### Table 5 — length candidates (T = 10)

| ` | EN-DE BLEU | LP | EN-RO BLEU | LP |
|---|---|---|---|---|
| 1 | 26.56 | 16.1% | 32.75 | 13.8% |
| 3 | **27.09** | 43.1% | **33.11** | 39.6% |
| 5 | 27.03 | 62.2% | 33.08 | 57.5% |
| 9 | 26.42 | 83.8% | 32.09 | 78.3% |
| Gold | 27.27 | — | 33.20 | — |

> "for CMLMs to predict the entire sequence in parallel, they must know its length in advance" — §2.3

> "Table 5 shows that having multiple candidates can increase performance almost as much as
> conditioning on the gold length. Surprisingly, adding too many candidates can even degrade
> performance." — §5.3

**Non-monotone in the number of length hypotheses, and the explanation is a scoring pathology, not a
modelling one:**

> "We suspect that because CMLMs are implicitly conditioned on the target length, producing a
> translation that is too short (i.e. high precision, low recall) will have a high average log
> probability." — §5.3

SCMD does not predict length — it pads to `Ly = 384` — so it inherits the *other* half
of this: an over-allocated canvas whose surplus positions are all `<pad>`, and a ranking rule that
must not let those positions win the confidence race. See `kim2025rainbowpadding` for the measured
version of that failure.

### Table 6 — distillation is not optional (base CMLM, BLEU)

| T | EN-DE raw | EN-DE distilled | EN-RO raw | EN-RO distilled |
|---|---|---|---|---|
| 1 | 10.64 | 18.05 | 21.22 | 27.32 |
| 4 | 22.25 | 25.94 | 31.40 | 32.53 |
| 10 | 24.61 | 27.03 | 32.86 | 33.08 |

**Trained on raw data the same model loses 2.4 BLEU at T = 10 and 7.4 BLEU at T = 1.** SCMD trains on
raw mathlib — `corpus_v2`'s gold proofs are human-written, i.e. exactly the multi-modal target
distribution distillation exists to collapse. Every parallel-decoding MT result in the library
(this, `zheng2024rdm`'s CMLM baselines) that beats an AR model does so *with* sequence-level
distillation or explicitly says it does not use it. **R4's matched comparison should record which
side of that line it is on**, because "MDM beats AR on raw targets" is a strictly harder claim than
the one this literature established.

## Caveats
- **Machine translation, 2019, BLEU.** Nothing here is a likelihood or a verified-correctness metric;
  BLEU rewards partial credit and pass@1 does not, so the T = 4 "within 1 BLEU of autoregressive"
  headline may not survive a pass/fail objective. `feng2025theoreticalmdm` is the reason to expect
  sequence-level metrics to be harsher than token-level ones.
- **No time/noise-level input and no loss weighting.** A CMLM is a `t`-conditional model only through
  the mask count it observes; `zheng2024timeagnostic` (held) argues MDMs are effectively the same.
  This makes Mask-Predict a good *architecture* analogue and a poor *objective* analogue.
- **Distillation confound.** The headline table is the distilled model; the raw numbers are Table 6.
- 300k steps on 16 V100s over 4.5M/610k/20M sentence pairs — single-pass data, not 100 epochs of
  31.6M tokens. Its length/multi-modality findings are architectural and should transfer; its
  optimisation figures should not.
