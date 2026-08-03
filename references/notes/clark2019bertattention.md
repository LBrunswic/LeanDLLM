# clark2019bertattention — What Does BERT Look At? An Analysis of BERT's Attention

Kevin Clark, Urvashi Khandelwal, Omer Levy, Christopher D. Manning (Stanford · Facebook AI Research)
BlackboxNLP @ ACL 2019 · arXiv:1906.04341 · fetched 2026-08-03 · `pdf/1906.04341.pdf`

## Substantiates
- **whitepaper §5.1/§5.2 and the G.2 second pass's F6 residual 2 — does a *bidirectional* stack dump
  attention onto content-free positions?** SCMD's decoder cross-attends over 5,248 encoder
  positions of which roughly half are `<pad>` (F2). This is the original measurement of the
  phenomenon, in the architecture family SCMD's encoder belongs to, with a number.
- **§5.2 — why an "attend to nothing" escape matters.** The no-op reading of `[SEP]` attention is the
  observation `bondarenko2023quantizable` later turns into a mechanism and a fix, and it is the
  bidirectional-encoder counterpart of the sink `gu2025attentionsink` studies in causal LMs.

## Verified quotes

> "A surprisingly large amount of BERT's attention focuses on the deliminator token [SEP], which we
> argue is used by the model as a sort of no-op." — §1

> "We extract the attention maps from BERT" — §3 (setup: 1000 random Wikipedia segments,
> `[CLS]<paragraph-1>[SEP]<paragraph-2>[SEP]`, most segments 128 tokens)

> "Interestingly, we found that a substantial amount of BERT's attention focuses on a few tokens
> (see Figure 2). For example, over half of BERT's attention in layers 6-10 focuses on [SEP]." — §3.2

> "since most of our segments are 128 tokens long, the average attention for a token occurring twice
> in a segments like [SEP] would normally be around 1/64" — §3.2

**That is the ratio to carry: `[SEP]` is 2 of 128 positions (1.6%) and absorbs >50% of the attention
in five consecutive layers — a ~32× over-allocation to two content-free tokens.**

> "A similar pattern occurs for the uncased BERT model, suggesting there is a systematic reason for
> the attention to special tokens rather than it being an artifact of stochastic training." — §3.2

### Why it is a no-op and not aggregation

> "If this explanation were true, we would expect attention heads processing [SEP] to attend broadly
> over the whole segment to build up these representations. However, they instead almost entirely
> (more than 90%; see bottom of Figure 2) attend to themselves and the other [SEP] token." — §3.2

> "qualitative analysis (see Figure 5) shows that heads with specific functions attend to [SEP] when
> the function is not called for. For example, in head 8-10 direct objects attend to their verbs. For
> this head, non-nouns mostly attend to [SEP]. Therefore, we speculate that attention over these
> special tokens might be used as a sort of "no-op" when the attention head's function is not
> applicable." — §3.2

> "Starting in layer 5 – the same layer where attention to [SEP] becomes high – the gradients for
> attention to [SEP] become very small. This indicates that attending more or less to [SEP] does not
> substantially change BERT's outputs, supporting the theory that attention to [SEP] is used as a
> no-op for attention heads." — §3.2

## Caveats
- **This is analysis of one released checkpoint** (`BERT-base`, 12 layers × 12 heads, 144 heads),
  not a controlled architecture experiment. Everything here is descriptive; nothing is ablated.
- Self-attention inside an encoder, **not encoder–decoder cross-attention**, which is where SCMD's
  `<pad>` question actually lives (`mutisya2026attentionsinks` is the cross-attention measurement).
- `[SEP]` is a **learned, high-frequency, always-present** token. SCMD's `<pad>` is
  always-present and higher-frequency still (~2,600 of 5,248 positions), which makes the mapping
  strong — but `[SEP]` also carries a real segmentation role, and `<pad>` carries none.
- Data is English Wikipedia at 128 tokens; input words are not masked ("we do not mask out input
  words or as in BERT's training"), so this is the model off-distribution from its own objective.

## What it settles for SCMD

1. **A bidirectional masked-LM encoder demonstrably parks the majority of its attention on
   content-free positions, and does so systematically across seeds and casings.** The G.2 second
   pass recorded F6's `<pad>` residual as *"unmeasured anywhere"*. It is measured here for
   self-attention, and the answer is "yes, massively" — 1.6% of positions taking >50% of the mass in
   layers 6–10. **SCMD's encoder ships 2,600 always-present content-free positions and its decoder
   cross-attends over all of them.** This is the strongest prior available that the mass will land
   there.
2. **But the gradient evidence says the mass is *inert*, and that changes what P4 should conclude
   from a large number.** Attention to `[SEP]` has near-zero gradient from layer 5 on — so a large
   `<pad>` attention fraction is evidence the heads found a no-op, not evidence that capacity is
   being wasted on padding. `kobayashi2020attention` makes this quantitative and supplies the right
   instrument.
3. **The one-line P4 instrument, refined.** Do **not** log raw cross-attention mass on `<pad>` alone:
   this paper plus `kobayashi2020attention` show that number is expected to be large and does not by
   itself indicate a problem. Log **both** the attention fraction on `<pad>` *and* the norm-weighted
   contribution `‖α·f(x)‖` (see `kobayashi2020attention`); a large first with a small second is a
   healthy no-op, a large *both* is the failure.
4. **It is an argument against masking `<pad>` to −∞ without replacement.** If the pad positions are
   removed from the softmax and no other no-op target exists, the heads have to manufacture one out
   of a real premise slot — and in SCMD a premise slot is a *selection* target, so a manufactured
   sink there is directly on R2's and R9's failure path.
