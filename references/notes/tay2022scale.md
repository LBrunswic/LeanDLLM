# tay2022scale — Scale Efficiently: Insights from Pre-training and Fine-tuning Transformers

Yi Tay, Mostafa Dehghani, Jinfeng Rao, William Fedus, Samira Abnar, Hyung Won Chung,
Sharan Narang, Dani Yogatama, Ashish Vaswani, Donald Metzler
ICLR 2022 · arXiv:2109.10686 · fetched 2026-08-03 · `pdf/2109.10686.pdf`

## Substantiates
- **whitepaper §5.2 — depth vs width, for encoder-decoders.** This is the answer to the question
  `liu2024mobilellm` raises but cannot settle for SCMD: **100+ T5 encoder-decoder checkpoints**
  with depth, width, `d_kv`, head count and `d_ff` scaled *independently*, evaluated on downstream
  fine-tuning rather than on pre-training loss. T5-Small is `6/6` layers at `d_model = 512`,
  `NH = 8` — SCMD's `pilot-40M` geometry.
- **R4 / §9 — the loss-vs-downstream dissociation.** Its central measurement is that upstream
  perplexity ranks these models *differently* from downstream accuracy. SCMD's kill-gate is
  verified pass@1, not validation loss, so this dissociation is the methodological ground under
  R4 as much as it is an architecture result.
- **§5.2 head count / `d_kv`.** A direct statement that `NH` and `d_kv` move the Pareto frontier
  least of all the knobs tried.

## Verified quotes

> "we show that aside from only the model size, model shape matters for downstream fine-tuning,
> (2) scaling protocols operate differently at different compute regions, (3) widely adopted
> T5-base and T5-large sizes are Pareto-inefficient." — Abstract

> "applying same strategies at different compute regions (small vs large) has a different effect on
> model quality. This has practical implications since finding strategies at small scale might not
> necessarily transfer or generalize to higher compute regions" — §1, contributions

> "A common pattern amongst all three model sizes is that the NL operator has strong influence on
> the Pareto-frontier. On the other hand, settings such as KV (varying dkv ) seem to result in
> models that are less Pareto-efficient." — §4.3

> "Overall, it does seem like dkv and NH does not influence the Pareto frontier as much as other
> knobs." — §4.3

> "We generally recommend a DeepNarrow strategy where the model's depth is preferentially
> increased[3] before considering any other forms of uniform scaling across other dimensions."
> — §4.4

> "we generally find that, regardless of size, even if absolute performance might increase as we
> continue to stack layers, the relative gain of Pareto-efficiency diminishes as we increase the
> layers, converging at 32 to 36 layers." — §4.4

> "The Small 16L model achieves comparable performance to Base while being 40% faster, cost 50%
> less parameters and has only about 63.1% of total FLOPs. Alternatively, the Small 24L model has
> 87% of FLOPs of the base model, similar speed (steps/s), and only 16% parameter savings and yet
> outperforms Base on all three downstream tasks." — §4.4

> "Another potential drawback to depth-scaling is that this may influence the stability of training
> these models (due to vanishing gradients). However, we did not observe this in our experiments
> with T5 models." — §4.4

### Table 4 — the rows SCMD should read (`Ppl (C4)` is a log-likelihood: higher is better)

| Model | #Params | #TFlops | Steps/s | Ppl (C4) | GLUE | SGLUE | SQuAD | AVG |
|---|---|---|---|---|---|---|---|---|
| Mini-8L | 50M | 3.2 | 24 | −2.056 | 77.11 | 63.35 | 80.12 | 73.52 |
| **Small** (6 enc + 6 dec, d=512) | 61M | 3.7 | 23 | −2.021 | 77.45 | 62.88 | 80.39 | **73.57** |
| Small 16L | 134M | 7.2 | 13 | −1.825 | 82.57 | 69.51 | 84.12 | 78.73 |
| Small 20L | 164M | 8.6 | 11 | −1.798 | 83.22 | 69.44 | 85.23 | 79.30 |
| Small 22L | 179M | 9.3 | 10 | −1.798 | 82.52 | 70.68 | 85.39 | 79.54 |
| Small 24L | 193M | 10 | 9 | −1.783 | 83.11 | 71.11 | 85.45 | **79.92** |
| **Small 32EL** (32 **encoder** layers, 6 dec) | **143M** | 10 | 10 | **−1.897** | 82.77 | 70.66 | **86.01** | **79.81** |
| Base (12 enc + 12 dec, d=768) | 223M | 11 | 9 | −1.752 | 82.53 | 69.80 | 85.14 | 79.16 |

