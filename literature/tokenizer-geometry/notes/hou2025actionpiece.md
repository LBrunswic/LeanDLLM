# hou2025actionpiece — ActionPiece: Contextually Tokenizing Action Sequences for Generative Recommendation

Yupeng Hou, Jianmo Ni, Zhankui He, Noveen Sachdeva, Wang-Cheng Kang, Ed H. Chi, Julian McAuley, Derek Zhiyuan Cheng (UC San Diego; Google DeepMind)
ICML 2025 (PMLR 267), per the PDF front matter · arXiv:2502.13581v3 · `pdf/hou2025actionpiece.pdf`. The KB record lists it as an arXiv preprint; the archived v3 carries the ICML 2025 proceedings footer.

**Tier: T2** — peer-reviewed at ICML 2025. Code is released (google-deepmind/action_piece), the main table reports mean ± sd over 5 seeds, and the ablations isolate each component (context-aware merging, weighted counting, set permutation regularisation in training and inference, a vocabulary-size control on the baseline). Against it: ablation cells are single numbers with no variance; six baselines' Sports/Beauty numbers are copied from earlier papers rather than re-run; ActionPiece alone gets inference-time ensembling (q = 5) and a tuned vocabulary; and there is no independent replication in the KB.
**Relevance: 3** — Q7 (BPE-style vocabulary construction over **unordered sets**, with permutation regularisation) is the closest published analogue to tokenising a set-valued context like SCMD's BASE. It also bears on Q1 (deterministic segmentation leaves ~43% of the vocabulary unused in training) and Q3 (a merged input vocabulary with raw output labels, at 4–13M non-embedding parameters over ≤200 epochs).
**Read:** full text (§1–5, App. A–H incl. hyperparameter table)

## Summary
In generative recommendation each item is a set of discrete features (here 4 OPQ codes of 256 values plus an identification code), and a user history is a time-ordered *sequence of sets*. ActionPiece builds a BPE-like vocabulary over this structure. Initial tokens are single features. Each iteration counts weighted co-occurrences of token pairs, both *within* one set and *across adjacent* sets, and merges the top pair. The weights are the probability that two tokens end up adjacent if every set is randomly permuted and the sequence flattened: 2/|A| within a set, 1/(|A_i|·|A_{i+1}|) across sets. Cross-set merges live in "intermediate nodes" of a linked list. At segmentation time, **set permutation regularisation (SPR)** randomly permutes each set, concatenates, and applies ordinary BPE merges. This gives a different but semantically equivalent segmentation each epoch (augmentation) and several at inference (ensemble, q = 5). With a 4-layer T5-style encoder-decoder (4.46M or 13.11M non-embedding parameters) and a 40k vocabulary, it beats the best baseline on NDCG@10 by 6.00–12.82% on three Amazon datasets. The ablations show most of the gain comes from SPR during training. The "context-aware" cross-set merges contribute little.

