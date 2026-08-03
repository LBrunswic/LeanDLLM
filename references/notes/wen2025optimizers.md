# wen2025optimizers — Fantastic Pretraining Optimizers and Where to Find Them

Kaiyue Wen, David Hall, Tengyu Ma, Percy Liang (Stanford University)
arXiv:2509.02046 · fetched 2026-08-03 · `pdf/2509.02046.pdf`

## Substantiates
- **whitepaper §8.1, `AdamW fused`, `peak LR 6e-4`** — an eleven-optimizer benchmark whose *smallest*
  scale (130M) is the closest published rigorous sweep to SCMD's 47M/145M, and whose headline
  negative result is that the standard AdamW baseline — **specifically `peak LR 6e-4` from the GPT-3
  recipe** — is under-tuned by up to 2×.
- **§8.1, the whole HP block** — Table 4 names which AdamW hyperparameters must be **re-tuned when
  scale changes**, which is exactly SCMD's pilot→main question.
- **R4 (matched AR baseline)** — its methodology section is the cleanest statement of what makes an
  optimiser/architecture comparison *fair*, and SCMD's kill gate is a comparison.

## Verified quotes

> "AdamW has long been the dominant optimizer in language model pretraining, despite numerous claims
> that alternative optimizers offer 1.4 to 2× speedup. We posit that two methodological shortcomings
> have obscured fair comparisons and hindered practical adoption: (i) unequal hyperparameter tuning
> and (ii) limited or misleading evaluation setups." — Abstract

> "For instance, a single tweak to the learning-rate schedule with peak learning rate 6e-4 in the
> GPT-3 recipe Brown et al. [2020] can produce nearly a 2× speedup (Figure 1, left)." — §3.2

**SCMD's pilot peak LR is 6e-4.** Figure 1 (top left) is literally labelled `AdamW w/ lr 6e-4`
against `AdamW w/ lr 8e-3` on **130M models** — a 13× higher LR, with the caption

> "The commonly used AdamW baseline for optimizer design is under-tuned. Up to a 2× speedup is
> achievable by tuning a single hyperparameter (learning rate) in the GPT-3 recipe Brown et al.
> [2020] for a 100M model" — Fig. 1 caption

> "we conduct more extensive sweeps over learning rates on our 520M scales experiments and generally
> find higher values (4e-3 to 8e-3) compared to their choices (1e-3 to 2e-3), which are transferred
> from smaller scale and for some optimizers are not tuned" — §2

**4e-3 to 8e-3 at 520M.** SCMD specifies 3e-4 at 145M — an order of magnitude lower than what a
careful sweep finds at 3.5× the size, in the direction where the optimum is usually *higher*.

> "Optimizer Scaling-Sensitive Hyperparameters AdamW Nesterov AdamW Lion Adam-mini Cautious Mars
> Scion Muon Soap Kron learning rate, warmup, weight decay, batch size learning rate, warmup learning
> rate, beta2 learning rate, weight decay, warmup learning rate, batch size learning rate, warmup,
> beta1 learning rate, beta1, # decay steps in WSD Hu et al. [2024] learning rate learning rate,
> warmup, block size learning rate" — Table 4

Reading the first row: **AdamW's scaling-sensitive HPs are learning rate, warmup, weight decay and
batch size** — the four SCMD has fixed by convention, and the four this lane's other papers
independently flag.

> "we find that all the fastest optimizers such as Muon and Soap, use matrices as preconditioners —
> multiplying gradients with matrices rather than entry-wise scalars. However, the speedup of
> matrix-based optimizers is inversely proportional to model scale, decreasing from 1.4× over AdamW
> for 0.1B parameter models to merely 1.1× for 1.2B parameter models." — Abstract

**1.4× at 0.1B is the number that matters for SCMD**, whose pilot (47M) is below and whose main
(145M) is just above that point, on a single 24 GB card where 2.4 days is the budget. A 1.4× wall-clock speedup is 17 hours off the main
run. Muon adds a Newton–Schulz iteration on matrix parameters and keeps only first-order momentum
for them, so its optimiser-state memory is *lower* than AdamW's.

> "Last: Experiment with 300M 16× Chinchilla setting, Soap outperforms Muon when data-to-model ratio
> further increases." — Fig. 4 caption

The high-data-to-model-ratio corner is SCMD's regime by a very wide margin, and it is the one place
this benchmark says **Soap**, not Muon, wins — at the cost of substantially more optimiser memory,
which on a 24 GB card is not free.

> "Typical optimizer experiments in 1× Chinchilla optimal regimes raise concerns about a new
> optimizer's effectiveness in high data-to-model ratio. To address this, we benchmark the optimizers
> in four distinct data-to-model ratios (1×, 2×, 4× and 8× the Chinchilla optimal regime)" — §1

> "even conceptually similar optimizers may correspond to very different optimal hyperparameters." —
> Fig. 1 caption

> "many claimed speedups stem from insufficient hyperparameter tuning, as fair sweeps eliminate most
> of the apparent advantages; (ii) comparisons based on early or inconsistent evaluation can be
> misleading, since optimizer rankings often change over the full training trajectory; and (iii) even
> the best-performing alternatives provide only modest speedups, which further diminish with model
> scale" — §5

> "rankings between two optimizers can flip during training due to learning rate decay" — Abstract

**Directly load-bearing for R4.** SCMD's kill gate compares a diffusion model against a matched AR
baseline. If the two arms share a hyperparameter block tuned for one of them, the comparison is the
exact failure mode this paper documents — and *the ranking can flip at the decay phase*, so an
early-checkpoint verdict is not a verdict.

> "we model the optimal value for each scaling-sensitive hyperparameter h as: h(N, D) = α N −A D−B +
> β, where A, B, α, and β are learned coefficients." — §3.3

> "we observe that our predicted hyperparameters yield a final loss within 3e-3 of the optimal
> configuration" — §3.3

The functional form worth borrowing: optimal HPs are a power law in **both** N and D. SCMD's D
(unique tokens) is fixed and tiny while its *processed* tokens are large; which one enters is
undetermined by this paper.

> "This benchmarking study has the limitation that it does we haven't scaled to models larger than
> 1.2B parameters." — §5

## Caveats
- **Decoder-only autoregressive Llama-style models on C4/EN + web text, 130M–1.2B, single pass at
  1×–16× Chinchilla.** SCMD is a 47M/145M encoder–decoder masked-diffusion model with a pointer head,
  and its *unique* data-to-model ratio is far below 1× Chinchilla while its *processed* ratio is far
  above. Neither axis of this study covers repetition.
- Muon's speedup is measured on matrix parameters and the authors tune embedding LR separately.
  SCMD's parameter budget is unusually embedding-heavy (16,384 or 32,768 vocab tied at d_model 512 /
  768), so Muon's matrix-only preconditioning covers a smaller fraction of SCMD's parameters than of
  a 1.2B Llama's, and the 1.4× is an upper bound.
- The 2× "under-tuned baseline" figure is for the **GPT-3 recipe at 100M–130M on web text**. It is
  evidence that 6e-4 is a *convention* rather than an optimum, not evidence that 8e-3 is right for
  SCMD. The `1/t`-weighted NELBO has a different gradient scale from cross-entropy, so SCMD's optimum
  must be swept, not copied.
- All evaluations are validation loss plus standard multiple-choice benchmarks. Table 5 notes the
  1.2B speedups "no longer lead to downstream improvements" — a warning that loss-level optimiser
  gains need not reach a downstream metric, which is what R4 is.
