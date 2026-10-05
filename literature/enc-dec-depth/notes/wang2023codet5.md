# wang2023codet5 — CodeT5+: Open Code Large Language Models for Code Understanding and Generation

Yue Wang, Hung Le, Akhilesh Deepak Gotmare, Nghi D. Q. Bui, Junnan Li, Steven C. H. Hoi (Salesforce)
EMNLP 2023 · doi:10.18653/v1/2023.emnlp-main.68 · arXiv:2305.07922 · `pdf/wang2023codet5.pdf`

**Tier: T2** — peer-reviewed (EMNLP), with weights and code released and broad evaluation. Its shallow-encoder/deep-decoder design is motivated by a citation and never ablated, though, and the 2B–16B comparison against CodeGen is confounded by an extra Python pretraining epoch.
**Relevance: 2** — Q1, Q3 (code generation; a shallow encoder over a frozen deep decoder). Its small models (220M/770M) are balanced T5 and say nothing about the split.
**Read:** full text (§3.4, §4.2, §5 Table 2, §5.6 ablation).

## Summary
CodeT5+ is a family of encoder-decoder code models trained with a mixture of span denoising, contrastive, matching and causal-LM objectives, and usable in encoder-only, decoder-only or enc-dec mode. The small members (220M, 770M) are standard balanced T5-base/large trained from scratch. The large members (2B/6B/16B) are built "compute-efficiently": the encoder comes from CodeGen-mono 350M and the decoder from CodeGen-mono 2B/6B/16B. Randomly initialised cross-attention is inserted only in the top decoder layer (L=1), the deep decoder is frozen, and only the shallow encoder plus that cross-attention layer are trained. On HumanEval the 2B/6B/16B models beat their CodeGen-mono decoders by about 0.5–2 points pass@1. The paper attributes this to the enc-dec architecture, but the models also received an extra epoch of Python causal-LM pretraining. No split ablation is run.

## Key points
- [V] Tasks/metrics: 20+ code benchmarks. The relevant one is HumanEval pass@k (zero-shot, nucleus sampling). Decoder is **autoregressive** (§5.1, Table 2).
- [V] Split: CodeT5+ 2B/6B/16B use a shallow encoder initialised from CodeGen-mono 350M and deep decoders initialised from CodeGen-mono 2B/6B/16B. 220M and 770M use the balanced T5 architecture (§4.2, §5).
- [V] Only the 350M encoder plus one cross-attention layer (36M/67M/151M for 2B/6B/16B) are trainable. Cross-attention is inserted in the top L=1 decoder layer only (§3.4, §4.2).
- [V] Stated reason (attributed to AlphaCode): the T5 decoder "is often required to deal with a higher level of complexity in generation tasks" and should get more parameters (§3.4). This is a **design choice with no ablation of the split**. The ablation study (§5.6, Table 7) covers only pretraining objectives at 770M.
- [V] Gating functions and multiple cross-attention layers were tried, gave no significant improvement and added cost (§3.4). This is reported qualitatively, with no numbers.
- [V] HumanEval pass@1/10/100: CodeGen-mono 2B 23.7/36.6/57.0 vs CodeT5+ 2B 24.2/38.2/57.8; 6B 26.1/42.3/65.8 vs 28.0/47.2/69.8; 16B 29.3/49.9/75.0 vs 30.9/51.6/76.7 (Table 2).
- [P] That comparison does not isolate the architecture. CodeT5+ was further pretrained on "another epoch of the Python subset" with causal LM before HumanEval, and the added encoder adds parameters, so neither parameters nor compute are matched (§5.1).
- [V] Small scale: the balanced 220M scores 12.0 pass@1 and 770M scores 15.5 (Table 2). There is no shallow/deep variant at this scale.

## Verified quotes
> "we employ a “shallow encoder and deep decoder” architecture instead of encoder and decoder of the same size in conventional T5 models"

> "As noted by Li et al. [2022b], the decoder in a T5-based model is often required to deal with a higher level of complexity in generation tasks and thus, should be enhanced with a larger number of neural parameters."

