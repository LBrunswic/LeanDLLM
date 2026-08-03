# batley2026leviathan — Leviathan: Decoupling Input and Output Representations in Language Models

Reza T. Batley, Sourav Saha (Virginia Polytechnic Institute and State University)
Preprint · arXiv:2601.22040 · fetched 2026-08-03 · `pdf/2601.22040.pdf`

## Substantiates
- **whitepaper §5.3 — "output vocab head **tied** to the token embedding".** The only controlled,
  scale-resolved measurement found of what tying costs, with a **fully untied** arm as a baseline,
  at 200M / 400M / 1.2B. Its answer for SCMD's scale is: **keep the tie.**

## Verified quotes

> "The natural alternative to tied embeddings is to learn separate input and output matrices, fully
> untying the model at the cost of an additional V × D parameters. At 400M scale, this yields a
> model of 611M parameters. Despite this 50% parameter increase, a fully untied model U NTIED
> underperforms the tied baseline throughout training; it reaches a final validation loss of 2.801
> nats compared to 2.784 for T IED" — §5.2

> "This suggests that learning two independent dense embedding matrices over a 200k vocabulary
> presents an optimization difficulty that is not resolved within a Chinchilla-optimal token budget
> [22]. These additional parameters are not efficiently utilized within the studied compute regime."
> — §5.2

**Naive untying is a net loss even when given 50% more parameters.** This corroborates
`narang2021modifications`'s `Untied embeddings` row (273M, 2.195 vs the 223M tied baseline's 2.182)
on a different architecture, objective, decade and vocabulary. Two independent controlled
measurements now say the same thing: **untying is not a free upgrade, and SCMD should not spend
parameters on it.**

The gap closes but never crosses over: "from −0.178 nats at 0.26B tokens to −0.017 nats at 8.4B
tokens" (§5.2). **The optimisation difficulty is front-loaded**, which matters for SCMD: at 31.6M
unique tokens the run lives permanently in the early regime where untying is worst.

> "At 200M, Leviathan achieves a final validation loss of 3.052 nats compared to 3.073 for T IED, a
> reduction of 0.7% in loss and 2.1% in perplexity over 4.2B tokens. At 400M, the gap widens to
> 2.2% in loss (5.6% in perplexity) over 8.4B tokens, with Leviathan reaching 2.724 nats against
> 2.784 nats. At 1.2B, the gap widens to 3.5% in loss (9.2% in perplexity)" — §5.1

**This is the scale-threshold answer the brief asks for.** The benefit of decoupling input and
output representations at all is **0.7% at 200M, 2.2% at 400M, 3.5% at 1.2B** — monotone increasing
and *below one percent at the smallest scale measured, which is still 1.4× SCMD's main tier*.
**Extrapolating downward, at 47M–145M the effect is at or under the noise floor.** SCMD's tied head
is not leaving anything measurable on the table.

> "At 200M, Leviathan initially underperforms the baseline before crossing over at approximately 3B
> [tokens] (Figure 2d). This early optimization disadvantage diminishes with scale, and is absent at
> 1.2B (Figure 2f)." — §5.1

The crossover at 200M is at ~3B tokens — **~95× SCMD's entire unique corpus**, and ~1.4 epochs of
SCMD's total 3.16B-token training budget (31.6M × 100). Even the *clever* form of untying would
spend most of an SCMD run behind the tied baseline.

Their method (a B-spline-based "LEV layer" generating input embeddings from a compact continuous
parameterisation, freeing budget for a fully untied output head at <0.2% parameter overhead at
1.2B) is not recommended for SCMD; the value of the paper here is entirely its **controls**.

## Caveats
- **Decoder-only causal LM on The Pile, o200k_base with V = 200k, 4.2B–24.1B tokens, single-epoch.**
  SCMD's vocab is **16,384 / 32,768** — 6–12× smaller. Tying matters most when embeddings are a
  large fraction of the model, and the paper's own vocabulary ablation (GPT-2 V=50,257 and
  cl100k V=100,277 at 400M) concludes "V is not a significant moderator of the effect" — but it
  never goes below 50k, so SCMD's 16k is outside the tested range in the direction that should
  *further* favour tying.
- **AdamW with β₂ = 0.999 and no weight decay**, deliberately, "to avoid confounding regularization
  effects across embedding parameterizations". SCMD uses β₂ = 0.95 and wd = 0.1 — and the
  tying/weight-decay interaction the brief asks about is therefore **explicitly not measured here**,
  by design. That interaction remains an open question.
- **Context length 512, effective batch 512 sequences.** Not SCMD's geometry.
- **Preprint from a non-LM group (aerospace/ocean engineering department), v2, not peer-reviewed and
  not independently replicated.** The UNTIED-vs-TIED control is a simple, credible measurement; the
  headline method is not something to adopt.
- No arm for a **two-source** output head. The R9 question — a tied vocab head sharing a softmax
  with a bilinear pointer scorer — is untouched.
