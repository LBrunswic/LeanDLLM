# Method facts: model, training, sampling (v6 generation 1)

Collected 2026-12-11 on node1, read-only. **Path convention:** `W/` = `~/LeanDLLM-v6-gen1b-wt` (the v6
worktree, authoritative for v6 code and configs; HEAD `da414d0`). `B/` = the bridge worktree
(`~/LeanDLLM/.claude/worktrees/bridge-cse_…`). `deck` = `~/Dropbox/LeanDLLM-literature/scmd-v6beta-arms-2026-10-19-r5.md`.
Tags: [m] measured, [d] derived, [code] read from code.

---

## 0. Arms at a glance

| arm | config (`W/configs/`) | what differs from A0 |
|---|---|---|
| **A0** | `pilot40m-v6-none.toml` → `pilot40m-v6.toml` | the control: masked diffusion, model tier `pilot_v6` |
| **A5** | `ar40m-v6.toml` | `run.arm="ar"` (causal decoder), `ar_scoring="natural"`, `eos_terminator=false`, `pad_weight=1.0` (lines 35–42) |
| A1 | `pilot40m-v6-a1.toml` | data only: `train_families=["mathlib","init","std"]` (drops FLT/P2M, NS/Euler) |
| A2 | `pilot40m-v6-contentnorm.toml` | `pad_norm="content"` + `clip_norm=4.929` (rescaled for the larger loss denominator ratio) |
| A4 | `pilot40m-v6-tree.toml` | proofs as Lean syntax trees (`pilot_v6_tree`, tree sidecar, frontier policy); `eos_terminator=false`, `pad_weight=1.0` |
| A6 | `pilot40m-v6-dv.toml` | dynamic vocabulary (`pilot_v6_dv`), its own DV view (534,139 rows, 751,140 steps) |
| A8 | `pilot40m-v6-curriculum.toml` | data order: Init+Std → +mathlib → +FLT/NS-Euler, phases advanced by held-out loss |

Arm ↔ tier map and the Holm family: `W/doc/v6-gates-draft-2026-10-19.toml:430-446` (`ar_arms=["a5"]`, `dv_arms=["a6"]`, `tree_arms=["a4"]`).

---

## 1. Architecture (A0 = tier `pilot_v6`)

**Lineage of the config** [code]: `PILOT = ScmdConfig(vocab_size=16384, d=512, h=8, n_enc=4, n_dec=6)`
(`W/scmd/model/scmd.py:807`) → `PILOT_V5E = replace(PILOT, vocab_size=2560, lt=1024, ly=512, lp=256,
k_max=128, n_enc=2, n_dec=9, index_pool=1024, n_roles=11, anchor="late", slot_pack=True, pool_own=True)`
(`:1052-1055`) → `PILOT_V6 = replace(PILOT_V5E, n_core=500, core_shown=True, index_pool=1024)` (`:1117`).

| quantity | value | source |
|---|---|---|
| width d / heads h / head dim | 512 / 8 / 64 | `scmd.py:807` |
| encoder / decoder layers | **2 / 9** (decoder gets the depth, maintainer ruling) | `scmd.py:1035-1055` |
| FFN | 4× GELU MLP, bias-free | `W/scmd/model/layers.py:404` |
| norm | pre-norm LayerNorm; encoder final LayerNorm | `layers.py:417-468`; `scmd.py:217` docstring |
| tokenizer vocab V_tok | 2,560 (cst2k, refit on v6 text) | `scmd.py:1029`; `pilot40m-v6.toml:75` |
| static ambient core | 500 constants as tied output rows → **V_out = 3,060** | `scmd.py:1095-1117` |
| slots K_max | 128 | `scmd.py:1053` |
| index-token pool H | 1,024 read-only handles (+ overflow `<c>`) | `scmd.py:1108-1117` |
| lengths | target Lt 1,024 · slot Lp 256 · proof canvas Ly 512 | `scmd.py:1036-1046` |
| roles | 11-row role table (pad, target, 9 slot kinds: theorem, definition, structure, class, constructor, projection, instance, axiom, other) | `scmd.py:990-1010` |
| **parameters** | **47,744,513** [d], also recorded `n_params` in A0's final checkpoint meta [m] | `scmd.py:1110-1115`; `/data/scmd/runs/pilot40m-v6-none-s1/ckpt/step_00745380.meta.json` |
| init | N(0, 0.02) on embeddings and bias-free linears | `scmd.py` `init_std` field |
| dropout | 0.0 (decoder residual dropout field exists, unused) | `scmd.py` `dropout_dec` |

