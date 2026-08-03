# kim2026infinitecompute — Pre-training under infinite compute

Konwoo Kim, Suhas Kotha, Percy Liang, Tatsunori Hashimoto (Stanford University)
ICLR 2026 (Oral) · arXiv:2509.14786 · fetched 2026-08-03 · `pdf/2509.14786.pdf`

## Substantiates
- **§8.1 and R4.** SCMD is *exactly* this paper's setting: a fixed small corpus, compute the only
  slack, many epochs. It gives the tuned hyperparameters for that regime — and they are nothing like
  SCMD's — and it proposes an evaluation methodology (compare *asymptotes*, not fixed budgets) that
  bears directly on how R4 should be read.
- **C2** — it is the paper that contradicts `muennighoff2023scaling`'s functional form, on which
  SCMD's `R_D*` justification stands.

## Verified quotes

> "We first show that existing data-constrained approaches of increasing epoch count and parameter
> count eventually overfit, and we significantly improve upon such recipes by properly tuning
> regularization, finding that the optimal weight decay is 30× larger than standard practice."
> — Abstract

> "Currently, regularization used in pre-training is often adopted from existing recipes, for example
> defaulting to a weight decay of 0.1 from Brown et al. [2020]. We find this amount to … be
> inadequate for preventing overfitting under data constraints and that the optimal weight decay is
> 30× larger than standard practice for our most over-parameterized models." — §1

**The tuned table (Figure 3, right), on a 200M-token seed corpus:**

| | 150M | 300M | 600M | 1.4B |
|---|---|---|---|---|
| learning rate | 3e-3 | 3e-3 | 1e-3 | 1e-3 |
| epoch count | 16 | 16 | 8 | 8 |
| weight decay | 0.8 | 1.6 | 3.2 | 3.2 |

**Read against SCMD's §8.1** (`wd = 0.1`, 100 epochs, peak LR 6e-4): every column disagrees, and the
*direction* of disagreement is consistent — an order of magnitude more weight decay, an order of
magnitude fewer epochs, and a larger peak LR. The optimal epoch count also **falls** with model
size (16 → 8), so SCMD's 47M would sit at or above 16 rather than at 100.

> "We find that over-parametrized models need much higher weight decay, over 30× larger than the
> standard practice of 0.1" — §3

> "We find that for sufficiently high epoch counts, the models start overfitting and loss starts
> increasing (Figure 2, left), indicating that the data can not be epoched forever. These experiments
> disagree with the functional form of the decay-based scaling law in Muennighoff et al. [2023],
> which posits that loss monotonically decreases in epoch count. Their work acknowledges this
> discrepancy and removes most runs that overfit when fitting their scaling law, discussed in their
> Appendix D." — §2

**This is a direct hit on the provenance of `R_D*`.** SCMD's 100-epoch plan cites
`muennighoff2023scaling` for `R_D* ≈ 513`; this paper says that law's functional form is monotone by
construction because the overfitting runs were dropped from the fit.

> "Even after tuning these hyperparameters, increasing parameter count does not significantly
> decrease loss, and the 1.4B model performs worse than the 600M model." — §2

> "increasing the parameter count 10× improves the loss by less than 0.1" — Figure 2 caption

Relevant to the pilot-40M → main-150M step: at a fixed small corpus, a 3× parameter increase is
worth very little unless regularisation is retuned with it.

**The methodological contribution — how to compare two recipes at all:**

> "Normally, researchers would compare two recipes such as regularized and standard by evaluating
> performance at different train or inference compute budgets" — §1

> "More generally, we propose evaluating monotone scaling recipes by the asymptote of their scaling
> law" — §1

> "our best ensemble outperforming our best unregularized model by 9% on average over PIQA, SciQ,
> and ARC Easy" — §1

> "Our estimates indicate that the joint scaling recipe achieves its 200M asymptote with 5.17× less
> data than the standard recipe." — §1

**5.17× from regularisation and ensembling alone, in an AR model.** For scale: `ni2025superdata`
claims >3× data potential for diffusion over AR. The two interventions are not compared to each
other anywhere, and they are candidates for the same explanation.

> "we find that distilling an 8-ensemble into a single 300M model retains 83% of the ensembling loss
> improvement over the best regularized 300M model" — §1

## Caveats
- **AR only.** No diffusion arm. Everything here is about how good a *properly regularised AR
  baseline* can be, which is why it belongs to R4: it bounds the arm SCMD has to beat.
- 200M-token seed corpus of web text, 150M–1.4B parameters. SCMD is 31.6M tokens at 47M parameters —
  6× less data and 3× fewer parameters than the smallest cell, but the *parameter-to-token ratio*
  (1.49) is in the same over-parameterised regime the paper is about (it goes to "140× larger than
  Chinchilla").
- Validation loss is the objective; the downstream check is PIQA/SciQ/ARC-Easy, multiple choice. No
  functional-correctness metric anywhere.
- The tuned weight decays (0.8–3.2) were found by coordinate descent per parameter count. They are
  **not transferable as numbers** — the paper's own claim is that the value must be *tuned*, and
  0.1 is simply not a candidate. What transfers to SCMD is the search, not the cell.
- The epoch counts (8–16) are AR epoch counts. `ni2025quokka` fits ~300 epochs for *diffusion* at
  SCMD's data scale. If both are right, the two arms of R4 have optimal epoch counts differing by
  ~20×, and running both for 100 epochs is not a matched comparison in any sense.
