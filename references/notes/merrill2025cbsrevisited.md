# merrill2025cbsrevisited — Critical Batch Size Revisited: A Simple Empirical Approach to Large-Batch Language Model Training

William Merrill, Shane Arora, Dirk Groeneveld, Hannaneh Hajishirzi (NYU · AI2 · UW)
arXiv:2505.23971v3 (5 Nov 2025) · fetched 2026-09-18 · `pdf/2505.23971.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 4. The direct challenge to the estimator P17's
Phase 0 used to admit its batch arm, and the one paper found that measures how critical batch size
moves THROUGH training.)*

## Substantiates

- **It puts a caveat on P17's own admission rule.** Phase 0 measured `B_simple` 775–2326 examples
  against a batch of 64 and admitted `batch_x4_malladi` on the `B_simple >= 4 x 64` trigger; that
  trigger is `mccandlish2018noisescale`'s gradient-noise-scale proxy. This paper says strong
  assumptions are required to justify gradient noise as a proxy for CBS and that it is unclear
  whether the approach should be trusted — so the arm is admitted by an estimator whose validity is
  contested, which is worth recording before the arm runs rather than after.
- **It says CBS is a function of TRAINING TIME, not a constant** — near zero at initialisation,
  rising fast, then plateauing. That bears directly on Phase 0's reading: `B_simple` was measured at
  two checkpoints of one run (epoch 9 and epoch 49) and differs between them, and this is the
  literature that says such a difference is the expected shape rather than estimator noise.
- **Its constructive conclusion is a lever SCMD has never used**: batch-size warmup — start small and
  raise the batch as CBS grows — reaching slightly better loss with 43% fewer gradient steps on OLMo
  1B. Read against `jastrzebski2018three`'s "learning rate schedules can be replaced with batch size
  schedules", that is the same intervention as a schedule change, on the axis Phase 0 already
  measured headroom on.
- Complements `zhang2024criticalbatch` (already in the library), whose fitted law puts SCMD's 47M
  pilot's critical batch near 570 sequences against a shipped effective batch of 64.

## Verified quotes

> "While their method has been adopted in practice, e.g., when training GPT-3, strong assumptions are
> required to justify gradient noise as a proxy for the CBS, which makes it unclear whether their
> approach should be trusted in practice, limiting its applicability." — Abstract

> "Applying our approach to the OLMo models, we find that CBS is near 0 at initialization, increases
> rapidly at first, and then plateaus as training progresses." — Abstract

> "Our findings about how the CBS changes over training motivate batch size warmup as a natural way
> to reliably train language models at large batch size: start the batch size small and increase it
> as the CBS grows." — Abstract

> "we use batch size warmup to train OLMo 1B to slightly better loss than the original training run
> with 43% fewer gradient steps." — Abstract

## Caveats

- **OLMo 1B and 7B, single-pass, decoder-only AR.** SCMD is 47M/145M encoder-decoder over a corpus
  seen ~100 times; the paper's own transfer claim is from small runs to larger runs of the same
  KIND, and says nothing about transfer across objective or across repetition.
- **Its measured CBS is defined by a loss-degradation criterion** on validation loss. SCMD's
  `eval_metric` store has zero rows and `[S17]`'s retirement record says the project's ranking key is
  verified pass@32+, so the criterion would have to be restated before the method could be applied
  here.
- The paper does not refute `mccandlish2018noisescale`; it argues the proxy is unvalidated and offers
  a direct measurement instead. Both remain in the library and P17's trigger is unchanged by this
  note — nothing here is adopted.

Quotes re-derive with: `pdftotext -q references/pdf/2505.23971.pdf - | grep -n '<phrase>'`.
