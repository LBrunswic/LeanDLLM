# li2026granularity — When to Plan, When to Polish: Noise Level as a Granularity Axis for Diffusion Language Models

Peihong Li, Yuanjie Shi, Yan Yan (Washington State University)
arXiv preprint, Jun 2026 · arXiv:2606.21802 · fetched 2026-08-03 · `pdf/2606.21802.pdf`

## Substantiates
- **whitepaper §6 masking granularity — the direct re-pricing of `p_tac = 0.5`.** SCMD flips a
  `t`-independent coin: half the time it masks whole tactics, half the time individual tokens, at
  every noise level. This paper's whole thesis is that the granularity should be a **function of `t`**
  — spans at high mask rate, tokens at low — and it ablates the two halves (training exposure,
  inference commitment) separately to show that neither alone works.
- **§6 conditioning** — the setting is explicitly *conditional* masked diffusion with a visible,
  uncorrupted context and only the answer region denoised, which is SCMD's setup and almost nobody
  else's.
- **§8.1 sampling** — the inference half is span-level *commitment*: at high noise, commit a
  confident group rather than a confident token, which is a direct alternative to SCMD's per-position
  confidence ranking.

## Verified quotes

> "Standard tokenwise diffusion LMs keep training corruption and inference commitment at token
> granularity throughout denoising. At high noise, this leaves scattered local fragments rather than
> coherent evidence, making it hard to form early coarse structure, exactly what planning-sensitive
> generation requires." — Abstract

> "High noise steps use coherent token groups to support early meaning commitment, while low noise
> steps return to token level refinement." — Abstract

> "Building on this diffusion setup, this paper focuses on the conditional masked case, where a
> visible context is kept fixed and only the target answer is denoised. The context stays visible,
> and only answer positions are corrupted." — §3

> "Structured exposure samples masks over these groups while preserving the marginal masking
> probability of each token. Therefore, each answer token is still masked with probability" — §4.1

> "in expectation, but high-noise examples contain span-correlated visible evidence instead of
> isolated token remnants." — §4.1

> "These groups are not learned semantic spans; they are a simple token-order partition used to
> control the granularity of corruption. Importantly, these groups do not require access to semantic
> boundaries; they are simple consecutive blocks of answer tokens whose size is controlled by the
> noise level." — §4.1

> "NDGC uses the same token prediction loss as the baseline. It only changes how the corrupted state"
> — §4.1

> "is sampled." — §4.1

**The marginal-preservation property is the design constraint SCMD's `p_tac` already satisfies and
should state explicitly.** Changing *which* positions are masked without changing *how many* keeps
the `1/t` weighting and the NELBO's bookkeeping intact; a granularity scheme that also changed the
expected mask count would silently reweight the objective. `p_tac = 0.5` preserves the marginal only
if the tactic-span sampler is constructed to hit the same expected rate as the token sampler, which
`scmd/model`'s objective code must be doing but §6 does not say.

> "If high-noise training presents evidence at the group level, then high-noise sampling should also
> make decisions at the group level. Otherwise, the sampler would return to isolated token
> commitments even though the model was trained to use coarser evidence." — §4.2

### Table 2 — BD3LM on Synthetic-V4, two-seed means

| system | final topic coverage | order acc. | exact skeleton | early recovery | early order | bad output ↓ |
|---|---|---|---|---|---|---|
| BD3LM baseline (uniform tokenwise) | 27.8% | 26.6% | 2.0% | 28.7% | 27.5% | 99.7% |
| structured **commitment** only | 54.5% | 46.6% | 0.3% | 56.9% | 47.9% | 89.0% |
| structured **exposure** only | 58.6% | 52.4% | 0.1% | 51.7% | 46.1% | 19.8% |
| tokenwise early (exposure, token commit) | 82.7% | 78.8% | 46.7% | 57.5% | 53.6% | 8.3% |
| budget-matched tokenwise | 82.71% | 78.4% | 44.4% | 57.9% | 53.9% | 7.0% |
| **NDGC, Bmax = 16** | **84.2%** | **79.8%** | **50.4%** | **79.1%** | **77.0%** | 3.7% |
| NDGC, Bmax = 8 | 81.1% | 76.6% | 39.0% | 77.0% | 72.9% | **2.4%** |
| NDGC, Bmax = 32 | 82.7% | 78.9% | 47.0% | 74.5% | 71.1% | 5.0% |

