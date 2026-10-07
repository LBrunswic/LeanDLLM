# liu2026voidpadding — VoidPadding: Let [VOID] Handle Padding in Masked Diffusion Language Models so that [EOS] Can Focus on Semantic Termination

Chunyu Liu, Zhengyang Fan, Kaisen Yang, Alex Lamb (Tsinghua University)
arXiv preprint · arXiv:2606.17999 (v2, Jun 2026) · fetched 2026-09-16 · `pdf/2606.17999.pdf`

*(Added 2026-09-16 with Tier K. The follow-up to `kim2025rainbowpadding`, which it compares against
directly. v2's note: "Minor related-work revisions; results unchanged".)*

## Substantiates
- **P17's `objective.eos_terminator` and the `G1_eos_cut` / `G2_eos_void` sampler families.** Train on
  `[response] [EOS] [VOID]*` — exactly one terminator, a separate pad symbol — ban `[VOID]` at
  sampling (logit −∞), and stop once every position before the leftmost visible `[EOS]` is unmasked.
  SCMD already has `EOS_ID = 6` in its vocabulary, so this is a target-and-sampler change, not a
  tokenizer change.
- **Numbers, re-checked against the PDF** (Table 1, `L = 512`, four-task mean over
  `B ∈ {64, 128, 512}`): LLaDA original 43.28 / RainbowPadding 46.75 / VoidPadding **50.34**;
  Dream original 42.37 / RainbowPadding 53.26 / VoidPadding **60.21**.

## Verified quotes

> "Existing MDLMs often inherit the autoregressive convention of using repeated" — Abstract (the
> sentence continues *[EOS] tokens for padding during instruction tuning, giving [EOS] a dual role as
> both a semantic terminator and a padding token*)

> "each example contains a single" — §1 (… *[EOS] followed by [VOID] padding*)

> "stops decoding once all positions before the leftmost visible" — §4.1 Inference Design (the
> `[EOS]Termination` rule; *… [EOS] are unmasked and then discards the rest of the canvas*)

> "On Dream7B-Instruct, VoidPadding improves the blocksize-averaged four-task mean across mathematical
> reasoning and code generation benchmarks by +17.84 points over the original model and +6.95 points
> over RainbowPadding, while reducing decoding NFE by 55.7% on average." — Abstract

(The paper's token names are bracketed, `[EOS]` and `[VOID]`, which the house quote convention reads
as editorial insertions; quotes are therefore cut at each bracketed token and the continuation is
given in italics outside the quote.)

## A correction to the P17 literature summary
`doc/p16-literature.md` §1 says *"the EOS cut alone is worth +9.64"*. Table 5 (LLaDA, mean over four
tasks and three block sizes) says the `[EOS]Termination` rule is worth **+9.64 only on the
VoidPadding-trained model** (40.70 → 50.34); on the original LLaDA it is **−0.13** (43.28 → 43.15) and
on RainbowPadding **−0.01**. The cut is not separable from the `[VOID]` target: without a single
learned terminator there is nothing reliable to cut at. That bears directly on reading a
`G1_eos_cut` arm run on a checkpoint trained without `eos_terminator`.

## Scale validated at
**Instruction tuning** of LLaDA-8B and Dream-7B (plus LLaDA-8B-Base) on GSM8K, MATH500, HumanEval and
MBPP at generation length 512; semi-autoregressive block decoding at `B ∈ {64, 128, 512}`.

## Relevance to SCMD P17
- SCMD is from-scratch pretraining with a single-block 384-position decoder canvas, i.e. the
  large-block end of this paper's axis, where the original models collapse and VoidPadding holds.
- VoidExpansion (growing a short canvas from the `[VOID]` signal) has no SCMD analogue and is not
  proposed.

Quotes re-derive with: `pdftotext -q references/pdf/2606.17999.pdf - | grep -n '<phrase>'`.
