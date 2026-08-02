# sahoo2024mdlm — Simple and Effective Masked Diffusion Language Models

Subham Sekhar Sahoo, Marianne Arriola, Aaron Gokaslan, Edgar Mariano Marroquin, Alexander M. Rush,
Yair Schiff, Justin T. Chiu, Volodymyr Kuleshov
NeurIPS 2024 · arXiv:2406.07524 · fetched 2026-07-29 · `pdf/2406.07524.pdf`

## Substantiates
- **whitepaper §6** — the entire forward process and loss. §6 says "absorbing-state (masked)
  diffusion in the MDLM parameterisation"; this is that paper.
- **§8.1** — the `1/t` loss weight and "continuous-time NELBO" row.

**Note: this reference is used in the whitepaper body but is missing from Appendix B.**

## Verified quotes
> "Interestingly, our objective has a simple form: it is the weighted average of masked language
> modeling [losses]" — §3

> "we form an continuous extension of (8) by taking T → ∞ … which yields the following NELBO,
> L∞NELBO : ∫_{t=0}^{1} (α′_t / (1−α_t)) · E_q log⟨x_θ(z_t,t), x⟩ dt" — §3.4, eq. (10)

**This validates the whitepaper's `1/t` weighting.** Under the linear schedule `α_t = 1 − t` (which
is what whitepaper §8.1 specifies), `α′_t = −1` and `1 − α_t = t`, so the integrand weight is
`−1/t` — i.e. the NELBO becomes `(1/t) ×` cross-entropy on masked positions. ✔

> "Our MDLM framework implements (2a) a substitution-based parameterization (SUBS) of the reverse
> unmasking diffusion process; SUBS allows us to derive (2b) a simple, continuous-time,
> Rao-Blackwellized objective that improves tightness and variance of the ELBO, further increasing
> performance." — §1, *Contributions*

> "Our objective has a simple form—it is a mixture of classical masked language modeling losses—and
> can be used to train encoder-only language models that admit efficient samplers" — abstract

(Corrected 2026-08-02. The first edition quoted *"a novel (SUBS)titution based parameterization
which simplifies the absorbing state diffusion loss to a mixture of classical masked language
modeling losses"*, which is the **arXiv v1 abstract**. The archived file is
`arXiv:2406.07524v2`, the NeurIPS camera-ready, whose abstract was rewritten; the sentence does not
occur in it. The two quotes above are the v2 text carrying the same two claims. Nothing downstream
changes — the SUBS parameterisation and the MLM-mixture form are both still the paper's — but a
quote must be reproducible against the file this repo actually archives.)

## Caveats
- MDLM's SUBS parameterisation relies on **zero masking probabilities** and **carry-over unmasking**.
  SCMD's joint `[vocab ; pointer]` softmax (§5.3) changes the output space; the derivation that the
  NELBO still reduces to plain weighted CE over that *augmented* space is asserted in whitepaper §6,
  not proved. Worth checking that pointer slots are excluded from the mask token's support.
- MDLM is unconditional / prefix-conditioned. SCMD's clean-conditioning setup (TARGET and BASE never
  corrupted) is a standard conditional extension but is not itself from this paper.