## Key points
- [V] Structure: an action is an unordered feature set and a history is an *ordered* sequence of such sets. Two co-occurrence types are counted: within one set, and between adjacent sets (§3.1, §3.2.1).
- [V] **How merges are counted:** within a set each pair gets weight 2/|A_k|; across adjacent sets each pair gets 1/(|A_k|·|A_{k+1}|). The weights are the expected adjacency probability after random permutation and flattening, so every adjacent position in the flattened sequence carries total weight 1 (Alg. 2, Eq. 1–2, Fig. 2).
- [V] **SPR:** permute each set at random, concatenate, and segment with standard BPE merge priorities. It is re-applied **every training epoch** and q times at inference, averaging the item scores (§3.2.2, §3.3, Alg. 4).
- [V] Token utilisation during training: naive deterministic segmentation uses 56.89% of the vocabulary; SPR reaches 87.01% after epoch 1 and 95.33% by epoch 5 (§4.4.2, Fig. 5, App. E.1).
- [V] Ablation, NDCG@10 (Sports / Beauty / CDs). Full ActionPiece (40k): 0.0264 / 0.0424 / 0.0451. w/o tokenization (raw features): 0.0215 / 0.0389 / 0.0346. **w/o context-aware** (within-set merges only): 0.0258 / 0.0416 / 0.0429. w/o weighted counting: 0.0257 / 0.0412 / 0.0435 (Table 5).
- [V] SPR ablation, NDCG@10 (Sports / Beauty / CDs). SPR only at inference (naive training): 0.0192 / 0.0316 / 0.0329. SPR only in training (naive inference): 0.0244 / 0.0387 / 0.0422. TIGER + SPR: 0.0202 / 0.0330 / 0.0351 (Table 5).
- [P] Reading the ablation [d]: removing *training-time* SPR costs 27% on Sports (0.0264 → 0.0192) and 25% on Beauty. Removing cross-set ("context-aware") merges costs 2.3% / 1.9% / 4.9%. The Beauty drop (0.0008) is inside the main table's seed sd for that cell (± 0.0011, Table 4). **The paper's titular mechanism, context-aware merging, is the weakest component. Per-epoch stochastic segmentation of the set is the strongest.**
- [V] SPR on a context-independent tokenizer (TIGER) does not help (0.0202 vs 0.0225 on Sports). The authors' explanation is that it does not change token frequencies there, it only scrambles the order within semantic IDs (§4.3).
- [V] Vocabulary sizes tried: {N/A, 5k, 10k, 20k, 30k, 40k}. Larger is better on NDCG@10 and gives shorter normalised sequences, up to the 40k maximum tried (§4.4.1, Fig. 4). Default 40,000 on all datasets (Table 7).
- [V] Vocabulary-size control on TIGER (semantic-ID vocab 192 / 768 / 1k / 49k / 66k): no size matches ActionPiece. The large variants (49k, 66k) are *worse* than TIGER-1k (Sports 0.0162 / 0.0194 vs 0.0225) (Table 5 group 1).
- [V] **Output side is not merged.** The decoder is trained on the original item features as labels, with no augmentation or merging, so the 40k merged vocabulary acts on the *input* (history) side (App. H). [P] §3.3.1 says both input and target are tokenized. App. H is the more specific statement, and the two are not reconciled in the text.
- [V] Model: T5-style encoder-decoder, 4+4 layers, 6 heads × 64. d_model 128 / d_ff 1024 gives 4.46M non-embedding parameters (Sports, Beauty); d_model 256 / d_ff 2048 gives 13.11M (CDs). Up to 200 epochs with early-stop patience 20, batch 256 (App. H, Table 7). [d] A 40k × 128 input table is 5.12M parameters, larger than the 4.46M body.
- [V] Data: Sports 35,598 users / 18,357 items / 260,739 actions, Beauty 22,363 / 12,101 / 176,139, CDs 75,258 / 64,443 / 1,022,334. Mean history 8.32–14.58 actions, truncated at 20 (Table 3, App. F).
- [V] Main result: +6.00% to +12.82% NDCG@10 over the best baseline; Sports N@10 0.0264 ± 0.0003 (+12.82%). 5 seeds (§4.2, Table 4).
- [P] Headline vs table: the abstract states no number, and the 6.00–12.82% in §4.2 matches Table 4's NDCG@10 column. The title and abstract credit *context-aware* tokenisation, while Table 5 attributes most of the gain to SPR. That is a framing gap, not a numeric overclaim (`claims_exceed_evidence=false`).

## Verified quotes
> "Proceedings of the 42 nd International Conference on Machine Learning, Vancouver, Canada. PMLR 267, 2025."

> "There are two types of token co-occurrence within a sequence of sets: (1) two tokens exist within the same set, or (2) two tokens exist in adjacent sets in the sequence."

> "we relate sequences of token sets to token sequences by randomly permuting the tokens within each set and flattening them into a single token sequence."

> "count(ci , cj ) ← count(ci , cj ) + 2/|Ak | # Weight of tokens within a single set (Equation (1))"

> "count(ci , cj ) ← count(ci , cj ) + 1/(|Ak | × |Ak+1 |) # Weight of tokens from two adjacent sets (Equation (2))"

> "we generate a random permutation of each set and treat it as a one-dimensional sequence."

> "This sequence can then be segmented using traditional BPE segmentation methods"

> "During training, we tokenize the action sequence using the set permutation regularization described in Section 3.2.2 in each epoch."

> "naive segmentation uses only 56.89% of tokens for model training"

> "token utilization rate of 87.01% after the first training epoch"

> "from 56.89% to 95.33% by the 5th epoch"

> "SPR effectively prevents the features of a single action from being consistently merged into the most compressed (high-level) tokens."

> "(2.2) w/o context-aware, which only considers co-occurrences and merges tokens within each action during vocabulary construction and segmentation"

> "0.0215 0.0258 0.0257"

> "0.0389 0.0416 0.0412"

> "0.0346 0.0429 0.0435"

> "0.0192 0.0244 0.0202"

> "0.0316 0.0387 0.0330"

> "0.0329 0.0422 0.0351"

> "ActionPiece (40k) 0.0264 0.0424 0.0451"

> "0.0231 0.0220 0.0225 0.0162 0.0194"

> "(1.1) TIGER - 192 (4 × 48) (1.2) TIGER - 768 (3 × 28 ) (1.3) TIGER - 1k (4 × 28 ) (1.4) TIGER-49k (6 × 213 ) (1.5) TIGER-66k (4 × 214 )"

> "all TIGER variants perform worse than ActionPiece, and in some cases, even worse than the original TIGER with 1,024 tokens."

> "The results indicate that SPR alone is insufficient to improve the GR model."

