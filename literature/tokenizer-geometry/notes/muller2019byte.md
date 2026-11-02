# muller2019byte — Byte-Pair Encoding for Text-to-SQL Generation

Samuel Müller, Andreas Vlachos (University of Cambridge)
arXiv 2019 (preprint, v2 16 Nov 2019) · arXiv:1910.08962 · `pdf/muller2019byte.pdf`. Code: github.com/SamuelGabriel/sqlbpe (stated, not checked).

**Tier: T4** — an unreviewed preprint with no citations in the KB metadata. Every comparison is a **single run** of a ~100-unit BiLSTM on datasets of 877–5,280 questions, with no variance. **Its headline claim is not supported by its own table**: "five out of six" improvements needs a separately tuned configuration that is reported only in the prose, and one of the "improvements" is +0.05 points. **The paper's first contribution, the BPE stopping criterion, is never ablated** against fixed-k BPE. Its own Tables 2–3 show that the BPE gains come from *seen* query structures, while unseen ones get worse, which cuts against the abstract's "generalize better". Code is released, and the AST-sibling constraint is a concrete, reusable idea, so the paper serves as a lead rather than as evidence.
**Relevance: 2** — Q7 (BPE over *whole tokens*, i.e. macro-action discovery on a 177-symbol base vocabulary) and Q6 (grammar-constrained merges). It is the only paper in the KB that measures syntax-aligned merges against unconstrained ones on a split that holds out *structures*. The scale is far below the regime.
**Read:** full text (§1–8, Tables 1–3)

## Summary
The paper applies BPE to text-to-SQL targets at the **token level**: each SQL token is a base symbol, so merges create multi-token "macro" units. Anonymised Advising has only 177 unique tokens. Two changes are proposed. (1) A stopping criterion replaces the merge count k. Merging stops once r=20 steps have been rejected because they would leave some validation token occurring fewer than m times (m=100, or 300 for Advising) in training. (2) AST BPE only counts a pair when the concatenation is a run of neighbouring sibling nodes in the SQL AST. An attentive BiLSTM seq2seq is trained on Advising, ATIS and GeoQuery under a question split (target queries shared across train and test) and a query split (each query in one split only). BPE shortens targets and cuts training time. Accuracy moves little on the question splits. On the query splits, **plain BPE collapses** (ATIS 25.94 → 6.05; GeoQuery 47.25 → 39.01), while **AST BPE stays near or slightly above no-BPE** (24.50; 50.00). Breakdowns show that BPE of either kind helps seen query structures and does not help unseen ones.

## Key points
- [V] **BPE over whole tokens, not characters:** the base symbols are SQL tokens, because the vocabulary is tiny (177 unique tokens in anonymised Advising) (§3). Merges therefore build **macro-tokens**, multi-symbol chunks predicted in one step.
- [V] **Why small data breaks fixed-k BPE:** if token a is always followed by b in training, merging (a,b) removes a entirely, so a test sequence needing a alone cannot be generated (§4).
- [V] **Stopping criterion:** stop after r rejected steps, where a step is rejected if it would leave a validation token with fewer than m training occurrences. Settings: r=20; m=100 for all datasets, 300 for Advising (§4, §7).
- [V] **The criterion is not ablated.** The only support is that "preliminary experiments" showed fixed k could not share settings across datasets (§4). No fixed-k arm appears in any table, and both BPE arms use the criterion. Its effect relative to plain BPE with a tuned k is **unmeasured**.
- [V] **AST BPE:** a pair counts only if it forms neighbouring sibling AST nodes. The motivation is that on small data "vanilla BPE for example encodes closing parentheses and following keywords as BPE tokens" (§5).
- [V] **Question split (Table 1; attentive seq2seq: no-BPE / BPE / AST BPE):** Advising 89.01 / 88.13 / 87.61; ATIS 56.60 / 57.05 / 56.38; GeoQuery 70.25 / 70.61 / 72.40. The column mapping is reconstructed from a garbled extraction and corroborated by the prose (GeoQuery AST +2 points; Advising not improved).
- [V] **Query split (held-out structures):** Advising 3.66 / 3.06 / 3.71; **ATIS 25.94 / 6.05 / 24.50**; **GeoQuery 47.25 / 39.01 / 50.00** (Table 1). **Unconstrained token-BPE loses 8–20 points on unseen queries. AST-constrained BPE loses nothing that matters (−1.44 to +2.75) and beats plain BPE by 11–18 points.**
- [V] **The gains are memorisation of seen structure.** GeoQuery question split, no-BPE vs AST BPE: seen queries 84.26 → 88.43, **unseen 22.22 → 17.46**; seen queries are 77% of the test set (Table 2). ATIS query split, no-BPE / BPE / AST BPE: unseen patterns 25.90 / **1.20** / 24.70, seen patterns 23.20 / 11.05 / 25.41 (Table 3).
- [V] **Compression:** AST BPE shortens Advising training targets by >44%. Training time halves on several cells (e.g. GeoQuery question split 1h36m → 31m5s with AST BPE) (§7, Table 1).
- [V] **Headline count:** the abstract's "five out of six" does not follow from Table 1, where only 4 of 6 cells improve over attentive no-BPE, one of them by +0.05 (Advising query split 3.66 → 3.71). The fifth is a separate m=1, r=1 configuration on Advising's question split (90.40%), described only in prose, which "reduce[s] the whole task to a classification task" (§7).
- [V] Model: BiLSTM encoder with hidden size 100, 100-dim embeddings, dropout 0.5, beam 3, early stopping with 50-epoch patience, a single Tesla M60 (§7).

