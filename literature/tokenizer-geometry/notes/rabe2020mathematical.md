# rabe2020mathematical — Mathematical Reasoning via Self-supervised Skip-tree Training

Markus N. Rabe, Dennis Lee, Kshitij Bansal, Christian Szegedy (Google Research)
ICLR 2021 (venue per KB/OpenAlex metadata) · arXiv:2006.04757 · `pdf/rabe2020mathematical.pdf`. **The archived copy is arXiv v3 (12 Aug 2020), headed "Preprint. Under review."** arXiv carries only v1–v3. I could not retrieve the ICLR camera-ready (OpenReview returned a browser-verification wall), so every number below is from the pre-review v3 and may differ from the published version.

**Tier: T2** — peer-reviewed venue (ICLR 2021 per metadata). The design is concrete: one architecture, seven training-task variants, fixed hyperparameters, four held-out task families built from HOList *validation* theorems, and a prover-based truth check. Against it: **one training run per arm, no variance**; the evaluation tasks are *subtree-shaped* by construction, which favours the skip-tree arms over the span arms; the tokenizer is not described and the parameter count is not stated; I read the pre-review version. No independent replication in this KB.
**Relevance: 3** — the closest formal-term setting in the KB to the regime: a **~15M [d]** encoder-decoder with a **1,200-token vocabulary** trained on S-expression HOL terms with a denoising (masked-subexpression) objective. Q6 (tokenizing a formal term language; variable representation), Q5 (masking unit and span length for a small-V formal model), Q8(a) (named variables produce α-equivalent duplicates).
**Read:** full text (§1–7, App. A–D)

## Summary
The paper trains a small Transformer encoder-decoder on every theorem statement and intermediate proof goal of HOList's core and complex libraries (HOL Light; ~360K statements from ~10K training theorems). Terms are serialised as fully type-annotated S-expressions with **named** variables. The "skip-tree" task parses a term, replaces one subexpression by a single `<PREDICT>` token for the decoder to generate, and additionally hides k=2 other subexpressions (every occurrence) under `<MASK>`. Each statement yields n=100 distinct examples. It is compared with "skip-sequence" (T5-style prediction of a random contiguous token span of three length caps), with no-`<MASK>`, and with n=20. Evaluation is exact match (beam 8), with no fine-tuning, on four out-of-distribution tasks built from validation theorems: type inference, hard type inference, missing assumptions and missing equality sides. Skip-tree arms reach 96% / 90–94% / 38–41% / 41–47%. Skip-sequence arms reach at best 77% / 6% / 3% / 3.5%, because their predictions rarely parse and they cannot find the end of the expression. Predictions that miss the ground truth are often still provable. Many are used as premises by the DeepHOL prover, although some are α-equivalent variants of existing theorems.

