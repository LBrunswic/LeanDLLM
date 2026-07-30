# vinyals2015pointer — Pointer Networks

Oriol Vinyals, Meire Fortunato, Navdeep Jaitly · NeurIPS 2015 · arXiv:1506.03134 · `pdf/1506.03134.pdf`

## Substantiates
- **whitepaper §5.3** — the pointer head. The whitepaper describes pointer logits as
  `⟨W_q h_t , W_k pool(β_i)⟩/√d` and an output softmax over `[vocab ; K pointers]`, with no citation.
  This is the origin of that mechanism.

## Relevance
- Pointer Networks solve exactly the problem §5.3 needs solved: producing outputs that are
  **indices into a variable-length input set** rather than symbols from a fixed vocabulary, using
  attention scores directly as the output distribution. This is what makes SCMD's property (1)
  — generalisation to premises never seen in training, no name needed in-vocabulary — work.
- The union of a fixed vocabulary with a pointer distribution (SCMD's joint softmax) is the
  copy-mechanism pattern (cf. CopyNet / pointer-generator).

## Caveats
- Pointer Networks are autoregressive with a single pointer per step. SCMD emits pointers at
  arbitrary positions **in parallel** under diffusion, and mixes them with vocab tokens in one
  softmax. The extension is natural but the training dynamics (pointer vs vocab logit competition
  under a `1/t`-weighted masked objective) are untested — a plausible failure mode not in §10's
  risk table.
