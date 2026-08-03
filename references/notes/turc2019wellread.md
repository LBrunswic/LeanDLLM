# turc2019wellread — Well-Read Students Learn Better: On the Importance of Pre-training Compact Models

Iulia Turc, Ming-Wei Chang, Kenton Lee, Kristina Toutanova
arXiv:1908.08962 · fetched 2026-08-03 · `pdf/1908.08962.pdf`

## Substantiates
- **whitepaper §5.2 — depth vs width, for *bidirectional* models at SCMD's parameter scale.**
  The origin of the 24 "miniature BERTs" (`bert-tiny` … `bert-medium` on the HF hub), a
  **6 × 4 grid over layers `L ∈ {2,4,6,8,10,12}` and width `H ∈ {128,256,512,768}`, all pretrained
  from scratch with a masked-LM objective**, spanning 4.4M–110.1M parameters. `pilot-40M` (47.0M,
  `d = 512`, 10 total layers) sits between this grid's `8L/512H` (41.7M) and `10L/512H` (48.0M)
  cells; `main-150M` sits just above `12L/768H` (110.1M).
- **§5.1 — the architecture family.** The paper explicitly fixes the architecture to bidirectional
  Transformers, which is what SCMD's decoder is and what almost nothing else in Tier G.1 is.

## Verified quotes

> "we fix the model architecture to bidirectional Transformers, known to be suitable for a wide
> range of NLP tasks" — §3

> "we investigate an array of 24 model sizes, from our Transformer[TINY] (4m parameters) all the
> way up to Transformer[BASE] (110m parameters)" — §3

> "What is the best student for a fixed parameter size budget? As a rule of thumb, prioritize depth
> over width, especially with pre-trained students." — §6.1

> "With pre-training (i.e. PD and PF), we observe two intuitive findings: (1) pre-trained models
> are much more effective at using more parameters, and (2) pre-trained models are particularly
> efficient at utilizing depth, as indicated by the sharp drops in performance when moving to wider
> but shallower models." — §6.1

> "the 2L/768H model (39.2m parameters) is dramatically worse than e.g. 6L/512H (35.4m
> parameters)" — §6.1

> "Depth outweighs width when models are pre-trained (PD and PF), as emphasized by the sharp drops
> in the plot. For instance, the 6L/512H (35.4m parameters) model outperforms the 2L/768H model
> (39.2m parameters). Randomly initialized models take poor advantage of extra parameters."
> — Figure 6 caption

### Table 1(a) — millions of parameters in the grid

| | H=128 | H=256 | H=512 | H=768 |
|---|---|---|---|---|
| L=2 | 4.4 | 9.7 | 22.8 | **39.2** |
| L=4 | 4.8 | 11.3 | 29.1 | 53.4 |
| **L=6** | 5.2 | 12.8 | **35.4** | 67.5 |
| L=8 | 5.6 | 14.4 | 41.7 | 81.7 |
| L=10 | 6.0 | 16.0 | **48.0** | 95.9 |
| L=12 | 6.4 | 17.6 | 54.3 | 110.1 |

**The load-bearing cell pair is `2L/768H` (39.2M) vs `6L/512H` (35.4M)** — the shallower model has
*more* parameters and is "dramatically worse" on SST-2 once both are masked-LM pretrained. This is
`liu2024mobilellm`'s depth result reproduced (i) on a **bidirectional** model, (ii) under a
**masked-LM** objective, (iii) at **35–40M parameters**, five years earlier and with no overlap in
authors, codebase or benchmark. `pilot-40M` is in that band.

**The second half of the finding is the one that binds SCMD hardest.** The depth advantage appears
*only* for pretrained students — randomly initialised models of the same shapes track parameter
count and nothing else. So the depth preference is a property of **what pre-training can put into
layers**, not of the forward pass; a project whose entire thesis is a 100-epoch pre-training run on
a fixed corpus is in exactly the regime where the effect was measured, not the regime where it
vanishes.

## Caveats
- **The comparison metric is SST-2 accuracy after fine-tuning**, read off Figure 6 rather than a
  numeric table; the paper gives no per-cell numbers for all 24 models and no seed variance. The
  claim it supports is ordinal ("dramatically worse"), not a coefficient.
- **Encoder-only, BERT-style, single-stack.** SCMD has two stacks and the paper says nothing about
  how to split a depth budget between them — see `tay2022scale`'s `32EL` row for the only
  measurement of that.
- **The pre-training corpus is BERT's** (Wikipedia + BooksCorpus, single-pass at that scale), not a
  31.6M-token corpus seen 100 times.
- The paper's *subject* is knowledge distillation; the depth-vs-width result is §6.1 analysis, not
  its headline, and was not the experiment the grid was built for. That makes it a by-product
  measurement — cheap to trust for its direction, not for its magnitude.
