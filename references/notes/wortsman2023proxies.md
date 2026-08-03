# wortsman2023proxies — Small-scale proxies for large-scale Transformer training instabilities

Mitchell Wortsman, Peter J. Liu, Lechao Xiao, Katie Everett, Alex Alemi, Ben Adlam,
John D. Co-Reyes, Izzeddin Gur, Abhishek Kumar, Roman Novak, Jeffrey Pennington,
Jascha Sohl-dickstein, Kelvin Xu, Jaehoon Lee, Justin Gilmer, Simon Kornblith (Google DeepMind)
ICLR 2024 · arXiv:2309.14322 · fetched 2026-08-03 · `pdf/2309.14322.pdf`

## Substantiates
- **whitepaper §8.1, `grad clip 1.0`, `wd 0.1`, `warmup 2,000`, peak LR** — the whole paper is an
  LR-sweep-based study of what makes a transformer unstable, **run at 2.4M–300M parameters**, i.e.
  SCMD's exact scale band rather than an extrapolation down from 7B.
- **R8 (length-driven diffusion instability)** — supplies two *measurable precursors* (max attention
  logit, `log Z`) that are strictly better early-warning signals than the pre-clip grad norm SCMD
  currently relies on.
- **R9 (pointer/vocab logit competition)** — `z-loss` is the one calibration mechanism here that
  operates on a softmax's normaliser, which is precisely the object a heterogeneous
  `[vocab ; pointer]` softmax has to keep well-scaled.

## Verified quotes

> "we show that these instabilities also appear in small models when training at high learning rates,
> and that mitigations previously employed at large scales are equally effective in this regime." —
> Abstract

> "we study methods such as warm-up, weight decay, and the µParam (Yang et al., 2022), and combine
> techniques to train small models that achieve similar losses across orders of magnitude of learning
> rate variation." — Abstract

