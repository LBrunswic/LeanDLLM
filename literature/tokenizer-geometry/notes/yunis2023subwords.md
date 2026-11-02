# yunis2023subwords — Subwords as Skills: Tokenization for Sparse-Reward Reinforcement Learning

David Yunis, Justin Jung, Falcon Z. Dai, Matthew R. Walter (TTI-Chicago; Springtail.ai; Symbolica AI)
NeurIPS 2024 (38th Conference on Neural Information Processing Systems) · arXiv:2309.04459 · `pdf/yunis2023subwords.pdf` — **the archived text is the NeurIPS 2024 proceedings copy, fetched manually from proceedings.neurips.cc**, not the arXiv v1 the KB record was created from. The arXiv abstract in `refs.jsonl` (k-means + BPE, "several challenging sparse-reward domains") is an earlier framing; everything below is from the proceedings text.

**Tier: T2** — peer-reviewed at NeurIPS 2024, code released, 5 seeds with mean ± sd, and a four-way hyperparameter ablation (k, L, N_min, tokenizer algorithm). Against it: every return result is figure-only (no numeric table), standard deviations are large and some seeds reach zero reward, one transfer pair only, and nothing in this KB reproduces it.
**Relevance: 2** — Q7 (how to build an action vocabulary; BPE over actions as macro-action discovery). Cross-domain: RL with a tiny MLP policy, not a language or diffusion model.
**Read:** full text (§1–5, App. A–E, NeurIPS checklist)

## Summary
The paper turns BPE into a skill-extraction method for sparse-reward RL. Continuous actions from demonstrations are discretised by k-means (default k = 2 × action degrees of freedom). BPE is then run on the resulting action "strings" to a very large merge budget, and the vocabulary is **pruned** to a handful of long units: the first N_min subwords of the target length L (default 16 skills of length 10), falling back to length L−1 only if too few exist. A SAC-discrete policy (4-layer, 256-unit MLP) then acts in this skill space, executing each skill open-loop. On AntMaze, Kitchen and CoinRun it explores and scores where most baselines score zero. Skill extraction takes seconds instead of hours, and rollouts are ~100× cheaper because no generative model runs per step. Ablations show that too many skills make exploration harder, very short skills (L = 5) hurt on AntMaze, more clusters shorten skills, and Unigram works worse than BPE or WordPiece.

## Key points
- [V] The final action vocabulary is **not** the BPE vocabulary. BPE runs to a large N_max; the policy's vocabulary is then pruned to the first N_min subwords of length L, taking shorter ones only when too few long ones exist. Primitive actions are dropped (§3.3, Alg. 1).
- [V] Stated reason for pruning: nested BPE intermediates are redundant, and redundant actions "compete for probability mass", which harms exploration and optimisation (§3.3).
- [V] Defaults: k = 2 × d_act clusters, N_min = 16, L = 10, and N_max set high enough that enough length-10 skills always exist (§4.1, App. A.4). [P] The text layer prints N_max as "106", which is 10^6 with the superscript flattened by pdftotext. L = 10 was chosen to match the SSP baseline's skill length, not tuned (§4.1).
- [V] Vocabulary-size ablation over N_min ∈ {8, 16, 32, 64} (values from the Fig. 9 legend). Larger vocabularies make RL harder on AntMaze. Kitchen is described as noisy throughout (§4.5, Fig. 9).
- [V] The trade-off stated for vocabulary size: too many units give too many paths to explore, too few may omit a needed skill (§4.5).
- [V] Skill-length ablation over L ∈ {5, 10, 15, 20} (Fig. 8 legend). Cluster ablation k ∈ {8, 16, 32, 64} on AntMaze (d_act = 8) and {9, 18, 36, 72} on Kitchen (d_act = 9) (Fig. 7). Most values are acceptable, but L = 5 makes RL harder on AntMaze. The authors say long subwords give temporal abstraction but can "get stuck" for many transitions (§4.5, Fig. 8).
- [V] Larger k produces shorter skills, because fewer long subwords recur. Hopper: finer discretisation helps up to a point, then hurts, and every discretised run is worse than continuous actions (§4.5 Fig. 7; App. D Fig. 15).
- [V] BPE and WordPiece are interchangeable, and Unigram is worse. The stated reason is that Unigram's vocabulary is not hierarchically nested, so taking the first N_min subwords of length L no longer selects the most frequent behaviour (§4.5, Fig. 10).
- [P] Random-policy demonstrations come close to expert ones on dense-reward Hopper (App. E, Fig. 16). [V] The explanation given is that random data yields few common subwords, so the skills come out short.
- [V] Timing on AntMaze-Medium (s): skill generation SSP 130000±1800, SFP 8000±500, SaS 3±1. Online rollout SSP 0.9±0.05, SFP 4.1±0.1, SaS 0.007±0.0006 (Table 1).
- [V] Transfer: skills extracted from AntMaze-Medium work on AntMaze-U with 1% of the demonstrations ("down to 10 trajectories"), and performance is "fairly stable". This is one transfer pair (§4.4, Fig. 6).
- [V] Policy is a 4-layer MLP with 256 hidden units. Results are mean ± sd over 5 seeds (App. A.2, §4.1).
- [P] Headline vs table: the abstract's "1000×" (skill extraction) and "100×" (inference) are *understatements* of Table 1 (≈43,000× and ≈130× vs SSP). Return curves are figure-only, and the abstract's "strong performance" includes CoinRun, where the text only claims to be "competitive" (§4.1). No overclaim found.

