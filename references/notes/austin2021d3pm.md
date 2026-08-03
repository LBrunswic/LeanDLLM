# austin2021d3pm — Structured Denoising Diffusion Models in Discrete State-Spaces

Jacob Austin, Daniel D. Johnson, Jonathan Ho, Daniel Tarlow, Rianne van den Berg
Google Research, Brain Team · NeurIPS 2021 · arXiv:2107.03006 · fetched 2026-08-03 ·
`pdf/2107.03006.pdf`

## Substantiates
- **whitepaper §6** — the origin of absorbing-state (masked) discrete diffusion, and the derivation
  that SCMD's linear masking schedule is the *mutual-information-linear* schedule rather than an
  arbitrary choice.
- **§6 loss** — the auxiliary cross-entropy term `L_λ`, the earliest "the ELBO alone is hard to
  optimise" result in the discrete setting, with a measured `λ`.

## Verified quotes
> "Interestingly, for the [footnote 3 and the page break fall here in the PDF's text layer]
> specific case of absorbing-state D3PMs, this schedule reduces to exactly the (T − t + 1)⁻¹
> schedule proposed by Sohl-Dickstein et al. [43] for a Bernoulli diffusion process." — §3.2

The schedule in question is the one that linearly interpolates mutual information to zero:
> "We consider linearly interpolating the mutual information between x_t and x_0 to zero, i.e.
> I(x_t ; x_0) ≈ (1 − t/T) H(x_0)." — §3.2

> "For D3PM absorbing we use the schedule β_t = (T − t + 1)⁻¹ ... which corresponds to increasing the
> probability of being in the absorbing state linearly over time." — §5

**That is `α_t = 1 − t` — SCMD's schedule — and this paper is where it comes from and why: it is the
unique schedule under which mutual information with the clean data decays linearly.** Worth stating in
§6, because it makes the linear schedule a principled default rather than an inherited one.

**The auxiliary loss:**
> "we introduce an auxiliary denoising objective for the x_0-parameterization of the reverse process,
> which encourages good predictions of the data x_0 at each time step." — §3.4

Eq. (5): `L_λ = L_vb + λ · E_{q(x0)} E_{q(xt|x0)}[− log p̃_θ(x_0|x_t)]`.

> "we found λ = 0.001 to work best. We have also experimented with larger values of λ and a model
> trained only with the auxiliary denoising term in (5). Although this led to a more rapid increase in
> performance early on in training, the NLL leveled off at higher values for larger λ and the FID even
> started increasing again." — §5

> "One explanation for this boost in performance is that the cross entropy term leads to gradient noise
> that varies less with the time step t, which is in contrast to the large change in magnitude of the
> L_{t−1} terms in L_vb for smaller t" — §5

**This is the 2021 statement of the same mechanism `shi2025reweighted` formalises in 2025**: an
*unweighted* CE term has gradient noise that is roughly flat in `t`, whereas the ELBO's `1/t` weight
makes it explode as `t → 0`. Two papers four years apart, opposite directions of derivation, same
conclusion about SCMD's loss.

> "BERT is a one-step diffusion model: One possible D3PM transition matrix is a combination of a
> uniform transition matrix and an absorbing state at the [MASK] token" — §4

## Caveats
- **2021, and the empirical results are images (CIFAR-10) plus character-level text8 and LM1B with
  12-layer transformers.** `λ = 0.001` is tuned for CIFAR-10 image FID/NLL, not for text and certainly
  not for pass@1 — do not port the constant.
- D3PM is **discrete-time** with `T = 1000`. SCMD is continuous-time; the `(T − t + 1)⁻¹` form is the
  discretisation of `α_t = 1 − t`, and the `L_λ` term's balance against `L_vb` changes when `T → ∞`.
- The auxiliary-loss story is now better told by `shi2025reweighted`, which derives the reweighting as
  a *valid variational bound* rather than as an added heuristic term, and measures it on masked
  diffusion specifically. D3PM's value here is provenance and the independent corroboration of the
  gradient-noise mechanism.
- Nothing here is at 47M with 100× data repetition.
