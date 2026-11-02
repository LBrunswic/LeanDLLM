# roziere2021dobf — DOBF: A Deobfuscation Pre-Training Objective for Programming Languages

Baptiste Rozière, Marie-Anne Lachaux, Marc Szafraniec, Guillaume Lample (Facebook AI Research)
NeurIPS 2021 (the text carries the "35th Conference on Neural Information Processing Systems (NeurIPS 2021)" footer) · arXiv:2102.07492 (v3 read) · `pdf/roziere2021dobf.pdf`

**Tier: T2** — peer-reviewed (NeurIPS 2021). The comparison is controlled in the right way: the authors re-run MLM, DAE and DOBF with the same architecture, tokenizer, GPUs, batch size and a fine-tuning learning-rate grid. Against that: every cell is a **single run with no variance**, the intro's "outperform all existing pre-training methods on all the considered tasks" is contradicted by the paper's own DAE row on Python→Java, the "up to 12.2%" headline is the best of eight columns, and Table 4 repeats Table 2's CodeXGLUE numbers under a different architecture label. Not independently replicated in this KB.
**Relevance: 3** — Q8(a) directly: it is the controlled experiment on whether *obfuscated (identifier-anonymised) input* is a better pre-training signal than MLM on code. It also bears on Q5 (what a masked/denoising objective spends its loss on in code) and Q6 (identifier handling).
**Read:** full text (§1–6, Tables 1–4, App. figures 4–9)

## Summary
DOBF pre-trains a seq2seq transformer to invert identifier obfuscation. Class, function and variable names defined in a file are replaced, each with probability p_obf, by `CLASS_i`/`FUNC_i`/`VAR_i`, and **every occurrence of a chosen identifier gets the same placeholder**, so the model cannot copy a name from another occurrence. The target is a dictionary mapping placeholders to original names. The motivation is that MLM on code spends most of its predictions on trivially recoverable syntax tokens and on names it can copy. Pre-training uses 19 GB Python + 26 GB Java from GitHub, a 12-layer/768-d (126M) CodeBERT-shaped model, 32 V100s for 8 days. Downstream, only the **encoder** is reused, fine-tuned on ordinary (named) code for clone detection, code summarisation, NL code search and unsupervised translation (TransCoder). From scratch, DOBF is roughly equal to MLM (better on clone detection, slightly worse on most others). Initialised from MLM, it beats MLM-only; against an equally MLM-initialised DAE it wins Java→Python translation and loses Python→Java. DOBF+DAE is best on most columns.

## Key points
- **Q8(a), question 1 — obfuscated input as a *training objective*:**
  - [V] From scratch, DOBF alone vs MLM alone (Table 2): clone detection 96.52 vs 91.89 F1; code summarisation Java 18.19 vs 18.59 and Python 17.51 vs 17.95 BLEU; NL code search 0.272 vs 0.308 MRR; translation CA@1 roughly equal or slightly lower (Py→Ja 43.9 vs 44.8 at beam 1). The authors' own reading is "comparable to MLM on most tasks and much more effective on clone detection" (§5.2, Table 2).
  - [V] MLM-initialised DOBF vs MLM-only (Table 2): NLCS 0.383 vs 0.308, clone 95.87 vs 91.89, Java→Python CA@1 38.7 vs 34.5 (beam 1) and 40.0 vs 35.6 (beam 10), but Python→Java 43.5 vs 44.8 (beam 1) and 44.1 vs 45.4 (beam 10) (§5.2, Table 2).
  - [P] MLM-initialised DOBF vs **MLM-initialised DAE** (the fairer "second objective after MLM" control; my arithmetic from Table 2): clone 95.87 vs 96.30, summarisation 19.05/18.24 vs 19.19/18.28, NLCS 0.383 vs 0.380, Python→Java 43.5/44.1 vs 48.3/49.2, Java→Python 38.7/40.0 vs 32.1/32.8. DOBF is **not** uniformly better than a structure-agnostic denoiser. It trades translation direction and ties elsewhere. The paper does not report the compute of each arm (Table 2).
  - [V] DOBF+DAE is best or near-best on most columns. DOBF+DAE raises Java→Python CA@1 (beam 10) by 4.6 points over GraphCodeBERT (+12.2% relative) and NLCS by 0.02 MRR (+5.3%) (Table 2 caption, §5.2).
  - [P] Column mapping for translation in Table 2 is **inferred**, because pdftotext scrambles the header. I assigned the four translation groups so that the text's stated deltas hold (+1.9 Py→Ja and +6.8 Ja→Py at beam 10 for DOBF+DAE vs MLM; +4.6 vs GraphCodeBERT on Ja→Py beam 10; DAE "best for Python to Java"). Every stated delta reproduces under that mapping and none under the header order.
