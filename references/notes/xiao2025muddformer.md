# xiao2025muddformer — MUDDFormer: Breaking Residual Bottlenecks in Transformers via Multiway Dynamic Dense Connections

Da Xiao, Qingye Meng, Shengping Li, Xingyuan Yuan
ICML 2025 (42nd) · arXiv:2502.12170 · fetched 2026-08-07 · `pdf/2502.12170.pdf`

## Substantiates

- **whitepaper §5.2 — the best cost-to-benefit ratio measured in this family, and the arm closest
  to SCMD's scale.** MUDD generates dense cross-layer connection weights **dynamically per sequence
  position**, and — the part that distinguishes it from DenseFormer and from HC — **separately for
  each of a block's decoupled input streams: query, key, value and residual.**
- **§5.1/§5.2 cross-attention** — the *multiway* idea is the one in this lane that has an obvious
  encoder-decoder reading: a decoder block has more than one input, and MUDD is the only entry that
  treats "which previous layers should this input read" as a per-input question.
- **C2 / §2.3** — a compute-equivalence claim, which is the currency C2 is argued in.

## Verified quotes

> "achieving the performance of Transformers trained with" [~1.8×–2.4×] "compute." — Abstract

> "MUDDPythia-2.8B matches Pythia-6.9B in pretraining ppl and downstream tasks and even rivals
> Pythia-12B in five-shot settings, while adding only 0.23% parameters and 0.4% computation."
> — Abstract

**0.23% parameters and 0.4% computation for 1.8×–2.4× compute-equivalence is the number that makes
this lane worth reading at all.** Set it against `xie2025mhc`'s measured 6.7% wall-clock at `n = 4`
*after* a dedicated kernel programme, and against `zhu2025hyperconnections`'s ~0.03-nat gain: MUDD
claims a larger effect for roughly an order of magnitude less overhead, on dense models, at a scale
where the numbers can be checked against a public model family.

## Scale — and this is the entry that reaches closest to SCMD

**Validated at:** dense decoder-only models "from 405M model on 7B tokens to 2.8B models", against
the Pythia family, plus a **1.8B-A405M MoE** arm. Both the parameter axis and the token axis are
swept, and the baselines are public.

**405M on 7B tokens is still 8.6× SCMD's `main-150M` and 330× its token count**, and it is
single-pass autoregressive decoder-only. But it is the lowest rung any paper in this lane reaches,
and the compute-equivalence framing is the one that survives extrapolation least badly, because it
is a ratio rather than an absolute loss.

## What SCMD would have to decide that no arm here answers

MUDD's mechanism is defined for a decoder block's `(Q, K, V, residual)` streams. **SCMD's decoder
block has a fourth consumer — cross-attention — and its `K`/`V` come from the encoder, not from
previous decoder layers.** So "multiway" does not map onto SCMD's geometry without a decision that
this paper does not make: whether cross-attention `K`/`V` should be a depth-weighted aggregate over
*encoder* layers (which is what `xiao2019sharedattention` and `yang2020sublayer` in Tier G.1 are
about), over decoder layers, or neither. That is a §5.1 specification question, and it is exactly
the shape of the one `[S8b]` §7.1 already had to settle for the distractor mixture: a mechanism
specified for one geometry does not silently port to another.

## Where it sits

`xie2025mhc` §2.2 groups this with HC and RMT as macro-design that "compromise[s] the inherent
identity mapping property" — the criticism mHC's Birkhoff constraint is built to answer. MUDD is
not doubly stochastic and makes no identity-conservation claim, so mHC's stability argument applies
to it as much as to HC; whether that matters at SCMD's 10–14 layers, where there is very little
depth for a signal to be lost across, is unmeasured in either direction.