## Verified quotes
> "However, in reinforcement learning redundancy in the action space of a policy will result in a large number of similar actions that compete for probability mass, making exploration and optimization difficult. Thus, we prune the BPE vocabulary to a much smaller size."

> "To prune our vocabulary to a size Nmin , we choose a desired maximum length of skills, say L = 10 actions long. For our pruned vocabulary, we take the first Nmin subwords of length L that were found by BPE."

> "As defaults for our method, we use k = 2 × dact and Nmin = 16."

> "so that we always find sufficiently many skills with the desired length L = 10, which we choose to be comparable with SSP’s length 10."

> "For AntMazes and Kitchen, we choose defaults of k = 2 × dact , L = 10, Nmax = 106 and Nmin = 16."

> "A large vocabulary results in too many paths for the policy to explore well, but a vocabulary that is too small may not include all the skills necessary to represent a good policy for the task."

> "We see in Figure 9 that larger vocabulary sizes do in fact make RL more difficult in AntMaze."

> "Long subwords lead to more temporal abstraction and easier credit-assignment for the policy, but long subwords can also get stuck for many transitions, possibly leading to poor exploration."

> "we see that different values are also acceptable, though L = 5 makes RL more difficult in AntMaze."

> "significantly larger values of k lead to shorter skills as there are fewer and fewer common subwords with the desired length L."

> "In any case, all runs are worse than training on continuous actions."

> "We see in Figure 10 that BPE and WordPiece are somewhat interchangeable, but that performance suffers with Unigram. This is likely because, unlike BPE and WordPiece, Unigram does not discover a hierarchically structured vocabulary where shorter subwords are contained in longer subwords."

> "What is likely happening here is that random demonstrations do not have enough common subwords, so the discovered subwords are quite short in length."

> "SSP 130000±1800 0.9±0.05"

> "SFP 8000±500 4.1±0.1"

> "SaS 3±1 0.007±0.0006"

> "with varying percentages of demonstrations (down to 10 trajectories) performance is fairly stable."

> "Even with 1% of the data, our method extracts useful skills"

> "Figure 9: Results for different choices of vocabulary size Nmin , where the default setting is Nmin = 16."

> "16 8 32 64" — §4.5 Fig. 9 legend (also Fig. 7 AntMaze)

> "10 5 15 20" — §4.5 Fig. 8 legend

> "18 9 36 72" — §4.5 Fig. 7 Kitchen legend

> "For AntMaze, DoF = dact = 8, Kitchen DoF = dact = 9, and the default setting is k = 2 × dact ."

> "For the model, we choose a 4-layer MLP with 256 hidden units in each layer."

> "We report mean and standard deviation across five seeds."

> "The large standard deviations are due to the fact that we can only run a small number of seeds and some seeds fail to achieve any reward"

> "We show strong performance over baselines, which mostly achieve 0 return, except for in CoinRun where we are competitive."

> "38th Conference on Neural Information Processing Systems (NeurIPS 2024)."

