# schmidt2024tokenization — Tokenization Is More Than Compression

Craig W. Schmidt, Varshini Reddy, Haoran Zhang, Alec Alameddine, Omri Uzan, Yuval Pinter, Chris C. Tanner
EMNLP 2024 (main) · doi:10.18653/v1/2024.emnlp-main.40 · arXiv:2402.18376 (archived text is arXiv v2) · `pdf/schmidt2024tokenization.pdf`

**Tier: T2** — peer-reviewed at EMNLP; large controlled design (18 tokenizer variants × 3 vocab sizes at 350M, plus 1.3B/2.4B checks), pairwise Wilcoxon tests, vocabularies and all 64 models released; but one training seed per configuration, a fixed-token (not fixed-text) budget that confounds corpus token count with data seen, and English multiple-choice evaluation only.
**Relevance: 3** — Q4 directly (fewer tokens ≠ better); Q1 (pre-tokenization, vocab construction, segmentation, initial vocabulary); Q2 (vocab size 32k–49k matters little at 350M).
**Read:** full text (§1–7, Limitations, App. B, D, E, F)

## Summary
Tests the "compression hypothesis" — that BPE works because it minimises the number of tokens — by building PathPiece, a tokenizer whose segmentation is the provably minimum-token path through a byte DAG, with a top-down vocabulary construction that greedily minimises corpus token count (CTC). It then varies all three tokenization stages (pre-tokenization, vocabulary construction, segmentation) across BPE, Unigram, WordPiece, SaGe and PathPiece, training 54 350M MPT decoder-only models (18 variants × vocab 32,768/40,960/49,152) on ~200B Pile tokens each, plus 1.3B/2.4B models for a subset. CTC is not a good predictor: correlation of CTC with average accuracy is +0.241 (weakly, more tokens slightly better), minimum-token PathPiece without pre-tokenization is among the worst, and the top five tokenizers are statistically indistinguishable. Pre-tokenization (spaces as word-boundary constraints) and BPE-initialised vocabularies matter; vocab size over 32k–49k matters little.

## Key points
- [V] Pearson correlation between CTC and average accuracy is 0.241 — weak, and in the direction of *less* compression being slightly better; possibly an inverted-U (§5.3, Table 2, Fig. 3).
- [V] Rényi efficiency (α=1.5–3.5) correlates weakly *negatively* with average accuracy (−0.221 to −0.141), and CTC vs Rényi efficiency (α=2.5) correlates −0.891 (§5.3, Table 2).
- [V] The top five tokenizers — PathPieceL-BPE, Unigram, BPE, BPE-Greedy, WordPiece — are not significantly different (one-sided Wilcoxon over 30 paired scores); SaGe-BPE only barely worse (p=0.047) (§5.2, Fig. 2).
- [V] Best 350M overall average 49.4% (PathPieceL with BPE init, FirstSpace, PathPieceL segmentation); random baseline 32%; PathPieceR with no pre-tokenization 43.2% (Table 1).
- [V] Vocabulary size 32,768 / 40,960 / 49,152 is "not a crucial decision": pairwise R² of per-variant accuracy between sizes 0.750–0.834 (§5.1, Fig. 1).
- [P] Pre-tokenization is the decisive stage for PathPiece: with no pre-tokenization it minimises CTC but produces word-boundary-crossing tokens ("ation is", " to b") and is worst (rank 18); FirstSpace/Space constraints raise CTC and accuracy (§6.1, Fig. 4, Table 3).
- [P] Segmentation should match vocabulary construction for Unigram (likelihood segmentation rank 2 vs Greedy 7 vs PathPieceL 17); BPE works as well with greedy longest-prefix as with merges (ranks 3/4) but poorly with shortest-path segmentation (13) (App. E.1).
- [P] For top-down methods, a BPE-trained initial vocabulary beats Unigram or n-gram initial vocabularies (PathPieceL: p ≤ 0.01) (§6.3).
- [P] Relative tokenizer ranking changes between 350M, 1.3B and 2.4B (crossing lines, single vocab 40,960), consistent with the top group being within noise (§6.4, Fig. 6).
- [P] Digit pre-tokenization (each digit its own token) could not be judged — tasks are not mathematical (only mathqa) (App. E.2).
- [P] RandTrain (random frequency-weighted sampling of the vocabulary from a large initial vocabulary) is a surprisingly competitive baseline: SaGe does not significantly beat it (p=0.0645) (App. F).
- [V] Training compute: 350M runs ~48 h on 32 A100s; total 138,432 GPU-hours (Ethics).

