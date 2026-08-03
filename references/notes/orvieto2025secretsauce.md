# orvieto2025secretsauce — In Search of Adam's Secret Sauce

Antonio Orvieto, Robert M. Gower
(ELLIS Institute Tübingen / MPI-IS · CCM, Flatiron Institute, Simons Foundation)
arXiv:2505.21829 · fetched 2026-08-03 · `pdf/2505.21829.pdf`

## Substantiates
- **whitepaper §8.1 `AdamW, β1 = 0.9, β2 = 0.95`** — the largest tuned sweep of Adam's *momentum
  parameters* found anywhere: ~10,000 A100-hours, 500+ runs at **160M** with confirmation at **410M**,
  with the learning rate re-tuned inside every `(β1, β2)` cell. It is the measurement the second
  pass's Finding 1 asked for and could only substitute rules for.
- **R4's matched baseline** — the same sweep is the reason a matched AR arm cannot inherit the
  diffusion arm's betas: the paper's own figure shows the optimal `β2` moving with `β1`, so "same
  optimiser settings" is not the same as "equally tuned".

## Verified quotes

Scale and protocol:

> "Training a total of 265 language models with 160M parameters with 3.2B SlimPajama-627B tokens,
> sequence length of 2048, batch size of 256." — Fig. 2 caption

> "To optimally tune hyperparameters (e.g. Figure 2), we performed a total of 582 full training
> runs." — Table 1 caption

The headline, and the recommendation:

> "our analysis reveals a compelling option that preserves near-optimal performance while allowing
> for new insightful reformulations: constraining the Adam momentum parameters to be equal" — Abstract

> "Given the breadth of our evaluation and the robustness of this finding, we recommend adopting
> [β1 = β2] as the default setting for Adam for training language models at similar data and
> parameter scales." — §1

The betas are coupled, not independent:

> "Takeaway 2: For each [β1], the optimal corresponding [β2] (after learning rate tuning) is similar.
> The higher [β1], the higher [β2] for optimal performance (optimal [βs] are correlated)." — Fig. 2
> caption

> "we observe a clear correlation: lower loss is associated with smaller differences between" [β1 and
> β2] — §3.2

> "should not be treated as independent operations" — §3.2

Robustness of the finding across the axis SCMD is extreme on:

> "We find our Takeaway 2 to be robust to batch size." — §3.2

> "even at batch size 128 and 512 the choice" [β1 = β2] "yields near-optimal performance" — §3.2

And the sentence that lands directly on SCMD's spec line:

> "Note that the standard setting (0.9, 0.95) is quite suboptimal here." — Fig. 5 caption (410M)

The paper's own scope limitation:

> "hyperparameters; the results are therefore sensitive to the choice of grid, and different grids
> may lead to different conclusions." — §Limitations

## Caveats
- **Decoder-only autoregressive LMs on SlimPajama, compute-optimal (Chinchilla) single-pass
  budgets.** No masked objective, no diffusion, no encoder–decoder, no repeated data. The `1/t`
  NELBO weight changes the gradient's scale and its per-step variance, which is exactly what the
  second-moment buffer is estimating — so the transfer is a hypothesis.
- **Batch sizes 128–512 sequences × 2048 tokens = 0.26M–1.05M tokens/step.** SCMD's step is
  `64 × 384 = 24,576` decoder positions, ~12,288 supervised in expectation — **21–86× smaller**.
  The "robust to batch size" claim is measured over a 4× window, not over the ~40× gap to SCMD.
  `marek2025smallbatch` (held) is the source that pushes further down and reaches the *opposite*
  prescription (raise `β2` as batch falls, to hold the token half-life fixed).
- The 410M confirmation is 44 runs, and the "(0.9, 0.95) is quite suboptimal" remark is read off one
  figure at one scale on one dataset.
- The equal-betas result is validated on **validation perplexity**, which `tay2022scale`,
  `lourie2025unreliable` and `zhao2026stilltransfer` (all held) each show can dissociate from a
  downstream metric — and R4 grades verified pass@1.

## What it settles for SCMD
**It converts the second pass's Finding 1 from a clash of two rules into a clash of one rule and one
measurement, and both say SCMD's `(0.9, 0.95)` pair is the wrong shape.**

- `ma2021warmup`'s `2/(1−β2)` rule says the pair `(warmup 2,000, β2 = 0.95)` is internally
  inconsistent by 50×.
- `marek2025smallbatch`'s token-half-life rule says a batch this small wants a *larger* `β2`
  (≈0.998), which would make warmup 2,000 correct.
- **This paper measures it and says: whatever `β2` you pick, put `β1` there too.** At 410M it names
  `(0.9, 0.95)` — SCMD's exact pair — as *quite suboptimal*.

The three do not contradict each other. The equal-betas prescription is about the *relation*; the
half-life rule is about the *level*. Composing them gives a defensible P4 re-pin of
`[S9.thresholds]`: **`β1 = β2`, with the common value chosen by holding the second-moment half-life
fixed in supervised tokens against the recipe the 0.95 was inherited from** — which lands near
`β1 = β2 ≈ 0.99`–`0.998` and leaves `warmup 2,000` where it is. The cheaper, equally coherent
alternative is `β1 = β2 = 0.95` with warmup cut to ~40–100 steps, which is what the closest-regime
run in the library (`chen2026augmentation`, 150M / 100 epochs) effectively does.

What is **not** defensible after this pass is leaving `(0.9, 0.95, warmup 2,000)` in place unremarked:
it is named suboptimal by a measurement at SCMD's parameter scale, and it is self-inconsistent by a
rule. **The commit that re-pins `[S9.thresholds]` should state which of the two coherent pairs it
takes and why**, and — per `choi2019comparisons` (held) — the matched AR arm must get the same
freedom, not the same numbers.
