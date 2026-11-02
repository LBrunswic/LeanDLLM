# bowers2022top — Top-Down Synthesis for Library Learning

Matthew Bowers, Theo X. Olausson, Lionel Wong, Gabriel Grand, Joshua B. Tenenbaum, Kevin Ellis, Armando Solar-Lezama (MIT; Cornell)
Proc. ACM Program. Lang. 7, POPL, Article 41 (January 2023) · doi:10.1145/3571234 · arXiv:2211.16605v2 · `pdf/bowers2022top.pdf`

**Tier: T2** — peer-reviewed at POPL 2023 (PACMPL). It has a public tool, a reproduction artifact (GitHub + Zenodo) and a Coq proof of the unification procedure, and the evaluation includes a four-way optimisation ablation plus 50 random train/test splits. Against it: the *only* quality metric is compression, and nothing tests whether the learned abstractions make any learner or synthesiser better. The corpora are 250 programs per domain. The KB holds no independent replication (LILO, which uses Stitch, shares authors).
**Relevance: 3** — Q6 (a representation-level precedent: the corpus is λ-calculus with **de Bruijn indices**, and abstractions are matched modulo index shifting) and Q7 (library learning as compression-driven vocabulary construction over trees). Its evidence covers compression and speed only, not learning.
**Read:** full text (§1–8, App. A algorithm, App. B proof skimmed)

## Summary
Stitch learns a library of functional abstractions from a corpus of programs. It does not refactor the corpus with rewrite rules, as DreamCoder does. It *synthesises* each abstraction top-down: it grows a partial abstraction with holes, tracks the set of corpus subtrees it still matches, and prunes by branch-and-bound. The key bound is that a refinement matches a subset of its parent's locations, so the summed size of current matches bounds the utility. The utility is the compression the abstraction yields when the corpus is rewritten with it, net of its own size, under a weighted cost function. Abstractions are learned one at a time, with the corpus rewritten after each, so later abstractions build on earlier ones. On DreamCoder's five domains Stitch matches or beats DreamCoder's compression at 3–4 orders of magnitude less time and 2 less memory. On eight 250-program graphics/tower corpora that DreamCoder cannot process at all, it reaches held-out compression of 2.55×–11.57× in seconds to about a minute.

## Key points
- [V] **Representation:** the corpus is λ-calculus with variables as **de Bruijn indices**, $i referring to the i-th enclosing lambda. Matching an abstraction deep inside a program therefore needs index arithmetic (downshifting), handled by "lambda-aware unification" with a special &i form for indices that escape through holes (§3.1, Fig. 4).
- [V] Shift-invariance of matching is built in. Shifting a subtree's indices does not change whether an abstraction matches there, or the utility it yields. Matches that would bind an escaping &i index to an abstraction *argument* are discarded (§3.1, §4.4).
- [V] **Compressivity** is defined as utility U(A) = −cost(A) + cost(P) − cost(Rewrite(P, A)). cost sums per-node constants for λ, application, de Bruijn index, abstraction variable and each primitive (§4.1, Eq. 8–9). Intuitively it maximises "size of the abstraction × number of places it is used" (§2).
- [V] In every experiment, cost_app = cost_λ = 1 and cost_$i = cost_α = cost_t = 100. Compression therefore essentially counts leaves: variables, primitives and arguments (§6).
- [V] Minimising rewritten size "is equivalent to maximizing the likelihood of the rewritten programs under a uniform PCFG" (§6.1). This is the only link the paper draws between compression and a model. No learned model is evaluated.
- [V] Anti-overfitting rule inherited from DreamCoder: abstractions useful in programs from only one task are pruned (§6).
- [V] Library size is a hyperparameter, not a result. In §6.2 Stitch learns ≤ 10 abstractions of arity ≤ 3. In §6.1 the count is matched to what DreamCoder's own stopping criterion kept (§6.1–6.2).
- [V] Corpora (Wong et al. 2022): 8 domains × 250 programs, mean length 76.03–189.09 terminal symbols (Table 1).
- [V] Held-out compression (80/20 split, 50 repeats), train vs test: nuts & bolts 12.00 vs 11.57, bridges 4.36 vs 3.78, castles 2.57 vs 2.55. Runtime is 0.24 s (nuts & bolts) to 77.26 s (castles), and peak memory 11.10 MB to 683.89 MB (Table 2).
- [V] DreamCoder could not find a single abstraction on any of these corpora, even with hours of runtime and 256 GB of RAM (§6.2).
- [V] vs DreamCoder on its own benchmarks: 3–4 orders of magnitude faster, >2 orders less memory, and compression equal or better except in the list domain, where Stitch "cannot learn higher-order abstractions" (§6.1, Figs. 7–9).
- [V] Early stopping: Stitch reaches its final abstraction within 1% of total search in 3 of 8 domains and within 10% in all but one (§6, hyp. 3; Fig. 10).
- [V] Ablation: disabling all pruning means no abstraction is found within 90 min and 50 GB on any domain. Argument-capture pruning alone hits the memory cap on most domains (§6.4, Table 3).
- [V] With one step of β-inversion (version spaces) plus Bayesian re-ranking, a Python prototype recovers all five higher-order functions (fold, unfold, map, filter, zipWith) using "< 2% of the compute" of 4-step DreamCoder: 3042 s vs 228048 s (§6.5, Table 4).
- [P] **Internal inconsistency:** the §6 hypothesis list says 0.19 s–60.16 s and 11.21–714.55 MB for the §6.2 experiment, while Table 2 reports 0.24–77.26 s and 11.10–683.89 MB. The compression range (2.55–11.57×) agrees. It is harmless for the claims but indicates the hypothesis text was not updated.
- [P] Headline vs evidence: the abstract hedges "library quality (as measured by compressivity)", and the tables support that. **No experiment measures whether the abstractions improve synthesis, learning or search.** The claim that "well-written abstractions should generalize" (§1) is tested only as held-out *compression* (§6.2).

