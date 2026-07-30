# lee2019settransformer — Set Transformer: A Framework for Attention-based Permutation-Invariant Neural Networks

Juho Lee, Yoonho Lee, Jungtaek Kim, Adam R. Kosiorek, Seungjin Choi, Yee Whye Teh
ICML 2019 · arXiv:1810.00825 · `pdf/1810.00825.pdf`

## Substantiates
- **whitepaper §5.1** — the attention-based route to permutation invariance that SCMD actually uses,
  and the efficiency argument for not doing full cross-premise attention.

## Relevance
- Establishes that attention blocks without positional encoding are permutation-equivariant, and
  that pooling them yields invariance — the precise mechanism whitepaper §5.1 relies on.
- Its ISAB (induced set attention block) exists to avoid the O(n²) cost of self-attention over set
  elements. Whitepaper §5.1 solves the same cost problem differently, by *forbidding* cross-premise
  attention entirely (64 × 32² ≈ 65k pair-ops vs 2048² ≈ 4.2M).

## Caveats
- SCMD's choice is **stronger than Set Transformer**: Set Transformer permits interaction *between*
  set elements while remaining equivariant; SCMD forbids it. That buys exact invariance and 64×
  cheaper encoding, but means **no premise can be encoded in the context of another** — a premise
  whose relevance depends on a second premise (e.g. two lemmas that only compose) cannot be
  represented jointly at encode time. The decoder must do all such composition through
  cross-attention. This is a real expressivity cost the whitepaper does not discuss.
