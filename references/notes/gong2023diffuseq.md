# gong2023diffuseq — DiffuSeq: Sequence to Sequence Text Generation with Diffusion Models

Shansan Gong, Mukai Li, Jiangtao Feng, Zhiyong Wu, Lingpeng Kong
ICLR 2023 · arXiv:2210.08933 · fetched 2026-08-03 · `pdf/2210.08933.pdf`

## Substantiates
- **whitepaper §6 conditioning — the paper that named *partial noising*.** Almost every diffusion-LM
  result in the library is unconditional or prompt-conditioned; DiffuSeq is the one whose forward
  process is explicitly redefined so that **the condition is never corrupted**. SCMD's premise
  encoder does the same thing architecturally rather than by a masking convention, and DiffuSeq is
  the source that shows what goes wrong when it is done by convention.
- **§8.1 and R10 — the `<pad>`-as-length-mechanism precedent.** DiffuSeq deliberately *omits* a
  length-prediction module and lets the padding token decide where the output ends. That is SCMD's
  design, stated by a paper that chose it.
- **§5.4 sampling cost** — 2,000 diffusion steps for a 128-token output, the number
  `zheng2024rdm` beats by 200×.

**Why it is the right source for SCMD's regime.** 91M parameters (Table 4), 12 layers, seq2seq, on
117k–145k training pairs — between `pilot-40M` and `main-150M`, and on datasets of SCMD's order
rather than OpenWebText's.

## Verified quotes

> "Unlike conventional diffusion models that corrupt the whole" — §3.1

> "without distinction, we only impose noising on" — §3.1

> "This modification (termed partial noising) allows us to adapt diffusion models for conditional
> language modeling." — §3.1

> "With the partial nosing strategy adopted in the forward process, we can impose the input as the
> condition when denoising as shown in Figure 1. The proposed conditional denoising is classifier-free
> by nature: we do not require extra-trained classifiers to control the denoising process." — §3.1

**The typo "partial nosing" is the paper's, reproduced as printed.**

> "At each sampling step, an anchoring function is executed towards reparameterized [z_t].
> Specifically, the anchoring function: (a) operates rounding on [z_t] to map it back to word
> embedding space following Li et al. (2022); (b) replaces the part of recovered [z_{t-1}] that
> belongs to [w^x] with the original [x_0], considering that this part is recovered from corrupted
> [z_t] via [f_θ] and not strictly equals to [x_0]." — §3.2

**This is the finding SCMD should bank.** DiffuSeq puts source and target in **one** shared
transformer stack and one shared noised vector `z_t = x_t ⊕ y_t`, noising only the `y` half. That is
not enough: because the network *re-predicts* the whole of `z_t`, the source half comes back altered,
and the authors have to bolt on an **anchoring function** at every one of the 2,000 sampling steps
that overwrites the recovered source with the original. **SCMD's encoder–decoder split makes that
anchoring structural and free** — the premise memory is computed once, is never a denoising target,
and cannot drift. Whitepaper §5.1 currently justifies the encoder on permutation-invariance grounds;
this is a second, independent justification, and it is the one that costs a competing design a
per-step correction hack.

> "Different from NAR-LevT, D IFFU S EQ does not rely on an extra length prediction module but
> automatically decides by the padding token instead and is able to generate longer output sentences,
> indicated by the last column for average generation length." — §4.2

**The `<pad>`-decides-length design is deliberate here and it works**, which is the positive half of
R10. The negative half is `kim2025rainbowpadding`: the same mechanism, at instruction-tuned scale
with **confidence-ordered** decoding, collapses. The difference is the decoder — DiffuSeq's sampler
denoises every position every step and never *commits*, so a high-confidence `<pad>` cannot cascade.
**SCMD commits.** So DiffuSeq's precedent licenses `<pad>`-as-length only in combination with SCMD's
explicit exclusion of `<pad>` from the confidence ranking, and that exclusion is doing more work than
§8.1 currently credits it with.

> "As suggested by self-BLEU (lower is better) and div-4 (higher is better), in almost all cases,
> D IFFU S EQ significantly outperforms 4 AR baselines in terms of sentence-level diversity" — §4.2

> "These results suggest there is still room for improvement (e.g., use pre-training techniques) in
> diffusion models' token-level choice." — §4.2

**Diversity is where seq2seq diffusion wins and token-level fluency is where it loses.** For SCMD
that inverts the usual reading of pass@k: a diffusion prover's advantage over a matched AR baseline
should show up *faster at k > 1 than at k = 1*, and R4 gates on **pass@1** — the metric on which this
literature's diffusion models are weakest. That is a real hazard for the kill-gate and it is not
recorded in §9.

## Caveats
- **Continuous embedding diffusion, not masked diffusion.** The forward process adds Gaussian noise
  to word embeddings and rounds back; there is no `MASK` token and no `1/t` NELBO. The *conditioning*
  findings transfer (they are about which positions are corrupted, not how); the noise-schedule and
  step-count findings do not.
- `d = 128` embedding dimension, max sequence length 128, `T = 2000`, square-root schedule — a very
  different geometry from `Ly = 384` in 32–64 steps.
- Metrics are BLEU/ROUGE-L/BERTScore plus diversity, over QQP, Quasar-T, Wiki-Auto and a dialogue
  set. No correctness oracle.
- MBR decoding over multiple seeds is used for the headline numbers, i.e. the reported quality is
  closer to a small pass@k than to pass@1.
