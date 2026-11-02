# shallue2019dataparallelism — Measuring the Effects of Data Parallelism on Neural Network Training

Christopher J. Shallue, Jaehoon Lee, Joseph Antognini, Jascha Sohl-Dickstein, Roy Frostig,
George E. Dahl (Google Brain)
JMLR 20 (2019) 1-49 · arXiv:1811.03600v3 · fetched 2026-09-18 · `pdf/1811.03600.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 4. The empirical foundation the whole critical-batch
lane rests on, and the entry that names the three-region shape `zhang2019nqm` (Tier L) solves for
analytically.)*

## Substantiates

- **It is the measured form of the NQM's critical batch size.** `zhang2019nqm` is in Tier L as "the
  single most mechanistically relevant citation" for Phase 0c's `drift^2 = D - S/2` split; this is
  the 35-workload experimental study that same paper's model was built against, and it names the
  shape: perfect scaling, then diminishing returns, then no benefit. Phase 0c's question — where
  would `gammaD(m, n)` plateau — is the LR-axis analogue of asking where the second of those
  boundaries sits.
- **It is the reason the library's batch-size claims are stated as a REGION rather than a point.**
  SCMD's effective batch of 64 sits roughly 9x below `zhang2024criticalbatch`'s fitted critical batch
  for a 47M model, i.e. deep inside the perfect-scaling region where this paper says a b-fold batch
  increase buys a b-fold step reduction.
- **Its methodological finding is the one that keeps a batch arm honest**: disagreements in the
  literature about whether large batches hurt model quality are largely explained by differences in
  metaparameter tuning at different batch sizes. A `batch_x4` arm that does not re-tune the LR
  (`malladi2022adamsde`'s `eta*sqrt(kappa)` rule, Tier K) is measuring the tuning, not the batch —
  which is why P17's arm carries the kappa-scaling explicitly.

## Verified quotes

> "Along the way, we show that disagreements in the literature on how batch size affects model
> quality can largely be explained by differences in metaparameter tuning and compute budgets at
> different batch sizes." — Abstract

> "We find no evidence that larger batch sizes degrade out-of-sample performance." — Abstract

> "perfect scaling (b-fold benefit, indicated with a dashed line on the plots) where the steps" — §4

> "a regime of maximal data parallelism where additional parallelism provides no benefit" — §4

## Caveats

- **2018/2019, pre-LLM.** Workloads are vision (MNIST, Fashion-MNIST, CIFAR-10, ImageNet) plus
  LM1B transformer and LSTM arms, all SINGLE-PASS. Nothing about repeated data, nothing about
  masked-diffusion objectives.
- **"No evidence that larger batch sizes degrade out-of-sample performance" is conditional on
  re-tuning** — it is the paper's own answer to its own confound, not a free lunch.
- The study measures steps-to-a-goal-error, so its currency is training budget, not final quality at
  fixed budget. For SCMD the binding constraint is wall-clock on one card, where a batch increase at
  fixed micro-batch is more accumulation steps, not fewer — the paper's benefit is only reachable
  where the hardware is underused.

Quotes re-derive with: `pdftotext -q references/pdf/1811.03600.pdf - | grep -n '<phrase>'`.
