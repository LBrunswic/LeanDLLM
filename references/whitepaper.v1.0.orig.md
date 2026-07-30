# SCMD — Set-Conditioned Masked Diffusion for Lean

**A from-scratch, Lean-in/Lean-out diffusion prover over a guaranteed-sufficient premise set**

Version 1.0 · 2026-07-29 · target hardware: `node1` · Lean 4.31.0 / mathlib4 `v4.31.0` (`fabf563a`)

Every quantity in this document marked **[m]** was measured on this repository's actual corpus or on
`node1` itself. Nothing marked **[m]** is an estimate. Derived quantities are marked **[d]** and their
derivation is shown.

---

## 1. Thesis

Train a model that only ever sees Lean and only ever emits Lean. The input is

- `TARGET` — one Lean statement to be proved,
- `BASE` — a list of Lean statements that may be used freely,

with the standing guarantee that **`BASE` is sufficient**: a proof of `TARGET` exists using only `BASE`
plus a fixed ambient theory. The output is a Lean proof. Training examples are manufactured from the
library: take a theorem, put its statement in `TARGET`, put its extracted dependencies in `BASE`, and
pad `BASE` with distractor statements.

Three claims justify building this rather than fine-tuning an existing prover.

**C1 — the task is combinatorial, and combinatorial tasks are where diffusion wins.** With `BASE` given
and sufficient, proof search stops being open-world recall and becomes *selection and arrangement over a
finite presented set*. This is the regime where discrete diffusion decisively beats autoregression: a
6M-parameter diffusion model beat a 303M from-scratch GPT-2 and a pretrained 13B LLaMA on Countdown and
Sudoku (Ye et al., ICLR 2025). The parameter counts in this paper are small on purpose.

**C2 — the data regime favours from-scratch diffusion.** mathlib4 is 31.6M tokens **[m]**. Masked
diffusion treats up to ~100 epochs of repeated data as near-fresh (fitted R_D\* ≈ 513) where
autoregression saturates by ~4–15 epochs (R_D\* ≈ 32) — Prabhudesai et al., NeurIPS 2025. On identical
hardware and identical corpus that asymmetry supports a **~6.7× larger** diffusion model than AR model.

**C3 — masked diffusion is the only architecture that can do *localised* proof repair.** The Lean kernel
returns an error *with a position*. A masked-diffusion decoder can re-mask exactly that span and
re-denoise it with full bidirectional context. An AR decoder cannot repair a token without regenerating
everything after it. Verifier-guided local repair is not a bolt-on here; it is what the forward process
already is.

### 1.1 Relation to prior work

Two June 2026 preprints already put diffusion LLMs on Lean, and both claim to be first:
Diffusion-Proof (arXiv 2606.19315) fine-tunes Fast-dLLM-V2-7B, and Pythagoras-Prover-Diffusion-4B
(arXiv 2606.12594) block-diffuses with tactic-granular masking. **Neither trains from scratch, and
neither conditions on a premise set** — Diffusion-Proof's input is just the NL+FL statement. The
premise-conditioned framing exists only in autoregressive/retrieval form (ReProver, REAL-Prover,
LeanHammer). SCMD is the intersection nobody occupies: from-scratch, set-conditioned, non-autoregressive.

One prior-art number sets the bar and must be stated up front. LeanHammer, *given the ground-truth
premises* (i.e. 100% retrieval recall — exactly our sufficiency assumption), proves **43.0%** of
theorems. Sufficiency does not make the problem easy; roughly 57% of the difficulty is the assembly
step. That is precisely the difficulty SCMD is aimed at, and 43.0% is the number to beat.

---

## 2. Training environment

### 2.1 `node1`, measured

| | |
|---|---|
| CPU | Intel i9-14900K, 24 cores / 32 threads **[m]** |
| RAM | 94 GB **[m]** |
| GPU | 1× RTX 4090, 24 GB (25.25 GB reported), driver 595.71.05, sm_89 **[m]** |
| Storage | 3.0 TB free on `/`, 48 TB on `/data` **[m]** |
| Software | torch 2.10.0+cu128, tokenizers 0.22.2, transformers 5.3.0 **[m]** |
| BF16 matmul | 151.0 TFLOPS @ 4096², **161.4 TFLOPS** @ 8192² **[m]** |

