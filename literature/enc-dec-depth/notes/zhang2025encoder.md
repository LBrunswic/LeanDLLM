# zhang2025encoder — Encoder-Decoder Gemma: Improving the Quality-Efficiency Trade-Off via Adaptation

Biao Zhang, Fedor Moiseev, Joshua Ainslie, Paul Suganthan, Min Ma, Surya Bhupatiraju, Federico Lebrón, Orhan Firat, Armand Joulin, Zhe Dong (Google)
arXiv preprint 2025 (v1, 8 Apr 2025) · arXiv:2504.06225 · `pdf/zhang2025encoder.pdf`

**Tier: T3** — unreviewed preprint (v1), from a strong group with concrete methods and large-scale experiments. Single runs, and checkpoints were promised but "coming soon" at v1. The unbalanced 9B-2B arm is compared only with 2B-2B and 9B-9B, never at matched parameters, and the abstract's ">3%" depends on which IT column is read.
**Relevance: 2** — Q1 (per-task effect of a large encoder plus a small decoder). Scale is far above the target, and the decoder is AR.
**Read:** full text (§3–6, Tables 1–4, Figs 2–4).

## Summary
The paper adapts pretrained decoder-only Gemma 2 checkpoints into encoder-decoder models. The encoder is a copy of the decoder-only model with bidirectional attention. Decoder self-attention and FFN layers are copied, and cross-attention is added. Training continues on up to 2T tokens with PrefixLM+distillation or UL2. Balanced pairs (2B-2B, 9B-9B) beat their decoder-only originals at similar inference FLOPs, mostly after instruction tuning (+7.1 IT at 2B, +4.9 at 9B). The one unbalanced pair, 9B encoder + 2B decoder, has generation latency close to Gemma 2 2B and scores well above 2B-2B. Per task, though, its gains concentrate on knowledge and comprehension tasks (MMLU, TriviaQA, DROP, BoolQ), with code improving moderately. Multi-step reasoning benchmarks such as BBH and MATH-500 barely move relative to 2B-2B. The authors motivate the unbalanced design with summarization, but report no summarization result.

## Key points
- [V] Tasks/metrics: PT score is the average of about 20 benchmarks (MMLU, ARC, GSM8K, BBH, DROP, MATH-500, HumanEval, MBPP, TriviaQA, NQ, WMT23, …). IT score is the average of 10 instruction-tuned benchmarks. SuperGLUE is fine-tuned on the encoder. Decoding is greedy, and the decoder is **autoregressive** (§4).
- [V] Scale: Gemma 2 2B has 26 layers (d 2304) and 9B has 42 layers (d 3584). 9B-2B therefore pairs a 42-layer encoder with a 26-layer decoder and totals 10.4B parameters. A small suite (S/B/L/XL, 8–24 layers, 14.7M–780M per stack) is balanced only (Table 1).
- [V] Split comparison is **not matched in parameters or FLOPs**. 9B-2B (10.4B) is compared with 2B-2B (4.0B), with Gemma 2 2B (similar latency), and with 9B-9B (16.7B) (Table 1, Fig. 4).
- [V] Aggregate effect: PT 2B-2B 49.7, 9B-2B 55.0, 9B-9B 63.1. IT (SFT) 46.4 / 49.3 / 62.9; RLHF 46.1 / 50.6 / 64.5 (Table 2a, PrefixLM column).
- [V] Per-task, pretrained models, 2B-2B → 9B-2B (Table 3a): MMLU 46.8→60.3, GSM8K 41.7→48.7, BBH 51.9→51.6, MATH-500 24.2→23.6, DROP 61.4→66.9, TriviaQA 51.2→66.2, HumanEval 27.4→33.5, MBPP 37.4→43.4, BoolQ 75.6→84.6.
- [V] Per-task, RLHF models, 2B-2B → 9B-2B (Table 3b): GSM8K 70.7→73.8, MMLU 61.5→66.7, MBPP 44.0→49.8, HumanEval 47.6→55.5, MATH-500 28.2→30.0, BBH 57.5→57.6, GPQA 27.5→32.6, WMT23 59.9→65.3, MGSM 46.8→53.5.
- [P] Reading by task family (my synthesis of Table 3): moving 7B of parameters into the encoder buys a lot on knowledge recall and comprehension (MMLU +13.5 PT, TriviaQA +15.0, BoolQ +9.0) and moderately on code (+6 to +8). It buys roughly nothing on BBH (−0.3 PT, +0.1 RLHF) or MATH-500 (−0.6 PT, +1.8 RLHF). Multi-step generation reasoning looks bounded by the 2B decoder. 9B-9B reaches BBH 74.7/76.4 and MATH 37.8/47.2 (Table 3).
- [V] Stated reason for the unbalanced design: "deep understanding of the input text is often more important than the generation part" for e.g. summarization. **No summarization task is evaluated**. WMT23 is the only generation-from-input task (§3, Table 3).
- [V] Unbalanced training needs cross-attention warmup (K=1000 steps with everything else frozen). Without warmup, Boolq+GSM8K PT drops 62.5→61.8, and 5K warmup steps give 60.2 (§6).
- [V] Bidirectional encoder attention matters: a causal-encoder 2B-2B scores PT/IT 45.6/41.7, i.e. −4.1/−4.7 (§6).
- [V] Unbalanced models converge more slowly than balanced ones, because cross-attention is randomly initialised in 9B-2B (§5, Fig. 2).
- [V] Small scale (relevant to Q3): enc-dec models pretrained from scratch beat adaptation only at S-S and B-B (29.4M and 113.3M non-embedding parameters), on 8T tokens (Table 4, §6). All small-model arms are balanced.

