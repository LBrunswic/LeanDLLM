# piskorz2026masks — Masks Can Be Distracting: On Context Comprehension in Diffusion Language Models

Julianna Piskorz, Cristina Pinneri, Alvaro H. C. Correia, Motasem Alfarra, Risheek Garrepalli, Christos Louizos
University of Cambridge / Qualcomm AI Research · ICML 2026 · arXiv:2511.21338 (v2, Jun 2026) · fetched 2026-08-03 · `pdf/2511.21338.pdf`

## Substantiates
- **whitepaper §6 loss weighting — and this is the entry's sharpest content.** The paper traces
  MDLM *locality bias* to the **`1/t` weight itself**: the NELBO's `1/p` factor upweights low-mask-rate
  draws, and those are exactly the draws where nearby context suffices. SCMD's loss is that loss, and
  its conditioning information (the premise encoder) is maximally *distant* by construction.
- **whitepaper §5.1 / question (d) — a large, never-corrupted conditioning memory read by a decoder
  whose canvas is mostly `MASK`.** The second Tier G.3 pass recorded (d) as "still not directly
  measured by anyone, at any scale". This is the closest measurement that exists: it varies the
  number of appended mask tokens and measures what happens to comprehension of the context.
- **R10 / §6** — the `Ly = 384` fixed canvas with its `<pad>` tail, from a third direction after
  `kim2025rainbowpadding` and `huang2026uncode`.

## Verified quotes
> "despite their more global training objective and bidirectional attention mechanism, similarly to
> ARLMS, MDLMs exhibit a strong locality bias: performance is highly sensitive to the position of
> relevant information within the input, favouring local over distant context." — Abstract

> "appending a large number of mask tokens" … "required for generation" … "can significantly degrade
> context comprehension in models trained from scratch. Through systematic ablations, we find that
> these masks act as distractors, reducing the model's ability to process relevant information."
> — Abstract

> "Our analysis uncovers a striking inverse scaling law in MDLMs trained from scratch using the
> masked diffusion objective: as more masks are appended, performance drops significantly." — §1

**The mechanism it proposes for locality bias, quoted in full because it names SCMD's loss:**

> "Although MDLMs are trained on a more delocalised decoding objective than ARLMs, the masked
> diffusion loss is scaled by 1/p, where p is the probability of masking a token" … "Consequently,
> training places greater weight on cases where only few tokens are masked-scenarios where nearby
> context is usually sufficient for prediction, as in nexttoken prediction setting" … "We hypothesise
> that this encourages MDLMs to rely on nearby context when processing the inputs." — §4.2

**The size of the mask-distraction effect, with its control.** Appending mask tokens vs appending the
same number of a repeated ordinary token (a dot):

> "for the dots, performance decreases by up to 3 and 10 percentage points for the base and instruct
> models respectively, compared to 23 and 27 percentage points for the masks). This confirms that in
> LLaDA the performance drop is driven by the presence of masks specifically, rather than by the mere
> repetition of identical tokens." — §5.4

> "Dream models appear more robust to large numbers of masks, but still exhibit a noticeable drop
> (6 and 8 percentage points for the base and instruct model, respectively) when approximately 20
> masks are added" … "We hypothesise that this difference may stem from Dream models being
> initialised from the weights of the autoregressive Qwen-2.5, making mask tokens less integral to
> their architecture and training dynamics." — §5.1

**Table 1 — gradient attribution, 50 appended masks, normalised.** Mask tokens dominate the
prediction's gradient over both the local and the global non-mask context, in every model:

| model | masks | non-masks (last 50) | all non-masks |
|---|---|---|---|
| Dream-Base | 0.282 ± 0.040 | 0.012 ± 0.007 | 0.005 ± 0.003 |
| Dream-Instruct | 0.144 ± 0.031 | 0.030 ± 0.005 | 0.018 ± 0.002 |
| **LLaDA-Base** (from scratch) | **0.234 ± 0.021** | 0.005 ± 0.002 | 0.005 ± 0.002 |
| LLaDA-Instruct | 0.220 ± 0.031 | 0.057 ± 0.014 | 0.017 ± 0.003 |