The card is at spec (161 of a nominal 165 TFLOPS), so it is neither thermally nor power crippled.

### 2.2 Achievable training MFU

Generic bidirectional (MDM-style) transformer, fused AdamW, bf16 autocast, no checkpointing **[m]**:

| params | seq | batch | tok/s | MFU | peak VRAM |
|---|---|---|---|---|---|
| 42M | 1024 | 16 | 265k | 33% | 8.5 GB |
| 111M | 1024 | 16 | 122k | 47% | 12.5 GB |
| 337M | 1024 | 8 | 45.0k | 59% | 14.7 GB |
| 732M | 1024 | 4 | 21.2k | 60% | 17.1 GB |
| 113M | 4096 | 4 | 93.7k | 56% | 12.5 GB |
| 340M | 4096 | 2 | 34.6k | 65% | 14.8 GB |

Two consequences. MFU *rises* with size (small models are launch- and bandwidth-bound), so there is no
efficiency penalty for the 150M tier. And long context is cheap at this scale: 111M → 113M at seq 4096
costs only **−23%** throughput. SCMD does not inherit Pythagoras-Prover's 8192→4096 context wall,
because that wall belonged to a 4B model.

### 2.3 The three ceilings

- **VRAM — not binding.** 732M fits in 17.1 GB with plain 16 B/param AdamW **[m]**. Extrapolated cap
  ≈ 1.0B plain, ≈ 1.8B with 8-bit Adam, ≈ 2.5B adding activation checkpointing. Irrelevant at our tier.
- **Compute — not binding.** ~8.2e18 FLOP/day at the measured 95 TFLOPS **[d]**; Chinchilla-optimal
  N ≈ 1.4B for a month of wall-clock, ≈ 800M after a 3× masked-diffusion overhead.
- **Unique data — binding.** 31.6M tokens **[m]**. At diffusion's ~100-epoch repetition tolerance the
  usable budget is 3.16B token-presentations → Chinchilla-matched **N ≈ 158M** **[d]**. The same
  arithmetic for AR (15 epochs) gives N ≈ 24M.

**The 150M tier is where all three ceilings agree.** §7 shows distractor resampling relaxes even the
data ceiling.

---

## 3. Task definition

Fix an **ambient theory** `A`: the Lean 4.31.0 core, the structural tactics (`intro`, `exact`, `refine`,
`rcases`, `constructor`, `calc`, `induction`, …), and a *declared, frozen* automation set
(`rfl`, `omega`, `ring`, `norm_num`, `positivity`, `decide`, `linarith`). `A` is part of the model's
implicit knowledge and never appears in `BASE`.

An instance is `(TARGET τ, BASE B = ⟨β₁ … β_K⟩)` where each `βᵢ` is a full Lean statement
`name : type`. A solution is Lean proof source `π` such that

```
theorem τ := π      -- typechecks in environment A ∪ B
```

with every library reference in `π` drawn from `B ∪ A`. The **sufficiency guarantee** is that at least
one such `π` exists — by construction, since `B` contains the dependencies of a known reference proof.
Sufficiency asserts *existence*, not uniqueness.

### 3.1 Which dependencies? The one decision that defines the task

Two inequivalent notions:

- **(a) Source-level premises** — the identifiers written in the proof text. Measured: mean **7.8**,
  p50 4, p75 10, p90 19, p95 26, p99 48, max 207 **[m]**.
- **(b) Kernel-level closure** — every constant in the elaborated proof term
  (`Expr.getUsedConstants` over `ConstantInfo.value?`). A large superset: `simp` and `omega` bake in
  dozens to hundreds of lemmas.

**SCMD uses (a).** The model emits *source*, so `BASE` must be exactly what makes that source writable.
Definition (b) would fill `BASE` with hundreds of constants the human proof never names.

This exposes a real defect that must be handled rather than hidden: **11.2% of mathlib proofs have zero
source-level dependencies** **[m]** — `by simp`, `by omega`, `by aesop` discharge them from the *global*
simp set, not from `BASE`. For those, `BASE` is not load-bearing and the sufficiency framing is vacuous.
Three mitigations, in order of value:

