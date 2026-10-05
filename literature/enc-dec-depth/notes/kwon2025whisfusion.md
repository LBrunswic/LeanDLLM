# kwon2025whisfusion — Whisfusion: Parallel ASR Decoding with Masked Diffusion

Taeyoun Kwon, Junhyuk Ahn, Taegeun Yun, Heeju Jwa, Yoonchae Choi, Siwon Park, Jongchan Kim, Hyungon Ryu, Hyuk-Jae Lee, Nam-Joon Kim (Seoul National University, Soongsil University, NVIDIA)
arXiv preprint 2025 (v2, 9 Jun 2026) · doi:10.48550/arxiv.2508.07048 · arXiv:2508.07048 · `pdf/kwon2025whisfusion.pdf` (read as `text/kwon2025whisfusion.txt`)

**Tier: T3** — unreviewed preprint, but the methods are concrete, code and weights are released, the evaluation covers 31 splits in 3 language groups, and the step-count, temperature, trajectory and remasking sweeps are reported. It does not isolate the decoder architecture: there is no AR decoder trained on the same 68k hours over the same frozen encoder, no decoder depth or size ablation, and each configuration has one training run.
**Relevance: 2** — Q4 (an encoder-decoder masked-diffusion LM: frozen speech encoder, from-scratch bidirectional masked-diffusion decoder, short output) and Q2 (fixed pre-encoded input, short output, cross-attention in every block). It is the closest architectural analogue in the KB to the target setting, but it **does not test any encoder/decoder split**.
**Read:** full text (§1–7, App. A.1–A.3, B.4–B.5, C, E.1).

## Summary
Whisfusion replaces Whisper's left-to-right decoder with a masked-diffusion decoder trained from scratch. The decoder is a 24-layer, 1280-wide, LLaMA-style bidirectional transformer (828M trainable). Every block cross-attends to frozen Whisper-large-v3 encoder embeddings (635M, frozen). Training runs in two stages: uniform mask ratio U(0,1) for 12 epochs, then high-mask U(0.7,1.0) for 10 epochs. In total it used ~68k hours of 11-language speech and about 2,240 H100-hours. Inference uses N=3 denoising steps with random Bernoulli remasking, decodes K=5 candidates as one batch, and selects by MBR. On English, European and CJK group averages it beats Whisper-large-v3 (7.11→6.55 English WER) at ~4.9× higher RTFx. It sits near Canary-1b-v2 and Qwen3-ASR-1.7B while running 3–7× faster. The AR baselines, however, are different systems trained on different data, so the result shows a Pareto point, not a controlled AR-vs-diffusion decoder comparison.

