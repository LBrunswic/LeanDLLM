# lotz2025beyond — Beyond Text Compression: Evaluating Tokenizers Across Scales

Jonas F. Lotz, António V. Lopes, Stephan Peitz, Hendra Setiawan, Leonardo Emili
ACL 2025 (Long) · doi:10.18653/v1/2025.acl-long.1546 · arXiv:2506.03101 (archived text is arXiv v1) · `pdf/lotz2025beyond.pdf`

**Tier: T2** — peer-reviewed at ACL 2025 with a clean two-scale design (350M/2.7B, same data, tied embeddings), multiple task families and a leave-one-out predictive evaluation; but single seed, only six off-the-shelf tokenizers (n=6 per comparison) whose vocab size and parameter count co-vary with the tokenizer, and the abstract's "correlate more strongly than compression" rests on differences of ~0.01–0.02 in Spearman ρ.
**Relevance: 3** — Q4 (compression vs Zipf-shape metrics as proxies); Q3 (vocab size drives parameter count and inference cost at small scale); Q2 (whether small-model tokenizer rankings transfer across scale).
**Read:** full text (§1–8, Limitations, App. A Tables 7, 8, 12)

## Summary
Asks whether tokenizer comparisons made with cheap 350M-parameter decoder-only models predict those at 2.7B. Six published tokenizers (Phi-3-mini/Llama 32k, GPT-2 50k, GPT-NeoX 50k, Falcon 65k, tiktoken 100k, Aya-23 256k) are each used to pretrain both scales on the same 100B-GPT-2-token FineWeb subset, then evaluated on English multiple-choice, English summarization (X-Sum) and fine-tuned translation to/from Czech, German, Russian and Chinese. Tokenizer choice has negligible, scale-inconsistent effects on English tasks but a scale-consistent effect on translation (Kendall τ 0.87 across scales). Four Zipf-inspired intrinsic metrics (cardinality of used token set, rank-frequency AUC, fitted log-log slope, deviation from power law) are proposed; for translation they correlate with 2.7B performance about as strongly as compression, and a combination (cardinality + power-law deviation + slope) predicts pairwise winners better than compression alone. A Bradley–Terry aggregation ranks tokenizers per language from intrinsic metrics.