## Key points
- [V] **Representation:** fully type-annotated S-expressions with **named variables**: `(v bool x)` is a variable named x, `(a f x)` application, `(c type name)` constant, `(l (v type x) body)` λ-binder. Type variables are numbered (`?0`, `?1`), and HOL numerals are binary chains (`NUMERAL`, `BIT0`, `BIT1`, `_0`) (§3, §5, App. D). The authors call it "very verbose" (§3).
- [P] **Tokenizer:** not described. Figure 2 and App. D show word-level units: each parenthesis, constructor tag (`a c v l fun`), type name, constant name and variable name is one token. The vocabulary is **1,200** (App. A). How names outside the vocabulary are handled is not stated. **No de Bruijn indices anywhere**: bound variables keep their source names (`x`, `t'`, `GEN%PVAR%0`).
- [V] **Model:** vocabulary 1,200, embedding 128, hidden 512, intermediate (FFN) 768, 8 heads, **2 encoder + 4 decoder layers** (App. A). The parameter count is not stated. Under BERT-style config semantics it is **~15M [d]**: 2×1.84M + 4×2.88M, plus a 0.2M factorised embedding. Encoder 1,024 tokens, decoder 512 (§4).
- [V] **Training exposure:** 1M steps × batch 256 on ~25.8M examples (§6, Table 1). That is **~10 epochs [d]** for the n=100 arms and **~49 epochs [d]** for the n=20 "small" arm (5.2M examples). With n distinct masks per statement, both arms see each statement ~1,000 times [d].
- [V] **Subtree masking ≫ contiguous-span masking on these tasks** (Table 2, beam 8, exact match). Skip-tree (uniform / weighted): type inference 96.21 / 96.23, hard type inference 94.40 / 93.32, assumptions 40.85 / 40.86, equalities 46.57 / 42.89. Best skip-sequence arm on each: 77.25 (short), 5.97 (medium), 3.32 (medium), 3.55 (medium).
- [V] **Failure mode of span masking:** skip-sequence predictions "rarely parse or typecheck". The models "appear to be unable to correctly identify the end of the expression to predict" (§6).
- [P] **This is not token-level (BERT) masking.** The baseline is length-hidden span prediction: one sentinel, decoder generates the span (T5/MASS style). The authors note that MASS and SpanBERT, unlike their setup, *reveal* the span length through one mask per token (§2). BERT-style or per-token masks are not tested. The "end of expression" failure is partly a length-hidden-decoding failure, which a masked-diffusion denoiser does not face, because it sees the masked positions.
- [V] **Span length of the masked subtree barely matters once masking is subtree-aligned.** Uniform sampling predicts 12 tokens on average and weighted sampling 61 (Table 1), with "no major difference" in accuracy (Table 2; §6). Two thirds of subexpressions are leaves because the trees are mostly ternary (§4).
- [V] **Extra `<MASK>` (hide all occurrences of k=2 other subexpressions) gives a small gain:** assumptions 40.86 vs 38.38 and equalities 42.89 vs 41.60 against the no-`<MASK>` arm (Table 2). Its hard-type-inference gap (93.32 vs 32.50) is a train/test mismatch that the paper greys out.
- [V] **Mask diversity vs epochs:** n=20 × ~49 epochs is below n=100 × ~10 epochs on every task: 95.89 / 90.42 / 39.23 / 40.91 vs weighted 96.23 / 93.32 / 40.86 / 42.89 (Table 2). This is a single run and the gaps are small. The paper does not say which sampling distribution the small arm uses; its mean output length (100) matches neither arm (Table 1).
- [V] **Conjectures:** 32.41% / 26.91% of assumption predictions are provable / provable-and-new (weighted, Table 3). 3,445 of 3,857 generated assumption-theorems were used as premises at least once in DeepHOL RL runs (§6.1). The prover closes only ~58% of validation theorems, so provability is a lower bound.
- [V] **Named variables leak into the metric and the outputs.** Exact match on the assumptions task requires knowing "naming conventions" (§5). Some of the most-used conjectures "turned out to be alpha-equivalent variations of existing theorems" (§6.1). A named representation lets a model emit α-duplicates that count as "new".
- [V] The evaluation tasks are deliberately out of distribution: they are built from validation theorems, and the sampling differs from training (§5).

## Verified quotes
> "We use S-expressions to represent all statements. For example, (v bool x) represents a boolean variable named x, and (a (v (fun (bool) (bool)) f) (v bool x) represents the function application f (x) where f is a function from bool to bool."

> "The S-expression syntax is thus very verbose, which can cause some expressions to not fit into the size constraints of our Transformer model."

> "vocabulary size: 1200"

> "embedding size: 128"

> "hidden layer size: 512"

> "intermediate size: 768"

> "number of attention heads: 8"

> "number of hidden layers in encoder: 2"

> "number of hidden layers in decoder: 4"

> "We exclude training examples where the output sequence is longer than the length of the decoder (512 tokens), and we cut off input sequences when they exceed the length of the encoder (1024 tokens)."

> "In contrast to the <PREDICT> token, we replace all occurrences of these subexpressions by the <MASK> token."

> "since our trees are mostly ternary, two thirds of the subexpressions are leaves."

> "we use each mathematical statement from the training set to generate n = 100 training examples. Our initial data consists of about 360K intermediate statements from the proofs of 10K statements in the training split"

> "Instead of sampling many training examples from each formula, we could train on a fewer training examples for more epochs. We generated a smaller version with n = 20 of the skip-tree training data"

> "For the tasks “skip-sequence (medium)” and “skip-sequence (short)”, we limit their distance to 100 and 50 tokens, respectively."

> "25.8M 25.7M 5.2M 25.8M 19.2M 26.0M 26.0M"

> "17.4B/1.6B 18.8B/316M 3.5B/521M 19.4B/1.6B 11.9B/2.8B 19.4B/884M 19.6B/479M"

