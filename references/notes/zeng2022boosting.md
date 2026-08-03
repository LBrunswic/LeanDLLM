# zeng2022boosting — Boosting Distributed Training Performance of the Unpadded BERT Model

Jinle Zeng, Min Li, Zhihua Wu, Jiaqi Liu, Yuang Liu, Dianhai Yu, Yanjun Ma (Baidu)
arXiv preprint, Aug 2022 · arXiv:2208.08124 · fetched 2026-08-03 · `pdf/2208.08124.pdf`
(the MLPerf Training v2.0 submission this describes ranked first in its GPU configuration)

## Substantiates
- **whitepaper §5.2/§5.4 — question (c), the *training-side* primary source for un-padding.** The
  library's un-padding evidence is `zhai2023bytetransformer` (inference serving),
  `krell2022packing` (packing, on IPU, with un-padding as the rejected alternative), and
  `warner2024modernbert`/`portes2023mosaicbert` (shipped, not ablated). This is the only entry that
  builds an un-padded **training** pipeline end to end and reports what each piece was worth.
- **§5.4 — the shape of SCMD's own padding distribution.** SCMD's `Lp = 80` was set by a coverage
  gate on the tail; the mean rendered premise is 34.483 tokens [m]. That is the same
  long-tail-forces-the-budget situation this paper measures on Wikipedia.

## Verified quotes

> "BERT model often uses padding tensors as its inputs, leading to excessive redundant computations.
> Thus, removing these redundant computations is essential to improve the distributed training
> performance." — abstract

> "We take Wikipedia data set as an example. As shown in Figure 4, samples with maximum sequence
> length only account for 23.2%. Therefore, the padding method may bring a large number of redundant
> computations, leading to unsatisfied performance. If we only compute on valid tokens, it is
> potential to bring more than 2x performance improvements. Besides, the padding method would occupy
> more memory space, thus putting more pressure on the system memory." — §III.C.1

> "supporting computing for variable-length inputs is challenging. The first challenge is that the
> input storage needs careful design, and deep analysis to decide which part of the model can perform
> the unpad computing. The second challenge is that many operators for the unpad computing require
> optimization to boost the performance, such as the attention layer, and embedding operator. Due to
> the variation of the valid sequence lengths, it is not easy to implement a general kernel that would
> perform the best for all cases." — §III.C.1

### The storage layout — this is the `(B·K, Lp)` reshape, written down

> "For pad computing, every sequence is padded to a fixed length. As shown in the left of Figure 6,
> the inputs are acting as a two-dimension tensor. To remove the redundant storage space, we merge the
> batch size and max seq len dimensions and only store the valid tokens. Besides, a prefix sum array,
> i.e., batch offset, is supplied to record the token number of each sequence." — §IV.A.1

### Grouping by length, and what the attention half is worth

> "The input sequences within a batch are grouped according to the length based on a criterion.
> Sequences inside the same group are assigned to a corresponding kernel according to the maximum
> sequence length within the group." — §IV.A

> "The six sequences are classified into four groups with the criteria that the sequence lengths are
> among (0, 128], (128, 256], (256, 384] and (384, 512], respectively." — §IV.A

> "Benefited from the grouping and multi-kernel execution, the attention module can bring about
> 15%-70%, 3%-40%, and 20%-52% performance improvement for forward, backward and overall
> computations, respectively." — §IV.A

### And the objection that does not apply to SCMD

> "If the padding tokens of the input data are removed, the actual token number to be processed for
> each worker would be quite different. The different input token numbers to be processed contribute
> to the different computational time of the forward and backward parts of the model. The workers with
> less input token number would have to wait for other workers to reach the starting time point of the
> all-reduce operator." — §III.C.2

## Caveats
- **Distributed, multi-GPU, MLPerf-tuned, in PaddlePaddle.** Roughly half the paper is load balancing
  across workers, which is irrelevant on node1's single 4090 — the same observation
  `krell2022packing`'s note already records about un-padding's standard objection being a *cluster*
  objection.
- BERT pre-training at sequence length 512 on Wikipedia, on A100-class hardware, against NVIDIA Apex
  FMHA as the baseline. The 20–52% attention figure is **against Apex, not against
  FlashAttention-2**, which SCMD would run; FA2 already ships `varlen` with `cu_seqlens`, so most of
  that specific win is already in SCMD's stack for free.
- arXiv preprint, no peer-reviewed venue; a systems-engineering report on one submission. The
  end-to-end throughput claim is a leaderboard placement, not an ablation.
- "more than 2x" for valid-token-only computation is the paper's *estimate* from the length histogram,
  not a measurement — the same upper bound `krell2022packing` reports and the same one
  `ivanov2021datamovement` explains cannot be fully collected.

## What it settles for SCMD

1. **The un-padded layout SCMD should use is exactly the one F1 already recommended, and this paper
   is the citation for it.** "Merge the batch size and max_seq_len dimensions and only store the
   valid tokens … a prefix sum array, i.e., batch offset" **is** the `(B·K, Lp)` → `(Σ real tokens,)`
   reshape with `cu_seqlens`, i.e. FlashAttention-2's `varlen` interface. SCMD's `K = 64` slots are
   already 64 independent sequences; the reshape is not an optimisation of a long sequence, it is the
   natural expression of the data.
2. **It supplies the grouping trick, which SCMD is unusually well placed to use.** Sequences are
   binned by length and each bin gets a kernel sized to its own maximum. SCMD's premise-length
   distribution is known **at corpus build time**, not at runtime — `shard` already records every
   slot's token count — so binning could be done offline, at zero scheduling cost, in a way this
   paper had to do per batch. **Worth one line in §5.4's re-measurement plan: report mean and p90
   slot occupancy (F2 already asks for this) and the histogram, because the histogram is what a
   grouping policy would be built from.**
3. **The 23.2% figure is the right frame for SCMD's own `Lp` decision, and it inverts a comfortable
   reading.** In this corpus fewer than a quarter of samples reach the padded length; SCMD's `Lp = 80`
   clears its coverage gate at 0.9439 of *distinct* premises [m], which by construction means the
   overwhelming majority sit well below 80. **A coverage gate on the tail and an occupancy budget are
   different objectives, and SCMD has only ever measured the first.**
4. **The load-imbalance objection is confirmed as inapplicable.** The paper spends its second half on
   it, and every mechanism it names (all-reduce synchronisation, worker straggling) requires more
   than one device. On node1 the un-padded path has no such cost, which is the second independent
   source for the claim `krell2022packing`'s note already makes.
