# liu2024mobilellm — MobileLLM: Optimizing Sub-billion Parameter Language Models for On-Device Use Cases

Zechun Liu, Changsheng Zhao, Forrest Iandola, Chen Lai, Yuandong Tian, Igor Fedorov, Yunyang Xiong,
Ernie Chang, Yangyang Shi, Raghuraman Krishnamoorthi, Liangzhen Lai, Vikas Chandra
ICML 2024 · arXiv:2402.14905 · fetched 2026-08-03 · `pdf/2402.14905.pdf`

## Substantiates
- **whitepaper §5.2 — depth vs width at fixed parameter count.** This is the only large,
  clean depth-vs-width sweep run **at 125M and 350M**, i.e. straddling SCMD's 47M/145M rather than
  extrapolating down from 1B+. It **contradicts SCMD's shallow 4+6 / 6+8 layer spec.**
- **§5.2 head count / head_dim** — a direct sweep over `{8, 16, 32}` heads at ~135M.
- **§5.3 embedding tying** — a param-matched measurement of what tying costs and what reinvesting
  the savings in depth buys back.

## Verified quotes

> "For compact models, prioritizing depth over width yields superior performance, assessed through
> zero-shot common sense reasoning tasks." — Table 11 caption

> "The findings indicate that shallow architectures with fewer than 10 layers perform poorly in
> reasoning or handling comprehension tasks. Models with 10-20 layers exhibit improved accuracy,
> while further increasing depth continues to provide significant benefits across all three tasks.
> Notably, the optimal depth is found to be near 30 layers for sub-billion scale models." — App. C

### Table 11 — iso-parameter depth/width sweep (zero-shot common-sense average)

| #Layer | #Heads | Dim | #Params (M) | Avg. |
|---|---|---|---|---|
| 4 | 20 | 1280 | 163.2 | 43.3 |
| 6 | 16 | 1024 | 142.6 | 42.3 |
| 8 | 14 | 896 | 138.1 | 43.0 |
| **12** | **12** | **768** | **134.1** | **43.9** |
| 18 | 10 | 640 | 132.4 | 43.9 |
| **24** | 9 | 576 | 132.4 | **44.8** |
| **30** | 8 | 512 | 135.0 | **44.8** |
| 42 | 7 | 448 | 134.6 | 44.5 |
| 62 | 6 | 384 | 134.3 | 44.7 |
| 5 | 32 | 2048 | 388.0 | 47.1 |
| 15 | 20 | 1280 | 386.7 | 48.7 |
| 24 | 16 | 1024 | 373.8 | 49.4 |
| **32** | 14 | 896 | 380.3 | **49.8** |
| 66 | 10 | 640 | 376.2 | 49.5 |

**This is the row SCMD should look at.** `main-150M` is `d_model = 768`, 6 encoder + 8 decoder = **14
layers** — the nearest MobileLLM configuration is *12 layers, dim 768, 134.1M → 43.9*, which is
**0.9 points below** the 24–30-layer optimum at the same parameter count. The 4-layer/dim-1280 row
(43.3) is 1.5 points below it. The curve is monotone-improving to 24–30 layers and then flat, at
both 135M and 380M.

> "The findings shown in Table 13 indicate that using 16 heads, with a head dimension close to 64,
> and 4 key-value heads, yields the best accuracy and memory trade-off." — App. D

**head_dim ≈ 64 is confirmed at SCMD's scale**, which is what the current spec already uses (512/8
and 768/12). The sweep was over `{8, 16, 32}` heads on an 8-layer 125M (dim 896) and a 15-layer 350M
(dim 1280).

### Table 1 — input–output embedding sharing (30-layer, dim 512)

| Model | #Params | Avg. |
|---|---|---|
| Without emb-share | 135M | 44.8 |
| + emb-share | 119M | 44.6 |
| + emb-share, ↑ depth (32 layers) | 125M | **45.0** |

**Tying costs 0.2 points and saves 12% of the parameters; spending those parameters on two more
layers returns 45.0, beating the untied 135M baseline while still being 10M smaller.** For SCMD —
which already ties — this is the argument that the tie is not merely acceptable but *the right
trade* at this scale, provided the savings are reinvested in depth.

> "By changing the vanilla FFN (F C → ReLU → F C) to SwiGLU, The average performance on zero-shot
> reasoning tasks is boosted from 42.6 to 43.9 for the 125M model." — §2.2.1

**+1.3 points on the zero-shot reasoning average, at 125M — and only at 125M.** The paper reports no
SwiGLU number for the 350M model; `SwiGLU` occurs four times in the PDF and only this one carries a
measurement. So it corroborates `shazeer2020glu` / `narang2021modifications` at *one* size near
SCMD's, on a different objective and a different codebase, and says nothing about whether the gain
holds at 350M.

## Caveats
- **Decoder-only, causal, autoregressive, trained on 0.25T–1T tokens single-epoch.** SCMD is an
  encoder-decoder trained with a masked-diffusion objective on **31.6M tokens repeated 100×**. Depth
  buys sequential computation for multi-step reasoning under an AR decode; SCMD's decoder runs
  32–64 *parallel* denoising passes, so the model can spend refinement steps where an AR model must
  spend layers. **The depth argument is therefore weaker for SCMD than the table suggests, and this
  is the single biggest unknown in this note.**
- **`narang2021modifications` disagrees.** At 223M on an *encoder-decoder* with a *masked denoising*
  objective, the same sweep is nearly flat: 6 → 24 layers spans only 0.026 nats and is non-monotone
  (24L worse than 18L). The two ablations differ in architecture, objective *and* metric
  (downstream accuracy vs held-out loss). **A depth change to SCMD should be treated as an open
  question to test at P4, not a settled recipe.**
- **The metric is zero-shot common-sense accuracy on 8 benchmarks**, whose seed variance is not
  reported. Differences of 0.2–0.5 points (e.g. the whole embedding-sharing effect) may be noise;
  the 1.5-point depth effect is more likely real.
- **An encoder-decoder has two depths.** MobileLLM's "layers" are one stack. SCMD's premise pathway
  traverses 4 encoder + 6 decoder layers, its proof pathway only 6. How to map "30 layers" onto an
  asymmetric two-stack model is **not answered by this paper or any other** (see
  `zhang2025redllm`'s own limitations section).
- Trained on far more tokens per parameter than SCMD will see; a deep-thin model is harder to
  optimise and MobileLLM had the token budget to absorb that.