> "for LLaDA, performance degradation due to extra masks generally increases with the number of
> distractors, and thus with the effective context length." — §5.2

And the good news, which is why this is actionable rather than fatal:

> "it proves that this behaviour is not an insurmountable architectural flaw, but rather a training
> artifact, which can be corrected by enforcing invariance to the number of mask tokens." — §7

## Caveats
- **LLaDA-8B and Dream-7B, third-party checkpoints, in-context-learning comprehension tasks
  (10 relevant + 40 distractor examples).** The mask-count sweep goes to ~50; **SCMD's canvas is 384**,
  far off the end. The degradation is monotone in mask count over the measured range, which makes
  extrapolation directionally safe and quantitatively worthless.
- **The conditioning here is a *prompt in the same sequence*, not a cross-attended encoder memory.**
  SCMD's premises live in a separate stack reached by cross-attention, so the masks compete for
  *cross-attention* mass rather than for self-attention slots. Whether that is better or worse is not
  measured by anyone — question (d) is *narrowed* by this paper, not closed.
- The authors explicitly note the pretraining data and masking schedules of both models are
  undisclosed, so "from scratch vs AR-initialised" is confounded with data.
- The `1/p` attribution in §4.2 is stated as a **hypothesis** and is not ablated (no arm trains
  without the weight). It is a mechanism proposal that happens to agree with three other sources; do
  not cite it as a measurement.
- The remedy (mask-agnostic loss) is a *fine-tuning* objective enforcing invariance to appended mask
  count. SCMD has no fine-tuning stage in P4/P5, and appending is not SCMD's failure mode — a fixed
  canvas is.

## What it settles for SCMD
1. **The `1/t` weight and the premise encoder are in tension, and this is now a named mechanism
   rather than an inference.** Four sources converge: `ye2024dinoiser` (low noise ⇒ the model stops
   consulting the source), `jia2025stablemdm` (low-`t` gradient variance), `clark2020electra`
   (supervised-position count is the dominant sample-efficiency lever) and now this — which says the
   `1/t` factor *deliberately concentrates training* on the regime where nearby context suffices, and
   measures the resulting locality bias in an 8B from-scratch MDM. **SCMD's whole architecture exists
   to make the model read a distant, permutation-invariant premise set. Its loss weight is the one
   that most rewards ignoring distant context.** This should be stated in §6, and the pilot
   instrument the second pass proposed — cross-attention mass into the encoder memory as a function
   of `t` — is now the obvious pre-registered measurement rather than a nice-to-have.
2. **From-scratch training is the *bad* condition for mask distraction, and SCMD trains from
   scratch.** LLaDA (from scratch) loses 23–27 points to appended masks against a 3–10 point control;
   Dream (AR-initialised) loses 6–8. The authors' explanation — mask tokens are "less integral" to a
   model whose weights were learned without them — predicts that SCMD, whose decoder sees `MASK` at
   up to 384 positions from random initialisation, is at the LLaDA end.
3. **The distribution-shift diagnosis names a mismatch SCMD's training has and its sampler creates.**
   The paper's explanation for base-model degradation is that "during training, random noising rarely
   produces long unmasked prefixes followed by large contiguous mask spans". SCMD's forward process
   is i.i.d. Bernoulli plus `p_tac` tactic spans; its **sampler** is confidence-ordered, which by
   construction produces exactly the committed-prefix + contiguous-mask-region states the training
   distribution rarely contains. `p_tac`'s span half partly closes that gap, which is a *new*
   argument for tactic-granular masking the whitepaper does not make — and `li2026granularity` (held)
   is the source that would make it schedule-aware.
4. **The distraction grows with the number of distractors**, i.e. with effective context length.
   SCMD's `BASE` is 64 slots of which typically ~2.6 are gold (S3's mean `|deps|`), so it is
   permanently in the many-distractor regime that makes this worse. `levy2024sametask` and
   `jin2025longcontextrag` (both held) say the same thing about `K`; this adds that the *masks*
   amplify it.
