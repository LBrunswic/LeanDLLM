# bergsma2025d2z — Straight to Zero: Why Linearly Decaying the Learning Rate to Zero Works Best for LLMs

Shane Bergsma, Nolan Dey, Gurpreet Gosal, Gavia Gray, Daria Soboleva, Joel Hestness
(Cerebras Systems) — authors on the arXiv listing page; the archived PDF's page 1 is a figure-first
layout that carries the title and abstract but not the byline (byline appears in the arXiv metadata
and on the OpenReview record).
ICLR 2025 · arXiv:2502.15938 · fetched 2026-08-03 · `pdf/2502.15938.pdf`

## Substantiates
- **whitepaper §8.1, `cosine peak→3e-5`** — the single most direct challenge to SCMD's schedule row.
  SCMD decays to 1/20 (pilot) and 1/10 (main) of peak; this paper's whole subject is that
  "decay to 10% of peak" is dominated by decay to **zero**, and by *linear* decay to zero.
- **§8.1, `wd 0.1`** — the timescale account of weight decay, and the finding that weight decay is
  only beneficial *when the LR decays*.
- **§8.1, effective batch 64** — Finding 10 measures the D2Z advantage as a function of batch size.

## Verified quotes

> "LLMs are commonly trained with a learning rate (LR) warmup, followed by cosine decay to 10% of the
> maximum (10× decay). In a large-scale empirical study, we show that under an optimal peak LR, a
> simple linear decay-to-zero (D2Z) schedule consistently outperforms other schedules when training
> at compute-optimal dataset sizes." — Abstract

> "Linear -D2Z is the optimal LR schedule across virtually all peak learning rates." — Finding 1, §4.2

> "For 610M-parameter µP models trained to compute-optimal 20 TPP, the optimal Linear-D2Z setting
> achieves 0.77% lower loss than the optimal Linear-10× setting (Table 1)." — §4.2

Table 1 (610M, 20 TPP) at the proxy-tuned `η̃=1.6e-02`: Linear-D2Z **2.573** vs Linear-10× **2.591**
vs Cosine-10× **2.590** vs Constant **2.768**. Cosine-D2Z 2.578 — so *decaying to zero* is worth far
more than the shape, and linear-vs-cosine is a second-order 0.005 nat.

> "As TPP increases, the relative improvement of D2Z over 10× also increases." — Finding 2, §4.2

> "For 111M models at only 2 TPP, D2Z performs worse than 10× across all peak LRs (Figure 5, left).
> 610M results are similar (appendix Figure 12). However, as TPP increases, D2Z begins to outperform
> 10×, exceeding the best setting of 10× by 1.6% at 200 TPP, and performing 2.8% better at the
> proxy-tuned η̃=1.6e-02" — §4.2

**SCMD sits at the far end of this axis.** 192,836 examples × ~164 tokens ≈ 31.6M unique tokens
against 47.0M params is 0.67 *unique* TPP, but the quantity the mechanism depends on is the number
of optimizer steps over which updates are averaged, and SCMD takes ~301k of them
(3,013 steps/epoch × 100). The regime where D2Z loses (2 TPP, few steps) is the opposite of SCMD's.

> "Compared to Constant and 10×, optimal peak LRs are much more stable with D2Z." — Finding 3, §4.2

> "optimal LR shifts substantially lower for Constant, somewhat lower for 10×, and hardly at all for
> D2Z. The same trend holds at the 610M scale (appendix Figure 12). Moreover, with D2Z, loss is less
> sensitive to a suboptimal LR (bowls are flatter)." — §4.2

Directly relevant to SCMD's pilot→main HP transfer: **D2Z makes the peak LR transferable**, and a
10× schedule does not. SCMD plans to tune at 47M and run at 145M.

> "Linear -D2Z works better than WSD and Cyclic (continuous) LR schedules." — Finding 4, §4.2

> "At its optimal LR, WSD works better than 10×, confirming results in Hägele et al. (2024). However,
> note the optimal peak LR shifts lower for both 10× and WSD at this TPP. Linear-D2Z remains best
> here, around 0.84% better than the optimal WSD." — §4.2

So the ranking measured here is **Linear-D2Z > WSD > cosine-10× > InvSqrt > Constant**, and SCMD's
spec is the *third* of five. WSD's advantage is checkpoint reuse, not loss.

> "Improvement of D2Z over 10× grows as batch size decreases (at constant TPP)." — Finding 10, App. C

