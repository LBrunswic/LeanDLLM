# kazemnejad2023nope — The Impact of Positional Encoding on Length Generalization in Transformers

Amirhossein Kazemnejad, Inkit Padhi, Karthikeyan Natesan Ramamurthy, Payel Das, Siva Reddy
NeurIPS 2023 · arXiv:2305.19466 · fetched 2026-08-03 · `pdf/2305.19466.pdf`

## Substantiates
- **whitepaper §5.1 / §8.1** — the most-cited modern comparison of APE / RoPE / ALiBi / T5 relative
  bias / NoPE, trained **from scratch at ~107M params** (SCMD's scale) on algorithmic tasks. Its
  in-distribution finding is the one SCMD needs, and it is the one the paper mentions in passing.
- Also the reason **not** to import this paper's headline: SCMD's length budget is fixed and known
  at training time, so length generalization is a declared non-goal.

## Verified quotes

> "Since all models perform perfectly, or close to it, on the I.I.D. lengths (measured on unseen
> examples), for improved readability, we only show a subset of them in the figure." — Figure 3
> caption

> "early empirical evidence shows that decoder-only Transformers without explicit position
> information (Tsai et al., 2019; Haviv et al., 2022) can perform as well as existing PEs in
> in-distribution settings, but its effects on length generalization and downstream performance are
> unclear." — §1

**The in-distribution answer, which is the only one SCMD is asking.** Across five positional schemes
(APE, RoPE, ALiBi, T5 relative bias, NoPE) trained from scratch at ~107M on six algorithmic/reasoning
datasets, *every* scheme is at or near ceiling on the lengths it was trained on. The entire spread
the paper reports — the one everyone quotes — appears only outside the training length distribution.
**For a model that never sees an unseen length, this paper's result is "the choice does not matter",
and it says so.**

> "the NoPE model, which is just a decoder-only Transformer without any positional encoding,
> performs on par with or even better than the best-performing explicit PE, T5's Relative Bias.
> NoPE achieves the same level of generalization without any computational overhead" — §5

**Do not act on this in SCMD.** The models here are decoder-only with a causal mask, and
`haviv2022nopos` §1 shows the NoPE result is an artefact of that mask: bidirectional models fail to
converge without positional information. SCMD has no causal mask anywhere.

> "ALiBi, despite its promise for length generalization, underperforms with respect to T5's Relative
> Bias in most cases." — §5

> "Although Rotary is often considered a relative encoding method (Ontanon et al., 2022), our
> results show that it performs more similarly to APE than to other relative schemes." — §5

If SCMD does move off learned-absolute, **T5's relative bias is the scheme this paper ranks first
among the explicit ones** — and it is also the only one in the list that is natively bidirectional
(a learned bucketed bias over signed offsets, symmetric by construction), which is a second
independent reason to prefer it over ALiBi or RoPE in a stack with no causal mask.

**Read together with `haviv2022nopos`, this lane's honest summary is a tension, not a consensus:**
at fixed length, PE choice is worth **0 on saturating algorithmic tasks** (this paper) and **up to
2.10 perplexity at 125M on the Pile** (`haviv2022nopos` Table 2). The tasks here saturate, so they
cannot resolve a difference; the LM measurement can, and does. SCMD's objective is a
cross-entropy-like NELBO, closer to the second.

## Caveats
- **Decoder-only, causal, autoregressive, ~107M params, trained from scratch on small algorithmic
  datasets (addition, polynomial evaluation, sorting, LEGO, parity, SCAN-like).** SCMD is
  bidirectional encoder-decoder on 192,836 Lean examples. The parameter scale matches; nothing else
  does.
- **The evaluation metric is exact-match accuracy on tasks that saturate in-distribution.** A
  saturating metric cannot detect an in-distribution difference — this is why the "no difference"
  conclusion above must be read as *not resolvable here*, not as *proved absent*.
- **NoPE's theoretical results (Thm 1/2 — a NoPE transformer can represent absolute and relative
  PE) are proved for the causal architecture.** They do not carry to bidirectional attention, whose
  order-invariance is exactly the premise those constructions violate.