## Verified quotes
> "Gemma 2B-2B outperforms Gemma 2B by ∼7% after instruction tuning."

> "Gemma 9B-2B significantly surpasses Gemma 2B-2B by >3%."

> "For example, for summarization, deep understanding of the input text is often more important than the generation part, as it doesn’t need to generate any new information. As a result, generation time is significantly reduced, while providing competitive quality."

> "2B 9B 26 42 2304 3584 18432 28672"

> "The 9B-2B model has 10.4B parameters."

> "2B-2B 9B-2B 9B-9B 47.9 61.7 49.7 55.0 63.1 50.1 52.9 63.9 (39.0) (59.6) 46.4 (46.1) 49.3 (50.6) 62.9 (64.5)"

> "MMLU ARC-C GSM8K AGIEval DROP BBH Winogrande HellaSwag"

> "51.9 55.5 23.7 31.5 53.3 40.2 65.2 72.9 71.1 69.1 63.2 53.3 71.5 68.9 74.3 81.8 46.8 52.0 41.7 35.0 61.4 51.9 69.5 74.9 60.3 59.9 48.7 43.6 66.9 51.6 68.1 75.7 71.3 65.0 72.8 53.1 75.7 74.7 78.7 81.0"

> "MATH-500 ARC-e PIQA SIQA Boolq TriviaQA NQ HumanEval MBPP"

> "17.2 81.0 78.4 51.7 75.5 60.1 30.7 19.5 30.4 33.4 88.3 81.6 53.6 77.5 76.6 43.9 39.0 52.0 24.2 77.1 79.0 50.1 75.6 51.2 28.4 27.4 37.4 23.6 82.9 78.3 50.1 84.6 66.2 37.1 33.5 43.4 37.8 85.3 81.1 50.5 85.6 75.2 43.1 40.2 55.6"

> "GSM8K MMLU MMLU Pro MBPP HumanEval MATH-500 BBH GPQA GPQA Diamond WMT23 MGSM Average"

> "70.7 61.5 36.6 44.0 47.6 28.2 57.5 27.5 26.8 59.9 46.8 73.8 66.7 43.0 49.8 55.5 30.0 57.6 32.6 29.3 65.3 53.5 88.6 76.7 55.7 64.8 72.0 47.2 76.4 35.7 40.4 71.1 80.7"

