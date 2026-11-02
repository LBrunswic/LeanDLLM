# cognetta2024two — Two Counterexamples to Tokenization and the Noiseless Channel

Marco Cognetta, Vilém Zouhar, Sangwhan Moon, Naoaki Okazaki
arXiv 2024 (published at LREC-COLING 2024, pp. 16897–16906, per the citation in schmidt2024tokenization's bibliography; the archived text is arXiv v2) · arXiv:2402.14614 · `pdf/cognetta2024two.pdf`

**Tier: T2** — peer-reviewed (LREC-COLING 2024, per citing papers); constructive, proof-backed counterexamples plus 3-seed MT experiments across four vocabulary sizes; small MT setting only; code "will be made available" (not verified). Co-authored by the first author of the paper it refutes.
**Relevance: 2** — Q4 (whether an intrinsic distributional metric predicts downstream quality); Q1 tangentially (BPE inference variants).
**Read:** full text (all sections, Tables 1–3, proofs)

## Summary
The paper attacks the "Rényi efficiency hypothesis" of zouhar2023tokenization — that the tokenizer whose unigram distribution has the highest Rényi efficiency gives the best downstream model. It constructs two post-hoc modifications of a standard BPE tokenizer: RANDOM-DROP BPE (deterministically decompose a random set of k non-atomic tokens among the top-N most frequent back into their merge parents) and DUPLICATION BPE (replace each of the top-N frequent tokens at random by one of k surface-identical copies with separate embeddings). Both provably raise Rényi entropy (sufficient condition for drop; unconditional for duplication at α>1) and empirically raise Rényi efficiency, while BLEU on IWSLT14 De→En falls. The other intrinsic metrics (percentile frequency, sequence length) catch RANDOM-DROP but fail on DUPLICATION. The conclusion is that a single unigram-distribution statistic cannot be a sufficient intrinsic criterion.

## Key points
- [V] DUPLICATION BPE raises Rényi efficiency in every configuration while dropping BLEU by at least 1 point; the worst setting (4k/4k, N=500, k=5) did not converge (§5.2, Table 2).
- [V] Example: baseline 6k/6k has Effα 0.444 / BLEU 33.94; DUPLICATION with N=100, k=5 has Effα 0.612 / BLEU 31.60 (Table 2).
- [V] RANDOM-DROP BPE raised Rényi efficiency and lowered BLEU in nearly every setting; the one exception (6k/6k, N=2000, k=1000) lowered efficiency by only 0.68% relative while BLEU fell by 1.08 (§5.1, Table 1).
- [V] When the dropped set is restricted to the top-2000 most frequent tokens, every RANDOM-DROP model underperforms its baseline; the only wins over baseline occur when any token may be dropped (likely rare, unimpactful ones) (§5.1).
- [P] Adding 500 tokens to the base vocabulary then dropping 500 (net-equal |V|) shows the same negative efficiency–BLEU relation, so the effect is not reducible to vocabulary size (§5.1, Table 1 rows "(x.5k/x.5k)").
- [V] Percentile frequency (PCT) and sequence length (SEQ) correctly predict that RANDOM-DROP is worse than baseline; both fail on DUPLICATION (SEQ is unchanged by construction, PCT increases) (§5.3, Table 3).
- [P] Theoretical: DUPLICATION provably increases Shannon entropy and Rényi entropy for every admissible α (Theorems 4.2, 4.3); Rényi *efficiency* is not guaranteed to rise because log|V| grows, and a small-vocabulary counterexample is given (Example 2).
- [P] Mechanism offered for DUPLICATION's damage: the model spreads probability over surface-identical duplicates, so under beam search each copy can fall out of the beam though their sum is the largest (§4.2, §5.2) — an argument, not a measurement.
- [P] Setting: fairseq `transformer-iwslt`, IWSLT14 De→En, separate source/target BPE vocabularies 4k/6k/9k/14k (6k/6k best), Rényi α=3 via `tokenization-scorer` defaults (§5).

## Verified quotes
> "We describe two variants of BPE tokenization which can arbitrarily increase Rényi efficiency while decreasing the downstream model performance."

> "In all cases, the D UPLICATION BPE tokenizer improves Rényi efficiency over the baseline and dramatically reduces BLEU (by at least 1 BLEU)."

> "In the pessimal case (4k/4k, N = 500, k = 5), the model was unable to converge (across 10 trials, none had higher than 5 BLEU)."

> "However, the efficiency difference is very slight (a -0.68% relative difference), while the corresponding drop in BLEU is still very large (-1.08 BLEU)."

> "When restricted to only the top 2000 most frequent tokens, all models underperform the baseline."

> "For R ANDOM -D ROP BPE, in all cases both PCT and SEQ correctly predict that the BPE variant will be worse than the baseline."

> "On the other hand, both PCT and SEQ fail to accurately predict the performance of D UPLICATION BPE models."

> "- 0.444 33.94"

> "100 5 0.612 31.60"

> "In their setup, the best α = 2.7 but α = 3, the closest integer, is the default in their released toolkit and we use it for all our experiments."

## Methods and evidence
- Data / setting: IWSLT14 German→English (smaller than zouhar2023tokenization's 1M-sentence CommonCrawl), fairseq `transformer-iwslt` (encoder–decoder MT, roughly tens of millions of parameters — size not stated in the paper). Non-joint BPE vocabularies 4k, 6k, 9k, 14k per side (plus 4.5k–14.5k control sizes).
- Baselines: standard BPE at each size; metrics compared: Rényi efficiency (α=3), percentile frequency F0.03,0.83, mean sequence length.
- Evaluation: BLEU; 3 training seeds per configuration; for RANDOM-DROP also 3 tokenizer seeds for the dropped set D (9 models averaged for "Overall"). No significance tests.
- Artifacts: uses the released `tokenization-scorer`; own code "will be made available" (not checked).

## Limitations and caveats
- The counterexamples are adversarial constructions, not naturally trained tokenizers: they show Rényi efficiency is not *sufficient*, not that it fails to rank ordinary BPE/Unigram/WordPiece tokenizers. The abstract's "arbitrarily increase" is established for entropy (proofs) and shown empirically for efficiency only over a modest range (e.g. 0.444→0.612).
- DUPLICATION breaks the injectivity/one-embedding-per-surface-form assumption, so its failure partly measures a degenerate modelling setup (duplicate embeddings, beam-search splitting) rather than tokenization quality as usually understood.
- §5.1 prose says "the average BLEU scores are higher" for RANDOM-DROP; Table 1 shows them lower — evidently a typo, but the reader must go to the table.
- Only one MT task, one small model, α fixed at 3 rather than the originally selected 2.5.
- Scale: small MT transformer, vocabularies 4k–14k per side, IWSLT14 (corpus size not stated in the text). Nothing about LM pretraining or sub-200M decoder-only/diffusion models.

## Contradictions and tensions
- [[zouhar2023tokenization]]: direct refutation of Hypothesis 5.1 (Rényi efficiency as a good predictor). The two are compatible in a weak reading: zouhar2023tokenization already concedes (Experiment 2) that tokenization scheme carries predictive information orthogonal to Rényi efficiency. Note the shared author (Zouhar).
- [[schmidt2024tokenization]] finds Rényi efficiency weakly *negatively* correlated with accuracy on natural (non-adversarial) tokenizers for 350M LMs, which extends this paper's point from adversarial to ordinary tokenizers.
- [[lotz2025beyond]] cites this paper as reason to prefer multi-metric intrinsic evaluation.
- [[dagan2024getting]]: independent, non-adversarial evidence against the same metric — on code, the no-pre-tokenization tokenizer has the highest Rényi entropy and the worst pass@1.

## Open questions
- Does Rényi efficiency rank *naturally trained* tokenizers well in LM pretraining (not MT)? schmidt2024tokenization suggests no.
- Would a metric sensitive to embedding sharing (e.g. counting distinct surface forms) patch the DUPLICATION case?

## Leads for next round
- term: "intrinsic tokenizer evaluation", "Rényi efficiency", "percentile frequency" (Gowda & May 2020 rule: 95% of tokens ≥100 occurrences)
- cited: Gowda and May (2020) "Finding the optimal vocabulary size for neural machine translation" (Findings EMNLP 2020); Zouhar et al. (2023b) "A formal perspective on byte-pair encoding"; Provilkov et al. (2020) BPE-dropout
- tool: `tokenization-scorer` (github.com/zouharvi/tokenization-scorer) — cheap to run on the Lean ms16k/ms32k artifacts
- author: Marco Cognetta (follow-up work on tokenization/BPE inference)
