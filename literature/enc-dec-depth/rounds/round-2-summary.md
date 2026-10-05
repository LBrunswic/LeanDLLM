# Round 2 — summary (2026-10-05)

**Read:** 5 works (Wies 2021, OpenBA, AlexaTM, DisCo, Wang 2022). The KB now has 20 read, all quotes
verified (`verify-quotes` clean). Where a PDF's text layer scrambles a table, the reader checked the
figures against `pdftotext -layout` and marked them ✋ in the notes.

## Outcome of each plan row

| # | row | outcome |
|---|---|---|
| 1 | Does a small vocabulary favour depth in every stack that reads tokens? (`wies2021which`) | **Answered: no, not at SCMD's geometry.** The bottleneck needs embedding rank below width. The paper's own V = 2000 experiment "does not constitute a bottleneck". At V = 2,560 > d = 512 it does not bind. |
| 2 | A from-scratch split ablation for generation (`li2023openba`) | **Partly answered.** 18/6, 12/12 and 6/18 at matched parameters, shown as curves only. The deep decoder wins only on S-denoising (autoregressive continuation), not on span infilling. The shipped 12/36 was never ablated. |
| 3 | An encoder-heavy production model's evidence (`soltan2022alexatm`) | **Answered: none.** 46/32 with no stated reason and no ablation. The encoder was warm-started, so the depth was probably inherited. |
| 4 | A second iterative non-autoregressive decoder data point (`kasai2020non`) | **Nothing found.** DisCo is all 6/6. It shares author and codebase with `lib:kasai2021deepshallow`, so it is not independent. |
| 5 | Encoder-decoder vs decoder-only at matched FLOPs (`wang2022what`) | **Partly answered,** for zero-shot classification at 5–11B only. The encoder-decoder advantage depends on the objective (MLM vs prefix LM) and on finetuning. No split is varied. |
| 6 | Snowballing | 14 candidates at ≥ 2 votes, all general classics. The only split-relevant one, T5, is already `lib:raffel2020t5`. |

## Tier changes

None. `xue2021byt5` stays T2, but its vocabulary mechanism is **scoped** by `wies2021which`; this is
recorded in both the rationale and the note.

## What changed in round 1's conclusions

1. **ByT5's heavy-encoder result no longer bears on SCMD.** Its stated mechanism (the encoder stands
   in for a missing embedding table) applies when V < d. SCMD's V = 2,560 > d = 512. Round 1 had
   flagged ByT5 as the main counterweight to decoder-heavy; it is scoped out.
2. **"Iterative decoders need decoder depth" rests on one source** (`lib:kasai2021deepshallow`), not
   two, after DisCo turned out not to be independent.
3. **The deep-decoder advantage in OpenBA's ablation is specific to autoregressive continuation.** It
   does not hold on infilling objectives, the ones closest to a masked-diffusion denoiser. This is the
   strongest caution against assuming that decoder-heavy wins for SCMD.
4. **Production splits above 15B are convention in both directions** (AlexaTM encoder-heavy;
   AlphaCode, CodeT5+ and OpenBA decoder-heavy). None was ablated at its shipped split.

## Saturation

- **Snowballing:** 0 of the 14 top chain candidates were new and relevant to the split; the one
  relevant work, T5, was already in the project library.
- **Round-2 inclusions:** 2 of 5 changed a round-1 conclusion (Wies scopes ByT5; OpenBA qualifies
  decoder-heavy for infilling). That is a 40% change rate, but each change *narrows* a claim rather
  than adding a direction.

The searchable literature is near saturation **for controlled split ablations**: there are very few.
It is not saturated for the question SCMD needs answered, because that experiment has not been
published: a split ablation with an iterative or masked-diffusion decoder, a composed structured
output, and a many-slot input at 40–100M. A third round would not find it; the pilot ladder has to
produce it.
