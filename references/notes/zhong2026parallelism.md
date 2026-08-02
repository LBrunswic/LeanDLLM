# zhong2026parallelism — Parallelism and Generation Order in Masked Diffusion Language Models: Limits Today, Potential Tomorrow

Yangyang Zhong, Yanmei Gu, Zhengqing Zang, Xiaomeng Li, Yuqi Ding, Xibei Jia, Yuting Shen,
Zhenzhong Lan, Liwang Zhu, Weiping Liu, Junlin Zhou, Haisheng Liu, Zhong Xin Yu, Pengxin Luo,
Donglian Qi, Yunfeng Yan, Junbo Zhao
arXiv:2601.15593 · fetched 2026-07-29 · `pdf/2601.15593.pdf`

## Substantiates
- **whitepaper §9 diagnostics** — AFP and Kendall's τ as the metrics for decode-order analysis.
- **§10 risk R5** — "order collapse to left-to-right … the parallelism audit finds this is common".

## Verified quotes
> "and generation order—using Average Finalization Parallelism (AFP) and Kendall's τ ." — abstract

> "Parallelism and Order Metrics: To operationalize these properties, we propose Average
> Finalization Parallelism (AFP) and adopt Kendall's τ" — §1, contributions list

**The definitions are §5.1 "Metrics for Decoding Dynamics: AFP and Kendall's τ", not §3** (§3 is
"Preliminaries" and contains neither). Quoted here because a note that names a metric and points at
the wrong section leaves an implementer with the name and no formula — which is the exact failure the
caveat below warns against:

> "Average Finalization Parallelism(AFP). For a generated sequence of length n, let ci ∈ {1, . . . ,
> T } denote the decoding step at which token i is finalized. We define the number of effective
> decoding steps as Teff = { t | ∃ i s.t. ci = t } , i.e., the number of distinct steps that finalize
> at least one token." — §5.1

Eq. (6) is `AFP = n / T_eff`. "Autoregressive decoding yields AFP ≈ 1, while a fully parallel decoder
that finalizes all tokens in a single step achieves AFP = n."

> "Kendall's τ . To quantify the alignment between finalization and surface order, we adopt Kendall's
> τ (Abdi, 2007), a rank correlation coefficient from statistics. For a sequence of length n, it
> measures the correlation between token indices i and their finalization steps ci . A pair of
> indices (i, j) with i < j is concordant if ci < cj and discordant if ci > cj ." — §5.1

Eq. (7) is `τ = (C − D) / (n(n − 1)/2)`. "While AR decoding yields τ = 1 (strictly monotonic), τ < 1
indicates a non-monotonic generation order where future tokens may be finalized before their
predecessors."

Scope: eight models up to 100B parameters across 58 benchmarks.

## Caveats
- **AFP is Average Finalization *Parallelism*.** `grep -ic 'forward progress'` over the PDF returns
  **0** — the repo previously called it "average forward progress", a name that appears nowhere in the
  source. Corrected 2026-08-02 along with the §3 → §5.1 pointer.
- **AFP is introduced by this paper**, so SCMD adopting it means adopting a metric with no
  independent track record yet. Pin the exact definition (**§5.1**, Eq. 6 and 7) in the eval harness
  rather than reimplementing from the name.
- **Eq. (7) is Kendall's τ-a, and the paper states no tie handling.** The denominator is
  `n(n−1)/2` with no tie correction, but the concordant/discordant definition covers only `ci < cj`
  and `ci > cj` — and parallel finalization *guarantees* ties (`ci = cj` for tokens unmasked at the
  same step). So whenever AFP > 1, `C + D < n(n−1)/2` and τ-a is mechanically deflated below 1; the
  paper's own "AR yields τ = 1" holds precisely because AR has no ties. An implementer must choose
  τ-a or τ-b and record which. The source does not choose for you.
- The paper's headline finding is that MDLMs **still underperform** comparable AR systems, which it
  attributes to "weakened inter-token dependencies in parallel probabilistic modeling". The
  whitepaper cites this paper only for R5 methodology; its substantive conclusion is a headwind for
  C1/C2 at large scale. It is *not* a from-scratch, small-model, set-conditioned study, so it does
  not directly refute SCMD — but citing it purely for metrics understates what it found.
