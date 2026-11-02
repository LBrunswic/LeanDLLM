# troshin2022probing — Probing Pretrained Models of Source Code

Sergey Troshin, Nadezhda Chirkova (HSE University; Chirkova now Naver Labs Europe)
arXiv 2022 · arXiv:2202.08975 (v3, 17 Nov 2022, read) · `pdf/troshin2022probing.pdf`. The v3 text has the Limitations and Ethics sections of an ACL-style venue. I believe it appeared at the BlackboxNLP 2022 workshop, but nothing in the text confirms that, and the KB lists it as a preprint.

**Tier: T3** — treated as unreviewed (venue unconfirmed). Code is released (github.com/serjtroshin/probings4code). The probing protocol is sound: linear probes with 4-fold cross-validation, an MLP check, and a simple baseline per task. Against that: **one released checkpoint per model**, models that differ in data, size, vocabulary and objective at once (not a controlled comparison), and an identifier/keyword/punctuation ablation reported **only as a bar chart (Fig. 5), for one code model (PLBART) plus BERT, with no numbers in the text**. The v3 abstract is appropriately hedged ("may fail to recognize … semantic equivalence"), so there is no claims-exceed-evidence flag.
**Relevance: 2** — Q8(a) (what an anonymised-identifier input costs a code model) and Q6 (which token classes carry structural signal: punctuation vs keywords vs identifiers). It is evaluation-only (frozen models), so it cannot answer "does training on anonymised code help".
**Read:** full text (§1–7, Limitations, App. A–B, Table 1; figures read from captions and text only)

## Summary
The paper defines eight probing tasks for code models: AST token-path type, AST depth, is-variable-declared (scope), data-flow edge prediction, variable-name prediction, variable misuse, algorithm correctness (Codeforces accepted vs wrong) and readability. Linear probes (plus a 3-layer MLP check) are trained on frozen per-layer representations of CodeBERT, GraphCodeBERT, PLBART (140M/400M), CodeT5 (60M/220M), CodeGPT2 and text BERT. Code models beat simple baselines on syntax, scope, data flow and naming. On algorithm correctness and readability every model sits near a bag-of-words baseline. Code-specific objectives (GraphCodeBERT's data-flow edges, CodeT5's identifier objectives) help the probes aligned with them. Model size matters only on variable-related tasks, and middle layers carry most structure. Appendix A ablates the *input* of the frozen models. **Masking punctuation hurts almost every probe, and for PLBART it drops to text-BERT level or below. Syntax-preserving identifier anonymisation (`var1`, `var2`, …) and keyword masking barely matter, except on the variable-name task, where anonymisation is the worst ablation.**

## Key points
- **E2 / Q8(a) — what carries the signal (App. A, Fig. 5):**
  - [V] Masking punctuation hurts probing performance of the code-pretrained model "in almost all tasks". Keyword masking and identifier renaming "do not have much effect", except on the variable-naming task (§5.1, App. A).
  - [V] With punctuation masked, PLBART is "close to the quality of the text BERT model or performs even worse" (App. A).
  - [V] Conclusion: code models "rely heavily on punctuation, for almost all tasks, and also rely on identifier names for variable related tasks" (App. A).
  - [V] The anonymisation is **syntax-preserving**: identifiers are replaced with placeholders `var1`, `var2`, `var3` following Chirkova & Troshin (2021). Keywords and punctuation are instead replaced with `MASK` (App. A).
  - [P] The ablation is asymmetric, and that weakens the "punctuation carries the signal" reading. Anonymisation keeps a well-formed, in-distribution program with co-reference intact (the same variable keeps the same placeholder). Punctuation masking destroys the parse and injects an out-of-distribution `MASK` token. The probes are also mostly *structural* (AST path, depth, scope, data flow). So Fig. 5 shows that syntax-destroying corruption hurts syntax probes, and that removing *names while keeping co-reference* costs little except where the label is a name (App. A, Fig. 5).
  - [P] **Evaluate-only.** The frozen models were pretrained on named code, and only their inputs are ablated. Nothing is trained on anonymised code (§2, App. A).
  - [P] The ablation covers PLBART and BERT only. Effect sizes are visible only in Fig. 5, and no numbers are given in the text (App. A).
