# morishita2017minibatch — An Empirical Study of Mini-Batch Creation Strategies for Neural Machine Translation

Makoto Morishita, Yusuke Oda, Graham Neubig, Koichiro Yoshino, Katsuhito Sudoh, Satoshi Nakamura
(NTT Communication Science Laboratories · NAIST · Carnegie Mellon University · JST PRESTO)
First Workshop on Neural Machine Translation (WNMT 2017), ACL · arXiv:1706.05765 ·
fetched 2026-08-03 · `pdf/1706.05765.pdf`

## Substantiates
- **The G.4 second pass's Finding 8, from the AR side and with the opposite sign to
  `naveriani2026asrdlm`.** It is the only archived source that states SCMD's exact worry —
  *the per-batch loss scale varies because the batches contain different numbers of scored tokens* —
  as a hypothesis, tests it, and reports a **null**.
- **whitepaper §8.1 `effective batch 64 examples`** — it also sweeps mini-batch size with Adam and
  finds the largest that fits memory is best, which is the direction opposite to
  `marek2025smallbatch`'s.
- **`scmd.data`'s per-epoch reshuffle** — it measures batch *composition* (shuffled vs
  length-sorted) and finds a large effect with Adam and none with SGD.

## Verified quotes

The hypothesis, stated in exactly SCMD's terms:

> "because the loss function for the mini-batch is equal to the sum of the losses incurred for each
> word, the scale of the losses will vary greatly from mini-batch to mini-batch, which could be
> potentially detrimental to training" — §3.2

> "Another choice is to create mini-batches by keeping the number of target words in each mini-batch
> approximately stable, but varying the number of sentences. We hypothesize that this may lead to
> more stable convergence, and test this hypothesis in the experiments." — §3.2

The result — a null:

> "we couldn't see any large differences in terms of the training speed and the final" [accuracy of
> the model] — §4.2.2

> "We hypothesize that the large variance of the loss affects the final model accuracy, especially
> when using the learning algorithm that uses momentum such as Adam. However, these results indicate
> that these differences do not significantly affect the training results." — §4.2.2

> "Mini-batch units do not effect to the training process, so it is possible to use either the number
> of sentences or target words." — §5

What *did* move, and by a lot:

> "in the case of using SHUFFLE or SRC, perplexities drop faster and tend to converge to lower
> perplexities than the other methods for all mini-batch sizes" — §4.2.3

> "in the case of using Adam, the learning curves greatly depend on the sorting method, but in the
> case of using SGD there was little effect" — §4.2.4

> "the largest mini-batch size that could be loaded into the memory was the best for the NMT
> training" — §4.2.1

## Caveats
- **2017, a one-layer bidirectional-LSTM global-attention NMT model in DyNet**, ASPEC-JE and
  WMT2016 En-De, vocabulary 65,536 words, BLEU and negative log-likelihood as the metrics. Not a
  transformer, not masked, not diffusion, not from-scratch pretraining. Nothing here transfers by
  authority; it transfers as *the one time somebody looked*.
- **Mini-batch sizes 8–64 sentences**, capped by a GTX 1080's memory. The loss-scale variance they
  are testing is therefore small in absolute terms; a null at that magnitude is not a null at SCMD's.
- The paper never separates "the batch contains a different number of scored tokens" from "the batch
  is normalised differently" — it varies the *unit of batch construction*, holding the sum-of-losses
  reduction fixed. So it tests the *consequence* (varying loss scale) rather than the *choice*
  (which normaliser), which is the half `naveriani2026asrdlm` covers and this one does not.
- The `SHUFFLE`-vs-sort result is confounded with content homogeneity (their own explanation: sorting
  by length groups semantically similar sentences), so it is not a statement about token counts.
- No seeds, no confidence intervals, single run per cell.

## What it settles for SCMD
**Half of Finding 8, weakly, and in SCMD's favour.** The specific fear that *unequal scored-token
counts across accumulation steps destabilise Adam* was hypothesised and not observed, at a scale
where it should have been most visible (an LSTM, batch ≤ 64, no gradient clipping mentioned). SCMD's
canvases are fixed-shape and its per-example live-token count varies only through the mask rate, so
its spread is *narrower* than an NMT corpus's sentence-length distribution — which makes this null
more, not less, applicable.

What it does **not** settle: the normaliser. Both of SCMD's candidates sum the same per-token losses;
they differ in the denominator, and this paper holds the denominator fixed. Read it beside
`naveriani2026asrdlm` — that one says the denominator measurably matters, this one says the *scale
variation induced by unequal counts* does not. Those are compatible, and together they say the risk
in Finding 8 is a **specification risk (which objective am I optimising) rather than a stability
risk (will this diverge)** — which is exactly how the second pass framed the recommendation.

One free carry-over for `scmd/data`: **batch composition is a first-order lever under Adam and a
non-lever under SGD.** SCMD reshuffles per epoch, which is the good condition; any future change
that groups examples by a shared property (same file, same premise count, same `|deps|`) to save
padding would be reintroducing this paper's `TRG` sort, whose measured cost was convergence speed
*and* final accuracy.