## Verified quotes
> "The Pearson correlation coefficient between CTC and average accuracy was found to be 0.241."

> "We note the strong relationship between compression and Rényi efficiency, as the Pearson correlation of CTC and Rényi efficiency with α=2.5 is −0.891."

> "Rényi Eff and Ave Acc (α=1.5) Rényi Eff and Ave Acc (α=2.0) Rényi Eff and Ave Acc (α=2.5) Rényi Eff and Ave Acc (α=3.0) Rényi Eff and Ave Acc (α=3.5)"

> "−0.221 −0.169 −0.151 −0.144 −0.141"

> "the top five tokenizers, PATH P IECE L-BPE, Unigram, BPE, BPE-Greedy, and WordPiece do not have any other row in Figure 2 significantly different from them."

> "Additionally, SaGe-BPE (rank 6) is only barely worse than PATH P IECE L-BPE (p = 0.047), and should probably be included in the list of competitive tokenizers."

> "The pairwise R2 values for the accuracy of the 32,768 and 40,960 runs was 0.750; between 40,960 and 49,152 it was 0.801; and between 32,768 and 49,152 it was 0.834."

> "This corroborates the effect shown graphically in Figure 1 that vocabulary size is not a crucial decision over this range of sizes."

> "A random baseline for these 10 tasks yields 32%."

> "49.4 48.0 44.8 44.7"

> "46.7 45.5 43.2"

> "The lack of morphological alignment demonstrated in this example is likely more important to downstream model performance than a simple token count."

> "For PATH P IECE L, using a BPE initial vocabulary (1) is statistically better than both Unigram (9) and n-grams (16), with p ≤ 0.01."

> "It is noteworthy from the prevalence of crossing lines in Figure 6 that the relative performance of the tokenizers do vary by model size"

> "With the exception of mathqa, none of our downstream tasks were particularly mathematical in nature."

> "In Figure 20 and Figure 21 SaGe was not significantly better than RandTrain, with a p-value of 0.0645."

> "In total, training required 17,304 hours of p4de usage (138,432 GPU hours)."

> "max_duration: 100000ba # ~200B tokens"

> "Our results suggest compression is not a straightforward explanation of what makes a tokenizer effective."

## Methods and evidence
- Data / setting: Pile (825 GB English) for LM pretraining; tokenizers trained on MiniPile (6 GB). MPT decoder-only, 350M: d_model 1024, 24 layers, 16 heads, ALiBi, seq len 2048, global batch 1024 (~2M tokens), 100k steps ≈ 200B tokens (fixed token budget, so a higher-CTC tokenizer sees less raw text). 1.3B (6 variants) and 2.4B (4 variants) only at vocab 40,960. All vocabularies include the 256 single bytes (byte-level, lossless).
- Baselines: BPE, Unigram, WordPiece (HuggingFace, ByteLevel pre-tok), SaGe 2.0; random baseline 32%; RandTrain vocabulary baseline (App. F).
- Evaluation: 10 lm-evaluation-harness multiple-choice tasks, 5-shot; one-sided Wilcoxon signed-rank on 30 paired scores (3 vocab sizes × 10 tasks); one training seed per configuration.
- Artifacts: PathPiece code (github.com/kensho-technologies/pathpiece), vocabularies and 64 model checkpoints (github.com/kensho-technologies/timtc_vocabs_models).

