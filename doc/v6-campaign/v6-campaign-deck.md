# Corpus v6 campaign — status · 2026-11-06

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or emits a report.
> Every figure names the artifact it was reduced from; results are QUOTED from their owners' write-ups. The
> [S50] read is unread and unsigned, and no figure from it appears here.*

---

## 0 · The campaign in one slide

**Goal.** Re-run the gen-1 pilot (47M) on the v6b corpus, then read the arms against the control A0 on verified
pass@32 at 1× (epoch 30, [S50]) and at 3× (epoch 90, [S50b]).

**Where it stands.**

| item | state |
|---|---|
| corpus v6b | built, certified, frozen (981,826 rows) |
| views | text ✅ · tree sidecar ✅ · DV view building (~45 h, ends ~Sat) |
| gen-1 arms trained to 1× | A0, A1, A4, A8 ✅ |
| arms still training | A2 (node1) and A5 (ws-rtx4090) since 5–6 Nov; A6 waits on its view |
| 1× draws | A0, A1, A4, A8 drawn, assembled, verified |
| [S50] read | not run. It waits on six arms (maintainer, 5 Nov) and on its signature |
| 3× (epoch 90) | blocked: **top and third have been unreachable since ~3–4 Nov** |

**Measured on the way.**
- A v6 fp32 draw is byte-identical across torch 2.10/2.11 and across 4090s.
- The verifier is deterministic.
- bf16 + step cap 256 draws **~3.5–5.5× faster** at no measurable pass@k cost.

---

## 1 · Corpus v6b — how it is built

**Source.** mathlib, FLT (`flt_e2e`, `P2M.Sol.*`) and NavierStokesAndEuler, all at one pin: Lean **v4.34.0**,
mathlib `5ed2965`. Lean core `Init`/`Std` is included as train-only targets (ruling D-8).
*Source: scmd-bench `docs/V6A-PLAN.md`, release `MANIFEST.json`.*

**Pipeline (scmd-bench).**
1. **Extract.** A linter plugin runs inside each library's own compile, so no file is elaborated twice.
2. **Merge, close and compact in Lean.** Merge, closure, text, binders and examples are all Lean executables.
   The result is a SQLite database (leansqlite) holding every constant, its expression DAG (**803.7 M nodes**)
   and the rendered text.
3. **Certify.** Lean checkers issue a corpus-rule certificate per release, and the Rust `lc` checker
   corroborates it. Both agree on every article they both decide; for example DB07 covers 1,724,549 theorems.
4. **Validate and release.** Every `VALIDATE.json` check is green. On the round trip, 30 of 981,826 rows are
   unjudged; they sit within the 0.1% tolerance and are kept, uncertified.

**v6a → v6b.** The content is the same (parity accepted 2026-10-23, D-B5). The builder changed from Python to
`scmd-build` in Lean. Release ids: v6a `59a84fd0825ec6e1`, v6b `2a5b22d52b99f0da`. Run 2 took 20–23 Oct;
elaboration alone was 144,493 s at 16 jobs.

| quantity | value |
|---|---|
| rows | **981,826** (742,723 excluded constants: auxiliary or generated) |
| target theorems | 1,724,549 |
| constants | 2,195,742 (500 ambient · 111,863 boundary · 2,083,379 target) |
| modules | 74,396 in the closure; 72,794 target |
| ambient theory A | 500 Lean-core constants, no theorems (D-9) |

---

## 2 · Corpus v6b — what a row is (release)

**Every constant is a reference, never a spelled name.** `every_const_node_is_a_reference` passes, with
20,218,853 proof references mapped (`VALIDATE.json`).

A release row (`rows.jsonl`) carries:
- the constant, its name and module;
- the **statement** and **proof** as DAG ids, plus rendered text;
- its **premises** (premise rule v3);
- **references**, each a (constant id, role) pair, where the role is premise, definition, instance or projection;
- its ambient constants, equations, unfolds and axioms.