## Verified quotes
> "we apply BPE on tokens, since the vocabulary of SQL queries is quite restricted (ignoring named entities); e.g. the anonymized Advsising dataset contains only 177 unique tokens."

> "If k on the other hand is set too high, there is a risk that our model is unable to predict some combinations of tokens."

> "Since all occurrences of a are followed by b, applying a BPE step will remove a completely from the dataset."

> "We keep track of all tokens present in the training and the validation set as we apply consecutive BPE steps and stop as soon as we took r steps that leave tokens in the validation set that can't be found in the training set no more."

> "The second parameter m is the minimum number of occurrences in the training set for each token in the validation set."

> "We were able to use the same settings for these new parameters on many different datasets and tasks with competitive results, which preliminary experiments showed not to be possible with a fixed number of steps k."

> "In the AST BPE setup the PairCounter in Algorithm 1 only considers a and b as neighbors if the sequence built by concatenating the two represents a set of neighboring sibling AST nodes."

> "On small datasets like GeoQuery on the other hand, we could see that vanilla BPE for example encodes closing parentheses and following keywords as BPE tokens."

> "For all experiments the retention steps parameter r was set to 20 and the minimum frequency in the training set m was set to 100 for all datasets, besides Advsising for which it was set to 300."

> "All models use bidirectional LSTMs for encoding, with a hidden state size of 100."

> "We employed early stopping guided by the validation set and a retention period of 50 epochs."

> "We evaluate on the Advsising dataset, which counts 4570 questions"

> "an air traffic related dataset of 5280 questions"

> "a dataset regarding the geography of the United States of America of 877 questions."

> "79.93%9h12m 3m43s 89.01%6h8m 4m36s 88.13%3h56m 2m18s 87.61%3h19m 3m34s"

> "51.68%28h20m 5m47s 56.60%22h40m 6m29s 57.05%11h51m 4m16s 56.38%12h31m 4m25s"

> "59.14%1h11m 1m47s 70.25%1h36m 1m1s 70.61%24m18s 1m45s 72.40%31m5s 1m46s"

> "0.00%3h43m 8m38s 3.66%4h27m 11m38s 3.06%3h45m 6m24s 3.71%5h1m 6m28s"

> "8.65% 6h31m 4m44s 25.94%11h16m 5m51s 6.05% 2h41m 2m36s 24.50%4h35m 3m43s"

> "GeoQuery 0.00% 1h58m 0m25s 47.25%2h43m 1m36s 39.01%1h21m 0m24s 50.00%1h24m 0m28s"

> "On GeoQuery, the AST BPE model outperforms the attentive sequence-to-sequence model by over 2% in absolute accuracy"

> "Advsising is the only dataset on which we could not improve performance with BPE."

> "a BPE encoding with a minimum count m of 1 and 1 retention step r can reduce the whole task to a classification task. BPE with these setting achieves an accuracy of 90.40%"

> "Seen queries 84.26% 88.43% Unseen queries 22.22% 17.46%"

> "Table 2 shows that for the GeoQuery task AST BPE did actually not improve accuracy on unseen queries, but instead improved the accuracy on seen queries, which make up 77% of the test set."

> "Unseen Patterns 25.90% 1.20% 24.70% Seen Patterns 23.20% 11.05% 25.41%"

> "Only for ATIS the BPE models did not improve accuracy, but training time could be more than halved at an absolute accuracy loss of less than 1.5% with AST BPE."

> "For Advsising, the training time did not improve, even though AST BPE reduces the average query length in the training set by over 44%"

> "Each pattern in ATIS only appears in 7 queries on average."

> "We improved the accuracy of a strong attentive seq2seq baseline on five out of six English text-to-SQL tasks while reducing training time by more than 50% on four of them due to the shortened targets."

> "We showed that AST BPE is especially helpful for datasets split by query, which require the model to generalize to previously unseen queries and query structures."

## Methods and evidence
- Data / setting: Advising (4,570 questions), ATIS (5,280), GeoQuery (877), all anonymised, English. Question split and query split. Targets are SQL token sequences. BPE is fit on train+validation targets and applied to test.
- Baselines: seq2seq without attention; attentive seq2seq without BPE (the real baseline); published FD&K, D&L seq2tree and Iyer et al. numbers from Finegan-Dollak et al. 2018.
- Evaluation: exact-match query accuracy on test; training and inference wall time. One run per cell, no variance. Test-set sizes are not stated, but GeoQuery's is at most a few hundred queries, so a 2-point difference is a handful of examples.
- Artifacts: code on GitHub (stated).

