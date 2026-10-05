# li2022competition — Competition-Level Code Generation with AlphaCode

Yujia Li, David Choi, Junyoung Chung, Nate Kushman, Julian Schrittwieser, Rémi Leblond, … Oriol Vinyals (DeepMind)
Science 2022 · doi:10.1126/science.abq1158 · arXiv:2203.07814 · `pdf/li2022competition.pdf` (arXiv preprint version, read as `text/li2022competition.txt`)

**Tier: T2** — Science, heavily cited and the reference system for competitive programming; CodeContests released. But the shallow-encoder/deep-decoder choice that matters here is asserted in one sentence with no table, and the only architecture table (Table 6) compares against decoder-only and multi-head attention, not against a balanced encoder-decoder. Model weights not released.
**Relevance: 3** — Q1, Q3 (code generation; the canonical shallow-encoder/deep-decoder design at 300M–41B).
**Read:** full text (§4.1 architecture, Table 3, §5.3.2 + Table 6, Appendix C.5).

## Summary
AlphaCode frames competitive programming as seq2seq: the natural-language problem statement goes to the encoder, the program is sampled autoregressively from the decoder, then millions of samples are filtered by example tests and clustered. The architecture is an asymmetric encoder-decoder with multi-query attention, chosen to make sampling cheap, because solve rate scales log-linearly with the number of samples. Every model size uses a very shallow encoder (4–8 blocks) and a deep decoder (24–56 blocks), roughly 1:6 to 1:7 by depth. The authors state that the shallow encoder "significantly improves the efficiency of training without hurting problem solve rate", but the paper reports no balanced encoder-decoder control. The only architecture ablation (Table 6, ~1.1B) shows that the encoder-decoder with MQA samples 3.9× faster than a decoder-only model of the same size. That decoder-only model has a *slightly higher* 10@10K solve rate (18.5% vs 17.3%).

## Key points
- [V] Task/metric: competitive programming (CodeContests, Codeforces); metric n@k solve rate (e.g. 10@10K: 10 submissions out of 10K samples). Decoder is **autoregressive**, sampled one token at a time (§4.1).
- [V] Layer counts (Table 3), encoder/decoder blocks: 300M 4/24, 1B 5/30, 3B 6/36, 9B 8/48, 41B 8/56; d_model 768/1408/2048/3072/6144. The decoder is 6–7× deeper than the encoder at every scale (Table 3).
- [V] The shallow-encoder claim is stated in prose only: "using a shallow encoder and a deep decoder significantly improves the efficiency of training without hurting problem solve rate" (§4.1). No numbers and no balanced-split arm are reported, so this is a **design choice reported as a finding, not a shown ablation** (§4.1; absent from §5.3).
- [V] Stated reasons for asymmetry: problem descriptions are about twice as long as solutions (encoder seq 1536 vs decoder 768), and sampling throughput is the bottleneck because performance scales with the number of samples (§4.1, §5.3.2).
- [V] Table 6 (≈1.1–1.2B, compute-matched training): AlphaCode enc-dec 5/30 + MQA gives 4.74 samples/TPU-sec at 17.3% 10@10K; decoder-only 40 blocks gives 1.23 samples/TPU-sec at 18.5%; standard multi-head enc-dec gives 0.37 samples/TPU-sec at 17.0% (Table 6). The comparison is matched in parameters and training compute. The decoder-only model consumed 50% more loss tokens (§5.3.2).
- [P] Per-sample quality is therefore *not* better for the enc-dec. The gain comes from sampling throughput (3.9× vs decoder-only), which pays off only under a fixed *sampling-compute* budget (Table 6, §5.3.2).
- [V] The encoder was pretrained with an MLM loss, which the authors call essential to its representation learning (§4.2). The decoder used next-token loss.
- [V] On HumanEval the enc-dec models were "significantly worse than the decoder-only models" and were not reported. The authors attribute this to enc-dec computing loss on only about a third of tokens when GitHub code cannot be split into input and output (App. C.5).
- [P] Relevance to small scale: the smallest model (284M, 4/24) is still above the 40–100M band, and no depth sweep is reported at any scale.

