# levine2020depthwidth — The Depth-to-Width Interplay in Self-Attention

Yoav Levine, Noam Wies, Or Sharir, Hofit Bata, Amnon Shashua
NeurIPS 2020 · arXiv:2006.12467 · fetched 2026-08-03 · `pdf/2006.12467.pdf`

## Substantiates
- **whitepaper §5.2 — depth vs width, with a *fitted rule* instead of a table.** The only source
  found that produces an **optimal depth as a function of parameter count**, fitted on models
  **from 10⁶ to 6 × 10⁸ parameters** — a range whose lower half is `pilot-40M` and whose middle is
  `main-150M`, unlike every other depth source in this tier which extrapolates down from ≥125M.
- **§5.2 — the "too deep" failure mode.** It is the one paper that reports depth *hurting* at small
  parameter counts, which is the risk the rest of Tier G.1's deep-and-narrow chorus does not price.

## Verified quotes

> "We theoretically predict a width-dependent transition between depth-efficiency and
> depth-inefficiency in self-attention. We conduct systematic empirical ablations on networks of
> depths 6 to 48 that clearly reveal the theoretically predicted behaviors, and provide explicit
> quantitative suggestions regarding the optimal depth-to-width allocation for a given
> self-attention network size." — Abstract

> "We establish in section 4 the existence of a depth threshold which depends logarithmically on
> the width dx" — §1.1

> "for two networks with the same parameter count but of different depths L1 < L2 and widths d2 <
> d1 , our theory indicates that: (1) there is no advantage to the deeper network when its
> dimension d2 is too small (width caps the benefit of the added layers of depths L1 + 1, ..., L2 ),
> but (2) the deeper network should outperform the shallower one when its width d2 is large enough
> such that the added layers are in the depth-efficiency regime." — §1.2

> "We trained common self-attention architectures of depths L = 6, 12, 18, 24, 30, 36, 48 and
> varying widths, such that the network sizes range between" — §5.1

> "We trained decoder-only (unidirectional) models, by optimizing the autoregressive log-likelihood
> of the training examples. We used a smaller than usual vocabulary size of 2000 so that the
> vocabulary embedding parameters, given by dx · V for a vocabulary of size V , would constitute a
> small fraction of the learned parameters for all data points." — §5.1

> "A surprising phenomenon is seen in figures 2(b,c): for small enough network sizes, deeper
> self-attention networks perform worse than shallow ones. We leave a theoretical treatment of this
> regime for future work." — §5.2.2

> "for a given network size, a certain network can be too shallow, as we predicted theoretically
> and corroborated empirically above, but it can also be too deep." — §5.2.2

> "we estimated the variance of the pretraining and evaluation procedure by rerunning 11 of the
> trained architectures three times each, and found it to be very low – the reported test loss is
> stable up to its third digit." — §5.1

### Table 1, first row — the only one at SCMD's scale

| Model | Size | Depth trained | Width trained | **Optimal depth by their fit** | **Optimal width** |
|---|---|---|---|---|---|
| GPT-3 Small | **125M** | 12 | 768 | **23** | **555** |
| GPT-3 Medium | 350M | 24 | 1024 | 32 | 886 |

**At 125M the fit prescribes 23 layers at width 555.** `main-150M` is 14 layers at width 768 —
i.e. **too shallow and too wide by this rule**, in the same direction and by a similar margin as
`liu2024mobilellm` (24–30 layers at 135M), `warner2024modernbert` (22 layers at 149M) and
`tay2022scale` (Small 24L). Four independent fits, three empirical and one theoretical, put
SCMD's `main-150M` in the too-shallow region.

## The caution this note exists to carry

**Depth is not monotone at small parameter counts, and this is the only source that says so with a
measurement.** §5.2.2's "width-efficiency" regime — *"for small enough network sizes, deeper
self-attention networks perform worse than shallow ones"* — is an empirical finding the paper's own
theory does **not** predict and explicitly leaves open. It is the mechanism by which
`geiping2023cramming`'s deep-narrow null result could be right on its own terms rather than only
because of its wall-clock cap.

**For SCMD this converts question (b) from "should we go deeper" into "at 47M, which side of the
transition are we on".** The paper's answer is `L_th(d_x) ~ log(d_x)`: the threshold grows only
logarithmically in width, so at `d = 512` the depth-efficient region extends well past 10 layers.
`pilot-40M`'s 4+6 is not near a too-deep boundary; it is in the region where the fit says depth
still pays. **That is the useful reading — not the Table 1 number, which is for a decoder-only
model at 2.4× the parameters.**

## Caveats
- **Decoder-only, autoregressive, vocabulary 2,000.** The tiny vocabulary is deliberate (it keeps
  embeddings a small fraction of the parameter count) and it makes the parameter accounting *not*
  comparable to SCMD's, where a 16,384-token vocabulary at `d = 512` is 8.4M of 47.0M — **18% of
  the model**. Any "optimal depth at N parameters" rule fitted on embedding-light models overstates
  how many non-embedding parameters SCMD has to spend.
- **Table 1 is an extrapolation of a fit, not a measurement**, everywhere except its lowest rows.
  The paper reports ±20% uncertainty on the *network size* at L = 100 and does not report an
  uncertainty on the depths themselves.
- **The metric is held-out autoregressive test loss.** `tay2022scale` measured upstream loss and
  downstream accuracy *inverting* under encoder-depth scaling; this paper only has the upstream
  half, which is the half SCMD's R4 gate deliberately does not use.
- **Nothing here is bidirectional or encoder-decoder.** `turc2019wellread` and `raffel2020t5` are
  the bidirectional and encoder-decoder legs of the same question.
