# abdin2024phi3 — Phi-3 Technical Report: A Highly Capable Language Model Locally on Your Phone

Marah Abdin, Jyoti Aneja, Hany Awadalla, et al. (Microsoft) · arXiv preprint, 2024 ·
arXiv:2404.14219 · fetched 2026-12-23 · `pdf/2404.14219.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, Practice** — phi-3-mini 3.8B on 3.3T tokens
  (**~870 tokens/param [d]**), phi-3-small/medium 7B/14B on 4.8T; and an explicit third regime name,
  the **"data optimal" regime**, set against "compute optimal" and "over-train", which is the
  closest the practice literature comes to the question a fixed-unique-data domain asks.

## Verified quotes

> "We introduce phi-3-mini, a 3.8 billion parameter language model trained on 3.3 trillion tokens" — Abstract

> "We also provide parameter-scaling results with a 7B, 14B models trained for 4.8T tokens, called
> phi3-small, phi-3-medium" — Abstract

> "Unlike prior works that train language models in either “compute optimal regime” [HBM+ 22] or
> “over-train regime”, we mainly focus on the quality of data for a given scale." — §2 (Data Optimal Regime)

> "trained on the same data for slightly more epochs (4.8T tokens total as for phi-3-small." — §2

> "perhaps indicating that our data mixture needs further work to be in the “data optimal regime”
> for 14B parameters model." — §2

> "Just like for “compute optimal regime”, we use the term “optimal” in an aspirational sense for
> “data optimal regime”." — §2, footnote 3

Derived ratios **[d]**: 3.3T / 3.8B ≈ 870; 4.8T / 7B ≈ 690; 4.8T / 14B ≈ 340.

## Caveats
- "Data optimal" is **aspirational** by the authors' own footnote — a data-curation stance, not a
  fitted law. No formula N(U) can be read from it.
- phi-3-medium is trained "for slightly more epochs" on the same data, so the corpus is repeated,
  but neither its unique size nor an epoch count is stated.
- Heavy synthetic and filtered data; the ratios are for a curated mixture, not raw web.
- Scale: 3.8B–14B (plus phi-3.5 MoE), decoder-only AR.
