# shleifer2021normformer — NormFormer: Improved Transformer Pretraining with Extra Normalization

Sam Shleifer, Jason Weston, Myle Ott
arXiv:2110.09456 · fetched 2026-08-03 · `pdf/2110.09456.pdf`

## Substantiates
- **whitepaper §5.2 — pre-norm's own failure mode, measured at 125M.** `xiong2020onlayernorm`
  establishes that pre-norm fixes post-norm's output-layer gradient explosion; this paper measures
  what pre-norm gets *wrong* — the mismatch runs the other way, with early-layer gradients much
  larger than late-layer ones — and prices three cheap normalisation additions that fix it. Its
  smallest arm is **124.5M parameters**, and it includes a **masked-LM (RoBERTa-base) arm**.
- **R8 — training instability**, with a divergence/no-divergence pair at matched learning rate.
- **§8.1 peak LR** (agent D's line): its 125M rows contain a clean measurement of what raising the
  peak LR 5× buys *without* an architecture change, which is close to SCMD's `6e-4` at 47M.

## Verified quotes

> "During pretraining, the Pre-LayerNorm transformer suffers from a gradient magnitude mismatch:
> gradients at early layers are much larger than at later layers. These issues can be alleviated by
> our proposed NormFormer architecture, which adds three normalization operations to each layer: a
> Layer Norm after self attention, head-wise scaling of self-attention outputs, and a Layer Norm
> after the first fully connected layer." — Abstract

> "The extra operations incur negligible compute cost (+0.4% parameter increase), but improve
> pretraining perplexity and downstream task performance for both causal and masked language models
> ranging from 125 Million to 2.7 Billion parameters." — Abstract

> "For masked language modeling, NormFormer improves fine-tuned GLUE performance by 1.9% on
> average." — Abstract

> "NormFormer matches Pre-LN models while needing only 60% and 57% as much compute for CLM and MLM
> models, respectively. This is particularly impressive since NormFormer models take 2-6% longer
> for each training step and thus see less data than Pre-LN models in this comparison." — §3

> "Although NormFormer introduces fewer than 0.07% additional parameters, it slows individual
> training updates and increases memory usage between 2% (2.7B model) to 6% (125M model) due to the
> FFN LNs. Accordingly, we compare NormFormer to baseline models trained for an equal amount of GPU
> time, i.e., controlling for compute rather than the number of training updates." — §2

> "We adopt the RoBERTa-base, Pre-LN architecture and hyperparameters used in Liu et al. (2019)."
> — §2, *Masked Language Models*

### Table 1, the 125M block — validation perplexity, compute-matched

| model | params (M) | LR | steps | PPL |
|---|---|---|---|---|
| GPT3-125M (replicated) | 124.4 | 6e-4 | 572K | 21.11 |
| GPT3-125M (**High LR**) | 124.4 | **3e-3** | 572K | **21.09** |
| **NormFormer-125M** | 124.5 | 3e-3 | 540K | **20.34** |
| NormFormer-125M (+ λ_resid) | 124.5 | 3e-3 | 539K | **20.11** |

**Read the second row carefully, because it is the one that matters to SCMD and it is easy to
misread.** Raising the peak learning rate **5×** — from `6e-4` to `3e-3` — on the *unmodified*
125M pre-LN baseline moved perplexity by **0.02** (21.11 → 21.09). It did not help and it did not
diverge. **SCMD's `6e-4` at 47M is therefore not obviously leaving anything on the table**, and the
~1.0 perplexity NormFormer gains at this size comes from the normalisation, not from the LR the
normalisation permits. (At 2.7B the picture inverts: the baseline at `6e-4` *diverged* at 28K steps
while NormFormer at the same LR did not — the stability benefit is a large-model phenomenon.)

## What to do with it

**The three additions are cheap and one of them is nearly free.** Head-wise scaling of the
self-attention output is `n_heads` parameters per layer; the two extra LayerNorms are `2d` each.
The measured cost is **6% more memory and step time at 125M**, which on a 24 GB card with a
5,248-position encoder memory is not negligible and must be re-measured, not assumed.

**But `geiping2023cramming` tested exactly this and found nothing** — *"We see no additional
benefit from other variants of this modification, such as (Liu et al., 2020b; Shleifer et al.,
2021)"* — at BERT-base on one GPU with a 24-hour cap. Two masked-LM measurements disagree; the one
that agrees with SCMD's *budget* is the null, and the one that agrees with SCMD's *scale and
objective family* is the positive. **This is a P4 candidate to try, not a change to adopt.**

## Caveats
- **The paper contradicts itself on the parameter cost**: the abstract says *"+0.4% parameter
  increase"*, §2 says *"fewer than 0.07% additional parameters"*. Neither number can be carried as
  settled; the ~6% memory/step-time figure at 125M is the operationally relevant one and is stated
  once.
- **The 1.9% GLUE gain is one MLM run**, RoBERTa-base (~125M), trained for a quarter of RoBERTa's
  budget, with per-task LR sweeps on both arms. No seeds.
- **ResScale is dropped at ≥1.3B** because it *hurt*; the recipe is therefore not uniform across
  scale even within the paper.
- **Causal decoder-only for the perplexity table**, bidirectional only for the GLUE arm. Nothing on
  encoder-decoders, cross-attention, or diffusion objectives.