## Key points
- [V] Tokenizer-ranking consistency across scales (Kendall τ, 350M vs 2.7B): 0.33 multiple-choice, −0.07 summarization (both n.s.), 0.87 (p<0.05) translation (Table 3).
- [V] For English multiple-choice at 2.7B, COMPRESSION is the most significant intrinsic predictor (Spearman −0.59, p<0.01; fewer tokens → better) (Table 3, §4.1).
- [V] For translation, Spearman with 2.7B MetricX: compression 0.77, cardinality −0.79, AUC 0.77, power-law deviation 0.78, slope −0.44 (MetricX lower is better) — the new metrics match or marginally exceed compression (Table 3; column assignment reconstructed from pdftotext and consistent with the text's "CARDINALITY demonstrating the strongest correlation overall").
- [V] Leave-one-tokenizer-out pairwise prediction (40 comparisons per metric): mean F1 compression 0.53, AUC 0.42, cardinality 0.51, power-law 0.70, slope 0.55; SVM on cardinality+power-law+slope 0.76 (Table 5).
- [V] The "350M" Aya-23 model (256k vocab) has 566M parameters vs 337M for the 32k-vocab model at the same body size; at 2.7B the spread is 2.6B–3.2B (Table 1). Vocabulary share of parameters is therefore a large, uncontrolled covariate at the small scale.
- [V] On translation (MetricX, lower better) the small Aya-23 model averages 8.7, equal to GPT-NeoX at 2.7B (8.7) and better than GPT-2 at 2.7B (9.6); authors frame this as "an appropriate tokenizer can compensate for a substantially smaller parameter count" (Table 4, §4.3).
- [P] Larger vocabularies cost inference speed (tokens/s at batch 1 on H100, Table 12) and pretraining FLOPs (Table 7); the 256k model's 350M-scale pretraining took 490 vs ~210–220 H100-hours (Table 1).
- [P] Scaling embeddings by √d (Takase et al. 2024) "significantly degraded" generative downstream performance in their setup (§3.2, footnote 2).
- [P] Interpretation offered: once compression passes a threshold on in-distribution text, further gains yield diminishing returns; Zipf alignment matters for unseen languages (§4.2, §6).
- [P] Cites Dagan et al. (2024): higher Rényi entropy correlates with *lower* performance in code generation (§7) — relevant to Q4 for code; not verified here.

## Verified quotes
> "Although these metrics do not significantly correlate with generative performance in English, they offer more reliable predictions of performance than text compression when modeling previously unseen languages."

> "COMPRESSION −0.59∗∗"

> "−0.79∗∗ 0.77∗∗ 0.78∗∗ −0.44∗"

> "0.33 −0.07 0.87∗"

> "In contrast to the English tasks, all intrinsic metrics exhibit significant correlations with 2.7B-parameter performance, with CARDINALITY demonstrating the strongest correlation overall."

> "For these multiple-choice benchmarks, performance at the 2.7B scale cannot be reliably extrapolated from 350M-parameter models, and COMPRESSION emerges as the most significant predictor of average downstream performance."

> "0.53 0.42 0.51 0.70 0.55"

> "POWER LAW proves the most informative predictor on average, a finding that contradicts the simpler correlation patterns in Table 3."

> "0.43 0.67 0.80 0.83 0.89 0.92 0.76"

> "337M 356M 356M 371M 407M 566M"

> "Furthermore, the 350M-parameter model using the AYA 23 tokenizer performs comparably to GPT-N EOX at 2.7B and even surpasses GPT-2, which features five times more trainable parameters."

> "10.0 14.5 11.3 10.7 11.2 8.7"

> "7.2 9.6 8.7 8.2 7.8 6.8"

> "We explored scaling the embeddings by d as suggested by Takase et al. (2024), but found this approach significantly degraded downstream performance on generative tasks."

> "explanation is that once compression surpasses a certain threshold, further reductions yield diminishing returns and other factors become more decisive."

> "Furthermore, Dagan et al. (2024) find that, contrary to expectations, higher Rényi entropy correlates with lower performance in code generation."

> "Finally, we did not explore the sensitivity of our results to multiple random seeds, hyperparameter configurations during downstream tasks, or variations in the pretraining pipeline."

> "One epoch (100B GPT-2 tokens)"

## Methods and evidence
- Data / setting: FineWeb English 100B-GPT-2-token subset, one epoch, same text for all tokenizers (so token count differs by tokenizer); batch 2M tokens; GPT-3-style decoder-only, full attention, tied embeddings, z-loss 1e−4, AdamW, cosine decay. Two body sizes: GPT-3 Medium (337M–566M total) and GPT-3 2.7B (2.6B–3.2B total). Vocab 32k–256k. Downstream: 0/5/25-shot MC (ARC, HellaSwag, PIQA, WinoGrande, RACE, MMLU, CrowS-Pairs, TruthfulQA); X-Sum fine-tune (SL-BLEURT); translation fine-tune on ALMA data (Xu et al. 2024a), WMT21 test, MetricX and chrF.
- Baselines: compression (token count) as the incumbent intrinsic metric.
- Evaluation: Spearman ρ (metric vs 2.7B performance), Kendall τ (350M vs 2.7B ranks); leave-one-tokenizer-out logistic regression/SVM F1; Bradley–Terry with leave-one-language-out. Single pretraining seed per (tokenizer, scale).
- Artifacts: none stated in the text (Apple internship work); implementation "inspired by nanoGPT".

## Limitations and caveats
- Authors concede: ≤2.7B, limited languages, MC benchmark variance, no seed/hyperparameter sensitivity, vocab may need to grow with model size (Tao et al. 2024).
- **Claims exceed evidence (mildly):** the abstract says the new metrics "correlate more strongly with downstream performance than text compression" for unseen languages; Table 3 shows |ρ| 0.79 (cardinality) and 0.78 (power law) vs 0.77 (compression) — not a meaningful difference with six tokenizers; AUC ties compression and slope is weaker. The stronger evidence is the pairwise F1 (0.70/0.76 vs 0.53), which is a leave-one-out on 40 correlated comparisons.
- Tokenizer, vocabulary size, pretraining-language coverage and total parameter count all co-vary; the "350M beats 2.7B" framing compares a 566M-parameter model (≈40% of it in the 256k embedding) with 2.7B, and the English-centric tokenizers were never trained on the target languages — so the MT effect is largely coverage, not tokenizer design.
- Intrinsic metrics are computed on downstream-task text restricted to log(rank) ≤ 6 (top ~400 ranks) for AUC/slope/power-law — an arbitrary cutoff.
- Scale: 337M–3.2B total params, 100B tokens single epoch, 32k–256k vocab, natural language only. Code/formal languages explicitly left to future work (§6). Nothing below ~340M or multi-epoch.

## Contradictions and tensions
- [[schmidt2024tokenization]]: both find small, noisy tokenizer effects on English MC benchmarks. But lotz finds compression the most significant English-MC predictor at 2.7B (ρ −0.59), whereas schmidt finds CTC weakly *positively* related to accuracy at 350M (0.241). Different manipulations (off-the-shelf tokenizers vs controlled variants) likely explain it.
- [[zouhar2023tokenization]]: both argue for distribution-shape metrics over raw compression; lotz's power-law deviation is a rival to Rényi efficiency, not evaluated head-to-head against it.
- [[cognetta2024two]]: lotz cites it as evidence that a single distributional metric can be gamed, motivating the multi-metric framework — though lotz's own metrics (e.g. cardinality, which rewards word-level vocabularies, as the authors note) are likewise gameable.
- [[ali2023tokenizer]]: same qualitative finding — English-centric tokenizers on multilingual data cost compute and quality; fertility/parity not sufficient predictors.
- [[dagan2024getting]]: lotz defers code to future work; dagan supplies the code case (compression saturates with vocab; Rényi entropy anti-correlates with pass@1).
- [[tao2024scaling]]: lotz's own Limitations cite Tao et al. that the optimal vocab grows with model size — the tokenizer rankings here are not controlled for that.

## Open questions
- Does 350M→2.7B consistency hold downward to ~50–150M, where the embedding fraction is larger and tokenizer effects may be amplified (the authors cite Chai et al. 2024a that small models compensate less)?
- Would power-law deviation or cardinality mean anything for Lean, where token frequencies are dominated by syntax rather than a Zipfian lexicon?

## Leads for next round
- term: "scaling consistency", "rank-frequency AUC", "Zipf deviation", "Bradley–Terry tokenizer ranking", "vocabulary coverage", "fertility"
- cited: Dagan, Synnaeve & Rozière (2024) "Getting the most out of your tokenizer for pre-training and domain adaptation" (code; Rényi entropy anti-correlated) — high priority for Q4 on code; Tao et al. (2024) vocabulary scaling laws; Goldman et al. (2024) compression–performance correlation; Ali et al. (2024) tokenizer choice negligible or crucial; Takase et al. (2024) embedding scaling √d; Chai et al. (2024a) small models compensate less for tokenization; Gowda & May (2020); Land & Bartolo (2024) under-trained/glitch tokens ("Fishing for Magikarp"); Petrov et al. (2023) tokenizer unfairness; Hayase et al. (2024) tokenizer data inference
- author: Jonas F. Lotz (Copenhagen); Apple MT group (Peitz, Setiawan)