1. **Canonicalisation pass.** For every proof containing a global-simp-set call, attempt
   `simp only [d₁ … dₙ]` with the dependencies made explicit, and accept the rewrite iff the REPL
   confirms it still closes the goal. This converts automation-carried proofs into `BASE`-carried ones
   and raises the dependency count where it matters. Drives off `harness.tools.ToolBus.multi_attempt`.
2. **Declare `A` explicitly** and report all results as "provable from `B ∪ A`". Honest, and it is
   exactly how a hammer is specified.
3. **Bucket, don't discard.** Keep zero-dependency proofs as an `automation-only` bucket (they teach the
   model when to *stop* reading `BASE` and just call a tactic), but exclude them from the headline
   premise-utilisation metrics.

### 3.2 Corpus, measured

mathlib4 @ `v4.31.0`, all figures **[m]**:

| quantity | value |
|---|---|
| `.lean` files | 8,169 |
| lines / characters | 2,244,317 / 94,723,694 |
| declarations (all kinds) | 221,262 |
| distinct full names / simple names | 186,442 / 165,940 |
| `theorem`/`lemma` headers | 183,683 |
| parsed into (statement, proof) | **182,250** ← examples per epoch |
| distinct Unicode codepoints | 1,457 (379 occur ≥100×) |

Token lengths under the SCMD tokenizer (§4) **[m]**:

| | mean | p50 | p75 | p90 | p95 | p99 |
|---|---|---|---|---|---|---|
| `TARGET` statement | 28.9 | 25 | 35 | 48 | 58 | 89 |
| proof | 39.2 | 17 | 43 | 90 | 143 | 336 |
| \|deps\| | 7.8 | 4 | 10 | 19 | 26 | 48 |

**Sizing `BASE` from coverage** — fraction of theorems whose full dependency set fits in K slots **[m]**:

| K | 8 | 16 | 32 | **64** | 128 |
|---|---|---|---|---|---|
| coverage | 69.6% | 86.8% | 97.0% | **99.6%** | 100% |

**K = 64 is the design point**: 99.6% coverage at a quarter the cross-attention cost of K = 128.

---

## 4. The Lean tokenizer

Trained on 7,761 mathlib files, evaluated on a held-out 408 files, all figures **[m]**:

| pre-tokenizer | vocab | chars/token |
|---|---|---|
| cl100k (baseline) | 100k | 2.86 |
| byte-level BPE (GPT-2 style) | 32k / 65k | 3.00 / 3.04 |
| whitespace + **isolate punctuation** | 8k/16k/32k/65k | 3.05 / 3.14 / 3.19 / 3.22 |
| whitespace + isolate brackets only | 32k / 65k | 4.01 / 4.14 |
| **whitespace only** (identifiers merge whole) | **32k** / 65k | **4.81** / 5.07 |

**The finding that matters: do not split identifiers.** The intuitive design — isolate `.` and `_` so
name morphology becomes compositional (`add_comm`, `mul_comm`, `add_assoc` sharing pieces) — is the
*worst* option tested, capping at 3.19 chars/token, barely above cl100k. Letting BPE merge
`Nat.succ_le_iff` into a small number of units yields **4.81 chars/token, +68% over cl100k**. Because
sequence length is dominated by the K=64 `BASE` statements, that 68% is a direct 68% cut in the
conditioning budget.

*(Methodological note: an earlier run appeared to show identifier-splitting as costless. It was void —
`_` is Unicode category `Pc` and `.` is `Po`, so the punctuation pre-tokenizer had already isolated both
and the two arms were the same tokenizer. The corrected comparison is the table above.)*

**Adopted configuration.**

- BPE, `pre_tokenizers.WhitespaceSplit()`, **no** punctuation or identifier splitting.
- Character-level initial alphabet: the 456 codepoints occurring ≥20× **[m]**. Not byte-level — byte-level
  fragments `∀ ∃ ↦ ≤ ∈ 𝕜 ℝ` into 3 tokens each before merges and measures 1.8 chars/token worse.