## Verified quotes
> "Our algorithm operates on lambda-calculus expressions with variables represented through de Bruijn indices"

> "Beta reduction with de Bruijn indices requires upshifting: incrementing free variables in the argument when substitution recurses into a lambda, since the free variables must now point past one more lambda."

> "Shifting indices of a subtree does not change whether an abstraction can match there nor does it change the utility gained from using that abstraction, so this simply requires some extra bookkeeping to track."

> "We discard locations where the mapping produced by LambdaUnify has &i indices in expressions bound by abstraction variables, while we allow them in expressions bound by holes as holes are allowed to violate variable binding rules."

> "a good abstraction is one which minimizes the size of the corpus when rewritten with the abstraction."

> "at a high level the function seeks to maximize the product of the size of the abstraction and the number of locations where the abstraction can be used."

> "we penalize large abstractions by including abstraction size in the utility."

> "For all experiments, we parameterize Stitch’s cost(𝑒) function (as defined in Section 4.1) as follows: costapp = cost𝜆 = 1, cost$i = cost𝛼 = cost𝑡 (𝑡) = 100."

> "To avoid overfitting, DreamCoder prunes the abstractions that are only useful in programs from a single task. We add this to Stitch as well"

> "Optimizing against this metric is equivalent to maximizing the likelihood of the rewritten programs under a uniform PCFG."

> "At each iteration, Stitch discovers a single abstraction that is used to rewrite the entire corpus of programs."

> "We then ask Stitch to learn a library consisting of ≤ 10 abstractions with a maximum arity of 3, and average the results across the different random seeds."

> "For each domain, we randomly sample 80% of the dataset to train on and reserve the last 20% as a held out test set; we repeat this procedure 50 times."

> "nuts & bolts 250 76.03 ± 24.22"

> "castles 250 189.09 ± 60.18"

> "11.57 ± 0.49 0.24 ± 0.04 11.10 ± 0.17"

> "nuts & bolts 12.00 ± 0.25"

> "bridges 4.36 ± 0.06 3.78 ± 0.14"

> "castles 2.57 ± 0.07 2.55 ± 0.08 77.26 ± 6.98 683.89 ± 32.96"

> "We find that Stitch on average obtains a test set compression ratio of 2.55x-11.57x in 0.19s-60.16s, with a peak memory usage of 11.21MB-714.55MB in these domains."

> "we found that DreamCoder was unable to discover even a single abstraction when run directly on any of the datasets from Wong et al. 2022, despite being given hours of runtime and 256GB of RAM."

> "we find that Stitch takes tens of milliseconds to discover abstractions across all five domains—achieving a 3-4 order of magnitude speed-up over DreamCoder—while also requiring more than 2 orders of magnitude less memory."

> "This is a result of the fact that Stitch cannot learn higher-order abstractions, which are useful in this domain"

> "doing so within 1% of the total search time in 3 out of 8 domains and within 10% in all except one."

> "With all optimizations disabled, we find that Stitch cannot run in ≤ 90 minutes and ≤ 50GB of RAM on any of the domains from Wong et al. 2022."

> "pyStitch+VS+Bayes learns all of the same higher-order functions, using < 2% of the compute."

> "3042"

> "228048"

> "well-written abstractions should generalize, making it easier to write new graphics programs for similar graphics tasks."

> "there is a clear gap in scale between these programs and those in an actual codebase, so exploring applications of CTS to real-world code is an exciting direction."

## Methods and evidence
- Data / setting: (i) DreamCoder's published traces on Lists (108 tasks), Text (128), LOGO (80), Towers (56) and Physics (60), running Stitch at every library-learning step DreamCoder took. (ii) Wong et al. 2022's eight 250-program corpora (technical drawings; block towers), up to depth 128. (iii) A higher-order-function recovery test.
- Baselines: DreamCoder's deductive (version-space refactoring) compressor, re-run for resource usage. For §6.2 there is no baseline, because DreamCoder does not run.
- Evaluation: compression ratio on train and held-out test (50 random 80/20 splits, mean ± sd), wall-clock, peak memory, nodes explored (deterministic). There is no synthesis, learning or task-success metric.
- Artifacts: github.com/mlb2251/stitch (Rust crate and Python package), stitch-artifact, Zenodo 7151663, and a Coq proof of LambdaUnify correctness.

