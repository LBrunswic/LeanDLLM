# xie2025dreamcoder — Dream-Coder 7B: An Open Diffusion Language Model for Code

Zhihui Xie, Jiacheng Ye, Lin Zheng, Jiahui Gao, Jingwei Dong, Zirui Wu, Xueliang Zhao, Shansan Gong,
Xin Jiang, Zhenguo Li, Lingpeng Kong (The University of Hong Kong · Huawei Noah's Ark Lab)
arXiv preprint · arXiv:2509.01142 · fetched 2026-09-16 · `pdf/2509.01142.pdf`

*(Added 2026-09-16 with Tier K. Same group as `ye2025dream`; this is the code model built on that
recipe, and the one that states the padding fix. Distinct from `xie2025mhc`.)*

## Substantiates
- **P17's pad-overweight hypothesis, from a production diffusion LM.** During SFT the authors
  observed "excessive loss from padding tokens" causing low sample efficiency and generation
  instability — the same shape as SCMD's measurement that `<pad>` is 91.3% of scored positions.
- **Random truncation** — cutting each response in a batch to the length of a randomly chosen batch
  example, so the canvas carries less padding — as a training-side alternative to a pad *weight*.
- **A decaying `[PAD]` logit penalty at inference** against premature termination, which is the
  sampling-side mirror of the same pathology (and of `kim2025rainbowpadding`'s overshoot warning).

## Verified quotes

> "During this phase, we observed two primary issues: low sample efficiency and generation instability
> due to excessive loss from padding tokens." — §4.1

> "During training, we randomly truncate each response to the length of a randomly selected example in
> the batch, reducing wasted computation on" — §4.1 (Random Truncation; the sentence continues
> *[PAD] tokens and focusing learning on meaningful token predictions*)

> "We observe that the model tends to prematurely generate" — §4.1 (Padding Penalty)

> "we apply a gradually decaying penalty to the" — §4.1 (Padding Penalty)

(The Padding Penalty sentences name the `[PAD]` token in brackets, which the house quote convention
reserves for editorial insertions, so they are quoted up to the token: *…prematurely generate [PAD]
tokens at high temperatures, degrading output quality… a gradually decaying penalty to the [PAD]
token logits during inference, which discourages early sequence termination*.)

## Scale validated at
7B, **adapted from a pretrained AR checkpoint** (not from scratch), SFT on 5M instruction code examples
then RL with verifiable rewards; LiveCodeBench, HumanEval, MBPP, BigCodeBench, CRUXEval.

## Relevance to SCMD P17
- No ablation isolates either fix — Figure 1b shows pass@K across temperature/penalty settings, not a
  with/without-truncation comparison — so this is precedent for the *diagnosis*, not a measured
  effect size for a remedy.
- Random truncation changes the canvas length per batch, which SCMD's static-shape `torch.compile`
  path does not accept without re-compilation; P17 tests the loss-weight channel instead.

Quotes re-derive with: `pdftotext -q references/pdf/2509.01142.pdf - | grep -n '<phrase>'`.