- `vocab = 32,768`. 65k buys +5.4% compression for +25M embedding params and doubles output-head FLOPs
  (2·d·V per position: 11% of forward FLOPs at 65k vs 5.5% at 32k) — roughly a wash, and the pointer
  head (§5.3) removes most of the reason to want rare names in-vocab. Revisit at ≥400M.
- Special tokens: `<pad> <mask> <target> <base> <premise> <proof> <eos> <unk>`, plus K pointer slots
  `<ptr:0…63>` which live in the *output* space only (§5.3).

The shipped artifact is `research/scmd/lean_ws32k.json`, verified at 4.81 chars/token on the 408-file
holdout **[m]**. It tokenizes a dense statement as:

```
theorem Nat.succ_le_iff {m n : ℕ} : succ m ≤ n ↔ m < n := by omega
→ ['theorem','Nat.succ','_le_iff','{m','n',':','ℕ}',':','succ','m','≤','n','↔','m','<','n',':=','by','omega']
```

19 tokens for 66 characters. Note `ℕ}` as a single unit and `Nat.succ_le_iff` in two — the merges the
punctuation-isolating variant is structurally forbidden from finding.

---

## 5. Architecture

**SCMD** = a permutation-invariant premise encoder + a masked-diffusion proof decoder with a pointer
head. Reference implementation: `research/scmd/model.py` (benchmarked below).

```
TARGET  ──►┐
           ├─► shared bidirectional ENCODER (n_enc layers) ─► memory  ──┐
BASE β₁…β_K ┘   applied INDEPENDENTLY per statement                     │
                                                                cross-attention
                                                                        │
   y_t (partially masked proof) ─► DECODER (n_dec layers, bidir.) ◄──────┘
                                          │
                                    ┌─────┴─────┐
                              vocab head   pointer head
                              (32,768)     (K=64 slots)
```

### 5.1 Permutation invariance, by construction

Each `βᵢ` is encoded **independently** — no cross-premise attention, no premise-index positional
encoding. Attention is permutation-equivariant over its keys, so cross-attention over the concatenated
premise states is exactly invariant to reordering `BASE`. Invariance is a structural property, not
something learned from shuffle augmentation.

This is also the efficiency argument. Encoding 64 premises as one 2048-token sequence costs 2048² ≈ 4.2M
attention pair-ops; encoding them as 64 independent 32-token sequences costs 64 × 32² ≈ 65k — **64×
cheaper** — while cross-attention from the short decoder stays linear in K. It is what makes K=64
affordable at 150M on one 4090.

### 5.2 Sequence budget

Set from the measured percentiles: `Lp = 32` (premise slot; mean statement is 28.9), `Lt = 128`
(`TARGET`; p99 is 89), `Ly = 384` (proof; p99 is 336, so >99% coverage), `K = 64`.
Encoder sees 128 + 64×32 = 2,176 tokens/example; decoder 384. Proofs over 384 tokens (<1%) are dropped
in the pilot and handled by block diffusion at scale-up.

### 5.3 The pointer head — where "combinatorial" becomes literal

At each decoder position the output distribution is a softmax over the concatenation
`[vocab logits (32,768) ; pointer logits (K)]`. Pointer logits are
`⟨W_q · h_t , W_k · pool(βᵢ)⟩ / √d`. Emitting `<ptr:i>` splices premise `i`'s **name** into the proof;
generation continues normally afterwards, so `<ptr:17>.mp h` renders as `Nat.succ_le_iff.mp h`.

Three properties follow, and they are the architectural core of the proposal:

1. **Generalisation to unseen premises.** A premise's name never needs to be in-vocabulary — the encoder
   *reads* it. New mathlib lemmas, downstream-project lemmas, and user-local `have`s are all usable
   without retraining. This is the failure mode LeanPremise had to solve with dynamic adaptation.
2. **The model is forced to read statements, not memorise names.** Pointer logits depend only on the
   encoded statement, so the only route to the right slot is through the type.
3. **The output space is literally "select and arrange over the presented set"** — claim C1 made
   mechanical.

### 5.4 Configurations, measured on `node1`