> "Our preliminary experiments with 9B-2B and UL2 on 800B tokens show that the pretraining performance over Boolq and GSM8K reduces from 62.5 to 61.8 without the warmup. Besides, increasing warmup steps from 1K to 5K further reduces performance to 60.2."

> "We also tested keeping the encoder self-attention causal at 2B-2B, which achieves a PT and IT score of 45.6 and 41.7, lagging behind its bidirectional counterpart substantially by 4.1 and 4.7, respectively."

> "Balanced architectures (2B-2B and 9B-9B) converge much faster than the unbalanced ones (9B-2B) since all parameters in the former are initialized from pretrained decoder-only models while the cross-attention in the latter is randomly initialized."

> "Despite using more pretraining tokens, encoderdecoder LLMs pretrained from scratch only perform better at small scales, such as S-S and B-B, beyond which adaptation shows clear superiority."

> "14.7M 56.7M 204.6M 780.3M 29.4M (S-S) 113.3M (B-B) 409.1M (L-L) 1.6B (XL-XL)"

## Methods and evidence
- Data / setting: Gemma 2 pretraining data (8T tokens), adapted on up to 2T tokens; input-output lengths 4096-4096 (PrefixLM) and 8192-8192 (UL2).
- Baselines: Gemma 2 2B and 9B decoder-only; from-scratch enc-dec at the S–XL scales.
- Evaluation: few-shot academic benchmarks with greedy decoding; single run per configuration, no variance.
- Artifacts: checkpoints promised at v1 ("coming soon"). Later released as T5Gemma, which this note does not cover.

## Limitations and caveats
- **claims_exceed_evidence (mild)**: the abstract says 9B-2B "significantly surpasses" 2B-2B by >3%. Table 2a's SFT IT difference is 49.3 vs 46.4 = 2.9. RLHF (+4.5) and PT (+5.3) do exceed 3. No variance is given, so "significantly" is not tested.
- Only one unbalanced configuration was run, and it is larger than both the balanced pair it is compared with (2B-2B) and the decoder-only model with matched latency. Nothing compares a big-encoder/small-decoder pair against a balanced pair at equal total parameters. The paper itself lists "examining more unbalanced setups" as future work.
- Summarization is the stated motivation but is not evaluated.
- This note covers v1. Later versions (T5Gemma) may report different numbers.

## Contradictions and tensions
- [[li2022competition]] and [[wang2023codet5]] put capacity in the decoder for code generation. Here, moving capacity into the encoder (9B-2B) raises HumanEval/MBPP by about 6–8 points over 2B-2B, but at +6.4B total parameters, so the two results are not directly comparable.
- [[xue2021byt5]] agrees in direction: a heavier encoder helps, and here as well generation (WMT23) does not suffer. But the MATH-500/BBH flatness here suggests multi-step generative reasoning is decoder-bound. ByT5 never tests reasoning.

## Open questions
- At equal total parameters, does 9B-2B beat 5.5B-5.5B on BBH/MATH? Not tested.
- Is the flat BBH/MATH result a decoder-capacity ceiling or an artefact of adaptation (the 2B decoder inherited from Gemma 2 2B)?

## Leads for next round
- term: "encoder-decoder adaptation", "unbalanced encoder-decoder", "cross-attention warmup", PrefixLM + knowledge distillation vs UL2
- cited: Kasai et al. 2020 "Deep encoder, shallow decoder: Reevaluating non-autoregressive machine translation"; Zhang et al. 2022 "Examining scaling and transfer of language model architectures for machine translation" (ICML); Li et al. 2023 OpenBA "bilingual asymmetric seq2seq model"; Wang et al. 2022 "What language model architecture and pretraining objective works best for zero-shot generalization?"; Tay et al. 2022 UL2
- follow-ups: the T5Gemma release (and any T5Gemma 2) for more unbalanced pairs and per-task numbers
- author: Biao Zhang, Orhan Firat (enc-dec scaling for MT)