## Limitations and caveats
- Authors concede: English only; specific tasks/models; three vocab sizes; noise (anomalous 1.3B 100k checkpoint); task selection affects results.
- Not conceded: a single seed per configuration, and the "significance" is over tasks×vocab sizes, not over training runs, so run-to-run variance is not measured.
- Fixed ~200B-token budget: a tokenizer with higher CTC sees fewer bytes of text but gets more compute per byte; the authors note "more tokens allow for additional computations" as a confounder of the CTC analysis, but do not disentangle it.
- The HuggingFace Unigram behaves differently from SentencePiece Unigram (much higher CTC), so "Unigram" results may not transfer to SentencePiece.
- Abstract vs tables: abstract's "we find this hypothesis not to be the case" matches Table 2/Fig. 3 (no negative CTC–accuracy relation); no excess claim found. The "importance of pre-tokenization" claim is shown only for PathPieceR with n-gram init (the authors say it "may be specific to PATH P IECE R").
- Scale: 350M–2.4B params, vocab 32,768–49,152, ~200B tokens single epoch, English natural language multiple-choice. Nothing below 350M, nothing multi-epoch, nothing on code/formal languages; the vocab-size insensitivity is over a narrow 1.5× range.

## Contradictions and tensions
- [[zouhar2023tokenization]]: Rényi efficiency, their proposed predictor, correlates weakly negatively with accuracy here (−0.14 to −0.22) and is nearly collinear with CTC (−0.891) — in LM pretraining with natural tokenizers it does not predict quality.
- [[cognetta2024two]]: complementary — adversarial counterexamples to the same metric; cited here as the only prior exception.
- [[lotz2025beyond]]: agrees that compression is not a sufficient predictor on English tasks and that tokenizer choice has small effects in-language; lotz finds compression *is* the most significant predictor for English multiple-choice at 2.7B (Spearman −0.59), a partial tension with this paper's weak positive CTC–accuracy correlation at 350M.
- Cited-but-not-in-KB tension: Goldman et al. (2024) find CTC correlates with performance; Ali et al. (2024) find it does not — this paper sides with Ali.
- [[dagan2024getting]]: corroborates on code — the no-pre-tokenization ("Identity") tokenizer compresses code ~30% better yet is significantly worse on pass@1, the same shape as PathPiece-with-no-pre-tokenization ranking last here; and vocab 32k→256k has no significant effect, matching the vocab-size insensitivity here.
- [[ali2023tokenizer]]: agrees that intrinsic compression metrics (fertility/parity) are unreliable proxies; both find English vocab size in the ~33k–50k range matters little.
- [[goldman2024unpacking]] (round 2, now read; replaces the cited-but-not-in-KB entry above): Goldman's strong compression–performance correlation (10M–1B) comes from *starving* a BPE tokenizer of training data. That also shrinks V to 1k–3.7k and cuts the text seen at a fixed token budget. Among competent tokenizers (1K-doc vs 1M-doc, +2% length) Goldman's results are non-monotone and within noise. It is consistent with this paper: compression separates broken tokenizers from working ones, not working ones from each other.

## Open questions
- Does the pre-tokenization (word-boundary) effect transfer to code/formal languages, where whitespace and indentation are syntactic (cf. Metaspace + layout tokens)?
- Holding raw text fixed (not token count), does lower CTC help? Under a multi-epoch, data-constrained regime the answer may differ, since compression then trades against repetition count.

## Leads for next round
- term: "corpus token count (CTC)", "PathPiece", "segmentation vs vocabulary construction", "FirstSpace pre-tokenization", "SaGe", "RandTrain", "greedy longest-prefix segmentation"
- cited: Goldman et al. (2024) "Unpacking tokenization: evaluating text compression and its correlation with model performance"; Ali et al. (2024) "Tokenizer choice for LLM training: negligible or crucial?" (Findings NAACL 2024); Gallé (2019); Uzan et al. (2024) "Greed is all you need" (segmentation/inference); Gow-Smith et al. (2022) "Improving tokenisation by alternative treatment of spaces"; Bostrom & Durrett (2020) "BPE is suboptimal for LM pretraining"; Chizhov et al. (2024) "BPE gets picky"; Lian et al. (2024) Scaffold-BPE; Bauwens & Delobelle (2024) BPE-knockout
- author: Yuval Pinter (BGU), Craig W. Schmidt (Kensho)
