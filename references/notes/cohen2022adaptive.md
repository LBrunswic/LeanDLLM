# cohen2022adaptive — Adaptive Gradient Methods at the Edge of Stability

Jeremy M. Cohen, Behrooz Ghorbani, Shankar Krishnan, Naman Agarwal, Sourabh Medapati, Michal Badura,
Daniel Suo, David Cardoze, Zachary Nado, George E. Dahl, Justin Gilmer (Google Research, Brain Team)
arXiv preprint · arXiv:2207.14484 (v2, Apr 2024) · fetched 2026-09-16 · `pdf/2207.14484.pdf`

*(Added 2026-09-16 with Tier K. v2 corrects the formula for Adam's preconditioner in Eq. 2, so quote
the archived v2, not an earlier copy.)*

## Substantiates
- **P17 Phase 0 D4's threshold, `38/η`.** For Adam, the quantity that equilibrates is the top
  eigenvalue of the *preconditioned* Hessian, and at `β1 = 0.9` the threshold is `(2 + 2β1)/((1 − β1)η)`
  = `38/η`. D4's admission rule for WSD + `cooldown_beta2` ("S ≥ 0.7 · 38/η") is this number.
- **Warmup "pushes down" the preconditioned sharpness** — a measured Transformer trajectory, which
  bears on reading SCMD's early checkpoints and pairs with `kalra2024warmup`.
- **Minibatch is below the threshold, and further below at small batch** — the direct caveat on
  measuring D4 at SCMD's batch 64.

## Verified quotes

> "we empirically demonstrate that during full-batch training, the maximum eigenvalue of the
> preconditioned Hessian typically equilibrates at a certain numerical value — the stability
> threshold of a gradient descent algorithm. For Adam with step size η and β1 = 0.9, this stability
> threshold is 38/η." — Abstract

> "Whereas nonadaptive algorithms at the EoS are blocked from entering high-curvature regions of the
> loss landscape, adaptive gradient methods at the AEoS keep advancing into high-curvature regions,
> while adapting the preconditioner to compensate." — Abstract

> "The preconditioned sharpness is (1) below the full-batch stability threshold (pictured as a
> horizontal line), (2) smaller when the batch size is smaller, and (3) smaller when the learning
> rate is larger." — Fig. 6 caption

> "Then, as learning rate warmup continues, the preconditioned sharpness decreases to track the
> stability threshold. In effect, the preconditioned sharpness is being" — §3, Fig. 7 discussion

(the sentence ends *pushed down by Adam's learning rate warmup*; the paper puts that phrase in quotation marks.)

## Scale validated at
Full-batch: fully-connected nets on CIFAR-10. Minibatch: ResNet-50 on ImageNet at three batch sizes;
Pre-LN and Post-LN Transformers on WMT En→De at batch 1,024 and 10,240. Nothing at batch ~64, nothing
masked-diffusion, nothing repeated-data.

## Relevance to SCMD P17
- D4 compares a measured `λ₁(P⁻¹H)` against `38/η`. Two things the paper says that the comparison
  must carry: the threshold is a **full-batch** one, and in minibatch Adam the preconditioned
  sharpness sits below it by an amount that grows as batch shrinks. SCMD's batch 64 is two orders of
  magnitude smaller than the smallest Transformer batch measured here, so "0.7 × 38/η" being reached
  at all is itself informative, and not reaching it is weak evidence of LR headroom.
- The preconditioner uses Adam's `v`; SCMD's `β2` (0.95 shipped, 0.999 in s37-tuned) changes `P`
  and therefore the measured quantity — a D4 reading must name the `β2` it was taken under.

Quotes re-derive with: `pdftotext -q references/pdf/2207.14484.pdf - | grep -n '<phrase>'`.
