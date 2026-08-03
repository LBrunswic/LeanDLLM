# liu2025muon — Muon is Scalable for LLM Training

Jingyuan Liu, Jianlin Su, Xingcheng Yao, Zhejun Jiang, Guokun Lai, … Xinyu Zhou, Zhilin Yang
(Moonshot AI · UCLA)
arXiv preprint (2025-02-24) · arXiv:2502.16982 · fetched 2026-08-03 · `pdf/2502.16982.pdf`

## Substantiates
- **whitepaper §8.1 — `AdamW fused` as the optimizer choice.** `wen2025optimizers` (held) surveys
  the frontier and concludes the reported speedups shrink with scale; this is the primary source
  for the strongest competitor in that survey, and the only place the two crucial implementation
  details are stated — Muon needs weight decay, and it needs a per-parameter update-scale
  correction, without which it does not transfer.
- **§5.3 / R9 — the pointer head and the tied vocab head.** Muon is a *matrix* optimizer;
  embeddings, the LM head and every normalisation parameter stay on AdamW. SCMD's output layer is a
  tied embedding plus a K=64 pointer softmax, so the boundary between the two optimizers falls
  exactly across the part of SCMD that R9 is a risk about.
- **§8.1 weight decay** — its `Wt = Wt−1 − ηt(Ot + λWt−1)` is `loshchilov2019adamw`'s decoupling,
  adopted for a non-Adam optimizer because bf16 range was being exceeded, which is a numerics
  observation SCMD's §8.1 should know about independently of Muon.

## Verified quotes

> "We identify two crucial techniques for scaling up Muon: (1) adding weight decay and (2) carefully
> adjusting the per-parameter update scale. These techniques allow Muon to work out-of-the-box on
> large-scale training without the need of hyper-parameter tuning." — Abstract

> "Scaling law experiments indicate that Muon achieves [∼2×] computational efficiency compared to
> AdamW with compute optimal training." — Abstract

> "Muon is [∼2×] more computational efficient than Adam with compute optimal training."
> — Figure 1 caption

> "Muon only requires about 52% training FLOPs to match the performance of AdamW under
> compute-optimal setting." — §3.2

> "While Muon performs significantly better than AdamW on a small scale as shown by K. Jordan et al.
> 2024, we found the performance gains diminish when we scale up to train a larger model with more
> tokens." — §2.2

> "We observed that both the weight and the layer output’s RMS keep growing to a large scale,
> exceeding the high-precision range of bf16, which might hurt the model’s performance." — §2.2

> "Muon is designed to update matrix-based parameters. In practice, AdamW is used in couple with
> Muon to handle non-matrix based parameters, like RMSNorm, LM head, and embedding parameters."
> — §2.2

> "From empirical observations, AdamW’s update RMS is usually around 0.2 to 0.4." — §2.2

> "For a full-rank matrix parameter of shape [A, B], its theoretical Muon update RMS is
> [1/√max(A, B)]" — Lemma 1

> "When max(A, B) is too large, e.g. the dense MLP matrix, the updates become too small, thus
> limiting the model’s representational capacity and leading to suboptimal performances" — §2.2

> "with this adjustment, Muon can directly reuse the learning rate and weight decay tuned for
> AdamW." — §2.2

## What SCMD should take, and what it should not

- **The 2× is measured at compute-optimal training on 399M–822M dense Llama models, and SCMD is
  neither compute-optimal nor in that size range.** SCMD is ~100× *below* Chinchilla in unique
  tokens per parameter and spends its slack on 100 epochs. There is no measurement in this paper, or
  in `wen2025optimizers`, of Muon in a data-constrained many-epoch regime. **Treat the 2× as a
  ceiling for a setting SCMD is not in.**
- **`marek2025smallbatch` is the reason not to chase it.** Its Fig. 1a sweeps SGD/Adafactor/Adam/
  Muon across batch sizes on a 30M model and finds that at *small* batch all four land together;
  the optimizer gap only opens as batch grows. SCMD's effective batch is 64 examples. **The two
  sources agree that optimizer choice is not where SCMD's margin is**, from opposite directions —
  one measuring Muon's advantage at scale and the other its disappearance at small batch.
- **The one detail worth stealing even without Muon: AdamW's update RMS is 0.2–0.4 empirically.**
  That constant is what makes `micikevicius2018mixed`'s swamping estimate for SCMD's cosine tail
  computable at all, and it is otherwise hard to source. It is also a free training-time assertion:
  if SCMD's observed update RMS leaves that band, something is wrong with `β2`, `ε` or the clipping.
- **The bf16 range observation is a numerics finding, not a Muon finding.** Weight and layer-output
  RMS growing until they exceed bf16's usable range, fixed by decoupled weight decay, is a
  mechanism SCMD inherits for free by already using `wd 0.1` — and a reason not to drop weight decay
  on the parameters that *are* decayed, however the LayerNorm/bias/embedding exemption is settled.
- **If Muon is ever tried, the interface question is SCMD-specific.** Muon covers matrices; AdamW
  covers embeddings, norms and the LM head. SCMD's vocab head is *tied* to the token embedding and
  shares one softmax with a 64-way pointer head — so the split is not clean, and the paper's
  premise that the two optimizers can share `η` and `λ` (after the RMS match) is the only thing
  that makes such a hybrid tractable at all.

## Caveats
- **Dense Llama-architecture decoder-only AR at 399M/545M/822M for the scaling law, plus a 3B/16B
  MoE (Moonlight) on 5.7T tokens.** Every model is ≥3× SCMD's larger tier, single-pass, and
  autoregressive. Nothing here is an encoder-decoder or a diffusion objective.
- **The original Muon is a blog post (K. Jordan et al. 2024), not archived here.** This paper is the
  archivable primary source for the scaled version; its own small-scale claim about vanilla Muon is
  a citation to that blog.
- **Optimizer papers are the specific place `choi2019comparisons` says to distrust**: a 2×
  advantage that comes with "no hyper-parameter tuning needed" is a claim about a tuning protocol
  as much as about an update rule, and the AdamW baseline here was grid-searched while Muon reused
  its hyperparameters. That is the *favourable* asymmetry for the baseline, which is the right
  direction — recorded because it is the first thing to check in any optimizer comparison.
