# gu2025attentionsink — When Attention Sink Emerges in Language Models: An Empirical View

Xiangming Gu, Tianyu Pang, Chao Du, Qian Liu, Fengzhuo Zhang, Cunxiao Du, Ye Wang, Min Lin
(Sea AI Lab, Singapore / National University of Singapore)
ICLR 2025 · arXiv:2410.10781 · fetched 2026-08-03 · `pdf/2410.10781.pdf`

## Substantiates
- **whitepaper §5.2 — the attention softmax.** The brief asks about "softmax variants and attention
  sinks". This is the controlled study: **~60M-parameter LMs pretrained from scratch**, sweeping
  optimisation, data, loss and attention-operation variants to find what causes a sink. It is one of
  the very few architecture papers whose *base* configuration is at SCMD's scale.
- **R5 / R10** — bears on whether SCMD's decoder needs an explicit "attend to nothing" escape when
  cross-attending over 64 mostly-irrelevant premise slots.

## Verified quotes

> "Following Liu et al. (2024a), we set hidden dimension d = 768, block number L = 10, head number
> H = 8, intermediate size of FFN as 1536, resulting in approximately 60M parameters except for word
> embeddings and unembeddings." — §3

`d = 768`, `L = 10`, `H = 8` — SCMD's pilot is `d = 512`, 4+6 = 10 layers, `H = 8`. The base model
here is almost exactly SCMD's shape.

> "with other attention operations, such as sigmoid attention without normalization, attention sinks
> do not emerge in LMs up to 1B parameters." — abstract

**The sink is a consequence of the softmax's normalisation constraint, not of the data or the
task.** Removing the `Σ = 1` requirement removes the sink. This is the mechanism SCMD should reason
from: SCMD's decoder cross-attends over a 5,248-position memory of which typically ~2.6 premises
(mean `|deps|` = 2.5955) are relevant and ~61 slots are distractors. Softmax **must** place all its
mass somewhere, so with no null target the model is forced to manufacture one.

**Where SCMD may already be protected**: the *pointer head* is not a bare softmax over 64 slots — it
shares a joint softmax with 16,384/32,768 vocab logits. The vocab branch is therefore available as
the sink, and no separate null slot is obviously needed. **But that is only true if the two branches
are commensurate at initialisation, which is exactly R9.** If the pointer branch's logits start
~50× larger (see `stollenwerk2026oec`), the "sink" the model finds will be an arbitrary premise slot,
and it will be learned early and be hard to unlearn.

> "with less training data, attention sink disappears." — §5

They constrain training data to 5B, 2.5B, 500M, 200M, 100M and 50M tokens at **fixed batch size and
optimisation steps**, and the sink vanishes at the low end — "Further evidence in Figure 28 shows
that this is not related to overfitting." **SCMD has 31.6M unique tokens**, i.e. below the bottom of
that sweep. On this evidence the sink phenomenon is unlikely to appear in SCMD at all, and the
attention-sink literature (StreamingLLM et al.) is **not** a design input for P4.

> "even γ = 0 in the loss function, attention sink still emerges in LMs. Then a larger γ encourages
> more heads to have attention sink. But further increasing weight decay hurts the optimization,
> leading to less obvious or even no attention sink." — §6

Table 2 (weight decay γ vs sink rate and validation loss):

| γ | 0.0 | 0.001 | 0.01 | **0.1** | 0.5 | 1.0 | 2.0 | 5.0 |
|---|---|---|---|---|---|---|---|---|
| Sink_ε1 (%) | 15.20 | 15.39 | 15.23 | **18.18** | 41.08 | 37.71 | 6.13 | 0.01 |
| valid loss | 3.72 | 3.72 | 3.72 | **3.73** | 3.80 | 3.90 | 4.23 | 5.24 |

**SCMD's `wd = 0.1` sits at the last point where weight decay is free** (3.73 vs 3.72 at γ = 0);
γ = 0.5 already costs 0.07 nats. Useful independently of the sink question, and it directly
contradicts `kim2025perilin`'s suggestion that 10× weight decay (0.33) is an acceptable price for
Pre-LN stability — at 60M it is not.

> "Although this design does not affect the emergence of attention sink, it shifts the sink position.
> ... it appears among these prefix tokens instead of on the first token only." — §6

Under **prefix-LM** (bidirectional over a prefix, which is structurally what SCMD's clean TARGET+BASE
conditioning is), the sink relocates into the prefix. If a sink does form in SCMD, the prediction is
that it lands on a TARGET or BASE position — i.e. it will look like a spurious premise citation.

## Caveats
- **Decoder-only causal LLaMA-style LMs; the sink is defined on causal self-attention over a packed
  document stream.** SCMD's decoder self-attention is **bidirectional with no causal mask**, so the
  "first token" asymmetry that creates the sink does not exist there. The transferable question is
  about **cross**-attention, which this paper does not study.
- **60M excluding embeddings, 5B tokens default.** SCMD is 47M with 31.6M unique tokens × 100
  epochs. The data-scarcity finding is measured with *fixed steps and batch*, i.e. by repetition —
  which is SCMD's regime — but the smallest point is 50M tokens with no repetition study.
- The `Sink_ε1` metric is specific to position-1 sinks in a causal model and has no direct analogue
  for a 64-slot premise memory.
- **Practical conclusion for SCMD is a negative**: do not add a learnable sink token, do not switch
  to sigmoid attention, do not import StreamingLLM machinery. Do log per-slot cross-attention mass
  during the pilot, because if a distractor slot absorbs it the failure will be silent in the loss.