- **Size and objective (Table 1, §5.1–5.3):**
  - [V] Larger models help on the three variable-related tasks. Elsewhere performance is similar (§5.3).
  - [V] Variable-name error: PLBART-base 0.186 vs large 0.165; CodeT5-small 0.208 vs base 0.162. Variable-misuse error: PLBART 0.080 vs 0.053; CodeT5 0.064 vs 0.046 (Table 1).
  - [V] CodeT5-small is 60M and CodeT5-base 220M (§3.4). [P] CodeT5-small is the one model in the regime's parameter range, and it is within ~0.01 of base on the structural probes (Table 1).
  - [V] Code-specific objectives (CodeT5, GraphCodeBERT) give consistent gains on the tasks aligned with those objectives (§5.1).
- [V] On "Readability" and "Algorithm" (semantic equivalence), all pretrained models are very close to the bag-of-words baseline (§5.1).
- [P] Middle layers (4–10) carry syntax, namespace and data-flow information best. The variable-name task peaks in the last layers, "closely related to the masked language modeling objective" (§5.4).
- [P] Fine-tuning on classification tasks loses most probe information. Code translation (code in and out) loses almost none (§5.5, Fig. 4).
- [V] Protocol: 4-fold cross-validation, one checkpoint per model (§4.2). The synthetic tasks use 10k Java functions with comments and newlines removed (§4.1).

## Verified quotes
> "The main finding is that masking punctuation hurts the probing performance of the model pretrained on source code in almost all tasks, while masking language keywords and renaming identifiers do not have much effect (except the variable naming task where renaming identifiers has a significant effect)."

> "apply syntax-preserving anonymization, replacing identifiers inside a code snippet with placeholders (“var1", “var2", “var3"). To ablate language-specific keywords or punctuation, we simply replace them with “MASK"."

> "Overall, for all tasks the most influential component is punctuation: masking it hurts the quality the most, except for the “Variable Name" task, where anonymizing identifier leads to the worst quality."

> "With punctuation being masked, PLBART model is close to the quality of the text BERT model or performs even worse."

> "To conclude, the models pretrained on code rely heavily on punctuation, for almost all tasks, and also rely on identifier names for variable related tasks."

> "We experiments with two pretrained models: pretrained on code (PLBART) and text model (BERT)."

> "We find that in three variable related tasks the larger models expectantly perform better than smaller models but in the majority of the tasks the performance is similar."

> "0.186 0.165"

> "0.208 0.162"

> "0.080 0.053"

> "0.064 0.046"

> "CodeT5-base (220M) and CodeT5-small (60M)."

> "The model combines the masked language modeling objective with code-specific objectives, including identifier tagging and predicting variable names."

> "models pretrained with code-specific objectives, CodeT5 and GraphCodeBERT, show consistent gain for the tasks related to their pretraining objectives"

> "However, in the semantic-related “Readability" and “Algorithm" tasks, the pretrained models are very close to the simple baseline and thus do not capture much more information relevant to these tasks."

> "For each probing task, we average results over four runs using 4-fold cross-validation. For each model, we use a single checkpoint as usually only one checkpoint is released."

> "we use the test dataset provided by Ahmad et al. (2021a) consisting of 10k examples of Java functions and methods with removed comments and new line symbols, and standardized code snippets."

> "given a code snippet with all occurrences of the original name replaced with a placeholder var."