**Id layout** (`scmd.py:342-350`): `[0,V_tok)` tokenizer · `[V_tok,V_out)` core tokens · `[V_out,V_out+K)`
**pointers, slot j = V_out+j (proof only)** · `[V_out+K, …+H)` index tokens η_h (read only) · `<c>`.
The output is **one joint softmax over `[0, V_out+K)` = 3,188 classes**. Index tokens cannot be emitted.

**Set encoder** (`W/scmd/model/encoder.py:1-45, 135-240`): ONE weight-shared pre-norm Transformer stack
encodes the TARGET and each BASE slot *separately*; slots are folded into the batch,
`(B, K, Lp) → (B·K, Lp)`, so no operation can see another slot → **permutation invariance over BASE is a
property of the reshape**, not a symmetriser (checked to 1e-12 fp64; no parameter may have a K-sized
axis, `Scmd.k_axis_offenders`). Target vs slot is distinguished by the role table. `slot_pack`: each slot
runs only over its real tokens, grouped by power-of-two length (`scmd.py:375-381`).
- Slot content: own statement (kernel type, constants written as handles η_h, names never shown), then
  companions (equation lemmas, constructors) (`scmd.py:1043-1046`).
- **Pointer key** `pooled_j` = masked mean of slot j's *own statement* only (`pool_own`, `scmd.py:382-387`).
- **Late anchoring** (`anchor="late"`): after the slot pass, every index-token position (in target and
  slot memory) whose constant is shown by slot j gets `ptr_in(pooled_j)` added; unshown handles get a
  learned `U` (`scmd.py:366-370`, `encoder.py:160-175`). `core_shown`: a core constant that is also shown
  by a slot gets the same anchor (`scmd.py:421-433`).
- Decoder cross-attention memory = `[target ; all real slot tokens]` (token level, not pooled summaries)
  (`encoder.py:30-45`). Cross-attention is never causal.

**Positional scheme**: learned absolute. `pos_enc = nn.Embedding(max(Lt, Lp), d)` shared between target
and slots (a within-slot position, never a slot index) (`encoder.py:142-150, 239, 607-613`); decoder has
its own learned `pos_dec` over Ly (`scmd.py:1829`). No RoPE.

**Decoder** (`layers.py:437-468`; `scmd.py:1810-1896`): 9 × [pre-norm self-attention (bidirectional for
diffusion; `causal` is threaded to this mask only), cross-attention into the memory, MLP]. Input at a
proof position = `emb(tok) + pos_dec(pos)`; a pointer token at the input is embedded as
`emb(PREMISE_ID) + ptr_in(pooled_k)` (`scmd.py:1810`). **The decoder takes no noise level / timestep**
(no t-embedding; `B/doc/theory-logit-error-model.md:18-26`).

**Output head** (`W/scmd/model/heads.py:131-185, 244`): vocab logits = tied embedding
`F.linear(x, emb.weight)` (`scmd.py:1896`); pointer logits = bilinear
`(ptr_q x)·(ptr_k pooled_j)/√d + balance`, absent slots −∞, `<mask>` forbidden. `balance` (a scalar) and
a scale on `ptr_q` are solved at init on a forward pass so the pointer half holds the exchangeable mass
K/(V_out+K) = 128/3,188 = 0.0402 [d] (R9 calibration; `scmd.py:39-60`, `:1103-1105`).

**AR twin**: `ScmdConfig.matched_ar()` = `replace(self, causal=True)` — "the ONLY permitted difference"
(`scmd.py:739-741`); same parameter count, asserted by `tests/unit/test_model_v6_ar.py`
(`ar40m-v6.toml:1-19`). The ambient core / late anchoring is per-position and causal-safe.

**A6 dynamic vocabulary (brief)** (`W/scmd/model/dv.py:1-45`; `scmd.py:1126-1165`): no static core rows
and no handle table; every entity (constant, local, hypothesis) occurrence is read through its
declaration's *anchor* (the entry's pooled vector via `ptr_in`, a stub's mention-mean, or a binder's
state), plus 4 learned kind rows. Output is one joint softmax over
`[V_out=2,560 | K entries | Lt target positions | Ly proof positions | allocate×4 kinds]` — i.e. a
pointer can point at a premise, a target binder or an earlier proof binder. Cross-attention init std 0.1
(R21), `dynamic_size` 2,048.

