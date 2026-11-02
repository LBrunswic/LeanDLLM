# Synthesis — tokenizer training, its caveats, and fitting the tokenizer to model geometry

Three rounds, 49 papers read (3 T1 · 26 T2 · 18 T3 · 2 T4), 1178/1178 quotes verified. Claim
grades follow the notes: [V] means verbatim-checked, [P] means a paraphrase from a full reading.
Confidence is **high** when several T1/T2 sources agree, **medium** for one T2 or several T3, and
**low** for T3/T4 only or contested claims.

**Scope warning.** Rounds 1–2 were mostly autoregressive, single-pass or single-digit epochs, on
natural language or Python, at ≥100M params. Round 3 (Q5–Q8) targets the maintainer's regime: a
50–100M masked-diffusion *action* model with V≈2k, pure Lean with de Bruijn-indexed binders, ~100
epochs over ~21M tokens. It found evidence **at comparable shape** for the vocabulary question:
- `ding2019call`: d=512, 6+6 layers, 39.8M;
- `karampatsis2020big`: 15.7M code tokens;
- `rabe2020mathematical`: ~15M params, formal terms, V=1,200.

None of it is masked diffusion on Lean. The design rules at the end are derived and are not
findings.

## Q1 — how tokenizers are trained, and the caveats

1. **Pre-tokenization matters more than the merge algorithm or vocabulary size.** Removing it gives
   the best compression and the worst models, in both English and code: `schmidt2024tokenization`,
   `dagan2024getting` [V]. Confidence **high**.
2. **Merges across whitespace hurt generation on code.** Merging only runs of punctuation is free
   (−17% length). Arbitrary cross-whitespace merges cost −11 to −13 points of computational
   accuracy: `chirkova2023codebpe` [V]. SuperBPE's net gain at 8B does not extend to HumanEval:
   `liu2025superbpe` [V]. Confidence **medium**.
3. **Under-trained and glitch tokens are universal.** They are 0.1–1% of every vocabulary tested.
   The main cause is a tokenizer trained on data different from the model's, and single repeated
   documents also mint tokens: `land2024fishing` [V]. A further 4–10% of production BPE
   vocabularies are merge residues that are rarely emitted: `sun2026litetoken` [V]. Confidence
   **medium–high**.
4. **With a tied softmax, rare rows degrade the whole embedding.** The gradient on rare *output*
   rows pushes them into a narrow cone that drags the rest of the matrix with it
   (`yu2021rare` [V], 42M tied). Row-update sparsity grows steeply with V: at 32K, 97.6% of rows get
   >100 updates per 100M tokens; at 2M, 7.3% do (`yu2025scalinga` [V]). Confidence **medium**.
5. **Algorithm and inference details are second-order.**
   - UnigramLM ≥ BPE by a small margin (`chirkova2023codebpe`; `ali2023tokenizer`).
   - Deterministic inference variants change tokens per word by ≤0.5% (`uzan2024greed` [V]).
   - About 1k documents of tokenizer training data give near-full compression
     (`goldman2024unpacking`), and the vocabulary *tail* stays unstable at large V
     (`reddy2025how`).

   Confidence **medium**.
6. **BPE-dropout helps most on small data** (`provilkov2020bpe`, T1). Applied to input and target
   together, it hurts at large data [V]. It is untested in LM, diffusion or repeated-data settings.
   Confidence **low** for any setting outside MT.

## Q2 — optimal vocabulary vs params, compute and data

1. **The optimal V grows with compute, but more slowly than the model:** γ ≈ 0.83–0.84
   (`tao2024scaling` [V], 33M–3B, single pass). Confidence **medium**.
2. **Holding embedding cost fixed, the compute-optimal compression (~4 bytes/token) does *not*
   grow and falls slowly with compute** (`limisiewicz2026compute` [V], T3). This does not
   contradict (1): Tao couples compression to embedding cost, and Limisiewicz decouples them
   (its App. E). Both favour a small V at small compute. Confidence **medium**.
