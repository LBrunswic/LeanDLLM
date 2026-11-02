# Round 2 summary

12 papers were read, each answering a row of `round-2-plan.md`. Three diffusion-LM scaling papers
were checked for plan row 13 and screened out. Tiers for round 2: 3 × T1 (`porian2024resolving`,
`provilkov2020bpe`, `xue2022byt5`), 5 × T2, 3 × T3, 1 × T4. Across the KB: 28 read, 574/574
quotes verified, status `consistent`.

## What round 2 added

1. **The "embedding tax" is a compute tax on the output head.**
   - `porian2024resolving` (T1) independently reproduces `pearce2024reconciling`'s main cause with
     >900 runs from 5M to 901M.
   - Leaving the head out of the FLOP count under-counts compute by 42% at 57M and 30% at 108M
     (v=50k).
   - Input lookups cost no FLOPs, so what the vocabulary costs a small model is **softmax FLOPs
     plus rarely-updated rows**, not "parameters".
2. **Small data wants a small vocabulary.** There are now three independent lines:
   - `tao2024scaling`'s data-limited arm (T2);
   - `gowda2020finding` (T2): the NMT BLEU peak is at ≤8K for every dataset under ~110M tokens,
     and its ~25.7M-token set is the closest analogue to 21M Lean tokens;
   - `chirkova2023codebpe` (T3): on code with a 140M denoising encoder-decoder, 10K ≥ 50K.

   This raises confidence in the Q2 claim from medium to **medium-high**.
3. **Small models pay most for a heavy embedding share.** `xue2022byt5` (T1): at matched
   parameters, bytes beat mT5 at 300M/582M, where mT5's 250k vocabulary is 85%/66% of parameters,
   and lose from 1.23B up. `goldman2024unpacking` (T2): a bad tokenizer hurts 10M more than 1B.
   Together they back `chung2025exploiting` App. E's single-run reversal from two directions.
4. **Q4 is qualified, not overturned.** `goldman2024unpacking`'s "compression predicts quality"
   rests on tokenizers trained on 1–10 documents, which are grossly under-compressing. Among
   competent tokenizers, round 1's conclusion (compression is not a proxy) stands. The refinement
   is that gross under-compression is reliably bad, and worse for small models.
5. **Code-specific merges.**
   - `chirkova2023codebpe`: merging only runs of punctuation is free (−17% length). Arbitrary
     merges across whitespace cost −11 to −13 points of computational accuracy.
   - This agrees with `liu2025superbpe`'s HumanEval loss, and with `schmidt2024tokenization` and
     `dagan2024getting` on the need for pre-tokenization.
6. **Rare rows.**
   - `yu2021rare` (T2): with a tied softmax, the gradient on rare output rows degrades the whole
     embedding matrix (42M model, tied, embedding ~54% of params).
   - `yu2025scalinga` measures row-update sparsity: 97.6% of rows get >100 updates at 32K against
     7.3% at 2M.
   - `sun2026litetoken` (T3): 4–10% of production BPE vocabularies are rarely emitted merge
     residues. Pruning them after training does not help.
7. **Regularisation caveat.** Applying BPE-dropout to both source and target *hurts* at large data
   (`provilkov2020bpe`, T1). Input and target share one segmentation in a masked denoiser, so this
   does not transfer directly.
8. **Inference method is not the lever** (`uzan2024greed`, T2): deterministic methods change
   tokens per word by ≤0.5%.
9. **Tokenizer training data.** ~1k documents already give near-full compression
   (`goldman2024unpacking`). The vocabulary *tail* is unstable at large V
   (`reddy2025how`, T3; overlap 0.57 at 41K vs 0.23 at 256K).

## Tier changes

| key | change | reason |
|---|---|---|
| `pearce2024reconciling` | none (T2), rationale updated | Main claim reproduced by `porian2024resolving` (T1). Own runs are ≤4.6M params and single-run, so it stays T2; cite Porian for the head-accounting claim |
| `huang2025over` | none (T2), rationale updated | Input/output decoupling direction independently supported by `yu2025scalinga` |
| `chung2025exploiting` App. E | claim confidence ↑ (tier unchanged) | Corroborated by `xue2022byt5`, `chirkova2023codebpe` and `goldman2024unpacking` |
| `tao2024scaling` data-limited arm | claim confidence ↑ (tier unchanged) | Corroborated by `gowda2020finding` and `chirkova2023codebpe` |

No round-1 source was downgraded, and no round-1 conclusion was overturned.

## Plan-row outcomes

| # | outcome |
|---|---|
| 1 Gowda rule | partly answered: the rule is usable, but it counts corpus occurrences, not exposures under ~100 epochs |
| 2 Goldman | partly answered: qualifies Q4 (above) |
| 3 CodeBPE | answered |
| 4 Porian | answered: confirms and sharpens the head-compute framing |
| 5 BPE-dropout | weakly supported; untested for LM, diffusion or repetition |
| 6 rare-row degeneration | mechanism answered; scaling with V at fixed data untested |
| 7 merge residues | size answered (4–10%); "removal helps" not established |
| 8 tokenizer data size | bounded only (smallest arm ≈10× the Lean corpus) |
| 9 small models more sensitive | answered by goldman/ByT5, not by chai (T4) |
| 10 inference method | answered (negative) |
| 11 ByT5 adversarial | confirmed, via the embedding-share mechanism rather than "bytes are better" |
| 12 input-embedding scaling | partly answered: helps from 128M up, but only with an untied input path |
| 13 diffusion tokenizer | **nothing found**: three diffusion scaling papers each use a fixed tokenizer |

## Saturation
- **Chain.** 484 works linked from 11 seeds; 24 were new at ≥2 votes. Of those 24, most were
  benchmarks or canonical background, and only 3 (`gowda2020finding`, `provilkov2020bpe`,
  `xue2022byt5`) earned inclusion.
- **Effect of the round-2 inclusions.** 12 inclusions: 0 overturned a round-1 conclusion, 4 raised
  or qualified one (porian, gowda, goldman, xue), and the rest refined mechanisms.
- **Verdict.** The review is **near saturation for Q1–Q4 as posed for AR models at ≥100M**. It is
  **not** saturated for the intersection that matters here: <100M params × multi-epoch × diffusion
  × formal language. That intersection appears to be absent from the literature, not merely
  unsearched. A third round would be worth running only on the leads below.

Remaining leads: Wies et al. 2021 (tiny vocabularies need depth); Ding et al. 2019 (0–4K
vocabularies in MT); Karampatsis et al. 2020 ("Big code != big vocabulary"); Gallé 2019.