**A4 tree (brief)**: same encoder/decoder parameters bit-for-bit; the decoder runs over a node canvas of
Lean surface-syntax constructors (≈587 constructor rows, structural PE: depth, child index, parent kind,
slot, path) with a frontier policy (`scmd.py:115-140`; `pilot40m-v6-tree.toml`).

---

## 2. Diffusion objective (A0)

`W/scmd/model/objective.py:1-60, 450-690`; `W/scmd/model/noise.py:86-203`. Whitepaper §6 (`whitepaper.md:897`).

- **Forward process**: absorbing `<mask>`, linear schedule `α_t = 1−t`, mask prob = t, **one t per
  example** `t ~ U(0.001, 0.999)` (`noise.py:86-87, 143-200`). The **whole Ly canvas is corrupted**
  (proof, `<eos>`, `<pad>` tail).
- **Weight**: `−α'_t/(1−α_t) = 1/t` (MDLM eq. 10, `sahoo2024mdlm`) (`noise.py:163-171`); max 1,000.
- **Loss**: CE on a *gather* of masked positions only (exact zero gradient elsewhere), weighted by 1/t;
  per step `L = Σ w_i·c_i·CE_i / Σ (1/t_i)` accumulated additively over micro-batches
  (`objective.py:212-262`, `:585-645`). Unbiasedness of the 1/t estimator is checked against the closed
  form (`objective.py:17-41`, NELBO rel. err ≤ 0.02 over 1e5 draws).
- **Pad weighting** (A0: `pad_weight = 0.1`, `pad_norm = "base"`): `<pad>`-tail positions get class
  weight 0.1 in the numerator; the denominator keeps the unweighted Σ1/t, so down-weighting changes
  the gradient direction, not its scale (`objective.py:99-124, 618-645`). A2's `content` divides by Σ1/t
  over content+pointer positions only.
- **`eos_terminator = true`**: an `<eos>` is written after each proof and scored at weight 1
  (`objective.py:358-378, 572-580`); `pilot40m-v6.toml:104-105`.
- **Masking granularity**: token-wise. Tactic-span masking exists (`p_tac`, default constant 0.5 in
  `noise.py:89`) but **`p_tac = 0.0`** in `W/configs/base.toml` and is not overridden in v6.
- **Pointer labels**: a premise citation in the gold proof is the id `V_out + j` for its slot j; it is
  just another class in the joint softmax, so pointer CE is part of the same masked CE (no separate loss;
  `ptr_aux_weight = 0`). Slot order is reshuffled per load, so "slot j" carries no fixed meaning.

---

## 3. A5, the matched AR arm — exact diff

`W/configs/ar40m-v6.toml:1-42`; `W/scmd/model/objective.py:692-812`; `W/scmd/model/scmd.py:739`.
- Same model tier `pilot_v6`, built `causal=True` (causal mask on decoder self-attention only) → same
  47,744,513 parameters, same view, slices, batch, WSD trunk, checkpoints, init-seed rule.
- `matched_pair_diff(A0, A5)` reads exactly: `pad_weight 0.1 → 1.0`, `eos_terminator True → False`,
  `ar_scoring "all" → "natural"` (+ `run.arm`). The diffusion knobs are *refused* on the AR arm.
- **Natural AR objective**: teacher forcing, position i reads `[<proof>, y_0 … y_{i−1}]`; the target
  is the proof plus its `<eos>` (the AR class writes the `<eos>` itself, hence `eos_terminator=false`);
  scored positions = proof + `<eos>`, never `<pad>`; per-token mean CE (`objective.py:706-722, 787-810`).
- Stated non-matches: the AR arm is trained on a shorter task (no pad tail); the losses of the two arms
  are never compared, only verified pass@k (`ar40m-v6.toml:18-27`; deck §10). Under l1seq the pair is
  *any-order sequential vs left-to-right* (`du2026a3` framing; deck §10).

---

## 4. Training recipe (all arms unless noted)

Sources: `W/configs/pilot40m-v6.toml`, `W/configs/base.toml`, `W/scmd/train/run.py:226-237`,
`W/scmd/train/loop.py:177-280, 389, 442-481`.

