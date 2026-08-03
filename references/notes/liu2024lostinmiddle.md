# liu2024lostinmiddle — Lost in the Middle: How Language Models Use Long Contexts

Nelson F. Liu, Kevin Lin, John Hewitt, Ashwin Paranjape, Michele Bevilacqua, Fabio Petroni,
Percy Liang
TACL 2024 · arXiv:2307.03172 · fetched 2026-08-03 · `pdf/2307.03172.pdf`

## Substantiates
- **whitepaper §5.1** — the reason permutation invariance over `BASE` is worth having *structurally*
  rather than hoping a model learns it. This is the paper that quantifies how much an item's
  position among K retrieved candidates changes whether it gets used.
- **§7.1 / §9 (`shuffled` ablation)** — the effect SCMD's `shuffled` arm is supposed to measure zero
  of. Without a paper showing the effect is large in non-invariant models, a null result in the
  ablation means nothing.
- **§7.1 / R2** — the K-saturation number.

## Verified quotes

> "we observe a distinctive U-shaped performance curve (Figure 1); language model performance is
> highest when relevant information occurs at the very beginning (primacy bias) or end of its input
> context (recency bias), and performance significantly degrades when models must access and use
> information in the middle of their input context" — §1

> "For example, when relevant information is placed in the middle of its input context,
> GPT-3.5-Turbo's performance on the multi-document question task is lower than its performance when
> predicting without any documents (i.e., the closed-book setting; 56.1%)." — §1

**The magnitude that makes SCMD's invariance claim worth stating.** Moving one document from the
edge of a 20-document context to its middle drops a strong model *below what it scores with no
documents at all*. Whatever else `BASE` slot ordering could be worth, this is the size of the bias a
non-invariant architecture inherits for free. SCMD encodes each slot independently with no
cross-premise position, so the effect is **structurally 0** — and §9's `shuffled` ablation should be
pre-registered to *assert* exactly that (a bit-identical output under slot permutation), not merely
to report a small delta.

> "Encoder-decoder models are relatively robust to changes in the position of relevant information
> within their input context, but only when evaluated on sequences within its training-time sequence
> length. When evaluated on sequences longer than those seen during training, we observe a U-shaped
> performance curve" — §1

**Directly SCMD-shaped and directly favourable.** SCMD is an encoder-decoder that is *always* at its
training-time sequence length by construction (`K=64, Lp=80, Lt=128, Ly=384`, padded, never
extrapolated). This is the regime the paper singles out as robust.

> "we find that model performance saturates long before retriever recall saturates, indicating that
> current models fail to effectively use additional retrieved documents—using 50 documents instead
> of 20 retrieved documents only marginally improves performance (∼1.5% for GPT-3.5-Turbo and ∼1%
> for claude-1.3)." — §1

> "ranked list truncation (retrieving fewer documents when appropriate; Arampatzis et al., 2009) may
> be promising directions for improving how language-model-based readers use retrieved context." — §5

**A challenge to K=64.** In-context readers saturate around K≈20; 20→50 buys ~1–1.5%. `izacard2021fid`
is the counter-evidence (a *trained* FiD keeps improving to K=100), and the difference is exactly
whether the model was trained to consume K items or merely prompted with them. SCMD is trained with
64 slots in every example, so it sits on the FiD side — but the two papers bracket the answer and
neither settles it for a 47M from-scratch model. **Worth a cheap ablation at P4: pilot at K ∈ {16,
32, 64} and read verified pass@1, not loss.** SCMD's own S3 measurement makes this concrete —
mean `|deps|` is **2.5955** and K=64 coverage is 0.99985, so 61 of 64 slots are distractors on
average, and the corpus already tells you the useful signal is concentrated in a handful of slots.

## Caveats
- **All models are large instruction-tuned decoder-only LMs prompted zero-shot** (GPT-3.5-Turbo,
  Claude-1.3, MPT-30B, LongChat-13B), plus Flan-T5-XXL / Flan-UL2 as the encoder-decoder arm. None
  is trained on the task, none is under 3B, none is masked-diffusion. Every number is about
  *prompting*, not about *architecture-with-training*.
- **The U-shape is a property of a single concatenated causal context.** SCMD has no such context —
  the memory is a concatenation of independently-encoded blocks with no cross-block position — so
  the *mechanism* does not exist in SCMD, which is the point. It cannot be used to predict any SCMD
  quantity; it can only justify a design choice already made.
- **The K-saturation figure is for a reader that must read all K in one causal pass.** FiD-style
  independent encoding is the architecture the paper does not test.
