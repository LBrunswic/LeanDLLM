# chen2024premiseorder — Premise Order Matters in Reasoning with Large Language Models

Xinyun Chen, Ryan A. Chi, Xuezhi Wang, Denny Zhou · Google DeepMind / Stanford · ICML 2024
arXiv:2402.08939 · fetched 2026-08-01 · `pdf/2402.08939.pdf`

## Substantiates

- **whitepaper §5.1 — permutation invariance.** §5.1 currently cites `zaheer2017deepsets` and
  `lee2019settransformer`, which supply the *mechanism*. This supplies the **motivation**: measured
  evidence that a sequence model conditioned on a premise list is brittle to the order of that list,
  on a task where order carries no information.
- **§7.1 — "shuffle `BASE` per example", which §7.1 marks mandatory but does not source.**
- **§9 / S17 — the BASE-shuffled ablation** (*"BASE-shuffled ≥ 99.5% byte-identical proofs"*). This
  is the external statement of what that ablation is for.

## Verified quotes

> "in the domain of reasoning tasks, we discover a frailty: LLMs are surprisingly brittle to the
> ordering of the premises, despite the fact that such ordering does not alter the underlying task."
> — abstract

> "our evaluation shows that permuting the premise order can cause a performance drop of over 30%."
> — abstract

> "we release the benchmark R-GSM, based on GSM8K, to examine the ordering effect for mathematical
> problem-solving, and we again observe a significant drop in accuracy, relative to the original
> GSM8K benchmark." — abstract

On the interaction with distractors, which is the part §7.1 should care about:

> "Number of distracting rules (i.e., rules that are not useful for the proof) presented in the
> problem. The presence of distracting rules also complicates the problem, as premise selection
> [is needed]" — §2.1

> "adding distracting rules further decreases the reasoning performance and magnifies the effect of
> different premise orders." — §3

And the measurement instrument, which is the one §9 already uses for a different purpose:

> "we categorize different premise orders based on their Kendall tau distance τ … to the forward order,
> normalized into the range [−1, 1]. Specifically, τ = 1 is the forward order, and we denote the
> order with τ = −1 as the backward order" — §2.1

## Why this is support and not a risk

SCMD does not have this failure mode **by construction**, and this is the paper that says what that
is worth. §5.1's independent block-diagonal premise encoding with no cross-premise positional
information makes the premise-set encoding exactly permutation-equivariant, and S9's acceptance
criterion measures it rather than assuming it: *"CPU fp64 < 1e-12, GPU fp32 < 1e-5 over 200 seeded
permutations (measured 4.4e-7/5.0e-7), bf16 joint-argmax agreement == 1.0000"*.

So: a decoder-only prover reading `BASE` as a prompt inherits a >30% swing that has nothing to do
with mathematics, and mitigating it costs either order-canonicalisation (which leaks a curriculum
signal — the "forward order" is the proof order) or shuffle-augmentation (which spends capacity
learning an invariance the architecture could have had for free). §5.1's cost — no cross-premise
composition at encode time, `DISCREPANCIES.md` risk (c) — is now measurable against a named benefit
instead of asserted as obviously worth paying.

**It also sharpens the §9 baseline design.** The matched AR arm is a decoder-only model that reads
`BASE` as a token sequence, so it is *subject* to this effect while SCMD is immune to it. That is a
real architectural asymmetry inside a comparison the project defends as matched (`ScmdConfig.causal`
as the only structural difference), and it runs in SCMD's favour — so the honest treatment is to
report it: the S17 BASE-shuffled ablation should be run **on both arms**, where SCMD's ≥99.5%
byte-identical criterion is a near-tautology and the AR arm's number is the interesting one.
`xue2025anyorder`'s confound argument is the same argument from the other side.

## Caveats

- **Natural-language prompting, not formal proving.** GPT-4-turbo, GPT-3.5-turbo, PaLM 2-L, Gemini
  1.0 Pro on synthetic deductive-reasoning problems and R-GSM word problems. No Lean, no formal
  premise set, and every model is a large pretrained instruction-following LLM rather than a
  from-scratch 47M prover. The direction transfers; the magnitude does not.
- **The forward-order effect is a statement about *AR* models.** It says nothing about whether a
  masked-diffusion decoder benefits from premise order, because SCMD's premise slots have no order
  to benefit from. Do not read it as evidence for C1.
- **Kendall's τ here is over premises; §9's τ is over generation order** (`zhong2026parallelism`).
  Same statistic, different population — do not let the two τ rows share a chart.
