# peng2025dlmefficiency — How Efficient Are Diffusion Language Models? A Critical Examination of Efficiency Evaluation Practices

Han Peng, Peiyu Liu, Zican Dong, Daixuan Cheng, Junyi Li, Yiru Tang, Shuo Wang, Wayne Xin Zhao
(Renmin University · UIBE · Tsinghua · CityU HK) · arXiv:2510.18480 · fetched 2026-08-03 ·
`pdf/2510.18480.pdf`

## Substantiates
- **R4 methodology, and §5.4's PENDING throughput figures.** SCMD will report a diffusion arm and an
  AR arm on one 4090 and compare them. This paper is a taxonomy of the ways that comparison is
  usually done wrong, written by people who then measured it properly.

## Verified quotes

> "a "paradox" has become increasingly evident: current open-source DLMs often demonstrate slower
> inference speeds than their AR counterparts of similar scale. For example, LLaMA3-Instruct-8B [3]
> exhibits an inference throughput 13.7× greater than that of LLaDA-Instruct-8B on evaluation
> benchmarks" — §1

**The three named failure modes** (§1, §3):

> "Prior evaluations often compare DLMs and AR models in limited conditions, such as single instance
> inference or fixed generation length. These constrained conditions fail to capture performance
> [across] diverse settings and poorly represent real-world use." — §1

> "Fair efficiency comparisons require controlled inference environments, yet many works integrate
> kernel- or system-level optimizations into their core modeling contributions." — §3

> "Efficiency reporting are inconsistent across studies, making it difficult to compare models
> fairly. Some studies report latency per token [12], while others focus on throughput (tokens per
> second) on specific hardware setups" — §3

> "To support clearer and more practical comparisons, it would be helpful to include standardized
> metrics that consider both computational cost and decoding performance. Examples might include
> FLOPs per token or throughput under fixed resource constraints." — §3

**This is the concrete prescription for SCMD's R4 report**: state the comparison as **FLOPs per
generated proof** and **throughput under a fixed resource constraint** (one 4090, a fixed wall
clock), not as "same parameter count".

**Measured, at batch size 1 on GSM8K** (§5.1.1, LLaDA-8B-Instruct vs LLaMA3.1-8B-Instruct vs
Fast-dLLM v2-7B):

> "across different generation lengths and prompt settings, the AR is faster than block diffusion,
> which in turn is faster than DLM." — §5.1.1

> "as the generation length increases, the throughput of DLM drops rapidly, while AR and block
> diffusion remain relatively stable within the 2K tokens." — §5.1.1

> "the DLM exhibits a much larger drop, especially on shorter generation length. Specifically, the
> DLM's throughput drops by about 75% at a generation length of 64 and by around 50% at 1024."
> — §5.1.1 (as the *prompt* lengthens)

**That last one lands on SCMD's geometry directly.** SCMD's conditioning is 5,248 encoder positions
and its generation is 384 — a very long prompt with a short generation, which is the corner where
this paper measures the worst DLM throughput penalty. SCMD's *architecture* dodges part of it (the
encoder is 65 independent short sequences, and the memory is computed once), but that is an
assumption the project has never measured, and §5.4's throughput figures are already marked PENDING.

> "while DLMs exhibit inherently high computational parallelism, they are often compute-bound with
> larger FLOPs per token, which constrains their practical efficiency" — §7

> "acceleration strategies such as dual cache and parallel decoding bring substantial speedups under
> small-batch settings" — §7

> "We find that these acceleration strategies yield significant gains at a batch size of 1, sometimes
> outperforming AR models, but their advantage diminishes as batch size" grows — §1

SCMD's eval is a batch of *many* independent targets, so it sits at the large-batch end where the
paper says DLM acceleration benefits vanish.

## Caveats
- **This is about inference throughput, not proof quality.** R4 is a quality gate; nothing here
  predicts pass@1. Its relevance is to *what "matched" means* and to §5.4's pending numbers.
- 7B–8B instruction-tuned models with mature inference stacks (vLLM-class AR serving vs research-code
  DLM sampling). At SCMD's 47M scale on one 4090 with both arms written in the same codebase, the
  infrastructure asymmetry the paper complains about is largely absent — which is an *advantage* of
  SCMD's setup worth stating in the report rather than assuming.
- No encoder-decoder model is evaluated. SCMD's cross-attention design changes the FLOPs-per-token
  accounting the theoretical analysis is built on.
- Self-described as "a preliminary investigation"; arXiv only.
