# soltan2022alexatm — AlexaTM 20B: Few-Shot Learning Using a Large-Scale Multilingual Seq2Seq Model

Saleh Soltan, Shankar Ananthakrishnan, Jack FitzGerald, Rahul Gupta, Wael Hamza, Haidar Khan, Charith Peris, Stephen Rawls, Andy Rosenbaum, Anna Rumshisky, Chandana Satya Prakash, Mukund Sridhar, Fabian Triefenbach, Apurv Verma, Gökhan Tür, Prem Natarajan (Amazon Alexa AI)
arXiv 2022 · arXiv:2208.01448 · `pdf/soltan2022alexatm.pdf`

**Tier: T3** — an industry preprint with a model release promised. The training recipe is described concretely, and the evaluation is broad but compares against other models, never against other splits. **There is no ablation of any architectural choice**, including the 46/32 split.
**Relevance: 1** — bears on Q1 only as a counter-example design (deep encoder / shallower decoder in production). It supplies no split evidence; the task profile (strong on summarisation/MT, weak on arithmetic reasoning) is confounded with scale and objective.
**Read:** full text, focusing on §1, §2 (Table 1), §3–4 (data, training, encoder initialisation), §6 (summarisation, NLG, MT, SuperGLUE, §6.5 reasoning), §8 (Winogender).

## Summary
AlexaTM 20B is a 19.75B multilingual seq2seq model (12 languages, 150K SentencePiece vocabulary). It has **46 encoder and 32 decoder layers** at d_model 4096 and was trained on ~1T tokens with an 80% denoising / 20% causal-LM mix. No reason for the asymmetry is given. The encoder was **initialised from an internal 10B pre-trained encoder** (FitzGerald et al. 2022) and frozen for the first ~100k updates, so the encoder depth was most likely inherited from that model (this is my inference; the paper does not say so). Denoising uses no mask tokens, explicitly "to require the decoder to play a more active role".
- **Results:** better than or on par with PaLM-540B on summarisation (1-shot and fine-tuned). SOTA on 1-shot Flores-101 MT, strongest on low-resource languages. Above GPT-3 175B zero-shot on SuperGLUE and SQuADv2.
- **Weaknesses it concedes:** short-context data-to-text NLG (E2E, WebNLG) in 1-shot, and arithmetic reasoning. On MultiArith, zero-shot-CoT gives 6.0 against GPT-3 175B's 19.0.

## Key points
- [V] **Split:** 46 encoder layers, 32 decoder layers, 32 heads, d_model 4096, d_ff = 4 × d_model, 19.75B parameters (Table 1, §2). The ratio is ≈1.44:1 encoder-heavy.
- [V] **No stated reason for the asymmetry.** The only architecture text is Pre-LN and learnable positions (§2).
- [V] The encoder is initialised from the 10B encoder of FitzGerald et al. 2022 and frozen for ~100k updates, then unfrozen (§4).
- [P] Most plausibly, encoder depth was fixed by the reused encoder, not chosen for task fit. This is my inference; the paper does not say why 46/32.
- [V] **Ablation: none.** No configuration other than 46/32 is trained or reported anywhere in the paper (§2–§6; checked by reading).
- [V] **Decoder load by design:** denoising with no [MASK] tokens, partly "to require the decoder to play a more active role during pre-training". Adding [MASK] "would have made decoder job easy given encoder’s ability in “unmasking”" (§4).
- [V] **Objective:** 80% denoising (15% of tokens dropped, Poisson(3) spans), 20% causal LM. ~1T tokens, 500k updates, 120 days on 128 A100s (Fig. 1, §4).
- [V] **Summarisation:** fine-tuned, it beats PaLM-540B on all summarisation tasks, which the authors attribute to bidirectional attention over a long context. In 1-shot it beats PaLM-540B "except only in ROUGE-2 on XSum" (§6.1).
- [V] **Short-context NLG (E2E, WebNLG):** in 1-shot "the decoder-only models perform much better than AlexaTM 20B" (§6.1, Table 5).
- [P] **Reading (mine):** the paper's advantage is long-input / short-to-moderate output, the regime where an encoder-heavy design is expected to help. The weak tasks are those where the output must be composed from a short input. This matches round 1's pattern, but the split is confounded with bidirectionality, objective and scale, and is not evidence about the split itself.
- [V] **Reasoning shortcoming.** MultiArith zero-shot / zero-shot-CoT: AlexaTM 20B 4.7 / 6.0 vs GPT-3 175B 3.3 / 19.0, OPT-13B 3.7 / 2.2, T0-11B 2.8 / 3.2 (Table 13, §6.5). The authors attribute the gap to scale, not architecture.
- [V] **Mechanism remark (Winogender):** denoising mode beats CLM mode because "the input is being repeated in encoder and decoder", whereas in CLM mode the model "rely fully on encoder outputs" (§8). This is an observation that decoder-side access to the input helps a resolution task.
- [V] Vocabulary 150K unigram SentencePiece (§3.2). Far above d_model, so no [[wies2021which]] bottleneck.

## Verified quotes
> "Encoder Layers Decoder Layers # of Heads dmodel # of Parameters (in billions) 46 32 32 4096 19.75"

