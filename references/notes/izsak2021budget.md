# izsak2021budget — How to Train BERT with an Academic Budget

Peter Izsak, Moshe Berchansky, Omer Levy
EMNLP 2021 · arXiv:2104.07705 · fetched 2026-08-03 · `pdf/2104.07705.pdf`

## Substantiates
- **whitepaper §5.2 — model size under a fixed wall-clock budget, for a masked LM from scratch.**
  It is the "train large" pole of the budget question: given 24 hours on hardware roughly
  equivalent to **4 RTX 3090s for one day**, the authors deliberately pick BERT-**Large** (24
  layers, 1,024 dim) rather than a smaller model, and say why.
- **§5.4 — the throughput side of architecture selection.** Its speed table isolates what
  implementation work (sparse token prediction, fused kernels, mixed precision) buys at constant
  architecture, which is the same lever `geiping2023cramming` says is the *only* lever.

## Verified quotes

> "We present a recipe for pretraining a masked language model in 24 hours using a single low-end
> deep learning server." — Abstract

> "Specifically, we experiment with 8 Nvidia Titan-V GPUs with 12GB memory each. In terms of
> GB-hour, our setting is roughly equivalent to 1 day with 4 RTX 3090 GPUs or 2.4 days on a single
> 40GB A100 GPU." — footnote 2

> "Recent work has found that larger models tend to achieve better performance than smaller models
> when trained for the same wall-clock time (Li et al., 2020b; Kaplan et al., 2020). We adopt these
> recommendations and train a BERT[LARGE] model: 24 layers, 1,024 dimensions, 16 heads, 4,096
> hidden dimensions in the feed-forward layer, with pre-layer normalization (Shoeybi et al.,
> 2019)." — §3.1

> "The purpose of applying the 'train large' approach is not to compete with fully-trained
> extra-large models, but to train the best model we can, regardless of size, given the
> computational constraints" — §3.1

> "We further improve the implementation by replacing the MLM prediction head with sparse token
> prediction (Liu et al., 2019), and use fused implementations for all linear-activation-bias
> operations and layer norms, in particular the APEX LayerNorm operation." — §3.1

## Why it is here despite being a training-budget paper

**Two masked-LM-from-scratch papers with almost the same budget reach opposite conclusions about
model size, and SCMD sits between them.** Izsak takes "train large, stop early" and ships 24
layers at `d = 1024`; `geiping2023cramming`, on **one** GPU rather than eight, finds that *"varying
the transformer type and size has only minimal impact on the final loss after 24 hours"* and ships
BERT-base. The reconciling variable is where the budget binds: at 8×Titan-V there is enough
throughput that the larger model's better per-gradient efficiency wins; at 1×2080ti the smaller
model's higher throughput cancels it.

**SCMD's budget binds in neither place.** Its corpus is fixed at 31.6M tokens and revisited 100
times, so "how many tokens can I ingest in 24 hours" is not the question — the pilot's 21.5 hours
and the main run's 2.39 days are set by *epochs over a fixed corpus*, not by a token target.
**That means the "train large" argument transfers to SCMD better than the "size doesn't matter"
one**, since a larger model at fixed epochs simply costs more wall clock rather than costing
tokens. It is also why `main-150M` existing at all is defensible on this literature, and why the
R4 gate is run at `pilot-40M` for *time*, not because 47M is the right size.

**The sparse-token-prediction trick is directly applicable and is not in SCMD's spec.** BERT
computes the vocabulary projection only at masked positions. SCMD's decoder is `Ly = 384` with a
tied 16,384/32,768-wide head *plus* 64 pointer logits, and under masked diffusion a large fraction
of positions are unmasked at any `t`. Restricting the output projection to supervised positions is
a pure memory and FLOP saving with no modelling change.

## Caveats
- **8 GPUs, not one**; and 12 GB cards, not 24. The GB-hour equivalence in footnote 2 is the
  authors' own and is the only bridge to node1.
- **Single-pass over a 16 GB corpus.** The paper never revisits data, so nothing in it speaks to
  C2 or to 100-epoch training.
- **The "train large" citation chain is to `Li et al. 2020` and Kaplan et al.**, both decoder-only
  AR scaling studies. The claim is adopted, not re-derived, and Cramming later measured it and
  disagreed at a smaller budget.
- **GLUE only, and hyperparameters set globally rather than per task**; no seed variance is
  reported for the headline numbers.
