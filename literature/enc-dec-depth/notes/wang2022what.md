# wang2022what — What Language Model Architecture and Pretraining Objective Work Best for Zero-Shot Generalization?

Thomas Wang, Adam Roberts, Daniel Hesslow, Teven Le Scao, Hyung Won Chung, Iz Beltagy, Julien Launay, Colin Raffel (BigScience Architecture & Scaling Group)
ICML 2022 (PMLR 162; venue from bibliographic knowledge — the archived copy is arXiv v1, 12 Apr 2022, which has no venue footer) · arXiv:2204.05832 · `pdf/wang2022what.pdf`

**Tier: T2** — a large, carefully controlled study, with code, checkpoints and per-checkpoint results released, from a group that includes T5's authors. Compute is matched explicitly. But each cell is a single run, the evaluation is zero-shot multiple-choice only, and the venue is not confirmed from the archived copy.
**Relevance: 1** — Q1 at the level of "encoder-decoder vs decoder-only, by objective and finetuning", and only for classification-style zero-shot tasks. **No encoder/decoder split is varied:** the encoder-decoder is always 24+24. Nothing bears on Q2–Q4 directly.
**Read:** full text, including appendices C–E (Tables 1–8, Figs 4–10).

## Summary
The study pretrains six (architecture, objective) pairs on 168B C4 tokens at about 15 PF-days each. The architectures are a causal decoder (CD), a non-causal/prefix decoder (ND) and an encoder-decoder (ED); the objectives are full LM, prefix LM, and T5 span-corruption MLM. Each pair is evaluated zero-shot, with and without T0-style multitask finetuning (13B tokens), on EAI-Eval (31 tasks) and T0-Eval (11 tasks). Compute is matched by giving ED twice the layers: 48 layers (24+24, 11B parameters) against 24 layers (4.8B) for the decoder-only models, at about 10% more compute and twice the memory. After pretraining alone, CD+FLM is best and ED+PLM is worst. After multitask finetuning the ranking flips: ED+MLM is best, by a large margin on T0-Eval and narrowly on EAI-Eval. So the ED advantage depends jointly on the objective (MLM, not PLM) and on finetuning. The architecture alone does not decide it. The paper then shows that cheap mask-switch adaptations between CD and ND work, while converting ED to CD does not.

## Key points
- [V] Matching rule: ED has twice the layers of the decoder-only models, giving 11B vs 4.8B parameters at approximately matched pretraining compute. Cross-attention makes ED about 10% more expensive, and ED has twice the memory footprint (§2.1, §3, §3.1, Table 1).
- [P] Encoder/decoder split: ED is 24 encoder + 24 decoder layers (Table 1 lists 48 layers for ED, 24 for decoder-only; d_model 4096, d_ff 10240, 64 heads, V = 32,128). **No other split is trained** (§3.1, Table 1).
- [V] Sequence geometry: 626-token sequences. For MLM, about 512 input and 114 target tokens, 15% masked with mean span 3 (§3.2). The ED decoder therefore sees a short target.
- [V] Pretraining only (Table 3, 168B tokens), architecture ranking under LM objectives: CD > ND (within a percent) ≫ ED. T0-Eval scores are close to random (§4.1). ✋ Table 3, hand-checked against `pdftotext -layout` of the archived PDF: EAI-Eval CD 44.2 / ND 43.5 / ED 39.9; T0-Eval 42.4 / 41.8 / 41.7 (random 32.9 / 41.7).
- [V] MLM-pretrained models are close to random zero-shot before finetuning (App. E.1, Table 6).
- [V] After multitask finetuning, "encoder-decoder pretrained with span corruption offers the best performance". ED+PLM and CD+MLM are significantly worse (§4.2, Fig. 4). ✋ Table 8 (181B total tokens), hand-checked against `pdftotext -layout`, EAI / T0: CD:FLM 50.4/51.4, ND:PLM 48.9/54.0, **ED:PLM 44.2/45.8**, CD:MLM 47.1/50.3, ND:MLM 51.0/55.2, **ED:MLM 51.3/60.6**.
- [P] My reading of Table 8: with the objective fixed to MLM, ED beats ND by 0.3 on EAI-Eval and 5.4 on T0-Eval. With the objective fixed to PLM, ED *loses* to ND by 4.7 and 8.2. **So the encoder-decoder advantage is an architecture × objective interaction**, not a main effect of having a separate encoder.
- [V] The ED+MLM lead holds early in pretraining: it is above the other configurations' final performance with only a quarter of the pretraining tokens (App. E.2, Fig. 8).
- [V] Task dependence: decoder-only models win on EAI-Eval largely because of specific non-T0 tasks, LAMBADA in particular. The T0-Eval task set "seems to lend itself better" to ED (§4.3, Fig. 5). Every task is scored zero-shot as classification or multiple choice (App. D, Table 4). There is no open-ended generation, code or math generation.
- [V] Adaptation: switching the mask from CD:FLM to ND:MLM recovers MLM convergence 3.3× faster than training from scratch. After MTF it still trails ED:MLM despite 51B extra tokens (§5, Fig. 7). Converting a pretrained ED into a CD was worse than training from scratch and was abandoned (App. E.4, Fig. 10).
- [V] The authors caution that aggregate differences of even a percent can hide large single-task differences (§3.4).

## Verified quotes
> "our encoder-decoder models have twice as many layers as the decoder-only models. This results in encoder-decoder models with 11B parameters and decoder-only models with 4.8B parameters."

