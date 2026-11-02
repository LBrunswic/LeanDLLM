# charpentier2024gpt — GPT or BERT: why not both?

Lucas Georges Gabriel Charpentier, David Samuel (University of Oslo, Language Technology Group; equal contribution)
The 2nd BabyLM Challenge at CoNLL 2024, pp. 262–283 (venue taken from the reference lists of [[fan2026looped]] and [[gulbahar2026squeezing]]; the text read is arXiv v2, 29 Dec 2024) · arXiv:2410.24159 · `pdf/charpentier2024gpt.pdf`

**Tier: T3** — peer-reviewed, but as a workshop shared-task system paper; held at T3 because the headline (hybrid beats masked-only) rests on ONE pre-training run per ratio, with margins inside fine-tuning noise on two of four metrics and a tie on validation loss, and because the evaluation pipeline's validation and test sets are identical. Raised within T3 by released models, corpora and code, and by adoption as the official BabyLM 2025/2026 baseline.
**Relevance: 3** — Q3 (objective and architecture at 30M/119M parameters on 10M/100M words); bears directly on how a masked denoiser and its matched autoregressive arm relate.
**Read:** full text (body, limitations, appendices A–G; Figure 2 read from the rendered PDF page 5 because pdftotext scrambles its data labels)

## Summary
GPT-BERT trains one transformer stack on two objectives at once: causal next-token prediction, and masked next-token prediction (MNTP), which is masked language modelling with every prediction shifted one position to the right so that position k always outputs token k+1. Rows of a batch are either causal (causal attention mask) or masked (no attention mask, corrupted input), in a fixed causal-to-masked ratio; no parameters are added. The backbone is LTG-BERT plus an attention gate, learnable layer weighting, batch-size scheduling and mask-rate scheduling. Nine ratios from causal-only to masked-only are compared on BLiMP, MNLI, LAMBADA and validation loss under bidirectional, causal and prefix evaluation. Used bidirectionally, the best models are masked-heavy and barely distinguishable from masked-only; used causally, the best models are balanced (1:1 to 1:3) and clearly better than causal-only. The submitted model uses 1:15 causal-to-masked.