**Two things in that table matter more to SCMD than the headline.**

1. **`Small 32EL` scales *only the encoder*, to 32 layers, and it works.** At 143M — SCMD's
   `main-150M` budget — it beats the 223M Base on the downstream average (79.81 vs 79.16) and on
   SQuAD (86.01 vs 85.14) while being 36% smaller. **SCMD's asymmetric 4+6 / 6+8 stack is the same
   *kind* of object, scaled the opposite way**: SCMD's encoder is the *shallower* half, and it is
   the half that has to read 64 premises. `EL` is the one scaling operator SCMD has never
   considered and this is the row that says it is cheap.
2. **`Small 32EL` has the worst pre-training perplexity of every model that beats it downstream,
   and the second-best downstream average of the `Small`-family rows.** Its −1.897 is worse than
   `Small 16L`'s −1.825 (which scores 78.73 against 32EL's 79.81), worse than `Small 20L`/`22L`'s
   −1.798, worse than `Small 24L`'s −1.783, and much worse than `Base`'s −1.752 (79.16). **Upstream
   loss and downstream quality *invert* under encoder-depth scaling**: a loss-ranked shortlist puts
   `32EL` below four models it beats on the downstream average. Anyone tuning SCMD's architecture on
   validation NELBO would deselect it. **R4 gates on verified pass@1 for exactly this reason, and
   the plan's refusal to substitute loss for the gate is corroborated here rather than merely
   asserted.**

   *Correction (2026-08-03 Tier G.1 review).* An earlier edition of this note, and the
   `substantiates` columns propagated from it into `INDEX.md` and `CLAUDE.md`, said `Small 32EL`
   held **"the worst pre-training perplexity in the table"**. That is false as written and the table
   above now shows why: `Small` (−2.021) and `Mini-8L` (−2.056) are both worse. Verify with
   `pdftotext -q -layout references/pdf/2109.10686.pdf - | sed -n '605,635p'`. The inversion the
   claim was reaching for is real — it just has to be stated against the models `32EL` outranks
   downstream, not against the whole table.

## Caveats
- **Span-corruption T5 on C4, single-pass, 16–64 TPU-v3 chips.** Not masked diffusion, not
  bidirectional decoding, not 100 epochs of 31.6M tokens. What transfers is the *shape* result
  under a denoising objective in an encoder-decoder — the closest structural match available.
- **The paper's own warning applies to itself, and to SCMD.** *"finding strategies at small scale
  might not necessarily transfer or generalize to higher compute regions"* — read in reverse, a
  strategy validated from 61M to 11B may not transfer *down* to 47M either. `geiping2023cramming`
  is the one source that ran deep-narrow at a single-GPU budget and found nothing; see that note
  for why its mechanism (wall-clock-capped token ingestion) does not bind SCMD.
- **Depth costs throughput, and SCMD's §5.4 figures are already PENDING.** `Small 16L` runs at
  13 steps/s against `Small`'s 23 — a **1.8× slowdown** for +5.16 downstream average. At `Lp = 80`
  the encoder is already 5,248 positions; a deeper encoder multiplies the dominant term. Any depth
  change at P4 must be re-costed against the 21.5-hour pilot budget, not adopted on this table
  alone.
- **No seed variance is reported** for the Table 4 downstream numbers. The 0.65-point gap between
  `Small 32EL` and `Base` is small; the 6.24-point gap between `Small` and `Small 24L` is not.
- **`d_kv` and `NH` barely matter**, which is a *negative* result SCMD can bank: the 8-head /
  head_dim-64 spec line needs no defence and no sweep.
