# ye2024dinoiser — DINOISER: Diffused Conditional Sequence Learning by Manipulating Noises

Jiasheng Ye, Zaixiang Zheng, Yu Bao, Lihua Qian, Mingxuan Wang
TACL 2024 (ACL 2024 oral) · arXiv:2302.10025 · fetched 2026-08-03 · `pdf/2302.10025.pdf`

## Substantiates
- **whitepaper §6/§8.1 time sampling — the case against training at the low-corruption end**, and
  therefore the case for SCMD's `0.001` floor being *raised*, not merely defended. This is the only
  paper in the library that measures what small-noise training buys in a **conditional** model and
  finds the answer is: nothing, plus a specific pathology.
- **§5.1 conditioning / R2 — "neglecting source conditions" is a named, measured failure mode.** The
  mechanism is that a lightly-corrupted target can be reconstructed from itself, so the model never
  needs to read the source. SCMD's decoder can do exactly this: at low mask rates the surrounding
  proof determines the masked tactic without consulting a single premise slot.
- **§9 R2** — the paper exhibits the failure as *hallucination against the source condition*, which is
  the natural-language form of "emits a plausible tactic citing a premise that is not in `BASE`".

**Why it is the right source for SCMD's regime.** Conditional seq2seq at Transformer-BASE (and a
4-layer variant for IWSLT14), with CMLM and an AR transformer as controls, on 160k–4M pairs. Its
diagnostic figures are per-noise-scale loss curves, which is exactly the instrument §8.1 lacks.

## Verified quotes

> "we first dive deep into the denoised training protocol of diffusion-based sequence generative
> models and determine their three severe problems: (1) failing to learn; (2) lack of scalability;
> and (3) neglecting source conditions." — Abstract

> "As shown in Fig. 1(B), we find that the magnitudes of diffusion losses approach almost zero for
> small noise scales, indicating that it is quite trivial to recover the corrupted embeddings under
> such circumstances." — §3, O2

> "We have seen that recovering embeddings corrupted with small noise scales is easy (O2), and if
> modes distribute separately, even finding the nearest neighbor is enough (O3)." — §3, O4

> "This results in the hallucination as shown in Tab. 1, which is an unexpected consequence for
> conditional sequence generative models to yield output loyal to the input condition." — §3, O4

> "As shown in Fig 1(E), we find that as the noise scales are larger, the model can predict more
> faithfully to source conditions." — §3, O4

> "We should not train on too small noise scales to circumvent the pitfall of discreteness." — §3, C1

> "Besides, it also impedes conditional learning (O4). To remedy this, probably a simple way is to
> eliminate the chance of training with small noise scales." — §3, C1

> "We could expose the model to larger noise scales for better source conditions leverage." — §3, C3

**This is the paper that re-prices SCMD's `t ~ U(0.001, 0.999)` — and the re-pricing needs care,
because the two substrates make "small noise" mean opposite things about the *loss weight*.**

Under MDLM's linear schedule `α_t = 1 − t`, `t → 0` is the lightly-masked end and the NELBO weight
there is `1/t`. The **mean** contribution is self-balancing: the expected number of masked positions
is `t · Ly`, so `(1/t) × (t · Ly)` is `Ly` regardless of `t`. **The variance is not.** At `Ly = 384`
and `t = 0.001`, the masked count is Binomial(384, 0.001): `P(0 masked) = 0.999^384 = 0.681`,
`P(exactly 1) = 0.262`, `P(≥2) = 0.057`. So **roughly two-thirds of draws at the floor supervise
nothing at all**, and the modal supervised draw is a *single* token carrying a per-token weight of
1000. That is a heavy-tailed gradient estimator, and it is the concrete form of what
`jia2025stablemdm` (held) decomposes. **The `0.001` floor is a variance control, not a weighting choice, and §8.1 should say
so** — the current spec reads as if the floor merely avoids division by zero.

DINOISER adds the second, independent reason, which is about *conditioning* rather than variance:
at low corruption the target reconstructs itself, so gradient spent there teaches nothing about the
condition. Transposed to SCMD: at `t = 0.05` roughly 19 of 384 proof positions are masked, and the
surrounding gold proof plus Lean's syntax pin most of them without any premise being read. **The
low-`t` band is where the premise encoder is least likely to receive gradient**, which is a plausible
mechanism for a pointer head that trains slowly (R9) and for premise-blind generation (R2).
`fujinuma2026infilling` (held) is the only other source touching this; it measures the cost of
*never* corrupting the conditioning block, not the cost of *barely* corrupting the target.

**What DINOISER does not license is copying its fix.** Its remedy is noise-scale *clipping* —
adaptively raising the lower bound of sampled noise — which in masked-diffusion terms means raising
the `t` floor well above 0.001. Doing that to SCMD changes the objective from a NELBO into a
reweighted surrogate, which `zheng2024rdm` says is legal and `shi2025reweighted` (held) says may even
be better for generation, but it is a *decision*, and the pre-registered rule for it does not exist.

## Caveats
- **Continuous embedding diffusion.** "Noise scale" is a Gaussian σ over word embeddings, not a mask
  rate. The mechanism DINOISER blames — "not completely eliminated discreteness in the embedding
  space", i.e. a corrupted embedding still landing nearest its own token — **has no masked-diffusion
  analogue at all**: a `MASK` token carries zero information about what it replaced. The transposition
  above is therefore about the *statistical* claim (lightly-corrupted targets are self-reconstructing
  and teach nothing about the source), not about the embedding-geometry mechanism. **Stated as a
  hypothesis for SCMD, not as a transferred result.**
- O3 — "curse of dimensionality" in the embedding space — is entirely embedding-specific and does not
  transfer.
- Machine translation and text simplification, BLEU/SacreBLEU. No correctness oracle.
- The IWSLT14 diffusion model uses an embedding dimension of 16 (64 elsewhere), far below anything
  SCMD would run; the noise-scale conclusions are drawn partly at that geometry.