> "We see clearly that for smaller B, as gradient noise increases, the differences between D2Z and 10×
> also increase. This again demonstrates that LR decay is beneficial as a noise reduction mechanism."
> — App. C

SCMD's per-step supervised signal is unusually small — 64 examples × `Ly=384` × E[mask rate] ≈ 12k
supervised positions, against this paper's 504×2048 ≈ 1.0M tokens/step. Two orders of magnitude more
gradient noise per step is the regime where D2Z's margin is *largest*.

> "Wang & Aitchison note the quantity τ =1/α, i.e., 1/(ηλ), provides a rough timescale over which
> updates are averaged." — §2.3

> "If dataset size increases by a factor of K (i.e., K× as many steps), the EMA perspective recommends
> scaling λ by 1/K in order to expand τ proportional to K." — §2.3

**The arithmetic for SCMD.** At peak LR, `τ = 1/(ηλ) = 1/(6e-4 × 0.1) ≈ 16.7k steps` — 5.5% of a
301k-step run, or (dividing by SCMD's 3,013 steps/epoch) about **5.5 epochs** of the corpus in
`wang2025adamwwd`'s units. Note the timescale is not static: as `η_t` decays, `τ` grows, and under
decay-to-zero it diverges at the end, which is *how* D2Z delivers the late-training averaging. That
is the mechanism by which SCMD's decay-to-`3e-5` stops short: at the floor, `τ = 1/(3e-5 × 0.1) =
333k steps` for the pilot — comparable to the whole run — whereas D2Z would take it past that. The
question is not "is 0.1 correct" but "does the schedule let `τ` grow enough by the end".

> "Benefits of weight decay are observed primarily when using LR D2Z." — Finding 12, App. C

> "we also confirm weight decay does not act like a traditional regularizer here: beneficial settings
> of weight decay always improve both validation and training loss." — App. C.6.2

> "λ=0.1 emerges as good default setting because, in synergy with a comfortable LR, λ=0.1 corresponds
> to an appropriate EMA timescale." — App. C.6.1

So `wd=0.1` is defended *here*, but for a reason that is a function of η, λ and the step count
jointly (`α = ηλ ≈ 4e-4` was optimal for their 610M models) — not as a regularisation strength.
SCMD's `α = 6e-4 × 0.1 = 6e-5` is **~7× below** their optimum, i.e. SCMD is on the long-timescale
side already.

> "Also following standard practice, we do not apply weight decay or bias to LayerNorm layers." —
> App. A

This is the citable pin for SCMD's recorded *deviation*: excluding LayerNorm/bias from weight decay
is what a careful contemporary study calls "standard practice".

> "In all our runs, warmup was 10% of the total steps." — App. A

10% of 301k is 30k steps, **15× SCMD's specified 2,000**.

> "Constant and 10×, but not D2Z, strongly overfit to the end of the training data." — Finding 5, §4.2

> "It is striking that both Constant and 10×, but not D2Z, overfit to the very final portion." — §4.2

Under 100 epochs the "end of the training data" is the last epoch's shuffle, not distinct content, so
this specific effect should be much weaker for SCMD — but it is the one finding here that repetition
plausibly *neutralises*, and it is worth saying so rather than assuming it carries.

## Caveats
- GPT-like **decoder-only AR** with ALiBi and SwiGLU, SlimPajama, **single pass over unique tokens**,
  111M–1.7B params, on Cerebras CS-3. The mechanism (AdamW-as-EMA-of-updates) is optimiser-level and
  architecture-agnostic, which is what makes it the strongest transfer candidate in this lane — but
  none of it was measured under data repetition, and no masked/diffusion objective appears.
- Most main results use **µP**. Finding 7 says the trends hold under standard parameterisation
  (App. C.2, C.10), so SCMD does not have to adopt µP to take the D2Z result — but the *values*
  (η̃=1.6e-2, α≈4e-4) are µP base LRs and do not transfer as raw numbers.
- "TPP" here counts **unique** tokens per parameter. SCMD's regime — few unique tokens, many steps —
  is unrepresented; the paper's variance-reduction argument depends on step count and the
  bias-reduction argument on distance from init, and under repetition the gradient noise between
  epochs is *correlated*, which the EMA model does not account for.
- Finding 5's memorisation result contradicts Biderman et al. (2023) by the authors' own admission;
  treat it as suggestive.
- No evaluation of a from-scratch encoder–decoder, no pointer head, no verified-pass@1-style
  downstream metric. Finding 6 says validation-loss trends hold on downstream evals, but those are
  standard multiple-choice NLP benchmarks.
