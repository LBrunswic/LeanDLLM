# grattafiori2024llama3 — The Llama 3 Herd of Models

Llama Team, AI @ Meta (Aaron Grattafiori, Abhimanyu Dubey, et al.)
arXiv preprint (v3, 2024-11-23) · arXiv:2407.21783 · fetched 2026-12-23 · `pdf/2407.21783.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md` — both halves of the review.** (1) A 2024
  frontier lab's *own* compute-optimal fit, which lands at **~41 tokens per parameter** at its
  flagship budget — twice Chinchilla's 20 — and (2) the explicit statement that the smaller models
  are trained "much longer than is compute-optimal" for inference reasons.

## Verified quotes

> "We pre-train Llama 3 on a corpus of about 15T multilingual tokens, compared to 1.8T tokens for
> Llama 2." — §1

> "our flagship language model was pre-trained using 3.8 × 1025 FLOPs, almost 50× more than the
> largest version of Llama 2. Specifically, we pre-trained a flagship model with 405B trainable
> parameters on 15.6T text tokens." — §1 (pdftotext flattens 10^25 to "1025")

> "While our scaling laws suggest our flagship model is an approximately compute-optimal size for our
> training budget, we also train our smaller models for much longer than is compute-optimal. The
> resulting models perform better than compute-optimal models at the same inference budget." — §1

> "At each compute budget, we pre-train models ranging in size between 40M and 16B parameters, using
> a subset of model sizes at each compute budget." — §3.2.1

> "Extrapolation of the resulting scaling law to 3.8 × 1025 FLOPs suggests training a 402B parameter
> model on 16.55T tokens." — §3.2.1

> "This implies that performance of the flagship model is relatively robust to small changes in the
> trade-off between model size and training tokens." — §3.2.1

> "Our final data mix contains roughly 50% of tokens corresponding to general knowledge, 25% of
> mathematical and reasoning tokens, 17% code tokens, and 8% multilingual tokens." — §3.1.2

**Fit, transcribed from §3.2.1 (formula, not a checked quote):** optimal training tokens
`D*(C) = A·C^α` with `(α, A) = (0.53, 0.29)` (Figure 3's legend: 0.537, 0.299). Note the paper
writes the token count as `N*(C)`, i.e. its `N` is tokens, not parameters.

**Derived [d]:** compute-optimal ratio at the flagship budget = 16.55T / 402B ≈ **41.2** tokens/param;
the trained flagship = 15.6T / 405B ≈ **38.5**. Since `α = 0.53 > 0.5`, the fitted optimal ratio
grows slowly with compute (`D*/N* ∝ C^(2α−1) = C^0.06`).

**The 8B's token count is not stated in the paper.** The paper gives "a corpus of about 15T
multilingual tokens" and that smaller models were trained "much longer than is compute-optimal", but
no per-model token table for the 8B or 70B. Meta's model card states "15T+" for all Llama 3 sizes;
that is a model-card figure, not verified against this paper. At 15T, the 8B is ~1,875 tokens/param
**[d, unverified input]**.

## Caveats
- The scaling-law fit is on the authors' own data mix with downstream-NLL-calibrated loss; the
  ~41:1 ratio is a property of that data and that compute range (6e18–1e22 FLOPs extrapolated to
  3.8e25), not a universal constant.
- **Scale:** decoder-only AR, 8B–405B (scaling-law runs 40M–16B), natural language + code + maths.
  No formal-mathematics pretraining figure is given.