(An earlier edition of this note opened with a *paraphrase* set as a quote — "a variety of optimizer
and model interventions are sufficient to enable stable training at high learning rates. However,
some of these interventions may be less effective at scale." No such sentence is in the paper, and
its second half points the wrong way: the paper's abstract claim is that large-scale mitigations are
**equally effective** at small scale. The nearest real statement is much narrower — §3.2.4 on one
µParam sub-change: "While this intervention reduces loss slightly at the smallest scale we test, the
reverse is true for the largest scale we test." It has been removed.)

> "Let y denote the model's output logits, which are used to compute class P robabilities pi via a
> softmax" — §3.1.2

(`pdftotext` breaks the equation out of the sentence: "class probabilities `p_i = e^{y_i}/Z` where
`Z = Σ_j e^{y_j}`".)

> "This instability occurs when the logits diverge and become very negative, as illustrated in Figure
> 4 for a 2.4M parameter model at learning rate 0.1. In contrast to the attention logit growth
> instability, this divergence occurs towards the end of training. The mitigation proposed by
> Chowdhery et al. [6] is to encourage log Z to remain close to zero. They add an auxiliary loss log2
> Z, referred to as z-loss, with coefficient 1e-4." — §3.1.2

**The auxiliary loss is `log²Z` with coefficient `1e-4`.** Reproduced at **2.4M parameters** — so
this is not a frontier-scale-only phenomenon, and SCMD is 20× that. It appears *late* in training,
which for a 100-epoch run means it can invalidate a run that looked healthy for a day.

> "we find that instability related to output logit divergence occurs in models with no weight decay
> regardless of scale, and z-loss resolves this instability. Weight decay also mitigates this
> instability for the larger models we test." — §3.1.2

**A concrete reason `wd = 0` is not a safe response** to `xue2023repeat`'s repeated-data
weight-decay NaN: weight decay is doing stability work, not only regularisation work. Use z-loss to
decouple the two.

> "As illustrated by Figure 5, a longer warm-up period reduces LR sensitivity. This is most clear for
> the larger models, which are not stable at LR 3e-1 without long warm-up. The number of total steps
> is fixed to 1e5 in this experiment, and all models use qk-layernorm." — §3.2.1

> "The default warmup is 5e3 steps, and the" — §2.1

Default warmup **5,000 steps at 2.4M–300M params** — 2.5× SCMD's 2,000, at models spanning SCMD's
range. This is the counterweight to `kosson2024warmup`: warmup buys *LR headroom*, and the more
headroom you want, the longer it must be.

> "For parameters θ, let ∆ = v/ ( u + ϵ) denote the AdamW update without learning rate or weight
> decay. For weight decay coefficient λ, max learning rate η, and schedule st ∈ [0, 1], Loshchilov
> and Hutter [33] recommend the update θ ← θ −st (η∆−λθ), which we refer to as independent decay. On
> the other hand, the default implementation in PyTorch or Optax applies the update θ ← θ − st η(∆ −
> λθ), i.e., η now scales both terms." — §3.2.2

> "Parameterizing weight decay independently of learning rate reduces LR sensitivity, as illustrated
> in Figure 6. While this was recommended by Loshchilov and Hutter [33], it is not common practice
> in the [Figure 6's plot data and caption fall here in the PDF's text layer] default AdamW
> implementations of PyTorch [36] or Optax [2]." — §3.2.2

**This is a live gotcha for SCMD, which uses `torch.optim.AdamW` fused.** PyTorch couples decay to
the LR schedule, so SCMD's `wd 0.1` *decays with the cosine* and is effectively ~0 by the end of the
run — the opposite of what `bergsma2025d2z`'s timescale account wants (weight decay's role is
*late*). Their independent-decay setting uses **λ = 1e-4**; the coupled setting uses **λ = 0.1**.
The two numbers are not comparable and SCMD's 0.1 is the coupled-convention value.

> "we set λ=1e-4, and without independent decay we set λ=0.1. A sweep on weight decay values is
> conducted in Figure E.10." — §3.2.2

> "Our results, illustrated by Figure 7, indicate that scaling depth increases LR sensitivity at a
> faster rate than scaling width." — §3.2.3

Relevant to SCMD's pilot→main step, which scales **both** (512→768 wide, 4/6→6/8 deep): the depth
half is the part that will move the optimal LR most.

> "β2 = 0.95, ϵ = 1e-8, and gradient clipping at global" — §2.1

Their defaults match SCMD's `β2 = 0.95`, `eps 1e-8`, `clip 1.0` exactly — the one part of §8.1 this
lane found nothing against.

> "We first noticed that all points with attention logits above 1e4 diverged. Moreover, the quadratic
> fit predicted that for LR 1e-2 the next model scale would" — §3.3

> "This model diverged as predicted. Not only do we predict the divergence, but our fit closely
> extrapolates to predict the value of the max attention logit." — §3.3

**A threshold SCMD can log from day one: max attention logit ≥ 1e4 predicted divergence in every
case they saw.** This is a cheaper and earlier signal than a loss spike.

## Caveats
- Decoder-only autoregressive transformers on C4, **single pass, 1e5 steps**, in JAX. SCMD is
  encoder–decoder masked diffusion with two attention stacks and cross-attention; the attention-logit
  and `log Z` mechanisms are properties of softmaxes and should carry, but *which* softmax blows up
  first in a model with a cross-attention stack and a two-source output head is unmeasured.
- The paper deliberately provokes instability with LRs up to 3e-1, orders of magnitude above SCMD's
  6e-4. Its findings are about *LR sensitivity* — the width of the safe LR band — not about whether
  SCMD's specific LR is unsafe. The value to SCMD is the diagnostics, not a prediction of failure.
- The paper's framing is *upward* extrapolation — small models as proxies for large ones. SCMD sits
  inside the measured range (47M/145M against 2.4M–300M), which is the easy direction, but every
  figure is an LR sweep at fixed architecture and none of them is a recommendation.
- `qk-layernorm` is an architecture intervention and therefore lane A's; it is cited here only
  because it is the confound in Figures 5 and 7 (both are run *with* qk-layernorm).
- No repeated data anywhere. The output-logit divergence is described as a late-training phenomenon;
  under 100 epochs "late" is a much longer wall-clock stretch, and nothing says whether memorisation
  makes `log Z` drift more or less.
