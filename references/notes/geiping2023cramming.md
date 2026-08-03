# geiping2023cramming — Cramming: Training a Language Model on a Single GPU in One Day

Jonas Geiping, Tom Goldstein
ICML 2023 · arXiv:2212.14034 · fetched 2026-08-03 · `pdf/2212.14034.pdf`

## Substantiates
- **whitepaper §5.2, §5.4, §8.1 — the whole architecture surface, at SCMD's actual budget.** This
  is the closest published setting to SCMD in the entire library: a **bidirectional masked
  language model, trained completely from scratch, on ONE consumer GPU, for ONE day**, with the
  authors re-ablating *every* architecture line rather than importing a large-scale recipe. Where
  `narang2021modifications` says "modifications do not transfer at 223M on a cluster", this says
  what happens when you re-run the same question with a 24-hour single-card budget.
- **§5.2 depth vs width** — it is the one source that **contradicts** `liu2024mobilellm`,
  `tay2022scale`, `turc2019wellread` and `warner2024modernbert` on deep-and-narrow.
- **§5.2 activation/MLP** — the one measurement of GLU **without** a parameter-count compensation.
- **§5.3 embedding tying** — a direct test of decoupling at this budget.

## Verified quotes

> "We investigate the downstream performance achievable with a transformer-based language model
> trained completely from scratch with masked language modeling for a single day on a single
> consumer GPU." — Abstract

> "Training proceeds on a single GPU for 24 hours." — §2, the rules

> "In our implementation, we analyze both a setup with a classical rtx2080ti GPU (released
> September 2018) and separate setups with a more modern rtxa4000 or rtxa6000 GPU (released
> October 2020). We pair each unit with 4 CPU cores and 32GB of RAM." — §2

> "We observe that varying the transformer type and size has only minimal impact on the final loss
> after 24 hours." — §4.2

> "This constant depends almost entirely on the model size, not model type, so that all choices
> reach a MLM loss around 1.9 at the end of training." — §4.2

> "Rescaling architectures to be deep-narrow (Tay et al., 2021; Wies et al., 2021) provides no
> gains." — §4.2

> "We keep the original feedforward block largely unchanged, finding no benefits from changing to
> another activation than GELU. We do see small improvements from re-ordering the block into a
> gated linear unit (Dauphin et al., 2017). In contrast to other work, e.g. (Black et al., 2022),
> we do not increase the number of parameters in the FFN block to compensate for the halving of
> the hidden dimensionality due to gating." — §4.2, *Feedforward Block*

> "We see no improvements from decoupling the input and output embeddings (Chung et al., 2020)."
> — §4.2, *Embedding*

> "we find that pre-normalization with Layer Norms is beneficial over post Layer Norms" — §4.2,
> *Layer Structure*

> "Further, replacing Layer Normalization with RMS Normalization provides no gains (Zhang &
> Sennrich, 2019). We note that the key effect of pre-normalization is to stabilize training and
> enable larger learning rates and reduced warmup, and we see limited benefits from including it by
> itself." — §4.2

> "We find that we could decrease gradient costs by reducing the number of attention heads … as
> this parallelizes better on the GPU and provides a slight performance boost. Yet, reducing the
> amount of heads also decreases finetuning performance, so we ultimately keep all 12 heads."
> — §4.2, *Attention Block*

> "we ultimately find about two percentage points gained in average GLUE score through
> architectural changes, one percentage point in data changes, and half a p[r]ecentage point in
> training modifications." — §5.1 (the PDF prints *precentage*)

## The finding that re-prices SCMD's architecture work

**Under a fixed single-GPU wall-clock budget, architecture choice buys ~2 GLUE points, and
architecture *shape* buys approximately nothing.** Every variant reaches MLM loss ≈ 1.9; the
per-token learning rate differs by a multiplicative constant set by parameter count, and smaller
models pay that back in throughput. The paper's operational conclusion is that architecture
selection reduces to *"which choices speed up the gradient step at constant parameter count"* —
which is a very different design procedure from picking the best-performing block.

**This is the strongest available argument that P4 should not spend days on architecture search.**
It is also the strongest available argument that P4's *throughput* re-measurement (the §5.4
PENDING figures) is the load-bearing measurement, not an accounting chore.

## Where it disagrees with the rest of Tier G.1, and who is probably right

| line | Cramming | the others |
|---|---|---|
| deep-narrow | *"provides no gains"* | `tay2022scale` +5.2 avg (T5-Small 6L→16L); `turc2019wellread` 6L/512H > 2L/768H at equal params; `warner2024modernbert` ships 22 layers at 149M; `raffel2020t5` +1.93 GLUE iso-parameter |
| GLU | *"small improvements"*, params **not** compensated | `portes2023mosaicbert` adds 27M params for GLU and calls it Pareto-optimal; `shazeer2020glu` applies the 2/3 rule |
| NormFormer-style extra LNs | *"no additional benefit"* | `shleifer2021normformer` reports 57% of the compute to match baseline MLM perplexity |
| embedding decoupling | *"no improvements"* | `chung2021rethinking` +0.4 avg (naive), more from decoupled *shapes* |

**The reconciling variable is the budget, and it cuts SCMD's way in a specific direction.** Every
Cramming comparison is at **equal wall-clock on one GPU with single-pass data** — *"this produces
enough samples to run single-epoch training … where no data point is revisited"*. A deep-narrow
model is slower per step, so under a wall-clock cap it ingests fewer tokens, and in a
data-unconstrained single-pass regime tokens are the binding resource. **SCMD is the opposite
regime: the corpus is fixed at 31.6M tokens and is revisited 100 times.** Tokens are *not* the
binding resource; the wall-clock cost of a deeper model buys the same 100 epochs, just slower.
So Cramming's deep-narrow verdict is the one finding here whose *mechanism* does not transfer to
SCMD, and P4 should weigh `tay2022scale`/`turc2019wellread` above it on question (b).

## Caveats
- **BERT-base scale (~110M), single-epoch, 24h.** No 47M-parameter arm and no repeated-data arm.
- **GLUE is the metric.** Differences below ~0.5 points are inside its finetuning noise; the
  paper's own ablation reports effects of 0.5–2 points.
- **The 2080ti/A4000/A6000 are not a 4090**, and none of the throughput observations transfer to
  node1 without re-measurement — which is exactly what `[gpu24]` attestation exists to enforce.
- **The masking-rate and optimiser findings in §4.3 are not this note's territory** (Tier G.3/G.4).
