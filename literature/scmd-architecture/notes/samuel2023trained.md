# samuel2023trained — Trained on 100 million words and still in shape: BERT meets British National Corpus

David Samuel, Andrey Kutuzov, Lilja Øvrelid, Erik Velldal (University of Oslo, Language Technology Group)
Findings of EACL 2023 (venue taken from the reference list of [[charpentier2024gpt]], pp. 1954–1974; the text read is arXiv v3, 5 May 2023, which does not name the venue) · arXiv:2303.09859 · `pdf/samuel2023trained.pdf`

**Tier: T2** — peer-reviewed, code and checkpoints released, architecture reused as the backbone of ELC-BERT, GPT-BERT and the BabyLM encoder baseline; held below T1 because every ablation row is ONE pre-training run (the ± is over five fine-tuning seeds only) and all metrics are NLU probes, not generation.
**Relevance: 3** — Q3 (which architecture and recipe changes help a ~100M-parameter bidirectional masked model on ~100M words); marginal for Q1 (128→512 sequence-length schedule).
**Read:** full text (body, limitations, appendices B–G; per-task tables 6–8 skimmed)

## Summary
The paper pre-trains BERT-base-sized masked language models on the British National Corpus (100M words, 131M subwords) for the same number of sampled tokens as the original BERT, so that architecture and objective changes can be compared on a fixed corpus, tokenizer and evaluation. It proposes LTG-BERT: NormFormer-style extra layer normalisation, GEGLU feed-forward, DeBERTa-style disentangled relative-position attention with shared parameters, depth-scaled feed-forward initialisation, no feed-forward biases, LAMB with weight decay 0.1 and cosine decay. A leave-one-out table prices each change on MNLI, edge probing and BLiMP. Normalisation placement, positional scheme, weight decay and optimizer matter; activation, initialisation scaling and biases are inside the noise. Span masking is marginally better than subword masking, whole-word masking hurts BLiMP, next-sentence objectives do not help, and halving or doubling the step budget changes almost nothing.

## Key points
- [V] Scale: 12 layers, hidden 768, 12 heads, FF 2,048, 98M parameters, WordPiece vocabulary 16,384; BNC train split 131,392,103 subwords (115,870,549 words under their pre-tokenisation); 31,250 steps at 4,194,304 tokens per step; sequence length 128 for the first 90% of steps and 512 for the last 10% (§7, Table 1, Table 9, App. E).
- [P] [d] Passes over the data: 31,250 × 4,194,304 = 1.3107e11 tokens ÷ 131,392,103 = **≈998 passes**; the paper's own footnote gives ≈250 for the ¼-step run, which re-derives (7,812 × 4,194,304 ÷ 131,392,103 = 249.4). With 15% masking each token is a prediction target in ≈150 of those passes (§7.3 footnote 12, Table 9).
- [P] [d] Data-to-parameter ratio: 131.4M subwords ÷ 98M parameters = **1.34 training tokens per parameter** (SCMD: ≈106M target+proof tokens ÷ 47M = 2.26; ÷ 145M = 0.73).
- [V] Normalisation placement HELPED: replacing the NormFormer-like layer norm by post-norm costs MNLI −0.5±0.2 / edge probing −0.6±0.1 / BLiMP −0.1; by plain pre-norm costs MNLI −1.3±0.1 / −0.2±0.1 / BLiMP −0.9. Both arms diverged at the default learning rate 0.01 and were re-run at 0.005; they train only 22 and 35 minutes faster out of 8 h 13 min (§7.1, Table 2).
- [V] NormFormer's two other additions (head scaling, residual scaling) gave no benefit and were dropped (§4 footnote 5).
- [V] Positional scheme is a TRADE, not a win: absolute positional embeddings cost MNLI −1.1±0.2 but GAIN BLiMP +0.6, and remove 2 h 16 min of the 8 h 13 min training time — the largest time effect in the table (§7.1, Table 2).
- [P] [d] Disentangled relative-position attention therefore costs 136 of 493 minutes = 27.6% of training wall-clock.
- [V] Activation did NOT clearly help: GEGLU → GELU costs MNLI −0.3±0.3, edge probing 0.0, BLiMP −0.1; the authors class it, FF initialisation scaling (−0.3±0.2 / +0.1 BLiMP) and removing FF biases (−0.3±0.2 / −0.1) as "more marginal gains" (§7.1, Table 2).
- [V] The largest single effect is a hyperparameter, not architecture: weight decay 0.01 instead of 0.1 costs MNLI −1.4±0.1 and BLiMP −0.7; AdamW instead of LAMB costs −0.9±0.2 / −0.5 (in a 4M-token-batch regime); linear instead of cosine decay −0.5±0.2 / −0.2 (§7.1, Table 2).
- [V] Masking unit: subword / whole-word / span give GLUE-4 average 88.2±0.5 / 88.4±0.5 / 89.2±0.5, HANS 64.4 / 63.7 / 65.6, edge probing 95.3 / 95.3 / 95.2, BLiMP 83.4 / 80.1 / 84.2. Span is "marginally better"; whole-word masking LOSES 3.3 BLiMP points because the model never sees partially masked words (§7.2, Table 3).
- [V] Next-sentence objectives did NOT help (document NSP BLiMP 83.3, order NSP 82.2, against 83.4 without) (§7.2, Table 3).
- [V] Step budget: 2× steps gives MNLI 85.2±0.2 / GLUE-4 88.6±0.5 / BLiMP 83.5; ½× gives 84.4±0.3 / 88.5±0.6 / 83.5; ¼× gives 83.8±0.2 / 87.5±0.5 / 83.2 (HANS 65.3 / 62.4 / 58.6) — against the default's 85.1 / 88.2 / 83.4. Flat from ≈500 to ≈2,000 passes, degrading at ≈250 (§7.3, Table 3).
- [V] Against BERT-base trained on 3,000M words, re-evaluated with the same scripts: GLUE-4 87.8±0.3, HANS 61.8±1.5, edge probing 93.8±0.2, BLiMP 84.2 — LTG-BERT with span masking on 100M words reaches 89.2 / 65.6 / 95.2 / 84.2 (Table 3).
- [V] Vocabulary was sized by the Gowda–May rule (at least 95% of classes with 100 or more training examples); at 16,384, 95% of tokens appear more than 166 times (§7, App. G; the text layer prints 2^14 as "214").
- [V] The unmodified post-norm BERT architecture diverged unpredictably late in training in preliminary experiments, which is what motivated the changes (§4).
- [V] Cost: 128 AMD MI250X GPUs, about 8 hours per model (App. E) — ≈1,000 GPU-hours per arm [d].
- [V] Variance reporting covers fine-tuning only: five seeds "changed only for fine-tuning, the pre-trained models are kept the same" (Table 6 caption).

