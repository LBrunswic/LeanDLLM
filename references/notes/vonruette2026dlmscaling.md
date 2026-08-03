# vonruette2026dlmscaling — Scaling Behavior of Discrete Diffusion Language Models

(anonymous on the archived camera-ready title page; released as `dvruette/gidd-easydel`)
ICLR 2026 · arXiv:2512.10858 · fetched 2026-08-03 · `pdf/2512.10858.pdf`

## Substantiates
- **§2.3 / §5.4 and R4.** The second independent diffusion scaling law after `ni2025smdm`, fitted
  with the batch size and learning rate *tuned per point* rather than fixed — and its headline
  methodological finding is that fixing them, as prior work did, is what made the earlier gap look
  the way it did.

## Verified quotes

> "Prior work has suggested that MDMs are less efficient to train, requiring 16× more compute in a
> compute-optimal setting to match the training loss of ALMs (Nie et al., 2025a)." — §1

> "prior work on scaling MDMs (Nie et al., 2025a) makes some potentially undesirable design choices,
> such as assuming that the training loss can approach zero given infinite compute as well as fixing
> the learning rate and batch size to a constant value." — §1

**This is a direct methodological criticism of the 16× figure.** SCMD should treat 16× as an upper
bound on the penalty, not a measurement.

> "Instead of fixing the batch size to a constant value, as is often done in prior work on scaling
> laws, we find it to be a crucial hyperparameter with an optimal value depending on the training
> token budget. Thus, it requires careful tuning at each scale" — §1

> "We also find that the optimal values for batch size and learning rate are remarkably predictable,
> with the optimal batch size being a function of dataset size, optimal learning rate being a
> function of (optimal) batch size, and both being largely independent of model size and noise type."
> — §1

**Direct hit on SCMD's §8.1**, which fixes effective batch at **64 examples** for both tiers and
sets peak LR by tier (6e-4 / 3e-4). This paper says the optimal batch size is a function of the
*dataset* size and the LR then follows from the batch size — the opposite dependency to the one
SCMD's table encodes.

> "Sweeping the learning rate across batch and model sizes reveals the clear existence of a compute-
> and token-optimal batch size that scales almost linearly in the number of" training tokens — §3

The fitted compute-optimal exponents (Table, §4) are `M* ∝ C^0.53–0.59` and `D* ∝ C^0.41–0.47`
across noise types, with `L* ∝ C^-0.050` — i.e. a **parameter-heavier** allocation than Chinchilla's
0.50/0.50, and the *opposite* direction from `ni2025quokka`'s "smaller models, larger corpora". Two
diffusion scaling laws published within two months disagree about the sign of the allocation shift.

> "all noise types approximately converge in the compute-constrained settings (left) while uniform
> diffusion out-scales other noise types in token-constrained settings (right)." — Figure 4

> "We find that all examined DLM variants scale comparatively in compute-bound settings, with uniform
> diffusion scaling most favorably in token-bound environments." — §5

**SCMD is token-bound**, and this is the paper's one clear recommendation for that regime: it is not
masked diffusion. SCMD's absorbing-state MDLM formulation is what `ni2025quokka` §5.1 prefers at
scale and what this paper says is *not* the best choice under a token constraint. The two disagree,
which is worth recording rather than resolving.

> "Despite uniform diffusion performing subpar to masked diffusion at small scales, a shrinking
> likelihood gap along with more a parameter-heavy compute-optimal scaling law supports the
> hypothesis that uniform diffusion imposes less of an inductive bias on the generative process and
> needs more capacity to model the data effectively." — §5

**"subpar at small scales" is SCMD's scale**, so the disagreement above probably resolves in SCMD's
favour — but by the paper's own argument, not by its headline.

> "going from autoregression to masking to uniform diffusion imposes progressively less structure on
> the generative process and therefore provides less inductive bias, suggesting that a more expressive
> model is required to learn the task effectively." — §1

## Caveats
- Scale is 100M–10B parameters at `1e19`–`1e22` FLOPs. SCMD is `~9e17` FLOPs at 47M — **two orders
  of magnitude below** the smallest fitted point, and the paper's own "subpar at small scales"
  caveat says the ranking inverts there.
- Single-epoch web-text scaling. Nothing about data repetition; the "token-bound" axis is about
  *total* tokens, not about repeating a small corpus.
- Uses CompleteP (a µP variant), Squared ReLU MLPs and per-point LR sweeps — a training setup SCMD
  does not have. The scaling exponents are conditional on that tuning, which is the paper's point.
- The archived camera-ready title page carries **no author list** (double-blind formatting retained);
  the GitHub link `dvruette/gidd-easydel` attributes it to the GIDD authors (von Rütte et al.). The
  key here follows that attribution and **should be checked against the published ICLR listing
  before it enters `scmd.bib`.**
- Loss is the negative ELBO for diffusion and exact NLL for AR — the same non-comparability
  `xu2026dataconstrained` flags.
