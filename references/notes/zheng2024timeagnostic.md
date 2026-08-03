# zheng2024timeagnostic — Masked Diffusion Models are Secretly Time-Agnostic Masked Models and Exploit Inaccurate Categorical Sampling

Kaiwen Zheng, Yongxin Chen, Hanzi Mao, Ming-Yu Liu, Jun Zhu, Qinsheng Zhang
Tsinghua University / NVIDIA · ICLR 2025 · arXiv:2409.02908 · fetched 2026-08-03 · `pdf/2409.02908.pdf`

## Substantiates
- **whitepaper §6 / §8.1 — the time input and the sampler.** Two findings SCMD must act on before it
  reports any pass@1 number: MDM training and sampling are provably free of `t`, and the standard
  float32 Gumbel-max categorical sampler silently lowers the temperature.
- **R4** — the paper's own conclusion is that published MDM-beats-AR text results were partly this
  numerical artefact. SCMD's kill gate is an MDM-vs-AR comparison.

## Verified quotes
> "we reveal that both training and sampling of MDMs are theoretically free from the time variable,
> arguably the key signature of diffusion models, and are instead equivalent to masked models" — abstract

> "When the original network µ_θ is parameterized without the time input, we have µ̄_θ = µ_θ in Eqn (7).
> In this case, the training of MDMs is completely free from the time variable and behaves like masked
> models." — §3.1

Proposition 3.2 makes the same point about the optimum: the optimal denoiser depends on `x_t` only
through `N(x)`, the *count* of masked tokens, which the network can read off its own input. A
timestep embedding is therefore redundant capacity, not information. (`ou2024radd` measures this and
finds the time-free model is *better*.)

**The numerical defect — this is the one to act on:**

> "We identify, for the first time, an underlying numerical issue, even with the commonly used 32-bit
> floating-point precision, which results in inaccurate categorical sampling. We show that it lowers
> the effective temperature both theoretically and empirically, and the resulting decrease in token
> diversity makes previous evaluations, which assess the generation quality solely through the
> incomplete generative perplexity metric, somewhat unfair." — abstract

> "The operation g = − log(− log u) theoretically maps u ∈ [0, 1] to g ∈ (−∞, +∞). But due to the
> limited representation ability of floating-point numbers in implementation, u is constrained to
> [0, 1 − ϵ] and g is constrained to (−∞, M ]" — §5.2

Table 1: float32's largest representable value below 1 is `1 − 2⁻²⁴ ≈ 0.9999999404`, giving a maximum
Gumbel of `− log(− log(1 − 2⁻²⁴)) ≈ 16.6355`. The Gumbel draw is therefore *truncated*, and
`argmax_i(log π_i + g_i)` no longer samples from `{π_i}`.

**Table 2 (SEDD/MDLM codebase, 8 samples, 2048 steps):**

| categorical sampling | Gen PPL | Entropy |
|---|---|---|
| 32-bit | 31.24 | 5.17 |
| 64-bit | **126.11** | **5.66** |
| 64-bit + artificial truncation to 0.9999999404 | 28.64 | 5.12 |

**The reported perplexity was 4× better because of a float32 rounding boundary.** The third row is the
control: reintroducing the truncation into float64 reproduces the float32 result, so the mechanism is
identified, not correlated.

> "we find the token-by-token decoding process of ARMs and MDMs (by our first-hitting sampler) does
> not suffer from notable numerical issues under 32-bit precision" — Remark 5.1

> "the FHS is theoretically equivalent to MDMs' original generation process while significantly
> alleviating the time-consuming categorical sampling and achieving a 20× speedup" — abstract

The first-hitting sampler draws the *time at which the next token unmasks* analytically
(Proposition 4.1) instead of running a `L × V` categorical draw per step.

## Caveats
- **This is a sampler and evaluation finding, not a training one.** SCMD's exposure depends on
  whether its sampler draws from the full vocabulary distribution with a Gumbel/`torch.multinomial`
  path. Under **confidence-ordered greedy unmasking with argmax values** there is no categorical draw
  at all and the defect does not arise; it bites as soon as temperature/top-p sampling is used to
  generate the `k` samples pass@k needs. SCMD does both (pass@1 with repair rounds), so the audit is
  cheap and necessary.
- Consequently: **any `pass@k` for `k > 1` obtained with float32 Gumbel sampling is measured at an
  unintended lower temperature**, which inflates single-sample quality and deflates diversity — the
  wrong direction for pass@k. Fix by drawing `u` in float64 (`torch.rand(..., dtype=torch.float64)`),
  which costs nothing at SCMD's `Ly=384 × 16,384` logit size.
- Measured on OpenWebText/text8 GPT-2-scale SEDD and MDLM, at 1k–50k sampling steps. SCMD samples at
  32/64 steps, where the truncation has far fewer draws to act on; the magnitude will be smaller and
  is not measured anywhere below ~100 steps.
- The 20× FHS speedup is against many-step (≥1k) sampling. At 32–64 steps almost every step already
  changes the sequence (see `ou2024radd`'s `E-NFEs`), so FHS buys SCMD little.
- Time-agnosticism is a statement about the *optimal* model and about the objective, not a guarantee
  that removing the time embedding never hurts a finite-capacity model — though `ou2024radd`'s
  ablation says it helps.
