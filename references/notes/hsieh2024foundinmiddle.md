# hsieh2024foundinmiddle — Found in the Middle: Calibrating Positional Attention Bias Improves Long Context Utilization

Cheng-Yu Hsieh, Yung-Sung Chuang, Chun-Liang Li, Zifeng Wang, Long T. Le, Abhishek Kumar,
James Glass, Alexander Ratner, Chen-Yu Lee, Ranjay Krishna, Tomas Pfister
(U. Washington / MIT / Google Cloud AI Research)
Findings of ACL 2024 · arXiv:2406.16008 · fetched 2026-08-03 · `pdf/2406.16008.pdf`

## Substantiates
- **whitepaper §5.1 / §9's shuffled ablation — question (d): does SCMD's permutation invariance
  remove the `liu2024lostinmiddle` effect entirely, or only its position half?** This is the paper
  that *decomposes* the effect, and its decomposition is what makes the question answerable rather
  than a matter of opinion.
- **§10 R2** — it also supplies the mechanism by which a distractor gets selected: attention that
  tracks position rather than relevance.

## Verified quotes

> "we establish a connection between lost-in-the-middle to LLMs' intrinsic attention bias: LLMs
> exhibit an U-shaped attention bias where the tokens at the beginning and at the end of its input
> receive higher attention, regardless of their relevance." — abstract

> "we find that models often demonstrate a U-shaped attention distributions, with higher attention
> values assigned to the beginning and end of the input prompt. This correlates well with the
> U-shaped RAG performance observed in prior literature" [Liu et al., 2023] — §1

### The decomposition — the reason this entry exists

> "In Sec. 2, we find that there are two main forces driving the model attention assigned to
> different documents of an input prompt: (a) where the document locates within the entire input,
> and (b) the relevance of the document." — §3.1

The model is additive: attention to document `k` = `rel(x_doc) + bias(k) + ε`, with `bias` a function
of position alone and `rel` of content alone.

> "the linear model results in decently high correlation, 0.76, suggesting its effectiveness despite
> the simplicity." — §3.1

> "In Table 2, we see that the percentage of valid example pairs are decently high, 83% and 72%
> respectively, for both conditions, providing supports to our hypothesis." — §3.1

**Answer to (d), first half: if attention decomposes as `rel + bias(k)`, then in SCMD `bias(k)` is
constant in `k` by construction and cancels exactly.** Every premise slot is embedded by the same
encoder with the same positional table, and the slot's index enters nothing. There is no `k` for
`bias` to be a function of. **SCMD does not mitigate lost-in-the-middle; it does not instantiate the
term.** That is a stronger statement than "the shuffle averages it out" — an averaged bias still has
variance across draws, whereas an absent one does not — and it is the version §5.1 should claim.

**Answer to (d), second half — the residual, and it is real.** The decomposition is over *documents*
at *slot granularity*. Two residual position dimensions survive in SCMD:

1. **Within-slot position.** Each slot has its own learned `0..79` table, so `bias` is constant
   across slots but *not* across the 80 tokens inside one. A premise whose distinguishing content
   lands late in a long rendering is in a different attention regime from one whose content is at
   token 3. With a SOURCE mean of 34.483 tokens [m] against `Lp = 80`, most slots' real content sits
   in the first half, so this is a within-slot head-vs-tail effect, not a middle effect.
2. **The `<pad>` tail.** Roughly half of every slot is padding. This paper's `bias(k)` is estimated
   with a *dummy document* precisely because a content-free span still absorbs attention mass —
   which is the mechanism `gu2025attentionsink` studies directly. **SCMD's 5,248-position encoder
   memory contains ~2,600 content-free positions the decoder cross-attends over, and nothing in the
   library measures what a masked-diffusion decoder does with them.** That is the honest residual,
   and it is a P4 instrumentation item (per-position cross-attention mass over `<pad>` vs content),
   not a design flaw.

### Table 3 — Recall@3 on NaturalQuestions, gold document placed in the middle

| method | K = 10 | K = 20 |
|---|---|---|
| Vanilla attention | 0.3638 | 0.2052 |
| Query generation | 0.6851 | 0.5815 |
| Relevance generation | 0.5521 | 0.4012 |
| **Calibrated attention** | **0.7427** | **0.6832** |

**Removing `bias(k)` roughly doubles the model's ability to find a middle-placed gold document, and
the gap widens with `K` (0.20 → 0.68 at K = 20).** SCMD's `K` is 64 — three times this paper's
largest setting. The scaling direction is the argument for structural invariance rather than
post-hoc calibration: calibration recovers most of the loss at K = 20 and the uncalibrated baseline
is already at 0.21 there.

> "we show found-in-the-middle not only achieves better performance in locating relevant information
> within a long context, but also eventually leads to improved retrieval-augmented generation (RAG)
> performance across various tasks, outperforming existing methods by up to 15 percentage points."
> — abstract

## Caveats
- **Decoder-only causal LLMs at 7B–13B** (Vicuna-7b-v1.5-16k, Tulu-2-7b), off-the-shelf, no
  training. The U-shape is measured in models whose causal mask and RoPE are the mechanism
  `wu2025positionbias` blames for it; SCMD has neither in its encoder. **The "regardless of
  relevance" bias is therefore not a universal fact about transformers — it is a fact about causally
  masked ones with relative encodings**, and this paper does not run the control.
- The additive model is validated at 83%/72% of pairs and 0.76 rank correlation — good, not exact.
  A residual interaction term is not excluded, and would not cancel under SCMD's invariance the way
  the additive one does.
- `K = 10` and `K = 20` documents; nothing at SCMD's 64.
- Every number is inference-time. There is no from-scratch training arm anywhere in the paper.