## Key points
- [V] Mechanism: MNTP differs from MLM only in where the prediction is emitted — when token k+1 is masked its prediction is output at position k — so both objectives share one output head, one cross-entropy loss and all parameters (§2.1).
- [V] Data handling: the dataset is duplicated, one copy per objective, and a causal-to-masked ratio divides each batch (§2.1).
- [V] Scale, STRICT track: 119M parameters, 12 layers, hidden 768, FF 2,560, BPE vocabulary 16,384, 15,625 steps at an average 2M tokens per batch, on 100M words. STRICT-SMALL: 30M parameters, 12 layers, hidden 384, FF 1,280, vocabulary 8,192, 7,812 steps, on 10M words. Sequence length 128 → 512; LAMB, weight decay 0.1, dropout 0.1 (§3, Table 3).
- [P] [d] Passes over the data: 15,625 × 2M = 31.25e9 tokens over 100M words — at 1.3–1.44 BPE tokens per word (the figures [[gulbahar2026squeezing]] and [[fan2026looped]] report for the same corpora) that is ≈220–240 passes; the small model's 7,812 × 2M = 15.6e9 tokens over 10M words is ≈1,050–1,200 passes. [[gulbahar2026squeezing]] footnote 2 confirms these models "do not satisfy the 10-epoch limit".
- [P] [d] Data-to-parameter ratio: 100M words ÷ 119M = 0.84 words (≈1.1–1.2 tokens) per parameter; 10M ÷ 30M = 0.33 words (≈0.45 tokens) per parameter.
- [V] Bidirectional evaluation favours masked-heavy ratios, and the text says the best results lie "from 1:7 to masked-only". Figure 2 values, masked-LM mode, in the order 1:1 / 1:3 / 1:7 / 1:15 / masked-only: BLiMP 83.9 / 84.0 / 84.8 / 84.4 / 84.3; MNLI 83.4 / 83.6 / 83.7 / 84.2 / 84.1; LAMBADA 49.9 / 48.8 / 51.2 / 48.2 / 45.2; validation loss 1.74 / 1.68 / 1.66 / 1.66 / 1.66 (§4.2, Figure 2; numerals verbatim in the text layer, ratio mapping read from the rendered figure ✋ pdf p.5).
- [P] So the hybrid's margin over masked-only, used bidirectionally, is +0.5 BLiMP (at 1:7), +0.1 MNLI (at 1:15, inside the error bars), 0.00 validation loss, and +6.0 LAMBADA (at 1:7) — one pre-training run per ratio (Figure 2).
- [V] Causal evaluation favours BALANCED ratios, and causal-only is not the best causal model. Causal-mode validation loss, causal-only 2.62 → 15:1 2.59 → 7:1 2.57 → 3:1 2.52 → 1:1 2.46 → 1:3 2.46 → 1:7 2.49 → 1:15 2.53 → masked-only 3.08; causal-mode BLiMP 76.6 (causal-only) against 79.2 (1:1); LAMBADA 22.8 against 27.8; MNLI 79.5 against 81.3 (§4.2, Figure 2; mapping read from the rendered figure ✋ pdf p.5).
- [V] A 6.25% masked share already transforms bidirectional use of a causal model: +4.2 BLiMP, +0.9 MNLI, +33.3 LAMBADA, −4.53 validation loss (§4.2). The figure labels give 5.2 → 38.8 for LAMBADA, i.e. +33.6, not the +33.3 the prose states.
- [V] The final model uses 1:15 causal-to-masked and bidirectional evaluation (§4.2).
- [V] Ablation at 30M / 10M words (PPL / BLiMP / MNLI / EWoK; final model 10.8 / 81.2 / 80.1 / 54.6): without layer weights +0.4 / −1.3 / +0.2 / +0.6; without attention gate +0.3 / −0.3 / +0.3 / −0.9; without mask scheduling +0.1 / −0.1 / −0.7 / −0.6; without batch scheduling +0.7 / −1.1 / 0.0 / +0.8 (§4.3, Table 2).
- [V] Learnable layer weights (DenseFormer-style) slow training almost 1.5× and the authors call their value "not clear" (§4.3).
- [V] Batch-size scheduling (1M → 4M tokens) halves the tokens processed; the authors report no noticeable degradation and call it 2.0× more efficient (§2.2, §4.3).
- [V] Mask-rate scheduling (30% → 15%, linear) is the only change the authors recommend on all scores (§2.2, §4.3).
- [V] All modelling decisions were made on training and validation perplexity; the downstream ablation is the held-out check (§4.3).
- [V] Submission scores, 100M words: BLiMP 86.1, BLiMP-S 76.8, GLUE 81.5, EWoK 58.4, against LTG-BERT 85.3 / 76.6 / 77.9 / 56.0; the organisers' LTG-BERT-based encoder baseline scores 69.2 / 66.5 / 68.4 / 51.9, which the authors attribute mostly to its smaller pre-training budget (§4.1, Table 1).
- [V] BLiMP is reported at the per-model OPTIMAL temperature, and the BabyLM pipeline's validation and test sets are identical (App. B, footnote 4).
- [V] Generation is repetitive without a repetition penalty (§4.4).

## Verified quotes
> "Instead of predicting masked tokens at their original positions, we shift the predictions one position to the right, aligning them with the CLM’s next-token prediction pattern."

> "The only difference from traditional MLM is that when the token at position k + 1 is masked, its prediction should be outputed at position k."

> "To ensure that our model sees all the data for both objectives, we duplicate our dataset."

> "We can then decide a ratio of causal-to-masked in which to divide the data seen by the model at each batch."

> "Both training objectives minimize the cross-entropy loss, they share all learnable parameters, and use the same transformer encoder/decoder module."

> "we use a BASE-sized language model with 119 million parameters"

> "trained for 15 625 steps with an average batch size of 2 million tokens"

> "tackled by a SMALL-sized language model with 30 million learnable parameters"

> "The training steps of the SMALL model are reduced to 7 812."

> "119M 12 768 2 560 16 384 12 0.1 0.1 15 625"

> "30M 12 384 1 280 8 192 6 0.1 0.1 7 812"

> "we see that the best results for all the tasks can be found for the models with a lower causal-to-masked ratio (from 1:7 to masked-only)"

> "the masked-only model achieve the best results on the validation loss"

> "83.9 84.0 84.8"

> "84.4 84.3"

> "83.4 83.6 83.7"

> "84.2 84.1"

> "49.9 ... 51.2 48.8 ... 48.2 ... 45.2"

> "2.18 2.04 1.89 1.74 1.68 1.66 1.66 1.66"

> "we see that the best models shift towards a more balanced ratio between the causal and masked training objectives. The 1:1 model and 1:3 model perform roughly the same on all tasks."

> "2.63 2.62"