| item | value |
|---|---|
| optimizer | AdamW (fused, decoupled wd), β = (0.9, 0.95), ε = 1e-8 (`run.py:227`; A0 checkpoint meta) |
| weight decay | 0.1 on matrices only; embeddings, LayerNorm, biases and the R9 `balance` scalar exempt (`loop.py:442-465`; `base.toml:88`) |
| grad clip | 1.0 (A2: 4.929) |
| batch | micro 8 × accum 8 = **64** examples/step, length-bucketed (`len_bucket`, `k_bucket`) (`pilot40m-v6.toml:90-91`) |
| LR | WSD: warmup 2,000 steps → hold 3e-4 → linear decay over last 1/15 to 3e-5 (`:92-100`) |
| population | 529,986 trainable rows (v6b encode view, 5 families) (`:80`) |
| steps/epoch | ceil(529,986/64) = **8,282** (`:20-21`) |
| **3× trunk** | 90 epochs = **745,380 steps** = 47.7M examples seen (`:23`; A0 meta `examples_seen 47,698,740`) |
| **1× read** | a cooldown *branch* off the trunk at epoch 28 (step 231,896), decaying over 2 epochs to end at epoch 30 = **248,460 steps**; ≈ v5e's 100-epoch budget (252,300 steps, −1.52%) (`:22-36`) |
| EMA | decay 0.999; **draws use EMA weights** (`base.toml:89`; `W/scmd/eval/v5e_draw.py:1`) |
| precision / kernels | bf16 autocast, `torch.compile` (default mode) + FlexAttention BlockMask on decoder cross-attention (`:107-112`) |
| checkpoints | one per epoch, all kept (`:139-149`) |
| in-loop eval | held-out NELBO every 5,000 steps over 1,000 rows stratified across the 5 held-out slices, 4 t-draws (`:114-136`) |
| seeds | one per arm, `init_seed_from_run` |

**Hardware and wall time** (from checkpoint metas, first→last checkpoint, includes in-loop eval and any
pauses, so an *effective* rate) [m]:
- A0: RTX 5080 16 GB (ws-rtx5080-top), torch 2.11.0+cu128, ≈1,198 ms/step effective, trunk ended
  2026-11-07.
- A1: RTX 5080 (top GPU1), ≈922 ms/step. A2: node1 RTX 4090, ≈949 ms/step (8,282→745,380 in ~8.1 days).
- A5: trained on the remote site (run dir not on node1); epoch 90 reached by 2026-11-10 (`B/` git log
  `a580c1d`, `69b1af9`). A6 pre-flight on a 5080: 1,131.8–1,188.8 ms/step median, 13.2 GB peak
  (`W/doc/v6-gen1-implementation-2026-10-19.md:1428`).
- Paper-safe statement: "≈0.9–1.2 s/step on a single RTX 4090/5080; ≈8 GPU-days per 90-epoch trunk".

---

## 5. Sampling

### 5.1 Diffusion: **l1seq** (`ConfidenceSampler` + l1 grammar + one take per step + early exit)
Pins: `W/doc/v6-gates-draft-2026-10-19.toml:469-474` ([S50], 1× read) and `:712-732` ([S50b], 3× read):
`sampler_syntax="l1"`, `sampler_max_take_per_step=1`, `sampler_early_exit=true`,
`sampler_temperature=0.7`, `sampler_steps=512` (= Ly), `draw_batch=32`; [S50b] adds
`draw_precision="bf16"`, `sampler_abort_after_step=256`.

Per step (`W/scmd/model/sample.py:636-1000`, esp. `:840-915`):
1. Start from an all-`<mask>` canvas of Ly = 512; the encoder runs **once** per call.
2. One decoder pass gives the joint `[V_out+K]` distribution at every masked position; logits are
   masked by the **l1 grammar** (below) and constraints.
3. At T = 0.7 a token is *sampled* at every masked position; its **confidence = the untempered
   probability of the sampled token** (`sample.py:876-884`).
4. Rank masked positions by confidence; positions whose argmax is `<pad>` are excluded from the ranking
   (R10, prevents pad cascades) (`sample.py:1-25, 892-915`).
5. **Commit exactly one position per row per step** (`max_take_per_step=1`); committed positions are
   absorbing (carry-over).
6. **Early exit**: stop a batch once every row has a committed `<eos>` with everything left of it
   committed; exact — decoded text and generator state bitwise identical to the full loop
   (`sample.py:270-302`; `B/doc/seq-early-exit.md`: 128/128 identical, 3.8–6.4× faster).