> "Table 1: Model architecture details. The feed-forward size dff is 4 × dmodel ."

> "to require the decoder to play a more active role during pre-training, and 3) to leverage the 10B encoder that we had trained previously (FitzGerald et al., 2022) to initialize AlexaTM 20B’s encoder (adding [MASK] would have made decoder job easy given encoder’s ability in “unmasking”)."

> "During training, we initially keep the encoder frozen (for around 100k updates) but unfreeze the encoder to train the model end to end."

> "During pre-training the model is trained on the denoising task 80% and on the Causal Language Modeling 20% of the time."

> "We trained AlexaTM 20B for 120 days on 128 A100 GPUs for the total of 500k updates with the accumulated batch size of 2 million tokens (total of 1 trillion token updates)."

> "AlexaTM 20B outperforms PaLM 540B model across all tasks when finetuned, indicating that for tasks that require attention to a long context, even a 25 times larger decoder-only model cannot compensate for a lack of bidirection attention mechanism."

> "even in the 1-shot setting the AlexaTM 20B performs better than PaLM 540B (except only in ROUGE-2 on XSum)."

> "for these tasks, the decoder-only models perform much better than AlexaTM 20B (although we can bridge the gap by providing the model with more shots)."

> "Nevertheless, we demonstrate that there are different tasks like “reasoning” that the model cannot do as well as much larger models."

> "GPT-3 (6.7B) T0 (11B) OPT (13B) AlexaTM (20B) GPT-3 (175B) Zero-shot Zero-shot-CoT 1.5 2.3 2.8 3.2 3.7 2.2 4.7 6.0 3.3 19.0"

> "However, we did not observe the gain that much larger models like GPT3 175B show from such special prompts."

> "in the denoising mode, the input is being repeated in encoder and decoder allowing the model to use both encoder and decoder fully to find the best answer. Whereas in the CLM mode, the model only sees extra tokens in the decoder and rely fully on encoder outputs."

> "Our final choice was to train a 150K unigram sentencepiece model"

## Methods and evidence
- Data / setting: Wikipedia + mC4 in 12 languages, converted 7:3 to a "spoken" format; ~1T tokens; Pre-LN transformer; BART-style HuggingFace class.
- Baselines: PaLM 62B/540B, GPT-3, T5-XXL, UL2 20B, XGLM 7.5B, M2M-124, BLOOM; no architectural variants of itself.
- Evaluation: zero/few-shot with greedy decoding, plus fine-tuning on a few generation tasks; no variance, single model.
- Artifacts: the model release is promised (github.com/amazon-research/alexa-teacher-models).

## Limitations and caveats
- No ablation of the split, the objective mix, or the encoder initialisation. The 46/32 split cannot be credited or blamed for any result.
- The encoder is warm-started from a separately trained 10B encoder, which confounds encoder depth with encoder pre-training.
- The abstract's "SOTA performance on 1-shot summarization tasks, outperforming a much larger 540B PaLM" has an exception in the body: in 1-shot, PaLM-540B wins ROUGE-2 on XSum (§6.1). Short-context NLG in 1-shot is also clearly worse than decoder-only. The headline exceeds its table modestly (`factor.claims_exceed_evidence=true`). This does not bear on the split.
- The reasoning evidence is one dataset (MultiArith), zero-shot only, at accuracies of a few percent.

## Contradictions and tensions
- **Consistent with round 1's Q1 pattern, without adding evidence.** Encoder-heavy production model, strong where the output is largely read off a long input (summarisation, MT; cf. [[shleifer2020pre]], [[lib:xu2021tradinglayers]]), weak on multi-step arithmetic ([[zhang2025encoder]]: decoder capacity bounds reasoning). AlexaTM's reasoning weakness is confounded with total scale, and the authors attribute it to scale. So it **does not corroborate** zhang2025encoder's decoder-bound mechanism; it is merely compatible with it.
- **Cited by [[li2023openba]] as evidence that "more encoder layers" performs well.** No such evidence exists in this paper: the citation chain ends in a design choice, not a measurement.
- **Tension (weak) with [[li2023openba]]:** opposite asymmetries chosen at a similar scale (19.75B 46/32 vs 14.6B 12/36). Neither ablates its final ratio. Together they show that at ≥15B the split has been chosen by convention or warm-start constraints, not by measurement.
- The no-[MASK] denoising design, which deliberately loads the decoder, sits oddly with the encoder-heavy split. It suggests the authors did not see decoder depth as the binding resource for reconstruction, but the paper provides no test of that.

## Open questions
- Does FitzGerald et al. 2022 (the 10B encoder, "Alexa Teacher Model" KDD 2022) explain the 46-layer depth or report any depth study?

## Leads for next round
- cited: FitzGerald et al. 2022, *Alexa Teacher Model: Pretraining and distilling multi-billion-parameter encoders for natural language understanding systems* (KDD 2022). It is the source of the encoder depth.
- cited: Kojima et al. 2022 (zero-shot CoT) for the scale dependence of reasoning.
- term: "seq2seq in-context learning", "Fusion-in-Decoder few-shot (32∗ shots)". FiD-style many-shot encoding of independent examples is relevant to Q2.
