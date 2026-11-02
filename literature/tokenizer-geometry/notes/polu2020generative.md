# polu2020generative — Generative Language Modeling for Automated Theorem Proving

Stanislas Polu, Ilya Sutskever (OpenAI)
arXiv 2020 (preprint; the PDF is headed "Preprint. Under review.") · arXiv:2009.03393v1 · `pdf/polu2020generative.pdf`

**Tier: T3** — an unreviewed preprint, but the methods are concrete (data format, objective, search hyperparameters, evaluation protocol, a held-out test set) from a group with a track record. Its claims mostly match its tables. Against it: **every cell is a single training run**. The authors themselves call a 0.26-point difference "within typical variance" without quantifying the variance. There is no tokenizer ablation, and no code or data is released (a proof assistant and 23 upstreamed proofs are the public artifacts). GPT-f is the direct ancestor of later LM provers, but no such follow-up is in this KB, so `replicated` is not claimed here.
**Relevance: 2** — Q6 (a formal language tokenized with an *unspecialised* web BPE, and the authors' remark that specialisation looked better); Q7 (the action is a premise *statement* plus substitutions, i.e. content-addressed, not a label); Q8(b) (proof shortening appears as an *output*, not as training data); plus a multi-epoch observation (~18 epochs, overfitting harmless to valid performance). Its tokenizer content is thin, and it does not reach the regime's scale.
**Read:** full text (§1–7, App. A–B)

## Summary
GPT-f is a decoder-only Transformer (160M–1.5B; the largest main model is 774M, 36 layers) trained to generate a Metamath proof step given a goal. The step is serialised as `GOAL <goal> PROOFSTEP <theorem statement> {{ var : term }}…`. Proofs are found by best-first search over the cumulative log-probability of sampled tactics, later guided by a learned value function trained on the outcomes of the model's own searches (expert-iteration style). The set.mm dataset has ~3M proof steps for ~38k theorems (~1B tokens with ~1% synthetic arithmetic/ring proofs), and models are trained for ~18 epochs with early stopping. Pre-training helps a lot: at 700M, 31.58% from scratch vs 39.61% on CommonCrawl, 41.55% on GitHub and 42.56% on WebMath (GitHub+arXiv+Math StackExchange). Model size helps up to 700M and then plateaus at 1.5B. Two value-function iterations reach 47.21%, and a larger search budget reaches 56.22% on the held-out test set (vs 21.16% for MetaGen-IL). The tokenizer is GPT-3's BPE, used unchanged on formal text. Proof shortening is reported as a by-product: 23 GPT-f proofs shorter than set.mm's were accepted upstream.

## Key points
- [V] **Tokenizer:** GPT-3's BPE, the same tokenization for text, code and formal statements. No ablation. The authors say "preliminary experimental results demonstrate possible gains with specialized tokenization techniques" and do not report them (§5).
- [S] GPT-3's BPE (`p50k_base`) has ~50k tokens (per [[singh2024tokenization]] Fig. 14 caption, not stated in this paper).
- [V] **Action representation:** a tactic is "a theorem and substitutions that unify to a goal" (glossary). In the serialised step, the applied theorem is written **as its statement** (`[[ hypotheses ]] |- conclusion`) followed by `{{ var : term }}` substitutions, not as a label (§3.2 JSON, §4.2 sample). The goal can be deduced from the (theorem, substitution) pair (§3.1).
- [V] **Data:** ~3M proof steps for ~38k theorems. Validation and test sets are each ~1k proofs (~90k steps). The augmented dataset is ~1B tokens, of which ~1% is synthetic (§3.2, §4.6.3, §5). Proof steps are deduplicated at the proof level (§4.7.1).
- [V] **Repetition:** training runs for at most 32B tokens with early stopping at minimum validation loss. Main models see 13–18B tokens, "∼ 18 epochs" (§5, Tables 5–8).
- [V] **Overfitting is benign for the policy, harmful for self-training:** "overfitting on the train set does not generally appear to negatively impact performance on the valid set (and can even often help noticeably if not too catastrophic)", but "it dramatically hurts our iterative training process" (§5.4).
- [V] **Model size, from scratch (augmented data):** 160M 28.96%, 400M 30.23%, 700M 31.58%. Perplexity is essentially flat (1.041 / 1.042 / 1.040) (Table 6).
- [V] **Size saturates on this data:** WebMath-pretrained 160M 34.79%, 400M 39.94%, 700M 42.56%, **1.5B 42.39%**. The authors suggest the limited training set as one possible cause (Table 8, §5.3).
- [V] **Pre-training data:** at 160M, from scratch 28.96 → CommonCrawl 32.34 → GitHub 33.61 → WebMath 34.79. At 700M: 31.58 → 39.61 → 41.55 → 42.56 (Table 7). The effect is larger at the larger model. Single runs.
- [V] **Synthetic data:** ~1% synthetic proofs is roughly neutral at 160M (29.22 raw vs 28.96 augmented from scratch; 34.12 vs 34.79 WebMath) and +2.28 at 700M (40.28 vs 42.56). Raising it to 5% "hurt performance" (§4.6.3, Tables 5, 10). With 100 synthetic 9-digit-addition proofs in training, test accuracy on that task goes from 13% to 78% at 160M (Table 11).
- [V] **Iterated self-training:** 160M policy+value 34.79 → 39.27 → 40.70; 700M 42.56 → 44.59 → 47.21. Adding found proofs to training alone (policy only): 38.17 → 38.34 and 42.23 → 43.15 (Table 9).
- [V] **Proof shortening is an output, not a data intervention:** 23 shortened proofs were contributed to set.mm, found by sampling proofs and comparing their length to the library's (§6.1). A community reviewer notes this came after a "global minimization" of the library. **No experiment trains on shortest or minimised proofs.** The found proofs added in the policy-only iterations are selected by being found, not by length.
- [V] Test-set result: 56.22% at a=32, d=256 vs 21.16% for MetaGen-IL (§1.1, §5.6).
- [P] Metamath is chosen partly because each proof step is context-free: the goal plus the list of prior theorem statements fully define the state (§3). Its proofs are ~10–20× longer than informal text, against ~1–3× for Coq/HOL Light/Lean ("de Bruijn factor", a length ratio unrelated to de Bruijn indices).

## Verified quotes
> "The models are trained with the BPE encoding reported in [21], the same tokenization being used for text, code or formalized statements. We leave as future work a thorough ablation of the encoding as preliminary experimental results demonstrate possible gains with specialized tokenization techniques."

> "We use decoder-only Transformers similar to GPT-2 [20] and GPT-3 [21]. The largest model we study has 36 layers and 774m trainable parameters."

> "A theorem and substitutions that unify to a goal."

> "Additionally since the substituted theorem must unify to the current goal, the current goal can be deduced from the tactic itself (theorem and substitution pair)"

> "The proofstep objective we use for training is a conditional language modeling objective that is asked to generate the PROOFSTEP given a GOAL"

> "PROOFSTEP [[ |- ( ph -> ps ) |- ( ph -> ch ) |- ( ( ps /\ ch ) -> th ) ]] |- ( ph -> th ) {{ ch :"

> "The dataset contains ∼ 3m of such proof steps for ∼ 38k theorems (different proof labels)."

> "We deduplicate proof steps at the proof level."

> "We fine-tune all of our models with 1024 examples per global batch and a context size of 2048 tokens, for at most 32B tokens (our augmented dataset contains ∼ 1B tokens), early stopping at min valid loss when applicable."

> "(we train for ∼ 18 epochs)"

> "While overfitting on the train set does not generally appear to negatively impact performance on the valid set (and can even often help noticeably if not too catastrophic), we discovered that it dramatically hurts our iterative training process."

> "160m augmented 400m augmented 700m augmented Performance 28.96% 30.23% 31.58% Perplexity 1.041 1.042 1.040"

> "160m (WebMath) 400m (WebMath) 700m (WebMath) 1p5b (WebMath) Performance 34.79% 39.94% 42.56% 42.39%"

> "Another effect may originate from the limited size of the training set, leading the training dynamics to saturate as we grow the number of parameters."

> "Models are pre-trained on CommonCrawl using GPT-3’s[21] methodology for 260B tokens."

> "160m from scratch 160m CommonCrawl 160m Github 160m WebMath 700m from scratch 700m CommonCrawl 700m Github 700m WebMath Performance 28.96% 32.34% 33.61% 34.79% 31.58% 39.61% 41.55% 42.56%"

> "MetaGen-IL[25] 160m raw dataset (ours) 160m augmented dataset (ours) Performance 21.16% 29.22% 28.96%"

> "Note that the dataset augmentation may have a marginal negative effect on performance on the valid set with our 160m model (but we’re within typical variance)."

> "The synthetically generated proofs account for approximately 1% of our training data"

> "We attempted scaling the portion of synthetic proofs to 5% of the dataset and found out that it hurt performance for the model sizes we studied."

> "160m (WebMath) raw dataset 160m (WebMath) augmented dataset 700m (WebMath) raw dataset 700m (WebMath) augmented dataset Performance 34.12% 34.79% 40.28% 42.56%"

> "9-digit addition 13% (0) 78% (100) 87% (100) 90% (100) 12% (0) 76% (100) 90% (100) 92% (100)"

> "Iteration 0 34.79% 42.56% Iteration 1 38.17% 39.27% 42.23% 44.59% Iteration 2 38.34% 40.70% 43.15% 47.21%"

> "capable of closing 56.22% of proofs from a held-out test set (vs 21.16% for the current state of the art, MetaGen-IL [25])"

> "We contributed 23 shortened proofs"

> "To discover shorter proofs, we sampled proofs for statements from the set.mm library, comparing the length of the solutions found by our models to their ground truth versions, also verifying that the shorter proofs didn’t rely on additional axioms."

> "Especially because we had a global minimization recently, and your method found much shorter proofs nevertheless."

> "Proof steps are context-free: a goal or subgoal that we wish our system to prove, together with a list of the statements of the theorems proven so far, completely define the state of the Metamath system at any stage of a proof."

> "of a Metamath proof is ∼ 10 − 20 while it is around ∼ 1 − 3 in Coq, HOL Light or Lean."

## Methods and evidence
- Data / setting: Metamath set.mm (~38k theorems, ~3M proof steps, ~1B tokens with synthetic augmentation). Decoder-only GPT-style models at 160M/400M/700M/1.5B (774M, 36 layers is the largest main model). Conditional LM on goal → proof step, with loss masked on the goal. Context 2048, batch 1024. Optional pre-training on CommonCrawl (260B tokens) then WebMath or GitHub (16B).
- Baselines: MetaGen-IL (reported numbers, "directly comparable" methodology per the authors); from-scratch vs pre-trained arms; raw vs augmented data.
- Evaluation: % of ~1k validation theorems proved with a=4 attempts, e=32 samples per expansion, d=128 expansions. The final test uses a=32, d=256. No seeds. The authors choose a=4 "to minimise variance" but never report it.
- Artifacts: an online proof assistant and 23 upstream set.mm PRs. No code, data or weights.

## Limitations and caveats
- Conceded: the 1.5B plateau is unexplained. The valid-set difficulty may not be smooth. The augmentation effect at 160M is within variance.
- Not conceded: every comparison is one training run, and several claimed orderings (GitHub vs WebMath, ~1 point; raw vs augmented at 160M) are of the size the authors themselves call noise.
- Not conceded: tokenization is never studied, even though the authors report preliminary gains from specialising it. For Q6 the paper is a **null**: it shows a formal language can be modelled through a generic 50k web BPE, not that this is a good choice.
- Not conceded: "proof shortening" is anecdotal (23 accepted PRs). There is no count of how often generated proofs are shorter, and no use of short proofs as training data.
- Scale validated: 160M–1.5B, decoder-only AR, ~1B tokens × ~18 epochs, Metamath (a low-level substitution calculus without tactics), vocabulary ~50k [S]. All far from the regime on size, vocabulary, objective and language.

## Contradictions and tensions
- [[land2024fishing]]: GPT-f uses a tokenizer fitted to web text on a formal corpus, the train/tokenizer-data mismatch that land identifies as the main source of under-trained tokens. The paper reports no symptom, but also no audit.
- [[dagan2024getting]], [[schmidt2024tokenization]]: both find that the tokenizer's *pre-tokenization* matters for downstream quality. Polu's unreported "possible gains with specialized tokenization" point the same way, but carry no evidence weight.
- [[chirkova2023codebpe]] and [[tao2024scaling]] (smaller V for less data): not tested here. GPT-f keeps the large web vocabulary because it relies on web pre-training, which ties V to the pre-training corpus and not to the formal data.
- [[rabe2020mathematical]]: both are 2020 formal-LM papers. Rabe fits a 1,200-token formal vocabulary at ~15M; Polu reuses a ~50k web BPE at 160M–1.5B. Neither ablates the other's choice, so the KB still has no controlled vocabulary comparison on a formal language.
- Multi-epoch evidence ([[huang2025over]]'s 10-epoch arm is the only other in the KB): Polu's ~18 epochs, with overfitting "can even often help noticeably", is a second datum that moderate repetition is not harmful for a formal policy's held-out success. It says nothing about 100 epochs.
- **Plan row C2 ("Tokenization of a formal language; shorter proofs as a by-product and training signal"): not answered on either half.** Tokenization: unspecialised GPT-3 BPE, with no ablation and only an unreported remark that specialised tokenization looked better. Shorter proofs: a by-product (23 upstreamed), never used or tested as a training signal. The paper does not move the row. What it adds instead is the content-addressed action format (premise statement + substitutions) for Q7, and ~18 epochs with benign overfitting as a repetition datum.

## Open questions
- What were the "preliminary" specialised-tokenization gains, and were they from pre-tokenization, vocabulary size or formal-symbol atomicity?
- Would training on the shortened (or globally minimised) proofs improve the policy? The paper had the pipeline and did not run the experiment.
- Why does 1.5B not beat 700M? Is it data-limited, as the authors half-suggest, or search-limited?
- **For the regime:** little transfers directly. The scale (160M–1.5B), vocabulary (~50k web BPE [S]), objective (AR) and language (Metamath) are all outside it. Two design points are relevant as **extrapolations, not findings**. (1) GPT-f names a premise by *regenerating its statement*, a content-addressed action. SCMD instead points to BASE slots, which costs one token per premise rather than a full statement, and is the better fit for a ~2k-vocabulary action model. The paper offers no comparison of the two. (2) ~18 epochs with overfitting harmless to held-out success is weak support that heavy repetition need not hurt a formal policy; its warning that overfitting "dramatically hurts" self-generated-data loops applies directly to any later RL or expert-iteration stage of SCMD trained after ~100 epochs. On Q8(b), the paper **does not show** that minimised proofs help as training data.

## Leads for next round
- term: expert iteration for theorem proving; outcome/provability objective ("OUTCOME P|N"); proofstep objective; cumulative-logprob best-first search; Metamath "de Bruijn factor" (a length ratio, not indices).
- cited: [25] Wang & Deng 2020, MetaGen-IL (learning to prove by learning to generate theorems); [35] Whalen 2016, Holophrasm; [45] Wu et al. 2020, INT (synthetic inequality generator, in `references/` as `wu2021int`); [46] Anthony et al. 2017 (expert iteration); [32] Rabe et al. 2020 (skip-tree — read this round).
- later (not in the paper): Polu et al. 2022 "Formal Mathematics Statement Curriculum Learning" (Lean, expert iteration); Han et al. 2021 PACT (Lean, co-training) — the Lean successors, which may contain the tokenizer ablation this paper deferred.
- author: Stanislas Polu (OpenAI; GPT-f / lean-gptf).