## Key points
- [V] Task/metric: multilingual ASR. WER on English (5 splits) and European (20 splits), CER on CJK (6 splits). Runtime is RTFx on one H100 at batch size 1, bf16, no compilation (§4.1, §4.3).
- [V] Decoder: from-scratch masked diffusion transformer, 24 layers, hidden 1280, 20 heads, ~830M trainable (828M in Table 5). Hidden size is matched to the Whisper encoder output. The encoder is the frozen Whisper-large-v3 encoder at 635M (§3.1, Table 5). By parameters the split is **decoder-heavy (828M trainable decoder vs 635M frozen encoder)**. The encoder layer count is not stated in the text.
- [V] Each decoder block has bidirectional (non-causal) self-attention over the partially masked transcript, cross-attention to the audio embeddings, and a feed-forward layer. Cross-attention is in **every block** (§3.1, Fig. 1, Table 5). The audio K/V are computed once per utterance and reused across all N steps and K candidates (App. A.1).
- [P] **No decoder depth/size ablation and no encoder/decoder split ablation.** The only architectural number given is the single 24-layer configuration, and the depth-scaled init uses N=24 (App. A.1). The paper does not answer Q4's split question.
- [V] Denoising steps: the default is N=3 with input mask ratios [1.0, 0.9, 0.8]. "the sequential depth of decoding is fixed by N =3, rather than by the transcript length" (§3.3). Max text length is 192 tokens (Table 6).
- [V] Step sweep (English avg MBR WER, K=5): N=1 12.46, N=2 7.18, N=3 6.55, N=4 6.29, N=5 6.22. Going from 1 to 2 recovers 5.3 pp, 2→3 adds 0.6 pp, and 3→5 adds 0.3 pp "at twice the decoder cost" (App. C.1, Table 10).
- [V] High-mask specialization vs a uniform-mask control (same Stage-1 checkpoint, same 10-epoch budget): at N=1 it is better by 1.8 pp (EN) and 3.1 pp (EU). The gap shrinks to 0.3/0.1 pp at N=2 and 0.2/0.2 pp at N=3 (§6.1, Table 4). With few steps, the fully-masked first prediction dominates quality.
- [V] Quality vs AR systems (Table 1, English avg WER / RTFx): Whisper-large-v3 7.11 / 35.33, Whisper-turbo 8.86 / 143.99, Canary-1b-v2 6.40 / 47.87, Qwen3-ASR-1.7B 5.62 / 20.12. Whisfusion scores 6.55 / 173.45 default and 6.07 / 143.27 with Whisper rerank. The default is "within 0.15 pp of Canary-1b-v2 while running 3.6× faster" (§5.1).
- [V] European avg WER 8.19 (7.70 reranked) vs Whisper-large-v3 9.27, Canary 7.63, Qwen3-ASR 9.39. CJK avg CER 11.08 (10.48 reranked) vs Whisper-large-v3 13.77 and Qwen3-ASR 11.67 (Tables 2–3).
- [V] Random Bernoulli remasking beats confidence-based remasking by 1.26 pp MBR WER on average. High-mask-regime confidences are reported as poorly calibrated (App. E.1, §3.3).
- [V] Selection headroom: the oracle over K candidates is well below MBR. The authors name candidate selection as a bottleneck (§6.2, Limitations).
- [P] Abstract vs tables: the "surpasses Whisper-large-v3 on group-average accuracy" and "4–5× faster" claims check out (173.45/35.33 ≈ 4.9× default, 143.27/35.33 ≈ 4.1× reranked). The "3–7×" vs Canary/Qwen3 matches the **reranked** RTFx (≈3.0× and ≈7.1×). The default would be ≈3.6× and ≈8.6×. Qwen3-ASR remains more accurate on English (5.62 vs 6.55/6.07) (Tables 1–3).

## Verified quotes
> "The decoder is a from-scratch masked diffusion transformer with 24 layers, hidden size 1280, and 20 attention heads (approximately 830M trainable parameters)."

> "Each decoder block consists of bidirectional self-attention over the partially masked transcript, cross-attention to the audio embeddings, and a feed-forward layer."

> "Decoder (trainable) Whisper encoder (frozen) 828 M 635 M"

> "Thus, the sequential depth of decoding is fixed by N =3, rather than by the transcript length."

> "Increasing N from 1 to 2 recovers 5.3 pp on average; the N =2 → 3 gain is 0.6 pp; and N =3 → 5 yields only an additional 0.3 pp at twice the decoder cost."

> "high-mask specialization improves over the uniform control by 1.8 pp on English and 3.1 pp on European."

> "the gap shrinks to 0.3/0.1 pp at N =2 and 0.2/0.2 pp at N =3."

> "it achieves 6.55 average WER at 173 RTFx, outperforming Whisper-turbo in both accuracy and throughput."

> "Compared with Whisper-large-v3, Whisfusion reduces the average WER from 7.11 to 6.55 while running nearly five times faster."

> "the default model is within 0.15 pp of Canary-1b-v2 while running 3.6× faster."

> "Whisfusion achieves 8.19 average WER over 20 European splits"

> "the default model obtains 11.08 average CER, and Whisper reranking further improves it to 10.48."

> "Random remasking is 1.26 pp better in MBR WER on average."

> "We train Whisfusion on approximately 68k hours of 11-language speech"

> "corresponding to about 1,216 and 1,024 H100-hours respectively."

> "It reaches accuracy competitive with Canary and Qwen3-ASR while running 3–7× faster."

> "candidate selection remains a bottleneck: PDD can generate better hypotheses than those selected by MBR or Whisper reranking"

