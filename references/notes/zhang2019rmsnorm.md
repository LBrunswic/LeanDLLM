# zhang2019rmsnorm — Root Mean Square Layer Normalization

Biao Zhang, Rico Sennrich
NeurIPS 2019 · arXiv:1910.07467 · fetched 2026-08-03 · `pdf/1910.07467.pdf`

## Substantiates
- **whitepaper §5.2 — "LayerNorm, pre-norm".** The origin of RMSNorm, and the *only* source in the
  library that measures the LayerNorm→RMSNorm swap on an **encoder-decoder Transformer at
  d_model = 512 with 8 attention heads** — SCMD's `pilot-40M` width and head count exactly. Every
  later RMSNorm adoption (T5, LLaMA, OLMo 2, ModernBERT's ablation) cites this paper for a result
  it measured at 65M, not at 7B.
- **§5.4 throughput.** The swap's payoff is wall-clock, not quality, and this paper is where the
  size of that payoff is measured per architecture rather than asserted.

## Verified quotes

> "we hypothesize that re-centering invariance in LayerNorm is dispensable and propose root mean
> square layer normalization" — Abstract

> "Extensive experiments on several tasks using diverse network architectures show that RMSNorm
> achieves comparable performance against LayerNorm but reduces the running time by 7%∼64% on
> different models." — Abstract

> "we observe the importance of normalization for Transformer, without which training fails.
> RMSNorm achieves BLEU scores comparable to LayerNorm, and yields a speedup of 7%∼9%." — §6.1

> "We set the model size and FFN hidden size to be 512 and 2048, respectively, and use 8 attention
> heads." — App. A.1

> "We apply Xavier initialization to all weight parameters." — App. A.1

### Table 4 — Transformer base, WMT14 En→De, 300K steps, one V100

| Model | Test14 | Test17 | Time / 1k steps |
|---|---|---|---|
| Baseline (no norm) | — | — | 210±0.23s |
| LayerNorm | 26.6 | 27.7 | 248±1.31s |
| **RMSNorm** | **26.8** | **27.7** | **231±0.04s (6.9%)** |
| pRMSNorm | 26.5 | 27.8 | 225±1.63s (9.3%) |

**This is the row for SCMD.** At d=512 / 8 heads / 6+6 layers, the swap is **+0.2 BLEU on Test14,
0.0 on Test17, and 6.9% off the step time.** The "—" in the Baseline row is not a missing
measurement: the caption says *"'-' indicates that we fail to train this model and BLEU score is
0"* — normalisation is load-bearing at this scale, the *choice* of normaliser is not.

**The 7%∼64% headline is an RNN number, not a Transformer number.** The 64% end is Tensorflow
RNNSearch, where LayerNorm alone was 67% slower than no normalisation at all (Table 2: 665s vs
399s). On the Transformer the honest figure is the **6.9%** above. Quoting the abstract's range in
a Transformer context — as several downstream papers do — overstates the saving by ~9×.

## Caveats
- **Encoder-decoder, causal decoder, autoregressive NMT on 4.5M sentence pairs, single-pass.**
  SCMD's decoder is bidirectional and its objective is masked diffusion over 100 epochs of a
  31.6M-token corpus. Nothing here speaks to that; what transfers is the *width* and the claim that
  the mean-subtraction term is not what makes LayerNorm work.
- **BLEU differences of 0.2 are inside NMT noise** and the paper reports no seed variance for the
  Transformer arm. Read Table 4 as "indistinguishable", which is exactly how the abstract words it.
- **The 6.9% is measured against a Tensorflow LayerNorm in 2019.** Under `torch.compile` and a
  fused `nn.LayerNorm` the gap is smaller; `warner2024modernbert` chose LayerNorm *for* that reason
  (no native `RMSNorm` at the time, eager-mode fallback), which inverts the efficiency argument.

## What it settles for SCMD
**Question (a) — LayerNorm vs RMSNorm at ≤150M from scratch — is answered "a wash on quality,
single-digit percent on speed", and it is answered four independent times**: here at 65M
encoder-decoder (+0.2/0.0 BLEU, 6.9%), by `geiping2023cramming` at BERT-base on one GPU
(*"provides no gains"*), by `warner2024modernbert` at 149M bidirectional (*"very similar
results"*), and by the OLMo 2 team at 7B against non-parametric LayerNorm (*"no difference"*).
**SCMD's LayerNorm spec line is not a risk and does not need re-deciding at P4.** The one thing
worth taking from this paper is the *reason* — re-centering is dispensable — because that is also
why removing the LayerNorm bias (T5's "simplified layer normalization", `raffel2020t5`) is free.
