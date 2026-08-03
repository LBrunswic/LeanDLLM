# alayrac2022flamingo — Flamingo: a Visual Language Model for Few-Shot Learning

Jean-Baptiste Alayrac, Jeff Donahue, Pauline Luc, Antoine Miech, Iain Barr, Yana Hasson, Karel Lenc,
Arthur Mensch, Katie Millican, Malcolm Reynolds, Roman Ring, Eliza Rutherford, Serkan Cabi,
Tengda Han, Zhitao Gong, Sina Samangooei, Marianne Monteiro, Jacob Menick, Sebastian Borgeaud,
Andrew Brock, Aida Nematzadeh, Sahand Sharifzadeh, Mikolaj Binkowski, Ricardo Barreira,
Oriol Vinyals, Andrew Zisserman, Karen Simonyan (DeepMind)
NeurIPS 2022 · arXiv:2204.14198 · fetched 2026-08-03 · `pdf/2204.14198.pdf`

## Substantiates
- **whitepaper §5.1/§5.3 — cross-attention design.** Two ablated design decisions SCMD has to make
  and currently makes implicitly: (a) **how to initialise the cross-attention pathway** so it does
  not disrupt the residual stream at step 0, and (b) **how often to insert cross-attention layers**.
- **R9** — the tanh-gate is the closest published mechanism to "balance a second, structurally
  different signal path entering an existing stream", which is R9's shape one level up from the
  softmax.

## Verified quotes

> "we use a tanh-gating mechanism [41]. This multiplies the output of a newly added layer by
> tanh(𝛼) before adding it to the input representation from the residual connection, where 𝛼 is a
> layer-specific learnable scalar initialized to 0." — §2.2

The pseudocode in Figure 4 makes the shape explicit:

> "y = y + tanh(alpha_xattn) * attention(q=y, kv=x)" — Fig. 4

> "We ablate the use of the 0-initialized tanh gating when merging the cross-attention output to the
> frozen LM output in row (iii). Without it, we see a drop of 4.2% in our overall score. Moreover,
> we have noticed that disabling the 0-initialized tanh gating leads to training instabilities." — §3.3

**A learnable scalar gate initialised to zero on the cross-attention residual costs one parameter
per layer and is worth 4.2% plus the removal of an instability.** At `α = 0` the model starts as
pure self-attention over the (masked) proof and *learns* how much premise memory to admit, per
layer. For SCMD this is attractive for a reason Flamingo does not have: SCMD's cross-attention
attends over **65 concatenated independent sequences**, 64 of which are mostly distractors, so the
signal-to-noise on that pathway at initialisation is far worse than Flamingo's 64 visual tokens.

> "In row (v), we ablate the frequency at which we add new GATED XATTN-DENSE blocks. Although adding
> them at every layer is better, it significantly increases the number of trainable parameters and
> time complexity of the model. Notably, inserting them every fourth block accelerates training by
> 66% while only decreasing the overall score by 1.9%." — §3.3

**Every-layer cross-attention is the quality-optimal choice; sparsity is purely a cost trade.**
Flamingo took every-4th for a 32-layer LM and every-7th for an 80-layer one. **SCMD's decoder is 6
(pilot) / 8 (main) layers** — far below the depth at which the trade becomes attractive, so
**cross-attention at every decoder layer is the right default** and the Flamingo sparsity result
should not be cited as a reason to thin it. (`dejong2023fido` reaches the opposite operating point
from a *cost* argument at 24 decoder layers; both agree the variable is decoder depth.)

> "We further compare in row (vi) the Perceiver Resampler to a MLP and a vanilla Transformer given a
> parameter budget. Both underperform the Perceiver Resampler while also being slower." — §3.3

On the brief's "is a *pooled* set-element representation enough, or is per-token memory needed?":
Flamingo's answer is a middle option — a learned-query resampler compressing a variable-size feature
map to a **fixed 64 latent tokens**, which beats both an MLP pool and a plain transformer at matched
parameters. SCMD's `K=64 × Lp=80 = 5,120`-token memory is the *uncompressed* extreme; a resampler
that maps each premise's 80 tokens to a handful of latents is the untested middle ground and would
cut the cross-attention key count by ~10×.

## Caveats
- **The LM is frozen and pretrained (1.4B–70B); SCMD trains everything from scratch.** Flamingo's
  primary motivation for 0-init gating is **catastrophic forgetting** — row (viii) shows −12.9% if
  the LM is trained from scratch instead. That motivation *does not apply to SCMD at all*. What may
  transfer is the secondary, mechanistic observation ("disabling ... leads to training
  instabilities"): a randomly-initialised cross-attention writing into a residual stream at step 0.
  **This is the weakest-grounded recommendation in this note and should be treated as a cheap
  experiment (one scalar per layer), not an established result.**
- **Vision-language, 80B parameters, evaluated on 16 multimodal benchmarks.** No LM loss, no
  diffusion, no theorem proving, and the ablation table is at 3.2B with single runs and no seed
  variance reported — so 1.9% and 4.2% have no stated noise floor.
- The Perceiver Resampler compresses **spatio-temporal visual features**, which are far more
  redundant than 80 tokens of a Lean type signature. Its ~10× compression ratio should not be
  assumed to transfer.
- Cross-attention here is inserted into a **causal** LM; SCMD's decoder is bidirectional.
