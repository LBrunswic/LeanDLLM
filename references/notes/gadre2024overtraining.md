# gadre2024overtraining — Language models scale reliably with over-training and on downstream tasks

Samir Yitzhak Gadre, Georgios Smyrnis, Vaishaal Shankar, et al., with Yair Carmon, Achal Dave,
Reinhard Heckel, Niklas Muennighoff, Ludwig Schmidt (equal advising) — Columbia · TRI · UT Austin ·
Apple · UW · Jülich · LAION · AI2 · Stanford · TAU · TUM · Contextual AI
arXiv preprint (v2, 2024-06-14) · arXiv:2403.08540 · fetched 2026-12-23 · `pdf/2403.08540.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md` — the over-trained regime as a scaling law.**
  Defines the *token multiplier* `M = D/N` (training tokens per parameter), measures `M` from 20 to
  640, and shows the compute exponent does not change with `M` — only the offset does. This is what
  licenses treating "tokens per parameter" as a single dial with a predictable loss cost.
- Corroborates `hoffmann2022chinchilla`'s ~20 tokens/param as near compute-optimal in an independent
  testbed (OpenLM / RedPajama).

## Verified quotes

> "scaling is usually studied in the compute-optimal training regime (i.e., “Chinchilla optimal”
> regime). In contrast, models are often over-trained to reduce inference costs." — Abstract

> "we create a testbed of 104 models with 0.011B to 6.9B parameters trained with various numbers of
> tokens on three data distributions." — Abstract

> "This enables us to predict the validation loss of a 1.4B parameter, 900B token run (i.e., 32×
> over-trained) and a 6.9B parameter, 138B token run (i.e., a compute-optimal run)—each from
> experiments that take 300× less compute." — Abstract

> "We define a token multiplier M = D/N as the ratio of training tokens to model parameters for
> notational convenience." — §2.1

> "We define over-training as the practice of allocating compute sub-optimally, so smaller models
> train on a disproportionately large number of tokens" — §2.1

> "We train four model configurations with parameter counts between 0.011B and 0.411B for token
> multipliers M between 20 and 640, where M = 20 points lie roughly on the compute-optimal frontier,
> and larger M corresponds to more over-training." — §2.2

> "We find that as one increases the ratio of tokens to parameters, corresponding to more
> over-training, the scaling exponent η remains about the same, while the scalar λ changes." — §1

> "We train on 20 tokens per parameter (M = 20), which, in early experiments, gives models near the
> compute-optimal frontier. This is similar to findings in Hoffmann et al. [45]’s Table 3, which
> suggests that M = 20 is near-optimal for the Chinchilla experimental setup." — §3

> "Below N = 1.4B, empty squares correspond to runs that were not possible due to the limited
> dataset size for single epoch training." — Figure 5

**The fitted form (Eq. 4), transcribed from §2.2 — a formula, not a checked quote:**
`L(C, M) = E + (a·M^η + b·M^(−η)) · C^(−η)`, with `C = 6ND`, `M = D/N`, `η = α/2`, obtained from
Chinchilla's `L(N, D) = E + A·N^(−α) + B·D^(−β)` under the assumption `α = β`. The multiplier enters
only through the offset `a·M^η + b·M^(−η)`, minimised at `M* = (b/a)^(1/(2η))`.

The 1.4B/900B run is `M ≈ 643` and the 6.9B/138B run is `M = 20` **[d]** (900/1.4; 138/6.9).

## Caveats
- **Single epoch throughout** — the Figure 5 caption is explicit that the largest multipliers at
  small N were limited by "dataset size for single epoch training". `M` here counts *unique* tokens;
  it says nothing about repetition.
- Figure 1's caption writes "M = N/D, which is the ratio of training tokens D to parameters N" — the
  symbols are swapped relative to its own words and to §2.1's `M = D/N`; §2.1 is the definition.
- Publication venue beyond arXiv not verified from the archived copy (v2 carries no venue line).
- **Scale:** decoder-only AR, 0.011B–6.9B, RedPajama / C4 / RefinedWeb. Natural language and web
  code, not formal mathematics.
