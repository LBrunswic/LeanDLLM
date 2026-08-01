# merity2017pointersentinel — Pointer Sentinel Mixture Models

Stephen Merity, Caiming Xiong, James Bradbury, Richard Socher · ICLR 2017
arXiv:1609.07843 · fetched 2026-08-01 · `pdf/1609.07843.pdf`

## Substantiates
- **whitepaper §10 R9.** The second precedent for arbitrating between a pointer and a vocabulary
  head, and the more directly relevant of the two: the gate is not a separate learned scalar but a
  **sentinel** competing inside the pointer's own attention softmax, so the model decides how much
  mass to give the vocabulary by how much it gives the sentinel.
- **§5.3 — the pointer head.** A third design point beside §5.3's single joint softmax and
  `see2017pointergen`'s external mixture.

## Verified quotes
> "even if the context makes the prediction unambiguous. We introduce the pointer sentinel" — abstract

> "standard softmax classifier. Our pointer sentinel-LSTM model achieves state of the art language" — abstract

> "Illustration of the pointer sentinel-RNN mixture model." — Figure 1

> "g is the mixture gate which uses the sentinel to dictate how much" — Figure 1

> "We introduce a mixture model, illustrated in Fig. 1, that" — §2

The paper's own section headings name the two components SCMD would need: **"Mixture gate g"** (§2)
and **"Query"** (§2) — the query being produced by an MLP over the decoder's last output, which is
structurally what §5.3's `W_q · h_t` already is.

## Caveats
- **The sentinel is the cheaper of the two remedies and the better fit.** `see2017pointergen`'s
  `p_gen` needs a new head; a sentinel is one extra learnable vector appended to the pointer keys,
  which in SCMD's terms is one more column in `ptr_k` — and it leaves the output dimension at
  `V + K_max` exactly as §4 and the shard schema freeze it. That makes it the ablation to try first
  under R9, and it costs no schema change.
- **Autoregressive, RNN, one pointer per step.** Same limitation as `see2017pointergen`: neither
  paper emits pointers in parallel, and neither trains under a `1/t`-weighted masked objective. The
  parallel-diffusion setting remains untested, which is R9's real content.
- **A sentinel changes what "pointer mass" means, which R9's own detection depends on.** R9 watches
  for "pointer emissions collapse to ~0 or ~100%", and the S9 gate pins init pointer mass to
  `[0.5, 2.0] × K/(V+K)`. With a sentinel in the pointer softmax the denominator changes and that
  band has to be re-derived, not reused. Worth pinning before the ablation, not after.
