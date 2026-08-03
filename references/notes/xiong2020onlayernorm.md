# xiong2020onlayernorm — On Layer Normalization in the Transformer Architecture

Ruibin Xiong, Yunchang Yang, Di He, Kai Zheng, Shuxin Zheng, Chen Xing, Huishuai Zhang, Yanyan
Lan, Liwei Wang, Tie-Yan Liu
ICML 2020 · arXiv:2002.04745 · fetched 2026-08-03 · `pdf/2002.04745.pdf`

## Substantiates
- **whitepaper §5.2 — "pre-norm".** The paper every later recipe cites for *why* pre-norm rather
  than *that* pre-norm: a mean-field derivation of the initialisation-time gradient scale at the
  output layer for both placements, plus experiments on **IWSLT14 De-En, WMT14 En-De and BERT-base
  pre-training** — one encoder-decoder pair and one bidirectional masked LM, i.e. both halves of
  SCMD's architecture.
- **§8.1 warmup (agent D's line, priced here).** Its operational claim is that pre-norm makes the
  warmup stage *removable*. SCMD's spec carries 2,000 warmup steps **and** pre-norm; this note
  records that the combination is belt-and-braces, not a requirement.

## Verified quotes

> "we prove with mean field theory that at initialization, for the original-designed Post-LN
> Transformer, which places the layer normalization between the residual blocks, the expected
> gradients of the parameters near the output layer are large. Therefore, using a large learning
> rate on those gradients makes the training unstable." — Abstract

> "our theory also shows that if the layer normalization is put inside the residual blocks
> (recently proposed as Pre-LN Transformer), the gradients are well-behaved at initialization. This
> motivates us to remove the warm-up stage for the training of Pre-LN Transformers." — Abstract

> "We show in our experiments that Pre-LN Transformers without the warm-up stage can reach
> comparable results with baselines while requiring significantly less training time and
> hyper-parameter tuning on a wide range of applications." — Abstract

> "From Theorem 1, we can see that for the Post-LN Transformer, the scale of the gradients to the
> last FFN layer is of order O(d ln d) which is independent of L. For the Pre-LN Transformer, the
> scale of the gradients is much smaller." — §3.2

> "We use base model configuration in our experiments. Similar to the translation task, we train
> the Pre-LN BERT without the warm-up stage and compare it with the Post-LN BERT." — §4

## The one line worth carrying to P4

**Theorem 1 gives the last-layer gradient norm as `O(d √(ln d))` for Post-LN — independent of depth
— and `O(d √(ln d / L))` for Pre-LN.** The `1/√L` is the entire content of the pre-norm
recommendation: it is why pre-norm gets more valuable as the stack deepens, and therefore why any
P4 decision to follow `tay2022scale`/`turc2019wellread` into a deeper stack is *cheaper* under
SCMD's existing pre-norm spec than it would be under post-norm. The two decisions are coupled and
the coupling runs in SCMD's favour.

**It also means SCMD's 2,000 warmup steps are not load-bearing for stability at 10–14 layers.**
Three sources agree — this one derives it, `nguyen2019transformers` shows post-norm failing without
warmup at 5 layers while pre-norm does not, and `geiping2023cramming` reports the same
("*the key effect of pre-normalization is to stabilize training and enable larger learning rates
and reduced warmup*"). Whether to *keep* the warmup is agent D's call; what this note establishes
is that it is a training-speed knob, not a crash guard.

## Caveats
- **Theorem 1 is a statement at initialisation only**, under mean-field assumptions on a specific
  parameterisation. It says nothing about the loss landscape after step 1, and the paper is careful
  about that.
- **The experiments are Transformer-base (~65M) MT and BERT-base (~110M), single-pass, causal or
  MLM.** No arm at 47M, none on repeated data, none on a diffusion objective.
- **`kim2025perilin` (held) partly overturns the practical conclusion at 400M–3.2B**, arguing that
  pre-LN's own failure mode (unbounded residual-stream growth) shows up at scale and motivating a
  third placement. The two are not in conflict about SCMD's size band, but P4 should read them
  together rather than taking "pre-norm, settled" from this paper alone.
- **`nguyen2019transformers` measures pre-norm losing 0.75 BLEU to post-norm at high resource**,
  which this paper's framing does not lead a reader to expect. The stability argument and the
  quality argument point different ways when data is abundant; SCMD's data is not abundant.