`K=64, Lp=32, Lt=128, Ly=384`; params counted, throughput measured, 182,250 examples/epoch **[m]**:

| tier | d | heads | n_enc | n_dec | vocab | params | batch | ms/step | ex/s | epoch | epochs/day | peak VRAM |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **pilot** | 512 | 8 | 4 | 6 | 16,384 | **47.0M** | 32 | 135.7 | 235.8 | 12.9 min | **111.8** | 11.7 GB |
| **main** | 768 | 12 | 6 | 8 | 32,768 | **144.8M** | 16 | 181.1 | 88.3 | 34.4 min | **41.9** | 13.8 GB |
| stretch | 1024 | 16 | 8 | 14 | 32,768 | **371.8M** | 8 | 210.2 | 38.1 | 79.8 min | 18.0 | 15.5 GB |

The architecture processes 88.3 × 2,560 = **226k tokens/s** at 145M **[d]**, against 122k tok/s for a
generic dense 111M model at seq 1024 **[m]** — ~1.9× better, because most tokens traverse only the
6-layer encoder over short sequences. Peak VRAM never exceeds 15.5 GB, leaving headroom for larger K.

**Headline: a complete 100-epoch main run is 2.39 days. The pilot is 21.5 hours.** **[d]**

---

## 6. Diffusion formulation

**Forward process** — absorbing-state (masked) diffusion in the MDLM parameterisation. Sample
`t ~ U(0.001, 0.999)`; mask each proof token independently with probability `t`. `TARGET` and `BASE` are
never corrupted: they are clean conditioning, as in Pythagoras-Prover's fixed input block.

**Loss** — the continuous-time NELBO reduces to weighted cross-entropy on masked positions only:

```
L = E_t E_q [ (1/t) · Σ_{i : y_t^i = <mask>} −log p_θ(y_0^i | y_t, TARGET, BASE) ]
```

over the joint `[vocab ; pointer]` space. Where a gold token is a premise reference, the gold label is
the pointer slot, not the name's text tokens.

**Tactic-granular masking.** With probability `p_tac = 0.5`, mask whole Lean tactics as units rather
than random tokens — Pythagoras-Prover reports this is what keeps training stable on long Lean proofs.
Tactic spans come from the REPL's syntax tree, not regex.

**Length.** Fixed `Ly = 384` with a learned `<eos>` and `<pad>` tail; the model learns to place `<eos>`.
Block diffusion (blocks of 64, AR across blocks) is the scale-up path for long proofs.

**Sampling.** 32–64 denoising steps with confidence-ordered unmasking (top-k most-confident positions
finalised per step).

**Verifier-guided local repair — claim C3, operationally.** Sample a candidate, check it with
`harness.tools.ToolBus`. On failure, Lean returns an error *position*; map it to the enclosing tactic
span, re-mask exactly that span, and re-denoise conditioned on the surviving proof and the error
message. Iterate up to `r = 4` rounds. This is the same forward process, not an extra corrector model —
Diffusion-Proof needed a separately fine-tuned dLLM-Corrector-7B for the equivalent capability.

---

## 7. Data pipeline

```
mathlib4 v4.31.0
   │  (1) declaration extraction — ToolBus, per-file environment
   ├──► (name, statement source, proof source, syntax tree, file, namespace, date)
   │  (2) canonicalisation — simp → simp only [deps], REPL-verified   (§3.1)
   │  (3) dependency extraction — source-level identifiers, resolved against the environment
   │  (4) distractor sampling — three tiers + near-misses            (§7.1)
   │  (5) shuffle BASE; sample K per example; tokenize
   └──► training shards on /data
```

Steps 1–3 run once (hours, CPU-parallel over 24 cores). **Steps 4–5 run every epoch** — see §7.2.

### 7.1 Distractor sampling is the whole experiment

If distractors are uniform draws from 186,442 names, a topology lemma sits beside a `Nat` goal and the
model learns a shallow topic filter, not proof combinatorics. **This is the single largest risk to the
validity of the result.** Four tiers, mixed on a curriculum:

