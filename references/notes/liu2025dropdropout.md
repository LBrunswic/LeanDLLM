# liu2025dropdropout — Drop Dropout on Single-Epoch Language Model Pretraining

Houjun Liu, John Bauer, Christopher D. Manning
(Stanford University)
Findings of ACL 2025 · arXiv:2505.24788 · fetched 2026-08-03 · `pdf/2505.24788.pdf`

## Substantiates
- **whitepaper §8.1 `dropout 0.0 encoder / 0.1 decoder`** — the negative control for `xue2023repeat`
  (held). `xue2023repeat` measures dropout as **+1.2 under repetition** and −0.9 with plentiful data;
  this paper isolates the plentiful-data half at higher resolution and on a **masked (BERT)** arm as
  well as an AR one, and finds dropout strictly harmful there. Together they pin the sign of the
  effect to the repetition axis, which is the axis SCMD is extreme on.

## Verified quotes

The premise and the finding:

> "Yet, single-epoch pretraining tasks common to modern LLMs yield minimal overfitting, leading to
> dropout not being used for large LLMs. Nevertheless, no thorough empirical investigation has been
> done on the role of dropout in LM pretraining." — Abstract

> "Through experiments in single-epoch pretraining of both masked (BERT) and autoregressive (Pythia
> 160M and 1.4B) LMs with varying levels of dropout, we find that downstream performance in language
> modeling, morpho-syntax (BLiMP), question answering (SQuAD), and natural-language inference (MNLI)
> improves when dropout is not applied during pretraining." — Abstract

> "We find that the complete removal of dropout (including early dropout) during pretraining yielded
> the most capable models across all measures." — §1

> "Therefore, we advocate to drop dropout during single-epoch pretraining." — Abstract

Early dropout does not rescue it either:

> "also degrades performance over applying no dropout at all" — Abstract

The grid and the setup:

> "We apply pretraining dropout at p" [= 0.0, p = 0.1, and p =] "0.3 on the attention and MLP
> blocks." — §3.1

> "The BERT models are trained using the masked language modeling objective using the 10-billon-token
> slice of Huggingface FineWeb" — §3.1

The historical drift the paper opens with, which is context for SCMD's inherited 0.1:

> "The original transformer architecture" [(Vaswani et al., 2017)] "applies dropout p = 0.3 at each
> of its network layers. BERT" — §1

> "GPT-2" [(Radford et al., 2019),] "and T5" [(Raffel et al., 2020)] "all used dropout p = 0.1. Recent
> open language models such as LLaMA" [(Touvron et al., 2023)] "do not report any dropout use." — §1

## Caveats
- **Single-epoch pretraining only** — that is the whole point of the paper and it is exactly the
  condition SCMD does *not* satisfy. Nothing here is evidence against dropout at 100 epochs; it is
  evidence that the case for dropout rests entirely on repetition.
- **BERT-base (110M) MLM on 10B FineWeb tokens; Pythia 160M and 1.4B AR on the deduplicated Pile.**
  No diffusion, no encoder–decoder, no pointer head. The masked arm is the relevant one for SCMD and
  it is a *bidirectional encoder*, so it speaks to SCMD's encoder rather than to its decoder.
- Dropout is applied "on the attention and MLP blocks" uniformly; the paper does not ablate
  encoder-vs-decoder or module-wise placement, which is the shape of SCMD's asymmetric spec.
- Downstream metrics are BLiMP / SQuAD / MNLI, i.e. understanding tasks, not generation. R4 grades
  pass@1.
- Single run per cell; no seeds reported for the dropout comparison.

## What it settles for SCMD
**It makes the asymmetric spec — `dropout 0.0` encoder, `0.1` decoder — a claim that needs a reason,
and supplies the shape of the only reason available.**

The library's position on dropout after this pass:

| condition | source | verdict |
|---|---|---|
| single pass, plentiful data | **this entry** (BERT MLM + Pythia AR), `xue2023repeat` | dropout **hurts** |
| heavy repetition | `xue2023repeat` (2²⁷ tokens × 2⁸ epochs, T5 enc-dec MLM) | dropout **helps**, +1.2, optimum 0.2–0.3 |
| diffusion, overfitting visible | `karras2024posthocema` §4 | helps at large sizes, **harmful at small** |
| data-constrained, tuned jointly | `kim2026infinitecompute`, `xu2026dataconstrained`, `gao2025whatmakes` (all held) | weight decay is the bigger lever; MLP dropout 0.1 helps the AR arm |

SCMD sits in the repetition row (100 epochs, 31.6M unique tokens), so `0.1` in the decoder is on the
right side of the evidence — but **`xue2023repeat`'s measured optimum is 0.2–0.3, not 0.1**, and
`karras2024posthocema` warns that in a *diffusion* model at small size dropout was actively harmful.
Two sources push in opposite directions on the same knob for the same model, and the spec's value
lies between them, matched to neither.

What this entry adds that the others do not: **the encoder's `0.0` is the better-defended half.** The
masked arm here is a bidirectional encoder and it prefers `p = 0.0`; SCMD's encoder additionally sees
`K = 64` premise slots that are *resampled every epoch*, so the encoder's input is already stochastic
in a way the decoder's target canvas is not — the repetition argument for dropout is weakest exactly
where the spec already sets it to zero.

**Recommendation for P4, cheap:** do not re-derive the decoder's `0.1` from first principles; make it
one axis of the pilot's regularisation sweep (`0.0 / 0.1 / 0.25`) crossed with weight decay, since
`kim2026infinitecompute` (held) reports an optimal `wd` of 0.8–3.2 against SCMD's 0.1 and the two
regularisers substitute for each other. And note for R4: **the AR arm must get the same sweep**. If
the diffusion arm carries dropout that the AR arm does not, `xu2026dataconstrained`'s result — the
verdict *inverts* once the AR arm's regularisation is tuned — is the outcome SCMD is manufacturing.
