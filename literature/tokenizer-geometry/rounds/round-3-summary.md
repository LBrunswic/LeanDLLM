# Round 3 summary — tiny vocabulary, formal-code rules, action vocabulary, minimised code

**Counts.** 21 papers read: 20 from the plan, plus `murugan2026does`, which I read myself as the
causal check on `godey2026lost`.
- Round-3 tiers: 0 T1, 10 T2, 10 T3, 1 T4.
- KB total: 49 read (3 T1 · 26 T2 · 18 T3 · 2 T4), 1178/1178 quotes verified, 232 records,
  `consistent`.
- All KB writes in this round held `/tmp/lr/kb.lock`. The round-2 `refs.jsonl` collision did not
  recur.

**Scale.** Unlike rounds 1–2, round 3 found evidence *at* the regime's shape:
- `ding2019call`: d=512, 6+6 layers, 39.8M params;
- `karampatsis2020big`: 15.7M code tokens, up to 50 epochs;
- `rabe2020mathematical`: ~15M params, V=1,200, formal terms;
- `hou2025actionpiece`: 4–13M params, ≤200 epochs.

None of these is masked diffusion on Lean. All are autoregressive or seq2seq.

## Q5 — a ~2k vocabulary at 50–100M params

1. **On small data a ~2k vocabulary is at or near the optimum. Four independent T2 sources agree.**
   - `ding2019call` (T2), at almost exactly pilot-40M's shape on low-resource MT: 0–1k merges are
     best. 2k is within 0.74 BLEU of the best and beats 16k by 1.64 and 32k by 2.48 (reader's
     derivation from the tables). The trend reverses at 2.61M sentence pairs.
   - `karampatsis2020big` (T2): on 15.74M Java tokens, 2K ≈ 10K (4.90 vs 4.77 bits/token), and 2K
     wins after project adaptation. 10K pulls ahead only at 1.44B tokens.
   - `gowda2020finding` (T2): ≤8K below ~110M tokens.
   - `chirkova2023codebpe` (T3): 10K ≥ 50K on code at 140M.
   - `tao2024scaling`'s data-limited arm points the same way.

   Confidence **high** that small data wants a small V. The exact optimum near 2k is **medium**:
   Ding is MT, Karampatsis is a GRU.
2. **2k at d=512–768 is geometrically neutral on the input side.** Embedding rank is min(d, V) = d,
   so there is no vocabulary bottleneck and no vocabulary-driven reason to change depth or width
   (`wies2021which`, T2). Wies's own V=2000 arm has the same depth-efficiency point as GPT-2's 50k.
   **SYNTHESIS Q3.5 ("a small V wants depth") is therefore scoped to V < d**: the ByT5 and Al-Rfou
   depth costs belong to V ≤ 256 (`alrfou2018character` T2, `xue2022byt5` T1).
3. **On the output side, 2k relieves the softmax bottleneck but does not remove it.**
   - `godey2024why` (T3): d/V goes from 0.02–0.03 at 16k/32k to 0.26–0.38 at 2k. Its "d<1000"
     threshold was measured only at V=30–50k.
   - The *backward* "gradient bottleneck" of `godey2026lost` (T3) is causally weak in
     `murugan2026does`'s controlled test (T3, 2.26M, 5 paired seeds): a backward-only rank cut
     costs +0.0586 against +0.1795 for the factorised forward head. Never-target extra output
     classes (V/D ×16) did not hurt.

   Confidence **medium**: two T3 sources at mismatched scale.
4. **At 2k, masked (absorbing) diffusion stays the right noise.** Uniform noise matches masking only
   at V ≤ 40. At V=256 the gap is +22.6%, and no point exists between 256 and 30,522
   (`schiff2024simple`, T2). A 2k vocabulary does not open the uniform-noise design space.
   Confidence **medium**.
5. **Mask whole constituents, not token runs.** On formal terms at ~15M (V=1,200 atomic HOL
   symbols), subtree masking beats contiguous-span masking by a wide margin (assumptions 40.91% vs
   ≤3.3%), and span models "rarely parse" (`rabe2020mathematical`, T2). Caveats: BERT-style token
   masking was not tested, and the span baseline hides length where masked diffusion does not.
   Confidence **medium**.
6. **The cost that no paper prices for this regime is sequence length.** Finer tokens mean more of
   them. At 2k, Lean's chars/token will fall below ms16k's 3.82 (unmeasured). SCMD's encoder is
   `K × Lp` and `Lp` was already the project's most expensive correction (32 → 64 → 80). This is a
   **derived risk, not a finding**, and it is the first thing to measure.

## Q6 — tokenization rules for formal code in de Bruijn/constant form

Rule-by-rule, each with its evidence:
1. **Keep syntax and punctuation as atomic tokens.** In frozen code models, masking punctuation hurts
   almost every probe, while syntax-preserving renaming of identifiers (the de Bruijn-like arm)
   barely hurts (`troshin2022probing`, T3, evaluation only).
2. **Give each index one atomic token up to a depth cap; never merge digits.** Misaligned
   number-chunk boundaries cause the arithmetic errors, and accuracy falls to 8.25% on
   length-mismatch cases (`singh2024tokenization`, T3). Under masked diffusion the slot count is
   fixed before the value is known, so a 9→10 change must not change the token count.
