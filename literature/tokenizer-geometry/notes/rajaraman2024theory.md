# rajaraman2024theory — Toward a Theory of Tokenization in LLMs

Nived Rajaraman, Jiantao Jiao, Kannan Ramchandran
arXiv preprint 2024 (v2, April 2025) · arXiv:2404.08335 · `pdf/rajaraman2024theory.pdf`

**Tier: T3** — theory paper with proofs and small controlled experiments; the arXiv footnote says a version was accepted to NeurIPS 2025 under a different title, but I read only the preprint and did not verify the venue, so peer review is not credited. Upgrade to T2 once the NeurIPS version is confirmed.
**Relevance: 2** — Q1/Q4 (a formal account of why tokenization helps and when compression on training data does *not* transfer), Q2 (finite-sample argument for an optimal dictionary size); no bearing on model geometry.
**Read:** full text of main body (§1–7); appendices skimmed for setup only

## Summary
The paper studies tokenization theoretically on k-th-order Markov sources. Empirically, small transformers trained at character level on some such sources are slow to learn, or fail to, and stay at a unigram (stationary-distribution) loss, while the same models with a learnt BPE tokenizer quickly approach the optimal cross-entropy even though they still behave roughly like unigram models over tokens. The authors prove that with a suitable dictionary of size d, even a unigram model over tokens achieves cross-entropy within a factor 1/(1−ε) of optimal, with ε ∝ log(1/δ)/log d. LZW reaches this bound, and a sequential (sample-split) BPE variant reaches it within a factor of 2. They also show that a tokenizer can compress its training data well yet generalise like a character tokenizer on fresh strings, that dictionary and encoder interact, and that finite-sample effects imply an optimal dictionary size that depends on the amount of data.

## Key points
- [V] Without tokenization, transformers on some k>1 Markov sources are very slow or fail to learn and predict according to a unigram model (Abstract, §2.1, Figs. 2–3).
- [V] With tokenization the model approaches optimal loss yet still behaves essentially as a unigram model over tokens (§3, Fig. 4).
- [V] Sequential BPE: unigram models over its tokens asymptotically approach optimal cross-entropy to within a factor of 2 (Thm 4.7).
- [V] The quantity governing near-optimality, H(Q_MLE, P) (encoding new strings with long, low-probability tokens), is "closely related to the notion of fertility" (§4.1, Thm 4.3 interpretation).
- [V] Larger dictionaries bring rare tokens seen infrequently at training time, which need more data to learn good embeddings (§4).
- [V] Finite-sample: the downstream model is easier to train on smaller dictionaries, so an optimal dictionary size d* exists and depends on the source and the training-set size (§5.1, App. C; proved for LZW with an MLE estimator, not for transformers).
- [V] Compression on the training set does not imply generalisation: some tokenizers compress their training data well but act like character tokenizers on new strings (§5.2, App. D).
- [V] Dictionary and encoder interact: a dictionary can generalise under one encoder and fail under another (§5.3, App. E).
- [V] In toy runs, larger BPE dictionaries improve final loss but slightly slow optimisation (Fig. 6, 5 runs per size).
- [V] Real-data proxy: unigram models over pretrained 31K–51K tokenizers beat a character-level bigram model on five datasets (§6 Exp. 3, Table 2) — [P] this is a k-gram estimate, not a trained transformer.
- [V] Stated limitation: the theory assumes every Markov transition has non-zero probability (§7).

## Verified quotes
> "in the absence of tokenization, they empirically are incredibly slow or fail to learn the right distribution and predict characters according to a unigram model"

> "This work was accepted to NeurIPS 2025 with a different title, “An Analysis of Tokenization: Transformers under Markov data”"

> "Thus the transformer learns what is essentially a unigram model."

> "Theorem 4.7 implies that unigram models trained on the sequential BPE tokenizer asymptotically approach the optimal cross-entropy loss up to a factor of 2."

> "This is closely related to the notion of fertility"

> "larger dictionaries are usually correlated with the presence of rare tokens which appear infrequently at training time."

> "a lot more data is often required to see enough examples of such tokens to learn good embeddings for them."

> "This result indicates that it is easier to train the downstream likelihood model on smaller dictionaries."

> "there is an optimal dictionary size d⋆ for LZW which depends on δ and the size of the training dataset the learner has access to"

> "there are tokenization algorithms which are extremely good at compressing the dataset they were trained on, but on new strings, the tokenizer behaves like a character tokenizer almost everywhere."

> "it does not suffice to think about the dictionary in isolation."