> "with vocabulary sizes in {N/A, 5k, 10k, 20k, 30k, 40k},"

> "increasing the vocabulary size improves recommendation performance and reduces the tokenized sequence length."

> "During training, we use the original item features as labels, without any augmentation or token merging."

> "This results in a total of 4.46M non-embedding parameters."

> "leading to 13.11M non-embedding parameters."

> "We use four layers for both the encoder and decoder. The multi-head attention module has six heads, each with a dimension of 64."

> "We train the GR models from scratch for up to 200 epochs, using early stopping if the model does not achieve a better NDCG@10 on the validation set for 20 consecutive epochs."

> "0.005 10,000 0.1 0.15 40,000 5 50 4 128 1,024 6 64 adamw cosine 256 200 20"

> "Sports Beauty CDs 35,598 22,363 75,258 18,357 12,101 64,443 260,739 176,139 1,022,334 8.32 8.87 14.58"

> "truncate action sequences to a maximum length of 20"

> "quantize the sentence embeddings into 4 codes for all other methods to ensure a fair comparison. The codebook size is 256 for each digit of code."

> "For generative methods HSTU and ActionPiece, we also include an additional identification code to prevent conflicts."

> "Each model is trained on a single 40G NVIDIA A100 GPU."

> "random seeds {2024, 2025, 2026, 2027, 2028}"

> "It surpasses the best-performing baseline method by 6.00% to 12.82%."

> "0.0264 ± 0.0003 +12.82%"

> "0.0424 ± 0.0011"

> "We run the experiments with five random seeds and report the average metrics."

> "The results of BERT4Rec, SASRec, FDSA, S3 -Rec, TIGER, and LMIndexer on the “Sports” and “Beauty” benchmarks are taken directly from existing papers"

> "ensembling more tokenized sequences improves ActionPiece’s recommendation performance. However, the performance gains slow down as q increases to 5 and 7."

## Methods and evidence
- Data / setting: Amazon Reviews 2014 categories Sports, Beauty and CDs, with leave-last-out evaluation (last item test, second-last validation). Item features come from sentence-t5-base embeddings of concatenated metadata, quantised by OPQ to 4 codes × 256 plus an identification code. Task: next-item generation by beam search (beam 50).
- Baselines: ID-based (BERT4Rec, SASRec), feature + ID (FDSA, S³-Rec, VQ-Rec), and generative (P5-CID, TIGER, LMIndexer, HSTU, SPM-SID). P5-CID, TIGER and SPM-SID share ActionPiece's architecture and differ only in tokenization. Six baselines' Sports/Beauty numbers are taken from prior papers.
- Evaluation: Recall@5/10 and NDCG@5/10. The main table reports mean ± sd over 5 seeds (2024–2028). Ablation and analysis figures show single values, with no variance given.
- Artifacts: code at github.com/google-deepmind/action_piece. Trained on a single A100 40G.

## Limitations and caveats
- Not conceded: the ablation (Table 5) reports no variance. The "w/o context-aware" gap on Beauty (0.0008) is smaller than that cell's 5-seed sd in Table 4 (0.0011), so the paper's central novelty is not shown to matter on that dataset.
- Not conceded: ActionPiece gets inference-time ensembling (q = 5) and a tuned vocabulary, while copied baselines get neither. The "SPR only in training" row (0.0244 on Sports) is the fairer single-pass comparison against TIGER's 0.0225.
- Not conceded: whether the target side is tokenized is stated inconsistently (§3.3.1 vs App. H). This matters for reading the vocabulary-size results as input-side or output-side evidence.
- Scale: 4.46M / 13.11M non-embedding parameters, 40k vocabulary, ≤ 200 epochs over 0.18–1.02M actions, autoregressive encoder-decoder, sequences ≤ 20 items × 5 features. **Model size and epoch count sit closer to the regime than most LM tokenizer papers do**, but the domain (recommendation), objective (AR next-item) and unit type (quantised embedding codes) are all different.

