# zamirai2021bfloat16 — Revisiting BFloat16 Training

Pedram Zamirai, Jian Zhang, Christopher R. Aberger, Christopher De Sa
arXiv preprint (v2, 2021-03-07; University of Michigan · SambaNova · Cornell) · arXiv:2010.06192 ·
fetched 2026-08-03 · `pdf/2010.06192.pdf`

## Substantiates
- **whitepaper §8.1 — `bf16 autocast with fp32 master weights`, and the split that justifies it.**
  This paper isolates *where* 16-bit hurts: nearest rounding of the **weight update** is "the sole
  convergence and model accuracy bottleneck", while nearest rounding in the forward and backward
  passes is negligible. That is exactly SCMD's configuration — bf16 compute, fp32 accumulation of
  the update — stated as a measured decomposition rather than as folklore.
- **§8.1 `cosine peak → 3e-5`, and why the *decay* is the dangerous part.** Its Theorem 1 has the
  property SCMD needs to know about: the rounding error floor gets **worse as the step size gets
  smaller**, which inverts the usual reason for decaying a learning rate.
- **§8.1's float64 EMA shadow** — the EMA is a summation of small increments into a large running
  value, i.e. the same numerical object the paper's Kahan-summation half is about.
- **P5 / §5.4 VRAM.** It prices the alternatives to fp32 masters (stochastic rounding: free but not
  a silver bullet; Kahan: 2× weight memory, closes every gap), which is the trade SCMD would face
  if 24 GB ever binds.

## Verified quotes

> "While these units conventionally use nearest rounding to cast output to 16-bit precision, we show
> that nearest rounding for model weight updates often cancels small updates, which degrades the
> convergence and model accuracy." — Abstract

> "when running stochastic gradient descent, nearest rounding while updating model weights ignores
> small updates. We show that such a phenomenon imposes a lower bound on the convergence limit of
> stochastic gradient descent on models with Lipschitz continuous gradients." — §1

> "In comparison, nearest rounding in the forward and backward pass of backpropagation has a
> negligible impact on convergence in models such as least-squares regression." — §1

> "This often emerges in the late training stage when the magnitude of gradient becomes small or
> learning rate decays small." — §3.1

> "one key property is the dependency on the step size: as the step size becomes small, this error
> lower bound becomes worse, which is the opposite of the usual effect of diminishing the step size
> in SGD." — §3.1

> "our lower bound reveals that this substantial convergence degradation can be inevitable for
> stochastic gradient descent using low precision floating point numbers no matter how the learning
> rates are tuned." — §3.1

> "we first validate that, as suggested by our theory, nearest rounding for model weight updates is
> the sole convergence and model accuracy bottleneck on several deep learning models" — §1

> "if we store model weights in 32-bit precision without rounding during weight updates, and we keep
> using 16-bits and nearest rounding for all other operations, the attained model accuracy matches
> 32-bit training." — §1

> "this Kahan summation comes with a trade off, as it requires 2× weight memory, but achieves up to
> 0.2% higher validation accuracy than stochastic rounding." — §1

> "This method tracks and compensates weight rounding errors across iterations with auxiliary 16-bit
> values, which avoids cancellation of many small weight updates." — §1

## What it settles for SCMD

- **`bf16 autocast` for the forward and backward pass is the safe half and is measured to be safe.**
  The paper's controlled arm — 16-bit everywhere, fp32 only for the weight update — *matches* 32-bit
  accuracy. SCMD's autocast configuration is that arm, so this is a direct warrant, not an analogy.
- **The fp32 master copy is doing all the work, and the danger grows monotonically through the
  run.** Theorem 1 says the halting radius scales with `ε/(αL+ε)`, so smaller `α` means a *larger*
  floor. Combined with `micikevicius2018mixed`'s mantissa arithmetic — bf16 swamps at a
  weight:update ratio of ~2^8–2^9 against FP16's 2^11 — the cosine tail is where a bf16-weights
  implementation dies, and SCMD's tail is 80% of a 284,800-step run at main tier. **The two papers
  agree from a mantissa argument and from a convergence bound, which is why this is the one
  numerics conclusion in the tier that should be treated as settled.**
- **The float64 EMA shadow is over-provisioned but cheap, and the reasoning behind it is right.**
  An EMA at `ρ = 0.999` adds increments of relative size `1e-3` to a running value; fp32's 24-bit
  mantissa (`6e-8` relative) has ~4 decimal digits of headroom, so fp32 would not swamp. float64
  removes even the accumulated round-off over 284,800 updates, at 2× shadow memory (145M × 8 B =
  1.16 GB at main tier). Given a 24 GB card that is a real line item; given that fp32 already
  clears the swamping threshold by 4 orders of magnitude, **it is a cost SCMD is choosing, not one
  the numerics force.** If VRAM binds at P4, this is the first thing to reconsider — and Kahan
  summation in fp32 is the strictly cheaper way to buy the same guarantee.
- **`stochastic rounding` is the option SCMD does not have and should not chase.** It is free in
  memory and matched 32-bit on five of seven applications — "not a silver bullet", in the authors'
  own words — and PyTorch has no fused stochastic-rounding AdamW. `marek2025smallbatch` uses it to
  hold bf16 weights at batch 1; SCMD holds fp32 masters instead, which is the stronger guarantee.

## Caveats
- **The theory is SGD on Lipschitz-gradient losses, not AdamW on a masked-diffusion NELBO.**
  Theorem 1's `α` is a plain SGD step size. Adam's effective per-parameter step is `lr · m̂/√v̂`,
  which is normalised, so the *magnitude* of the update is far less variable than under SGD — the
  qualitative "small steps are worse" conclusion carries, the bound does not.
- **The empirical suite is vision and speech (ResNet-50/ImageNet, DLRM, HMC, seven applications
  total), all at 2020 scale, none a transformer language model and none trained for 100 epochs on a
  fixed corpus.** No number here is a number SCMD can adopt.
- **Its motivating question — can accelerators drop 32-bit FPUs entirely — is not SCMD's.** SCMD
  runs on an RTX 4090 with full fp32 units. The paper is used here purely for its decomposition of
  *where* 16-bit rounding hurts, which is the part that transposes.
