# berlotattwell2024library — Library Learning Doesn't: The Curious Case of the Single-Use "Library"

Ian Berlot-Attwell, Frank Rudzicz, Xujie Si (University of Toronto; Dalhousie; Vector Institute)
arXiv 2024 · arXiv:2410.20274v1 · `pdf/berlotattwell2024library.pdf`. The first page reads "Preprint. Under review." and carries a NeurIPS checklist. I could not confirm a venue from the text, so it is treated as unreviewed.

**Tier: T3** — a credible, well-scoped preprint. It releases code and the generated logs, re-runs TroVE to within ±2% of the reported accuracy, and tests its TroVE ablation over 5 trials with a Bonferroni-corrected Welch t-test. Against it: it is unreviewed as read; the LEGO-Prover ablation is tiny (12 problems, 2 trials) and swaps the underlying LLM (GPT-4o-mini for deprecated GPT-3.5-Turbo); and the abstract's *positive* attribution of the gains to self-correction and self-consistency is never tested by an ablation (`claims_exceed_evidence`, see Key points).
**Relevance: 2** — Q7 adversarial: whether a learned or presented library is actually *used*. It bears on SCMD's premise-use question by analogy. The setting (prompted 7B-to-frontier LLMs, no training) is far from the regime.
**Read:** full text (§1–6, App. A–F, checklist)

## Summary
The paper audits two mathematical "library learning" systems that reported accuracy gains: LEGO-Prover (Isabelle lemmas on miniF2F) and TroVE (Python helper functions on MATH). LEGO-Prover learned over 20,000 lemmas, but only 1,233 ever reached the prover's prompt. Of those, exactly one appears verbatim in two solutions, and no lemma's *name* appears in three or more. TroVE's final library holds 15 functions, and only 3 successful reuses occur across 3,201 test questions. Ablations that remove cross-problem sharing (LEGO-Prover) or the library-import mode while keeping the sample budget (TroVE) perform about the same. For TroVE the no-reuse ablation is significantly *better* on two splits. The authors conclude that reuse does not drive the gains and hypothesise self-correction and self-consistency instead. They call for measuring reuse directly rather than inferring it from accuracy.

## Key points
- [V] LEGO-Prover (released logs): >20,000 lemmas learned over 4 splits, only 1,233 (~6%) ever input to the prover, and "exactly one" reused verbatim, once (§3).
- [V] Table 1 per split: problems solved 127 / 135 / 111 / 122, and lemmas in prompts 374 / 265 / 255 / 339. Verbatim reuse ×1 is 0, 0, 0, 1; name reuse ×1 is 1, 1, 2, 2. Reuse ≥2 is 0 everywhere (§3, Table 1).
- [V] LEGO-Prover ablation (no cross-problem sharing; 12 random validation problems, 50 attempts, 2 trials, GPT-4o-mini): the ablation solves only one question fewer than the baseline (§3, Fig. 1, App. E).
- [V] Where the baseline beat the ablation, only "the simplest of the input lemmas" (a² ≥ 0, a rearrangement of a quadratic) are possibly used, and not copied. The authors read this as the LLM struggling to reuse given, verified proofs (§3, App. C).
- [V] TroVE (re-run, CodeLlama-7B-Instruct, within ±2% of reported): the final library has 15 functions, for 3 of the 7 MATH subjects. Only 2 functions are reused in a correct solution, giving 3 reuses in 3,201 test questions (§4).
- [V] TroVE no-reuse ablation (IMPORT disabled, same 15 samples: 8 SKIP + 7 CREATE), mean ± sd over 5 trials: counting 0.236 → 0.250†, geometry 0.058 → 0.050, intermediate algebra 0.120 → 0.134, number theory 0.258 → 0.290†. † marks significantly higher, Bonferroni 0.05 (Table 2).
- [V] Authors' reading: "Typically, TroVE’s library learning degrades its performance." The only split where the library helps (geometry) has a library of import statements only (§4).
- [P] **Headline vs evidence:** the tables support "reuse is extremely infrequent" and "removing reuse costs ~nothing". The abstract's further claim that "self-correction and self-consistency are the primary drivers" is an *attribution no experiment tests*. Neither ablation removes self-correction or self-consistency. The TroVE ablation deliberately keeps the 15-sample self-consistency budget. The abstract hedges ("suggest"), but it states more than the tables show (`claims_exceed_evidence=true`, limited to this attribution).
- [V] Conceded limitation: the systems may be *capable* of library learning while the datasets offer no opportunity. MATH looks "intrinsically not amenable to function learning with Python" (§6).
- [P] **Scope, relevant to this round's plan row:** neither audited system builds its library by *compression*. Both prompt an LLM to write reusable tools, and TroVE trims by usage. The compression-based line (DreamCoder, LILO, and by extension Stitch) is named in App. A and not tested. The paper therefore does not show that "compression = useful abstraction" fails for maths. It shows that *prompted* libraries in maths are not reused (App. A).
- [V] Methodological point: accuracy alone is misleading, "the system’s reuse behaviour is paramount, and careful ablation is critical" (§5).

