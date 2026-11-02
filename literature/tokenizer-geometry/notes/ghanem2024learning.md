# ghanem2024learning — Learning Better Representations From Less Data For Propositional Satisfiability

Mohamed Ghanem, Frederik Schmitt, Julian Siber, Bernd Finkbeiner (CISPA Helmholtz Center for Information Security)
NeurIPS 2024 (the text carries the "38th Conference on Neural Information Processing Systems (NeurIPS 2024)" footer; the KB metadata lists it as a preprint) · arXiv:2402.08365 (v3 read) · `pdf/ghanem2024learning.pdf`

**Tier: T3** — peer-reviewed (NeurIPS 2024), code released (github.com/Oschart/NeuRes), and the model is parameter-matched to its baseline to within 128 parameters. It is held at T3 for a notable methodological weakness in the headline claim. "Orders of magnitude less training data" rests on comparing NeuRes trained on 16K formulas with **NeuroSAT's published numbers** (cited as [43], trained on millions). No equal-data classification-only baseline is run, and there is no data-scaling curve. Every result is a single run with no variance. The proof-shortening result, which is the one this row needs, *is* within-paper controlled on data (same 8K formulas), but it too is a single run.
**Relevance: 2** — Q8(b) cross-domain (iteratively self-shortened target certificates as training data) and Q7 (an action model whose actions are *pointer selections over a dynamic set* — clause pairs from a growing clause pool — trained for 50 epochs on 8K–16K instances).
**Read:** full text (§1–10, App. A–E)

## Summary
NeuRes is a neuro-symbolic SAT model. A NeuroSAT-style message-passing GNN (d = 128) embeds a CNF formula. An attention head then autoregressively **selects pairs of clauses** to resolve, appending each derived clause to the pool and re-embedding. In parallel, an MLP decodes a candidate truth assignment. Every output is a checkable certificate: a resolution proof ending in the empty clause, or a satisfying assignment. Training is teacher-forced on BooleForce solver proofs, with a time-discounted loss. Three pair-selection heads are compared, and full self-attention over clause pairs with dynamic re-embedding is best (95.2% proven). A **bootstrapped expert-iteration** step then pre-rolls each training problem with the model and, when the model's proof is shorter, **replaces the teacher proof** in the dataset. This cuts the training set's total proof steps by 31.85%, lifts the test success rate to 100.0%, and lowers the proof-length ratio to the teacher from 1.67 to 1.15. The full model (8K unsat + 8K sat formulas) proves 98.2% of SR(40) problems. The paper compares this with NeuroSAT's published 85% prediction accuracy after training on millions of problems.

## Key points
- **E4 / Q8(b) — does shortening the targets help? (§6.2, Tables 1–2, App. C):**
  - [V] Before bootstrapping, the best variant (Full-Attn, dynamic embeddings) proves 95.2% of 10K unseen unsat SR(U(10,40)) formulas, with proof length 1.67× the teacher's, after training on 8K formulas (§6.1, Table 1).
  - [V] With bootstrapped teacher replacement: success rate 100.0%, p-Len 1.15. 90.08% of training proofs were reduced, with average reduction 33.51% (max 86.11%) and average reduction depth 6.6 (max 23), and the dataset's total proof steps fell 31.85% (Table 2).
  - [P] Effect of shortened targets at **fixed training data** (8K formulas): +4.8 points proven (95.2 → 100.0) and proof length 1.67× → 1.15× teacher (Table 1 vs Table 2). This is my pairing of the two tables. The paper does not state that the two runs share every other setting (number of epochs, pre-roll cost), and each is a single run.
  - [P] p-Len is computed only over solved formulas (§6). The bootstrapped model solves all of them, including harder ones, so its lower p-Len is if anything conservative.
  - [V] Even without bootstrapping, plain teacher forcing already produces shorter-than-teacher proofs for ~18% of teacher proofs (17.82% train, 18.29% test), at a 23.55% average reduction on those. That is only 3.07% of total steps (§6.2, App. C, Table 5).
  - [V] Mechanism as stated: "we maximize the likelihood of the shorter proof". The model "progressively becomes its own teacher by exploiting redundancies in the teacher algorithm" (§6.2).
  - [P] The paper does **not** measure data efficiency *of shortening*. There is no training-set-size sweep with and without bootstrapping. Its data-efficiency claim is about certificate supervision vs single-bit classification, not about shorter targets (§7).
- **Data-efficiency headline (§7, Table 3):**
  - [V] The full model (8K unsat + 8K sat) proves 96.8% sat, 99.6% unsat, 98.2% total. It predicts satisfiability correctly 91.65% of the time with an MLP on top, against NeuroSAT's 70% sat proven and 85% predicted (Table 3).
  - [V] The authors' framing: NeuroSAT "was trained on millions of formulas while NeuRes was trained on only 16K formulas" (§7).
  - [P] The NeuroSAT row is cited from the original paper ([43]), not re-trained at 16K. "Orders of magnitude less data" is therefore a cross-paper comparison, not a controlled data-efficiency result. → `claims_exceed_evidence`.