## Limitations and caveats
- Conceded: plain BPE did not help ATIS, attributed to ATIS's many rare patterns. BPE helps seen structures more than unseen ones (Tables 2–3).
- Not conceded: **the stopping criterion, the paper's first contribution, has no ablation.** Nothing shows it beats a tuned fixed k, or that r and m are insensitive.
- Not conceded: **claims exceed evidence.** "Five out of six" requires counting a +0.05-point cell and a separately configured result outside the table. "Generalize better" holds only *relative to plain BPE*. Against no-BPE, AST BPE does not improve unseen-structure accuracy (Tables 2–3). The conclusion's "especially helpful for datasets split by query" rests on +2.75 (GeoQuery), +0.05 (Advising) and −1.44 (ATIS).
- Not conceded: single runs on test sets of a few hundred items; no significance tests.
- Scale validated: ~100-unit BiLSTM, <6k training questions, base vocabulary ~10²–10³ SQL tokens, many epochs with early stopping. Not a Transformer, not LM pre-training, not a formal-proof language.

## Contradictions and tensions
- [[gowda2020finding]]: the stopping rule is a minimum-count condition, requiring every validation token to occur ≥m=100 times in training. It is structurally a sibling of Gowda's "largest V such that ≥95% of types occur ≥100 times" (also 100, also a small-data rule), reached independently in a different task. Gowda's rule is validated against BLEU; Müller's is not validated at all. Mirrored in gowda's Contradictions section; Gowda's tier is unaffected.
- [[sun2026litetoken]], [[land2024fishing]]: Müller's failure case, where merging (a,b) erases a from training, is the small-data extreme of the "merge residue" and under-trained-token problems. At scale, a becomes a rarely-emitted residue; with 877 questions it vanishes outright.
- [[chirkova2023codebpe]]: consistent at a very different scale. At 140M on code, merges that cross syntactic boundaries hurt generation. Here, merges that ignore the AST ("closing parentheses and following keywords") destroy generation of unseen query structures, and AST-aligned merges do not.
- [[schmidt2024tokenization]], [[dagan2024getting]] (compression is not the objective): the same shape. Plain BPE compresses as well as AST BPE, yet collapses on held-out structures. How a merge relates to the grammar matters more than how much it compresses.
- **Plan row C3 ("Whether merges restricted to AST siblings beat plain BPE on small data"): yes against plain BPE, no against no-BPE, on weak evidence.** On held-out query structures, AST-sibling merges beat unconstrained token-BPE by 11–18 points (ATIS 24.50 vs 6.05; GeoQuery 50.00 vs 39.01) and roughly tie with no BPE (−1.44 to +2.75), while keeping the length savings. On seen structures all three are within ~2 points. Single runs, ~100-unit LSTMs, <6k examples, and the stopping criterion is never ablated. Our view changes only in direction: if SCMD ever learns macro-tokens, constrain merges to syntactic siblings and test on structure-held-out splits. No effect size transfers.

## Open questions
- Does the stopping criterion beat fixed-k BPE at a tuned k, and how sensitive is it to r and m?
- Does AST-constrained merging retain its advantage over plain merging at Transformer scale and with more data? The authors predict it vanishes on large data because vanilla BPE then aligns with the AST unaided.
- Would a sibling constraint on *tactic-level* merges (macro-tactics) behave the same way on a structure-held-out split?
- **For the regime:** the transferable lesson concerns **macro-actions over a small closed vocabulary**, which is Q7 exactly. Unconstrained BPE over whole symbols memorises frequent structures and loses 8–20 points on held-out structures. Restricting merges to grammatical siblings keeps the sequence-length savings at no cost to held-out accuracy. For a ~2k-vocabulary Lean action model this suggests two things. Any learned multi-symbol units (tactic idioms, `simp only [...]` frames, binder-plus-index chunks) should be merged only within one syntactic constituent. And they should be judged on a split that holds out *proof structures* (SCMD's `file` / `novel_premises` splits), never on a split whose structures repeat. This is an **extrapolation** from a ~100-unit LSTM on <6k SQL queries with single runs. Nothing here is at comparable scale, and the stopping rule should not be adopted on this evidence (compare Gowda's validated count rule instead).

## Leads for next round
- term: AST BPE; syntax-aware BPE; grammar-constrained subword merges; tree BPE / TreePiece (`wang2023treepiece`, deferred in the plan); code idiom mining; macro-actions / action abstraction; query split vs question split (compositional generalisation).
- cited: Finegan-Dollak et al. 2018 (improving text-to-SQL evaluation; query split); Dong & Lapata 2018 (coarse-to-fine decoding with sketches); Iyer et al. 2017 (neural semantic parser from user feedback); Jia & Liang 2016 (data recombination).
- author: Andreas Vlachos (Cambridge; semantic parsing).
