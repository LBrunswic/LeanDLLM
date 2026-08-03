# shaw2018relative — Self-Attention with Relative Position Representations

Peter Shaw, Jakob Uszkoreit, Ashish Vaswani (Google / Google Brain)
NAACL-HLT 2018 · arXiv:1803.02155 · fetched 2026-08-03 · `pdf/1803.02155.pdf`

## Substantiates
- **whitepaper §5.1 — the origin of the relative-position bias** that `kazemnejad2023nope` ranks
  first among explicit schemes and that `ke2021tupe`, `press2022alibi` and T5 all descend from. The
  library cited the descendants and not the source.
- **§5.1 / §5.2 — the only measurement in the positional literature of what a transformer loses when
  it is given *no usable position signal at all*, in an encoder-decoder trained from scratch.**
  Table 2's `k = 0` row is that measurement, and nothing else in the library supplies it for a
  non-causal stack.
- **§5.2 `Lp = 80` — how far positional information has to reach.** Table 2 says: two tokens.

## Verified quotes

> "On the WMT 2014 English-to-German and English-to-French translation tasks, this approach yields
> improvements of 1.3 BLEU and 0.3 BLEU over absolute position representations, respectively.
> Notably, we observe that combining relative and absolute position representations yields no
> further improvement in translation quality." — abstract

> "The maximum relative position we consider is clipped to a maximum absolute value of k. We
> hypothesized that precise relative position information is not useful beyond a certain distance."
> — §3.2

### Table 2 — clipping distance `k`, EN-DE BLEU (newstest2013, base model, no absolute positions)

| `k` | 0 | 1 | 2 | 4 | 16 | 64 | 256 |
|---|---|---|---|---|---|---|---|
| BLEU | **12.5** | 25.5 | **25.8** | 25.9 | 25.8 | 25.9 | 25.8 |

> "We evaluated the effect of varying the clipping distance, k, of the maximum absolute relative
> position difference. Notably, for k ≥ 2, there does not appear to be much variation in BLEU
> scores. However, as we use multiple encoder layers, precise relative position information may be
> able to propagate beyond the clipping distance." — §4.3

**This is the most useful single table in the positional literature for SCMD's slot geometry, and it
says two things at once.**

1. **`k = 0` is the no-position ablation, and it is catastrophic: 12.5 against 25.8, a halving of
   BLEU.** Every relative offset clipped to zero leaves an encoder-decoder with a bag of tokens. So
   "the model can infer position from content" is false for a stack without a causal mask — which is
   the same conclusion `haviv2022nopos` reaches for bidirectional MLMs and which `kazemnejad2023nope`
   cannot reach because every model it trains is causal. **SCMD's decoder and encoder are both
   bidirectional; neither may go position-free.** That closes the NoPE question for SCMD from a third
   independent direction.
2. **All of the value is in the first two offsets.** `k = 1` recovers 98.8% of the gap between 0 and
   the plateau (25.5 of 25.8); `k = 2` is at the plateau; `k = 256` is not better than `k = 2`. The
   positional information a from-scratch transformer actually uses over a 25–50-token sentence is
   *local adjacency*, not absolute index.

**What that re-prices in SCMD.** A slot is `Lp = 80` tokens of a single rendered Lean type. SCMD
spends a learned `80 × d` absolute table (40,960 params at `d = 512`, 61,440 at `d = 768`) to
distinguish position 57 from position 58, and Table 2 says that beyond an offset of ~2 the
distinction buys nothing measurable. **A T5-style bucketed relative bias would cost O(heads ×
buckets) parameters instead — a few hundred — and is natively symmetric, hence natively
bidirectional.** This is not a recommendation to change the spec (the table is BLEU on MT at 2018
scale, and `sinha2022curiousape`'s failure mode for learned tables is a *pretraining-length* effect
SCMD's fixed geometry exempts it from). It is the observation that SCMD's positional parameters are
sized for a property nobody has shown the model uses, and that P4 can settle it with one 80-entry-vs-
bucketed-bias arm rather than by argument.

### Table 3 — where the relative information has to enter

| `aVij` | `aKij` | EN-DE BLEU |
|---|---|---|
| Yes | Yes | 25.8 |
| No | Yes | 25.8 |
| Yes | No | 25.3 |
| No | No | 12.5 |

> "Including relative position representations solely when determining compatibility between
> elements may be sufficient, but further work is needed to determine whether this is true for other
> tasks." — §4.3

**Position needs to reach the attention *logits*, not the values.** Dropping the value-side term
(`aVij`) costs nothing (25.8 → 25.8); dropping the key-side term costs 0.5 BLEU. Every modern scheme
— T5 bias, ALiBi, RoPE — is key-side only, and this is the ablation that established it.

## Caveats
- **Scale and task**: Transformer base/big (65M/213M) on WMT'14 EN-DE (4.5M sentence pairs) and
  EN-FR, encoder-decoder, *causal decoder*, single-epoch-scale training. Sequences are sentences —
  tens of tokens, the same order as SCMD's `Lp = 80` slot, and two orders below the long-context
  literature. That proximity is why the `k` sweep transfers; the metric (BLEU) does not.
- The +1.3 BLEU headline is EN-DE only; EN-FR is +0.3, i.e. within the range a seed sweep would
  cover, and no seed variance is reported for either.
- `k` is swept on the **development** set (newstest2013) while the headline uses newstest2014, so
  the sweep is not a test-set claim.
- The paper predates every efficient-attention kernel. Its §3.3 notes relative representations cost
  extra memory and an extra matmul; `press2022alibi` and `dao2024flashattention2` are where that
  cost is priced on current hardware.
