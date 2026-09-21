# zhang2026lookahead — Lookahead-then-Verify: Reliable Constrained Decoding for Diffusion LLMs under Context-Free Grammars

Yitong Zhang, Yongmin Li, Yuetong Liu, Jia Li, Xiaoran Jia, Zherui Li, Ge Li (Tsinghua University;
Peking University; Beihang University; Beijing Institute of Technology)
2026 · arXiv:2602.00612 · fetched 2026-08-17 · `pdf/2602.00612.pdf`

## Substantiates

- **The structural reason autoregressive grammar machinery does not port to a denoiser, stated
  plainly.** Existing parsers are restricted to processing **complete prefixes** — prefixes
  containing no ungenerated token — which aligns naturally with left-to-right generation and does
  not align at all with a masked diffusion model, where the sequence is a partially-filled array
  with holes anywhere. That one sentence is why lane B needed a separate literature and why
  XGrammar, SynCode and DOMINO are context rather than candidates for SCMD.
- **Its own mechanism is the third design point in the lane.** Rather than exact posterior inference
  (`dang2026automatadiffusion`) or a rejection loop over a language intersection
  (`muendler2025constraineddiffusion`), LAVE performs **lookahead** using the model's own
  distributions to verify a proposed token, preserving the property that intermediate outputs can
  still be extended into valid sentences. That property — *extendability*, not local legality — is
  the right invariant for a denoiser and is the one a naive per-position mask silently loses.
- **It bounds what "reliable" buys**: consistent improvement over existing baselines across four
  dLLMs and three benchmarks. That the lane has four independent 2025–26 entries with four different
  mechanisms is itself the finding — the problem is live, no design has won, and SCMD would be
  adopting into an unsettled area rather than picking up a standard.

## Verified quotes

The mechanism, abstract:

> "performs lookahead using these distributions to efficiently and reliably verify the validity of the proposed token." — abstract

> "This design ensures reliable constraints by reliably preserving the potential for intermediate outputs to be extended into valid sentences. Extensive experiments across four widely used dLLMs and three representative benchmarks demonstrate that LAVE consistently outperforms existing baselines and achieves substantial" — abstract

**Why AR parsers do not port**, §2:

> "These approaches typically rely on grammar parsers" — §2

> "to guarantee the validity of each newly generated token" — §2

> "Existing parsers are generally restricted to processing complete prefixes (i.e., prefixes containing no ungenerated token), which naturally aligns with the" — §2

## Caveats

- **Scale and setting: 2026 preprint, four diffusion LLMs, three structured-generation benchmarks.**
  No proofs, no Lean, and the paper's own DOI placeholder indicates it was not yet through a venue
  at archiving time.
- **"Reliable" is the paper's word and it is not "exact".** `dang2026automatadiffusion` guarantees
  constraint satisfaction by construction for regular constraints; this one verifies proposals
  against a lookahead and reports empirical improvement. Read the three lane-B mechanisms as
  soundness/cost trade-offs, not as a ladder.
- **Lookahead costs forward passes.** SCMD's sampler budget is what every eval campaign is priced
  against — the pass@256 POC and the S17 campaigns are wall-clock-bound — so a mechanism that
  spends extra model evaluations per step is a throughput change, and `jin2026epic` measures how bad
  that gets in general (up to 4× for existing CFG methods).
- **Nothing here addresses the pointer head.** Uniform across lane B.