| tier | source | purpose |
|---|---|---|
| `random` | uniform over the library | easy negatives, teaches basic filtering |
| `sibling` | same file / same namespace | shared vocabulary, no topic shortcut |
| `retrieval-hard` | top-scoring non-dependencies under BM25 over statement text | *looks* applicable |
| `near-miss` | a true dependency, syntactically mutated: `≤`↔`<`, swapped arguments, dropped or weakened hypothesis | forces reading the type, not the shape |

Near-misses must be REPL-checked to be *not* provably equal to the original, else they are silently
correct. Curriculum over the run: mixture weights anneal from `(0.70, 0.25, 0.05, 0.00)` to
`(0.10, 0.25, 0.35, 0.30)`.

Also mandatory: **shuffle `BASE` per example** (else the pointer head learns position priors — true
dependencies must be uniform over slots) and **vary K per example**, `K ~ U{8, 16, 32, 64}` with padding,
so the model generalises across `BASE` sizes rather than overfitting one arity.

### 7.2 Distractor resampling relaxes the data ceiling

§2.3 caps the model at ~158M from 31.6M unique tokens. That bound is conservative here. Re-drawing
distractors every epoch means the theorem repeats but *the instance does not*: the number of distinct
`BASE` sets per target is combinatorially large, and the discrimination problem is fresh each epoch.
Nothing in the corpus repeats verbatim except the target statement and its gold proof.

Per epoch the model processes 182,250 × 2,560 = **466.6M token-presentations** **[d]**; the 100-epoch run
is 46.7B. Total training cost ≈ **1.33e19 FLOPs** **[d]**. For calibration, the Prabhudesai et al.
crossover `C_crit ≈ 192 · U^2.174` at U = 3.16e7 gives **≈ 3.9e18 FLOPs** **[d]** — the planned run sits
**~3.4× past the predicted point where diffusion overtakes autoregression** at this corpus size. That is
the quantitative reason to expect the AR baseline in §9 to lose.

### 7.3 Splits — leakage is the default failure

A random theorem split leaks badly: neighbouring lemmas in one file are near-duplicates, and a `_iff`
variant sitting next to its `_le` sibling makes the test set trivial. Two held-out sets, both reported:

- **File/namespace split** — hold out whole files, 5% (408 files **[m]**, matching the tokenizer split).
- **Temporal split** — hold out theorems added after a fixed mathlib date. The honest generalisation test.

The tokenizer is trained on the training files only **[m]** — already the case for the artifacts in §4.

---

## 8. Hyperparameters

### 8.1 main-150M (the data-matched run)

| group | parameter | value | note |
|---|---|---|---|
| model | d_model / heads / head_dim | 768 / 12 / 64 | |
| | n_enc / n_dec | 6 / 8 | 144.8M params **[m]** |
| | MLP | 4× d, GELU | |
| | norm | LayerNorm, pre-norm | |
| | attention | bidirectional both stacks; SDPA/flash | no causal mask anywhere |
| | positional | learned, separate enc/dec tables | **no** cross-premise positions (§5.1) |
| | tying | output vocab head ↔ token embedding | |
| | dropout | 0.0 encoder / 0.1 decoder | masking + resampling are the main regularisers |
| data | K / Lp / Lt / Ly | 64 / 32 / 128 / 384 | from measured percentiles §3.2 |
| | vocab | 32,768 | §4 |
| diffusion | schedule | linear, `t ~ U(0.001, 0.999)` | MDLM absorbing state |
| | loss weight | `1/t` on masked positions | continuous-time NELBO |
| | `p_tac` | 0.5 | tactic-granular vs token masking |
| optim | AdamW, fused | β=(0.9, 0.95), eps=1e-8, wd=0.1 | |
| | peak LR | 3e-4 | cosine → 3e-5 |
| | warmup | 2,000 optimizer steps | |
| | grad clip | 1.0 | |
| | precision | bf16 autocast, fp32 master | 13.8 GB peak **[m]** |
| | EMA | 0.999 | evaluate the EMA weights |
| batch | micro-batch | 16 examples | measured max at this tier **[m]** |
| | grad accum | 4 → **64 effective** | 2,848 optimizer steps/epoch **[d]** |
| schedule | epochs | 100 | diffusion repetition budget (§1, C2) |
| | wall-clock | **2.39 days** | 41.9 epochs/day **[m]** |
| | total optimizer steps | 284,800 **[d]** | |
| sampling | denoise steps | 32 (eval) / 64 (final) | confidence-ordered unmasking |
| | repair rounds | 4 | REPL-guided re-masking (§6) |

