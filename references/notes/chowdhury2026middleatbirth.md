# chowdhury2026middleatbirth — Lost in the Middle at Birth: An Exact Theory of Transformer Position Bias

Borun D Chowdhury (Meta, London)
arXiv preprint, 10 Mar 2026 · arXiv:2603.10123 (v1) · fetched 2026-08-03 · `pdf/2603.10123.pdf`

**Single-author v1 preprint, no venue.** It earns an entry because it makes the *narrowest* claim of
anything in this lane and therefore the one most useful to SCMD: the U-shape is a property of the
**causal decoder with residual connections**, present at random initialization, independent of the
positional encoding. SCMD's stacks are bidirectional, so the theorem's premise is simply absent.

## Substantiates
- **whitepaper §5.1 and the second pass's F6.** F6 concluded that "the position half of
  lost-in-the-middle is not instantiated" in SCMD, from `hsieh2024foundinmiddle`'s
  `rel + bias(k) + ε` decomposition and `wu2025positionbias`'s two mechanisms. This paper isolates
  which of those mechanisms is *sufficient on its own*, and it is causal masking + residuals —
  neither of which SCMD's encoder or decoder has.
- **R5 (decoding order / parallelism) and §9's shuffled-`BASE` arm.** It says the phenomenon SCMD's
  design removes is architectural, not learned, and therefore cannot be re-introduced by SCMD's data.

## Verified quotes

> "the U-shape is already present at initialization, before any training or positional encoding takes
> effect. It is an inherent geometric property of the causal decoder with residual connections."
> — abstract

> "Causal masking forces a logarithmic divergence of gradient influence at the start of the prompt
> (the Primacy Tail), while residual connections create an isolated" — abstract

> "We validate empirically that untrained Qwen2 and GPT-2 architectures exhibit this U-shape at Step
> 0, and that it is identical" — abstract

> "We prove that causal masking algebraically guarantees a geometric Primacy bias, while residual
> connections guarantee a Recency bias. We empirically validate these equations by demonstrating that
> untrained, deep LLMs (such as a 24-layer Qwen2 architecture) exhibit a massive U-shaped gradient
> topology at Step 0, prior to any training, and that this topology is mathematically identical
> regardless of the presence or absence of RoPE." — §1

> "At initialization, before the network has learned to correlate queries and keys, the expected dot
> product … When passed through a causal Softmax, this yields a uniform distribution over all past
> tokens." — §3.1

> "This matrix is known in mathematics as the Cesàro matrix." — §3.1

> "While the final token can teleport its gradient directly via pure residual connections, and early
> tokens benefit from immense combinatorial compounding, intermediate tokens are forced to rely on
> hybrid paths—trajectories that skip some layers via residuals but are subjected to the fractional
> dilution of the causal mixing matrices in others." — §1

### The scope statement, which is unusually disciplined and is why the entry is safe to use

> "We prove that the U-shape exists at initialization with random weights, arises from causal masking
> and residual connections rather than positional encodings, and persists under standard pretraining.
> We do not claim that it is insurmountable, that RoPE modifications are useless, or that the
> Jacobian norm directly measures retrieval accuracy. This paper derives the architectural baseline;
> evaluating interventions to overcome it is future work." — §1

> "this structural dead zone is an architectural prior, not an insurmountable mathematical limit.
> During training, the optimizer attempts to overcome this structural bias by learning
> data-dependent, non-linear attention weights to route around the topological baseline." — §1

### And the reconciliation with the entry the library already holds

> "their attention-only setting (no residual connections), their model predicts that cumulative
> attention collapses entirely onto the first token—predicting pure primacy rather than the
> empirically observed U-shape. This discrepancy was explicitly identified by the authors as an open
> problem." — §2, on the graph-theoretic result the library holds as `wu2025positionbias`

## Caveats
- **arXiv v1, single author, no peer review, March 2026.** Nothing here has been reproduced
  independently. The empirical validation is two untrained architectures (Qwen2-0.5B at 24 layers,
  GPT-2) measured by input–output Jacobian norm, with a Spearman correlation against the closed form.
- **The model is a linearisation.** The MLP is dropped (its Jacobian is block-diagonal), the score
  pathway is argued to vanish at initialization, and only the value pathway is retained. The theory
  is therefore about the *baseline the optimizer fights*, and the paper says exactly that.
- **The metric is a Jacobian norm, not retrieval accuracy**, and the scope statement disclaims the
  link. It is a statement about gradient routing geometry.
- **Decoder-only, causal, autoregressive.** Nothing in the paper is bidirectional, masked-diffusion,
  or encoder–decoder — which is the point for SCMD, but it also means the transfer is by *absence of
  a premise*, and an absent premise proves nothing about what SCMD's own geometry does.

## What it settles for SCMD

1. **It upgrades F6's conclusion from "the bias term is not instantiated" to "the generating
   mechanism is architecturally absent", and names both halves of the mechanism.** The U-shape needs
   (a) a causal mask, which creates the primacy tail through the Cesàro-matrix mixing, and (b)
   residual connections, which create the recency anchor at the final token. **SCMD has (b) and not
   (a)** — both stacks are bidirectional, and the decoder's cross-attention over the 5,248-position
   memory is unmasked in the slot direction. Without the causal half there is no primacy tail, and a
   recency anchor with no primacy tail is not a U. §5.1 can make this claim in the strong form.
2. **It removes the last positional-encoding hedge from that claim.** The paper's empirical result
   is that removing RoPE from an untrained 24-layer Qwen2 leaves the topology *identical*
   (Spearman ρ = 0.99 between RoPE and No-RoPE in §4). So "SCMD uses a learned absolute table rather
   than RoPE" was never the load-bearing part of the argument in either direction — which also means
   the `wang2021posbert` / `su2024roformer` scheme question and the lost-in-the-middle question are
   **independent**, and can be decided separately.
3. **It supplies the reconciliation the library's own `wu2025positionbias` entry left open.** That
   paper's attention-only, no-residual model predicts pure primacy, not a U, and its authors flagged
   the gap. This one closes it with residuals. Two independent treatments now agree that the
   *causal mask* is the necessary ingredient, which is the ingredient SCMD's design deliberately
   lacks. **That is now a two-source claim, not a one-source one.**
4. **The residual half is a live reminder about `Ly = 384`.** The recency anchor comes from residual
   connections alone, and SCMD's decoder has those. It has no causal mask over the canvas, so the
   anchor has no primacy tail to pair with — but the *canvas* is an ordered sequence and the paper's
   mechanism (the last position teleports its gradient through pure residual paths) does not depend
   on causality. **Worth one diagnostic at P4: per-canvas-position unmasking rate and loss, to check
   the tail of `Ly` is not systematically finalised first.** That is the same instrument §9's AFP/τ
   measurement (`zhong2026parallelism`, S14) already produces, so it is free.