- **Q8(a), question 2 — models *evaluated* on obfuscated code:**
  - [V] The only evaluation on obfuscated input is the deobfuscation task itself (Table 1). Fully obfuscated files (p_obf = 1 at evaluation): DOBF1 recovers 45.6% of names exactly (subtoken F1 58.1), 49.7% (F1 61.1) when MLM-initialised. With one name hidden (p_obf = 0): DOBF0.5 reaches 61.1% (F1 71.2), and 67.6% (F1 76.3) when MLM-initialised (§5.1, Table 1).
  - [V] A train/evaluation mismatch in obfuscation rate is catastrophic: DOBF0 (trained to recover one name) scores 0.4% accuracy on fully obfuscated files, and DOBF1 scores 18.1% on single-name recovery (Table 1). [P] Part of the DOBF0 collapse may be output format (it was only trained to emit one dictionary entry), which the paper does not separate.
  - [P] No downstream task is evaluated on obfuscated input. Fine-tuning and testing use ordinary named code, so the paper does not measure how clone detection, search or translation degrade when names are removed.
  - [V] The model uses the remaining names as evidence: renaming the anonymised variable in a depth-first search to `queue` makes DOBF call it breadth-first search (Fig. 7).
- **What the objective does with names:**
  - [V] All occurrences of an obfuscated identifier share one placeholder, which blocks copying (§3.2).
  - [V] The authors' mechanism claim: predicting randomly masked code tokens "often boils down to making syntax related predictions", which give "little training signal" (§1).
  - [P] Names are *targets*, not discarded. The training signal is "predict the meaningful name from structure". The obfuscated input is a view, and the downstream model sees named code. So this is evidence about an **auxiliary objective over anonymised views**, not about pretraining a model on a corpus whose names have been removed.
- [V] p_obf = 0.5 and 1 gave "very similar" downstream results, so 0.5 is used (§5.2).
- **Scale:**
  - [V] 12 layers, 12 heads, d = 768 (126M), plus a TransCoder-shaped 6-layer/1024-d/8-head variant (143M) (§4.3, Table 4 caption).
  - [V] Data: 19 GB Python + 26 GB Java, files under 2,000 tokens (§4.3).
  - [V] Compute: 32 V100s for 8 days (§4.3).
  - [P] The tokenizer is the BPE codes of TransCoder or CodeBERT. The vocabulary size is not stated in the paper, and epochs are not reported.
- [P] Internal inconsistency: Table 4 ("architecture of TransCoder", 143M) repeats Table 2's clone-detection, summarisation and NLCS numbers digit for digit. Its "DOBF" row equals Table 2's "DOBF init scratch" and its "MLM+DOBF" row equals Table 2's "DOBF". Either Table 2's CodeXGLUE columns come from the TransCoder architecture or Table 4 copied them (Table 2 vs Table 4).

## Verified quotes
> "We show that models pre-trained with DOBF significantly outperform existing approaches on multiple downstream tasks, providing relative improvements of up to 12.2% in unsupervised code translation, and 5.3% in natural language code search."

> "We show that pretraining methods based on DOBF outperform all existing pre-training methods on all the considered tasks."

> "predicting the content of randomly masked tokens is usually quite simple, as it often boils down to making syntax related predictions"

> "These simple predictions actually provide little training signal to the model."

> "When an identifier is selected, all of its instances in the code are replaced by the same special token."

> "When pobf = 1, we obfuscate all the identifiers defined in the file."

> "As a result, the fraction of ... meaningful tokens masked by the objective is language independent"

> "It manages to recover 45.6% of the initial identifier names."

> "DOBF0 and DOBF1 perform poorly when evaluated on other pobf parameters."

> "56.3 61.1 18.1"

> "68.0 71.2 27.0"

> "0.4 41.8 45.6"

> "0.9 54.8 58.1"

> "67.6 20.0"

> "76.3 28.3"

> "45.7 49.7"

> "58.0 61.1"

> "It shows that, just like human programmers, DOBF uses the names of the other variables to understand programs and choose relevant identifier names."

> "Since they gave very similar results on downstream tasks, we only use models pre-trained with pobf = 0.5 in the rest of the paper."