Local variables are renamed to canonical dense names (`x₀`, `h₀`, …). Each render span ties a head or notation to
its constant id.

**Example: `ADEInequality.admissible_E'3`** (row 3).

```
statement: ADEInequality.Admissible (ADEInequality.E' 3)       -- Admissible = const 5, E' = const 11
proof:     Or.inr <| Or.inr <| Or.inl rfl                       -- 0 premises; refs: defs 5,11,2,8 + 14 ambient (Or…)
in the view: Admissible, E' → index tokens pointing at BASE slots holding their signatures,
             e.g. (x₀ : Multiset ℕ+) : Prop
```

**Splits ("design A", pre-registered 2026-10-24).** Splits are assigned over 683,231 candidates:

| side | rows | notes |
|---|---|---|
| trainable | **529,986** | |
| evaluated | 4,098 | mathlib 961 (by name: test1000 carried), p2m 702 (38 families), init 1,011, std 1,157, ns_euler 267 (whole modules) |
| held | 21,958 | excluded from training, evaluated nowhere |

Every leakage count is **0**: alpha twins, same-module siblings, held premises appearing as gold in train.

---

## 3 · Corpus v6b — what a training example is (view)

The model is trained on examples encoded from the release by a **view**: the tokenized TARGET, PROOF and BASE.
*Source: `config/views/v6b-ml-cst2k-encode.toml`, `audit.json`.*

| field | budget | q50 | q90 | q99 |
|---|---|---|---|---|
| TARGET | Lt = 1,024 | 65 | 322 | 880 |
| PROOF (+ `<eos>`) | Ly = 512 | 24 | 173 | 435 |
| BASE slot | Lp = 256 | 79 | 512 | 1,798 |
| slots / example | k_max = 128 | 65 | 93 | 126 |
| gold slots | — | 3 | 15 | 31 |

- **Tokenizer: cst2k_v6, V = 2,560** (2,257 base entries + 303 merges). It uses Lean's own lexer, and names are
  holes. Disclosed: 2,405 evaluated rows were in its fit text, which was not refit.
- **The 500-constant ambient core is shown to the model** (n_core 500, V_out 3,060). 21% of slots exceed Lp and are cut.

**From 981,826 rows to 556,042 examples.** The largest refusals:

| refusal | rows |
|---|---|
| private | 155,341 |
| status `not_written` | 95,279 |
| alpha duplicate | 48,225 |
| target > Lt | 38,488 |
| `Theorems.*` family | 29,512 |
| proof > Ly | 20,627 |
| uncertified skip list | 14,601 |
| tokenizer refusals | 15,376 |

---

## 4 · View: `v6b-ml-cst2k-encode` (text)

**Purpose.** The flat token view every text arm trains and draws on.

| | |
|---|---|
| view_id | `6e3dd3e5…` (splits sha `687e80a6…`) |
| size | 556,042 examples, 526,399 universe constants, 1.9 GB |
| build | 11 h 21 min (r2, finished 26 Oct 03:55Z), peak RSS 33.9 GB. r1 crashed (SIGSEGV at row ~580k) |
| used by | A0, A1, A1b, A2, A5, A8; A4 through the tree sidecar |
| path | `/data/scmd/shards/corpus_v6b_ml_view` |
| status | **built, pinned in every v6 config** |

---

## 5 · View: tree sidecar `sidecar-v6b` (A4)

**Purpose.** It gives each proof as a **syntax tree**, so the tree decoder can denoise constructors and slots
instead of tokens. It carries X-067's v5e tree representation over to v6.

| | |
|---|---|
| contents | K = 500 kinds, 587 constructors, 7,324 slots, 45.2 M nodes, 1.4 GB |
| coverage | 555,882 of 556,042 rows (104 with no syntax, 56 with no tree row); all five eval populations complete |
| build | 32 min at 4 workers (`b2a92f0`), after a first build died with a RecursionError |
| status | **built**; used by A4's training and its 1× draws (printed back to text, then verified) |