- **Q7 — actions as pointers over a set:**
  - [P] The action space is not a token vocabulary. Each step is an attention "pointer" over the current clause pool (n×n scores for Full-Attn, with invalid pairs masked). Derived clauses are appended to that pool and all clause embeddings are updated (§4.2–4.3).
  - [V] Dynamic re-embedding beats static for all three heads: Full-Attn 95.2% vs 25.38% proven (§6.1, Table 1).
  - [V] Taking the top-3 pairs per forward pass (then pruning steps not connected to the empty clause) cuts p-Len to 0.57 and model calls to 0.49 of teacher length, with 99.9% proven (§8, Table 4).
- **Scale:**
  - [V] d = 128; 479,104 parameters in total (a 429,824-parameter GNN plus a 49,280-parameter attention/assignment head), 128 more than NeuroSAT (§5.3, App. E).
  - [V] Training: batch size 1, Adam, **50 epochs**, about six days on one A100 (§5.3).
  - [V] Data: 8K unsat formulas for §6, 8K + 8K for §7. Synthetic SR(U(10,40)), with formulas up to 5× more variables at test (§6, §7, §9).

## Verified quotes
> "By combining certificate-driven training and expert iteration, our model learns better representations than models trained for classification only, with a much higher data efficiency – requiring orders of magnitude less training data."

> "This enables our model to reduce a dataset of proofs generated by an advanced solver by ∼32% after training on it with no extra guidance."

> "We pre-roll each input problem using model actions only, and whenever the model proof is shorter than the teacher’s, it replaces the teacher’s proof in the dataset."

> "In other words, we maximize the likelihood of the shorter proof."

> "In doing so iteratively, the model progressively becomes its own teacher by exploiting redundancies in the teacher algorithm."

> "For experiments in this section, we train on 8K unsat formulas in SR(U (10, 40)) and test our models on 10K unseen formulas belonging to the same distribution."

> "F ULL -ATTN 25.38 1.61 95.2 1.67"

> "M AX : 23, AVG : 6.6"

> "M AX : 86.11, AVG : 33.51"

> "P ROOFS R EDUCED (%) 90.08 T OTAL R EDUCTION (%) 31.85 P -L EN 1.15 S UCCESS R ATE (%) 100.0"

> "We find that bootstrapping results in notable gains in terms of both success rate and optimality."

> "Note that we measure p-Len only for solved formulas to avoid diluting the average with resolution trails that timed out."

> "on average, our previous best performer trained with regular teacher-forcing manages to shorten ∼18% of teacher proofs by a notable factor (cf. Appendix C)."

> "T RAIN 17.82 86.11 23.55 3.07"

> "T EST 18.29 76.4 23.65 3.15"

> "N EU R ES 96.8 99.6 98.2 84.28 99.2 91.65"

> "N EURO SAT [43] 70 - - 73 96 85"

> "trained on millions of formulas while NeuRes was trained on only 16K formulas."

> "T OP -3 0.57 0.49 99.9"

> "In the experiments we fix the embedding dimension to 128."

> "We train our models with a batch size of 1 and the Adam optimizer [29] for 50 epochs which took about six days on a single NVIDIA A100 GPU."

> "Total NeuRes size = 429, 824 + 49, 280 = 479, 104 parameters"

> "We use a limit of 4 on this ratio as a timeout to avoid simply brute-forcing a resolution proof."

> "In both types of episodes, step-wise losses are weighted by a time-horizon discounting factor γ < 1.0 over the whole episode."

> "38th Conference on Neural Information Processing Systems (NeurIPS 2024)."

## Methods and evidence
- Data / setting: synthetic SR(n) CNF formulas (the NeuroSAT generator), n ~ U(10, 40) for training, with BooleForce teacher proofs and assignments. Unsat-only experiments use 8K train / 10K test; the full solver uses 8K unsat + 8K sat. OOD evaluation goes up to 5× more variables (SR(40) … SR(200)).
- Model: LSTM-GNN message passing (32 rounds in §6.1) with static or dynamic clause embeddings. The pair selectors are cascaded, full self-attention (masked to resolvable pairs) and variable-anchored attention, plus a sigmoid-MLP assignment decoder. The loss is teacher-forced cross-entropy discounted by γ^(T−t), γ = 0.99. Training: batch 1, Adam, LR linearly annealed 5e-5 → 0, 50 epochs.
- Baselines: NeuroSAT (published numbers); internal variants (three heads × static/dynamic embeddings; with vs without bootstrapping; fan-out 1/3/5).
- Evaluation: % proven (timeout at 4× teacher proof length for unsat, 2|V| trials for sat), p-Len relative to teacher over solved formulas, and a satisfiability-prediction accuracy. **Single run per configuration; no variance.**
- Artifacts: code released (github.com/Oschart/NeuRes).

