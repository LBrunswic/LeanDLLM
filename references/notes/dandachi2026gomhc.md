# dandachi2026gomhc — go-mHC: Direct Parameterization of Manifold-Constrained Hyper-Connections via Generalized Orthostochastic Matrices

Torque Dandachi, Sophia Diggs-Galligan (affiliation marker "1" is not expanded in the PDF)
arXiv:2604.02309 · 2026-04-02 · fetched 2026-08-07 · `pdf/2604.02309.pdf`

> **Provenance flag, same as `lyubinin2026tbpmhc`.** Unrefereed preprint, affiliation unresolved, no
> large-scale empirical validation of the architecture claim. Held for its framing and its
> independent corroboration of one mHC caveat, not for numbers. **Nothing here may reach
> `whitepaper.md` or `config/gates.toml`.**

## Substantiates

- **whitepaper §2.3 / §5.2 — the framing this whole tier is organised around**: the expansion rate
  as a *scaling axis*, sitting beside parameters and tokens rather than inside them.
- Independent corroboration that mHC's Sinkhorn constraint is approximate.

## Verified quotes

> "These dynamic generalizations reveal the possibility for a new scaling dimension complementing
> that of traditional scaling laws: the number of residual streams" — §1

**This is the sentence that states the "MoE-like" intuition precisely.** `hoffmann2022chinchilla`
is in the library because §2.3's every optimal-`N` argument runs on two axes, parameters and tokens.
MoE added a third — total parameters decoupled from active parameters. The claim here is that
residual-stream count is a fourth, and it is the one axis of the four that a 47M dense
encoder-decoder on one consumer card can actually spend: SCMD cannot buy more tokens (C2's whole
premise is that it has 21.2M and re-reads them), it is parameter-bound by a 25.281 GB card, and MoE
routing at 47M is not a live option.

**It is a claim, not a result.** Nothing in this preprint measures a scaling law in `n`, and the
empirical support in the refereed part of the lane stops at `n = 8` in one ablation
(`zhu2025hyperconnections` Table 1, where `n = 8` over `n = 4` is worth 0.002 nats). Treat "a new
scaling dimension" as a hypothesis the lane has not tested, and note that the one measurement that
exists says the axis **saturates by `n = 4`**.

> "mHC (and the Sinkhorn-Knopp algorithm) is not guaranteed" [to always remain within the manifold
> after finite iterations] — Fig. 1 caption

> "mHC-lite provides full coverage but requires" [`d!`] "parameters" — Fig. 1 caption

Two preprints reaching the same observation about Sinkhorn's approximateness, independently, is
worth more than either alone — see `lyubinin2026tbpmhc` for the full menu.

## The proposal itself, recorded and not endorsed

go-mHC maps learned skew-symmetric parameters to an orthogonal matrix via the Cayley transform
`(I − X)(I + X)⁻¹`, then obtains a doubly stochastic matrix by a block-wise Frobenius-norm
projection. It scales as `O(d³)` and exposes one hyperparameter `s` interpolating between a cheap
boundary and full expressivity. At the `n = 4` every empirical arm in this lane uses, `O(n³) = 64` —
i.e. the asymptotics are irrelevant at the sizes anyone has evidence for, which is the same
conclusion `lyubinin2026tbpmhc`'s note reaches from the other direction.
