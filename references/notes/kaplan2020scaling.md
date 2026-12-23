# kaplan2020scaling — Scaling Laws for Neural Language Models

Jared Kaplan, Sam McCandlish, Tom Henighan, Tom B. Brown, Benjamin Chess, Rewon Child, Scott Gray,
Alec Radford, Jeffrey Wu, Dario Amodei (OpenAI · Johns Hopkins) · arXiv preprint 2020 ·
arXiv:2001.08361 · fetched 2026-12-23 · `pdf/2001.08361.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, the theory section** — the original
  compute-optimal allocation, in which the optimal model grows much faster than the data
  (`N ∝ C^0.73`, `D ∝ C^0.27`), so the optimal tokens-per-parameter ratio *falls* with compute.
  This is the position Chinchilla overturned and `porian2024resolving` / `pearce2024reconciling`
  explain.
- **The ICML figure-1 model-size rule** — the only rule in this literature stated directly as a
  *data requirement for a given model under early stopping with repetition*: Eq. (4.4), the
  overfitting bound `D ≳ 5×10^3 · N^0.74`. Inverted, it gives a "largest model that does not
  overfit `U` tokens", which is a data-constrained (not compute-optimal) rule.

## Verified quotes

> "Convergence is inefficient: When working within a fixed compute budget C but without any other
> restrictions on the model size N or available data D, we attain optimal performance by training
> very large models and stopping significantly short of convergence" — §1.1 Summary

> "data requirements growing very slowly as D" — §1.1 Summary (the text continues `∼ C^0.27`, a
> formula pdftotext flattens; transcribed)

> "performance penalty depends predictably on the ratio N 0.74 /D, meaning that every time we
> increase the model size 8x, we only need to increase the data by roughly 5x to avoid a penalty" —
> §1.1 Summary

> "As the computational budget C increases, it should be spent primarily on larger models, without
> dramatic increases in training time or dataset size" — §1.2

> "N – the number of model parameters, excluding all vocabulary and positional embeddings" — §1.3
> Notation

> "With this relation, models smaller than 109 parameters can be trained with minimal overfitting on
> the 22B token WebText2 dataset, but our largest models will encounter some mild overfitting." — §4.2
> (pdftotext renders 10^9 as "109")

> "Note however that this does not typically represent maximally compute-efficient training. We
> should also emphasize that we have not optimized regularization (eg the dropout probability) while
> varying dataset and model size." — §4.2

> "It appears to imply that compute-efficient training will eventually run into a problem with
> overfitting, even if the training process never re-uses any data!" — §6.3

**Formulas, transcribed from the PDF (not checked quotes; pdftotext flattens superscripts):**
- Eq. (1.7)–(1.8) and Fig. 14: compute-efficient `N(C_min) ∝ C_min^0.73`; fitted
  `N = (1.3×10^9) · C_min^0.73` (C in PF-days, non-embedding); for fixed batch
  `N = (1.6×10^9) · C^0.88`. `B ∝ C_min^0.24`, `S ∝ C_min^0.03`.
- Eq. (6.6): `D ∝ N^0.74 ∝ C_min^0.54`; Eq. (6.7): single-epoch data use
  `D(C_min) ≈ 4×10^10 tokens · (C_min / PF-day)^0.26`.
- Eq. (4.4): `D ≳ (5×10^3) · N^0.74` "to avoid overfitting when training to within that threshold
  of convergence" (threshold = the ~0.02 seed variance in loss). Inverted **[d]**:
  `N_max(D) ≈ (D / 5000)^(1/0.74) = (D/5000)^1.351`. Check against the paper's own sentence: at
  `D = 2.29×10^10` (WebText2) this gives `N ≈ 9.5×10^8`, i.e. "smaller than 10^9" ✔.
- §1.3: `C ≈ 6NBS` non-embedding compute.
- Eq. (6.8): the predicted breakdown point `C* ~ 10^4 PF-days, N* ~ 10^12, D* ~ 10^12 tokens`.

## Caveats
- **Scale:** models 768 to 1.5B non-embedding parameters, datasets 22M to 23B tokens of WebText2
  (§2), decoder-only AR English. SCMD's 47.7M sits inside the model range; Lean is not WebText.
- **`N` excludes embeddings.** `pearce2024reconciling` shows this exclusion, at this small scale, is
  the main reason `0.73` disagrees with Chinchilla's `0.5`; `porian2024resolving` adds the head
  FLOPs, warmup length and per-size optimiser tuning. Any ratio taken from this paper is in
  non-embedding parameters and must not be mixed with total-parameter ratios.
- **The compute-optimal exponents are superseded** for allocation purposes. What survives for a
  data-constrained figure is Eq. (4.4), which is about overfitting under early stopping on a fixed
  dataset — but it was fitted with dropout *untuned* (quoted above) and with fixed hyperparameters
  across sizes, both of which `porian2024resolving` shows bias small-scale fits.
- Eq. (4.4)'s threshold is a loss-gap of ~0.02 nats (seed noise), not a downstream metric.