## Verified quotes
> "In total, our models consist of 98M parameters; a slightly lower value than"

> "12 encoder layers with hidden size 768 and 12 attention heads"

> "Base 12 768 2 048 16 384 GEGLU 12 64 0.1 0.1 31 250"

> "we use 31 250 training steps with batch size of 4M tokens to parallelize and accelerate the process"

> "we use sequence length of 128 tokens in the first 90% of training and a larger sequence length of 512 only in the last 10% of steps"

> "8 501 376 106 566 115 870 549 1 215 306 131 392 103 1 367 570"

> "as even with 1/4 steps, every token in BNC is seen about roughly 250 times during training"

> "these models are trained for 7 812 steps with 4 194 304 tokens per batch"

> "Both the post-norm and pre-norm transformer variants perform substantially worse than the NormFormer-like layer normalization (Shleifer and Ott, 2022). Both of them also lead to less stable and only slightly faster training."

> "−0.5±0.2 −1.3±0.1 −0.3±0.3 −1.1±0.2 −0.3±0.2 −0.3±0.2 −1.4±0.1 −0.5±0.2 −0.9±0.2"

> "−0.6±0.1 −0.2±0.1 0.0±0.1 −0.1±0.1 −0.1±0.1 0.0±0.1 −0.2±0.1 0.0±0.1 −0.2±0.1"

> "−0.1 −0.9 −0.1 +0.6 +0.1 −0.1 −0.7 −0.2 −0.5"

> "−22min −35min −6min −2h 16min 0min +9min −1min 0min −11min"

> "85.1±0.2 95.3±0.1 83.4 8h 13min"

> "Some runs diverged with the default learning rate of 0.01 and had to be run again with a lower value (denoted in parentheses)."

> "They also proposed some additional improvements – head scaling and residual scaling, but we did not experience any performance benefits from these changes."

> "Absolute positional embeddings seem to be less adaptable for fine-tuning but perform better on language modeling itself, as can be seen on the BLiMP results."

> "The simpler absolute embeddings also lead to the greatest reduction of training time."

> "The other changes bring more marginal gains"

> "We observe that setting the weight decay correctly is crucial for masked language modeling."

> "We use a higher decay value of 0.1 to boost performance, this value is most likely strongly correlated with the corpus size we use here."