> "In all cases, we initialize the encoders of these models with the encoder of DOBF and fine-tune all parameters."

> "Even when initialized randomly, it leads to results comparable to MLM on most tasks and is much more effective on clone detection."

> "88.14 91.89 96.30 96.50 96.38 96.52 95.87 95.82"

> "16.58 18.59 19.19 18.25 18.78 18.19 19.05 19.36"

> "16.43 17.95 18.28 18.22 18.51 17.51 18.24 18.58"

> "0.025 0.308 0.380 0.315 0.377 0.272 0.383 0.397"

> "24.0 44.8 48.3 40.8 44.3 43.9 43.5 46.6"

> "29.0 34.5 32.1 36.5 35.6 35.2 38.7 40.6"

> "28.4 45.4 49.2 45.6 44.1 44.1 44.1 47.3"

> "29.7 35.6 32.8 36.7 37.8 34.7 40.0 42.4"

> "It outperforms GraphCodeBERT by 0.02 MRR (+5.3%) on natural language code search (NLCS), and by 4.6% in Java → Python computational accuracy with beam size 10 (+12.2% correct translations)."

> "The DAE baseline (initialized with MLM) already provides substantial improvements over MLM on most tasks and yields the best results for Python to Java translation while its results are poor for Java to Python."

> "DOBF+DAE increases the computational accuracy by 1.9% when translating from Python to Java, and by 6.8% when translating from Java to Python with beam size 10."

> "12 layers, 12 attention heads and a hidden dimension of 768."

> "resulting in a slightly larger model (143M parameters instead of 126M)."

> "resulting in a parallel (obfuscated file - dictionary) dataset of 19 GB for Python and 26 GB for Java."

> "In practice, we train only on files containing less than 2000 tokens"

> "train them on 32 V100 GPUs for eight days."

> "For comparison purposes, we apply either the BPE codes used by Roziere et al. [2020] or by Feng et al. [2020]."

## Methods and evidence
- Data / setting: GitHub Python + Java (BigQuery), deduplicated, forks kept in their source repository's split. Obfuscated file → name dictionary (19 GB Py, 26 GB Java); files < 2,000 tokens. Seq2seq transformer, CodeBERT-shaped (12L/768d, 126M) and TransCoder-shaped (6L/1024d, 143M). Adam with inverse-sqrt schedule, fp16, 32 V100 × 8 days. p_obf ∈ {0, 0.5, 1}. Pre-training learning rate is selected on validation subtoken F1. The tokenizer is TransCoder or CodeBERT BPE (V not stated).
- Baselines: randomly initialised transformer; MLM; DAE initialised from MLM (all re-run by the authors); CodeBERT and GraphCodeBERT checkpoints.
- Evaluation: CodeXGLUE clone detection (F1), summarisation (BLEU), NL code search (MRR), TransCoder CA@1 at beam 1 and 10. Fine-tuning learning rate is grid-searched over five values and selected on validation. **Single run per cell, no variance or seeds reported.** Deobfuscation is measured as exact-match accuracy and subtoken F1.
- Artifacts: none stated in the text (the paper names the licences of CodeXGLUE and TransCoder only).

## Limitations and caveats
- Conceded: MLM initialisation helps every configuration. DAE alone is already strong, and best on Python→Java.
- Not conceded:
  - The intro's "outperform all existing pre-training methods on all the considered tasks" is contradicted by Table 2. DAE (a re-run existing method) beats every DOBF variant on Python→Java, and CodeBERT beats MLM-initialised DOBF on clone detection. The "up to 12.2%" headline is the best of eight columns. → `claims_exceed_evidence`.
  - The KB metadata abstract (v1) reads "up to 13% in unsupervised code translation, and 24% in natural language code search" [S: KB `abstract` field]. The v3 text read here revises this to 12.2%/5.3% against GraphCodeBERT. The earlier headline appears to have been computed against a weaker baseline.
  - The DOBF-vs-MLM gain partly measures *more training*: MLM-initialised DOBF has had MLM plus DOBF. Against the equally initialised DAE the picture is mixed (Key points). Compute per arm is not reported.
  - Table 4 duplicates Table 2's CodeXGLUE columns under a different architecture label (Key points).
  - Downstream evaluation never uses obfuscated inputs, so "how do models do on name-stripped code" is answered only for the name-recovery task.