3. **Less data means a smaller optimal V.** Five independent lines agree:
   - Tao's data-limited arm: 16K → 10K;
   - `gowda2020finding`: the NMT BLEU peak is ≤8K for every dataset under ~110M tokens;
   - `chirkova2023codebpe`: on code at 140M, 10K ≥ 50K.
   - *(round 3)* `ding2019call` (T2): at pilot-40M's shape on low-resource MT, 0–1k merges are
     best, and 2k beats 16k by 1.64 BLEU (derived).
   - *(round 3)* `karampatsis2020big` (T2): on 15.7M code tokens, 2K ≈ 10K, and 10K pulls ahead
     only at 1.44B tokens.

   Gowda's usable rule: take the largest V at which ≥95% of types occur ≥100 times. Count
   *independent* occurrences, not repeated positions (`murugan2026does`'s SpamLang control).
   Confidence **high** (raised in round 3).
4. **Larger vocabularies buy their loss on the frequent head, not the tail.** Loss on the ~2,500
   most frequent words falls, while loss on the rarest words rises (11.18 → 13.40 nats;
   `chung2025exploiting` [V]). Confidence **medium**.
5. `takase2024large` (T3) claims larger is monotonically better from 5k to 500k at 680M. It is the
   dissent, but each cell is a single run with no compute match. It is outweighed on small scale.

## Q3 — fitting the tokenizer to model geometry

1. **The vocabulary cost is output-head FLOPs plus sparsely-updated rows, not "parameters".**
   Input lookups cost no FLOPs, while the d·V head does. With v=50k, leaving the head out of the
   FLOP count under-counts compute by 42% at 57M and 30% at 108M (`porian2024resolving` [V], T1).
   Counting embeddings as non-capacity at small scale is what biased Kaplan's exponent
   (`pearce2024reconciling`). Confidence **high**.
2. **At a fixed small parameter budget, an embedding parameter is worth much less than a body
   parameter.**
   - 24K/122M vs 49K/124M: CE 3.179 vs 3.563 (`chung2025exploiting` App. E [V]).
   - Bytes beat a 250k-vocabulary mT5 at 300M/582M, where the embedding is 85%/66% of params, and
     lose from 1.23B (`xue2022byt5` [V], T1).
   - 10K matches 50K with 22% fewer params (`chirkova2023codebpe`).
   - PanGu recommends an embedding+head share <20% (`tang2024pangu`, T3, confounded by depth).

   Confidence **medium–high**.
3. **Input and output vocabularies want different sizes.** A larger input table helps at every
   size (`huang2025over` [V]; `yu2025scalinga` from 128M up). A larger output vocabulary hurts
   small models (`huang2025over`: harms 2.4M, helps 85M). Exploiting this requires *untying* the
   input path. Confidence **medium**.
4. **Tied vs untied barely changes the vocabulary-size trend** (`chung2025exploiting` App. F).
   Confidence **low–medium**.
5. **A vocabulary *smaller than the width* wants depth and longer masked spans.**
   - ByT5 needed a deeper encoder: +2.9 to +5.2 points for bytes vs ≤1.8 for mT5.
   - Finer units wanted spans of 20–40 bytes vs 3 tokens (`xue2022byt5` [V]).
   - Character LMs needed 64 layers and intermediate losses at V=256 (`alrfou2018character`).

   **Scoped in round 3 to V < d.** When V ≥ d the embedding rank is d, so there is no vocabulary
   bottleneck and no vocabulary-driven reason to go deeper (`wies2021which`, T2; its own V=2000
   arm matches GPT-2's 50k). **V≈2k at d=512–768 is on the neutral side.** Confidence **medium**.
6. **Small-scale comparisons silently confound V with model size.** The "350M" model with a 256k
   vocab has 566M params (`lotz2025beyond` [V]). Any vocabulary sweep must state which parameter
   count is held fixed.

## Q4 — is compression a proxy?

1. **Among competent tokenizers, no.**
   - Token count vs accuracy r = +0.241 over 54 models at 350M (`schmidt2024tokenization`).
   - Rényi efficiency is *negatively* correlated with code pass@1 (`dagan2024getting`).
   - Adversarial BPE variants raise Rényi efficiency while BLEU falls (`cognetta2024two`).
   - Rankings do not transfer from 350M to 2.7B on English (`lotz2025beyond`).
   - Fertility is necessary, not sufficient (`ali2023tokenizer`).

   Confidence **high**.
2. **Gross under-compression is reliably bad, and worse for small models**
   (`goldman2024unpacking`; a 10M model is hurt more than a 1B model). Its "reliable indicator"
   headline rests on degenerate tokenizers trained on 1–10 documents. Confidence **medium**.
3. **The positive MT result** (`zouhar2023tokenization`, Rényi α=2.5 vs BLEU at r=0.78) is
   contested. α was tuned on the same experiment, and the result does not replicate on LM
   pretraining or code. Status **[C]**.
4. **Comparing loss across tokenizers needs byte/character normalisation**, via unigram-normalised
   loss or BPB (`tao2024scaling`, `limisiewicz2026compute`). Raw NELBO or perplexity across
   vocabularies is not comparable.

## Q5 (round 3) — a ~2k vocabulary at 50–100M params
1. **On small data a ~2k vocabulary is at or near the optimum.** This is Q2.3 at the regime's shape:
   - `ding2019call` (T2), d=512, 6+6 layers, 39.8M, low-resource MT: 0–1k merges are best, and 2k
     is within 0.74 BLEU of the best. The trend reverses at 2.61M sentence pairs.
   - `karampatsis2020big` (T2), 15.74M Java tokens: 2K ≈ 10K (4.90 vs 4.77 bits/token).

   Confidence **high** for the direction and **medium** for 2k exactly (MT and a GRU, not
   diffusion on Lean).
2. **2k is geometry-neutral on the input side at d=512–768** (Q3.5 as scoped): V/d ≈ 2.6–4, so the
   embedding rank is d (`wies2021which`). The costs of character-level depth (`alrfou2018character`,
   V=256) do not apply. Confidence **medium**.
3. **On the output side, 2k relieves the softmax bottleneck without removing it** (d/V 0.26–0.38 vs
   0.02–0.03 at 16k/32k; `godey2024why`, T3). The backward "gradient bottleneck"
   (`godey2026lost`) is **[C]**: a controlled causal test finds backward-rank cuts minor and forward
   head rank the larger factor, and never-target extra output classes harmless
   (`murugan2026does`, T3, 2.26M). Confidence **medium–low** (T3 only).
4. **At 2k, keep absorbing (mask) noise.** Uniform noise matches masking only at V ≤ 40, and the gap
   is +22.6% at V=256 (`schiff2024simple`, T2). Confidence **medium**.
5. **Mask whole constituents.** Subtree masking beats contiguous spans on formal terms at ~15M
   (`rabe2020mathematical`, T2). Masking every occurrence of a repeated subterm is a cheap
   anti-copying regulariser. Confidence **medium**.
6. **Sequence length is the unpriced cost** (derived). At 2k, Lean chars/token falls below ms16k's
   3.82, so `Lp` and `Ly` in tokens grow, and the encoder is K × Lp. No paper measures this for
   Lean.

## Q6 (round 3) — tokenization rules for formal code in de Bruijn/constant form
1. **Keep punctuation and syntax atomic.** They carry the structure. Renaming identifiers to
   placeholders barely hurts frozen code models, while masking punctuation hurts nearly every probe
   (`troshin2022probing`, T3). Confidence **medium–low**.
2. **One atomic token per de Bruijn index value, up to a cap.** Chunk-boundary misalignment causes
   the arithmetic failures (8.25% on length-mismatch cases; `singh2024tokenization`, T3).
   Confidence **medium** (inference-time evidence at frontier scale).
3. **Constrain merges by grammar.** Merges that cross syntactic units generalise worse to unseen
   structures: AST-sibling-constrained BPE ≈ no-BPE, while plain BPE collapses
   (`muller2019byte`, T4). Also `chirkova2023codebpe`, `liu2025superbpe` (Q1.2). Confidence
   **medium**.
4. **Subword-split only the remaining global names.** That is what makes 2k viable for code
   (`karampatsis2020big`, T2). Word-level atomic formal symbols (V=1,200) also worked at ~15M
   (`rabe2020mathematical`). Confidence **medium**.
5. **String BPE cannot recognise a de Bruijn subterm across binder depths.** Tree-level,
   shift-aware matching can (`bowers2022top`); see also the curated `maziarz2021hashingalpha`.
6. **Canonical rendering is the right target for exact-match and novelty metrics**
   (`rabe2020mathematical` observed α-equivalent "new" conjectures under named variables).

## Q7 (round 3) — the action vocabulary
1. **Macro-actions found by BPE help only after pruning** to few, long, non-nested ones
   (`yunis2023subwords`, T2, RL). Unconstrained macros hurt generalisation to unseen structures
   (`muller2019byte`). Confidence **low–medium** for learned generators.
2. **Compression-found abstractions are unproven as a learning aid.** Stitch compresses de Bruijn
   λ-corpora 2.55–11.57× without a downstream learning test (`bowers2022top`, T2). LLM math
   libraries are almost never reused (`berlotattwell2024library`, T3). *Measure reuse directly*
   (pointer hits, macro counts in verified proofs), never infer it from pass@k.
3. **For a set-valued context, per-epoch re-segmentation carries the gain, not cross-set merges.**
   Removing set-permutation regularisation costs 27% NDCG@10 (`hou2025actionpiece`, T2, 4–13M
   params, ≤200 epochs). SCMD's per-epoch slot shuffling is the same idea. Extending it to
   order-free Lean spans (e.g. `simp only [...]` lists) is the transferable move.
4. **Actions content-addressed by statement** (`polu2020generative`) or factored as (tactic,
   argument) (curated `bansal2019holist`, `yang2019astactic`) is the design SCMD's vocab + pointer
   head already realises.

## Q8 (round 3) — minimised code
1. **No paper tests pretraining on minimised code** (gap).
2. **Obfuscation helps as an objective when the names are the target** (`roziere2021dobf`, T2). It
   supports whole-constant masking as auxiliary corruption, not name-stripping as input.
   Bound-variable anonymisation (de Bruijn) is cheap for frozen models (`troshin2022probing`).
   Confidence **medium–low**.
3. **Shortened Lean proofs as fine-tuning data: weak yes, with a hazard** (`gu2025proofoptimizer`,
   T3; ~+2 pass@32 at 7B, one run). Shortening collapses proofs into automation tactics, which
   deletes BASE citations — for SCMD that means pushing targets onto the ambient floor. **Any
   minimisation must preserve cited premises.**
4. **Self-shortened targets helped a tiny model over 50 epochs on small data**
   (`ghanem2024learning`, T3, SAT). Nothing separates "shorter" from "self-generated".
   Confidence **low**.

## What the literature does not settle
- **No vocabulary study for masked/discrete diffusion LMs.** The one cross-dataset data point is
  `schiff2024simple` (uniform ≈ mask only at V ≤ 40). How unit granularity interacts with masking
  is known only from `xue2022byt5` and `rabe2020mathematical`.
- **Nothing on V × heavy repetition (~100 epochs)**, except code at ≤50 epochs
  (`karampatsis2020big`) and ≤200 epochs at 4–13M (`hou2025actionpiece`). Gowda's rule counts
  corpus occurrences, not exposures.
- **No parameter-matched vocabulary sweep below 100M** beyond `chung2025exploiting` App. E, a single
  run. `ding2019call` and `karampatsis2020big` do not hold parameters fixed.
- **No Lean tokenizer study.** HOL S-expressions (`rabe2020mathematical`) and Metamath
  (`polu2020generative`, which used GPT-3's BPE with no ablation) are the nearest.
- **No test that macro-actions or library abstractions help a learned generator**, and none of
  pretraining on minimised code.
- Whether rare-row degeneration (`yu2021rare`) worsens or saturates under repetition.

## Application notes for SCMD (derived; not findings)
These are hypotheses the literature makes plausible. They are not measured here and move no gate.
- ms16k sits in the range the small-data evidence favours (Q2.3). ms32k would sit above it for a
  21M-token corpus. Gowda's F95%@100 on the Lean corpus is computable today, without training.
- For tied 47M/145M models the cost of V is head FLOPs plus rare rows (Q3.1, Q1.4). A
  magikarp-style under-trained-row audit and an FI-ratio residue count on ms16k are cheap checks.
- Codec merges across whitespace/layout would fall under Q1.2's warning. SCMD's S4 choice to
  isolate `)` only at pre-token-final positions is the kind of punctuation handling CodeBPE found
  free.
- Any cross-tokenizer comparison of held-out NELBO must be normalised per byte (Q4.4). This
  matters for any ms16k vs ms32k decision.

### Revised for the stated setting (2026-09-25): pure Lean, target binders as de Bruijn indices
The maintainer's clarification: the corpus is Lean only, with no natural language, and in the
target the bound-variable names are replaced by de Bruijn indices. The notes below assume that
global constants stay names or slot pointers. They are derived, not measured.
- **Code evidence transfers best, natural-language evidence least.** Weight
  `chirkova2023codebpe` and `dagan2024getting` above the English studies
  (`schmidt2024tokenization`, `lotz2025beyond`, `takase2024large`). The "compression is not a
  proxy" conclusion (Q4.1) is stronger on code than on English, not weaker.
- **The tokenizer must be trained on the rendered target, not on mathlib source.** Training the
  tokenizer on data different from the model's is the main cause of under-trained tokens
  (`land2024fishing`, Q1.3). A vocabulary fitted on named source keeps rows for bound-name
  fragments (`h`, `hx`, `ih`, …) that de Bruijn text never emits. Tied embeddings make those rows
  worse, not neutral (`yu2021rare`, Q1.4).
- **Indices should be atomic reserved tokens, never BPE-merged.** A digit string like `12` merged
  differently from `1`,`2` makes one index look like several spellings. This is the digit caveat
  of Q1, now read in round 3 (`singh2024tokenization`, Q6.2). Treat indices like the layout
  markers S4 already reserves. Cap them at the corpus's maximum binder depth and state an overflow
  policy.
- **Removing bound names shrinks the rare-identifier tail**, which is where larger vocabularies buy
  nothing (Q2.4) and where rare rows do damage (Q1.4). That pushes the optimal V *down* from ms16k.
  Gowda's 95%-at-100 count must be computed on the de Bruijn-rendered corpus.
- **Relative indices change with depth.** The same variable is written differently under
  different numbers of binders, which is a cost the model pays in arithmetic. No paper in this KB
  measures it. The repo's own GraphTokennizer ablation (`doc/graph-tokenizer-wl.md`) found
  variable discipline (nominal vs de Bruijn vs first-occurrence) a null at 1.39M on *statement*
  pointing. It does not test proof generation.

### Design rules for the regime (round 3; derived, not findings)
The regime: a 50–100M masked-diffusion action model, V≈2k, pure Lean, de Bruijn binders, ~100
epochs over ~21M tokens. These rules move no gate. Each cites the evidence it extrapolates from.

**Geometry at V=2048** (arithmetic, not a finding). At the pilot's d=512 the embedding is 1.05M
params, about 2.6% of a pilot-sized body. At the main tier's d=768 it is 1.57M, about 1.2%. At 16k
it is 17.8% / 8.7%.

The rules:
1. **Build the alphabet in closed classes** and keep them atomic: punctuation and brackets, the
   S4 layout markers, tactic keywords, de Bruijn indices `0…cap`, pointer slots, and `<mask>`.
   Spend the remaining ~2k budget on BPE *inside* ambient constant names only. Pre-tokenization
   must forbid merges across class boundaries (Q6.1–Q6.4, Q1.1).
2. **Fit the tokenizer on the de Bruijn-rendered corpus**, and size V by counting independent
   occurrences, not the 100× repeated stream (Q2.3, Q1.3).
3. **Measure the sequence-length cost first.** Chars/token at 2k on the rendered corpus, then
   re-derive the `Lp`/`Ly` ladders the way S8b did. This is where a smaller vocabulary spends what
   it saves on the embedding (Q5.6).
4. **Keep absorbing noise, and mask whole constituents** (whole constant names, whole tactic
   arguments). Whole-constant masking doubles as the DOBF-style auxiliary (Q5.4, Q5.5, Q8.2).
5. **Do not add macro-tactic tokens on compression grounds.** If macros are ever tried, mine them
   at tree level with shift-aware matching, keep them few, long and non-nested, and judge them by
   verified pass@k plus directly measured reuse (Q7.1–Q7.2).
6. **Extend per-epoch permutation from slots to order-free spans** inside proofs (Q7.3).
7. **Minimise form freely; minimise length only when premises are preserved.** De Bruijn and
   canonical layout are fine. Proof-length minimisation must keep every cited BASE premise, or it
   trains the ambient-floor shortcut (Q8.3).

Cheap checks this implies (no training):
- chars/token and `Lp` coverage of a 2k tokenizer on the rendered corpus;
- F95%@100 over distinct examples;
- the maximum de Bruijn depth (to set the index cap);
- a count of order-free spans;
- the singular spectrum of an n-gram probability matrix at V=2k — `godey2024why`'s instrument,
  suggested by the round-3 geometry reader — to see whether d=512 captures it.

## Recommended reading order
1. `porian2024resolving`: what a vocabulary costs a small model (T1)
2. `chung2025exploiting`: the mechanism, plus the parameter-matched reversal
3. `tao2024scaling`, then `limisiewicz2026compute` (App. E reconciles them)
4. `schmidt2024tokenization`: compression is not the objective
5. `chirkova2023codebpe`: the closest setting (code, 140M, denoising)
6. `xue2022byt5`: the embedding-share argument and span length
7. `land2024fishing` + `yu2021rare`: what goes wrong in the tail
8. `gowda2020finding`: the one operational sizing rule

Round-3 additions, for the ~2k action-model regime:
9. `ding2019call` + `karampatsis2020big`: a small vocabulary at the regime's shape and data size
10. `wies2021which`, then `godey2024why` + `murugan2026does`: why V≈2k is geometry-neutral at
    d=512–768
11. `rabe2020mathematical`: formal-term tokens and subtree masking at ~15M
12. `hou2025actionpiece` + `bowers2022top` + `berlotattwell2024library`: an action vocabulary over
    sets and λ-terms, and the reuse caveat
13. `gu2025proofoptimizer`: minimised Lean proofs, and why premises must survive minimisation