### 8.2 pilot-40M (run this first)

Identical except: d=512, heads=8, n_enc=4, n_dec=6, vocab=16,384 (47.0M **[m]**); peak LR 6e-4;
micro-batch 32, accum 2 (64 effective); **111.8 epochs/day**, 100 epochs in **21.5 hours** **[m/d]**.

A 20-epoch smoke test is 4.3 hours, so several configurations fit in a day and the AR-vs-diffusion
question is answerable inside a week.

---

## 9. Evaluation

**Primary metric: verified pass@k** via `harness.tools.ToolBus` against Lean 4.31.0 — not string match.
Report pass@1, pass@8, pass@32.

**The baseline that decides the project.** An autoregressive decoder on the *same* premise encoder, same
parameter count, same data, same wall-clock — three matched comparisons (equal params / equal FLOPs /
equal epochs), since the C2 claim is specifically about repetition tolerance. Without this the run
proves nothing.

**External calibration:** LeanHammer with ground-truth premises = 43.0%. Not a like-for-like comparison
(different premise-set construction) but it is the standing number for "given sufficient premises, how
often can you finish".

**Diagnostics.**

- Premise utilisation: precision/recall of pointer emissions against gold dependencies.
- Robustness curves: pass@1 as a function of K, and of distractor tier mixture.
- Parallelism/order: Average Finalization Parallelism and Kendall's τ of the unmasking order, to see
  whether the model actually decodes non-sequentially or collapses to left-to-right.
- Repair yield: pass@1 before vs after each of the 4 REPL-guided repair rounds — this isolates C3.

**The sufficiency ablations, which are honesty checks and not optional.**

| ablation | expected | if violated |
|---|---|---|
| `BASE` = gold deps only, K = \|deps\| | ceiling | — |
| `BASE` = gold deps + distractors | headline | — |
| **gold deps *removed* from `BASE`** | **collapse to ~0** | the model memorised mathlib; the whole result is void |
| `BASE` shuffled at eval | identical to unshuffled | invariance claim (§5.1) is broken |
| premise names replaced by fresh opaque names, types intact | small drop only | the model reads names, not types |

The third row is the load-bearing one. If performance does not collapse when the true dependencies are
withheld, the model is reciting mathlib and every other number in the report is meaningless.

Eval cost: pass@32 over ~1,000 held-out theorems is ~32,000 kernel checks; at 1–5 s each across 24 cores
that is 1–2 hours **[d]**, and it runs on CPU concurrently with GPU training.

---

## 10. Risks and kill criteria

| # | risk | detection | action |
|---|---|---|---|
| R1 | Memorisation, not assembly | deps-removed ablation does not collapse | stop; fix splits; re-run |
| R2 | Distractors trivially separable | near-100% premise precision with low pass@1 | escalate distractor tiers; the bottleneck is synthesis, re-scope |
| R3 | `BASE` not load-bearing | 11.2% zero-dep proofs **[m]**; low pointer usage | canonicalisation pass (§3.1); bucket separately |
| R4 | Diffusion loses to matched AR | pilot pass@1 after 100 epochs | **kill before the main run** — C1/C2 are false at this scale |
| R5 | Order collapse to left-to-right | Kendall's τ ≈ 1, AFP ≈ 1 | raise `p_tac`; the parallelism audit (arXiv 2601.15593) finds this is common |
| R6 | Long-proof tail excluded | 336-token p99 vs Ly=384 **[m]** | block diffusion at scale-up; report the excluded <1% |
| R7 | Source-level ≠ kernel-level sufficiency | a proof typechecks using an `A` member we did not declare | freeze and publish `A`; audit with `#print axioms` |

**R4 is the gate.** The pilot costs 21.5 hours and answers the research question. Do not start the
2.4-day main run until the pilot beats its matched AR baseline on verified pass@1.

