# hsia2025ragged — RAGGED: Towards Informed Design of Scalable and Stable RAG Systems

Jennifer Hsia, Afreen Shaikh, Zhiruo Wang, Graham Neubig
arXiv:2403.09040 · fetched 2026-08-03 · `pdf/2403.09040.pdf`

## Substantiates
- **whitepaper §7.1 / §5.2** — the choice of `K`. This is the only paper in the lane that treats
  "how does quality scale with the number of retrieved items" as its object of study rather than as
  a figure, and it finds the answer is a property of the *consumer*, not of the retrieval.
- **§10 R2** — noise sensitivity as the thing that decides whether K=64 helps or hurts.

## Verified quotes

> "Our analysis reveals that reader robustness to noise is the key determinant of RAG stability and
> scalability. Some readers benefit from increased retrieval depth, while others degrade due to
> their sensitivity to distracting content." — abstract

> "Improve-then-Plateau Models Models such as F LAN and GPT-3.5 improve as k increases and plateau
> around k = 10. For these models, increasing k maximizes performance without significant risk of
> degradation." — §5

> "Peak-then-Decline Models In contrast, models like LL A M A and C LAUDE -3-H AIKU peak at small k
> (around k < 5) but degrade as k increases due to their sensitivity to retrieval noise. For these
> models, a small k is optimal" — §5

**The taxonomy is architecturally predictive, and SCMD lands on the good side.** The
*improve-then-plateau* readers are the FLAN encoder-decoders and GPT-3.5; the *peak-then-decline*
readers are decoder-only Llama/Claude. SCMD is an encoder-decoder that additionally sees 64 slots
in **every training example**, so it is trained into the robust class rather than hoping for it.

> "F LAN models outperform no-context baselines even without gold passages. They seem better than
> other readers at processing partial clues from these non-gold passages. For example, on NQ with
> k = 5, the FLAN models achieve 20% accuracy when no gold paragraphs are retrieved" — §6

Relevant to SCMD's `sibling` tier and to GAP-M2-012: a near-miss premise from the target's own file
is not merely noise, and a model can extract signal from it. That cuts both ways — it is also how a
model learns to answer without the gold premise, which is what §9's premise-precision ablation is
for.

**The `K` question RAGGED leaves open for SCMD, precisely.** The plateau at `k ≈ 10` is measured for
*prompted* readers with a single gold document. SCMD's K=64 is justified by S3's **0.99985 coverage
at K=64** — a *sufficiency* requirement, not a quality-scaling one: the slot budget must be large
enough that the gold dependency set fits, and mean `|deps|` is 2.5955 with a tail. Those are
different arguments and the project should not conflate them. **The cheap experiment this note
argues for: run the pilot at K ∈ {16, 32, 64} with coverage held constant on the K=16 subset, and
read verified pass@1.** If SCMD is improve-then-plateau, K=16 is nearly free and cuts the encoder
(64% of forward FLOPs) by 4×; if it is peak-then-decline, K=64 is actively harmful and the
`retrieval_hard` mixture is the cause.

## Caveats
- **Every reader is a prompted, pretrained model at 7B–11B or an API model** (FLAN-T5-XXL 11B,
  FLAN-UL2 20B, Llama-2 7B/70B, GPT-3.5, Claude-3-Haiku). None is trained on the k-document format,
  which is the single largest difference from SCMD and the one `wang2025blockattention` shows can be
  worth 20 points. The taxonomy is about *inference-time* robustness.
- **The measurement is unigram F1 on NQ / HotpotQA / BioASQ.** SCMD's gate is verified pass@1 with a
  Lean verifier — a metric that cannot be partially satisfied, so the "partial clues" mechanism above
  has no analogue at the metric level.
- **The RSS/RSC metrics are the paper's own construction** with hand-set `ϵ = 0.5` and `k = 5`; the
  paper argues they are robust to reasonable choices but they are not standard, and the two
  qualitative classes are the durable part.
- **k ranges over 1–50.** K=64 is outside it.
