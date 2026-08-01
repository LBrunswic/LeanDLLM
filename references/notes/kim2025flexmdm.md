# kim2025flexmdm — Any-Order Flexible Length Masked Diffusion

Jaeyeon Kim, Lee Cheuk-Kit, Carles Domingo-Enrich, Yilun Du, Sham Kakade, Timothy Ngotiaoco, Sitan Chen, Michael Albergo
arXiv:2509.01025 · fetched 2026-08-01 · `pdf/2509.01025.pdf`

## Substantiates
- **whitepaper §10 R6 — "Long-proof tail excluded", which currently has no citation.** R6's detection
  is the p99 proof length against `Ly = 384` and its action is *"block diffusion at scale-up; report
  the excluded <1%"*. This paper is the other path: keep single-block diffusion and make the length
  itself variable, via token insertion.
- **§5.2 and §6 — the fixed-`Ly` decision.** S5 measured the excluded tail at **0.5814%** (ms32k) and
  **0.6901%** (ms16k) **[m]**, so R6 holds at pilot scale. This is what to reach for if it stops
  holding, and it is a cheaper answer than `arriola2025blockdiffusion` because it does not
  reintroduce cross-block left-to-right dependence.

## Verified quotes
> "non-causal tasks. However, a crucial limitation is that they do not support token insertions and
> are thus limited to fixed-length generations. To this end, we introduce" — §1

> "variable length and (2) insert new tokens during generation (Figure 1, left). Both capabilities are" — §1

> "Beyond learning the usual unmasking posterior–the distribution of a clean token at masked
> positions–we introduce an insertion expectation: the expected number of tokens" — §1

The reported results: competitive perplexity against fixed-length models, better length-distribution
handling, ~60% over baseline on a planning task, and a successful adaptation of a pretrained 8B model
with gains on maths and code.

## Caveats
- **R6 is not currently binding, so this is a contingency and should be filed as one.** The measured
  tail is 0.58–0.69% against R6's "<1%", so `Ly = 384` stands for the pilot. Adopting insertion now
  would be solving a problem the measurement says the project does not have.
- **It changes the objective, not just the sampler.** The insertion expectation is an extra learned
  quantity, so this is not a drop-in at S10 — unlike `wang2025remdm`, which is sampler-side. Any
  adoption is an S9/S10 architecture decision with its own parameter count, and §5.4's params column
  would move.
- **The interaction with a pointer head is unexamined.** SCMD's output space is `V + K_max` with
  pointer slots indexed by position in `BASE`. Inserting tokens mid-sequence renumbers positions in
  the *proof*, which is harmless, but nothing here has been tried with a copy/pointer mechanism.
  Not in §10's risk table.