## Limitations and caveats
- Conceded: purely syntactic matching, so no abstraction modulo equational theories (babble can do that). No higher-order abstractions without the β-inversion prototype. One abstraction at a time, greedy across iterations (optimal per step, not jointly). Program corpora far smaller than real codebases (§6.1, §7.5, §8).
- Not conceded: "library quality" is compression, full stop. By this KB's Q4 finding, compression among competent tokenizers does not predict downstream quality. Whether Stitch abstractions help a *neural* learner is a separate claim this paper does not make. The PCFG-likelihood equivalence holds only under a *uniform* PCFG, which no trained model is.
- Not conceded: the §6 summary numbers disagree with Table 2 on runtime and memory (see Key points).
- Scale: corpora of 250 programs × 76–189 symbols (~19k–47k symbols per domain), with ≤ 10 abstractions learned. That is two to three orders of magnitude below a mathlib-scale proof corpus, and there is no model at all.

## Contradictions and tensions
- [[schmidt2024tokenization]], [[dagan2024getting]], [[cognetta2024two]] — tension. The KB's Q4 conclusion is that compression is not a proxy for downstream quality once tokenizers are competent. Stitch's sole quality measure is compression. Its abstractions are therefore validated as *compressors*, not as vocabulary for a learner. This is not a contradiction of the KB (the paper makes no learning claim), but it caps what the paper can say about Q7.
- [[chirkova2023codebpe]] — consistent at the limit. CodeBPE found that merges respecting code structure (punctuation-only) are free, while arbitrary cross-structure merges hurt generation. Stitch abstractions are well-formed λ-abstractions by construction, the strictest form of structure-respecting merge, but their effect on a generator is untested.
- [[references:maziarz2021hashingalpha]] — confirms. Maziarz notes that de Bruijn indexing does not make α-equivalent subterm matching free, because indices are relative to binder depth. Stitch's LambdaUnify with downshifting and &i indices is exactly the extra machinery that problem demands, and a flat string tokenizer does not have it.
- [[references:kogkalidis2024quill]] — adjacent. Quill argues a de Bruijn index is "not much good in itself" and resolves it structurally. Stitch treats $i as a leaf with the same cost (100) as a primitive, so an index is a first-class symbol in its compression objective.
- [[yunis2023subwords]] (this round) — the two compression-to-vocabulary methods disagree on what to keep. SaS keeps only long units and deletes intermediates. Stitch keeps every abstraction it learns and lets later ones build on earlier ones hierarchically.
- [[berlotattwell2024library]] (this round) — its reuse critique targets LLM-prompted libraries (LEGO-Prover, TroVE), not compression-built ones like Stitch's. It does not bear on Stitch directly, but it names the missing measurement: direct reuse counts on held-out solutions.

## Open questions
- Do Stitch abstractions, added as tokens or grammar productions, improve a *trained* model's synthesis on held-out tasks, or only shorten the corpus? LILO (deferred in this round's plan) is the obvious test.
- How does held-out compression scale from 250 programs to 10^5 proofs, and how many abstractions stay useful before overfitting? Table 2 already shows a train/test gap on bridges (4.36 vs 3.78).
- For the regime: the paper shows that a **tree-level, shift-aware** abstraction pass over de Bruijn terms is tractable and yields strongly compressive, hierarchically built units. It also shows why this differs from BPE on de Bruijn-*rendered text*. The same subterm under different binder depths renders with different free indices, so a string merge sees two strings where Stitch sees one abstraction. For a ~2k-vocab Lean action model this suggests: if a learned "library vocabulary" is wanted (over proof terms or tactic trees), mine it at tree level with shift-aware matching, cap it at tens to low hundreds of entries, and validate it by *downstream verified pass@k* and direct reuse counts, not by compression. Stitch gives no evidence either way on whether such units help a 50–100M masked-diffusion model, and its corpora are ≤ 250 programs with no learner. This is an **extrapolation**, with the compression mechanism established and the learning benefit untested.

## Leads for next round
- term: anti-unification; idiom mining; library learning; corpus-guided top-down synthesis; version-space algebra; e-graph library learning; "compression as a utility".
- cited: Cao et al. 2023, *babble* (POPL; e-graphs + anti-unification, library learning modulo equational theories). Ellis et al. 2021, *DreamCoder* (PLDI). **Shin et al. 2019, *Program synthesis and semantic parsing with learned code idioms* (NeurIPS)** and **Iyer et al. 2019, *Learning programmatic idioms for scalable semantic parsing*** are the two cited works where mined idioms are *added to a neural decoder's action space* and the effect on a learned model is measured. They are the direct test of Q7 this paper lacks. Also Allamanis & Sutton 2014, *Mining idioms from source code*; Wong et al. 2022 (the corpora); Grand et al. 2024, *LILO* (Stitch inside a learning loop; deferred in the plan).
- author: Matthew Bowers, Kevin Ellis, Armando Solar-Lezama; Gabriel Grand (LILO).