> "Thus structured exposure without matched commitment leaves a train–inference granularity
> mismatch." — §5

> "These controls reach high final coverage, 82.7% and 82.71%, with exact matches of 46.7% and 44.4%.
> However, their Early recovery avg. scores are only 57.5% and 57.9%" — §5

**Read the fourth and fifth rows against the last, because they are the ones that bear on SCMD.**
Structured *training exposure alone*, decoded token-by-token, already recovers most of the final
quality — 82.7% coverage against NDGC's 84.2%, 46.7% exact against 50.4%. The large remaining gap is
in the **early** columns (57.5% → 79.1% recovery, 53.6% → 77.0% order), i.e. in how quickly the
skeleton forms, not in where the sample ends up. **SCMD does structured exposure (tactic spans in
training) and token-level commitment (per-position confidence ranking) — exactly the "tokenwise
early" row.** So this paper's evidence says SCMD's current combination is on the good side of the big
effect and forgoing the smaller one, which is a reassuring reading and the one to record. The
matching span-level *commitment* rule — commit a whole confident tactic rather than its highest-
confidence token — is a §8.1 experiment with an obvious Lean meaning and a cheap implementation, and
`benhamu2025ebsampler`'s entropy bound is a principled way to choose the group size dynamically
instead of the fixed `B(t)` schedule used here.

**The one place SCMD's spec is at odds with this paper is the `t`-independence of `p_tac`.** NDGC's
`B(t)` interpolates from `Bmax` at high noise to 1 at low noise, and the `Bmax` sweep is non-monotone
(8 / 16 / 32 → 39.0 / 50.4 / 47.0 exact skeleton). A constant 50/50 span/token mixture spends half
its *low-`t`* draws masking whole tactics — the regime the paper argues should be token-level
polishing — and half its *high-`t`* draws masking isolated tokens, which is the regime it argues
produces "scattered word crumbs". **Making `p_tac` a function of `t` is a one-line change with a
published rationale and no published measurement at SCMD's scale; it belongs in P4's ablation list,
not in the spec.**

## Caveats
- **The paper does not print parameter counts.** The backbones are BD3LM, MDLM and SEDD "adapted to
  conditional generation", run on 2 NVIDIA H100s; without a stated size the scale-of-validation
  convention this tier enforces cannot be satisfied, and that is a real weakness of the entry.
- **The primary benchmark is synthetic.** Synthetic-V4 is the authors' own controlled topic-skeleton
  task whose evaluator uses gold topic lexicons; WritingPrompts is the only naturalistic check and it
  carries no skeleton metrics. Nothing here is a correctness oracle.
- **Two seeds**, and the paper says so — differences under ~2 points (e.g. NDGC-32 vs. tokenwise
  early) should not be read as real. The baseline-to-NDGC gaps are far larger.
- **The BD3LM baseline is chosen because it fails badly** on this task ("a high-headroom BD3LM
  mechanism test"); the MDLM and SEDD cross-backbone checks start from healthy baselines and show
  smaller gains, which the paper reports honestly and which is the number to believe for a
  well-behaved model.
- NDGC's groups are **contiguous blocks in token order**, deliberately *not* semantic spans. SCMD's
  are semantic (whole tactics). Whether the mechanism survives when the group boundaries are
  meaningful rather than arbitrary is untested — `joshi2020spanbert` §6.1 is a mild warning that
  linguistically-chosen spans do not automatically beat random ones.