> "675/61 732/12 673/100 750/61 620/146 744/34 752/18"

> "We trained a Transformer with the hyperparameters specified in the appendix on the skip-tree dataset and each of the ablations for 1M steps with a batch size of 256."

> "Dataset Skip-tree (uniform) Skip-tree (weighted) Skip-tree (small) Skip-tree (no <MASK>) Skip-sequence (long) Skip-sequence (medium) Skip-sequence (short) Type Inference 96.21% 96.23% 95.89% 96.07% 9.44% 48.94% 77.25%%"

> "Hard Type Inference 94.40% 93.32% 90.42% 32.50% 0.06% 5.97% 3.21%"

> "Assumptions 40.85% 40.86% 39.23% 38.38% 0.53% 3.32% 0.68%"

> "Equalities 46.57% 42.89% 40.91% 41.60% 0.56% 3.55% 2.06%"

> "Grayed out values indicate experiments where the training data did not include the <MASK> token but the evaluation data did."

> "A closer inspection of the skip-sequence model shows that its predictions rarely parse or typecheck."

> "they appear to be unable to correctly identify the end of the expression to predict."

> "However, both MASS and SpanBERT reveal the length of the sequence to predict as they replace it by a number of mask tokens equal to the length of the sequence."

> "There does not seem to be a major difference between the “uniform” and “weighted” sampling strategies for the skip-tree model."

> "To make a correct prediction, our language models thus have to understand which statements are more general and also know about naming conventions."

> "While some of the most frequently used conjectures turned out to be alpha-equivalent variations of existing theorems in the theorem database"

> "Assumptions 32.19%/26.20% 32.41%/26.91%"

> "For the assumptions task, 3445 of the 3857 theorems were used at least once. For the equalities task and the free-form conjectures it was 979 out of 3440 and 49 out of 130, respectively."

> "The version of the DeepHOL theorem prover used here can prove around 58% of the validation theorems."

> "We intentionally define them to be out-of-distribution compared to the training data."

> "Preprint. Under review."

## Methods and evidence
- Data / setting: HOList core + complex (HOL Light), 18,943 theorems. The training split contributes ~360K statements (theorems plus intermediate goals) from ~10K theorems, and the split is by theorem. n=100 masked examples per statement, giving 25.8M examples and 17.4B input tokens per pass (Table 1). The objective is seq2seq denoising (single-sentinel span generation). The architecture is an encoder-decoder with 2+4 layers, d=512 and V=1,200.
- Baselines: skip-sequence (long / ≤100 / ≤50 tokens), skip-tree without `<MASK>`, skip-tree with n=20. No external model baseline.
- Evaluation: exact match of the whole predicted subexpression under beam 8, on four task families from validation theorems. Provability via DeepHOL (a lower bound), and usefulness via premise usage after DeepHOL's proof-pruning step. No seeds, no variance, and the number of evaluation examples per task is not stated.
- Artifacts: none stated in v3.

## Limitations and caveats
- Conceded: provability is a lower bound (the prover closes ~58%). The S-expression format is verbose and truncates at 1,024 input tokens. Some "useful" conjectures are α-variants or trivially true (e.g. `False` as an assumption).
- Not conceded: **the evaluation tasks are subtree-shaped**. Every target is a complete subexpression, which is exactly skip-tree's training distribution and not skip-sequence's. The size of the gap (e.g. 3.3 vs 40.9 on assumptions) therefore mixes "subtree masking learns better representations" with "the span model was trained on a different output distribution and never learned where expressions end". The paper's own diagnosis (end-of-expression errors) points to the second.
- Not conceded: single run per arm. The n=20 vs n=100 and uniform vs weighted differences (0.3–5.7 points) have no error bars.
- Not conceded: the tokenizer and parameter count are absent. "Vocabulary 1,200" with word-level HOL names implies some unstated out-of-vocabulary policy for rare constants and variable names.
- Version: this is the pre-review arXiv v3. The published ICLR version was not checked.
- Scale validated: ~15M [d] parameters, V=1,200, ~10 epochs over 25.8M masked examples (~49 epochs for the small arm), seq2seq denoising, HOL Light terms. This is the **same order of vocabulary size as the regime (~2k)**, a model ~4–6× smaller, and a formal language with named rather than de Bruijn variables.