## Verified quotes
> "We further found that using a shallow encoder and a deep decoder significantly improves the efficiency of training without hurting problem solve rate."

> "Because problem descriptions are on average twice as long as their corresponding human solutions, we use an asymmetric architecture with 1536 tokens for the encoder but only 768 tokens for the decoder."

> "samples 𝑌 autoregressively from the decoder one token at a time until an end of code token is produced"

> "AlphaCode 300M AlphaCode 1B AlphaCode 3B AlphaCode 9B AlphaCode 41B 284M 1.1B 2.8B 8.7B 41.1B 768 1408 2048 3072 6144"

> "Blocks Enc Dec 4 5 6 8 8 24 30 36 48 56"

> "1.15B 1.17B 1.16B 4.74 1.23 0.37 17.3% 18.5% 17.0%"

> "Table 6 | Architecture comparison. Architecture changes increase sampling speed without significantly impacting the solve rate."

> "The decoder-only model was trained with the same amount of compute. However, due to the significantly longer decoder sequence length (2304 tokens), with the same amount of training compute it consumes 50% more loss tokens than training the encoder-decoder models."

> "The masked language modeling loss was essential for improving the representation learning of the encoder."

> "The HumanEval results for all of our encoder-decoder models (including the final AlphaCode model) are significantly worse than the decoder-only models, so we do not report them here."

## Methods and evidence
- Data / setting: GitHub pretraining (715 GB, multi-language), fine-tuning on CodeContests; evaluated on held-out Codeforces contests and the CodeContests valid/test splits.
- Baselines: decoder-only 1B (compute-matched), standard multi-head enc-dec (Table 6); Codex/GPT-Neo on HumanEval for the decoder-only variants (App. C.5).
- Evaluation: n@k solve rate over many samples; Table 6 is a single configuration per arm with no variance reported.
- Artifacts: CodeContests dataset released; weights not released.

## Limitations and caveats
- The shallow-encoder/deep-decoder benefit is **unquantified**. There is no balanced or deep-encoder arm and no number for the training-efficiency gain.
- Table 6 is a sampling-speed result. At matched sample count the decoder-only arm is ahead by 1.2 points (18.5 vs 17.3). "Without significantly impacting" is a judgement made without a variance estimate.
- The input (problem statement) is long natural language and the output is long code (768 tokens). That is the opposite of a short-output, many-slot regime (Q2).
- No model in the 40–100M range.

## Contradictions and tensions
- [[xue2021byt5]] recommends the opposite direction, a 3:1 *heavier encoder*, measured on byte-level classification, extractive QA and summarization. AlphaCode's 1:6 heavier decoder serves code generation and sampling throughput. Neither paper tests the other's direction on its own task.
- [[wang2023codet5]] cites AlphaCode for the claim that "the decoder … should be enhanced with a larger number of neural parameters" because it deals with "a higher level of complexity in generation tasks". AlphaCode's own stated reasons are input/output length and training/sampling efficiency, not decoder complexity. That rationale is CodeT5+'s gloss, not AlphaCode's.
- [[zhang2025encoder]] gets quality gains from the opposite asymmetry (9B encoder + 2B decoder), but at higher total parameters.

## Open questions
- What is the solve rate of a balanced (e.g. 17/18) 1B enc-dec against 5/30 at equal training compute? The paper implies the two are equal but does not show it.
- Does the conclusion survive when the decoder is iterative or parallel rather than autoregressive, so that decoder depth is paid once per denoising step instead of once per token?

## Leads for next round
- term: "asymmetric encoder-decoder", "multi-query attention" (Shazeer 2019), "samples per TPU-second", n@k solve rate
- cited: Shazeer 2019 "Fast Transformer decoding: one write-head is all you need"; Chen et al. 2021 (Codex) for the decoder-only comparison
- follow-ups: AlphaCode 2 technical report (Gemini-based, decoder-only); papers citing AlphaCode's shallow-encoder choice (CodeT5+, OpenBA "asymmetric seq2seq")
- author: Yujia Li, Oriol Vinyals, Rémi Leblond (DeepMind)