7. **Cap 256** ([S50b]): a row not done by step 256 is *aborted* and scored as a failure; this is exact
   censoring of the uncapped trajectory (`sample.py:396`; `W/doc/draw-speed-2026-11-02.md` §3c). Motivation
   [m]: rows past 256 steps were 25.5% of A1's candidates, 88% of decoder row-steps, and solved 0 of 319
   solved targets.

So l1seq is an **any-order, one-token-per-step, confidence-ordered sampler at T = 0.7**, i.e. sequential
decoding in a learned order (step budget = Ly so every position can be committed singly).

**l1 grammar** (`B/doc/syntax-decoder-l1.md`; `W/scmd/model/syntax.py`): a training-free logit mask
enforcing the view's hole grammar — a TEMPLATE token of arity a opens a holes that must be filled by
NAMEs (local, `⟨self⟩`, an available core id, or a pointer to a real slot); `<eos>` legal only with no
hole open; `<pad>` transparent. Feasibility on a partially filled canvas is exact via a monotone
one-integer parse state (two scans). It removed the 35.3% of v5e draws that failed to decode.

**bf16 equivalence** [m] (`draw-speed-2026-11-02.md:176-190`): A1 1×, 961 targets × 160, bf16 vs fp32
pass@32 0.28286 vs 0.28331, Δ −0.00045 [CI −0.00314, +0.00221].

### 5.2 AR: `ArSampler` (A5)
`W/scmd/eval/v5e_cli.py:697-715`; `W/scmd/model/sample.py:1213-1260, 1345-1352`. Left-to-right,
T = 0.7 (the only flat pin A5 is held to: `v6-gates-draft:441-444`), `eos_id` = `<eos>`, exact early exit,
no KV cache; `<pad>` forced where the model's argmax is `<pad>` (R10 counterpart). No l1 grammar on the
AR arm. 160 draws on all five slices.

### 5.3 Draw protocol and pass@k
- **One fixed load per target** (same BASE, slot order, distractors for every draw and arm):
  `load_seed = 20261004`, epoch 0; generator seeded per target (`v5e_draw.py:1-15, 45-48`).
- **160 draws per target** on the mathlib slice (961 targets) at each endpoint; 64 on the other four
  slices (p2m 702, ns_euler 267, init 1,011, std 1,157); `draws_min = 33`
  (`v6-gates-draft:452-466, 706-709`).
- **pass@k = Codex unbiased estimator** `1 − C(n−c,k)/C(n,k)`, evaluated as the product
  `1 − Π_{i=n−c+1}^{n} (1 − k/i)`; refuses n ≤ k (`W/scmd/eval/passk.py:20-31, 136-151`); checked
  against exhaustive enumeration over 638 (n,c,k).
- Reported k = 1, 8, 32, 128; headline pass@32 on the mathlib slice, computed on the **complement of the
  ambient floor** (targets a 15-tactic zero-parameter battery already closes are removed)
  (`W/scmd/eval/v5e_score.py:1-25`).
- Decision rule: per-arm paired target-bootstrap 95% CI vs A0 (10,000 resamples, seed 20261004),
  Holm over the arm family, |gain| ≥ 0.02 (`v6-gates-draft:485-489`).

---

## 6. Decoding a sample to Lean and verification

- **Decode** (`v5e_draw.py:10-13`): the id sequence is cut at the first `<eos>`, `<pad>`/`<mask>`
  dropped, and decoded by the view's own decoder (`decode2.decode_proof`): template tokens and fillers →
  text; **pointers, core tokens and `⟨self⟩` become NAMES here and only here** (the model never sees a
  name). A candidate that does not decode is a failure and is never sent to Lean.
