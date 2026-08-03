# wagstaff2019limitations — On the Limitations of Representing Functions on Sets

Edward Wagstaff, Fabian B. Fuchs, Martin Engelcke, Ingmar Posner, Michael Osborne
(Applied AI Lab / Machine Learning Research Group, University of Oxford)
ICML 2019 · arXiv:1901.09006 · fetched 2026-08-03 · `pdf/1901.09006.pdf`

## Substantiates
- **whitepaper §5.1 — the bound on the Deep Sets argument SCMD's invariance claim rests on.**
  `zaheer2017deepsets` (Tier B) is cited for "permutation invariance is structural"; this paper is
  the correction to its central theorem, and it is the one that decides whether a *latent-bottleneck*
  premise encoder is admissible.
- **§5.2 — the option `jaegle2022perceiverio` and `hofstatter2023fidlight` put on the table.**
  Compressing 5,248 encoder positions into a small latent array is the obvious answer to question
  (c); this paper says how small it may be, and the answer is a function of `K`, not of `Lp`.

## Verified quotes

> "Recent work on the representation of functions on sets has considered the use of summation in a
> latent space to enforce permutation invariance. In particular, it has been conjectured that the
> dimension of this latent space may remain fixed as the cardinality of the sets under consideration
> increases. However, we demonstrate that the analysis leading to this conjecture requires mappings
> which are highly discontinuous and argue that this is only of limited practical use." — abstract

> "Practical universal function representation for set inputs can only be achieved with a latent
> dimension at least the size of the maximum number of input elements." — abstract

> "1. A latent dimensionality of M is sufficient for representing all continuous permutation-invariant
> functions on sets of size" [≤ M] ". 2. To guarantee that all continuous permutation-invariant
> functions can be represented for sets of size" [≤ M] ", a latent dimensionality of at least M is
> necessary." — §4

> "Restated in more practical terms, this implies that for a sum-decomposition-based model to be
> capable of representing arbitrary continuous functions on sets of size M , the latent space in
> which the summation happens must be chosen to have dimension at least M ." — §4

**`M = 64` for SCMD.** The bound is on the *width of the pooling bottleneck*, and it scales with the
number of set elements, not with their content.

## What this does and does not bind in SCMD

**It does not bind the current architecture, and that is worth saying plainly.** SCMD's decoder
cross-attends over all `K × Lp = 5,248` encoder positions. There is no summation into a
fixed-dimensional latent, so there is no bottleneck for Theorem 4.1 to constrain — the premise
representation is never compressed below `64 × 80 × d`. **The Deep Sets citation in §5.1 is doing
*symmetry* work, not *capacity* work, and this paper is the reason to be explicit about the
difference**: `zaheer2017deepsets` justifies the invariance, not the sufficiency, and its
sufficiency theorem is the one being corrected here.

**It binds every compression option §5.2 is holding open, and it binds them at `K`:**

- **A Perceiver-style latent array (`jaegle2022perceiverio`)** with `L` latents pooling 64 premises
  needs `L ≥ 64` for guaranteed universal representation of set functions over the slot set. A
  32-latent bottleneck is provably lossy for *some* continuous set function; whether it is lossy for
  *premise selection* is empirical, but the guarantee is gone.
- **FiD-Light's first-`k`-vectors-per-item compression (`hofstatter2023fidlight`)** compresses within
  a slot, not across slots, so this bound does not apply to it. That asymmetry is useful: **the
  within-slot direction is the cheap one to compress and the across-slot direction is the expensive
  one**, which is the opposite of where the tokens are (5,248 = 64 × 80, and it is `Lp` that grew).
- **The pointer head is not affected.** It produces `K = 64` logits from per-slot representations
  directly; nothing is summed.

### The empirical half, which softens the bound

> "As the set size increases, so does the latent dimension at the critical point." — §4.2

> "Figure 3(b) shows the critical points as a function of the input size, indicating a roughly linear
> relationship between the two. Note that the critical points occur at N < M . This can be explained
> by the fact that the models do not learn an algorithmic solution for computing the median, but
> rather to estimate it given samples drawn from the specific input distribution seen during
> training." — §4.2

**In practice the required latent dimension grows linearly with set size but sits *below* `M`,
because a trained model only has to represent the functions its data distribution contains.** For
SCMD that is the honest reading: a `< 64` bottleneck is not ruled out by measurement, only by the
worst-case guarantee. But the scaling is linear in `K`, so any bottleneck design must be re-sized if
`K` ever moves — which is the same structural point GAP-M2-012 makes about a tier mixture specified
as a fraction of `K`.

## Caveats
- **Pure theory plus a toy experiment** (median estimation over sets of scalars, MLP `φ`/`ρ`,
  500 seeds per point). No language model, no transformer, no attention anywhere in the paper.
- The theorems are about **sum- and max-decomposition** — the Deep Sets form. Attention-based set
  encoders (`lee2019settransformer`, Perceiver) are not sum-decompositions in the strict sense, and
  the paper's Appendix B.6 extends only to max-decomposition. Applying the bound to a latent-array
  cross-attention is an *analogy*, and the note flags it as one.
- The necessity result is a worst-case statement: it exhibits *some* continuous permutation-invariant
  function that fails, not a claim about typical functions.
- Set elements here are scalars (`f : R^M → R`). SCMD's elements are 80-token sequences in `R^d`,
  which changes nothing about the counting argument but makes the "latent dimension" comparison a
  loose one.
