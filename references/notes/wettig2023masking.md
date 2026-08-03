# wettig2023masking — Should You Mask 15% in Masked Language Modeling?

Alexander Wettig, Tianyu Gao, Zexuan Zhong, Danqi Chen (Princeton University)
EACL 2023 · arXiv:2202.08005 · fetched 2026-08-03 · `pdf/2202.08005.pdf`

## Substantiates
- **whitepaper §8.1, `effective batch 64 examples`** — the *supervised-tokens-per-step* question.
  SCMD's loss is computed only on masked positions, so the gradient signal per optimizer step is
  `64 × Ly × E[t]`, and this paper is the one that decomposes "how much do you mask" into the two
  quantities that actually move: the **prediction rate** (signal per step) and the **corruption
  rate** (task difficulty).
- **whitepaper §6, time sampling `t ~ U(0.001, 0.999)`** — supplies the empirical shape of the
  prediction-rate/corruption-rate tradeoff that SCMD's uniform `t` averages over. (The noise-schedule
  question proper is lane C's; this note stays on the batch-size/optimisation side.)

## Verified quotes

> "Masked language models (MLMs) conventionally mask 15% of tokens due to the belief that more
> masking would leave insufficient context to learn good representations; this masking rate has been
> widely used, regardless of model sizes or masking strategies. In this work, we revisit this
> important choice of MLM pre-training. We first establish that 15% is not universally optimal, and
> larger models should adopt a higher masking rate. Specifically, we find that masking 40%
> outperforms 15% for BERT-large size models on GLUE and SQuAD." — Abstract

> "if we mask as much as 80% of input tokens and pre-trained models have a perplexity of more than
> 1000, the learned representations can still preserve more than 95% of fine-tuning performance on
> downstream tasks, compared to the default 15% masking (Table 1)" — §1

Table 1's numbers: validation PPL **17.7 / 69.4 / 1141.4** at masking rates 15% / 40% / 80%, with
MNLI **84.2 / 84.5 (+0.3) / 80.8 (−3.4)**, QNLI **90.9 / 91.6 (+0.7) / 87.9 (−3.0)**, SQuAD
**88.0 / 89.8 (+1.8) / 86.2 (−1.8)**. **A 65× worse perplexity costs 3.4 MNLI points.** For SCMD
this is the sharpest available evidence that *the diffusion NELBO and the downstream metric are only
loosely coupled* — which is R4's whole risk surface.

> "we propose to dissect the masking rate into two factors (§6): the corruption rate—how much of the
> context is corrupted (masked)—and the prediction rate—how much of the tokens the model predicts
> on. In MLMs, both are set to the masking rate. However, these two factors have opposing effects:
> higher prediction rates generate more training signals and benefit the optimization, while higher
> corruption rates make the prediction task more challenging by providing less context." — §1

**This is exactly the decomposition SCMD needs to reason about its batch size.** Under
`t ~ U(0.001, 0.999)` the two rates are locked together *and* vary per step, so the number of
supervised positions per step is a random variable with mean `≈ 0.5 · Ly · B ≈ 12,288` and a range
from ~25 to ~24,500. That variance is on top of the ordinary gradient noise, and it is what makes
`mccandlish2018noisescale`'s `B_simple` measurement necessary rather than optional for SCMD.

> "we can verify that models benefit from higher prediction rates and suffer from more corruption." —
> §1

The actionable asymmetry: if SCMD wants more signal per step without making the task harder, the
lever is *prediction rate at fixed corruption* — i.e. supervise (and weight) more positions per
sampled `t`, not raise `t`.

> "Using this framework, we also discuss BERT's practice of predicting on original or random tokens
> (the 80-10-10 rule), and we find that models usually perform worse under this corruption strategy
> (§7)." — §1

> "uniform masking requires a higher masking rate compared to sophisticated masking strategies such
> as span or PMI masking." — Abstract

SCMD mixes tactic-granular masking with token masking at `p_tac = 0.5`. This says the *span-like*
half wants a lower rate than the token half — i.e. SCMD's single `t` is serving two masking
strategies with different optima.

> "A direct takeaway from our findings is that larger models may adopt higher masking rates for
> better sample efficiency. Figure 1 shows that a large model with 40% masking can achieve comparable
> results to a 15% baseline on several tasks with half the training time." — §9

**Half the training time** from a masking-rate change alone, at BERT-large scale. If any fraction of
this transfers, it is the cheapest wall-clock lever in SCMD's whole recipe — and unlike the LR it
does not risk a divergence.

> "The training efficiency can potentially benefit from encoding masked and unmasked tokens
> separately, where masked tokens use a much lighter-weight module. If a high masking rate is taken,
> this can significantly reduce the training cost due to the shorter input to the encoder." — §9

## Caveats
- **BERT-base / BERT-large encoder-only MLMs at a fixed masking rate**, evaluated by GLUE/SQuAD
  fine-tuning, using the Izsak et al. (2021) efficient recipe on English text, **single pass**. SCMD
  is a masked *diffusion* model: its rate is sampled per example from `U(0.001, 0.999)` rather than
  fixed, and its loss carries a `1/t` weight that BERT has no analogue of. The "40% is better than
  15%" number therefore does **not** transfer as a value — SCMD's expected rate is already 50%.
- What *does* transfer is the decomposition and the perplexity↔downstream decoupling. Both are
  qualitative.
- The "larger models want higher rates" scaling is measured over BERT-base → BERT-large
  (110M → 340M). SCMD's 47M is below that range, so the direction of the effect at 47M is an
  extrapolation downward.
- Nothing here is about repeated data, single-GPU budgets, encoder–decoder cross-attention, or a
  pointer head.
- Lane overlap: masking *granularity and schedule* proper belong to lane C (diffusion-LM HPs). This
  note is scoped to the batch-size / signal-per-step consequence.
