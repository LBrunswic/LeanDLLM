# ding2024truncations — Fewer Truncations Improve Language Modeling

Hantian Ding, Zijian Wang, Giovanni Paolini, Varun Kumar, Anoop Deoras, Dan Roth, Stefano Soatto
(AWS AI Labs)
ICML 2024 · arXiv:2404.10830 · fetched 2026-08-03 · `pdf/2404.10830.pdf`

## Substantiates
- **whitepaper §5.2 — what SCMD's `Lp` coverage gate is actually trading away.** `Lp = 80` was
  chosen as the smallest `lp_ladder` rung clearing `premise_under_lp_frac_min = 0.90`, landing at
  **0.9439 distinct / 0.967 citation-weighted [m]**. The residual ~5.6% is treated in the gate as a
  coverage number. This paper is the only source found that measures what happens to a model's
  *grounding* when items in its context are cut mid-way, and the answer is that truncation is not a
  proportional loss — it is a hallucination source.
- **§7.1 / R2** — a premise truncated mid-type is not a shortened true statement; it is a
  syntactically incomplete one occupying a slot the model is asked to select from.

## Verified quotes

> "In large language model training, input documents are typically concatenated together and then
> split into sequences of equal length to avoid padding tokens. Despite its efficiency, the
> concatenation approach compromises data integrity—it inevitably breaks many documents into
> incomplete pieces, leading to excessive truncations that hinder the model from learning to compose
> logically coherent and factually consistent content that is grounded on the complete context."
> — abstract

> "Further, truncation reduces the amount of context within each segment, causing next-token
> prediction to be potentially ungrounded to its context, and thus making models more prone to
> hallucination." — §1

> "Empirical results from both text and code pre-training show that our method achieves superior
> performance (e.g., relatively +4.7% on reading comprehension; +16.8% in context following; and
> +9.2% on program synthesis), and reduces closed-domain hallucination effectively by up to 58.3%."
> — abstract

**58.3% of closed-domain hallucination is attributable to truncation in the training data.** That is
the number that re-prices SCMD's `Lp` decision, and it is much larger than the 5.6% of premises
involved would suggest — because the harm is not "the model never saw those premises", it is "the
model learned that a context item can be a fragment which the answer need not be grounded in".

> "Data grouping strategies that preserve the entirety of individual samples have been widely adopted
> for encoder-only and encoder-decoder models" [Liu et al., 2019; Raffel et al., 2020b; Krell et al.,
> 2021] — §1

**Encoder-decoder models never had this problem, and SCMD is an encoder-decoder.** Every slot is one
premise; nothing is concatenated across item boundaries. The paper's *method* is therefore irrelevant
to SCMD and its *diagnosis* is not.

## The question this puts to P4, precisely

The mapping is not exact and the note says so rather than smoothing it over. This paper truncates a
document into two segments that are **both trained on**; SCMD's over-`Lp` premises are handled at
build time, and the corpus record does not, at the time of writing, make it unambiguous whether an
over-length premise is **truncated into a slot** or **excluded (with its citing block dropped)**.
The two are very different under this paper's finding:

- **If SCMD drops the block** — the same policy applied to the 65 unrenderable cited premises and to
  GAP-M2-001's residual — then this paper does not bind, and the 5.6% is a pure coverage loss whose
  only cost is corpus size. Nothing here argues against `Lp = 80`.
- **If SCMD truncates the slot text at 80 tokens**, then ~5.6% of distinct premises (and 3.3%
  citation-weighted [m]) enter training as *syntactically incomplete Lean types* that the model is
  nonetheless asked to select or reject. That is this paper's failure mode with a sharper edge than
  natural language has: a truncated `∀ {α : Type*} [Monoid α] {a b : α}, a * b = b *` is not a weaker
  statement, it is not a statement. **Under that policy the honest reading of this paper is that the
  5.6% costs more than 5.6%, and a `is_truncated` flag excluded from the pointer-label universe is
  the cheap mitigation.**

**Either way the action is the same and small: P4 should record which policy `build.py` implements,
and if it is truncation, either move to exclusion or mark the slot.** This is a specification
question of the same family as GAP-M2-012 — a fact about what the builder does that the documents do
not currently state.

## Caveats
- **7B–13B LLaMA-architecture decoders, 2k and 8k contexts, single-epoch on trillions of tokens.**
  Two orders above SCMD in parameters and five in unique data. The mechanism (a context item that is
  a fragment teaches ungrounded continuation) is architecture-independent; the magnitudes are not.
- **Causal next-token prediction.** SCMD's decoder is a bidirectional denoiser, and its
  "hallucination" analogue — emitting a premise name that is not in `BASE`, or citing a slot whose
  statement does not support the step — is caught by S3's verifier rather than by a benchmark.
- The 58.3% is on a **closed-domain summarisation hallucination** metric, the +16.8% on a synthetic
  context-following probe. Neither is pass@1 on a proof.
- No seed variance is reported for the pre-training arms.
