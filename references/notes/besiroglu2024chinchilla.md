# besiroglu2024chinchilla — Chinchilla Scaling: A replication attempt

Tamay Besiroglu, Ege Erdil, Matthew Barnett, Josh You (Epoch AI) · arXiv preprint (v2, 2024-05-15)
· arXiv:2404.10102 · fetched 2026-12-23 · `pdf/2404.10102.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, the Chinchilla section** — the replication of
  `hoffmann2022chinchilla`'s Approach 3 (the parametric fit `L = E + A/N^α + B/D^β`) from data
  digitised off Chinchilla's Figure 4. The published Approach-3 constants imply ~70 tokens/parameter
  and contradict Approaches 1–2; the corrected fit implies **~20** (25.6 at the point estimate),
  consistent with Approaches 1–2 and with how Chinchilla was actually trained.
- **The ICML figure-1 headline rule** — this is the source that makes "20 tokens/parameter" the
  outcome of all three Chinchilla approaches rather than of two, and it gives the uncertainty band
  (4–40) at large compute.

## Verified quotes

> "However, we find that their reported estimates are inconsistent with their first two estimation
> methods, fail at fitting the extracted data, and report implausibly narrow confidence intervals"
> — Abstract

> "firstly, the optimizer used by Hoffmann et al. stopped before convergence due to a poor choice of
> loss scale, and secondly, the parameter estimates reported in the body of the paper (as opposed to
> the TeX source) are rounded in a way that results in substantial bias in the predictions of the
> scaling law" — Abstract

> "our re-derivation of the scaling law using the third approach yields results that are compatible
> with the findings from the first two estimation procedures described by Hoffmann et al." —
> Abstract

> "finds that this is sensitive to the quality of the data, and that a lower token-per-parameter
> ratio is optimal when training on a higher-quality data" — §1, summarising `bi2024deepseekllm`

> "our fitted model implies an optimal ratio of around 20 tokens per parameter, which is consistent
> with both how the Chinchilla model was trained and the findings from Approaches 1 and 2 in
> Hoffmann et al." — §3.3

> "our fitted model is consistent with a ratio of tokens to parameters between 4 and 40 at models
> train on 1e26 FLOP or more" — §4 Discussion (sic, "train")

> "Indeed, our point estimates imply that 25.6 tokens per parameters is optimal." — Appendix A.1

The ~70 tokens/parameter implied by Hoffmann et al.'s published constants is stated in §3.3
("approximately 70 tokens per parameter for optimal performance"), but the sentence is split across
the two-column layout in the text layer, so it is recorded here as transcribed rather than as a
checked quote.

**Fitted constants, transcribed from Table 1 (Eq. 3 vs Eq. 4; not checked quotes):**
- Replication: `L(N,D) = 1.8172 + 482.01/N^0.3478 + 2085.43/D^0.3658`; `a = β/(α+β) = 0.5126`;
  240 data points (five low-ratio outliers dropped).
- Hoffmann et al. (unrounded, from the TeX source): `E = 1.6934, A = 406.4, B = 410.7, α = 0.3392,
  β = 0.2849`; `a = 0.454`. Rounded values in the paper body: `E = 1.69, α = 0.34, β = 0.28`.
- Appendix A.1, outliers kept (Table 3): `E = 1.89, A = 463.3, B = 12530, α = 0.345, β = 0.452`,
  `a = 0.512`, 245 points.

**Derived [d] — the compute-optimal ratio from the replication fit.** With `C = 6ND`, minimising
`A/N^α + B/D^β` gives `N_opt = G·(C/6)^(β/(α+β))`, `D_opt = G^−1·(C/6)^(α/(α+β))`,
`G = (αA/(βB))^(1/(α+β))`. With Eq. (3): `a = 0.5126`, `b = 0.4874`, so `D/N = G^−2 (C/6)^(b−a)`
drifts only as `C^−0.025` — near-constant, and ≈20 over the plotted range per the paper's Figure 5.

## Caveats
- **Scale:** the same 70M–16B, 5B–500B-token MassiveText runs as Chinchilla, single-epoch AR; the
  replication works from digitised plot data (loss precision ~0.01 from the 256-step colour map), not
  from Hoffmann et al.'s raw logs.
- An Epoch AI preprint, not refereed. The authors report that Hoffmann et al. confirmed the
  optimiser-stopping explanation (§3.1; "Borgeaud (2024)" in §4).
- The 4–40 band is wide — an order of magnitude — and is the paper's own honest statement of how
  loosely Approach 3 pins the ratio. Figure 1's headline line inherits that width.