---

## 6 · View: `v6b-ml-cst2k-dv-encode` (A6, building)

**Purpose.** A **dynamic vocabulary**: each entity in a row gets per-row dynamic ids (|D| = 2,048, provisional R7),
plus explicit statement, term and local **links**. Premises are then presented by identity, not by handle.

| | |
|---|---|
| tokenizer | cst2k_v6dv, V = 2,560 |
| prerequisite | the v6b **links sidecar**, built by scmd-bench on 5 Nov (120,419 rows, sha `14a7d7e7…`). The v6a sidecar did not transfer: 119 rows had a different served proof |
| progress | links-check, census, base (`60e2cc58…`, 620,260 examples), fit and measure ✅. **build-encode running since 6 Nov 00:13Z** |
| ETA | ~45 h total, so the view lands ~Sat 7 Nov [d], then A6's config re-pin and pre-flight |
| status | **building**; A6 cannot train before it lands |

---

## 7 · Architecture: A0 — control (`pilot40m-v6-none`, X-081)

**What it is.** The v5e `none` recipe on v6b: a 47.7 M-parameter set-conditioned masked-diffusion model. It has an
encoder over the BASE slots and a decoder with cross-attention and a pointer head into the slots.

| | |
|---|---|
| recipe | WSD schedule, peak LR 3e-4, 8×8 micro-batch, bf16, compile + flex, pad_weight 0.1, eos terminator |
| schedule | 8,282 steps/epoch; 1× = epoch 30 (248,460 steps); 3× = epoch 90 (745,380 steps) |
| params | 47,744,513 |
| question | What does `none` do on v6, at 1× and 3×, with the 500-constant core shown? |
| state | 1× ✅ drawn and verified. Trunk to epoch 90 **stopped by the top outage** |

---

## 8 · Architecture: A1 — composition / bridge (`pilot40m-v6-a1`, X-080)

**Differs from A0 in data only.** It trains on mathlib + init + std (201,912 rows) with the index stream only.

- **Role: the BRIDGE.** No arm is read unless A1 matches v5e's `none e100` on the 805 carried mathlib rows
  (|Δ pass@32| ≤ 0.02).
- **A1b** (X-088) is its filler control: A0's mixture subsampled to 201,912 rows. It is reported only and has not
  been placed.
- Params 47,744,513. 1× ✅ drawn (at torch 2.11) and verified. Epoch 90 **stopped by the outage**.

---

## 9 · Architecture: A2 — content-normalised loss (`pilot40m-v6-contentnorm`, X-086)

**Differs from A0 in the loss.** `pad_norm = content`: the loss is normalised by content tokens, not padded length.
`clip_norm` is **4.929**, measured on A0's checkpoint (R8, run on node1's GPU under deterministic CUDA, 6 Nov).

- **Question.** Is the proof-length ceiling partly a pad-diluted denominator? Prediction: the 9–16 and 17+ length
  bins move, and 1–8 does not.
- **Params** 47,744,513. Pre-flight measured 956.5 ms/step.
- **Training on node1 since 6 Nov 12:35Z**: 1× ~Mon 9 Nov 07:30Z, epoch 90 ~Sat 14 Nov [d] (956.5 ms/step).

---

## 10 · Architecture: A4 — tree diffusion (`pilot40m-v6-tree`, X-082)

**Differs in the decoder.** The tree decoder (`pilot_v6_tree`) denoises syntax-tree constructors and slots on the
tree sidecar, with a frontier policy. It uses pad_weight 1.0 and no eos.

- **Question.** Does X-067's tree representation carry to v6? Read as pass@32 by gold-length bin.
- **Params** 51,934,721 (587 constructors, 7,324 slots).
- **Controls.** Its tree negative control drew 3,552 near misses: 0 accepted, 12 failed to print. Those 12 count as
  not accepted (maintainer, 5 Nov, ruling A). Its epoch-16 pointer check passes at 0.964 once read on the tree path.
