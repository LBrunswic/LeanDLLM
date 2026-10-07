# yao2020pyhessian — PyHessian: Neural Networks Through the Lens of the Hessian

Zhewei Yao, Amir Gholami, Kurt Keutzer, Michael W. Mahoney (University of California, Berkeley)
IEEE BigData 2020 · arXiv:1912.07145 · fetched 2026-09-16 · `pdf/1912.07145.pdf`

*(Added 2026-09-16 with Tier K. Keyed to the venue year, as the P17 design cites it.)*

## Substantiates
- **P17 Phase 0 D4's implementation pattern.** Top Hessian eigenvalues by **power iteration** on
  Hessian-vector products, the trace by **Hutchinson's** estimator, and the eigenvalue density by
  **stochastic Lanczos quadrature** — each needing only matvecs whose cost is one extra backward pass.
  D4's preconditioned variant (`cohen2022adaptive`) applies the same power iteration to `P⁻¹H`.
- **The top eigenvalue alone may mislead** — the paper's own warning, and the reason a single `λ₁`
  reading is D4's trigger rather than a full diagnosis.

## Verified quotes

> "Importantly, note that the cost of this Hessian matrix-vector multiply (hereafter referred to as
> Hessian matvec) is the same as one gradient backpropagation." — §III.A

> "we can easily compute the top k Hessian eigenvalues using power iteration" — §III.A

> "However, for a typical NN with millions of parameters, the top eigenvalues may not be
> representative of how the loss landscape behaves." — §III.A

> "The trace of the Hessian can be computed using RandNLA, and in particular with Hutchinson's method" — §III.B

## Scale validated at
ResNets (e.g. ResNet20, with and without residual connections and BatchNorm) and related CNNs on
CIFAR-10; open-source PyTorch implementation, distributed-memory capable. No transformer arm.

## Relevance to SCMD P17
- "Same cost as one backprop" is per matvec; power iteration needs tens of them, and SCMD's
  Hessian-vector product runs through a `torch.compile`d model with a FlexAttention mask whose
  double-backward support has to be checked before the pattern is usable as-is.
- A matvec on a fixed micro-batch estimates that batch's Hessian; at batch 64 the minibatch
  sharpness is noisy and D4 needs several batches, which `cohen2022adaptive`'s small-batch caveat
  already implies.

Quotes re-derive with: `pdftotext -q references/pdf/1912.07145.pdf - | grep -n '<phrase>'`.