> "3.08 2.90 2.65 2.59 2.60 2.57 2.52 2.52 2.47 2.46 2.50 2.46 2.54 2.49 2.61 2.53"

> "76.6 76.8 77.0 77.9 83.9 84.0 84.8 79.2 78.4 78.1"

> "81.3 81.4"

> "22.8 23.7 ... 27.8"

> "adding as few as 6.25% MNTP training can lead to significant increases in bidirectional performances (+4.2% on BLiMP, +0.9% on MNLI, +33.3% on LAMBADA and −4.53 on validation loss)"

> "we decided to use a 1:15 causal-to-masked ratio for our final model"

> "10.8 81.2 80.1 54.6"

> "+0.4 −1.3 +0.2 +0.6"

> "+0.3 −0.3 +0.3 −0.9"

> "+0.1 −0.1 −0.7 −0.6"

> "+0.7 −1.1 0.0 +0.8"

> "In particular, the value of learnable layer weights is not clear for GPT-BERT, especially considering that they substantially slowdown the training (almost 1.5×)."

> "The maximum batch size is taken from LTG-BERT (4M tokens), but we start the training with just 1/4 of this value, thus dividing the total number of tokens needed for training by 2."

> "Batch scheduling does not show on overall negative impact, which means that GPT-BERT can be trained 2.0× more efficiently using this method without a noticable degradation."

> "linearly decrease the masking probability throughout the training, starting with 30% and finishing with the standard 15% masking"

> "Mask scheduling is definitely a recommended improvement for any BERT-like models, based on all scores in this study."

> "All our modeling decisions during development were based on the training and validation perplexities"

> "86.1 76.8 81.5 58.4"

> "85.3 76.6 77.9 56.0"

> "69.2 66.5 68.4 51.9"

> "Our models clearly outperforms these baselines on all metrics, but that might be mostly attributed to their smaller pretraining budget."

> "we report the accuracies that are achieved with the optimal temperature for every language model"

> "The BabyLM pipeline unfortunately uses identical validation and test sets, which might yield overly optimistic results due to overfitting during hyperparameter optimization."

> "MNLI scores are reported with standard deviation error bars estimated by averaging the variations across three finetuning random seeds."

> "without applying repetition penalty the model struggles with repeating itself"

> "all tested models are relatively small and trained on very small datasets. There is a possibility that these results do not scale and do not work outside of the BabyLM constraints."

## Methods and evidence
- Data / setting: a 1:1:1 mix of the BabyLM corpus, a FineWeb-Edu subset and a Cosmopedia subset, capped at 100M or 10M words. Encoder-only stack used in three attention modes (none, causal, prefix). Objective: cross-entropy on causal rows and on shifted masked rows; mask rate 30% → 15%.
- Baselines: the BabyLM organisers' encoder-only (LTG-BERT-based) and decoder-only (Baby Llama-based) baselines, LTG-BERT and ELC-BERT as previously published; internally, the nine-ratio sweep with causal-only and masked-only as the endpoints.
- Evaluation (metrics, seeds, variance, held-out?): BLiMP and BLiMP-supplement (zero-shot, temperature tuned per model on BLiMP), EWoK (zero-shot), 10 (Super)GLUE tasks fine-tuned, LAMBADA, validation loss, 20-shot SST-2 in-context learning (20 runs). One pre-training run per configuration; MNLI error bars over three fine-tuning seeds. §4.2 does not state which track Figure 2 was run on; Figure 3 (same ratio family) is captioned as the 100M datasets and the MNLI level (84.2) matches the 100M model, so BASE/100M is inferred, not stated.
- Artifacts (code / data / weights): models on HuggingFace (ltg/gpt-bert-babylm-base, -small), corpora, training scripts at github.com/ltgoslo/gpt-bert.

## Limitations and caveats
- Authors concede: small models, very small datasets, results may not scale; validation set equals test set in the BabyLM pipeline; comparisons with earlier systems are inexact because the evaluation data were filtered differently.
- Abstract vs figure: the abstract says hybrid pre-training "outperforms masked-only or causal-only models". Against causal-only that holds by a wide margin in every mode. Against masked-only, used bidirectionally, it is +0.5 BLiMP, +0.1 MNLI (inside the error bars) and a tie on validation loss (1.66 for 1:7, 1:15 and masked-only), with one pre-training run per ratio; only LAMBADA (+6.0) is a clear gain. `claims_exceed_evidence` set.
- The authors' own prose says the three masked-heavy models and masked-only "achieve the best results on the validation loss" — i.e. the paper itself reports the tie.
- The prose names "15:16" as the best MNLI ratio; no such ratio exists in the sweep, and the figure shows 1:15.
- The ratio sweep holds total rows fixed, so more causal rows means fewer masked rows; the two effects (adding one objective, removing the other) are not separated.
- Ablation deltas (Table 2) are single runs with mixed signs and at most 1.3 points; none of the four additions is established by them.
- BLiMP accuracies use a temperature tuned on BLiMP itself.