> "the span-based masking performs marginally better than the other methods"

> "88.2±0.5 88.4±0.5 89.2±0.5 64.4±1.3 63.7±0.8 65.6±0.5 95.3±0.1 95.3±0.1 95.2±0.1 83.4 80.1 84.2"

> "Whole-word masking lacks on the BLiMP benchmark because the model is not ex-"

> "next sentence prediction is an unnecessary training objective"

> "95.3±0.1 95.1±0.1 83.3 82.2"

> "68.5±0.8 49.7±0.3 73.1±0.4 50.0"

> "The results in Table 3 suggest that increasing the steps two times does not lead to a noticeably better performance with BNC. Even more so, training for half the time turns out to be enough to get comparable performance."

> "85.2±0.2 84.4±0.3 83.8±0.2"

> "88.6±0.5 88.5±0.6 87.5±0.5 65.3±1.1 62.4±0.8 58.6±1.3 95.3±0.1 95.2±0.1 95.0±0.1 83.5 83.5 83.2"

> "88.1 87.8±0.3 69.0 61.8±1.5 93.9 93.8±0.2 84.2 84.2"

> "use the largest possible BPE vocabulary such that at least 95% of classes have 100 or more examples in training"

> "In our case, with the size of 214 = 16 384, 95% of ... tokens appear more than 166 times in the training split"

> "Preliminary experiments with this model showed that it tends to unpredictably diverge in the later stages of training."

> "The training was performed on 128 AMD MI250X GPUs (distributed over 16 compute nodes) and took approximately 8 hours per model in a mixed precision mode."

> "standard deviation statistics over 5 runs with different random seeds (changed only for fine-tuning, the pre-trained models are kept the same)"

> "the training process still requires a similar amount of computational resources to models trained with larger corpora"

## Methods and evidence
- Data / setting: British National Corpus XML edition, converted to Markdown; 4,014 training documents, 8.5M sentences, 131.4M subwords. One control corpus: a 100M-word random document sample of Wikipedia + BookCorpus. Objective: masked language modelling at 15% (80/10/10 mask/random/keep), three masking units; two optional next-sentence objectives. Encoder-only, bidirectional, no generation.
- Baselines: BERT-base cased (3,000M words), both published scores and the authors' own re-evaluation; a randomly initialised model (GLUE-4 68.5, BLiMP 50.0).
- Evaluation (metrics, seeds, variance, held-out?): 14 (Super)GLUE tasks fine-tuned, HANS, five edge-probing tasks on a frozen model, BLiMP zero-shot by pseudo-log-likelihood. Mean ± std over five FINE-TUNING seeds; one pre-training run per configuration. No pre-training loss or held-out MLM loss is reported for any arm. Table 2 is leave-one-out from the final model, so interactions between changes are not measured.
- Artifacts (code / data / weights): code, tokenizer, preprocessing scripts and checkpoints at github.com/ltgoslo/ltg-bert.

## Limitations and caveats
- Authors concede: English only; the compute is as large as for big-corpus models (their own words); linguistic knowledge only.
- One pre-training run per row. The ±0.1–0.3 on MNLI is fine-tuning variance, so "−0.3±0.3" rows are noise and even "−0.5±0.2" rows are not established against pre-training variance. [[references:narang2021modifications]] measured 5-seed pre-training noise directly and found most such modifications null.
- Several ablated arms (post-norm, pre-norm, weight decay 0.01, AdamW) were run at a DIFFERENT learning rate from the final model because they diverged at 0.01 — so those rows compare (change + lower LR) against the final model, not the change alone.
- Abstract vs table: the headline ("can reach better performance than the original BERT model") agrees with Table 3. The conclusion's "consistently outperformed by the span masking" is stronger than §7.2's own "marginally better": MNLI is tied (85.1 vs 85.1), SST-2 92.7 vs 92.8, edge probing favours subword (95.3 vs 95.2). `claims_exceed_evidence` not set.
- Scale caveat for transfer: ≈1,000 passes with 4M-token batches on 128 GPUs is a regime no single-GPU run reproduces; the optimizer finding (LAMB > AdamW) is explicitly tied to the highly parallel large-batch setting.
- The 15% MLM objective sees every example at one mask rate; MDLM samples the rate per example, so the masking-unit result transfers only as "span-structured masking is not harmful".