- Scale validated: 126M/143M encoder-decoder, ~45 GB of Python/Java, subword BPE (V unstated, likely tens of thousands), multi-day V100 training. It does not reach a 50–100M, ~2k-vocabulary, 21M-token, 100-epoch Lean model. Names are natural-language-bearing in this code; Lean constant names are too, while de Bruijn indices carry none.

## Contradictions and tensions
- [[chirkova2023codebpe]]: consistent. CodeBPE found that merging punctuation runs costs nothing (−17% length), and DOBF argues that syntax tokens are the trivially predictable part of an MLM loss. Both treat syntax tokens as low-surprise: cheap to compress, and poor as prediction targets.
- [[troshin2022probing]] (round 3): complementary, not contradictory. Troshin finds frozen code models *rely* on punctuation as input evidence for structure probes. DOBF finds punctuation poor as a *prediction target*. A token can be highly informative as context and uninformative as a label.
- [[xue2022byt5]]: ByT5 finds finer units want longer masked spans. DOBF's "mask every occurrence of one identifier jointly" is another way of making each prediction harder than single-token MLM. Both are evidence that masking granularity must be matched to the unit.
- [[references:paliwal2019graphrepr]]: consistent. Paliwal's variable blinding costs 12.6 points of proofs closed in HOL4, and DOBF's Fig. 7 shows a code model reading the remaining names to infer semantics. Both say names carry signal that structure alone does not give.
- [[references:kogkalidis2024quill]]: tension in framing. Kogkalidis argues for structural-not-nominal representations of dependent types. DOBF shows the *name* is a strong supervision target that forces structural understanding. The two combine as "anonymise the input view, keep a name-bearing target".
- **Plan row E1 ("Whether anonymised code is a better or worse pretraining signal"):** answered as **neither clearly, and the question is sharper than posed.** As the only objective, pre-training on anonymised views ≈ MLM (Table 2). As a second objective it helps, but not more than a structure-agnostic DAE except on one translation direction. Its value is as a *complementary* noise (DOBF+DAE best). Crucially, DOBF keeps the names as targets. Nothing here supports discarding names outright, and nothing measures a model pretrained only on name-free code.

## Open questions
- Is DOBF's gain over MLM a compute effect? A compute-matched MLM-continued baseline is missing.
- How do DOBF- vs MLM-pretrained models degrade when *downstream* inputs are obfuscated? Not measured.
- Does "mask all occurrences of one identifier jointly" transfer to masked-diffusion noise schedules, where the noise is per-token and random?
- **For the regime:** SCMD already has DOBF's input condition by construction. Bound variables are de Bruijn indices and slot names are randomised, so the model never sees a bound name to copy. DOBF implies three things for a 50–100M, ~2k-vocabulary Lean action model.
  - (a) A uniformly random masking diffusion loss will spend much of its signal on syntax tokens that are easy to predict (brackets, `by`, `:=`, `⟨⟩`). DOBF's remedy is a *structured* noise that hides every occurrence of one constant or slot pointer at once. That is a candidate auxiliary corruption for the pointer head, and it makes "which premise is this" a structural inference rather than a copy.
  - (b) The anonymisation rate must be identical at training and evaluation. DOBF0 → 0.4% at p_obf = 1 shows how badly a mismatch transfers, and SCMD's randomised slot names are already applied in both.
  - (c) It gives no support for training on corpora whose global constant names have been stripped. DOBF's signal *is* the name.

  All three are **extrapolations**: DOBF was validated on a 126M encoder-decoder, 45 GB of Python/Java, subword BPE with an unstated V, and the downstream tasks were not proof generation.

## Leads for next round
- term: identifier deobfuscation; masked identifier prediction / identifier-aware pretraining; structured noise vs random masking; whole-entity masking (ERNIE); frequency-weighted masking (XLM).
- cited: Chirkova & Troshin 2021 (anonymisation methodology, ESEC/FSE); Jain et al. 2020 ContraCode (contrastive learning over semantics-preserving transformations); Lacomis et al. 2019 DIRE (decompiled-identifier naming); Allamanis 2019 (duplication in code corpora); Lample & Conneau 2019 (frequency-sampled masking); Sun et al. 2019 ERNIE (entity masking). Not cited but implied: CodeT5 (Wang et al. 2021), which adopts identifier tagging and masked identifier prediction and is probed in [[troshin2022probing]].
- author: Baptiste Rozière, Marie-Anne Lachaux (TransCoder, DOBF, later Code Llama).