## Limitations and caveats
- Conceded: it does not outperform industrial solvers; the Python prototype is slower than BooleForce (App. D). The authors also conjecture why the model shortens test proofs slightly better than training proofs, without confirming it (App. C).
- Not conceded:
  - The data-efficiency headline is a cross-paper comparison with NeuroSAT trained at a different data scale, not an equal-data or data-sweep experiment. → `claims_exceed_evidence`.
  - The bootstrapping gain is a single run. The paper does not state that the non-bootstrapped and bootstrapped runs share every other setting.
  - The domain is synthetic random SAT (SR distribution). Shorter resolution proofs are also cheaper and have no "automation tactic" escape hatch. In SAT, shortening removes genuine redundancy. In Lean, shortening can move work into automation (see [[gu2025proofoptimizer]]).
- Scale validated: 0.48M parameters, d = 128, GNN + attention pointer head, no token vocabulary, 8K–16K synthetic instances, **50 epochs**. That is the only multi-epoch small-data arm among this row's papers, but at ~100–200× fewer parameters than the regime, on a non-linguistic domain.

## Contradictions and tensions
- [[gu2025proofoptimizer]] (round 3): same direction, different domain. Both learn from verifier-checked shorter proofs of the same problems and see a small gain: here +4.8 points proven at 0.48M; there ~2 points pass@32 at 7B SFT. Both are single runs and neither is compute-matched. It is a weak two-source consensus that verified-shorter targets do not hurt and may help. The mechanisms differ: SAT shortening removes redundant resolutions; Lean shortening often substitutes automation.
- [[huang2025over]]: the only other multi-epoch small-model arm in the KB is Huang's 10-epoch synthetic CFG study. NeuRes adds a 50-epoch, 8K-instance regime in which self-generated targets keep improving. It is not a vocabulary result, so the link is to the repetition regime only.
- [[references:yang2019astactic]] (grammar-as-action lane), by contrast: ASTactic's actions are grammar productions with learned rows. NeuRes is a clean instance of the other design: an action model whose "vocabulary" is the input set itself, selected by attention, with no learned token rows for the objects selected. That is the shape of SCMD's pointer head over BASE.
- **Plan row E4 ("Whether iteratively shortened targets improve learning"):** **yes in this setting, modestly, single-run.** At fixed 8K training formulas, replacing teacher proofs with the model's verified shorter proofs raised test success 95.2% → 100.0% and cut proof length 1.67× → 1.15× teacher, while shrinking the dataset's proof steps by 31.85%. The paper's "data efficiency" claim belongs to certificate supervision, not to shortening, and is not equal-data controlled.

## Open questions
- Does the bootstrapping gain survive seeds and a matched-compute control (the same number of extra epochs without teacher replacement)?
- Is the gain from *shorter* targets or from *self-generated* (on-policy, lower-entropy) targets? Replacing teacher proofs with the model's own equally long proofs would separate the two.
- **For the regime:** For a 50–100M, ~2k-vocabulary, de Bruijn Lean action model trained ~100 epochs on ~21M tokens, NeuRes is the closest *data* regime in this row: small data, 50 epochs, pointer actions over a set, verifier-checked targets. It shows that expert-iteration replacement of gold targets with verified shorter self-proofs can keep improving a model across many epochs on a fixed small instance set. For SCMD that suggests a between-epoch data refresh: replace a mathlib gold proof when a verified model proof is shorter.

  Two constraints come from outside this paper. First, in Lean "shorter" must be premise-preserving, or the refresh migrates proofs onto the ambient automation floor (see [[gu2025proofoptimizer]] and GAP-M7-007). Second, the replaced target must be checked by S3's verifier. This is **comparable in data and epochs but not in model size (0.48M), modality (GNN, no vocabulary) or domain (random SAT)**, so any transfer is an extrapolation.

## Leads for next round
- term: expert iteration / bootstrapped teacher replacement; certificate-driven training; self-improving targets; pointer selection over a growing set (dynamic clause pool).
- cited: Anthony et al. 2017 (ExIt); Polu et al. 2023 (statement curriculum learning, expert iteration in Lean); Selsam et al. 2019 NeuroSAT; Vinyals et al. 2015 pointer networks; Firoiu et al. 2021 (training a first-order prover from synthetic data); Heule 2021 (proofs of unsatisfiability).
- author: Frederik Schmitt, Bernd Finkbeiner (CISPA): neural circuit synthesis and LTL, the same verifier-in-the-loop line.