## Contradictions and tensions
- [[xue2022byt5]]: ByT5 found that finer units want longer masked spans (20 bytes vs 3 tokens). Here, *once masking follows the tree*, mean span length (12 vs 61 tokens) makes no measurable difference. The two are compatible if what matters is whether the masked unit is a syntactic constituent, not how long it is. That is a hypothesis, not a finding in either paper.
- [[chirkova2023codebpe]]: at 140M on code with a denoising objective, units that cross syntactic boundaries hurt *generation* more than understanding. Rabe's span-masking failure (predictions that do not parse and do not end) is the same shape on the masking axis rather than the tokenizer axis: a unit that ignores constituent boundaries costs well-formedness of what is generated.
- [[gowda2020finding]] and [[chirkova2023codebpe]] (small V fine at small data): consistent. A 1,200-token word-level vocabulary is enough for competent exact-match term completion at ~15M, for a closed formal language.
- [[references:paliwal2019graphrepr]] (same group, same HOList data): variable *blinding* cost 12.6 points of proofs closed in a GNN. Rabe keeps names and reports that names carry predictive signal ("naming conventions"). It also shows the cost side: named variables yield α-equivalent duplicates that count as new outputs. Neither paper tests de Bruijn indices, which keep binding structure without either the names' signal or their duplication.
- [[references:bansal2019holist]]: the source of the S-expression format and the DeepHOL prover used here.
- **Plan row C1 ("How a formal-term LM tokenizes and masks (subtree masking vs token masking)"): answered for tokenization, partly for masking.** Tokenization: word-level formal symbols, V=1,200, named variables with inline types, no subword units and no de Bruijn indices, at ~15M [d]. Masking: subtree-aligned masking far outperforms contiguous-*span* masking on subtree-shaped tasks (e.g. 40.9 vs ≤3.3 on assumptions). BERT-style *token* masking is **not tested**, the span baseline hides span length (unlike masked diffusion), and the tasks favour the subtree arm. Our view changes to: "mask whole constituents" has direct formal-language support at comparable size, but its effect size under a length-revealing denoiser is unknown.

## Open questions
- Does subtree-aligned masking still beat span masking when the span length is revealed, as in masked diffusion with one mask per token? The paper's baseline hides it.
- How were out-of-vocabulary constant and variable names handled at V=1,200?
- Does the n=20 vs n=100 gap (fixed masks repeated vs fresh masks) survive seeds? In masked diffusion, masks are re-drawn every step, which makes the regime more like "n → ∞".
- **For the regime:** this is the nearest *comparable-scale* evidence in the KB. At ~15M params with V=1,200 word-level formal tokens, a denoising model learns competent term completion (96% type inference, 40–47% open-ended completion), so **a ~2k vocabulary of whole formal symbols is sufficient at this size**. It is a finding at comparable scale for the vocabulary, not for the objective. For masking, it implies that SCMD's masks should be constituent-aligned (whole tactics, whole terms or subterms, whole constants and index tokens), never arbitrary token runs, and that masking *all occurrences* of a repeated subterm is a cheap anti-copying regulariser. Both are **extrapolations**: the paper uses length-hidden seq2seq decoding rather than masked diffusion, named rather than de Bruijn variables, ~10 rather than ~100 epochs, and no seeds. Its named-variable α-duplicate observation favours a canonical (de Bruijn) target rendering for any exact-match or novelty metric.

## Leads for next round
- term: skip-tree training; subexpression masking; tree-structured span corruption; "hard type inference"; α-equivalent conjecture deduplication; PEGASUS gap-sentence masking.
- cited: Zhang et al. 2019 (PEGASUS — structure-aligned masking in NL); Song et al. 2019 (MASS) / Joshi et al. 2020 (SpanBERT) — length-revealing span masking, the right comparison for masked diffusion; Shiv & Quirk 2019 (tree positional encodings); Hellendoorn et al. 2020 (global relational models of code); Urban & Jakubův 2020 (first neural conjecturing on Mizar); Li et al. 2020 (LM on Isabelle declarative proofs, arXiv 2006.09265); Bansal et al. 2019 (HOList).
- author: Markus Rabe / Christian Szegedy (Google N2Formal: HOList, DeepHOL, later autoformalization and memorizing transformers).
