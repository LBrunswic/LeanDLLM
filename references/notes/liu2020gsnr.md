# liu2020gsnr — Understanding Why Neural Networks Generalize Well Through GSNR of Parameters

Jinlong Liu, Guoqing Jiang, Yunzhi Bai, Ting Chen, Huayan Wang (Kuaishou · Samsung Research China – Beijing)
ICLR 2020 (spotlight) · arXiv:2001.07384 · fetched 2026-09-16 · `pdf/2001.07384.pdf`

*(Added 2026-09-16 with Tier K.)*

## Substantiates
- **P17 Phase 0 D3's quantity.** The *gradient signal-to-noise ratio* of a parameter — squared mean
  of its per-example gradient over its variance — is the per-coordinate statistic D3 measures per
  parameter group. This is the definition's source; `balles2018dissecting` is what turns it into a
  statement about Adam's step size.
- **Large GSNR ↔ small generalization gap** — the paper's (approximate) quantitative link, which is
  why a *falling* GSNR in one parameter group is read as a warning sign rather than a curiosity.

## Verified quotes

> "The GSNR of a parameter is defined as the ratio between its gradient's squared mean and variance,
> over the data distribution." — Abstract

> "Based on several approximations, we establish a quantitative relationship between model
> parameters' GSNR and the generalization gap. This relationship indicates that larger GSNR during
> training process leads to better generalization performance." — Abstract

> "the gradient descent optimization dynamics of DNNs naturally produces large GSNR during training,
> which is probably the key to DNNs' remarkable generalization ability." — Abstract

## Scale validated at
A small CNN on MNIST, CIFAR-10 and a toy dataset, with shallow models for contrast; the GSNR–gap relation
rests on "several approximations" the paper states. No language model, no Adam-specific analysis.

## Relevance to SCMD P17
- SCMD uses the **definition**, not the generalization theorem. Under 100× repetition the
  "data distribution" the variance is taken over is the finite training set, so GSNR measured on
  SCMD's train rows is an in-sample quantity; the generalization-gap reading does not transfer.
- The per-example variance must be estimated from micro-batch statistics at SCMD's batch sizes; the
  same two-batch algebra as `mccandlish2018noisescale` App. A.1 applies coordinate-wise.

Quotes re-derive with: `pdftotext -q references/pdf/2001.07384.pdf - | grep -n '<phrase>'`.