> "In the “Variable Name" (and partly in “Is Variable Misused"), the last layers consistently perform better because the task is closely related to the masked language modeling objective"

> "Models finetuned for discriminative tasks exhibit the highest information loss between the initial pretrained stage and the finetuned stage"

## Methods and evidence
- Data / setting: 10k Java functions (PLBART test set; comments and newlines removed) for six synthetic tasks, Codeforces Python submissions (550 accepted / 384 wrong) for "Algorithm", and 200 rated snippets for "Readability". Each model uses its own subtokenizer, cropped at 512.
- Models: CodeBERT (125M), GraphCodeBERT, PLBART base (140M) and large (400M), CodeT5 small (60M) and base (220M), CodeGPT2 (117M), BERT-base (110M). Released checkpoints only.
- Baselines: per-task constant predictor, per-subtoken majority class, token-count regression, or TF-IDF bag-of-words.
- Evaluation: linear probes (SGD logistic regression / RidgeCV with an alpha grid), 4-fold CV. The best layer is chosen on fold 1 and results are averaged over the other three. A 3-layer MLP check "similar". The input-component ablation is on PLBART and BERT (Fig. 5 only).
- Artifacts: code released (github.com/serjtroshin/probings4code).

## Limitations and caveats
- Conceded: Java and Python only; linear probes; open checkpoints only, so size is confounded with everything else.
- Not conceded:
  - The ablation's punctuation arm is a destructive corruption (OOD `MASK`, broken parse), while the identifier arm is meaning-preserving. They are not matched interventions.
  - The ablation is reported only graphically, on one code model, with no variance.
  - Probing measures linear decodability, not use. A frozen model that is insensitive to renaming on a structure probe may still depend on names during generation (see TokDrift under Contradictions).
  - No model was trained on anonymised code, so the paper says nothing about anonymisation as a *training* distribution.
- Scale validated: 60M–400M, subword vocabularies (tens of thousands), NL-bearing Java/Python, frozen representations. This is not a 2k-vocabulary, de Bruijn, formal-language regime, and not generation.

## Contradictions and tensions
- [[chirkova2023codebpe]] (same authors): consistent. CodeBPE keeps punctuation as merge-safe units whose runs can be merged freely. Here punctuation is the single most load-bearing input class for structure. Together: punctuation is cheap to compress into composite tokens but must not be lost or merged with identifiers.
- [[roziere2021dobf]] (round 3): complementary. DOBF says syntax tokens are poor *targets* (trivially predictable). Troshin says they are the most important *inputs* for structure. Troshin's Variable-Name exception is exactly DOBF's target: names are recoverable from structure only partially, and name-removal is costly only when the name is the label.
- [[references:li2025tokdrift]]: apparent tension. TokDrift finds code LLMs up to >30B change *behaviour* under identifier renaming and whitespace rewrites. Troshin finds renaming barely moves *frozen structure probes*. Reconciled by what is measured: generation behaviour vs linear decodability of syntactic properties.
- [[references:paliwal2019graphrepr]]: consistent at the task level. Variable blinding costs 12.6 points of proofs closed, a task where names act like labels. Troshin finds anonymisation hurts only the naming probe. Both say names matter where the task needs semantics beyond structure.
- **Plan row E2 ("Whether identifiers or syntax (punctuation) carry the signal"):** answered for **frozen code encoders on structural probes**: syntax (punctuation) carries the structural signal, identifiers carry naming signal. The punctuation/identifier contrast is confounded by unequal ablations (destructive vs syntax-preserving). It is evaluation-only, so it moves the view on "is a name-free input still structurally legible" (yes, largely) but not on "should we train on name-free code".

## Open questions
- What would the punctuation effect be under a *meaning-preserving* punctuation perturbation (e.g. canonical bracket rendering), matched to the identifier arm?
- Does the naming-task exception grow with model size? Table 1 shows the variable tasks are the size-sensitive ones.
- **For the regime:** For a 50–100M, ~2k-vocabulary, de Bruijn Lean action model:
  - (a) Punctuation and bracket tokens are the structural backbone of the input. In a 2k vocabulary they should stay atomic and never merge with identifiers or indices, which is consistent with [[chirkova2023codebpe]].
  - (b) Replacing bound names with de Bruijn indices resembles Troshin's syntax-preserving anonymisation. Co-reference is kept; human-chosen names are lost. That arm cost frozen code models little on structural probes, which agrees with the GraphTokennizer null on variable discipline at 1.39M.
  - (c) The cost shows up where the label is name-like. For SCMD that is *which premise/constant* to cite, and SCMD keeps global constants as names or pointers rather than anonymising them.

  All of this is an **extrapolation**: frozen Java models at 60M–400M, subword V of tens of thousands, probes rather than generation, and one code model in the ablation. CodeT5-small (60M) is the only model at regime size, and it was not in the ablation.

## Leads for next round
- term: syntax-preserving anonymisation; probing classifiers for code; variable-misuse; identifier-aware pretraining (identifier tagging, masked identifier prediction).
- cited: Chirkova & Troshin 2021, "Empirical study of transformers for source code" (ESEC/FSE), the anonymisation methodology and likely the controlled *training-time* anonymisation experiment E2 is missing; Sharma et al. 2022, "An exploratory study on code attention in BERT" (attention to identifiers and separators); anonymous 2022, "Analyzing CodeBERT's performance on natural language code search" (token-overlap shortcut); Karmakar & Robbes 2021 (first code probes); Wang et al. 2021 CodeT5 (identifier-aware objectives).
- author: Nadezhda Chirkova and Sergey Troshin (HSE): CodeBPE, OOV/anonymisation for code.