> "Increasing the dictionary size improves performance, albeit subtly slowing down optimization."

> "For each choice of the dictionary size, we average over 5 training runs"

> "All the considered tokenizers have dictionary sizes in the range 31K-51K."

> "The smallest character-level model has 9K parameters"

> "assumes that the underlying Markov chain has every transition occurring with nonzero probability, which is a limitation."

## Methods and evidence
- Data / setting: synthetic binary k-th-order switching and Dirichlet-random Markov sources (k = 1, 2, 4); tiny transformers (thousands of parameters, e.g. 9K/18K) with BPE dictionaries of 10–20 tokens; real-data proxies use tokenizers trained on Wikitext-103 and MLE unigram/k-gram models on GLUE, Rotten Tomatoes, Yelp, Wikitext-103, OpenOrca.
- Baselines: character-level tokenization; LZW, BPE, Unigram, WordPiece; pretrained tokenizers (BERT, TinyLlama, GPT-NeoX-20B, Mixtral-8x7B, Phi-2) vs ByT5 characters.
- Evaluation: test cross-entropy against the known optimum (synthetic); estimated unigram cross-entropy (real data). Fig. 6 averages 5 runs; other figures single hyperparameter-tuned runs or sweeps.
- Artifacts: none stated in the main text.

## Limitations and caveats
- Theory covers unigram models over tokens on Markov sources with all transitions non-zero; transformers themselves are not analysed.
- The practical BPE result is for a sample-split sequential variant, not standard BPE; standard BPE can fail on pathological but typical training sequences (§4.3, Table 1 example).
- Experiments are toy-scale (≤ tens of thousands of params, binary alphabets); the real-data evidence (Table 2, Fig. 7) is k-gram estimation, not LM training — it says nothing about vocabulary-vs-model-size trade-offs at 47M–145M.
- The finite-sample optimal-d* argument (§5.1) is the most relevant to data-constrained regimes, but it is proved for an MLE estimator on LZW, with the transformer case left open.
- Abstract and body agree; no over-claiming found. The abstract's "fail to learn" is softened in the body to "incredibly slow or fail".

## Contradictions and tensions
- [[chung2025exploiting]] builds on this paper's mechanism (bigger dictionaries make tokens closer to i.i.d.) but reports that for English the mechanism saturates by ~24K; beyond that, gains come from frequency skew and rare-tail loss rises — consistent with this paper's rare-token caveat.
- The generalisation result (compression of training data ≠ compression of fresh strings) qualifies any compression-as-proxy claim (Q4). The paper's own framing — a fertility-like quantity controls near-optimality — sits in tension with [[schmidt2024tokenization]] (corpus token count correlates only weakly, and with the wrong sign, with accuracy at 350M) and [[liu2025superbpe]] (the most compressive SuperBPE transition is not the best). The two are compatible if Rajaraman's bound is read as asymptotic for unigram models, and says nothing about finite transformers.
- [[zouhar2023tokenization]] and [[cognetta2024two]]: the Rényi-efficiency debate concerns a different intrinsic metric; Rajaraman cites Zouhar 2023a's LZW tokenizer and its Rényi–BLEU correlation without engaging with the counterexamples.
- [[tao2024scaling]]: the finite-sample optimal-d* argument predicts that data scarcity lowers the optimal vocabulary, which matches Tao's data-limited arm (16K→10K).

## Open questions
- Does the finite-sample d* trade-off have a measurable analogue for transformers trained ~100 epochs on a small corpus (i.e., does repetition shift d* up)?
- Does the dictionary–encoder interaction matter for Metaspace BPE with a layout codec (greedy vs merge-order encoding)?

## Leads for next round
- term: Markov sources and tokenization; LZW tokenizer; sequential/sample-split BPE; H(Q_MLE, P) cross-entropy; digital search tree; encoder–dictionary interaction; unigram models over tokens
- cited: Makkuva et al. 2024 (transformers on Markov chains, unigram local minimum); Edelman et al. 2024 (statistical induction heads); Zouhar et al. 2023a (Rényi efficiency, LZW tokenizer) and 2023b (BPE as greedy approximation of a compression objective); Gallé 2019 (shorter sequences → better MT at equal vocab); Kharitonov et al. 2021 (BPE and memorisation); Rumbelow & Watkins 2023 (glitch tokens / SolidGoldMagikarp)
- follow-up: the NeurIPS 2025 version "An Analysis of Tokenization: Transformers under Markov data" — confirm venue and whether results changed
- author: Nived Rajaraman, Jiantao Jiao (UC Berkeley)
