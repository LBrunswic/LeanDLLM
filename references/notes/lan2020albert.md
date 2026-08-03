# lan2020albert — ALBERT: A Lite BERT for Self-supervised Learning of Language Representations

Zhenzhong Lan, Mingda Chen, Sebastian Goodman, Kevin Gimpel, Piyush Sharma, Radu Soricut
ICLR 2020 · arXiv:1909.11942 · fetched 2026-08-03 · `pdf/1909.11942.pdf`

## Substantiates
- **whitepaper §5.2/§5.3 — parameter sharing as a *regularisation* lever.** The origin of
  cross-layer sharing in a **bidirectional masked LM trained from scratch**, and the one source that
  states the regularisation framing explicitly rather than treating sharing as a memory trick.
- **§5.3 embedding size vs body size.** Its factorised embedding is the "decouple the shapes"
  move `chung2021rethinking` (held) also recommends, measured here under sharing and non-sharing.

## Verified quotes

> "The parameter reduction techniques also act as a form of regularization that stabilizes the
> training and helps with generalization." — §1

> "we propose cross-layer parameter sharing as an" — §3.1

> "The all-shared strategy hurts performance under both conditions, but it is less severe for E =
> 128" — §4.5

> "weight-sharing has an effect on stabilizing network parameters." — §4.4

> "Under the all-shared condition (ALBERT-style), an embedding of size 128 appears to be the" — §4.4

### Table 5 — the sharing ablation the whole library was missing (ALBERT-base, avg over 5 tasks)

| E | strategy | #params | avg |
|---|---|---|---|
| 768 | all-shared | 31M | 79.8 |
| 768 | **shared-attention** | **83M** | **81.6** |
| 768 | shared-FFN | 57M | 79.5 |
| 768 | not-shared | 108M | 82.3 |
| 128 | all-shared | 12M | 80.1 |
| 128 | **shared-attention** | **64M** | **81.7** |
| 128 | shared-FFN | 38M | 80.2 |
| 128 | not-shared | 89M | 81.6 |

**At E = 128, sharing the attention parameters across all layers beats sharing nothing — 81.7 at
64M against 81.6 at 89M.** The two halves of a Transformer layer behave oppositely under sharing:
attention parameters are near-redundant across depth, FFN parameters are not.

## Caveats
- **12-layer bidirectional encoder, masked LM + sentence-order objective, BookCorpus + Wikipedia
  (16GB), single pass, downstream GLUE/SQuAD/RACE.** SCMD is an encoder-*decoder* generating
  Lean source under a diffusion objective on 31.6M tokens repeated 100×. What transfers is the
  attention-vs-FFN asymmetry in a bidirectional stack, not the absolute numbers.
- **The regularisation claim is asserted, not isolated.** No arm holds parameters fixed and varies
  only the sharing; the "stabilizes training" evidence is L2-distance and cosine-similarity curves
  between adjacent layers' input and output embeddings, plus the observation that ALBERT-xxlarge
  does not overfit where BERT-large does. Treat it as a hypothesis with supporting evidence.
- **`reid2021subformer` contradicts it on generative tasks.** All-shared costs ALBERT ~2.5 points
  of a ~82-point downstream average; the same naive all-sharing costs a from-scratch NMT
  encoder-decoder **13.4 BLEU of 27.7** — roughly half its quality. The two are not in conflict as
  measurements; they say sharing is cheap for *representation learning* and catastrophic for
  *generation*. SCMD is a generative model with a bidirectional decoder, i.e. between them, and
  neither paper covers that point.
- **The `E = 128` rows factorise the embedding**, which SCMD's tied joint `[vocab ; pointer]` head
  forbids: the pointer logits are dot products against encoder states of width `d_model`, so the
  output side cannot be narrowed independently.

## What it settles for SCMD
**Share attention, never FFN — and only after the pilot has measured whether SCMD is on the ALBERT
side or the Subformer side of that split.**

The concrete number worth carrying: at `pilot-40M`, the attention block is `4 · d²` = 1.05M
parameters per layer at `d = 512` [d]. Sharing it across 4 encoder + 6 decoder layers would free
~9.4M — 20% of the model — for depth, at a cost that in ALBERT's bidirectional setting is *negative*
and in Subformer's generative setting is severe. The experiment is one config flag and it lands
squarely on C2: under 100× repetition, a 20% parameter reduction that also regularises is a
different proposition than it is on single-pass data, and `xue2023repeat` (held) already showed
dropout flips sign in exactly this regime (−0.9 with plentiful data, **+1.2 under repetition**).

That is the gap this note opens rather than closes: **nobody has measured cross-layer sharing under
data repetition**, and ALBERT is the reason to expect the answer to differ from its single-pass one.
