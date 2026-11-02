# gu2025proofoptimizer — ProofOptimizer: Training Language Models to Simplify Proofs without Human Demonstrations

Alex Gu, Bartosz Piotrowski, Fabian Gloeckle, Kaiyu Yang, Aram H. Markosyan (Meta FAIR; MIT CSAIL; École des Ponts)
arXiv 2025 · arXiv:2510.15700 (v1, 17 Oct 2025, read) · `pdf/gu2025proofoptimizer.pdf`

**Tier: T3** — unreviewed preprint. The methods are concrete: full pipeline, hyperparameters (App. J), prompts (App. K) and the exact proof-length function (App. L). The authors have a track record in Lean ML (Kaiyu Yang: LeanDojo). The simplification results use an unbiased min@k/red@k estimator over n > k samples on 194 miniF2F + 75 PutnamBench proofs. **The result that matters here — that training on simplified proofs improves a prover — is one pair of SFT runs, shown only as a figure, called "preliminary" in the body and "slightly higher" in §5.1, yet stated without qualification in the abstract.** No code or model release is stated.
**Relevance: 3** — Q8(b) directly, in Lean 4: shortest/minimised proofs as training data, with a downstream prover measurement. It also bears on Q6 (the paper's Lean length lexer treats dotted identifiers as atomic tokens) and on what minimisation does to proof content (collapse to single automation tactics).
**Read:** full text (§1–7, App. A–L; Figs. 5–7 from captions and text)

## Summary
ProofOptimizer is a 7B model (Qwen-2.5-7B-Instruct fine-tuned on ~1B Lean tokens) trained to shorten Lean 4 proofs without human simplification data. Its training set is 145K proofs by Goedel-Prover-V2-32B of 307K theorems extracted from auto-formalised proof sketches. It is trained by expert iteration (keep a Lean-verified simplification that is ≤ 0.8× the input length) or by GRPO with relative shortening as reward. At inference a linter drops no-op tactics, and the model is applied iteratively to the current shortest proof. With 8 iterations (64 samples, then 1024), average proof length falls 334 → 75 on miniF2F and 1,468 → 811 on PutnamBench. The per-proof average reductions are 87.9% and 57.2%, and Seed-Prover's four IMO 2025 proofs shrink 44–54%. Two downstream claims are made. First, SFT on simplified proofs gives about 2 points better miniF2F pass@32 than SFT on the same problems' original proofs. Second, simplified proofs often run faster, though some shortened proofs are >10× slower.

## Key points
- **E3 / Q8(b) — training a prover on simplified proofs (§5.1, Fig. 5):**
  - [V] Two SFT datasets over **identical problems**: Goedel-Prover-V2 proofs vs the same proofs simplified by ProofOptimizer-ExpIt, averaging 147 and 85 tokens (§5.1).
  - [V] Continued SFT from the same Lean base model with a standard NLL loss (§5.1). [P] The base model is Qwen-2.5-7B-Instruct fine-tuned on ~1B Lean tokens (App. A.1, J), so the downstream prover is **7B, autoregressive, fine-tuned (not pretrained)** on the variant data.
  - [V] Result: "slightly higher evaluation accuracy despite the two settings having identical training losses". The introduction quantifies it as "2% better performance on miniF2F", and the metric is miniF2F pass@32 at T = 0.8 (§1, §5.1, Fig. 5).
  - [P] The gain is **not tabulated**. Fig. 5's y-axis spans 59–63 pass@32, which is consistent with ~2 absolute points, but whether "2%" means points or relative is not stated. The comparison is **one run per arm**: no seeds, no confidence interval, and no count of SFT examples (§5.1, Fig. 5).
  - [P] Held fixed: the problems, the starting checkpoint, the loss, and apparently the step budget (both curves run to ~2,000 steps). **Not held fixed**: target tokens per example (85 vs 147, so the simplified arm trains on ~42% fewer proof tokens per example). The source problem set is not identified, so overlap with miniF2F is not ruled out in the text (§5.1).
  - [V] Training on the original proofs caused occasional loss spikes. Lowering the learning rate removed the spikes but "did not improve validation accuracy" (§5.1).
  - [V] The body frames both downstream benefits as "preliminary experiments suggesting" them (§1).
- **How much minimisation is available in RL-prover Lean proofs:**
  - [V] Single-shot: 63% shorter on miniF2F, and 26% on PutnamBench with 32 attempts. Test-time RL raises single-shot miniF2F to 72% (§1).
  - [V] Iterative: 334 → 75 and 1,468 → 811 average length, per-proof average reduction 87.9% / 57.2% (§4.3, Table 5).
  - [V] IMO 2025 (Seed-Prover): 43.8–53.8% shorter, at ~3,000 H100 GPU-hours per problem, with iterations and samples not fixed across problems (App. C.3).
  - [P] The abstract's 87%/57% are **per-proof average** reductions. The reduction in mean length is smaller (77.5% and 44.8% by my arithmetic from 334 → 75 and 1,468 → 811), because short proofs shrink proportionally more (§4.3).
- **What minimisation does to a Lean proof:**
  - [V] On miniF2F, a significant number of proofs minimise to one step, "typically … invoking one proof automation tactic" such as `linarith` (App. D).
  - [V] Some simplified proofs are much slower, being "notationally shorter" but using a slower method (e.g. `simp_all` expansions, `interval_cases` brute force) (§5.2, App. H.2).
  - [V] Optimising Lean heartbeats instead of length removes the slow-but-short proofs. The share of miniF2F proofs with >10% / >50% speedup rises from 114/194 and 56/194 to 138/194 and 81/194, at slightly longer proofs (§5.2.1).
  - [V] Repairing failed simplifications with Goedel-Prover-V2 makes proofs longer than the originals (§1, §4.2).
- [V] Expert iteration keeps multi-sample diversity (better @32), while GRPO RL improves @1 and collapses diversity (§1, §4.1).
- **Q6 — a Lean lexer with atomic names (App. L):**
  - [V] Proof length is counted by "a Lean-specific tokenizer" that "does not penalize long identifier names" and ignores comments and line breaks (§2).
  - [P] The App. L code builds a token from runs of alphanumerics plus `_`, `.` and `'`, so a qualified constant like `Finset.sum_range_succ` is one token. Each other character is its own token, except a fixed list of multi-character operators (`:=`, `<;>`, `←`, `=>`, …) that are re-joined.
- **Scale:**
  - [V] 7B model; base-model SFT on ~1B Lean tokens (App. A.1).
  - [V] 145K training proofs with mean length 334 (median 204, max 10,958) (§3.1, App. A.3).
  - [P] SFT uses 16 H100s at an effective batch of 64 (App. J).

## Verified quotes
> "reducing proof length by 87% on miniF2F, 57% on PutnamBench, and 49% on Seed-Prover’s IMO 2025 proofs."

> "Beyond conciseness, the simplified proofs check faster in Lean and further improve downstream prover performance when reused as training data for supervised finetuning."

> "Third, we conduct preliminary experiments suggesting two downstream benefits of proof shortening. Training our base model on shortened proofs leads to 2% better performance on miniF2F relative to training on unshortened proofs (Sec. 5.1)."

> "we prepare two datasets of identical problems, the first containing a set of proofs generated by Goedel-Prover-V2 and the second containing the same proofs simplified by ProofOptimizer-ExpIt."

> "The average proof length of the original and simplified proofs is 147 and 85, respectively."

> "We do continued supervised fine-tuning (SFT) starting from our base model (Sec. A.1) with a standard negative log-likelihood (NLL) loss."

> "As expected, the initial loss when using original proofs is higher, as models have not seen such long proofs during initial fine-tuning. However, the losses quickly converge."

> "Decreasing the learning rate mitigated these training loss spikes but did not improve validation accuracy."

> "showing that training on simplified proofs results in slightly higher evaluation accuracy despite the two settings having identical training losses."

> "miniF2F Pass@32 (T=0.8)"

> "fine-tune Qwen-2.5-7B-Instruct (Yang et al., 2024a) on around 1B Lean tokens on a combination of diverse math and Lean-related tasks"

> "a 7B parameter language model finetuned specifically for proof simplification"

> "The model successfully produces Lean proofs of 145K theorems, which we use as our dataset for training."

> "The minimum, Q1, median, Q3, and maximum proof lengths of our training dataset are 1, 103, 204, 411, and 10958. The mean is 334."

> "The length constraint is designed to encourage the model to learn more substantial simplifications rather than trivial ones."

> "shortening MiniF2F proofs by an average of 63% in a single shot and PutnamBench proofs by 26% with 32 attempts"

> "At inference time, test-time RL improves single-shot miniF2F performance to 72%."

> "average proof length is reduced from 334 → 75 and 1468 → 811, for an average per-proof reduction of 87.9%/57.2%."

> "36478 20506 43.8%"

> "8658 4002 53.8%"

> "In total, we used approximately 3000 H100 GPU hours per problem."

> "As this experiment aims to provide a simple demonstration of the potential of our approach rather than perform a controlled scientific study, we do not fix the number of iterations or samples per iteration across problems."

> "In miniF2F, there is a significant number of proofs that can be minimized to just one step, which typically boils down to invoking one proof automation tactic"

> "This is usually because the simplified proof is notationally shorter, but uses a slower approach to complete the proof."

> "with 138/194 and 81/194 miniF2F proofs showing a speedup over 10% and 50%, respectively (compared to 114/194 and 56/194 before using the length metric)."

> "Repairing incorrect simplifications from execution feedback with Goedel-Prover-V2 effectively corrects errors, but leads to repaired proofs even longer than the originals (Sec. 4.2)."

> "RL achieves the best single-sample performance but reduces multi-sample diversity."

> "the resulting models produce proofs that are correct yet suboptimal: convoluted, bloated with redundant steps, or reliant on unnecessarily strong automation where a simple step would suffice."

> "defined as the number of tokens produced by a Lean-specific tokenizer. Our proof length measure correlates with character count but does not penalize long identifier names, and it ignores comments and line breaks."

> "Goedel-Prover-V2-32B never found this single-tactic proof (with 64 samples) and instead produces proofs with many unnecessary subgoals"

> "For each round of SFT, we use an effective batch size of 64 (2 nodes, 8 H100/node, 4 gradient accumulation steps) and learning rate 1e-5."

## Methods and evidence
- Data / setting:
  - Goedel-Pset problems → 7B sketch model → 518K extracted `sorry` sub-theorems → 307K after an AUTO-tactic triviality filter → 145K proved by Goedel-Prover-V2-32B (4 attempts). This is the simplification training set (mean 334 lexer tokens).
  - Evaluation: shortest Goedel-Prover-V2 proofs of 194 miniF2F and 75 PutnamBench problems (Mathlib 4.19), plus Seed-Prover's 4 IMO 2025 proofs.
  - Downstream SFT: an unspecified problem set, original vs simplified proofs (147 vs 85 tokens).
- Baselines: Qwen2.5-7B/32B-Instruct, GPT-4o (± proof states), Gemini-2.5-Pro (± states); the base model; ExpIt vs RL vs test-time RL; repair vs resampling.
- Evaluation: min@k and red@k via an unbiased estimator (App. I). Downstream: miniF2F pass@32 at T = 0.8, one run per arm. Execution time via `lake env lean --profile`; heartbeats via `#count_heartbeats`.
- Artifacts: none stated.

## Limitations and caveats
- Conceded:
  - The downstream benefits are "preliminary".
  - Longer proofs remain hard to simplify.
  - The IMO experiment is a demonstration, not a controlled study.
  - The length metric misses sub-theorem statements and structure-level simplifications.
  - Shorter can be slower.
- Not conceded:
  - The abstract states the downstream prover gain without its "slight", single-run, figure-only character. → `claims_exceed_evidence`.
  - The SFT source problems and the SFT dataset size are not given, so neither miniF2F overlap nor the per-example token budget can be checked.
  - The simplified arm trains on fewer target tokens per example. The result cannot separate "shorter is better" from "less noise per step" or "fewer tokens to overfit".
  - The source proofs are **RL-prover outputs**, which the authors themselves describe as "bloated with redundant steps". The measured benefit is of de-bloating machine proofs. It is not evidence that human-written, already concise proofs (mathlib style) gain from further golfing.
- Scale validated: 7B autoregressive decoder, SFT/RL on top of ~1B Lean tokens, single-pass-scale data (145K proofs), Qwen tokenizer (~151k vocabulary). None of it is small-model, masked-diffusion, small-vocabulary or multi-epoch.

## Contradictions and tensions
- [[ghanem2024learning]] (round 3): independent, cross-domain agreement in direction. Both replace or learn from **verifier-checked shorter proofs** of the same problems and report a small gain: NeuRes 95.2% → 100.0% proven on SAT at 0.48M parameters; here ~2 points pass@32 at 7B. Both are single runs and neither is compute-matched, so this is a weak consensus.
- [[schmidt2024tokenization]], [[chirkova2023codebpe]] (Q4 "compression is not a proxy"): an analogous lesson one level up. Proof *length* is a convenient proxy for simplicity that has a measurable failure mode, short-but-slow proofs. Optimising heartbeats removes that failure at a small length cost. Shortness is not the objective, just as compression is not.
- [[references:first2023baldur]]: tension with repair-as-a-tool. Here, execution-feedback repair by Goedel-Prover-V2 undoes simplification (repaired proofs longer than originals). Repair and minimisation pull in opposite directions unless length is part of the repair objective.
- **Plan row E3 ("Whether shorter Lean proofs as training data improve a prover"):** **weak yes, at 7B SFT, for de-bloated RL-prover proofs.** Identical problems, the same starting model and the same loss give ~2 points of miniF2F pass@32 in one run. No seeds or tabulated numbers, and target tokens are not matched. The paper also shows *how* Lean proofs get shorter: they often collapse into a single automation tactic. That is a content change, not just a length change.

## Open questions
- Does the SFT gain survive seeds, a token-matched control, and a problem set disjoint from miniF2F?
- Is the gain from removing *redundant* steps (unused `have`s, `nlinarith` hint lists) or from swapping explicit reasoning for automation? The two have opposite implications for premise-conditioned models.
- **For the regime:** Three implications for a 50–100M, ~2k-vocabulary, de Bruijn Lean action model conditioned on BASE:
  - (a) The only Lean evidence that minimised proofs help training is a ~2-point, single-run SFT effect at 7B on de-bloated RL-prover output. SCMD's gold proofs are mathlib's human proofs, which are already comparatively terse, so the expected headroom is smaller. That is an inference, not a measurement.
  - (b) Lean minimisation typically *replaces explicit steps with one automation tactic* (App. D). In SCMD's setting that deletes explicit BASE citations and moves the proof onto the ambient simp/automation floor. That floor is the R7 / GAP-M7-007 mechanism, where a one-word tactic already closes 26.5% of held-out targets. Golfed targets would therefore weaken the selection-and-arrangement signal that C1 rests on. A "minimal proof" filter for SCMD would have to be *premise-preserving*, e.g. minimise length subject to not reducing the set of BASE slots cited.
  - (c) The paper's length lexer (identifier runs including `.` as single tokens, operators re-joined) is an existence proof of the "atomic constants, split punctuation" rule that Q6 asks about. It is a measuring device here, not a tested model tokenizer.

  All three are **extrapolations**; nothing here is at the regime's scale or objective.

## Leads for next round
- term: proof simplification / proof golfing; min@k and red@k; heartbeat-optimised proofs; premise-preserving minimisation (my term, not the paper's).
- cited: Ahuja et al. 2024 ImProver (inference-time proof optimisation with GPT-4o and proof states); Frieder et al. 2024, "Data for mathematical copilots: better ways of presenting proofs for machine learning"; Polu & Sutskever 2020 GPT-f (23 Metamath proofs shorter than the library's; plan row C2); Vyskočil, Stanovský & Urban 2010 (proof compression by invention of new definitions: library learning as compression); Kinyon 2018 (proof simplification in ATP); Zhou et al. 2024 REFACTOR (extracting theorems from proofs); Wang et al. 2023 LEGO-Prover (growing libraries); Berlot-Attwell et al. 2024 (plan row D3).
- author: Alex Gu, Kaiyu Yang, Fabian Gloeckle (Meta FAIR Lean group).