- **Verify** (`W/scmd/lean/v5e_verify.py:1-83`): scmd-bench `rowcheck` elaborates
  `theorem <name> <the row's STORED kernel type> := <proof>` in the declaration's own scope (kernel
  mode: the candidate cannot restate its target), Lean v4.34.0. Accepted = verdict `exact` or `alpha`.
  Guards: lexical refusal of `sorry`/`admit`/`native_decide`-style escape hatches; an axiom audit
  (only the database's standard axioms); **citation check** — every constant the proof text denotes
  must be in the shown set (slots, core, ambient, target), and search tactics (`exact?`, `apply?`, …)
  are refused (`verify_citations="on"`). Identical texts per target are verified once. Validity
  controls per slice: gold proofs ≥ 0.99 accepted, corrupted golds 0 accepted
  (`v6-gates-draft:500-506`).

---

## 7. Theory notes

**`B/doc/theory-superposition-demasking.md`** (2026-08-22, theory, "not evidence"):
- **Lemma 1**: the Bayes-optimal MDLM denoiser outputs the conditional marginal of the clean data,
  `p*(x at p | s) = Σ_j w_{j|s} 1(y^j_p = x)` — confidence at a position is the posterior mass of modes
  agreeing there; flat marginals are mode structure, not error.
- **Prop 2.2**: committing k_d fully discriminating positions in parallel from product marginals is
  coherent with probability `Σ_j w_j^{k_d}` (equiprobable: `m^{1−k_d}`). **Prop 2.3**: greedy parallel
  commit can have zero-mass output (pass@k = 0 ∀k).
- **Prop 3.1 (sequential exactness)**: one position per step, sampled at T = 1 from exact
  conditionals, in ANY state-dependent order, yields exactly μ(· | cond). **Thm 3.2**: for globbed
  schedules, `KL(μ‖q) = Σ_t E[TC(y_{T_t} | s_t)]` (sum of conditional total correlations).
- **Thm 3.3**: for deterministic-mode mixtures, a position's marginal entropy equals its mutual
  information with the mode; branching early at high-entropy positions preserves diversity; T < 1
  suppresses minority modes. **Prop 5.1**: under sequential T = 1 decoding the mode-posterior entropy
  is a supermartingale.
- **Anchor candidate (FLAG)**: Prop 3.1 + Thm 3.3 are the closest thing to a diversity/coverage theorem.
  They justify l1seq (quota 1 ⇒ zero within-step TC error) and say that, under a perfect model, any
  sequential order is exact at T = 1 — so a coverage gap of diffusion vs AR must come from model error
  (ε_inc, below), temperature, or which order the *learned* conditionals are accurate in, not from the
  decoding order per se. A paper theorem would need to add the model-error term and the T = 0.7 tilt.

**`B/doc/theory-logit-error-model.md`** (2026-08-24, theory + pre-registration):
- The decoder takes no noise level, so `p̂(·|R)` is a family of conditionals indexed by the revealed set
  R alone; logits decompose (not additively identified) into truth + calibration bias b + epistemic
  ε_epi + internal inconsistency ε_inc.
- **Prop 3.1**: if the conditionals come from one joint Q, the two order-implied pair joints
  `J_{i→j}` and `J_{j→i}` are equal; so `A_ij(R) = JS(J_{i→j} ‖ J_{j→i}) > 0` certifies estimation
  error, and no data multimodality can produce it (aleatoric ambiguity cancels).
- **Anchor candidate (FLAG)**: the order-asymmetry functional A is the natural bridge to an AR-vs-
  any-order coverage argument: an AR model is consistent by construction in one fixed order (A is
  undefined/zero for it), while an any-order model's sampled law depends on the order exactly through
  ε_inc. Combined with superposition Prop 3.1, a candidate statement: *the law of a sequential any-order
  sampler differs from μ only through ε_inc and temperature; order-randomised sampling mixes over
  orders, which can only increase entropy (coverage) relative to a single fixed order at equal
  per-order error.* Not proved anywhere in the repo; would need a proof and Lean certification.

---

## 8. Caveats a paper-writer must not drop

- The **1× endpoint is the primary read**, a cooldown branch, not the trunk's epoch-30 checkpoint.
- [S50]/[S50b] stanzas are **DRAFT/unsigned** (`v6-gates-draft-2026-10-19.toml:277, 520`); [S50b] adds
  bf16 + cap 256 that [S50] does not have, so 1× and 3× reads differ in sampler pins.
- A5 is held only to `temperature`; it is not grammar-constrained and is not capped.
- Throughput figures above are effective wall-clock rates from checkpoint timestamps across mixed
  cards (5080 and 4090), not controlled benchmarks; the house rule is that only node1's 4090 carries a
  throughput [m] claim.
- The deck's sketch numbers (665,003 rows, 756,900 steps, 8,410 checkpoint cadence) are **superseded**
  by the v6b view (529,986 rows, 745,380 steps, 8,282) — use the config values.