> "due to the cross-attention layers, encoder-decoder models are approximately ∼ 10% more computationally expensive to run than the decoder-only models we consider."

> "The total amount of computation performed by an encoder-decoder will therefore be approximately equivalent to a decoder-only model when the encoder and decoder each have as many parameters as the entire decoder-only model"

> "We note that the encoder-decoder ends up with twice the memory footprint."

> "training on batches of 2,048 sequences of length 626 tokens"

> "15% of input tokens are masked with an average span length of 3 (as used by Raffel et al. [2020]), such that there are approximately 512 input and 114 target tokens"

> "On both our evaluation benchmarks, the causal decoder architecture systematically outperforms the other architectures when using language modeling pretraining alone."

> "The non-causal decoder remains within a percent of the causal decoder performance, but the encoder-decoder performance lags far behind."

> "we note that the performances on T0-Eval are close to the random baseline"

> "models pretrained with this objective still achieve close to random performance"

> "The encoder-decoder pretrained with span corruption offers the best performance after multitask finetuning."

> "Finally, encoder-decoder pretrained with PLM and causal decoder with MLM achieve significantly worse performance than other models."

> "Our best model, an encoder-decoder trained with masked language modeling, is already above the final performance of the other configurations with only a quarter of the pretraining tokens."

> "On non-T0-Eval tasks, in contrast, causal decoder performance shoots up dramatically, although a lot of the difference is driven by LAMBADA"

> "specific tasks, such as LAMBADA, may indeed favor a specific architecture and objective combination."

> "though it still lags behind the MLM-pretrained encoder-decoder, despite the adapted models having seen 51 billion additional tokens."

> "While converting across causal/non-causal decoder provides an improvement over training from scratch, this is not the case here."

> "Note that because these are aggregated zero-shot benchmarks, variations of even a percent can hide significant differences on a single task."

## Methods and evidence
- Data / setting: C4, 168B tokens of pretraining. T0-Train mixture for MTF (13B tokens). T5.1.1-style recipe (Adafactor, GEGLU, z-loss). TPUv4, T5X.
- Baselines: the six architecture×objective cells themselves, plus T5-LM and T0 (the original T5.1.1-XXL, pretrained 7.6× longer) as references.
- Evaluation: zero-shot accuracy. T0-Eval takes the median over prompts per task and then the mean over 11 tasks; EAI-Eval uses one prompt per task over 31 datasets. Checkpoints at 42B, 84B and 168B. One training run per cell, no seeds or error bars beyond the prompt spread.
- Artifacts: configs, checkpoints and results released (github.com/bigscience-workshop/architecture-objective).

## Limitations and caveats
- **Matched compute, not matched parameters.** ED has 2.3× the parameters of the decoder-only models (11B vs 4.8B). Any ED win at matched parameters is not established here.
- **Single split (24/24).** Nothing about where to put depth inside an ED.
- Evaluation is zero-shot likelihood scoring on classification/MC tasks. It says nothing about composed generation (code, proofs, long-form), which is the SCMD-relevant regime.
- The scale (4.8–11B, 168B tokens) is two orders of magnitude above the target. All decoders are autoregressive.
- Abstract vs tables: the abstract says NC-A achieves "competitive performance", and the intro calls it "second-best". On EAI-Eval it is the top number (52.3), but on T0-Eval it is 54.9, below both ED:MLM (60.6) and ND:MLM (55.2), and it uses 232B vs 181B tokens. Minor, and disclosed in §5, so `claims_exceed_evidence` is not set.

## Contradictions and tensions
- Consistent with round 1's [[zhang2025encoder]] (T5Gemma). There, a balanced encoder-decoder beat decoder-only at similar inference FLOPs mostly *after instruction tuning*. Here too the ED advantage appears only after multitask finetuning, and only with an MLM objective. Two sources now agree that the ED advantage is conditional on objective and finetuning, not intrinsic.
- Bears on, but does not resolve, the ByT5 vs FiDO/T5Gemma tension ([[xue2021byt5]], `lib:dejong2023fido`). ED wins on comprehension/classification-style tasks (T0-Eval: NLI, coreference, WSD, sentence completion), which fits the "encoder helps when the output is read off the input" side. The paper has no composed-output task, so it cannot speak to the decoder side.
- Mild tension with `lib:tay2022scale` and `lib:raffel2020t5`, which favour ED for single-task finetuning. This paper confirms ED+MLM after multitask finetuning, but shows ED+PLM is the *worst* cell. The objective can flip the architecture verdict, so any architecture conclusion must be read with its objective attached.

## Open questions
- Would an asymmetric ED (e.g. 36/12 or 12/36) at the same 48 layers change the ED:MLM vs ND:MLM gap? Not tested here or, as far as round 1 found, anywhere at this scale.
- Does the ED:MLM advantage survive at matched *parameters* rather than matched compute?

## Leads for next round
- term: "non-causal decoder / prefix LM", "non-causal MLM adaptation", "architecture × objective interaction", "matched compute vs matched parameters".
- cited: Narang et al. 2021, *Do transformer modifications transfer…* (`lib:narang2021modifications` may already hold this). Le Scao et al. 2022, *What language model to train if you have one million GPU hours?* — the companion BigScience study. Tay et al. UL2 (2022, not cited here, but the successor on the objective axis; check whether it varies the ED split). Sanh et al. 2021 (T0). Lester et al. 2021 (LM adaptation).
- author: Colin Raffel, Adam Roberts, Hyung Won Chung (the T5/UL2 lineage).
