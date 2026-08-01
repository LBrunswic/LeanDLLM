# see2017pointergen — Get To The Point: Summarization with Pointer-Generator Networks

Abigail See, Peter J. Liu, Christopher D. Manning · ACL 2017
arXiv:1704.04368 · fetched 2026-08-01 · `pdf/1704.04368.pdf`

## Substantiates
- **whitepaper §10 R9 — and it supplies R9's own named remedy.** R9's action column reads *"rescale
  pointer logits at init; **ablate a separate pointer-vs-vocab gate**; no literature precedent to
  fall back on"*. The gate has a precedent, and this is it: `p_gen`, a scalar soft switch, learned,
  computed from the decoder state and the context vector.
- **§5.3 — the pointer head.** §5.3 unions vocab and pointer logits in **one softmax**. This paper is
  the alternative design point: keep two distributions and *mix* them by a learned scalar, so the two
  never compete inside a single normalisation.

## Verified quotes
> "Pointer-generator model. For each decoder timestep a generation probability pgen ∈ [0, 1] is" — Figure 3

> "generation probability pgen ∈ [0, 1] for timestep t is" — §2.2

> "pgen = σ (wTh∗ ht∗ + wTs st + wTx xt + bptr )" — §2.2, eq. (8)

> "Next, pgen is used as a soft switch to choose between generating a word from the vocabulary by" — §2.2

> "P(w) = pgen Pvocab (w) + (1 − pgen ) ∑i:w =w ati" — §2.2, eq. (9)

**Why the difference is exactly R9's worry.** SCMD computes one softmax over
`[vocab(32,768) ; pointer(K)]`, so the two heads' logits are normalised against each other and
nothing balances their scales at initialisation — 32,768 tied-embedding logits against 64 bilinear
ones. Under this paper's construction they are normalised *separately* and combined by `p_gen`, so
a scale mismatch shifts the mixture rather than starving one head. That is a structurally different
failure surface, and it is the ablation R9 already asks for.

## Caveats
- **Autoregressive, one pointer per step, RNN encoder-decoder.** The novelty R9 names — emitting
  pointers at arbitrary positions *in parallel* under a `1/t`-weighted masked diffusion objective —
  is genuinely without precedent, and this paper does not remove that. What it removes is the
  narrower claim that the *gate* has no precedent. R9 should be narrowed, not deleted.
- **`p_gen` copies from a source *sequence*; SCMD points into a presented *set*.** The attention
  distribution `ati` here is over source positions with a meaningful order; SCMD's pointer targets
  are permutation-invariant slots. The mixture arithmetic carries over; the attention semantics do
  not.
- **Adding a gate adds a parameter with a K-free shape, which §5.1's reflective assertion permits.**
  The plan asserts "no parameter has a K-sized axis"; a scalar `p_gen` head satisfies that, so the
  ablation is compatible with the invariance construction. Worth knowing before S9 rather than after.
