# shen2024powerscheduler — Power Scheduler: A Batch Size and Token Number Agnostic Learning Rate Scheduler

Yikang Shen, Matthew Stallone, Mayank Mishra, Gaoyuan Zhang, Shawn Tan, Aditya Prasad,
Adriana Meza Soria, David D. Cox, Rameswar Panda
(IBM Research)
arXiv:2408.13359 · fetched 2026-08-03 · `pdf/2408.13359.pdf`

## Substantiates
- **whitepaper §8.1 `cosine peak 6e-4 / 3e-4 → 3e-5`** — the correction to the story the library
  currently tells about WSD. `hagele2024cooldown` and `hu2024minicpm` (both held) present WSD as the
  schedule that frees you from committing to a step count; this paper measures that **the optimal
  peak LR under WSD is still a function of the token count**, so WSD moves the commitment rather than
  removing it.
- **whitepaper §8.1 `effective batch 64`** — it fits `η_opt` jointly against batch size and token
  count, and the fitted relation is a second, independent estimate to put beside `li2025steplaw`'s
  (held).

## Verified quotes

The problem with cosine, stated the same way `ibrahim2024continual` states it:

> "the cosine scheduler requires pre-defined training step counts to achieve the optimal loss. This
> results in two main drawbacks: 1) the intermediate training checkpoints are suboptimal, 2) continual
> training of an existing language model becomes complicated." — §1

The correction to WSD, which is the reason this entry exists:

> "However, is WSD really agnostic to token count? In our experiments, we found that although the
> WSD scheduler could, in theory, continue in the stable phase forever, the optimal learning rates
> are different for different amounts of training tokens." — §1

> "Thus, the WSD scheduler still faces the same issue as the cosine scheduler: the intermediate and
> continual training checkpoints are suboptimal if the number of tokens is too different from the
> original plan." — §1

µP does not rescue it either:

> "our extensive experiments show that" [µTransfer] "does not provide direct zero-shot learning rate
> transferability across the numbers of tokens and batch sizes for the WSD optimizer." — §1

The fitted relation, over thousands of small runs:

> "Hypothesis 2 The Learning rate to batch size ratio" [γ] "has a power-law correlation with T" — §3

> "After aggregating the results from three sizes, we get the following correlation" — §3

i.e. `γ = 4.6 · T^(−0.51)` and `η_opt = β · a · T^b` with `γ = η_opt / β`, `β` the batch size in
sequences and `T` the token count — §3, Eq. (4)–(6).

> "Furthermore, our experiment confirms the zero-shot transferability across model sizes, different
> model sizes share very similar coefficients." — §1

The proposed fix, which is the operationally interesting part:

> "Like the constant learning rate, the power learning rate also does not require specifying the
> number of training steps or total" … "training tokens beforehand, since the learning rate only
> depends on the current number of training tokens." — §4

## Caveats
- **Dense and MoE decoder-only transformers on standard web corpora, single pass**, sizes up to 3B.
  Autoregressive throughout; no masked objective, no diffusion, no repeated data.
- **`T` is the number of *training* tokens in a single-pass fit.** SCMD processes 3.16B tokens over
  100 epochs of a 31.6M-token corpus, and nothing in the paper says which reading `T` takes — the
  same ambiguity `li2025steplaw`'s note already flags, and here it moves `γ` by
  `(100)^0.51 ≈ 10.4×` **[d]**.
- The whole fit is made **under µP**, whose per-layer LR scaling SCMD does not use. The paper says so
  explicitly: the transferability claim is *"when using µP"*.
- The batch-size term enters as `η_opt ∝ β` — a **linear** scaling rule, which is the large-batch
  regime; SCMD is at 64 examples, well below the batch sizes fitted, where the linear rule is known
  to over-predict.
- No head-to-head against a cosine schedule at a *fixed, known* token budget — which is SCMD's actual
  situation. The Power scheduler's advantage is defined against not knowing the budget.

## What it settles for SCMD
**It removes the free lunch from the schedule decision, and it does so on the axis P4 would otherwise
have used to justify switching.** The second pass's Finding 6 named an operational tiebreaker for
WSD/constant-then-anneal: it does not commit to 284,800 steps, its pre-anneal checkpoint is reusable,
and on a machine that has been crash-looping that flexibility is worth more than a fraction of a nat.
This paper says the flexibility is **partial**: the *shape* is reusable but the *peak* is not, so a
WSD run whose stable phase is extended past its planned token count is running at the wrong learning
rate, in the same way a truncated cosine is.

Two consequences for P4:

1. **If SCMD adopts WSD for its restart-friendliness, it must re-pin the peak LR against the token
   count it actually intends to run**, and record that a later extension invalidates the peak. Writing
   "WSD, so the step count does not matter" would be repeating the claim this paper refutes.
2. **`γ = 4.6 · T^(−0.51)` is a second, independent LR estimate to sanity-check `li2025steplaw`'s
   against.** Both are single-pass AR fits and both are extrapolations to SCMD; if they disagree by
   more than an order of magnitude at SCMD's point, that disagreement is itself the finding, and the
   honest response is the coarse per-arm LR sweep `choi2019comparisons` (held) demands for R4 anyway
   — not a third formula.

The Power scheduler itself is **not** recommended for SCMD: its selling point is not needing to know
the budget, SCMD knows its budget, and adopting an unusual schedule adds a confound to R4's matched
comparison for no measured gain in SCMD's cell.