## Methods and evidence
- Data / setting: D4RL AntMaze (U/M/L; 8-DoF, filtered to drop 10-step "jitter" chunks), Kitchen (9-DoF, human VR demos of other subtask orders), and CoinRun (discrete actions, demos from ~100 "easy" levels, RL on 10 "hard" levels). Also Hopper (dense reward) in App. D/E. Horizons are 280–1000 steps. Action-only demonstrations, with no observations or rewards used for skill extraction.
- Baselines: SAC, SAC-discrete on the k-means actions, SSP (VAE skills of length 10, official code, tuned), SFP (state-free prior, official code, *not* tuned because of its cost), and SPiRL/OPAL (observation-conditioned; OPAL numbers taken from its paper).
- Evaluation: 5 seeds, mean ± sd, return curves only. Ablations over k, L, N_min and the tokenizer on AntMaze-M and Kitchen. Exploration is visualised by state-visitation maps.
- Artifacts: code at github.com/dyunis/subwords_as_skills (the NeurIPS checklist's "will release if accepted" wording is stale; the link is in the text).

## Limitations and caveats
- Conceded: discretisation removes resolution (every Hopper run is worse than continuous), execution is open-loop, and the method assumes demonstration fragments can be recomposed to solve the new task (§3.3, §5).
- Conceded: large seed variance, and Kitchen ablations are noisy (§4.1, §4.5).
- Not conceded: every hyperparameter default is matched to a baseline (L = 10 = SSP) rather than tuned. The ablations are read from curves with no numeric summary, so "harder" and "acceptable" cannot be quantified.
- Scale: a 4-layer MLP with 256 units and a 16-way action head over k = 16–18 primitives. Nothing here is a language model, a supervised/denoising objective, or a vocabulary above ~64 units. The mechanism the authors credit (exploration and credit assignment in sparse-reward RL) has no counterpart in teacher-forced or masked-denoising training.

## Contradictions and tensions
- [[chirkova2023codebpe]] — the same trade-off seen from generation. There, a wrong long composite token "commits the rest of the line"; here, long skills "get stuck for many transitions". Both find that longer units buy abstraction at a cost in recoverability. Confirms the direction in a second domain.
- [[huang2025over]] — consistent. A small policy benefits from a *small, coarse* output action set (16 units), and more output units hurt. Huang finds the same small-model output-vocabulary penalty on a CFG task.
- [[gowda2020finding]] — consistent in spirit. More classes means fewer examples per class, which hurts under limited data. Yunis's "compete for probability mass" is the RL version of the class-imbalance argument.
- [[schmidt2024tokenization]] / [[dagan2024getting]] — not in conflict. SaS never optimises compression. It picks units by *length at fixed count*, which fits the KB's Q4 conclusion that compression is not the objective.
- [[provilkov2020bpe]] — tension in how nested units are treated. BPE-dropout keeps the intermediates and samples among them. SaS deletes them, because in an action space redundancy is a cost, not an augmentation.

## Open questions
- Does pruning to "long units only" transfer to a supervised action model, where the model can always fall back on primitives? Or is it specific to exploration under sparse reward?
- The concurrent work [80] (PRISE) applies the same BPE idea to imitation/transfer learning. Does the vocabulary-size trade-off hold there, where there is no exploration term?
- For the regime: the transferable lesson is about the *output* action alphabet, not the tokenizer. A 50–100M Lean action model could mine frequent tactic n-grams (e.g. recurring `simp only [...]`/`ring`/`linarith` chains over a tactic-level primitive alphabet) with BPE and add them as macro-actions. SaS's own evidence says to add *few* of them (N_min ≈ 16–64), to prefer long ones, and to avoid nested near-duplicates that split probability mass. That split matters under a tied ~2k-vocab head and alongside SCMD's pointer logits, where R9 already names logit competition. The mechanism SaS credits, though, is RL exploration and credit assignment, which a teacher-forced or masked-denoising action model does not have. SaS was validated with a 256-unit MLP, 16 actions and 5 seeds, so for the regime this is an **extrapolation**, not a finding at comparable scale.

## Leads for next round
- term: temporal action abstraction; macro-actions; action quantization; "skill vocabulary pruning"; hierarchically nested vocabulary (as the property Unigram lacks).
- cited: [80] Zheng et al. 2024, *PRISE: Learning temporal action abstractions as a sequence compression problem* (arXiv:2402.10450). This is BPE over actions for multitask imitation, the closest to a supervised action LM. [41] Lange & Faisal 2019, *Semantic RL with action grammars* (grammar induction over actions, ever-growing vocabulary). [68] Shafiullah et al. 2022, *Behavior Transformers* (k-means action binning with residual correction). [18] Dadashi et al. 2022, *action quantization from demonstrations*.
- author: David Yunis / Matthew Walter (TTI-Chicago); Ruijie Zheng / Andrey Kolobov (PRISE).
