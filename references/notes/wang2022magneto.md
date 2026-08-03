# wang2022magneto — Foundation Transformers (MAGNETO)

Hongyu Wang, Shuming Ma, Shaohan Huang, Li Dong, Wenhui Wang, Zhiliang Peng, Yu Wu, Payal Bajaj,
Saksham Singhal, Alon Benhaim, Barun Patra, Zhun Liu, Vishrav Chaudhary, Xia Song, Furu Wei
arXiv:2210.06423 · fetched 2026-08-03 · `pdf/2210.06423.pdf`

## Substantiates
- **whitepaper §5.2 — initialisation for an encoder-decoder, and normalisation placement, in ONE
  paper that runs both a masked LM and an encoder-decoder.** `wang2022deepnet` (held) derives the
  encoder/decoder constants; this is the follow-up that ships them as a recipe, adds Sub-LN, and
  measures the result on **BERT-base masked LM (12 layers, 768 hidden — `main-150M`'s width)** and
  on an **18+18-layer, `d = 512` encoder-decoder — `pilot-40M`'s width, scaled deep.**
- **§5.1 cross-attention.** It is the only source found that states an explicit normalisation and
  initialisation policy *for the cross-attention pathway specifically*, which SCMD's spec does not
  mention at all.
- **R8 — training instability.** Its 18L-18L result is a measured depth ceiling for post-norm at
  SCMD's pilot width.

## Verified quotes

> "Specifically, we propose Sub-LayerNorm for good expressivity, and the initialization strategy
> theoretically derived from DeepNet (Wang et al., 2022a) for stable scaling up." — Abstract

> "compared to the Pre-LN variant, Sub-LN introduces another LayerNorm inside each sublayer (i.e.,
> multi-head self-attention, and feed-forward network): one before the input projection, and the
> other before the output projection." — §2

> "following the derivation from DeepNet, the weights of query projection and key projection are
> not scaled during initialization." — §2

> "Besides, there is only one LayerNorm inside the cross-attention for the encoder-decoder
> architecture and we do not scale the initialized weights of cross-attention." — Fig. 2 caption

> "Apply standard initialization (e.g., Xavier initialization) for each encoder and decoder layer."
> — §3.2, *Encoder-decoder architecture*, step 1

> "For encoder layers, scale the weights of feed-forward networks as well as the value projection
> and the output projection of attention layers by" — §3.2, step 2

> "For decoder layers, scale the weights of feed-forward networks as well as the value projection
> and the output projection of attention layers by" — §3.2, step 3

> "We adopt the BERT-base setting and train a model with 12 layers, 768 hidden dimensions, and 3072
> FFN dimensions." — §4.2

> "We search the pre-training learning rate among {5e-4, 1e-3, 2e-3, 3e-3}, and choose the largest
> one that can converge." — §4.2

> "It shows that M AGNETO has better performance than the strong baselines with a gain of average
> 0.6 points." — §4.2

> "We implement M AGNETO with an 18-layer encoder, an 18-layer decoder, and 512 hidden dimension."
> — §4.3

> "Post-LN can not converge with the depth of 18L-18L due to the training instability. Pre-LN is
> the standard alternative when the model is deep and large. Compared to Pre-LN and its variant
> Normformer, M AGNETO has an improvement of average 0.5 and 0.6 BLEU scores" — §4.3

## The encoder-decoder initialisation recipe, transcribed

The formulae are typeset and `pdftotext` renders them as fragments, so they are stated here rather
than quoted, from the §3.2 box and the Figure 2 table (`N`-layer encoder, `M`-layer decoder):

1. Xavier-initialise every encoder and decoder layer.
2. **Encoder layers:** scale the FFN weights and the attention value/output projections by
   `γ_enc = sqrt( (1/3) · log(3M) · log(2N) )`.
3. **Decoder layers:** scale the same weights by `γ_dec = sqrt( log(3M) )`.
4. **Query and key projections are NOT scaled**, and **cross-attention weights are NOT scaled**.

Figure 2's pseudocode applies these as `nn.init.xavier_normal_(w, gain=γ)`.

**For SCMD's shapes [d], with natural logs:**

| tier | N/M | `γ_enc` | `γ_dec` |
|---|---|---|---|
| `pilot-40M` | 4/6 | **1.415** | **1.700** |
| `main-150M` | 6/8 | **1.622** | **1.783** |

**These are greater than 1, and that is the opposite direction from DeepNet's own printed
constants** — `wang2022deepnet`'s encoder weight scale at `N=4, M=6` is `0.87·(N⁴M)^(−1/16) =
0.550` (see that note's table). Both papers claim the *same* derivation for the *same* purpose.
The PDFs do not reconcile it, and the difference is not a detail: one shrinks the encoder's
initialisation by ~2×, the other grows it by ~1.4×. **P4 must read the released implementation
before adopting either constant, and should treat the two notes' tables as a flag, not a recipe.**
What survives the ambiguity is structural and is the actually useful part: **the encoder and the
decoder get *different* constants, the constant depends on *both* depths, and the cross-attention
and the Q/K projections get none** — three facts SCMD's spec does not currently encode at all.

## Caveats
- **The derivation assumes Sub-LN.** Steps 2–3 are derived for MAGNETO's placement, not for plain
  pre-norm; DeepNet (`wang2022deepnet`, held) derives the post-norm/DeepNorm version. Lifting the
  constants onto SCMD's pre-norm stack without the extra LayerNorms is an extrapolation, and the
  paper does not license it.
- **Sub-LN adds two LayerNorms per sublayer.** On a 5,248-position encoder that is real bandwidth,
  and `geiping2023cramming` reports *"no additional benefit from other variants of this
  modification"* at a single-GPU budget. The stronger, cheaper claim to take from this paper is the
  **initialisation**, not Sub-LN.
- **Effect sizes are small and the baselines are strong:** +0.6 GLUE average over Pre-LN at
  BERT-base (3 seeds), +0.5/+0.6 BLEU on OPUS-100 at 18+18 layers. The stability claim ("the
  largest learning rate that can converge") is the more durable one.
- **No arm at 47M and none on repeated data.** The 18L-18L post-norm divergence is at `d = 512` but
  with a 500K-token batch for 100K steps — far outside SCMD's budget.
