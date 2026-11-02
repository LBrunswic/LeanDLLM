# arriola2025encoder — Encoder-Decoder Diffusion Language Models for Efficient Training and Inference

Marianne Arriola, Yair Schiff, Hao Phung, Aaron Gokaslan, Volodymyr Kuleshov (Cornell)
NeurIPS 2025 (per the archived PDF's footer; the KB record still lists the venue as arXiv) · arXiv:2510.22852v1 · `pdf/arriola2025encoder.pdf`

**Tier: T2** — peer-reviewed (NeurIPS 2025 footer on the archived copy), code and weights announced, three task families with AR / MDLM / BD3LM baselines; held at T2 rather than higher because the diffusion baselines are throughput-matched and not parameter-matched, every quality number is a single run, and the variant closest to SCMD (full-sequence MDLM, §3.5) is specified but never evaluated.
**Relevance: 3** — Q4 (separate networks for clean and noisy positions), Q3 (where to put layers at 80M–250M), Q1 (block diffusion as the length mechanism).
**Read:** full text — main body, Appendices A–G.

## Summary
E2D2 splits a discrete-diffusion denoiser into an encoder that represents *clean* tokens (the prompt
and every token already decoded) and a small decoder that denoises the tokens currently being
generated while attending to the encoder's output. At inference the decoder is called for every
denoising step and the encoder only once per generated block, so the encoder's cost is amortised.
For block diffusion the same split removes BD3LM's doubled forward pass: the encoder reads the clean
sequence and the decoder reads the noisy one, each of length L, instead of one network reading 2L.
On summarisation, translation and GSM8K the encoder-decoder models beat the decoder-only diffusion
baselines at higher decoding throughput; on OpenWebText perplexity E2D2 is 1.0 worse than BD3LM and
trains 1.42× faster. Every reported experiment uses block diffusion with blocks of 2–32 tokens and
one sampling step per token.

## Key points
- [V] The encoder's input is clean tokens only — the prompt plus previously decoded output tokens; the decoder's input is the part of the sequence being denoised. (§3.1)
- [V] This differs from a conditional encoder-decoder such as T5 (and SCMD): there the encoder is used once on the input context, in E2D2 it is re-applied to the context and to each newly decoded block. (§5 "Encoder-Decoder Models")
- [V] The decoder has no separate cross-attention module: one fused attention call attends jointly to encoder outputs and the decoder's own states, which the authors concede forces the decoder to divide its attention. (§3.2 "Fused Attention Kernel")
- [V] "Halves training costs" is a FLOP count against decoder-only BD3LM, whose forward pass processes 2L tokens per layer; at equal layer count E2D2 uses 2× fewer FLOPs than BD3LM. (§1, §3.4, Table 1, App. B)
- [V] Against standard MDLM the saving is only in attention and vanishes at S = L: E2D2 attention FLOPs are below MDLM's for S < L and equal at S = L; MLP FLOPs are the same 24·N·L·D² in both. (App. C, Table 1)
- [V] The measured training speed-up is 40%, not 2×: 8.4 × 10⁴ against 5.9 × 10⁴ tokens/s at 170M, L = 1024, batch 32, one H100. (§4.2 "Likelihood")
- [V] All experiments use the block-diffusion parameterisation; E2D2 for full-sequence MDLM (§3.5, App. D) has an algorithm and attention masks but no result. (§4.1)
- [V] In that untested MDLM variant the encoder input has a different number of unmasked tokens per sequence, so batched training pads the encoder input. (App. D)
- [V] Layer splits are encoder-heavy. CNN/DailyMail: width 256, 20 encoder + 8 decoder layers, 80M, against 28-layer AR and MDLM at 80M and a 12-layer BD3LM at 60M, block size 8. (App. E.2)
- [V] WMT14 de-en: width 512, 28 encoder + 4 decoder layers, 250M, against 32-layer AR and MDLM at 250M and BD3LM at 12 / 16 layers (140M / 160M), block size 4. (App. E.3)
- [V] OpenWebText: 170M, 12 layers split 10 encoder + 2 decoder, 524B training tokens, block size 4. (Table 6, App. E.5)
- [V] Encoder and decoder weights are untied in the from-scratch models; the GSM8K model fine-tunes Qwen3 1.7B with 28 encoder and 14 weight-tied decoder layers. (§4.1, App. E.4)
- [V] CNN/DailyMail: ROUGE-1 of 31.7 (AR), 30.6 (MDLM), 35.8 (BD3LM), 36.0 (E2D2) at 89.1, 49.3, 135.1, 155.8 tokens/s. (Table 3)
- [V] WMT14 de-en BLEU: 25.2 (AR), 18.4 (MDLM), 23.3 (BD3LM-12), 24.0 (BD3LM-16), 24.8 (E2D2) at 77.6, 60.4, 129.6, 102.4, 162.0 tokens/s — the AR baseline keeps the best BLEU. (Table 4)
- [V] GSM8K zero-shot pass@1: 66.6 (AR), 14.0 (MDLM), 33.2 (BD3LM), 47.9 (E2D2) — the AR model leads by 18.7 points [d: 66.6 − 47.9]. (Table 5)
- [V] OpenWebText validation perplexity: 24.10 (SEDD), 22.98 (MDLM), 20.73 (BD3LM), 21.73 (E2D2); AR is 17.54. (Table 6)
- [V] E2D2 is also behind BD3LM on all seven zero-shot sets (BD3LM / E2D2): PTB 96.81 / 101.50, Wikitext 31.31 / 32.32, LM1B 60.88 / 64.01, Lambada 50.03 / 54.62, AG News 61.67 / 63.75, Pubmed 42.52 / 43.68, Arxiv 39.20 / 41.52. (Table 6)
- [V] All main tables sample with T = L steps, that is one token per step; throughput gains come from the light decoder and KV caching, not from parallel decoding. (captions of Tables 3–5)
- [V] Sampling several tokens per step costs quality: on WMT with block size 4, E2D2 BLEU is 24.8 at 4 steps per block, 23.2 at 2 and 19.3 at 1; at 1 step per block its throughput advantage over the 16-layer BD3LM is gone (116.6 vs 118.7). (Table 8, §4.3)
- [V] Smaller blocks are better and slower: GSM8K pass@1 is 50.1 at S = 2 and 20.9 at S = 32. (Table 7)
- [V] For from-scratch training the decoder must read the encoder's last hidden state: validation PPL 14.94 against 293.50 for the shared-KV-cache variant on CNN/DailyMail after 20k steps. (Table 9)
- [V] The authors report that the AR baseline overfits CNN/DailyMail and the diffusion models do not, and E2D2 beats the equal-depth AR model there. (§4.2)
- [P] The decoder-depth sweep (Fig. 3: decoder 6–26 layers over a 28-layer encoder, GSM8K) is reported only as a plot; no table gives quality per split, and no experiment varies the encoder/decoder split at fixed total depth. (§4.2, Fig. 3)

## Verified quotes
> "We derive an efficient training algorithm for encoder-decoder block diffusion that uses the encoder to process the clean sequence and the decoder to process the noised sequence, which halves training costs compared to a decoder-only model of equal size."

> "The input to the encoder is a sequence of clean tokens comprised of both prompt tokens and previously decoded tokens"

> "Moreover, in these AR T5-style models, the encoder is only used once to provide an embedding of the input context. In E2D2, the encoder is applied to the context and each newly decoded block."

> "While this forces the decoder to distribute its attention between the encoder representation"

> "same number of layers, E2D2 uses 2× fewer FLOPs compared to BD3LM."

> "So, as long as S < L, E2D2 FLOPs are fewer than that of MDLM under equal model size. When S = L, we exactly recover MDLM FLOPs."

The text layer flattens the exponents in the next quote: `104` is 10⁴.

> "perplexities to BD3LM, we find that E2D2 is 40% faster to train, as measured in training throughput (tokens / sec on 1 H100 80GB, with batch size 32 and context length L = 1024, measured after 100k steps) with a throughput of 8.4 × 104 for E2D2 and 5.9 × 104 for BD3LM."

> "throughout the experiments, we use the block diffusion parameterization in conjunction with E2D2."

> "of unmasked tokens can differ between sequences, we may pad the encoder input sequences"

> "All models had hidden size of 256 and intermediate hidden size of 768. The AR and MDLM baselines consisted of 28 transformer layers, corresponding to 80M parameters. BD3LM had 12 layers and used a block size of S = 8, corresponding to 60M parameters. E2D2 also used S = 8 and consisted of 20 encoder and 8 decoder layers, corresponding to 80M parameters."

> "All models had hidden size of 512 and intermediate hidden size of 1536. The AR and MDLM baselines consisted of 32 transformer layers, corresponding to 250M parameters."

> "This corresponds to 140M and 160M parameters, respectively. E2D2 also used S = 4 and consisted of 28 encoder and 4 decoder layers, corresponding to 250M parameters."

> "All models are trained on 524B tokens. All models use 170M total parameters and N = 12 total layers; for E2D2, we use NEnc = 10, NDec = 2."

> "maintain untied weights for the encoder and decoder."

> "of the E2D2 model and the encoder and decoder layers were weight-tied. Thus, E2D2 uses 1.7B trainable parameters."

> "89.1±0.6 49.3±14.6 135.1±3.3 155.8±2.6"

> "31.7 30.6 35.8 36.0"

> "77.6±0.4 60.4±0.8 129.6±0.7 102.4±0.5 162.0±1.4"

> "25.2 18.4 23.3 24.0 24.8"

> "66.6 14.0 33.2 47.9"

> "24.10 22.98 20.73 21.73"

Table 6 is printed column by column in the text layer; each block below is one zero-shot column in
the row order SEDD, MDLM, BD3LM, E2D2 (PTB, Wikitext, LM1B, Lambada, AG News, Pubmed, Arxiv).

> "96.33 90.96 96.81 101.50"

> "35.98 33.22 31.31 32.32"

> "68.14 64.94 60.88 64.01"

> "48.93 48.29 50.03 54.62"

> "67.82 62.78 61.67 63.75"

> "45.39 43.13 42.52 43.68"

> "40.03 37.89 39.20 41.52"

> "17.54"

> "use T = L sampling steps, so the throughput can be higher for diffusion when T < L."

> "19.3 23.2 24.8"

> "116.6±3.2 103.7±1.7 79.0±1.5"

> "118.7±2.0 77.0±1.2 47.1±1.0"

> "For T = 1, E2D2 achieves comparable throughput to the 16-layer BD3LM because every sampling step invokes both the encoder and decoder"

> "20.9 33.0 37.4 47.9 50.1"

> "14.94† 293.50"

> "we report perplexities from training models for 20k steps."

> "models with NEnc /NDec = 28/14 and varying"

> "24(NEnc + NDec )LD2"

> "On the summarization task, E2D2 even outperforms an AR baseline that has the same number of layers, while increasing throughput by ∼75%. We find that AR overfits on this dataset, unlike diffusion, which is robust against overfitting by training over masking rates"

> "further innovation is required to increase training efficiency and sample quality."

> "39th Conference on Neural Information Processing Systems (NeurIPS 2025)."

## Methods and evidence
- Data / setting: CNN/DailyMail summarisation (inputs and targets truncated to 512 each, L ≤ 1024);
  WMT14 de-en (128 + 128, L ≤ 256); GSM8K (384 + 384); OpenWebText wrapped to L = 1024. Qwen3
  tokenizer for the task models, GPT-2 tokenizer for OWT. From-scratch task models train for at most
  500k steps at batch 128 with early stopping on validation loss; OWT for 1M steps at batch 512.
  Objective: block-diffusion NELBO with MDLM masking inside each block (App. A).
- Baselines: decoder-only AR, MDLM and BD3LM trained by the authors; SEDD / MDLM / BD3LM / AR
  perplexities on OWT are taken from the BD3LM paper (Table 6, †).
- Evaluation (metrics, seeds, variance, held-out?): ROUGE, BLEU, GSM8K pass@1 and validation /
  zero-shot perplexity on held-out sets. Throughput is mean ± s.d. over 100 samples at batch size 1
  on one H100 (A100 for ablations), 256 generated tokens, no early stop. No seed variance on any
  quality metric. Diffusion models (not AR) get a length penalty and a repetition penalty on
  CNN/DailyMail; BD3LM needs the prompt aligned to the block length (App. E.2–E.4).
- Artifacts (code / data / weights): code at github.com/kuleshov-group/e2d2 and weights announced
  on the project page; not checked here.

## Limitations and caveats
- The authors concede that more work is needed on both training efficiency and sample quality.
- Baselines are matched on throughput, not on parameters: E2D2 has 80M against BD3LM's 60M on
  CNN/DailyMail and 250M against 140M/160M on WMT. "Better at higher throughput" is supported;
  "better at equal size" is not tested.
- The abstract makes no numeric claim and its qualitative claims match Tables 3–5. The
  introduction's "halves training costs" is a FLOP identity against BD3LM; the one wall-clock
  measurement is 1.42× [d: 8.4/5.9]. `factor.claims_exceed_evidence` is left false because the
  abstract itself says only "faster training".
- E2D2 does not reach BD3LM's perplexity (21.73 vs 20.73) and is worse than MDLM on five of the
  seven zero-shot sets [P, Table 6], so the quality claim holds for task metrics, not likelihood.
- No experiment isolates the architecture from the objective for full-sequence diffusion: the MDLM
  baselines are decoder-only and no E2D2-MDLM model is trained.
- One sampling step per token in every headline table means the comparison says nothing about
  parallel decoding.

## Contradictions and tensions
- [[deschenaux2025partition]] — PGM's split ablation finds *balanced* encoder/decoder depth best
  for perplexity (6/6 beats 10/2 on LM1B at 200k steps), while E2D2 ships 10/2, 20/8 and 28/4. Not
  a direct contradiction: PGM's decoder has no self-attention and E2D2 chooses its split for
  throughput, but neither paper tests the other's regime.
- [[sahoo2025esoteric]] — reports that block diffusion degrades sharply at few sampling steps and
  that the released BD3-LM code defaults to 5,000 steps per block with up to 10 resampling tries.
  E2D2 evaluates at one step per token, where this failure is not exercised; its own Table 8 shows
  the same degradation (BLEU 24.8 → 19.3 from 4 steps per block to 1).
- [[feng2025theoretical]] — consistent: Table 8's BLEU loss when four tokens are sampled per step
  is the behaviour that paper's sequence-error bound predicts.
- [[references:arriola2025blockdiffusion]] — same group. E2D2 repairs BD3LM's 2× training cost but
  inherits its left-to-right dependence across blocks and lands 1.0 perplexity behind it.
- [[references:prabhudesai2025diffusion]] — cited (as [52]) for the observation that the AR baseline
  overfits CNN/DailyMail while diffusion does not; an independent instance of that paper's claim at
  80M, reported without a learning curve.

## Open questions
- Does the full-sequence variant (encoder on unmasked tokens, decoder on the whole noisy canvas)
  match a decoder-only MDLM of equal size? The paper gives the algorithm and no number.
- How much of the task-metric gain over BD3LM is the extra parameters (80M vs 60M, 250M vs 160M)?
- What is the quality-optimal encoder/decoder split at fixed depth? Only throughput-matched points
  are shown.
- For SCMD: E2D2's split is not SCMD's split. SCMD's encoder reads the *condition* (target and K
  premise slots) once per example and its 6-layer decoder reads the whole noisy proof canvas at every
  step; E2D2's encoder reads the prompt *and the output tokens already decoded*, and a 2–8-layer
  decoder reads only the block being denoised. Three consequences. (i) The training saving does not
  transfer: it is measured against BD3LM's doubled pass, and against MDLM — SCMD's objective — the
  MLP FLOPs are identical and the attention FLOPs equal at S = L; SCMD's cost centre is the premise
  encoder (64% of compute, 67% of it padding), which E2D2 does not touch. (ii) The inference saving
  barely transfers: SCMD already amortises its encoder over all denoising steps, and with a median
  proof of 18 tokens the decoder canvas is small next to the premise memory. (iii) What does carry
  over is the depth evidence: a denoiser 2 of 12 layers deep (170M) or 4 of 32 (250M, width 512)
  suffices when it attends to a strong encoder state, at a cost of 1.0 perplexity against BD3LM.
  That argues for testing a lighter SCMD decoder than 4 + 6, but it is an **extrapolation**: the
  parameters are comparable (80M–250M against 47M) while the sequence lengths (256–1,024 against 18),
  the data (natural language) and the objective (block diffusion, S = 4–8) are not, and the split was
  never ablated for quality. Properties touched: the **matched autoregressive arm** (E2D2's AR
  baseline has equal depth but no encoder/decoder split, so an E2D2-style SCMD would need its AR arm
  redefined); **slot permutation invariance** is safe only if decoded proof tokens are encoded apart
  from the premise slots; the **pointer head** is untested (E2D2 has a plain vocabulary softmax);
  **bitwise resume** is unaffected in training.

## Leads for next round
- term: "ENAT" — encoder-decoder masked image generation that decouples compute for clean and masked tokens over a fixed-length canvas; the closest published analogue of the untested full-sequence variant.
- term: "set block decoding"; "T5Gemma" (encoder-decoder adaptation of decoder-only models).
- cited: [44] Ni et al., "ENAT: Rethinking spatial-temporal interactions in token-based image synthesis", NeurIPS 2024.
- cited: [19] Gat et al., "Set block decoding is a language model inference accelerator", arXiv:2509.04185.
- cited: [79] Zhang et al., "Encoder-decoder Gemma: Improving the quality-efficiency trade-off via adaptation", arXiv:2504.06225.
- cited: [43] Ni et al., "Diffusion language models are super data learners" (2025) — the overfitting claim's other source.
- cited: [30] Jiang et al., "d2 cache", arXiv:2509.23094 — approximate caching for full-sequence diffusion.
- author: Kuleshov group (Cornell) — Arriola, Schiff, Sahoo; the BD3LM / MDLM / E2D2 lineage.