- **State.** 1× ✅ drawn (8 parts) and verified. Epoch 90 **stopped by the outage**.

---

## 11 · Architecture: A5 — matched autoregressive (`ar40m-v6`, X-085)

**Differs in the generation order.** It is a causal, left-to-right model of equal parameter count
(`matched_ar`, natural scoring), with pad_weight 1.0 and no eos.

- **Question.** Does masked diffusion beat a matched autoregressive model on v6? The pass@k curve from 1 to 128
  answers it.
- **Context.** On v5e, every flat AR arm beat flat diffusion on pass@32 (X-074 +0.053), and tree-AR beat tree
  diffusion (K8). See the results slide.
- **Params** 47,744,513 (equal to A0). Pre-flight measured 914.9 ms/step on ws-rtx4090, peak PSS 12.9 GB.
- **Training on ws-rtx4090 since 5 Nov 09:41Z**: 1× ~Sun 8 Nov 01:40Z, epoch 90 ~Fri 13 Nov [d] (914.9 ms/step).

---

## 12 · Architecture: A6 — dynamic vocabulary (`pilot40m-v6-dv`, X-083)

**Differs in how premises are presented.** It uses the DV tier (`pilot_v6_dv`) on the DV view, with dynamic ids per
row and links, and cross-attention initialised at 0.1 (R21).

- **Question.** Do dynamic ids beat handles on pass@32 and on the pointer rows?
- **Params** 47,488,005.
- **State.** Waiting for its view (~Sat), then the config re-pin and pre-flight, then a free card. It will be the
  last arm to reach 1×.

---

## 13 · Architecture: A8 — dependency curriculum (`pilot40m-v6-curriculum`, X-084)

**Differs in the data order.** Training moves through three phases: init + std → + mathlib → + FLT + NS-Euler. It
advances when the union held-out loss changes by less than 0.75% relative over 3 reads, with phase caps of
4,969/24,846 and 49,692/124,230 steps.

- **Question.** Does a dependency-ordered curriculum beat the full mixture at matched compute?
- **Params** 47,744,513. Phase 2 advanced at step 53,000; ms/step rose 31% with the full mixture.
- **State.** 1× ✅ drawn (8 parts) and verified. Epoch 90 **stopped by the outage**.

---

## 14 · Experiments of the campaign — index

| id | what | state (6 Nov) |
|---|---|---|
| X-080 | A1 composition / bridge | trained to 1×, drawn, verified; epoch 90 paused (outage) |
| X-081 | A0 control | same as X-080 |
| X-082 | A4 tree | same as X-080 |
| X-083 | A6 dynamic vocabulary | blocked on the DV view |
| X-084 | A8 curriculum | same as X-080 |
| X-085 | A5 matched AR | training (ws-rtx4090) |
| X-086 | A2 content-norm loss | training (node1) |
| X-087 | eval-only reads on A0 (deps_removed, length bins, pointer knobs) | 1× draws done and verified |
| X-088 | A1b filler control | not placed |
| X-089 | A0's second seed (the only variance estimate) | after the arms |
| X-090 | Stage B probes on v5e checkpoints | done |
| X-091 | mention graph as an encoder bias | CODE PARTIAL, unsigned |
| X-092 | A6 entry-pointer escape (DV toy) | CODE READY, CPU |
| X-093 | GRPO commit policy on frozen tree diffusion | **READ**: prediction not met |
| X-094 | competitor benchmark (Hammer, open provers) | pilots done; main round pending |
| X-095 | Claude arms via `claude -p` | CODE READY |
| X-096 | full GRPO fine-tune of tree diffusion | **READ**: H2 (sharpening, narrowing) |
| perf/draw-speed | bf16 + step cap for [S50b] draws | **measured**: no pass@k cost, 3.5× faster |
| [S50] / [S50b] | the gen-1 reads at 1× / 3× | unsigned; waiting on six arms |

