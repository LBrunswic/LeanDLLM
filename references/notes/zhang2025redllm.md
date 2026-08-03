# zhang2025redllm — Encoder-Decoder or Decoder-Only? Revisiting Encoder-Decoder Large Language Model

Biao Zhang, Yong Cheng, Siamak Shakeri, Xinyi Wang, Min Ma, Orhan Firat (Google DeepMind)
Preprint · arXiv:2510.26622 · fetched 2026-08-03 · `pdf/2510.26622.pdf`

## Substantiates
- **whitepaper §5.1 — the encoder-decoder choice itself.** The only modern scaling-law comparison
  of encoder-decoder (RedLLM) vs decoder-only (DecLLM) under a shared recipe, **from ~150M to 8B**,
  with the 150M point inside SCMD's range.
- **R4 — the matched-baseline methodology.** It states the param-matching-vs-compute-matching
  problem explicitly and shows the two bases give **different answers**.

## Verified quotes

> "We conduct a comprehensive comparison between RedLLM, pretrained with prefix language modeling
> (LM), and DecLLM, pretrained with causal LM, at different model scales, ranging from ∼150M to
> ∼8B." — abstract

> "Doubling model parameters for RedLLM as in (Wang et al., 2022; Tay et al., 2022) is arguably
> unfair. We instead resort to scaling law (Kaplan et al., 2020) and compare them under two factors:
> model parameters and training Flops." — §5

(What the paper calls unfair is **doubling** RedLLM's parameters to compensate for its architecture,
which is the practice it declines to inherit. An earlier edition of this note rendered the first
words as "matching the number of parameters for RedLLM", which reverses which convention is being
objected to. The paper's own basis is *two* bases reported side by side — params **and** Flops.)

> "DecLLM is more parameter efficient, outperforming RedLLM by a consistent gap under the same
> amount of parameters. However, this comes at the cost of computational inefficiency, as it
> requires approximately double the Flops to train under similar conditions. When shifting the
> comparison basis to compute, the quality gap almost disappears where both scaling curves nearly
> overlap." — §5

**This is the finding R4 must absorb.** Whitepaper §9 defines "matched" as *same premise encoder,
same parameter count, differing in one flag*. This paper demonstrates that on an
encoder-decoder-vs-decoder-only axis, **param-matching and compute-matching invert the verdict**.
SCMD's matched-AR arm shares the architecture and flips a causal mask, which is a much tighter
control than RedLLM-vs-DecLLM — but the causal flag changes *how many tokens produce gradient per
step*, so the same objection applies in a different form and **R4 should pre-register which basis it
matches on, and preferably report both.**

Fitted scaling exponents (Table 1b) are close: on RedPajama, Flops 0.20 (Dec) vs 0.24 (Red),
params 0.17 vs 0.18; on Paloma, 0.24 vs 0.27 and 0.20 vs 0.20.

> "Our current study focused on balanced architectures, where the encoder and decoder have an equal
> number of layers. Investigating imbalanced architectures, [the running page header falls here in
> the PDF's text layer] such as those with a deep encoder and a shallow decoder, presents a
> compelling avenue." — §7, *Conclusion and Future Work*

**The enc/dec layer split is an acknowledged open question in the literature.** SCMD's 4/6 and 6/8
are *decoder-heavy imbalanced* splits, and nothing in this paper — or in
`narang2021modifications`, which uses 12/12 — validates or refutes them. Cross-ref
`dejong2023fido`, which argues from measured cost for the *opposite* imbalance in a retrieval
setting.

Also worth carrying: their 150M configuration is `d = 1024, d_ffn = 4096, h = 8, d_h = 128,
L = 3/3` — **far wider and shallower than SCMD's main-150M** (`d = 768, h = 12, d_h = 64, 6/8`),
with `head_dim = 128` rather than 64. And their pretraining recipe uses **z-loss 1e-4** and
`grad clip 1.0` for both architectures (Table 1c).

> "At finetuning, RedLLM benefits from the bidirectional attention in its encoder" — §1

> "After instruction tuning, RedLLM achieves comparable zero- and few-shot performance to DecLLM
> across scales while enjoying significantly better inference efficiency." — §1

RedLLM is weak at *zero-shot from pretraining* and strong at *finetuning and inference cost*. SCMD
is never evaluated zero-shot from a raw LM objective — it is trained directly on its target task —
so the axis on which RedLLM loses is the one SCMD does not use.

## Caveats
- **Prefix-LM vs causal-LM, both autoregressive over the target.** SCMD's decoder is bidirectional
  masked diffusion; neither arm here is that. The conclusion "encoder-decoder scales comparably"
  transfers to SCMD's *shape*, not to its *objective*.
- **Rotary positions on all attentions including cross-attention, with continuous positions.** SCMD
  uses learned absolute positions with deliberately **no cross-premise position**. This paper cannot
  be cited for SCMD's positional design (lane B).
- **Balanced 3/3 … 14/14 stacks only.** No evidence about 4/6 or 6/8.
- **150M is the smallest point** and the scaling fits are dominated by the 1B–8B points; the 150M
  configuration is also very shallow (3+3), so it is not a clean proxy for a 10–14-layer model.
- Adafactor with a fixed 0.001 finetuning LR; SCMD uses AdamW + cosine.
- Their encoder sees 1024 tokens of the same text stream; SCMD's encoder sees **65 independent short
  sequences**. The FLOP argument ("roughly double the Flops for DecLLM") does not carry over to
  SCMD's factorised encoder at all.