## Methods and evidence
- Data / setting: ~68k h, 11 languages, 22.9M utterances ≤30 s. Two-level α-temperature sampling (α_lang 0.3, α_dataset 0.5). Training ran on 32×H100: ~134k steps in Stage 1 and ~112k in Stage 2, global batch 2,048 utterances, AdamW β2=0.95 (App. A.2–A.3).
- Baselines: AR (Whisper-large-v3, Whisper-turbo, Canary-1b-v2, Qwen3-ASR-1.7B), CTC (OWSM-CTC v3.1, MMS-all), diffusion/flow (Drax, Whisper-LLaDA standalone). All were re-measured under one protocol on the same H100 (App. B.5).
- Evaluation: macro-averaged WER/CER over full or fixed-seed 1k-subsampled test splits. RTFx comes from a 336-utterance length-balanced English subset. Each configuration is a single trained model with no seeds or variance reported. The run-to-run RTFx noise floor is mentioned (App. C.2).
- Artifacts: code and weights at github.com/taeyoun811/Whisfusion (as claimed in the abstract; not checked).

## Limitations and caveats
- Authors concede: utterances are limited to ≤30 s (Whisper window), selection is a bottleneck, and the evaluation covers transcription only.
- **Not a controlled AR-vs-diffusion decoder comparison.** The AR baselines differ in training data (Whisper's corpus, not 68k h), encoder, parameter count and tokenizer. The decoder's paradigm (masked diffusion vs AR) is never varied with encoder, data and size held fixed. Read the quality numbers as "a diffusion decoder can reach this Pareto point", not "diffusion ≥ AR at matched capacity".
- Runtime is at batch size 1. That favours fixed-step NAR decoding over AR, whose cost per token amortises under batching. Per-utterance compute is still N×K = 15 full forward passes of the 828M decoder.
- No ablation of decoder depth, width or cross-attention placement, so nothing here says where capacity should sit between the frozen encoder and the diffusion decoder.
- The "3–7×" abstract range corresponds to the reranked variant, while the main operating point is the default (see Key points). This is minor and does not overturn the headline, so `claims_exceed_evidence` is left false.

## Contradictions and tensions
- vs [[sedykh2026not]]: Whisfusion finds the fully-masked first step dominant at small N (high-mask specialization: −1.8/−3.1 pp at N=1, ~0 at N=3). sedykh2026not finds the earliest (most-masked) steps among the most robust to swapping in a 3× shallower denoiser, with the middle of the trajectory most sensitive. The regimes differ: 3 steps on a conditional short output here, 1,000 steps of unconditional OWT generation there. With few steps, the first step carries most of the commitments, so these findings need not conflict. They do mean "early steps are cheap" should not be transferred to a few-step conditional sampler without a test.
- vs [[li2022competition]] / [[wang2023codet5]]: like AlphaCode and CodeT5+, the capacity is decoder-heavy (828M decoder over a 635M encoder). Here the encoder is frozen and pretrained, so the asymmetry is a consequence of reuse, not a tested design choice — the same shortcoming as those notes.

## Open questions
- How would a shallower or narrower diffusion decoder (e.g. 6–12 layers) over the same frozen encoder trade WER against RTFx? Is the 24-layer choice needed at N=3?
- Does an AR decoder of matched size, trained on the same 68k h over the same frozen encoder, beat it at equal batch-size-1 latency?
- Does cross-attention in every block matter, or would top-L-only (CodeT5+-style) suffice for a short-output diffusion decoder?

## Leads for next round
- term: "high-mask specialization", "Parallel Diffusion Decoding", "audio-conditioned masked diffusion", "train–inference mismatch masked diffusion ASR"
- cited: MDM-ASR (Yen et al., 2026) — audio-conditioned masked diffusion with train–inference-mismatch strategies, no public checkpoint
- cited: Drax (Navon et al., 2025) — discrete flow matching over a frozen Whisper-large-v3 encoder
- cited: Whisper-LLaDA (Wang et al., 2026) and dLLM-ASR (Tian et al., 2026) — a speech encoder coupled to a large pretrained diffusion LM, the opposite capacity allocation (8B decoder)
- cited: Mask-CTC (Higuchi et al., 2020), Imputer (Chan et al., 2020), CMLM (Ghazvininejad et al., 2019) — iterative NAR refinement precedents where decoder-depth ablations may exist
- author: Nam-Joon Kim, Hyuk-Jae Lee (SNU)