## Contradictions and tensions
- [[gulbahar2026squeezing]]: causal decoder-only models DEGRADE when epochs rise (10→146 epochs at 10M words: average 45.07→41.47; 10→50 at 100M words: 63.47→56.68), while this masked model is FLAT from ≈500 to ≈2,000 passes. Different objectives (masked vs causal), different sizes and different metrics; the direction matches the claim that masked objectives tolerate repetition better, but neither paper reports held-out loss for the long runs.
- [[references:narang2021modifications]]: finds GEGLU/SwiGLU a real gain (0.05 nats, 10σ of pre-training noise) at 223M encoder-decoder span corruption; here GEGLU vs GELU is −0.3±0.3 MNLI, i.e. nothing. The two are reconcilable only if the loss gain does not reach downstream fine-tuning.
- [[references:shleifer2021normformer]]: reports +1.9% GLUE for NormFormer on a masked LM; this paper reproduces the direction against pre-norm (−1.3 MNLI without it) but finds two of NormFormer's three additions (head scaling, residual scaling) useless.
- [[charpentier2024gpt]]: the same group's successor halves the token budget (batch-size scheduling) "without a noticable degradation", agreeing with this paper's ½×-steps row.
- [[charpentier2024gpt]] Table 1: the BabyLM encoder baseline, which is LTG-BERT at a smaller budget, scores BLiMP 69.2 on 100M words against LTG-BERT's 85.3 — the architecture's advantage depends on the ≈1,000-pass budget.

## Open questions
- Does any row of Table 2 survive pre-training seed variance? Nobody has re-run it with more than one pre-training seed.
- Is the flat ½×–2× step curve a property of the masked objective or of the 1.34 tokens-per-parameter ratio?
- Would the normalisation result hold under a generative (denoising, full mask-rate range) objective rather than 15% MLM with NLU evaluation?
- For SCMD: a finding at comparable scale on two axes (98M parameters against SCMD's 47–145M; 131M training tokens against ≈106M target+proof tokens; a bidirectional masked objective) but not on the third — LTG-BERT made ≈1,000 passes, ten times SCMD's 100 epochs, on 128 GPUs, and is scored by NLU fine-tuning and BLiMP rather than by generation, so every item below is an extrapolation in metric. (1) Plain pre-norm was the worst normalisation arm (MNLI −1.3, BLiMP −0.9) and needed half the learning rate; if SCMD's blocks are plain pre-norm, the NormFormer extra LayerNorm is the one architecture-level change here whose effect exceeds fine-tuning noise — read against [[references:narang2021modifications]]'s nulls, with one pre-training run per row here. (2) Relative (disentangled) position attention cost 27.6% of wall-clock, gained 1.1 MNLI and LOST 0.6 BLiMP; SCMD's decoder is scored by what it generates, the BLiMP-like side, so this is evidence against paying for it, and any relative scheme must stay inside a slot to keep permutation invariance over slots. (3) The largest delta in the table is weight decay 0.01→0.1 — hyperparameters outrank architecture at this scale. (4) Downstream quality is flat over a 4× range of passes, which is consistent with repetition tolerance for a masked objective but was never measured as held-out loss. (5) The Gowda–May rule the paper adopts (≥95% of vocabulary classes with ≥100 training occurrences) is violated by SCMD's base vocabulary, where 534 of 1,126 rows (47%) occur fewer than 100 times; see [[tokenizer:gowda2020finding]]. Nothing here touches the pointer head, the matched autoregressive arm or bitwise resume.

## Leads for next round
- term: NormFormer extra layer normalisation; disentangled attention with shared content/position projections; GEGLU; depth-scaled feed-forward initialisation (METRO); LAMB large-batch optimizer; span masking; Gowda–May 95%/100 vocabulary rule; ELC-BERT layer weighting
- cited: Shleifer and Ott 2022 (NormFormer) — held as [[references:shleifer2021normformer]]; He et al. 2021 (DeBERTa) — held as [[references:he2021deberta]]; Bajaj et al. 2022 (METRO, initialisation scaling); Nguyen and Salazar 2019 (Transformers without tears); Joshi et al. 2020 (SpanBERT) — held as [[references:joshi2020spanbert]]; Gowda and May 2020 — held as [[tokenizer:gowda2020finding]]; Liu et al. 2020 (Understanding the difficulty of training transformers)
- cited: Georges Gabriel Charpentier and Samuel 2023, "Not all layers are equally as important: Every layer counts BERT" (ELC-BERT, BabyLM 2023 winner, built on this architecture) — not in any of the three libraries
- author: David Samuel (LTG Oslo) — also Samuel 2024 on BERT-like models as generators, cited by [[charpentier2024gpt]]
