# ling2026mdlmpe — MDLMPE: Distribution Aware Positional Encoding for Masked Diffusion Language Models

Tong Ling, Hang Lei, Feng Xiao, Changhui Sun, Jiahang Xie, Hao Liu, Lu Liu, Yanlong Du
arXiv preprint 2026 · arXiv:2608.03769v1 (4 Aug 2026) · `pdf/ling2026mdlmpe.pdf`

**Tier: T4** — unreviewed, no code, every comparison is a single run with no variance, gains are small and mixed (10 of 32 post-training cells regress, one 100M cell regresses by 25.6 perplexity points and is not mentioned), and the cost of the method is derived but never measured.
**Relevance: 1** — Q5 (structure-aware position encodings), and only through its additive-embedding half. Screening had it at 3; lowered after reading.
**Read:** full text (abstract, §1–§5, Appendix A–F, all tables; Appendix E's qualitative examples skimmed).

## Summary
A masked-diffusion denoiser sees a sequence in which some positions hold tokens and others hold
`[MASK]`, and that pattern changes every step. Standard position encodings describe where a
position is, never what is currently revealed around it. MDLMPE computes, for each position, a
Gaussian-weighted summary of which neighbours are revealed, projects it onto the RoPE frequency
grid, and uses it twice: added to the token embedding through a small gate, and turned by a small
MLP into a bounded phase offset on half of the rotary pairs. On LLaDA-8B and DREAM-7B instruction
post-training it changes benchmark accuracy by between −1.1 and +2.8 points. In 100M-parameter
pretraining on OpenWebText it improves in-distribution perplexity by 3.5% on one backbone and 0.15%
on the other. The component ablation shows the additive-embedding path carries most of the gain.

## Key points
- [V] The signal is content-free: `b_t = 1` if position `t` is not `[MASK]` and is attention-valid, else 0; it is recomputed from the actual denoiser input at every step, in training and in sampling. (§3.1, §3.3, Appendix B.1)
- [V] Locality: a truncated, row-normalised Gaussian with window `W/L = 3/16` and `σ = max(ρW, 1)`, `ρ = 1/4`; at `L = 1024` that is `W = 192`, `σ = 48`. (§3.1)
- [V] Two injection paths. Embedding: `e ← e + γ·z`, gate `γ ≤ 0.10` initialised at 0.01. Rotary: a phase residual bounded by `τmax = 0.25` on about half of the rotary pairs, zero-initialised so training starts at plain RoPE. (§3.1, §3.2, §3.3)
- [V] 100M pretraining, LLaDA backbone, perplexity RoPE → MDLMPE: OWT (training distribution) 27.08 → 26.13; 1BW 239.34 → 229.80; Text8 214.31 → 203.65; WikiText-2 71.07 → 68.10. (§4.2, Table 2)
- [V] Same table, same backbone, the two cells the text does not mention: PTB 144.55 → 170.18 and WikiText-103 103.12 → 104.84, both worse. ALiBi is best on PTB at 135.60. (Table 2; column assignment is this reader's, fixed by the three values the text names)
- [V] 100M pretraining, DREAM backbone: OWT 52.37 → 52.29; PTB 97.05 → 81.24; WikiText-2 63.74 → 58.82; Text8 116.94 → 107.10, where ALiBi is better than both at 103.46. (§4.2, Table 2)
- [V] 100M configuration: hidden 768, 12 layers, 12 heads, 126,464-token vocabulary, tied embeddings, maximum length 1,024; 200K steps, effective batch 16, learning rate 1e-4, AdamW, 2K warm-up. (Appendix B.3)
- [P] At that configuration the tied embedding alone is 126,464 × 768 = 97.1M parameters, so "100M" cannot be the total with a standard feed-forward width; the paper does not say what is counted. 200K × 16 × 1,024 = 3.3B token positions, so the run is below one pass over OpenWebText. This reader's arithmetic. (Appendix B.3)
- [V] Post-training at 7B/8B (Tulu-3 and SmolTalk, 8 benchmarks, 4 model–dataset pairs): the text cites HellaSwag 68.6 → 71.4 and GSM8K 67.4 → 70.1 on LLaDA–Tulu, HumanEval 50.4 → 52.8 on DREAM–Tulu. (§4.3, Table 1)
- [P] Counting all of Table 1: 22 of 32 cells improve and 10 regress (for example MATH 30.2 → 29.3 and HellaSwag 70.4 → 69.3 on LLaDA; GSM8K 71.2 → 70.8 and MMLU 64.3 → 63.6 on DREAM). Range −1.1 to +2.8 points. This reader's count. (Table 1)
- [V] Component ablation (LLaDA-7B, 50K Tulu train, 2K eval), train loss / eval perplexity: RoPE 3.159 / 17.24; binary availability alone 3.193 / 17.67, worse than RoPE; plus Gaussian 3.154 / 16.88; plus basis 3.163 / 17.05; full method 3.131 / 16.13. The progression is not monotone and the authors say so. (§4.5, Table 4)
- [V] 2 × 2 ablation of embedding projection and sinusoidal basis, eval perplexity: neither 17.18, basis only 17.05, embedding only 16.42, both 16.13. The embedding path accounts for most of the gain; without it the rotary branch is within 0.2 of RoPE's 17.24. (Appendix C.3, Table 7)
- [V] Cost is analytic only: local aggregation `O(LWF)`, embedding projection `O(LFd)`, pair-phase evaluation `O(L²FH)`; fused attention kernels need an MDLMPE-aware extension. The efficiency appendix states that it avoids empirical measurement. (§3.3, Appendix D)
- [V] Block-diffusion post-training, block sizes 16/32/64: for example DREAM-7B at block 32, HellaSwag 65.1 → 67.7. (§4.4, Table 3)
- [P] Counting all of Table 3: 14 of 18 cells improve, 3 regress, 1 ties. This reader's count. (Table 3)
- [V] Absolute position embeddings are named as a 100M diagnostic baseline; [P] Table 2 has RoPE, ALiBi and MDLMPE columns only, so that result is not reported. (Appendix B.5, Table 2)
- [P] No seeds or variance anywhere; each comparison is one matched run ("matched data order, seed, and checkpoint rules"). Ablations are labelled LLaDA-7B while the main table is LLaDA-8B; the paper does not explain the difference. (§4.1, §4.5, Appendix B.1)

## Verified quotes
> "bt = I[xt ̸= xmask ]at" — §3.1, Eq. 1

> "The same operation is repeated after each inference update." — §3.3

> "We use W/L = 3/16 and ρ = 1/4 (e.g., W = 192, σ = 48 at L = 1024)." — §3.1

> "with γ ≤ 0.10 initialized to 0.01" — §3.1

> "where τmax = 0.25, the hidden width is H = max(16, F/2), and (W2 , b2 ) are initialized to zero" — § Appendix A.4

> "For LLaDA-100M, MDLMPE obtains 229.80 on 1BW compared with 239.34 for RoPE, 203.65 on Text8 compared with 214.31, and 26.13 on OWT compared with 27.08." — §4.2

> "239.34 144.55 214.31 103.12 71.07 27.08" — §4.2, Table 2 (LLaDA-100M, RoPE)

> "229.80 170.18 203.65 104.84 68.10 26.13" — §4.2, Table 2 (LLaDA-100M, MDLMPE)

> "273.42 135.60 243.30 107.09 87.18 26.41" — §4.2, Table 2 (LLaDA-100M, ALiBi)

> "196.50 97.05 116.94 64.49 63.74 52.37" — §4.2, Table 2 (DREAM-100M, RoPE)

> "194.54 81.24 107.10 61.64 58.82 52.29" — §4.2, Table 2 (DREAM-100M, MDLMPE)

> "198.73 101.53 103.46 62.79 61.28 52.64" — §4.2, Table 2 (DREAM-100M, ALiBi)

> "The 100M models use hidden size 768, 12 layers, 12 attention heads, four key-value heads, a 126,464-token vocabulary, RMSNorm, SiLU, tied embeddings, and maximum length 1,024." — § Appendix B.3

> "OWT pretraining runs for 200K steps with learning rate 1 × 10−4 , effective batch size 16, AdamW" — § Appendix B.3

> "On LLaDA–Tulu, HellaSwag increases from 68.6 to 71.4 and GSM8K from 67.4 to 70.1." — §4.3

> "MATH increases from 35.5 to 36.4 and HumanEval from 50.4 to 52.8" — §4.3

> "67.4 30.2 ... 70.1 29.3" — §4.3, Table 1 (LLaDA-8B Tulu, GSM8K and MATH, RoPE then MDLMPE)

> "61.1 39.2 70.4 58.3 ... 60.7 41.4 69.3 59.9" — §4.3, Table 1 (LLaDA-8B SmolTalk, RoPE then MDLMPE)

> "71.2 35.5 ... 70.8 36.4" — §4.3, Table 1 (DREAM-7B Tulu, GSM8K and MATH)

> "64.3 42.2 71.4 62.1 ... 63.6 43.6 73.1 64.0" — §4.3, Table 1 (DREAM-7B SmolTalk)

> "3.159 3.193 3.154 3.163 3.131 ... 17.24 17.67 16.88 17.05 16.13" — §4.5, Table 4

> "the intermediate rows characterize component interactions rather than implying that every added component improves the metric in isolation" — §4.5

> "3.160 3.134 3.163 3.131 ... 17.18 16.42 17.05 16.13" — § Appendix C.3, Table 7

> "Local aggregation costs O(LW F ), the enabled embedding projection costs O(LF d), and pair-phase evaluation adds O(L2 F H)" — §3.3

> "fused kernels require an MDLMPE-aware extension" — §3.3

> "avoids reliance on empirical systems measurements" — § Appendix D

> "For DREAM-7B at block size 32, HellaSwag increases from 65.1 to 67.7 and ARC-Challenge from 62.8 to 63.3." — §4.4

> "Under matched data order, seed, and checkpoint rules" — §4.5

> "All ablations use LLaDA-7B on Tulu SFT with 50,000 training examples and 2,000 test examples." — § Appendix B.1

> "MDLMPE generally outperforms conventional positional encoding methods" — § Abstract

> "ALiBi (Press, Smith, and Lewis 2022) and absolute embeddings are diagnostics at 100M" — § Appendix B.5

## Methods and evidence
- Data / setting: (a) instruction post-training of RoPE-pretrained LLaDA-8B and DREAM-7B on Tulu-3 and SmolTalk, five epochs, learning rate 2e-5, MDLMPE heads switched on progressively between 10% and 90% of updates; (b) from-scratch pretraining of "100M" LLaDA- and DREAM-style models on OpenWebText, 200K steps at length 1,024, MDLMPE on from step 1; (c) block-diffusion post-training at block sizes 16/32/64; (d) ablations on LLaDA-7B with 50K Tulu examples. Objective is each backbone's native masked-diffusion loss. All training on 8 × A100 80GB.
- Baselines: RoPE throughout; ALiBi at 100M. Absolute embeddings are announced as a diagnostic but no absolute-embedding row appears in Table 2.
- Evaluation (metrics, seeds, variance, held-out?): eight downstream benchmarks (accuracy), six perplexity corpora, of which five are zero-shot. One run per cell. No seeds, no confidence intervals, no significance test. No throughput or memory measurement.
- Artifacts (code / data / weights): none.

## Limitations and caveats
- The authors concede the method "generally" outperforms, that intermediate ablation rows do not each improve, and that scaling and broader architectures are future work.
- They do not concede the regressions. §4.2 names only winning cells of Table 2; PTB on LLaDA-100M gets 25.6 perplexity points worse and is not discussed. §4.3 says the gains "demonstrate" effective integration while 10 of 32 cells go the other way. `claims_exceed_evidence = true`: the abstract's "generally" is defensible, the body's reading of its own tables is not.
- Differences of 0.1–2.8 accuracy points between two single fine-tuning runs of a 7B model are within what run-to-run variation alone could produce; the paper gives no way to tell.
- "To the best of our knowledge … the first" is asserted, not searched.
- The announced absolute-embedding baseline is missing from the results, which matters to any reader whose model uses an absolute table.
- The pair-phase branch costs `O(L²FH)` per forward pass and breaks fused attention kernels, and the 2 × 2 ablation shows it is the branch that buys least.
- LLaDA-7B in the ablations against LLaDA-8B in the main table is unexplained.

## Contradictions and tensions
- [[references:sahoo2024mdlm]] and [[references:zheng2024timeagnostic]] — the curated notes record that the masked-diffusion denoiser needs no time input, because the number of masked positions already tells it the noise level. MDLMPE takes the same premise one step further (the *arrangement* of masks is information too) and then adds it as an explicit input. The tension is whether a network that can already see every `[MASK]` needs to be told where they are; Table 4's first ablation row (binary availability alone is worse than RoPE) says the raw signal is not what helps.
- [[wang2026trainability]] — agrees on the premise that uniform random masking presents the denoiser with many incompatible contexts, and disagrees on the remedy: that paper changes the factorisation (autoregression inside blocks), this one leaves the factorisation alone and describes the context to the network. Neither compares against the other.
- [[references:arriola2025blockdiffusion]] — MDLMPE is reported as compatible with block diffusion and needs no block identifier; evidence is Table 3's 14-of-18, single runs.
- [[shrivastava2021span]] — no direct conflict; that paper's index tokens rely on position embeddings of the *input*, this one modifies position encoding of the *output canvas*.

## Open questions
- Is the gain from the availability feature or from the extra gated additive parameters? Appendix A.2 promises a matched-parameter test in Appendix C; Table 7 varies the basis and the projection but has no row with an equal-sized projection of a constant or random feature.
- Does anything survive at short length? The window is tuned as a fraction of `L = 1,024`.
- Does the signal help when most of the evidence is outside the canvas, in a cross-attended memory?
- **For SCMD:** an **extrapolation**, and a weak one. The 100M arm is nominally near SCMD's 47M–100M budget, but it is decoder-only, natural language, length 1,024, under one pass over the data, one seed, and its in-distribution gain is 3.5% and 0.15% perplexity on the two backbones. Three concrete points. (1) SCMD has no RoPE to modulate: its decoder uses a learned absolute table (`scmd/model/scmd.py:536`, `pos_dec = nn.Embedding(cfg.ly, cfg.d)`), so only the additive-embedding half is portable, and by Table 7 that half is the one carrying the measured gain. (2) The window does not transfer. At SCMD's median proof of 18 tokens, `W = 3L/16` is about 3 positions and `σ = max(W/4, 1)` is 1, so the feature reduces to "are my immediate neighbours revealed"; on a canvas that is 88% padding the validity mask `a_t` does most of the work [d, this reader's arithmetic]. (3) Half of SCMD's proof tokens are references whose evidence lies in the premise memory, which an availability map of the canvas says nothing about. Properties touched: **permutation invariance over slots** and the **pointer head** are untouched (the feature lives on proof positions only); the **matched autoregressive arm** has no mask state, so this would be a diffusion-only component and would have to be declared outside the matched fields; **bitwise resume** is safe for the embedding path (a deterministic function of the input) while the rotary path would replace the compiled attention kernel SCMD has adopted. Nothing here justifies GPU-days; if tried at all, it is a one-line additive feature with a gold-control from step 1.

## Leads for next round
- term: availability-aware / state-dependent positional encoding; token-availability pattern; revealed-token density
- cited: Liu et al. 2025, "LongLLaDA" and He et al. 2025, "UltraLLaDA" (arXiv:2510.10481) — RoPE adaptation for long-context diffusion models; not SCMD's regime
- cited: Chen, Liang, Liu 2026, "DFlash: Block Diffusion for Flash Speculative Decoding" (arXiv:2602.06036) — block diffusion used as a drafter; bears on Q1/Q4
- cited: Bie et al. 2025, "LLaDA2.0" (arXiv:2512.15745) — scale context only
- term (missing experiment): absolute versus relative position encodings in small masked-diffusion models trained from scratch — announced here, not reported
- author: none with a track record in this area that the paper identifies
