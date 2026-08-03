# press2022alibi — Train Short, Test Long: Attention with Linear Biases Enables Input Length Extrapolation

Ofir Press, Noah A. Smith, Mike Lewis
ICLR 2022 · arXiv:2108.12409 · fetched 2026-08-03 · `pdf/2108.12409.pdf`

## Substantiates
- **whitepaper §5.1 / §8.1** — the *implementation cost* of moving off learned absolute positional
  embeddings. `haviv2022nopos` says the move is worth up to 2.10 ppl at 125M; this paper is where
  the price tag lives, and it is what decides whether the change is worth making on one 4090.
- Not its own headline: **length extrapolation is a declared non-goal for SCMD**, whose geometry is
  fixed at training time. Read this paper for its efficiency table, not its Figure 1.

## Verified quotes

> "Compared to a sinusoidal model trained on the same input length, our method requires no additional
> runtime or parameters and incurs a negligible (0–0.7%) memory increase. ALiBi can be implemented
> by changing only a few lines of existing transformer code." — §1

> "The speed differences between our method and the sinusoidal are within 1% during training and 3%
> for inference, which is insignificant on our hardware. ALiBi uses 100MB of extra memory when
> training on input lengths 1024 and 3072 in this setting." — Figure 2 caption

> "there is no runtime penalty when using our method since we add no operations to the network." — §3

**ALiBi is free.** A non-learned additive bias `−m·|i−j|` folded into the existing attention mask —
0 parameters, ≤1% training time, ≤100 MB. That is the whole cost, and it is why `haviv2022nopos`'s
2.10 ppl at 125M is an unusually cheap gain to collect if it transfers.

> "However, the better of these, the T5 bias, is considerably slower than the sinusoidal approach and
> uses extra memory and parameters (Figure 2)." — §1

**The counterweight, and it is the one that binds SCMD.** `kazemnejad2023nope` ranks T5's relative
bias first among explicit schemes and it is the only bidirectionally-native option — but this paper
measures it as the *most expensive* of the four and reports it ran out of memory on a 32 GB GPU at
their setting. SCMD has 24 GB and a 5,248-position memory. **The decision this forces:** T5 bias's
cost is `O(L²)` bias lookups per layer per head, which at SCMD's encoder shape is
`64 × 80² + 128² ≈ 426k` entries — *trivial*, because SCMD's sequences are short and independent.
The T5-bias memory blowup that stopped this paper is a property of long single sequences, and SCMD
does not have one. **T5 relative bias is affordable in SCMD's encoder and decoder self-attention
precisely because of the block-diagonal geometry**, which is a non-obvious consequence of the
independent-encoding design and worth recording.

> "Vaswani et al. (2017) discussed two options for embedding positions into vectors to be added to
> word embeddings: learning embeddings for specific positions and unlearned sinusoidal embeddings.
> They observed similar performance between these two" — §3

The learned-vs-sinusoidal question was a wash in 2017 and remains close (`haviv2022nopos` Table 2:
0.55 ppl at 125M). The interesting gap is absolute-vs-relative, not learned-vs-fixed.

## Caveats
- **The paper's entire contribution is length extrapolation, which SCMD explicitly does not need.**
  Its same-length comparisons are incidental and mostly about efficiency. Do not cite Figure 1 for
  anything in SCMD.
- **Causal decoder-only LMs (Baevski–Auli 16×1024 on WikiText-103, and a 1.3B GPT-3-XL-shaped model
  on the Pile), perplexity only.** ALiBi's linear bias encodes *recency*, which is a
  direction-dependent prior that a bidirectional stack cannot use as published — a symmetric variant
  (`−m·|i−j|` both ways) is the obvious adaptation but is not what was measured here or anywhere in
  this lane.
- **The bias slopes `m` are a hand-chosen geometric sequence** tuned on WikiText-103 and reused
  unchanged. At 8 heads and `d_head = 64` (SCMD's pilot) the published slope set applies directly,
  but nothing validates it for sequences of 80 tokens.
- **Cross-attention is not addressed at all.** SCMD's decoder→memory cross-attention has no
  meaningful `|i−j|`; whatever scheme is chosen applies to the three self-attention stacks only, and
  the cross-attention stays positionless either way.