## Contradictions and tensions
- [[provilkov2020bpe]] — extends it. SPR is BPE-dropout's cousin for sets: stochastic segmentation of a fixed merge table, applied every epoch. Here it is the *largest* single contributor (−27% without it on Sports) in a small-data, many-epoch (≤200) regime, which is the regime the KB's synthesis marked as untested for stochastic segmentation (Q1.6). Unlike BPE-dropout (p = 0 at inference), ActionPiece also samples at inference and ensembles, for a smaller extra gain (0.0244 → 0.0264). Mirror entry appended to provilkov2020bpe.
- [[huang2025over]] — consistent, from a third domain. The merged 40k vocabulary is applied to the input, while labels stay raw features (App. H). A larger input vocabulary helps monotonically up to 40k at 4.46M non-embedding parameters (Fig. 4). Enlarging the *semantic-ID* vocabulary (which TIGER emits) to 49k/66k hurts (Table 5). This is the same input-helps / output-hurts-small-models asymmetry, though the TIGER arm is confounded by ID length. Mirror entry appended to huang2025over.
- [[gowda2020finding]] / [[tao2024scaling]] — apparent tension, resolved by the same asymmetry. Small data favours small V there, yet here larger V (up to 40k over ~0.2–1M actions) is monotonically better. The difference is that ActionPiece's vocabulary is input-side only.
- [[land2024fishing]] / [[sun2026litetoken]] — consistent, with a measured number. Deterministic segmentation leaves 43% of a 40k vocabulary unused in training (56.89% utilisation), the "vocabulary rows the model never sees" problem those notes describe for LMs. Stochastic segmentation is shown to repair it (95.33% by epoch 5).
- [[references:zaheer2017deepsets]] / [[references:lee2019settransformer]] — different route to set structure. SCMD gets invariance *architecturally* (independent per-premise encoding, attention without slot positions). ActionPiece gets it *through data*, by permuting sets and averaging over segmentations. The two are complementary, not competing.
- [[yunis2023subwords]] (this round) — opposite stance on nested units. SaS deletes intermediate subwords to avoid probability-mass competition. ActionPiece's SPR deliberately *exposes* both high-level and low-level tokens for one action (App. E.1), and gains from it on the input side.

## Open questions
- How much of SPR's gain is augmentation (more distinct training sequences over 200 epochs) and how much is utilisation (more rows trained)? The paper shows both move together but never separates them.
- Would ActionPiece's merged vocabulary help on the *output* side, or does it have to stay input-only, as huang2025over would predict for small models?
- **Mapping onto SCMD's BASE (derived, not measured):**
  - *Nesting is inverted.* ActionPiece tokenises an **ordered sequence of unordered sets**. BASE is an **unordered set of ordered sequences**: K premise statements, each a Lean token string, encoded independently as `(B·K, Lp)` slots with no slot positions, with slot order and slot names randomised per epoch.
  - *Cross-set merges do not transfer.* ActionPiece's "context-aware" merges rely on **adjacency between sets**, which a set of premises does not have. They would produce tokens spanning two premises, which breaks SCMD's per-premise independent encoding. Their measured value is also small (−1.9 to −4.9%).
  - *Within-set merges are just BPE inside a premise.* Within-set merging over a premise's own tokens is ordinary BPE over an ordered string, since a premise statement is not a set.
  - *What transfers is SPR.* When a unit has several equally valid linearisations, sampling one per epoch (augmentation) and several at inference (ensemble) was the largest single effect here. SCMD already does the *slot-level* version (per-epoch slot reshuffle). Because the encoder is permutation-invariant by construction, that reshuffle changes nothing the encoder sees; it matters only for pointer targets. The untested analogue is *within* the Lean text, wherever order is semantically free: `simp only [l₁, …, lₙ]` lemma lists in gold proofs, commutative hypothesis groups, and interchangeable `have` blocks. There, a permutation-regularised segmentation or rendering would be a free augmentation over ~100 epochs.
  - *Token utilisation is worth checking.* At a ~2k vocabulary most rows will be used anyway, but the 56.89% figure says to check.
- For the regime: at 4–13M non-embedding parameters trained ≤200 epochs, the paper supports two moves for a 50–100M, ~2k-vocab de Bruijn Lean action model. (1) Treat BASE's set structure *architecturally*, as SCMD already does, and do not mint tokens across premises. (2) Use stochastic, semantics-preserving re-segmentation or re-ordering of the order-free parts of the text each epoch, because a deterministic tokenizer under heavy repetition leaves vocabulary rows untrained and gives the model one fixed view per example. Both are **extrapolations**. The domain is recommendation with quantised embedding codes, the objective is AR next-item rather than masked diffusion, and the vocabulary is 20× larger on the input side only. The model size and epoch count, though, are the closest to the regime among this round's action-vocabulary papers.

## Leads for next round
- term: sequence of sets; set permutation regularization; semantic IDs; context-aware tokenization; token utilization rate; normalized sequence length (NSL).
- cited: Singh et al. 2024, *SPM-SID* (SentencePiece over semantic IDs, the strongest baseline). Rajput et al. 2023, *TIGER* (RQ-VAE semantic IDs). Zhang et al. 2024 (cited for the difficulty of scaling vocabulary in generative recommendation). Zouhar et al. 2023 (formal BPE with linked lists, already in the KB as a different paper). Kudo 2018 (subword regularisation, the Unigram-sampling analogue of SPR).
- author: Yupeng Hou, Julian McAuley (UCSD); Derek Zhiyuan Cheng, Jianmo Ni (Google DeepMind). The authors name "sequential decision-making" as a target domain for future work (§5).
