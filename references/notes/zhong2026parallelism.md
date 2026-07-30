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
> Finalization Parallelism (AFP) and adopt Kendall's τ" — §3

Scope: eight models up to 100B parameters across 58 benchmarks.

## Caveats
- **AFP is introduced by this paper**, so SCMD adopting it means adopting a metric with no
  independent track record yet. Worth pinning the exact definition (§3) in the eval harness rather
  than reimplementing from the name.
- The paper's headline finding is that MDLMs **still underperform** comparable AR systems, which it
  attributes to "weakened inter-token dependencies in parallel probabilistic modeling". The
  whitepaper cites this paper only for R5 methodology; its substantive conclusion is a headwind for
  C1/C2 at large scale. It is *not* a from-scratch, small-model, set-conditioned study, so it does
  not directly refute SCMD — but citing it purely for metrics understates what it found.