---

## 11. Execution plan

| phase | deliverable | cost |
|---|---|---|
| P0 | Extraction + canonicalisation + distractor sampler; shards on `/data`; deps-removed ablation harness | 2–3 days, CPU |
| P1 | Tokenizer frozen at 32k (artifact exists: 4.81 chars/token **[m]**) | done |
| P2 | pilot-40M + matched AR baseline, 100 epochs each | 2 × 21.5 h |
| P3 | **Gate on R4 + the sufficiency ablations** | 1 day eval |
| P4 | main-150M, 100 epochs, EMA, full eval | 2.4 days |
| P5 | Only if P4 clears: synthetic saturation data → stretch-372M | 5.6 days/run |

Total to a defensible yes/no on the central claim: **~1 week**, of which 43 hours is GPU.

The stretch tier is data-gated, not compute-gated: 372M needs ~7.4B token-presentations at
Chinchilla-matching, which mathlib alone cannot supply even at 100 epochs. That is what a
forward-saturation generator (à la INT, or E-prover saturation over the mathlib environment) is for —
it manufactures `(TARGET, sufficient BASE, proof)` triples with sufficiency free by construction, in
unbounded quantity. Build it only after P3 clears.

---

## Appendix A — provenance of every measurement

| # | quantity | how |
|---|---|---|
| A1 | node1 specs, 161 TFLOPS BF16 | `ssh node1`, `nvidia-smi`, torch matmul bench |
| A2 | MFU table §2.2 | 42M–732M bidirectional transformer, fused AdamW, seq 1024/4096 |
| A3 | corpus counts §3.2 | 8,169 files under `library/.lake/packages/mathlib/Mathlib` |
| A4 | \|deps\| distribution | source-identifier extraction resolved against 186,442 declared names |
| A5 | tokenizer table §4 | 6 BPE configs × 2 vocabs trained on 7,761 files, evaluated on 408 held out |
| A6 | statement/proof token lengths | the adopted 32k tokenizer applied to all 182,250 parsed blocks |
| A7 | SCMD throughput §5.4 | the reference implementation, three tiers, on node1 |

**Caveat on A4.** Dependency extraction for these measurements was *source-regex* (identifiers resolved
against the declared-name set), not REPL elaboration. It over-counts: local hypotheses and dot-notation
projections are picked up as premises (e.g. `f`, `trans_le` appeared in sampled examples). The
production pipeline (§7, step 3) must resolve identifiers through the actual Lean environment via
`ToolBus`. Expect the true |deps| distribution to be somewhat *tighter* than mean 7.8 — which moves K=64
coverage above the measured 99.6%, so the K=64 design point is safe either way.

## Appendix B — key prior art

| work | relation |
|---|---|
| Diffusion-Proof (2606.19315) | first dLLM prover; fine-tunes Fast-dLLM-V2-7B; **no premise conditioning** |
| Pythagoras-Prover-Diffusion (2606.12594) | block diffusion, tactic-granular masking (adopted here); fine-tune |
| Beyond Autoregression / MGDM (2410.14157) | 6M diffusion > 303M GPT-2 > 13B LLaMA on Sudoku/Countdown — basis of C1 |
| Diffusion Beats AR in Data-Constrained Settings (2507.15857) | R_D\* 513 vs 32; `C_crit ≈ 192·U^2.174` — basis of C2 |
| Premise Selection for a Lean Hammer (2506.07477) | **43.0%** with ground-truth premises — the number to beat |
| DIFUSCO (2302.08224) | discrete graph diffusion for MIS/TSP — the subset-selection precedent |
| Diffusion on Syntax Trees (2405.20519) | CFG-valid diffusion + value-guided search — scale-up path for typed denoising |
| Constrained Diffusion for Code (2605.16829) | constraint enforcement inside the denoising loop — path to type-correct intermediates |
| LeanDojo (2306.15626) / ReProver | premise retrieval + AR tactic generation — the autoregressive incumbent |
| Parallelism in MDLMs (2601.15593) | AFP / Kendall's τ methodology for R5 |