3. **Constrain merges by grammar.** On held-out structures, unconstrained BPE collapses (ATIS
   25.94 → 6.05), while AST-sibling-constrained merges roughly tie with no BPE and keep the length
   savings (`muller2019byte`, T4, weak). This agrees with CodeBPE (no arbitrary cross-whitespace
   merges) and SuperBPE's HumanEval loss.
4. **Split the remaining global names into subwords; that is what makes 2k viable.** At 2K, BPE
   already removes code's OOV problem (`karampatsis2020big`, T2). `rabe2020mathematical` used 1,200
   *word-level* formal symbols at ~15M. Either works; the choice for Lean's ~100k+ constant names
   is subword.
5. **String BPE cannot see de Bruijn subterm identity across binder depths.** The same subterm under
   a different number of binders renders differently. Tree-level, shift-aware matching can
   (`bowers2022top` §lambda-aware unification, T2). The curated `maziarz2021hashingalpha` adds that
   de Bruijn alone does not solve subterm α-equivalence.
6. **Canonical rendering helps any exact-match or novelty metric.** Named variables produced
   α-equivalent "new" conjectures (`rabe2020mathematical`).

## Q7 — the action vocabulary

1. **BPE over actions finds useful macro-actions only after heavy pruning** to few, long,
   non-nested ones (16 skills of length 10 out of 10⁶ merges). Nested near-duplicates compete for
   probability mass (`yunis2023subwords`, T2; RL with an MLP policy, so an extrapolation).
2. **Compression-driven abstraction is fast and real, but nobody has shown it helps a learner.**
   Stitch compresses 2.55–11.57× on 250-program corpora of de Bruijn λ-terms, with no downstream
   learning test (`bowers2022top`). LLM "libraries" for math are almost never reused: one verbatim
   reuse among >20,000 lemmas (`berlotattwell2024library`, T3). Neither paper tests "compression ⇒
   useful abstraction", so that link stays open.
3. **For set-valued context, per-epoch re-segmentation is what carries the gain, not cross-set
   merges.** Removing set-permutation regularisation costs 27% NDCG@10, while context merges add
   1.9–4.9% (`hou2025actionpiece`, T2; 4–13M params, ≤200 epochs). SCMD already randomises slot
   order per epoch. The transferable idea is to re-segment or re-order the order-free parts of the
   Lean text (e.g. `simp only [...]` lists) every epoch.
4. **Content-addressed actions.** GPT-f writes an action as the premise *statement* plus
   substitutions, not as a label (`polu2020generative`, T3). This agrees with the curated HOList
   (tactic, argument) decomposition that SCMD's vocab + pointer head already realises.

## Q8 — minimised code

1. **No paper tests pretraining on minimised code.** This is a real gap.
2. **Anonymised code helps as an objective only when the names are the target.** Obfuscation plus
   denoising is best; stripping names from the input alone was never tested downstream
   (`roziere2021dobf`, T2). This supports **whole-constant masking** as an auxiliary corruption.
   Evidence that bound-variable anonymisation (de Bruijn) costs a *generator* anything was not
   found. Troshin's renaming arm is cheap for frozen models.
3. **Shortened Lean proofs as fine-tuning data: weak yes, with a hazard.** At 7B, fine-tuning on
   shortened proofs gave ~+2 points pass@32 (one run; `gu2025proofoptimizer`, T3). Shortening often
   collapses a proof into a single automation tactic (`linarith`), which **deletes explicit BASE
   citations** — for SCMD that is the ambient floor, GAP-M7-007. Any minimisation filter must keep
   every cited premise.
4. **Self-shortened targets help a tiny model on small data over 50 epochs.** On 8K formulas,
   success went 95.2% → 100% while proof length fell (`ghanem2024learning`, T3; SAT, 0.48M
   params). There is no control that separates "shorter" from "self-generated".
5. GPT-f's shortened proofs were an *output*, never training data. It also found that ~18 epochs of
   overfitting hurt self-training (`polu2020generative`).

## Tier and scope changes

| key | change | reason |
|---|---|---|
| `godey2026lost` | T3 kept; claim marked **[C]** | Causation contradicted by `murugan2026does`; the geometry stands |
| SYNTHESIS Q3.5 | scoped to V < d | `wies2021which`: no vocabulary bottleneck when V ≥ d |
| SYNTHESIS Q2.3 | confidence medium-high → **high** | `ding2019call` and `karampatsis2020big` (T2) added |
| `xue2022byt5` | T1 kept | Its heavy-encoder lesson is scoped to V ≪ d (mirror line added) |

## Saturation
Round 3 opened new questions rather than snowballing old ones.
- **Q5** converged fast: four independent T2 sources agree on direction.
- **Q6** has consistent but mostly T3/T4 support.
- **Q7 and Q8 are not saturated.** No paper tests macro-actions or minimised pretraining in a
  learned generator.

Leads for a round 4:
- Q7: Shin et al. 2019 (learned code idioms added to a neural decoder's action space); Iyer et al.
  2019 (idioms for semantic parsing); REFACTOR (Zhou et al., ICLR 2024; Metamath lemma extraction
  with measured reuse); PRISE (arXiv 2402.10450); LILO.
- Q8: Chirkova & Troshin 2021 (training on anonymised code).
- Q5/Q6: Lee et al. 2023 (teaching arithmetic to small transformers); MASS/SpanBERT (span masking
  where length is revealed); PACT and Polu et al. 2022 (Lean successors to GPT-f).