---

## 15 · Experiment: the [S50] / [S50b] read (the campaign's decision)

**Question.** Does each arm beat A0 on verified pass@32 on the mathlib complement?

**Design** (`doc/v6-gates-draft-2026-10-19.toml`, unsigned):
- **What is drawn.** Mathlib draws 160 per target and the other slices 64, with the l1seq sampler at T 0.7,
  512 steps. [S50b] adds bf16 and abort-after-256.
- **Decision rule.** The paired target bootstrap's 95% CI must exclude 0, **and** |gain| ≥ 0.02. Holm correction
  runs over a1, a2, a4, a5, a6 and a8 vs a0.
- **Bridge.** No arm is read unless A1 bridges to v5e within 0.02.
- **Controls.** Gold acceptance ≥ 0.99 and corrupt acceptance 0, per view and slice. At most 1% of draws unverified.

**How the 1× draws were made.**
- Draws ran on node1, ws-rtx4090 and up to 7 rented 4090s, split into parts and **assembled byte-checked**.
- Cross-card identity was measured: 1,280/1,280 records ×3, plus node1 against itself 959/959.
- Build identity: torch 2.10 = 2.11 on the whole A1 file, and the verifier gave identical verdicts.

**State.** Not scored. The read waits on A2, A5 and A6, the population `--final`, and the signature.

---

## 16 · Experiment: X-093 — GRPO commit policy on frozen tree diffusion

**Question.** Can a small learned commit policy (~8k params, 200 GRPO steps) turn tree diffusion's large-k mass into
pass@1, without changing the model's weights?

