# zaheer2017deepsets — Deep Sets

Manzil Zaheer, Satwik Kottur, Siamak Ravanbakhsh, Barnabás Póczos, Ruslan Salakhutdinov,
Alexander J. Smola · NeurIPS 2017 · arXiv:1703.06114 · `pdf/1703.06114.pdf`

## Substantiates
- **whitepaper §5.1** — "permutation invariance, by construction". The whitepaper asserts this
  without citation; Deep Sets is the foundational characterisation of permutation-invariant
  functions on sets (invariance iff decomposable as `ρ(Σ φ(x_i))`).

## Relevance / caveat
- SCMD does **not** use the Deep Sets sum-decomposition. It gets invariance from a different route:
  encode each premise independently (no cross-premise attention, no premise-index positions), then
  attend over the concatenation. Since attention is permutation-**equivariant** in its keys/values,
  the decoder's output is permutation-**invariant**. That argument is correct and standard, but it is
  the *attention* route, not the Deep Sets route — cite this as the origin of the invariance
  framing, not as the mechanism.
- Deep Sets' theory also implies a capacity caveat: strict invariance costs the ability to represent
  order-dependent structure. Harmless for SCMD (BASE genuinely is a set) and is the point of §9's
  shuffle ablation.
