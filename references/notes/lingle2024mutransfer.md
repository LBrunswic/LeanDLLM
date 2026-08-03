# lingle2024mutransfer — An Empirical Study of µP Learning Rate Transfer

Lucas Lingle (Independent Researcher)
arXiv:2404.05728 (v6, 13 Feb 2025; earlier versions titled *A Large-Scale Exploration of
µ-Transfer*) · fetched 2026-08-03 · `pdf/2404.05728.pdf`

## Substantiates
- **whitepaper §8.1, `peak LR 6e-4 → 3e-4`** — the independent replication that says *when*
  μ-Transfer breaks, which is what SCMD needs before betting a 2.4-day run on a pilot-tuned LR.
- **§8.1, `wd 0.1` with `torch.optim.AdamW`** — measures PyTorch's coupled weight decay **breaking
  LR transfer** outright.

## Verified quotes

> "does µ-Transfer yield near-optimal learning rates in practice? Studying over a dozen ablations
> with up to 1.2B parameters and 33B tokens and a large-scale experiment with up to 10B parameters
> and 190B tokens, we observe a positive answer for most settings, and discuss improvements
> otherwise." — Abstract

> "In our extensive ablations, transfer worked as promised in most cases, though not when using
> trainable RMSNorm parameters or the standard attention scale. The most effective workarounds for
> these cases were to use nonparametric RMSNorm and 1/D attention scale, both of which improved model
> performance and enabled learning rate transfer. We also found the standard implementation of weight
> decay can prevent transfer, and found omitting decay from the proxy or switching to independent
> weight decay [55, 54] can improve transferability." — §6, Conclusion

**Three named failure modes, and SCMD is exposed to two of them.**
1. *Trainable norm parameters* — SCMD uses **LayerNorm with learnable affine** (`nn.LayerNorm`
   default). The paper's failure case is parametric RMSNorm; the mechanism (a learnable per-channel
   gain whose optimal LR does not follow the μP rule) is the same.
2. *The standard `1/sqrt(D)` attention scale* — SCMD uses SDPA/flash, which is `1/sqrt(head_dim)`.
3. *PyTorch/Optax coupled weight decay* — SCMD uses `torch.optim.AdamW`.

> "In libraries such as Pytorch and Optax, the AdamW optimizer [22] essentially takes a schedule
> {st }Tt=1 and a hyperparameter λ, and computes the decay coefficient as ηλst rather than using λst
> , where η is the learning rate for a given parameter tensor." — §4.2.8

> "As shown in Table 4, when using this version of weight decay, α also did not transfer from the
> smallest model to the larger ones." — §4.2.8

Independent corroboration of `wortsman2023proxies` §3.2.2 from a different angle: PyTorch's
`weight_decay` is `η·λ·s_t`, so it rides the LR schedule.

> "Based on these observations, a heuristic strategy for using this version of weight decay would be
> to omit it when training the proxy model, and apply it to the target model only." — §4.2.8

A cheap workaround if SCMD keeps `torch.optim.AdamW`: **no weight decay in the pilot sweep, weight
decay in the main run.**

> "We observe the optimal (α, λ) appears to transfer, but for one fixed choice of decay, λ = 10−3 ,
> the optimal α alone did not. This was possibly due to training instabilities in the larger models
> not observed in the proxy model, and suggests that optimizing (α, λ) may be important for
> independent weight decay." — §4.2.8

Even with *independent* decay, LR and weight decay have to be swept **jointly**, not one at a time.

> "the usual 1/ D attention scale appears quite suboptimal, yielding worse performance than the
> corresponding µP baselines and preventing transfer of the learning rate optimum from the proxy
> model with M = 128." — §4.2.5

(the `√` is dropped by `pdftotext`: the scale in question is `1/√D`.)

> "The lack of transfer is resolved for both settings D ∈ {32, 128} when using float32 precision and
> averaging over three seeds, but not when averaging over three randoms seeds alone (Table 9). This
> suggests that choices of constant multiplier may impact learning" — §4.2.5

**Precision matters for transfer.** SCMD runs bf16 autocast with fp32 master weights, which is the
mitigated case, but the observation that a transfer failure can be a *seed-and-precision artefact* is
a warning against concluding anything from a single pilot run.

> "As shown in Table 4, the 4× smaller batch size admits transfer of the learning rate via µP.
> Nonetheless, further research on the permissible batch sizes for µ-Transfer seems advisable." —
> §4.4.1

> "the Lion optimizer did not admit transfer of the base learning rate from the smallest model size.
> The scaling rules do appear to preserve the optimum α between larger models. When averaging over
> three random seeds for the proxy model (Table 9), transfer is restored." — §4.4

> "we found µ-Transfer from a 2M parameter model approximately predicted the optimal learning rate
> from a sweep at the scale of 10B parameters, though we observed a slight drift in the α optimum
> across the 4000× scale increase." — §6

**2M → 10B is a 4000× jump with only a slight drift.** SCMD's 47M → 145M is 3×. The scale ratio is
not the risk; the three implementation details above are.

## Caveats
- **Decoder-only transformers, single pass, TPU/JAX.** SCMD is encoder–decoder masked diffusion. All
  the failure modes named are properties of the parametrisation and the optimiser, not of the
  objective, so they should transfer in kind — but "should" is doing work.
- The paper scales **width only** (`M` from 128 to 2048, `L = 24` fixed in the main tables). SCMD
  changes width *and* depth together, which is the case `yang2022mutransfer` itself flags as weaker
  (init std does not transfer across depth).
- Everything here is about the **learning rate**. It says nothing about whether dropout or the
  weight-decay *value* transfers — `yang2022mutransfer` Table 1 says they do not.
- All losses are validation cross-entropy on web text. No downstream metric, no repeated data.
- A single-author preprint with TPU-Research-Cloud compute; the 10B/190B arm is one run. The
  ablation tables (1.2B/33B) are the load-bearing part.