## Verified quotes
> "Note that LEGO-Prover was evaluated on 4 data splits, and learned over 20,000 lemmas overall"

> "We find that only 1,233 lemmas (∼6%) are used in the final solving step"

> "Of these, exactly one lemma is reused by the P ROVER, and it is reused once (i.e., appears verbatim in two solutions)."

> "Note that lemma reuse is very uncommon, and no lemma reused twice."

> "Problems Solved Lemmas in Prompts 1 2+ 1 2+ 127 135 111 122 374 265 255 339 0 0 0 1 0 0 0 0 1 1 2 2 0 0 0 0"

> "We evaluate on a random size 12 subset of the validation split and use 50 attempts per problem."

> "We perform our ablation using OpenAI’s GPT-4o-mini as the original results were published using now deprecated versions of GPT-3.5-Turbo"

> "Running 2 trials, we find that the ablation’s performance is strong, solving only 1 question less than the baseline"

> "we find that only the simplest of the input lemmas are possibly used"

> "the LLM struggles at reuse as it does not copy the given, verified, proofs."

> "we re-ran TroVE on MATH, achieving accuracy within ±2% (absolute) of reported"

> "we find that TroVE’s final libraries only contain 15 learned functions, having learned functions for only 3 of the 7 MATH subject test splits"

> "Of the 15 learned functions, only 2 are reused in a correct solution"

> "Given 3 successful reuses in 3,201 test questions, we believe that TroVE’s improvements over the baselines are not due to function reuse. Instead, we believe that ensembling and self-consistency are responsible."

> "we generate 8 solutions ignoring the library (i.e., S KIP mode) and 7 attempting to create a helper function (i.e., C REATE mode)."

> "0.236 ± 0.008 0.250 ± 0.000†"

> "0.058 ± 0.004 0.050 ± 0.000"

> "0.120 ± 0.006 0.134 ± 0.014"

> "0.258 ± 0.007 0.290 ± 0.014†"

> "indicates that mean ablation performance is significantly strictly higher than the baseline’s, at the Bonferroni-corrected 0.05 level, using a 2-sample 1-sided Welch’s t-test"

> "Typically, TroVE’s library learning degrades its performance."

> "On only the geometry split does the base model perform slightly better, though the learned libraries only contains import statements."

> "Instead, we hypothesize that reuse is not significantly boosting performance."

> "Our followup ablation experiments suggest that, rather than reuse, self-correction and self-consistency are the primary drivers of the observed performance gains."

> "We show that accuracy is misleading in isolation: the system’s reuse behaviour is paramount, and careful ablation is critical."

> "our tentative conclusion is that the dataset is intrinsically not amenable to function learning with Python"

> "In principle a function that compresses a set of solutions must be broadly applicable, and in practice a high-level function reduces the symbolic search space for program induction."

> "Preprint. Under review."

> "an excellent library is useless to a weak reasoner, and a powerful reasoner can ignore a useless library and derive results from first principles."

## Methods and evidence
- Data / setting: LEGO-Prover's public final-attempt logs (miniF2F valid/test × GPT/Human informal proofs) and a re-implementation-free ablation on 12 validation problems. TroVE re-run on MATH (7 subjects; ablation on counting, geometry, intermediate algebra, number theory).
- Baselines: the original systems (reproduced for TroVE, used as released for LEGO-Prover logs). The ablations are "minimal" by design: LEGO-Prover keeps its seed library and removes only cross-problem sharing; TroVE keeps 15 samples per problem and removes only IMPORT mode.
- Evaluation: verbatim reuse and name reuse counted over solved problems. TroVE: 5 trials, mean ± sd, one-sided Welch t-test with Bonferroni. LEGO-Prover: 2 trials, ±1 sd band.
- Artifacts: github.com/ikb-a/curious-case (code plus generated logs).

