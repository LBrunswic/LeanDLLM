# karampatsis2020big — Big Code != Big Vocabulary: Open-Vocabulary Models for Source Code

Rafael-Michael Karampatsis, Hlib Babii, Romain Robbes, Charles Sutton, Andrea Janes (Edinburgh / Bozen-Bolzano / Google)
ICSE 2020 (42nd International Conference on Software Engineering; ACM reference and DOI 10.1145/3377811.3380342 are printed in the text; the KB metadata's "preprint" is the arXiv copy) · arXiv:2003.07914 · `pdf/karampatsis2020big.pdf`

**Tier: T2** — peer-reviewed at a top software-engineering venue. Data, preprocessing library, model code and trained models are released with DOIs. There are three languages and three evaluation scenarios, and the vocabulary study is thorough and cumulative. Against that: every cell is one training run with no variance; the model is a 2020-era single-layer GRU; the vocabulary-size arms are not parameter-matched (disk sizes imply ~4M vs ~11M params [d]). The abstract's "outperform the state of the art on three distinct code corpora" does not hold on every metric of its own Table 2 (the large nested-cache n-gram wins C MRR, conceded in §8.3). Open-vocabulary BPE for code has since become universal practice, which is consensus for the qualitative claim but not a replication of the numbers.
**Relevance: 3** — Q2/Q5 (a V=2K/5K/10K sweep on code at a **training-set size close to this regime's**: 15.74M tokens, up to 50 epochs), Q6 (identifiers, numbers and strings as the drivers of code vocabulary; digit-splitting numbers), and plan row B3. The model scale (a tiny GRU, autoregressive) is far from the regime.
**Read:** full text (§1–10, Tables 1–4)

## Summary
The paper asks why neural LMs of code struggled to scale and places the cause in the vocabulary. On a 13,362-project Java corpus, a word-level vocabulary of unsplit lexer tokens has more than 11 million types, a >40% OOV rate on new projects, and 83% of types seen ≤10 times. The authors apply cumulative choices: dropping non-English words, whitespace, comments and strings; splitting identifiers on camelCase/snake_case; splitting numbers into digits; and the Spiral splitter. These cut the vocabulary by roughly an order of magnitude but leave hundreds of thousands of types and residual OOV. BPE (2K–20K merges, learned on held-out projects, never merged across token boundaries) removes OOV entirely, and at 10K merges >97% of subword types occur more than 1,000 times. A single-layer GRU LM over BPE subwords, with a beam search that reassembles whole tokens, a small identifier cache and one-epoch dynamic adaptation per project, beats n-gram and closed-vocabulary NLM baselines on code completion and bug detection in Java, C and Python. Varying the BPE vocabulary from 2K to 10K barely matters on the 15.74M-token training set; the 1.44B-token set favours 10K.

## Key points
- [V] Word-level Java vocabulary: >11 million unique words; test OOV >40% at full vocabulary and close to 80% after truncating to 75K; 83% of types have frequency ≤10 and 25% occur once (§4 baseline).
- [V] Identifiers are "the bulk of source code and its vocabulary" (§4.2).
- [V] Splitting on naming conventions cuts the vocabulary by close to an order of magnitude (to ~1.27M) at +57% corpus length (§4.2).
- [V] Splitting numeric literals into digits cuts the vocabulary a further 37% for only +2% length (§4.3).
- [V] Spiral splitting leaves 476K types, with OOV 3% unfiltered and 9% at 75K (§4.3).
- [V] BPE at 10K merges: "the OOV issues vanish, even for an extremely small vocabulary". More than 97% of subword types occur more than 1,000 times, and 1% occur fewer than ten (§4.4).
- [V] BPE was computed at 1K, 2K, 5K, 10K and 20K merges; 20K is 575× and the smallest 11,500× smaller than the word baseline (§4.4). Language models were trained at 2K, 5K and 10K (§5.1).
- [V] No merges across token boundaries, following Sennrich (§5.1).
- [V] Model: one-layer GRU with 512-d embeddings and state (plus a 2048-d variant), SGD for up to 50 epochs with learning-rate halving on validation increase (at most 4 halvings, then stop), batch 32 (small train) or 64 (full) (§5).
- [V] Data (Java): full train 1.44B tokens (13,362 projects), small train 15.74M (107 projects), BPE-learning set 64.84M, validation 3.83M, test 5.33M (Table 1).
- [V] Table 3, Java static per-token entropy (bits) for V = 2K / 5K / 10K: small train 4.90 / 4.78 / 4.77 (MRR 62.87 / 63.80 / 63.75); large train 3.59 / 3.35 / 3.15 (MRR 68.87 / 69.87 / 70.84) (Table 3).
- [V] With adaptation to the test project, small V is not worse. Small train, dynamic entropy 2.33 / 2.27 / 2.54 and maintenance 1.46 / 1.51 / 1.60, where **2K beats 10K**. Large train, maintenance 1.03 / 1.06 / 1.04 (Table 3).
- [V] The authors' reading: on the small training set "a large vocabulary is not required for good performance", and larger training corpora favour larger vocabularies, mainly in MRR (§8.1, §8.2).
- [P] Entropy is computed per original lexer token, as the product of its subword probabilities, so the cross-V comparison in Table 3 is normalised to the same unit (fair across tokenizations) (§6).
- [P] The V arms are not parameter-matched [d]. Model size on disk is 15MB (2K) to 45MB (10K), i.e. ~4M vs ~11M params if stored as fp32, almost all of the difference in embedding and softmax rows. The 2K model matches the 10K one on small data with about a third of the parameters (§8.2).
- [V] Character-level models were rejected without being trained ("drastically inflates sequence lengths"; "have not shown benefits for NLP") (§4.3, §7).
- [V] Conceded exception to the headline: "the (not applicable in practice) large n-gram model outperforms our NLMs for C" (§8.3).

## Verified quotes
> "This vocabulary is extremely large: more than 11 million unique words on Java-large."

> "The OOV rate on the test set exceeds 40% with the full vocabulary, showing that developers do create many new identifiers."

> "after reducing the vocabulary to a more manageable 75K, close to 80% of the test vocabulary is unseen in the training set."

> "Many words are infrequent: 83% of vocabulary words have a frequency of 10 or less, with 25% occurring only once."

> "Identifiers are the bulk of source code and its vocabulary."

> "Word splitting via conventions drastically reduces the vocabulary, by a close to an order of magnitude (slightly more than a million words), at the cost of increasing corpus size by 57%."

> "Splitting. 1.27M, 12%"

> "BPE Subwords. 10K, 1% r1.57B, 137% r0%, 0%,"

> "replaces all strings with length of 15 characters or more with the empty string"

> "This yields a considerable decrease in vocabulary with our previous baseline (37%), for only 2% increase in corpus size."

> "Spiral was also very effective in terms of OOV, with 9% of unseen word when the vocabulary is limited to 75K, and 3% when unfiltered (476K words)."

> "As expected, the OOV issues vanish, even for an extremely small vocabulary."

> "more than 97% of the remaining words occur more than 1,000 times in the corpus, with very few words that are in the hundreds, and 1% less than ten."

> "We computed BPE for 1K, 2K, 5K, 10K and 20K merges, on a held-out set of 1K project."

> "Our largest BPE vocabulary, 20K, is 575 times smaller than our initial baseline; our smallest is 11,500 times smaller."

> "We experimented with three encoding sizes, i.e., the maximum number of merge operations: 2000, 5000, and 10000."

> "As in [79] we do not merge pairs that cross token boundaries."

> "a single layer GRU NLM built upon subword units learned from BPE"

> "For each vocabulary entry we learn a continuous representation of 512 features, while the GRU state is of the same size."

> "a maximum of 50 epochs of stochastic gradient descent with a minibatch size of 32 (for the small training sets) or 64 (for the full training sets)."

> "Full Small BPE Valid. Test"

> "1.44B 15.74M 64.84M 3.83M 5.33M 13362 107 1000 36 38"

> "Our NLMs define a distribution over subwords, not tokens."

> "Small Train 2 000 4.90 5 000 4.78 10 000 4.77 Large Train 2 000 3.59 5 000 3.35 10 000 3.15"

> "62.87 63.80 63.75 2.33 2.27 2.54 75.66 77.14 77.02 1.46 1.51 1.60 77.48 78.49 78.69 3.07 3.38 3.26"

> "68.87 69.87 70.84 1.84 1.72 1.72 77.69 79.18 79.94 1.03 1.06 1.04 78.85 80.31 81.16 4.09 4.71 4.92"

> "We see that performance on the small training set is similar across vocabulary sizes: a large vocabulary is not required for good performance."

> "larger training corpora tend to favor NLMs with larger vocabularies, particularly in terms of MRR"

> "They range from 15MB (BPE 2K) to 45MB (BPE 10K) on disk (up to 240MB for the large capacity models)."

> "OOV issues vanish, but unfortunately, this drastically inflates sequence lengths, so a character model is not desirable."

> "We do not evaluate character-level NLMs as they have not shown benefits for NLP."

> "the (not applicable in practice) large n-gram model outperforms our NLMs for C."

> "Filtering out whitespace reduces the vocabulary only by a handful of tokens, but reduces corpus size by 22% (1.89B tokens)."

## Methods and evidence
- Data / setting: Java GitHub corpus (Allamanis & Sutton 2013; 1.44B tokens, 13,362 projects), plus C (1.68B) and Python (1.05B) corpora; comments removed, strings kept (strings ≥15 characters emptied, following Hellendoorn & Devanbu); BPE learned on a disjoint set of projects. Autoregressive GRU LM, 512 or 2048 hidden units.
- Baselines: 6-gram LM, cache and nested-cache n-grams (Hellendoorn & Devanbu 2017), a closed-vocabulary NLM (full tokens) and a heuristic-split NLM, all with the same architecture as the BPE NLM.
- Evaluation: per-token cross-entropy (bits) and MRR@10 for code completion in static (cross-project), dynamic (one-epoch adaptation per project) and maintenance scenarios; identifier-only R@1/R@10/MRR; buggy-vs-fixed entropy difference on Defects4J. MRR is on the first 1M test tokens. One run per cell, no variance or significance tests.
- Artifacts: corpora, preprocessed data, the `codeprep` library, the `OpenVocabCodeNLM` model code and trained models, all with Zenodo/DataShare DOIs (Table 4).

## Limitations and caveats
- Conceded: not all combinations were evaluated; no LSTM/QRNN/Transformer; MRR limited to 1M tokens (so it is not on the same test set as entropy); code duplication not controlled (and suspected in C).
- Not conceded: the V=2K/5K/10K arms differ ~3× in parameters [d] and in sequence length (2K produces longer sequences; not quantified in the text). The "flat in V on small data" result is a joint effect.
- Not conceded: closed-vocabulary static entropy (4.30 in Java) is lower than the BPE NLM's (4.77). The paper's "significantly outperforms" rests on MRR and on the dynamic/maintenance settings. Closed-vocabulary entropy with `<unk>` is not comparable, and the paper does not say so.
- Scale validated: ~4M–11M-parameter [d] single-layer GRU (plus a 2048-d variant), autoregressive, V=2K–10K, 15.74M–1.44B training tokens, up to 50 epochs, Java/C/Python. Nothing on Transformers, denoising objectives, formal languages or models above ~50M.

## Contradictions and tensions
- [[chirkova2023codebpe]]: independent code evidence at a larger scale (140M encoder-decoder, denoising) that small vocabularies are enough: 10K ≥ 50K on generation, and a 2K arm close to 10K. Karampatsis adds a V=2K arm at a *small training set* (15.74M tokens) and finds 2K within 0.13 bits of 10K. Consistent.
- [[gowda2020finding]]: NMT BLEU peaks at ≤8K below ~110M tokens. Here 2K ≈ 5K ≈ 10K at 15.74M tokens, and 10K pulls ahead only at 1.44B. Consistent with "less data, smaller optimal V", in a second domain (code) and a second model family (GRU LM).
- [[tao2024scaling]]: the optimal V grows with compute and data. Table 3's small-vs-large-train contrast (0.13 → 0.44 bits in favour of 10K) is a direct small-scale illustration.
- [[chung2025exploiting]]: embedding parameters are worth little at small scale. The 2K model matches 10K on small data with ~⅓ the parameters [d], consistent.
- [[land2024fishing]], [[yu2021rare]]: under-trained and rare rows. At 10K BPE on 1.44B tokens, >97% of types occur >1,000 times. Frequency-driven merges keep the rare tail small, which is the condition under which those failure modes are weakest.
- [[dagan2024getting]]: pre-tokenization boundaries matter. Karampatsis never merges across lexer tokens, the conservative choice Dagan and Chirkova both endorse.
- [[references:paliwal2019graphrepr]] (Q8 tension): this paper treats identifiers as a *vocabulary cost* to be split away, while Paliwal measures a 12.6-point proof-rate loss from blinding names. De Bruijn indices remove bound-variable names (a cost this paper identifies) but not global constant names (a signal Paliwal identifies). The two are compatible only if the constants stay.
- **Plan row B3 ("Whether identifier explosion, absent under de Bruijn, was the main reason code needs large V"): answered — the premise is inverted.** Identifier explosion is why *word-level* code vocabularies reach millions of types with >40% OOV. Once identifiers are split into subwords (BPE, no cross-token merges), code does **not** need a large V: 2K removes OOV and matches 10K within 0.13 bits/token on a 15.74M-token training set. Larger V pays only at 1.44B tokens. So the V optimum here is set by data size, not by identifiers. Removing bound names (de Bruijn) should shrink the rare tail but is not needed to make ~2k viable; the global constant names that remain are exactly what subwords already handle.

## Open questions
- How much longer are 2K sequences than 10K sequences? The text gives only the 10K corpus length (1.57B = 137% of the word baseline), and for a masked-diffusion encoder whose length is the bottleneck this is the binding cost.
- Would the flat-in-V result hold at matched parameters, e.g. a 2K model widened to 11M params?
- Numbers split into digits cost +2% length and −37% vocabulary. Does digit-splitting also help *prediction* of numeric tokens, the analogue of de Bruijn indices? The paper measures only vocabulary and length.
- For the regime: this is the KB's closest match on **data size and V** — 15.74M training tokens against ~21M, a V=2K arm, up to 50 epochs against ~100, and code rather than natural language. It finds a 2K subword vocabulary within 0.13 bits/token of 10K (and better with project adaptation), with 10K winning only at ~90× more data. That supports ~2k as adequate at this data size. It is an **extrapolation in model and objective**: a ~4M-parameter single-layer GRU, autoregressive, per-token entropy and completion MRR, not a 50–100M masked-diffusion Transformer judged on verified proofs. For de Bruijn Lean it also implies that removing bound names is not what makes a small V possible. Subword splitting of the remaining global names is, together with digit-level (or reserved) index tokens, which cost almost nothing in length.

## Leads for next round
<!-- Concrete handles for round N+1: terms of art you had not searched, named methods, datasets,
     benchmarks, authors/groups, specific cited works (with the reference number from the paper). -->
- term: open-vocabulary code LM; identifier splitting (Spiral, Samurai, LINSEN); OOV rate on new projects; per-token vs per-subword entropy; dynamic adaptation.
- cited: [9] Babii, Janes & Robbes 2019, "Modeling Vocabulary for Big Code Machine Learning" (arXiv 1904.01873) — the fuller vocabulary study; [41] Hellendoorn & Devanbu 2017 (ESEC/FSE), nested-cache n-grams; [58] Li et al. 2018 (IJCAI), code completion with pointer networks — a copy/pointer mechanism for OOV identifiers, the analogue of SCMD's slot pointers; [84] Vasilescu, Casalnuovo & Devanbu 2017 (ESEC/FSE), recovering names from obfuscated JS, and [50] Jaffe et al. 2018 (ICPC), names for decompiled code — both Q8 (minified/anonymised code) leads; [1] Allamanis 2019 (Onward!), adverse effects of code duplication.
- author: Charles Sutton, Rafael-Michael Karampatsis (Edinburgh); Romain Robbes, Hlib Babii (Bozen-Bolzano).
