# henry2020qknorm — Query-Key Normalization for Transformers

Alex Henry, Prudhvi Raj Dachapally, Shubham Pawar, Yuxuan Chen (Cyndx Technologies)
Findings of EMNLP 2020 · arXiv:2010.04245 · fetched 2026-08-03 · `pdf/2010.04245.pdf`

## Substantiates
- **whitepaper §5.2 — attention.** The origin of QK-Norm, which `zhao2026stilltransfer` finds is
  one of only two modifications out of twenty to survive Bonferroni correction at 1.2B and the only
  one to also train stably at 3B. SCMD's spec does not include it.
- **Directly relevant regime**: this paper's models are **31M–48M parameter encoder-decoders trained
  from scratch on 10k–214k examples** — i.e. SCMD's parameter scale *and* SCMD's
  small-data-from-scratch regime, which almost nothing else in this lane is.

## Verified quotes

> "we propose QKN ORM, a normalization technique that modifies the attention mechanism to make the
> softmax function less prone to arbitrary saturation without sacrificing expressivity." — abstract

> "normalization along the head dimension of each query and key matrix prior to multiplying them and
> then scale up by a learnable parameter instead of dividing by the square root of the embedding
> dimension. We show improvements averaging 0.928 BLEU over state-of-the-art bilingual benchmarks
> for 5 low-resource translation pairs from the TED Talks corpus and IWSLT'15." — abstract

(The elided leading token is `ℓ₂`, which `pdftotext` renders as a backtick-2 ligature.)

The operation replaces `softmax(QKᵀ/√d)V` with `softmax(g · Q̂K̂ᵀ)V` where `Q̂, K̂` are ℓ₂-normalised
along the head dimension and `g` is a **learnable scalar**, initialised by

> "g0 = log2 (L2 − L)" — §3, eq. (3)

with `L` the sequence length. **This is the detail that matters and that the modern RMSNorm-based
QK-norm implementations drop.** The ℓ₂ normalisation bounds each logit into `[−g, g]`; without the
learned `g` restoring dynamic range, cosine-bounded logits are too flat for the softmax to be
selective. **SCMD's arithmetic**: decoder self-attention `L = Ly = 384` → `g₀ = log₂(384² − 384) =
log₂(147,072) = 17.17`; per-premise encoder attention `L = Lp = 80` → `g₀ = log₂(6,320) = 12.63`;
target encoder `L = Lt = 128` → `log₂(16,256) = 13.99`; **decoder cross-attention over the 5,248-position
memory** → `log₂(5248² − 5248) = log₂(27,536,256) = 24.71`. SCMD's four attention sites want **four
different `g₀`**, and the cross-attention one is the largest by ~7 bits — a fact that only shows up
because SCMD's memory is an order of magnitude longer than its queries.

**The paper's own measured result — and it is not an isolated ablation of QK-Norm:**

> "Incorporating QKNORM and using layer normalization instead of SCALENORM boosted performance by an
> average of 0.928 BLEU across the test sets for the 5 translation pairs." — §4, *Results*

Two things are changed at once in that comparison (QK-Norm **and** LayerNorm replacing ScaleNorm),
and the paper reports no arm that varies only one of them, so **0.928 BLEU is a joint effect and
this paper never isolates QK-Norm's own contribution.** Per-pair, Table 2 (Moses `multi-bleu`)
gives 32.79→33.24 en→vi, 36.09→36.75 ar→en, 28.28→28.96 en→he, 22.01→**24.21** gl→en, 32.58→33.23
sk→en; the largest single-pair gain is **+2.20 BLEU on gl→en**, which is also the smallest dataset
(10k examples).

The one large-looking number in the paper is from a side comparison built to motivate a heatmap
figure, not from the benchmark:

> "The models containing these encoders were trained for 10 epochs on IWSLT 2016 de→en (Cettolo et
> al., 2016) using the Annotated Transformer implementation, with the baseline model scoring 19.4
> BLEU and the QKNORM model scoring 24.33 BLEU on the test set" — §3

> "Though this heatmap comparison is obviously not systematic" — §3

Different dataset (IWSLT 2016 de→en, not one of the five), different codebase, 10 epochs, and
disclaimed by the authors. **Do not carry the 4.9-BLEU delta anywhere.**

## Caveats
- **Neural machine translation, 5 low-resource pairs, BLEU.** Not language modelling, not diffusion,
  no held-out loss reported. The gains are on tiny datasets (10k–214k examples) where *any*
  regulariser helps; the headline is **+0.928 BLEU on average**, and the largest per-pair gain
  (+2.20) is on the smallest pair.
- **No ablation isolates QK-Norm.** Table 2's arms differ in two components at once, and the paper's
  own conclusion says "identifying exactly where it helps and why requires further research". Any
  statement of the form "QK-Norm is worth X BLEU" is unsupported by this paper. (An earlier edition
  of this note quoted "*each technique contributes about 0.3 BLEU for an average improvement of 1.1
  BLEU across the test sets*" as QK-Norm's own ablation. That sentence is §2 *Background* and it
  reports **Nguyen and Salazar (2019)**'s FixNorm/PreNorm/ScaleNorm — the paper writes "They report
  that **each** technique", not "this technique". It has been removed.)
- **Post-LN with ScaleNorm/FixNorm baselines**, following Nguyen & Salazar (2019) — not SCMD's
  pre-LN LayerNorm stack. The modern QK-norm that `zhao2026stilltransfer` and `rybakov2024stability`
  evaluate is an **RMSNorm on Q and K**, which is *not* what this paper proposes: it is ℓ₂
  normalisation with a learned scalar and **no `1/√d`**. Citing "QK-norm" without saying which one
  is a real ambiguity in the literature, and the two differ in whether logit scale is learned.
- **48M parameters but ~8M training tokens.** SCMD has 31.6M tokens repeated 100×. Closer than most,
  still not the same.
- The `g₀ = log₂(L²−L)` rule assumes a *causal* attention over a homogeneous sequence. SCMD's
  cross-attention keys are 65 concatenated independent sequences and the query set is a different
  length from the key set; the rule of thumb has no derivation covering that.
- No stability claim: this paper motivates QK-Norm by **expressivity/saturation**, not by divergence.
  The stability framing comes later (Dehghani et al. 2023, `wortsman2023proxies`).
