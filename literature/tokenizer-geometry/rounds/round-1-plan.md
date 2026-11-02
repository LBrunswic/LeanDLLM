# Round 1 plan — map the field

Context for why this review exists: SCMD ships ms16k/ms32k Metaspace BPE tokenizers (S4), a pilot
at 47M and a main tier at 145M, where the tied embedding is 17.8% / 8.7% of parameters, and a
GAP-RUNS-016 incident that was a tokenizer/vocab mismatch. The curated `references/` library holds
`tao2024scalingvocab` already; this KB is separate and does not write into it.

| # | RQ | query | source | why |
|---|---|---|---|---|
| 1 | Q2 | scaling laws vocabulary size language models | openalex, arxiv | core phrasing |
| 2 | Q2 | "vocabulary size" compute-optimal tokenizer | arxiv | synonym: compute-optimal |
| 3 | Q1 | BPE tokenizer training pre-tokenization language model | openalex | core Q1 |
| 4 | Q1 | under-trained tokens glitch tokens language models | arxiv | caveat: magikarp/SolidGoldMagikarp |
| 5 | Q1 | Unigram vs BPE tokenization language model pretraining | openalex | method comparison |
| 6 | Q4 | tokenizer compression downstream performance | arxiv, openalex | core Q4 |
| 7 | Q4 | tokenization code language models vocabulary | openalex | domain: code |
| 8 | Q3 | embedding parameters tied embeddings small language models vocabulary | openalex | geometry |
| 9 | Q3 | softmax bottleneck vocabulary output layer cost | openalex | output-layer geometry |
| 10 | Q1/Q4 | tokenizer choice impact LLM training evaluation | arxiv | benchmark/survey |
| 11 | all | tokenization survey | arxiv | survey for snowballing |
| 12 | adversarial | compression does not predict tokenizer quality / "less is not more" | arxiv | against the expected conclusion (compression ≈ quality; bigger vocab ≈ better) |

Plus WebSearch per RQ for 2025–2026 work (e.g. SuperBPE, BoundlessBPE, vocab scaling follow-ups).