> "we only insert cross-attention layers to the top-L decoder layers (L=1 in our experiments). We only keep the small encoder and cross-attention layers trainable while freezing the majority of the decoder parameters."

> "However, we did not observe significant performance improvement, and worse still, these design choices would introduce too expensive computation overhead."

> "the latter group of CodeT5+ models introduce insignificant trainable parameters (the 350M encoder plus one cross-attention layer of 36M, 67M, 151M for 2B, 6B, 16B models respectively)"

> "CodeT5+ 220M and 770M employ the same architecture of T5 [Raffel et al., 2020] and are pretrained from scratch, while CodeT5+ 2B, 6B, 16B employ the “shallow encoder and deep decoder” architecture with encoders initialized from CodeGen-mono 350M and decoders initialized from CodeGen-mono 2B, 6B, 16B, respectively."

> "CodeGen-mono 2B 23.7 36.6 57.0 CodeGen-mono 6B 26.1 42.3 65.8 CodeGen-mono 16B 29.3 49.9 75.0 CodeT5+ 220M 12.0 20.7 31.6 CodeT5+ 770M 15.5 27.2 42.7 CodeT5+ 2B 24.2 38.2 57.8 CodeT5+ 6B 28.0 47.2 69.8 CodeT5+ 16B 30.9 51.6 76.7"

> "we follow Nijkamp et al. [2023b] to continue to pretrain our CodeT5+ models on another epoch of the Python subset data using causal LM objective to better adapt them for Python code generation."

> "These superior results against decoder-only baselines demonstrate the advantage of the encoder-decoder architecture of CodeT5+"

## Methods and evidence
- Data / setting: GitHub permissive code (9 PLs) plus CodeSearchNet bimodal data; stage-wise pretraining.
- Baselines: CodeGen-mono, InCoder, StarCoder, Codex, LLaMA and others on HumanEval.
- Evaluation: pass@k with temperatures 0.2/0.6/0.8; single run, no variance.
- Artifacts: code and checkpoints released (Salesforce/CodeT5).

## Limitations and caveats
- **claims_exceed_evidence**: the text says the gains over CodeGen "demonstrate the advantage of the encoder-decoder architecture". The comparison is confounded by an extra Python pretraining epoch and by about 350M+ added parameters, and there is no balanced control.
- The split is inherited from initialisation convenience (350M plus a large decoder), not chosen by a sweep.
- The rationale is attributed to AlphaCode, but AlphaCode gives efficiency and input/output length reasons, not decoder complexity (see Contradictions).
- Cross-attention exists only in the top decoder layer. That is an extreme design, and its cost is not compared with full cross-attention.

## Contradictions and tensions
- [[li2022competition]]: CodeT5+ attributes the "decoder deals with higher complexity" rationale to AlphaCode. AlphaCode §4.1 says only that the shallow encoder improves training efficiency "without hurting problem solve rate", motivated by length and sampling cost. This is a citation-gloss tension.
- [[xue2021byt5]] measures that a heavier *encoder* beats balanced and heavy-decoder configurations on all three tasks it tests, including generative XSum. That contradicts the general "the decoder needs more capacity for generation" premise, at least for byte-level vocabularies.

## Open questions
- Would a balanced or deeper-encoder enc-dec trained from scratch at 220M/770M beat T5-base/large on code generation? Not tested.
- How much of the 2B–16B gain is the extra Python epoch rather than the encoder?

## Leads for next round
- term: "compute-efficient pretraining with frozen LLMs", "top-L cross-attention", "shallow encoder and deep decoder"
- cited: Li et al. 2022b (AlphaCode); Alayrac et al. 2022 (Flamingo, gated cross-attention at intervals); Nijkamp et al. 2023 (CodeGen / CodeGen2)
- follow-ups: CodeT5 (Wang et al. 2021b, balanced 220M/770M); papers ablating cross-attention frequency in enc-dec
- author: Yue Wang, Hung Le, Steven Hoi (Salesforce Research)
