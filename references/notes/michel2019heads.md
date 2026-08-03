# michel2019heads — Are Sixteen Heads Really Better than One?

Paul Michel, Omer Levy, Graham Neubig
NeurIPS 2019 · arXiv:1905.10650 · fetched 2026-08-03 · `pdf/1905.10650.pdf`

## Substantiates
- **whitepaper §5.2 — head count, split by attention *type*.** The only measurement in the library
  that prices self-attention heads and **cross-attention heads separately**. `tay2022scale` (held)
  reports that `NH` and `d_kv` barely move the Pareto frontier — but it varies them jointly across
  all three attention types in a T5 encoder-decoder.
- **§5.1/§5.3 — how much the model relies on multi-headedness where it reads the premise set.**
  SCMD's cross-attention is the only place the decoder touches the 64 slots.

## Verified quotes

> "the encoder-decoder attention layers are particularly sensitive to pruning, much more than the
> self-" — §1

> "We find that, for most layers, one head is indeed sufficient at test time, even though the
> network was trained with 12 or 16 attention heads." — §3.3

> "some layers do require multiple attention heads; for example, substituting the last layer in the
> encoder-decoder attention of WMT with a single head degrades performance by at least 13.5 BLEU
> points." — §3.3

> "performance drops much more rapidly when heads are pruned from the Enc-Dec attention layers. In
> particular, pruning more than 60% of the Enc-Dec attention heads will result in catastrophic
> performance degradation, while the encoder and decoder self-attention layers can still produce
> reasonable translations (with BLEU scores around 30) with only 20% of the original attention
> heads." — §5

> "encoder-decoder attention is much more dependent on multi-headedness than self-attention."
> — §5

> "in machine translation models, the encoder-decoder attention layers are much more reliant on
> multi-headedness than the self-attention layers, and provided evidence that the relative
> importance of each head is determined in the early stages of training." — §8

## Caveats
- **Ablation of a *trained* model, not an architecture sweep.** Every number is "what happens when
  you delete heads from a converged Transformer", not "what happens when you train with fewer".
  A model trained from scratch with 4 heads is a different object from a 16-head model pruned to 4;
  the paper is explicit that it studies test-time redundancy.
- **WMT En-Fr Transformer-big (16 heads/layer) and BERT-base (12 heads).** Autoregressive MT and
  a bidirectional encoder — neither is masked diffusion, and neither is 47M parameters.
- **The asymmetry is the finding, the thresholds are not.** "60% of cross-attention heads" is a
  property of a 16-head big model on WMT; SCMD has 8 heads at `d_model = 512`, where the
  corresponding fraction is one or two heads.
- **`bhojanapalli2020lowrank`'s theorem cuts the other way** and both are in this library: this
  paper says heads are individually redundant, that one says each head is rank-limited to `d/h` and
  should not be made narrower. They are compatible — redundancy at test time says nothing about the
  rank needed during training — but a P4 proposal to cut head count must answer both.

## What it settles for SCMD
**Do not economise on cross-attention heads, and do not read `tay2022scale`'s "`NH` and `d_kv`
barely matter" as covering them.** The one place the literature separates the three attention types,
it finds a large asymmetry in the same direction `yang2020sublayer` finds for sub-layers:
**cross-attention is the load-bearing path, self-attention is the compressible one.**

For SCMD this is sharper than for MT. The decoder's cross-attention is the *only* mechanism by which
a `BASE` slot reaches the proof canvas — there is no lexical copy channel and no residual path from
the encoder. If the head count is ever cut for throughput (`ainslie2023gqa`, held, is the standing
GQA/MQA proposal and its note already records that the KV-cache saving does not transfer to a
parallel decoder), this note is the reason to cut it in the *self*-attention blocks and leave the
cross-attention at full multi-head width.

The secondary finding — head importance is determined early in training — matters for R8's
instrumentation: a head-utilisation probe is informative in the first epochs and mostly settled
afterwards.