## Limitations and caveats
- Conceded: two systems and two datasets; the LEGO-Prover ablation runs on a 12-problem subset (which disadvantages library learning); the EVOLVER sees other problem statements; the datasets may simply not afford reuse (§6).
- Not conceded: the LLM swap for LEGO-Prover (GPT-3.5 → GPT-4o-mini) changes the prover's strength, which the paper itself says determines whether a library matters ("an excellent library is useless to a weak reasoner, and a powerful reasoner can ignore a useless library", §2).
- Not conceded: the positive mechanism (self-correction for LEGO-Prover, self-consistency for TroVE) is asserted, not isolated. There is no arm that removes it.
- Scale: frozen LLMs (7B/13B CodeLlama, GPT-4o-mini) used by prompting, with no training. Nothing reaches a trained 50–100M action model.

## Contradictions and tensions
- [[references:wang2023legoprover]] — qualifies it. The curated note uses LEGO-Prover as the precedent for reifying conditioning premises as named file-scope lemmas the checker verifies. This paper shows that the retrieved "skills" in LEGO-Prover's final prover prompts are almost never used verbatim (1 of 1,233). The precedent holds for the *prompt/file format*, not for any demonstrated premise-use mechanism.
- [[bowers2022top]] (this round) — no direct conflict. Stitch's libraries are compression-built and evaluated only by compression. This paper's reuse audit targets prompted libraries. Together they leave the Q7 question — does a compression-built vocabulary get *used* by a learner — unanswered by both.
- [[yunis2023subwords]] (this round) — complementary. SaS's skills are used by construction, because they *are* the action space and primitives are removed. This paper's libraries are optional context that the model can ignore, and it does. Whether units are adopted depends on whether the model can route around them.
- [[schmidt2024tokenization]] / [[dagan2024getting]] — same shape of lesson from a different field: a proxy (accuracy here, compression there) moved while the mechanism it was supposed to reflect did not.

## Open questions
- Would a library built by compression (Stitch/LILO) over *ground-truth* formal proofs see more reuse than an LLM-prompted one? REFACTOR and ATG (cited in App. A) extract lemmas from ground truth and are the next test.
- Is "soft reuse" (using a lemma as an exemplar, not a citation) real and measurable? The authors raise it and leave it open (§5).
- For the regime: SCMD's BASE is a *presented, sufficient* library, the situation in which LEGO-Prover's prover ignored its lemmas. The analogy is only partial: SCMD trains on gold proofs that cite BASE through pointer labels, while these systems were prompted. The transferable lesson is the measurement. A 50–100M Lean action model's premise use should be read *directly* — the fraction of emitted pointers that hit gold BASE slots, and a BASE-removed ablation (`ablate.DepsRemoved` exists) — never inferred from pass@k. The same goes for any learned macro-token vocabulary: count how often each macro appears in *verified* outputs. The project has already paid for the failure this paper describes twice: GAP-RUNS-016 (pointer-blind main-150M, `ptr_frac_gold = 0.0` for 263,800 steps) and GAP-M7-007 (the ambient floor reached with one-token tactics that bypass BASE). This is an **analogy at non-comparable scale** (prompted frozen LLMs, no training), not a finding for the regime.

## Leads for next round
- term: tool reuse; "soft reuse"; lemma extraction from proofs; library learning evaluation; direct vs indirect reuse.
- cited: Zhou et al. 2024, *REFACTOR: Learning to extract theorems from proofs* (ICLR 2024; Metamath, reuse measured on ground truth). Lin et al. 2024, *ATG: Benchmarking automated theorem generation* (NAACL Findings). Stengel-Eskin et al. 2024, *ReGAL: Refactoring programs to discover generalizable abstractions* (ICML 2024). Grand et al. 2024, *LILO* (ICLR 2024; compression-based, Stitch inside). Bengio & Malkin 2024, compression and an AI mathematician. Wang et al. 2024a, *LEGO-Prover* (ICLR 2024) and Wang et al. 2024b, *TroVE* (ICML 2024), the audited systems.
- author: Ian Berlot-Attwell, Xujie Si (Toronto).
