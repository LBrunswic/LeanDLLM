# nie2026illada — Improved Large Language Diffusion Models (iLLaDA)

Shen Nie, Qiyang Min, Shaoxuan Xu, Zihao Huang, Yuxuan Song, Yong Shan, Yankai Lin, Wayne Xin Zhao,
Chongxuan Li, Ji-Rong Wen
Renmin University of China / ByteDance Seed · arXiv preprint 2606.25331 (Jun 2026) · fetched 2026-08-03 · `pdf/2606.25331.pdf`

## Substantiates
- **whitepaper §6 loss weighting** — the largest from-scratch masked diffusion LM ever trained uses
  **exactly SCMD's `1/t` NELBO weight**, unchanged, at 12T tokens. That is the strongest available
  evidence that the weight is not a bug, and it stands in unresolved tension with
  `shi2025reweighted` (held), which measures the ELBO weighting as the *worst* of six.
- **whitepaper §8.1 / §6 time sampling** — a stated, at-scale pretraining recipe for a from-scratch
  MDM, including the `t` distribution, the schedule and the optimiser. **`t ~ U[0, 1]`, no floor.**
- **R10 / R6** — variable-length generation as a first-class mechanism rather than a `<pad>` hack.

## Verified quotes
> "We present iLLaDA, an 8B masked diffusion language model trained from scratch with fully
> bidirectional attention. iLLaDA keeps the masked diffusion objective throughout pre-training and
> supervised fine-tuning (SFT), scaling pre-training to 12T tokens and fine-tuning on a 25B-token
> instruction corpus for 12 epochs." — Abstract

> "These results show that fully bidirectional diffusion training from scratch is a competitive path
> toward strong language models." — Abstract

> "Given a clean sequence x0 of length L, we sample a masking ratio t " … " independently replace
> each token by the mask token M with probability t, and obtain a corrupted sequence xt. The model is
> trained to predict all masked tokens" — §2.1

The elided fragment is `∼ U[0, 1]`. The displayed objective (Eq. 1) carries the factor `1/t` outside
the sum over positions — SCMD's weight, at 8B.

> "The learning rate is linearly warmed up to " … " and then kept constant. During training, when we
> observed that the pretraining loss stopped decreasing, we switched to a cosine decay schedule with
> minimum learning rate " … " after which the pretraining loss continued to improve. We use the
> AdamW optimizer [32] with weight decay 0.1." — §2.1

The elided values are **2 × 10⁻⁴** (peak) and **5 × 10⁻⁶** (floor). The decay is triggered *by
observing the loss plateau*, not by a pre-set step count.

> "We randomly split an 8192-token sequence into two shorter segments with probability 30%, inspired
> by random-length training for masked diffusion language models" — §2.1

> "We then apply random masks to the entire sequence and optimize Eq. (1), so prompt tokens, response
> tokens, and " … " tokens may all be masked." — §2.2

> "This confidence score is not a likelihood estimate; rather, it is a task-specific scoring surrogate
> for comparing a finite set of candidate answers." — §2.3

**Architecture (Table 1), iLLaDA vs LLaDA at 8B:** 32 layers, `d = 4096`, 32 attention heads,
**8 KV heads (GQA)** vs LLaDA's 32, FFN 14,336, vocabulary 155,136, max length 8192, **embedding and
LM-head tied** (LLaDA: untied), 7.62B total / 6.98B non-embedding. RMSNorm, SwiGLU, RoPE, no
attention or MLP bias.

## Caveats
- **8B parameters, 12T pretraining tokens, single-pass web-scale data.** SCMD is 47–145M on 31.6M
  tokens seen 100 times. This is ~380,000× the token budget and the *opposite* data regime — the one
  C2 says diffusion's advantage lives outside of. **Nothing here is a scaling-law statement for
  SCMD**; it is a statement about what the field's strongest from-scratch MDM chose to do.
- The report is an engineering note: most choices are stated, few are ablated. The two ablations it
  does run are the multiple-choice scoring rule and SFT epoch count. **The `1/t` weight, `t ~ U[0,1]`,
  the LR values and the tied head are all inherited or asserted, not measured.** Citing this for the
  `1/t` weight is citing a *practice*, not evidence.
- The LR schedule is *not reproducible as stated*: the constant→cosine switch is triggered by a human
  observing a loss plateau. `bergsma2025d2z`, `hagele2024cooldown` and `hu2024minicpm` (all held)
  give the principled versions.
- The SFT masking scheme masks the prompt too, which is the opposite of SCMD's uncorrupted encoder
  memory and of `fujinuma2026infilling` (held). It is not ablated against the prompt-visible
  alternative, so it cannot be read as evidence either way — but it is a live disagreement with a
  design SCMD treats as settled.

## What it settles for SCMD
1. **`t ~ U[0, 1]` with no floor at all, at 8B.** SCMD truncates to `U(0.001, 0.999)`. Three held
   sources argue for raising SCMD's floor (`ye2024dinoiser`, `jia2025stablemdm`, and now
   `clark2020electra` from the sample-efficiency side); this is the counterweight — the largest
   from-scratch MDM does not truncate at all and reports no instability from it. **The reconciliation
   is batch size**: at 8B with millions of tokens per batch, the degenerate low-`t` draws average out
   within a step, and at SCMD's effective batch of 64 examples they do not. That reconciliation is a
   hypothesis, and it is the one `jia2025stablemdm`'s stratified-`t` result (benefit largest at small
   batch) predicts. **§8.1 should state the floor as a small-batch variance control and say so.**
2. **The `1/t` weight is what the field's flagship from-scratch MDM ships**, against
   `shi2025reweighted`'s measurement that the ELBO weighting is dominated by five alternatives for
   *generation* quality. Both can be true — iLLaDA is graded on benchmarks that reward likelihood-like
   behaviour, and `shi2025reweighted` measures FID. **P4 should not treat "drop the `1/t`" as a free
   win**, and if the weighting is ever changed the change belongs in a pre-registered arm.
3. **Tied embedding and LM-head at 8B, and untied in its own predecessor.** SCMD's output softmax is
   a *joint* `[vocab ; pointer]` head, so the tie is already only half a tie. `batley2026leviathan`
   and `chung2021rethinking` (both held) are the measurements; this is the practice datapoint, and it
   is a reversal of LLaDA's within one model family.
4. **Variable-length generation, not `<pad>` suppression, is the deployed answer to R10.** iLLaDA
   appends a block of masks, decodes, and stops when an `|EOS|` appears, extending with another block
   otherwise. SCMD's fixed `Ly = 384` canvas with a `<pad>` tail is the design
   `kim2025rainbowpadding` (held) measures as catastrophic at `#blocks = 1`, and `kim2025flexmdm`
   (held) is the from-scratch alternative. **Three sources now converge on the same conclusion: the
   fixed canvas with a passive pad tail is the weakest line in §6, and it is a P4-or-never decision
   because it changes the tokenizer's special-token set and therefore `corpus_id`.**
