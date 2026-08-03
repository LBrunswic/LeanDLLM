# levine2021pmimasking — PMI-Masking: Principled masking of correlated spans

Yoav Levine, Barak Lenz, Opher Lieber, Omri Abend, Kevin Leyton-Brown, Moshe Tennenholtz,
Yoav Shoham
ICLR 2021 (spotlight) · arXiv:2010.01825 · fetched 2026-08-03 · `pdf/2010.01825.pdf`

## Substantiates
- **whitepaper §6 — the mechanism behind tactic-granular masking, isolated and measured.** The
  argument for masking a whole Lean tactic rather than a token inside it is that a partial mask lets
  the model finish the token from its neighbours without understanding the tactic. PMI-Masking names
  that a **shortcut**, and Table 1 measures how the cost of the shortcut scales with **how many
  tokens a semantic unit spans** — which is the one axis on which Lean differs most sharply from
  English.
- **§6 × §2.3 / C2 — the finding that most restrains the claim.** The advantage of smarter masking
  is a *convergence-speed* advantage that **plateaus when data is limited**, and only becomes an
  end-of-training quality advantage once the corpus grows. SCMD is the most data-constrained system
  in the library.

**Why it is the right source for SCMD's regime.** BERT-BASE (110M), 1M–2.4M steps at batch 256 —
parameter-adjacent to `main-150M`, and the only source in the library that varies **tokens per
semantic unit** as an independent variable rather than holding it at English's ~1.08.

## Verified quotes

> "Masking tokens uniformly at random constitutes a common flaw in the pretraining of Masked Language
> Models (MLMs) such as BERT. We show that such uniform masking allows an MLM to minimize its
> training objective by latching onto shallow local signals, leading to pretraining inefficiency and
> suboptimal downstream performance." — Abstract

> "Specifically, we show experimentally that PMI-Masking reaches the performance of prior masking
> approaches in half the training time, and consistently improves performance at the end of
> training." — Abstract

### Table 1 — the controlled experiment: same model, same data, shorter vocabulary

BERT-BASE, SQuAD2.0 dev F1. Shrinking the WordPiece vocabulary raises the average number of tokens
per word, which is the controlled analogue of a language whose units are multi-token.

| masking | 1.08 tok/word (30K vocab) | 1.22 tok/word (10K vocab) | 2.06 tok/word (2K vocab) |
|---|---|---|---|
| Random-Token | 79.3 | 77.8 | **72.8** |
| Whole-Word | 79.7 | 79.5 | **77.6** |
| **gap** | +0.4 | +1.7 | **+4.8** |

> "The downstream performance of Random-Token Masking substantially degraded as vocabulary size
> decreased and the number of spans of sub-word tokens increased." — §2

> "We therefore conjecture that this degradation occurred primarily because of the random masking
> strategy, which allows the model to use "shortcuts" for minimizing its loss, thus hindering its
> ability to learn the distribution of the entire multi-token word." — §2

**This is the row SCMD should look at, and it is the strongest quantitative argument for `p_tac` in
the library.** The whole-unit-vs-token gap grows from **+0.4 F1 at 1.08 tokens per unit to +4.8 F1 at
2.06** — a 12× amplification for less than a doubling of unit length. SCMD's ms16k tokenizer runs at
**3.82 chars/token on Lean** (`reports/S4-M4-tokenizer.md`), so a Lean tactic is emphatically a
multi-token unit; the point of Table 1 is that this is exactly the regime where token-level masking
degrades and unit-level masking does not. **The experiment also transfers cleanly to a measurement
SCMD could run**: the ablation is "tokens per unit", and `corpus_v2`'s tactic-length histogram under
ms16k is the same statistic.

> "Random-Token Masking (Devlin et al., 2019a) The original BERT implementation selects tokens for
> masking independently at random" — §3.1

> "Random-Span Masking (Joshi et al., 2020) Contiguous random spans are selected iteratively until
> the 15% masking budget is spent." — §3.1

> "PMI-Masking achieved the score of Random-Span Masking, the best of the existing approaches, after
> roughly half as many steps of pretraining." — §5.1

### The caveat that matters most to SCMD

> "We observed that while PMI-masking learned much more quickly, it eventually reached a plateau, and
> Random-Span Masking caught up after enough training steps." — §5.1

> "Figure 2 (right) demonstrates that the plateau we previously observed in PMI-Masking's performance
> was due to limited training data." — §5.1

> "Thus, PMI-Masking definitively outperformed Random-Span masking in a scenario where data was not a
> bottleneck, as is ideally the case in MLM pretraining (Raffel et al., 2019)." — §5.1

**Read this against C2.** In the data-*limited* arm (16GB Wikipedia + BooksCorpus, 2.4M steps) the
better masking scheme's advantage is **transient**: it reaches the baseline's final score in half the
steps and then flattens, and the baseline catches up. The advantage becomes permanent only after the
corpus is enlarged 3.5×. **SCMD's corpus is 31.6M tokens seen 100 times** — orders of magnitude
deeper into the data-limited regime than PMI-Masking's *limited* arm. The honest prediction from this
paper is therefore that **`p_tac`'s span half buys SCMD convergence speed, and may buy no final
quality at all**, because 100 epochs is exactly the "enough training steps" condition under which the
baseline caught up. That is not an argument against `p_tac` — convergence speed on a 21.5-hour pilot
is worth having, and S4 already paid 3.40% of the token budget for the boundary exactness that makes
it possible — but §6 currently reads as though the span half buys *quality*, and the one paper that
measured the interaction with data scarcity says otherwise.

## Caveats
- **Encoder-only BERT-BASE, fixed 15% budget, fine-tuned downstream accuracy.** No generation, no
  diffusion, no `t` sweep.
- **PMI-Masking itself is not SCMD's scheme and is not recommended here.** It selects spans by corpus
  collocation statistics; SCMD's spans are exact syntactic constituents from S5's alignment, which is
  strictly better information. Only the Table 1 mechanism and the data-scarcity plateau are cited.
- The whole-word/random-token comparison in Table 1 is at a single hyper-parameter setting
  (batch 32, lr 3e-5) with the middle three of five seeds — the paper's own weaker protocol, used
  because it evaluates many checkpoints. The 4.8-point gap is far outside plausible seed noise; the
  0.4-point gap at 30K vocab is not.
- English Wikipedia/BooksCorpus/OpenWebText. Nothing about formal languages, where "collocation" is
  grammar rather than statistics.
