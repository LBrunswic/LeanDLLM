# wang2022deepnet — DeepNet: Scaling Transformers to 1,000 Layers

Hongyu Wang, Shuming Ma, Li Dong, Shaohan Huang, Dongdong Zhang, Furu Wei (Microsoft Research)
IEEE TPAMI 2024 · arXiv:2203.00555 · fetched 2026-08-03 · `pdf/2203.00555.pdf`

## Substantiates
- **whitepaper §5.2 — initialisation.** The only source found that derives **separate encoder and
  decoder** initialisation constants for an encoder-decoder, and shows that the encoder's constant
  **depends on the decoder's depth**. SCMD's asymmetric 4/6 and 6/8 splits make that coupling
  concrete rather than academic.

## Verified quotes

> "we study the cause of unstable optimization, finding the exploding model update is responsible
> for the instability." — §1

> "The proposed method combines the best of two worlds, i.e., good performance of Post-LN and stable
> training of Pre-LN" — abstract

> "Apply standard initialization (e.g., Xavier initialization) for each encoder and decoder layer."
> — §Encoder-decoder architecture

The two scaling steps that follow (mangled by `pdftotext`'s handling of stacked exponents, so
transcribed here rather than quoted) are:

- **Encoder**: scale FFN weights, the value projection and the attention output projection by
  `0.87·(N⁴M)^(−1/16)`; set the residual weight `α_e = 0.81·(N⁴M)^(1/16)`.
- **Decoder**: scale the same weights by `(12M)^(−1/4)`; set the residual weight `α_d = (3M)^(1/4)`.

with `N` = encoder layers, `M` = decoder layers.

**The asymmetry is the whole point, and it is easy to miss.** The **decoder** constants depend on
`M` alone. The **encoder** constants depend on `N⁴M` — i.e. **on the decoder's depth as well**,
because Theorem 4.3's bound on `‖ΔF_ed‖` routes the decoder's parameter updates back through
cross-attention into the encoder. A codebase that applies a single GPT-2-style `1/√(2L)` residual
scaling with `L` = the *local* stack depth (4 for the encoder, 6 for the decoder) is silently
assuming the two stacks are independent. They are not: cross-attention couples them.

**Arithmetic for SCMD's two tiers** (as if DeepNorm were adopted):

| tier | N/M | encoder weight scale `0.87(N⁴M)^(−1/16)` | encoder `α_e` | decoder weight scale `(12M)^(−1/4)` | decoder `α_d` |
|---|---|---|---|---|---|
| pilot-40M | 4/6 | 0.87 × 1536^(−1/16) = **0.550** | 0.81 × 1536^(1/16) = **1.281** | 72^(−1/4) = **0.343** | 18^(1/4) = **2.060** |
| main-150M | 6/8 | 0.87 × 10368^(−1/16) = **0.488** | 0.81 × 10368^(1/16) = **1.444** | 96^(−1/4) = **0.319** | 24^(1/4) = **2.213** |

The **direction** is what to carry forward even if the formulas are not: the encoder should be
initialised *smaller* than an equivalently-deep standalone encoder, and how much smaller depends on
how deep the decoder is.

> "We successfully scale Transformers up to 1,000 layers (i.e., 2,500 attention and feed-forward
> network sublayers) without difficulty" — abstract

Table 1 (WMT-17 En-De BLEU, varying `AL-BL` = A encoder layers, B decoder layers) shows the
alternatives failing: T-Fixup diverges at the deepest setting, DLCL diverges, NormFormer diverges,
vanilla Pre-LN survives but at 27.0/28.1/28.0/27.4 against DeepNet's 27.8/28.8/29.0/28.9.

## Caveats
- **DeepNorm is Post-LN.** `x_{l+1} = LN(α·x_l + G_l(x_l, θ_l))`. SCMD is specified as **pre-LN**,
  and switching normalisation placement is a much larger change than adopting an init rule. The
  init constants are *derived for the post-LN residual* and do **not** carry to a pre-LN block
  unmodified. Treat the table above as an illustration of the coupling, not a recipe to paste in.
- **The problem being solved is 100–1000 layers.** At `N + M = 10` the exploding-model-update
  mechanism is weak; `0.87(N⁴M)^(−1/16)` at `N=4, M=6` is 0.550, i.e. a modest correction, and
  `narang2021modifications` found Fixup (a comparable init-only scheme) to be the **worst row in its
  entire table** at 223M (2.382 vs 2.182). **Init schemes that replace or bypass normalisation have
  a poor track record at moderate depth.**
- **Machine translation with BLEU**, plus multilingual MT for the 200-layer/3.2B result. No LM loss,
  no diffusion, no downstream reasoning task.
- Adam-specific analysis (§4 notes the derivation is for Adam); SCMD uses AdamW, close enough, but
  the constants are not optimiser-free.
- The derivation assumes **all sub-layers are structurally identical within a stack**. SCMD's
  decoder layers contain self-attention **and** cross-attention (3 sub-layers per decoder block,
  which is what `3M` and `12M` encode) — that part does match.
