# land2024fishing — Fishing for Magikarp: Automatically Detecting Under-trained Tokens in Large Language Models

Sander Land, Max Bartolo (Cohere)
EMNLP 2024 (main) · doi:10.18653/v1/2024.emnlp-main.649 · arXiv:2405.05417 · `pdf/land2024fishing.pdf`

**Tier: T2** — peer-reviewed at EMNLP main; tool released (github.com/cohere-ai/magikarp) and indicators validated against real training-token counts on OLMo v1.7; but it is a detection/diagnostic survey, verification threshold is heuristic, and nobody in this KB has yet reproduced it.
**Relevance: 2** — Q1 (tokenizer-training caveats: under-trained/glitch tokens, tokenizer–model data mismatch, whitespace/carriage-return handling), touches Q3 (tied embeddings change the detection method).
**Read:** full text (main body §1–6; appendices not needed for the claims used)

## Summary
The paper builds an automated pipeline to find tokens that are in a tokenizer's vocabulary but (nearly) absent from the model's training data. Step 1 inspects the tokenizer itself (partial UTF-8 byte tokens, "unreachable" tokens that do not survive decode→re-encode, special tokens). Step 2 ranks candidates by embedding indicators: for untied models the input-embedding norm (untrained rows decay to ~0 under weight decay); for tied models the cosine distance of output-embedding rows to the mean of known-unused rows. Step 3 verifies the top 2% of candidates by prompting the model to repeat each token and flagging max output probability < 1%. Applied to ~24 open models (0.4B–104B, vocab 32k–256k), it finds severely under-trained tokens in every model, typically 0.1–1% of the vocabulary. The dominant cause is a tokenizer trained on data unlike the model's training data; fixed recommendations cover preprocessing parity, representative tokenizer data, and unreachable-token checks.

## Key points
- [V] Verified under-trained tokens are typically 5–50% of tested candidates, i.e. 0.1–1% of total vocabulary, across the tested models (§3, Table 1).
- [V] The embedding indicators track actual training-token counts on OLMo v1.7 "across ten orders of magnitude", not just at the untrained tail (§2.4, Fig. 2 caption).
- [V] On OLMo v1.7, verifying all 49,575 tokens finds 191 under-trained; verifying only the top-2% (993) candidates finds 175 — the 2% screen recovers most of them (§2.4).
- [V] The strongest predictor of many under-trained tokens (besides vocabulary size) is whether the tokenizer was trained on data similar to the model's; re-using an external tokenizer on distinct data is worst (§5). GPT-NeoX 20B (tokenizer trained on the Pile, the model's own data) has very few (10/993) vs GPT-J 6B re-using the GPT-2 tokenizer (200/999) (§3.2, Table 1).
- [V] BPE retains intermediate merge products, producing under-trained "junk" fragments (e.g. `_TheNitrome` inside `_TheNitromeFan`); byte-level BPE produces more such fragments, including undecodable partial-UTF-8 ones (§3.1.2, §5).
- [V] BPE-training caveat: a single document can define tokens by itself (StarCoder2: one Java file repeating a Lorem-ipsum identifier; one base-64 document; one Wordle word list); the authors suggest capping pair counts per document (§3.2, §5).
- [V] Whitespace/control-character caveats: in GPT-2 all ASCII control characters except newline (including tab and carriage return) appear untrained, suggesting a train/inference normalization mismatch; Mistral's under-trained tokens are mostly punctuation runs ending in `\r` (§3.2).
- [P] Tokenizer configuration errors are common: >200 unreachable whitespace/newline tokens in OLMo (caused by multi-space tokens taking precedence), StableLM2's digit-splitting change leaving old multi-digit tokens reachable through a config bug, Command R's 1,400+ manually added emoji tokens unreachable (§3.2).
- [P] Tied embeddings make detection harder: the input-norm indicator only works for untied models; for tied models a manually specified reference set of untrained tokens is required (§2.2, §6).
- [P] How weight decay is applied to embeddings (none / only rows seen in batch / all rows) differs across models and changes whether untrained rows go to zero; the authors know of no systematic ablation in recent LLMs (§3.2, §5).
- [P] Scope is BPE-only; Unigram tokenizers may behave differently (no intermediate fragments) and are untested (§6).

## Verified quotes
> "The percentage of veriﬁed tokens typically ranges between 5–50% of tested candidate tokens, corresponding to 0.1– 1% of the total vocabulary size."

> "All indicators correlate strongly with the number of times a token is seen in training, not only at the expected lower values, but extending across ten orders of magnitude."

> "More precisely, 191 out of 49,575 tokens pass our veriﬁcation step, compared to 175 of 993 when testing only the top 2% candidate tokens"