## Contradictions and tensions
- [[fan2026looped]]: chooses the OPPOSITE end of the ratio axis — BERT:GPT 1:3, i.e. three quarters causal — where this paper ships 1:15 causal-to-masked. Not a contradiction once the evaluation mode is named: Fan et al. evaluate with the causal backend, and this paper's own causal-mode results peak at 1:1–1:3.
- [[samuel2023trained]]: this paper's batch scheduling halves the token budget without loss, agreeing with LTG-BERT's ½×-steps row; but the BabyLM encoder baseline (LTG-BERT at a smaller budget) collapses to BLiMP 69.2, so the budget cannot be cut much further.
- [[gulbahar2026squeezing]]: a plain causal recursive model at 124.0M beats the BabyLM-2025 GPT-BERT causal baseline on all five reported benchmarks at 100M words, which bounds how much the hybrid objective is worth relative to architecture at that budget — but those baselines are the 10-epoch BabyLM 2025 submissions, not this paper's models.
- [[references:pagliardini2024denseformer]]: layer weighting is reported there as a data-efficiency gain; here its removal costs 1.3 BLiMP, GAINS 0.2 MNLI and 0.6 EWoK, and the mechanism costs almost 1.5× training time.

## Open questions
- Does the causal-mode gain from masked rows (2.62 → 2.46 validation loss) survive a second pre-training seed and a model selected on held-out loss?
- Is the gain an effect of the masked objective, or of bidirectional attention rows acting as a regulariser for a model making hundreds of passes over the data?
- What happens when the masked rows use the full mask-rate range of a diffusion objective rather than 15–30%?
- For SCMD: comparable in parameters and data (119M on 100M words, 30M on 10M words; SCMD 47–145M on ≈106M target+proof tokens) but in natural language, encoder-only, with a full softmax and ≈220–1,200 passes rather than 100 — so an extrapolation for a conditional pointer decoder. (1) For the masked-diffusion arm: a small causal share changes bidirectional-mode quality by amounts inside the noise on in-distribution metrics (validation loss 1.66 with or without it), so nothing here says a hybrid objective would speed SCMD's convergence. (2) For the matched autoregressive arm: causal-only training was NOT the strongest causal model at this data scale — at 1:1 the causal-mode validation loss is 2.46 against 2.62, with half the causal rows — so an AR arm trained purely left-to-right on a small corpus may understate what an AR decoder can do. Giving the AR arm masked rows would break the matched pair's "differs only in the objective" design, so this is a disclosure to carry beside the arm, not a change to make silently. (3) One stack serving both modes would make the two arms weight-identical by construction; the cost is MNTP's one-position output shift, which moves every pointer label one position left, and the per-batch causal/masked row assignment would have to be seeded for bitwise resume. Permutation invariance over slots is untouched, since the change is decoder-side.

## Leads for next round
- term: masked next-token prediction (MNTP); hybrid causal–masked pre-training; prefix language modelling; batch-size scheduling; dynamic masking-rate schedule; attention gate; encoder-only next-token prediction (ENTP)
- cited: BehnamGhader et al. 2024 (LLM2Vec — the MNTP formulation used here); Lv et al. 2023 (first MNTP proposal); Ankner et al. 2024, "Dynamic masking rate schedules for MLM pretraining" (EACL 2024 short); Ewer et al. 2024, "ENTP: Encoder-only next token prediction" (arXiv:2410.01600); Samuel 2024 (BERT-like models as in-context generators); Yu et al. 2024, "AntLM: Bridging causal and masked language models" (BabyLM 2024, via [[fan2026looped]])
- cited: Georges Gabriel Charpentier and Samuel 2023 (ELC-BERT, layer weighting) — not held in any of the three libraries
- author: Lucas Georges Gabriel Charpentier, David Samuel (LTG Oslo); BabyLM 2025 findings paper (Charpentier et al. 2025) for the 10-epoch GPT-BERT baselines and the diffusion-style submission (Kosmopoulou et al. 2025, "Masked diffusion language models with frequency-informed training")