**Result (owner's read, 31 Oct).** pass@1 **+0.009** [+0.006, +0.013] against a predicted ≥ +0.05; pass@32 −0.022;
pass@160 −0.030. Coverage was traded away, and the training pool gained ~6× the test gain.

**What it adds.** A policy that only re-orders commits doesn't convert coverage into pass@1. That motivated X-096.

---

## 17 · Experiment: X-096 — full GRPO fine-tune of tree diffusion

**Question (maintainer's H1).** Does tree diffusion's steep pass@k slope convert into pass@1 under RL fine-tuning
of the denoiser's own weights?

**Design.** GRPO on X-067's weights, using the sampler's exact per-step law. Prompts are 417 held-out rows. A
coverage guard on dev pass@32 fired at step 100, so step 50 was evaluated.

**Result (owner's read, 6 Nov).** **H2, sharpening with narrowing**; H1 is not supported.
- pass@1 0.047 → 0.068, **+0.021** [+0.015, +0.028];
- pass@32 −0.017; pass@160 −0.026;
- conversion ratio 0.096 (X-093: 0.04);
- the gain sits in 1–7-token proofs (+0.164); 8+-token proofs don't move;
- the training pool gained 8× the test gain.

**Next (maintainer's choice).** KL-to-base, expert iteration (arm B, designed), or frontier-random rollouts.

---

## 18 · Experiments: X-094 / X-095 — competitor benchmark

**Question.** Where does SCMD stand against existing provers on the v5e and v6b test sets? The arms are a tactic
floor, LeanHammer, open-weight provers (DeepSeek-Prover, Kimina, Goedel, …) and Claude models.

**Status.**
- Hammer groups 1–2 are done.
- The GPU pilots (r2) are done for all five open-weight arms.
- The Claude pilots ran on the default account (`claude -p`).
- The main round and Hammer groups 3–4 are waiting for a free node1. Designed and owned by the V6b specialist.

---

## 19 · Experiment: perf/draw-speed — bf16 and step cap for [S50b]

**Question.** Can [S50b]'s draws use bf16 and stop rows still unfinished at step 256 without changing what is read?

**Findings (bridge session, measured on node1 / ws-rtx4090).**

| check | result |
|---|---|
| exact sampler fixes vs old code | byte-identical, 1,280/1,280 (×2) |
| step-256 cap | exact censoring: kept rows identical; 26% of rows aborted; 1 of 317 solved targets lost |
| bf16 − fp32, A1 1× (961 × 160) | pass@1 −0.0002, pass@32 −0.0005 [−0.003, +0.002], pass@128 −0.001 |
| bf16 + cap − fp32, v5e `none` (bridge reference) | pass@32 −0.0007 [−0.004, +0.003]; 338 vs 336 solved |
| speed | bf16 3.5× (measured); bf16 + cap ~5.5× [d] |

The bridge reference has been re-drawn under bf16 + cap (maintainer, 4 Nov), and verifier drift is 0 flips.

---

## 20 · Experiments: X-087 / X-088 / X-089 / X-090–X-092

- **X-087: eval-only reads on A0.** deps_removed (are BASE premises used?), gold-length bins, the foundation
  stratum, and three pointer knobs (ptr_first, ptr_slots_min, ptr_temperature). All are drawn and verified.
  ptr_first's verify took 21 h: pointer-first sampling makes ~12× more degenerate repeated-dot proofs, and 6 hung
  Lean.
- **X-088: A1b filler control.** Not placed.
- **X-089: A0's second seed.** Runs after the arms; it is the generation's only seed-to-seed variance estimate.
- **X-090: Stage B.** Training-free probes on v5e checkpoints. Done.
- **X-091: mention graph as an encoder bias.** +132k params, with a graph-blind twin. CODE PARTIAL, unsigned.
- **X-092: A6's entry-pointer escape** on the DV toy. CODE READY, CPU.

---

## 21 · Timetable — every GPU, 27 Oct → 16 Nov

<!--GANTT-->

**Reading it.**
- **Faded bars** are history.
- **Solid bars** are running now.
- **Grey** means nothing is placed, with the reason on hover.
- **Gold** marks host outages: third's reboot (31 Oct), then **top + third unreachable since ~3–4 Nov**. All four
  gen-1 trainings have been stopped since then.
- **Rented 4090s** (Vast, up to 7 at once) carried most of the 1× read draws, 1–4 Nov.
- **No rentals since 5 Nov** (maintainer: "use what we have").

---

## 22 · pass@k results

**v6 ([S50] / [S50b]): not read.** No v6 arm-versus-control figure exists yet. The tables below are the campaign's
side results, on the v5e 881-target test complement, quoted from each owner's read.

**Representation × order (v5e, epoch 100, 2-seed mean; the 2×2 table is WP-M's K7/K8 read; the k-curve values are the
orchestrator's post-hoc reduction of the verified verdicts).**

| arm | pass@1 | pass@32 | pass@128 | pass@159 |
|---|---|---|---|---|
| flat diffusion (X-066) | 0.142 | 0.231 | 0.262 | 0.267 |
| tree diffusion (X-067) | 0.048 | 0.199 | 0.258 | 0.268 |
| tree AR (X-068) | 0.222 | 0.300 | 0.325 | 0.329 |
| flat AR (X-074) | 0.203 | **0.284** (+0.053 vs X-066) | 0.314 | 0.318 |
| flat block-AR (X-071) | 0.122 | 0.189 (−0.041) | 0.219 | 0.223 |
| flat tactic-span (X-072) | 0.121 | ≈0.201 (−0.030) | 0.237 | — |

**RL on tree diffusion (vs X-067 tree, seed 1, 881 × 160).**

| | pass@1 | pass@32 | pass@160 |
|---|---|---|---|
| X-093 commit policy | +0.009 | −0.022 | −0.030 |
| X-096 full fine-tune (step 50) | 0.068 (**+0.021**) | 0.180 (−0.017) | 0.242 (−0.026) |

**Draw-precision controls (Δ vs fp32).** A1 1×: pass@32 −0.0005. v5e `none` + cap: pass@32 −0.0007. Both are
indistinguishable from 0.