> "The most salient factors contributing to a model having many under-trained tokens, aside from simply having a large vocabulary, appears to be whether the tokenizer was trained on similar data as the model."

> "Models which re-use a large external tokenizer, and then train on distinct data from scratch, are among those with the highest number of detected under-trained tokens."

> "The GPT-NeoX 20B model has very few under-trained tokens, likely in part due to this alignment between tokenizer and model training"

> "highlight a potential limitation in BPE training where occurrences in a single document or repository can deﬁne a token by themselves."

> "all ASCII control characters except for the newline character, but including the tab and carriage return characters, appear untrained."

> "we recommend ensuring that input data pre-processing is identical across tokenizer training data, model training data, and model inference."

> "The input embeddings-based indicator, while not requiring such manual input, is only applicable to models without tied embeddings"

> "we are not aware of systematic ablations in recent LLMs."

> "Finally, the scope of our work is limited by an exclusive focus on models that use bytepair encoding-based tokenization."

## Methods and evidence
- Data / setting: ~24 open-weight models (GPT-2 Medium 0.4B → Command R+ 104B), vocab sizes 32,000–256,000; all BPE-based. Training-data counts available only for OLMo v1.7 7B (first epoch). Brief black-box probing of closed APIs (Mistral, Anthropic Claude 2/3, OpenAI).
- Baselines: prior manual glitch-token lists (Rumbelow & Watkins 2023; Fell 2023) as context; no quantitative detection baseline.
- Evaluation: verification = repetition prompts, token flagged if max output probability < 1%; only top 2% of indicator ranking verified by default. No precision/recall against ground truth except the OLMo full-vocabulary check. No seeds/variance (deterministic analysis).
- Artifacts: code + per-model reports at github.com/cohere-ai/magikarp.

## Limitations and caveats
- Authors concede: tied-embedding detection needs a manual reference set; indicators are heuristic and noisy against behaviour; verification prompts can miss input-only tokens (e.g. `<BOS>`) and tokens that still misbehave above the strict threshold; BPE-only.
- Not conceded: all models are ≥0.4B single-pass AR LMs trained on web-scale data; nothing addresses small models trained for many epochs on a tiny corpus, where (tokenizer and model sharing one corpus) the paper's own main cause is absent but per-token exposure counts are small in absolute terms.
- "0.1–1% of vocabulary" is a statement about the strict-threshold detector, a lower bound on "under-trained", not a prevalence estimate.
- Abstract and tables agree; no headline overclaim found.

## Contradictions and tensions
- [[liu2025superbpe]] (App. C.2) argues superword tokenizers have a flatter frequency tail and so "may reduce prevalence and severity of glitch tokens", citing this paper — a hypothesis, not tested in either paper.
- [[dagan2024getting]] also recommends BPE-dropout/token healing for boundary robustness; this paper notes BPE-dropout has no direct comparison on SOTA models.
- [[sun2026litetoken]] (round 2, T3): quantifies the 'intermediate BPE fragment' class land describes: 4–10% of six production tokenizers' English vocabularies are rarely-emitted merge residues (6–16% before an entropy filter). That is a broader class than land's *verified* under-trained 0.1–1%, so the two figures should not be conflated.
- [[yu2021rare]] (round 2): explains why untrained or rare rows in *tied* models drift from the mean (the softmax push-away gradient). That is the property land's tied-model cosine indicator relies on.

## Open questions
- Does the under-trained fraction scale with (vocab size) / (training tokens) — i.e. would a 16k vocabulary trained on ~21M tokens × 100 epochs have per-row exposure comparable to large models? No paper here measures that.
- How does masked-diffusion training (no causal LM head over every position, but a denoising head) change the output-embedding "common direction" the tied-model indicator relies on?
- Does per-document merge-count capping measurably change downstream quality?

## Leads for next round
- term: "glitch tokens", "unreachable tokens", "partial UTF-8 sequences", "intermediate BPE fragments / junk tokens", per-document pair-count capping, token healing, BPE-dropout.
- cited: Rumbelow & Watkins 2023 (SolidGoldMagikarp); Geiping et al. 2024 (coercing LLMs, glitch-token steering); Bostrom & Durrett 2020 (BPE is suboptimal for LM pretraining — Unigram vs BPE); Biś et al. 2021 (untrained embeddings drift from mean — representation degeneration); Provilkov et al. 2020 (BPE-dropout); Sedhain et al. 2015 (weight decay on rare embeddings); Karpathy 2024 (tokenizer failure catalogue).
- author: Sander Land (also "Land 2024" on GPT-2 contraction-regex edge cases, cited by liu2025superbpe A.1.3).
- tool: magikarp — could be run on the SCMD ms16k/ms32k checkpoints (tied embeddings ⇒ needs a reference untrained set, e.g. unused/special ids) as a cheap audit.
