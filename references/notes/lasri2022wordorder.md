# lasri2022wordorder — Word Order Matters when you Increase Masking

Karim Lasri, Alessandro Lenci, Thierry Poibeau
arXiv:2211.04427 · fetched 2026-08-03 · `pdf/2211.04427.pdf`

## Substantiates
- **whitepaper §6 × §5.1** — the interaction nobody else measures: SCMD samples `t ~ U(0.001,
  0.999)` and masks each proof token independently with probability `t`, so the *average* example is
  masked ~50% and the tail is masked ~100%. This paper says the value of positional information is a
  rising function of the mask rate, in a bidirectional masked LM. It is the reason SCMD's positional
  design is more load-bearing than BERT's, not less.
- **§8.1** — corroborates `haviv2022nopos` from the masked side rather than the causal side.

## Verified quotes

> "We find that the necessity of position information increases with the amount of masking, and that
> masked language models without position encodings are not able to reconstruct this information on
> the task." — abstract

> "Our experiments show that when masking only one token, the absence of position encoding has
> little effect on the model's performance. However, its importance increases with the number of
> masked tokens, forcing the model to leverage position information to perform better on its
> training objective. This finding should draw our attention towards choosing more carefully the
> amount of masking to train masked language models — a choice as important as the position encoding
> scheme itself." — §1

**The direct SCMD reading.** BERT's evidence base is a fixed 15% mask rate. SCMD's `t` sweeps the
whole interval, and half its training signal comes from `t > 0.5`. If the value of positional
information rises with the mask rate, then (a) the literature's mildness about positional encoding —
almost all of it at 15% masking or in causal LMs — *understates* what the choice is worth to SCMD,
and (b) `loss_by_t` (whitepaper §10, R8's detector) is the instrument that would show it: a
positional-encoding deficiency should appear as a loss curve that is fine at low `t` and degrades
at high `t`, which is separable from the `1/t` weighting's own shape.

> "In the first model, position information is encoded using learned absolute position embeddings,
> [footnote 7] while such explicit encoding is removed from the second. We call such models BERT and
> NP." — §3.5

The comparison is *learned absolute vs nothing*, not learned absolute vs relative — so this paper
argues that SCMD needs **a** positional encoding, and says nothing about **which**.

## Caveats
- **The corpus is an artificial CFG** (White & Cotterell's `Grammar 000000`), chosen precisely
  because the true conditional distribution is computable and KL divergences can be measured against
  it. That is what makes the result clean and also what makes it small: no lexical ambiguity, no
  long-range dependency, no naturalistic frequency distribution. Lean proof source is at least as
  structured as a CFG, which is a point in favour of the transfer, but this is an argument by
  analogy.
- **BERT-sized-architecture models trained on the artificial language, sizes in an appendix, no
  parameter count in the body.** Not a scale-matched result.
- **All the results are figures** (Fig. 2 and Fig. 3, KL divergence vs number of masked tokens);
  there is no table of numbers to quote. The direction is unambiguous, the magnitude is not
  extractable.
- **Masking is by *count* of tokens, not by a continuous `t`, and the objective is BERT MLM, not a
  `1/t`-weighted NELBO.** The `1/t` weight up-weights *low*-`t` (lightly masked) examples, which is
  the regime where this paper says position matters least — an interaction worth checking rather
  than assuming.
