# X-094 / X-095: a benchmark of competing provers on SCMD's own test sets (design, 2026-10-29)

**Analysis, not evidence.** This document gives no results. It is the design the maintainer reviews before
anything runs. Status: DESIGN, UNSIGNED. The pre-registration is
`tests/fixtures/x094_prereg.json` (held by `tests/unit/test_x094_prereg.py`).

Requested by the maintainer through the orchestrator on 2026-10-29, in his words: *"lean Hammer, opus, haiku,
sonnet, open weight provers"*. The test sets are v5e (test1000 and its 881-target floor complement) and v6b
(gen-1's evaluated pools).

There are two register rows:
- **X-094**: the floor, LeanHammer and the open-weight provers. It runs on our own hardware.
- **X-095**: the Claude API arms. This is a separable block with its own cost line, and it needs the
  maintainer's approval to send test-set text to an external API.

It extends X-022 (*"Off-the-shelf reference arms"*, dead since 2026-09-15). §9 lists what is reused from it and
what is not repeated.

Provenance marks:
- **[m]** is a measurement, with its source.
- **[d]** is derived, with its formula.
- **UNVERIFIED** means the claim could not be checked here.

The research behind this document is four read-only passes made on 2026-10-29: X-022's remains, LeanHammer, the
open-weight landscape, and our populations and verifier. Their facts are cited inline.

---

## 0. The caveats, first

1. **Every external model has seen mathlib; SCMD has not seen these targets.**
   - SCMD's targets are held out of its own training by construction.
   - DeepSeek-Prover's fine-tuning data includes Mathlib4 (`xin2024deepseekprover` lineage, V1.5 paper).
     Goedel-Prover V1 added Mathlib4 from iteration 6. LeanHammer's premise selector is trained on Mathlib
     proofs with only 500 + 500 theorems held out (`zhu2025premise`). Claude models' training data includes
     public GitHub, mathlib with it (UNVERIFIED for the exact cutoffs).
   - So on the mathlib slice every competitor number is an **upper bound** on unseen-theorem ability, and the
     comparison is asymmetric in leakage. §6 builds a dated stratum to measure this. It does not remove it.
2. **Every open-weight prover was trained against an old toolchain; our verifier runs Lean v4.33.1 / v4.34.0.**
   The provers' toolchains run from Lean 4.9 to 4.20 (§5.3). Renamed or deprecated lemma names will fail
   verification for reasons that are not reasoning. SorryDB, real-project tasks at Lean 4.22–4.27 (arXiv
   2603.02668, read from the web, no local note), measured:
   - Goedel-V2-32B at 11.3% pass@32;
   - Kimina-8B at 7.7%;
   - a plain tactic battery at 8.4%;
   and named the toolchain mismatch as a possible cause. So the open-weight numbers are **lower bounds** on what
   those models can do at their own toolchains. §4.5 tags the drift class so it is reported, not hidden.
3. **The two rules differ.**
   - **v5e:** the [S43f] reference numbers were verified with the citation check **off**. [S43f] declares no
     `verify_citations`, and its verdict metas carry no `citations` key.
   - **v6b:** the draft [S50] turns it **on** (`doc/v6-gates-draft-2026-10-19.toml` :417, :657).
   - A competitor that writes `exact foo_bar` for a mathlib lemma outside the target's BASE is refused under
     [S50]'s rule and accepted under [S43f]'s. §3 makes the rule part of each comparison's name, and re-verifies
     SCMD's own draws under whichever rule it was not run under. Rules are never mixed in one row.
4. **Binder names are canonical.**
   - The verifier elaborates `theorem <written> <stored kernel type>` with canonical binder names (`x₀`, `h₀`, …;
     `RowCheck.lean:13-24,140-150`).
   - A proof that names mathlib's original hypotheses (`ha`, `hf`) fails, on both pins.
   - Every competitor is therefore shown exactly the statement the verifier checks. A model that recalls a
     mathlib proof verbatim is penalised where that proof names hypotheses. This is a property of the task, and
     SCMD trained on it.
5. **This is descriptive.**
   - No gate is attached and no stage moves on its result.
   - A decision use, for example a techreport claim, must be added to the pre-registration before any arm runs
     (§10, D5).
6. **One configuration per model.** There is no prompt search and no sampling screen. Each number is "as
   configured here", not that model's best.

---

## 1. The question

**Primary question.** On SCMD's own test sets, scored by SCMD's own verifier and pinned toolchain, what fraction
of targets do these methods prove at matched k?
- the zero-parameter tactic floor;
- LeanHammer;
- current open-weight Lean provers;
- Claude Haiku / Sonnet / Opus;

And how does that compare with SCMD's reference checkpoints on the same targets under the same accept rule?

**Two sub-questions, one per input condition (§3):**
- **OPEN** (statement only, whole library allowed): how does SCMD with its BASE compare with general provers
  that must search the library? This is how [S43f] already scores v5e.
- **BASE** (statement plus the exact premise list SCMD was shown, citation check on): with the same information,
  does a 47M model trained on *selection and arrangement over a presented set* (C1) compete with provers that
  are 40–170× larger, or with frontier API models? This is C1 stated as a benchmark.

**Mechanism behind the expected sign.**
- Under OPEN, the competitors' scale and mathlib exposure should dominate on mathlib. SCMD's BASE is its one
  structural advantage.
- Under BASE, the presented set removes most of the search. C1's claim is that this is the regime where a small
  specialised model is competitive.
- Neither sign is assumed. Both readings are useful:
  - a large BASE-condition gap against SCMD dates C1's claim;
  - a small one is the strongest evidence for it the project could produce cheaply.

**Horizon.** These readings hold only for the SCMD checkpoints named in §2.3. A later checkpoint is a new
reading against the same competitor verdicts, and competitor verdicts do not expire with SCMD training. They
are scoped to the pins in §2.1 and to the competitor revisions recorded in each manifest.

---

## 2. Populations, pins and SCMD references

### 2.1 Populations [m]

| population | n | fixture / key | names_sha256 | pin (verify) |
|---|---|---|---|---|
| v5e test1000 | 1,000 | `tests/fixtures/eval_populations_v5e.json` → `test1000` | `6d09b412…` | Lean v4.33.1, mathlib `db584cd6` (= mathlib's v4.33.0 tag), workspace `/data/scmd/lean/library-v4.33.1/flt`, oracle `~/scmd-bench-probe@9491050`, spec `corpora/v5e-mathlibonly.toml` |
| └ floor complement | 881 | test1000 minus `floor.json["reachable"]` (119), `scmd/eval/v5e_score.py:1581-1582` | — | same |
| v6b mathlib | 961 | `tests/fixtures/eval_populations_v6.json` → `mathlib` (`final = false`) | `46a10093…` | Lean v4.34.0, mathlib `5ed2965` (= v4.34.0 tag), flt_e2e `8ab54f3`, NS `6dfaa42`, workspace `/data/scmd/lean/library-v4.34.0/v6`, oracle `~/scmd-bench-lead/v6-wpd` |
| v6b p2m | 702 | → `p2m` | `a39b5ed6…` | same; **P2M workers need 64 GB** (`v5e_verify.py:413-424`) |
| v6b ns_euler | 267 | → `ns_euler` | `32f465c9…` | same |
| v6b init | 1,011 | → `init` | `8d19a8e3…` | same |
| v6b std | 1,157 | → `std` | `be441ee9…` | same |

**Overlap [m].**
- v6b mathlib carries 793 of v5e's targets statement-identical; 691 of these are in v5e's floor complement.
- **Headline set H** = v5e test1000 ∪ v6b mathlib:
  - 1,168 unique statements under OPEN (the identical 793 share one prompt and are verified at both pins);
  - 1,961 prompts under BASE (the same statement gets a different BASE in each view).
- All five v6b slices plus v5e come to 4,305 unique statements.
- v6b's per-slice floors do not exist yet: `/data/scmd/data/s50_v1` is absent, and the S50 draw launcher emits
  them (`tools/v6_draw_queue.py:128`).

### 2.2 Headline

**Headline numbers:**
- v5e: the floor complement (881).
- v6b: the mathlib slice (961), [S50]'s decision key.

**Also reported:**
- all 1,000 v5e targets;
- the four other v6b slices, each separately and never pooled ([S50] rule).

### 2.3 SCMD references (named now, so none is chosen after the fact)

**v5e.** `/data/scmd/data/s43f_v1/score/per_target.jsonl` holds per-target `[n, c]` columns
`{none, lean_core, top100}.seed{1,2}.e100`.
- Draws: 160 per target, ConfidenceSampler, 32 steps, T 0.7.
- Rule: the open-library one.
- **The SCMD headline row is `none` (the [S43f] control), each seed and their mean.** The other four columns are
  reported beside it.
- The improved sampler is a second SCMD row: `/data/scmd/scratch/v6/bridge-ref/none-l1seq-s1-e100.per_target.jsonl`
  (l1seq, 512 steps, T 0.7, 160 draws).

**v6b.** Gen-1's **A0 seed 1** (`pilot40m-v6-none-s1`) at its 1× read (epoch 30, branch `-cd1x`) and its 3× read
(epoch 90), drawn by `tools/v6_draw_queue.py` under [S50]:
- 160 draws on mathlib, 64 on the other slices at 3×;
- l1seq;
- citations on.

A1 and the later arms are reported beside it. Both A0 reads are pending: training is on top since 2026-10-28,
with the 1× checkpoint ≈ 1 Nov and 3× ≈ 7 Nov [d]. The v6b comparison waits for them. The competitor runs do not.

**Re-verification so rules never mix (CPU only, cheap):**
- v5e SCMD draws are re-verified with citations **on** (`--reassemble-base`, `v5e_cli.py:1005-1110`) for the
  BASE-rule rows.
- v6b SCMD draws are re-verified with citations **off** for the OPEN-rule rows.

---

## 3. The input conditions (each comparison is named by its condition)

| condition | competitor sees | accept rule | SCMD row it is read against |
|---|---|---|---|
| **OPEN** | the target's Lean context (module imports, namespace and `open`s at the declaration) and the statement, exactly as the verifier renders it | closed ∧ text guard ∧ axioms ⊆ {propext, Classical.choice, Quot.sound}; **citations off** | v5e: [S43f] as committed. v6b: A0's draws re-verified with citations off |
| **BASE** | the same, plus the BASE SCMD was shown, as one `name : statement` line per premise in **real names**, with the instruction to use only these and tactics | the same, plus **citations on**: named constants ⊆ target ∪ BASE slots ∪ arm core ∪ release `ambient.jsonl`; search tactics refused (`v5e_verify.py:173-191, 287-398`) | v5e: [S43f] re-verified with citations on. v6b: A0 under [S50] as drawn |

**What each comparison means.**
- **OPEN asks**: SCMD-with-premises against prover-with-library. It is the competitors' natural task and the
  literature's setting. SCMD's advantage is the sufficient BASE. Its disadvantage is ~10²–10³ fewer parameters.
- **BASE asks**: SCMD against prover, both with the same premises. The only remaining difference between them is
  that SCMD sees **randomised slot names**, which its pointers decode back to real names, while the competitor
  sees **real names**. This is the cleanest available test of C1. The real-name advantage is in the competitor's
  favour.

**BASE identity.** The presented BASE is exactly what SCMD was shown:
- v5e: `assemble2.plan(row, seed=20261004, epoch=0).slots` (`scmd/eval/v5e_draw.py:48-49`);
- v6b: A0's draw-time BASE.

X-022's `dump_identity` guard is reused (§7 U-6).

**Optional diagnostic, ANON (§10 D4).** BASE with SCMD's randomised slot names, back-translated atom by atom
(X-022 `common.py:129-169`). It runs on the two cheapest arms only. It measures how much the real names are
worth to a competitor (R1). It is not in the main matrix.

**Rendering, and what the extraction keeps.**
- Statement: the release's `text/renders.jsonl` `stmt` form, the exact binders and type the verifier checks.
- Context: the module's own imports and the `namespace` / `open` lines in force at the declaration. These come
  from `text/src/<module>.lean` cut at the declaration's start, which is required because the file holds the
  gold proof and later declarations (`text/modules/<module>.jsonl` gives the byte regions).
- Init/Std targets get their core imports, never `import Mathlib`.
- Extraction (all model arms; X-022 rule `common.py:200-211`): take the last fenced `lean`/`lean4` block, find the
  declaration with the target's name, and take the text from its top-level `:=` to the end of that declaration.
  Everything else is dropped. A model that changed the statement still has its proof checked against the true
  statement, and fails if it does not fit.

---

## 4. Scoring

1. **Verifier.**
   - Unchanged `v5e-verify` at the population's pin, with `--packing heavy --bisect shared --bisect-arity 16`
     (the launcher's defaults since WP-S3/S4).
   - Hanging candidates dominate verify cost: in K7, 63,022 of 77,255 s went to bisect. LLM proofs that loop in
     `simp`/`decide` are the expected source.
2. **Jobs.**
   - External proofs are written as ordinary draw jobs: `draws.jsonl` with `target, c, draw, text, proof_sha,
     decode_error` (`v5e_draw.py:341-345`), plus a manifest carrying `core` and per-record `slot_consts` under
     BASE.
   - Verification needs **no code change**. Scoring does not fit `v5e-score`'s stanza machinery: arms come from
     `gate["arms"]`, and there are `draw_hosts` checks and `run_tier` labels. So a small scorer reuses the pure
     functions `read_verdicts` + `v5e_score.join` + `passk.pass_at_k` and emits the same `[n, c]` per-target
     columns as [S43f] (WP-X2).
3. **Estimator.** The Codex unbiased pass@k (`scmd/eval/passk.py`, S14), with n ≥ k + 1 ([S43f]/[S50]
   `draws_min` 33 for k = 32).
4. **Intervals.**
   - Target bootstrap 95% CI.
   - Module-cluster bootstrap for the module-drawn slices init / std / ns_euler (`scmd/eval/contract.py`, WP-S1).
   - Paired differences against SCMD use the same resamples.
5. **Toolchain-drift class (report-only).** A failure whose message is `unknown identifier` / `unknown constant`
   for a name absent at the pin. X-022 measured SCMD's own share of this class at 26.3% on corpus_v2.
6. **Budget rule.**
   - **B1 matched k.** Every paired comparison is at a k both sides support.
     - The cross-arm headline table is at **k = 8**, which every model arm supports.
     - The cheap tier is also read at **k = 32**.
     - SCMD supports every k ≤ 159 (n = 160).
   - **B2 draws.**
     - n = 40 for the cheap tier (k ≤ 32).
     - n = 10 for the expensive tier (k ≤ 8).
     - Deterministic arms (floor, hammer) are n = 1. Their single score is their pass@any, read as "budget =
       wall time", never as pass@k.
   - **B3 cost recorded, not matched.**
     - Every arm records GPU-hours with card class, CPU-hours (verify and hammer), and dollars (API).
     - Each population gets a pass@k-vs-cost curve.
     - The compute ratio between a 47M diffusion model and a 4–8B chain-of-thought prover is 10³–10⁴. A
       matched-compute read would give SCMD thousands of draws per target, so none is claimed.
   - **B4 generation caps.**
     - The pilot runs each model at the author-recommended `max_tokens`. If more than 10% of pilot samples are
       truncated, the cap rises to the model's context limit before the main run, and the arm is re-priced.
     - X-022's Kimina ran at 4,096 and 70% of samples hit the cap [m].
     - The truncation rate is reported for every arm.
   - **B5 sampling.**
     - Authors' published settings where they exist: Kimina T 0.6 / top-p 0.95. Otherwise T 1.0 / top-p 0.95,
       recorded (UNVERIFIED as the authors' own).
     - Claude 5.5 models reject sampling parameters, so `output_config.effort = "medium"` is set explicitly on
       all three.

---

## 5. The arms

### 5.1 Floor (zero parameters): exists

- The 15-tactic battery is `BATTERY` (`scmd/eval/v5e_cli.py:1299-1305`), with the refresh battery
  `BATTERY_REFRESH` (`:1317`: grind, cat_disch, fun_prop, lia) reported beside it.
- v5e: `/data/scmd/data/s43f_v1/floor/floor.json` [m] (floor 0.119).
- v6b: per-slice floors come from the S50 campaign launcher.
- The floor defines the complement and is the zero-cost line every arm is read against. On corpus_v2, a
  one-word tactic closed 0.2650 of the pilot's 200 held-out targets (GAP-M7-007, 2026-08-07).

### 5.2 LeanHammer (X-094, CPU)

**Pins exist.** LeanHammer tags `v4.34.0` (2026-10-13, `93734d6`) and `v4.33.0` (2026-08-16, `4ea7423`)
(github.com/JOSHCLUNE/LeanHammer/tags).
- The shared dependencies are at exactly our workspaces' revisions: aesop, batteries and Qq `355695d` / `f2effa3` /
  `6a489d9` at v4.34.0, and `3448c0b` / `4488d40` / `92c15be` at v4.33.0.
- **v5e runs Lean v4.33.1 and the tag is v4.33.0**, so building Hammer v4.33.0 under v4.33.1 is UNVERIFIED.
- Hammer does not require mathlib.
- Its backends are Aesop, Duper (via lean-auto and a bundled Zipperposition binary), grind and lean-smt/cvc5, run
  in parallel. cvc5 uses prebuilt FFI artifacts; a source build needs clang and libc++ 19.

**The blocker is our verifier, not Hammer.**
- `rowcheck` elaborates each candidate in the environment of the target module's own header imports (`RowCheck.lean:90-91`;
  the search path is `LEAN_PATH`).
- `by hammer` therefore does not parse today. It needs an **oracle change in scmd-bench** (WP-X4):
  - an `--extra-imports Hammer` option that rewrites the module's `setup.json` imports and `importArts` (all
    8,529 mathlib files are `module` files, and Hammer is one too, so this is legal);
  - a per-request time limit (K10, which today exists only on `exp/tree-print`);
  - capture of the "Try this" replacement script.
- Changing every row's environment is an oracle change, so U-3 (§7) controls it.

**Modes.**

| mode | candidate text | rule | what it asks |
|---|---|---|---|
| **H-OPEN** | `by hammer`, with its own premise selection over the library | citations **off** | the off-the-shelf hammer |
| **H-BASE** | `by hammer [b₁, …, b_K] {aesopPremises := 0, duperPremisesShort := 0, duperPremisesLong := 0, grindPremises := 0, smtPremises := 0}` | citations **on** | the analogue of the paper's 43.0% ground-truth-premise setting, *with our distractors present* |

- A premise count of 0 skips the selector (`if maxSuggestions == 0 then pure #[]`, `Hammer/Tactic.lean` at v4.34.0).
- The README's `duperPremises` key may not parse; the documented keys are `duperPremisesShort` / `Long`
  (UNVERIFIED which works).
- **H-OPEN must not be scored with citations on.** A bare `by hammer` names no constant, so it would pass the
  source-level check trivially while using the whole library: GAP-M7-007's mechanism.
- The captured "Try this" script is verified as a second, deterministic candidate. For H-BASE it shows whether
  the reconstructed proof stays inside BASE.

**Premise selector (H-OPEN).**
- The cloud default (`leanpremise.net`) is **excluded**. It would send our goals and the FLT/NS premise signatures
  to a third party, and its README asks evaluations at scale to self-host.
- Option (i): self-host `hanwenzhu/lean-premise-server` with Docker on node1 (Docker 29.1.3 is present) and the
  `l3lab/lean-premises` index at the matching `v4.33.0` / `v4.34.0` branch, on CPU (`MAX_BATCH_TOKENS=16384`) or GPU.
- Option (ii): the local Sine Qua Non selector.
- §10 D3.

**Budgets.**
- Primary: **as shipped** (`wallclockTimeout` 5, `solverShortTimeout` 1, `solverLongTimeout` 5; units presumably seconds).
- Secondary, on the headline set only: **the paper's**, 300 s wall per theorem and 10 s per Zipperposition call.
- Recorded findings from the laptop rig: run in the target's prefix environment (a full-library hammer self-cites),
  and run with cvc5 disabled (`/data/scmd/handoff/corpus-1-scratch/laptop-memory-snapshot/leanhammer-test-rig-and-findings.md`).
- If the axiom audit refuses SMT-reconstructed proofs (`Lean.ofReduceBool` or `sorryAx` are possible per the
  lean-smt paper; UNVERIFIED), the arm runs with `disableSmt := true` and says so.

**Cost [d].**
- Module elaboration: 3.5–5.3 CPU-s per target [m] (v5e floor 3,510.8 CPU-s / 1,000; v6 gold150 794.7 / 150).
- One hammer call at the defaults: a failure is about 5 s wall with up to ~4 backends busy, so ≤ ~20–25 CPU-s.
- Defaults: ≈ 10–30 CPU-s per target per mode. The headline set is 1,961 target-pins per mode, so both modes come
  to ≈ 11–33 CPU-h, ≈ 1.5–4 h wall at 8 workers.
- Paper budget: ≈ 1,961 × 0.65 unsolved × 300 s ≈ 106 CPU-h per mode, up to ×4 with parallel backends.
- Other slices: init / std / ns_euler at the defaults only. P2M is optional (64 GB workers on a quiet node1; D6).
- Host: node1's CPU, or GCP `lean8` VMs. A Lean verdict is host-independent, and the account has ~550 h of CPU
  credit and no GPU quota (CLAUDE.md, *Rented compute*). P2M stays on node1.

### 5.3 Open-weight provers (X-094, GPU)

**Shortlist** (open-weight landscape pass, 2026-10-29; every fact from the HF model card or the paper):

| arm | HF id (license) | params / base | mode | trained toolchain | published (k) | prompt |
|---|---|---|---|---|---|---|
| **DSP-nc** | `deepseek-ai/DeepSeek-Prover-V2-7B` (DeepSeek model licence) | 6.9B | whole proof, non-CoT | Lean 4.9.0-rc2 (paper, local `references/pdf/2504.21801.pdf`) | miniF2F 68.0% pass@32; mean output 442.6 tokens | "Complete the following Lean 4 code:" + file |
| **DSP-cot** | same weights | same | whole proof, CoT | same | miniF2F 75.6% pass@32; mean output 4,488.5 tokens | same + "detailed proof plan" |
| **Kim-1.7** | `AI-MO/Kimina-Prover-RL-1.7B` (Apache-2.0) | Qwen3-1.7B | whole proof, CoT | UNVERIFIED (preview lineage Lean 4.9; X-022 recorded 4.15 for Kimina) | miniF2F 76.63% pass@32 | system + `# Problem` (NL; left empty and recorded) + `# Formal statement`; T 0.6, top-p 0.95, `max_tokens` 8,096 (card) |
| **Pyth-4** | `Pythagoras-LM/Pythagoras-Prover-4B` (Apache-2.0, June 2026) | Qwen3-4B | whole proof, CoT | Lean 4.9.0-rc1 | miniF2F 86.07% pass@32 | DeepSeek-style |
| **Goe-8** | `Goedel-LM/Goedel-Prover-V2-8B` (Apache-2.0) | Qwen3-8B | whole proof, CoT (self-correction off) | Lean 4.9, mathlib `2f65ba7` | miniF2F 84.6% pass@32 | DeepSeek-style; examples use `max_new_tokens` 32,768 |

- Local notes exist for `ren2025deepseekproverv2` and `leang2026pythagoras` (Pythagoras ran a matched
  AR-vs-diffusion comparison).
- Goedel, Kimina and SorryDB have no note. Per *Citation hygiene* in CLAUDE.md, they get one before any number from
  them reaches `whitepaper.md`.

**Excluded, with the reason:**
- Any 32B, 72B, 119B or 671B model: none fits one 24 GB card for long chain-of-thought.
- Tactic-step provers (BFS-Prover-V2, InternLM2.5-StepProver, StepFun-Prover): they need interactive Lean during
  generation, which is incompatible with batch whole-proof verification and not matched to SCMD's whole-proof
  generation. BFS's headline also uses a closed Gemini planner.
- OProver-8B: Lean-in-the-loop with a retrieval store. It is the only premise-conditioned comparator in the field,
  and a natural later arm for BASE.
- Leanstral 1.5: a 119B agent. Its free API is an external API, the same category as X-095.
- Leanabell-V2: weights UNVERIFIED.

**Card class and precision [d].**
- KV per token (FP8 cache): Qwen3-8B/4B 73.7 KB; Qwen3-1.7B 57.3 KB; DSP-V2-7B 245.8 KB (plain multi-head
  attention, 3.3× Qwen3-8B).
- The throughput formula is B × BW / (W + M_kv/2), with the RTX 4090 at 1,008 GB/s with 21 GB usable and the
  RTX 5080 at 960 GB/s with 13.5 GB usable.
- These are the landscape pass's derivations, not measurements. The pilot replaces them.

| arm | RTX 4090 24 GB | RTX 5080 16 GB | 4090 card-days per 32k samples [d] |
|---|---|---|---|
| DSP-nc | bf16 | 4-bit only | 0.07 |
| DSP-cot | FP8 (bf16 leaves ~121 tok/s) | 4-bit only | 2.2 |
| Kim-1.7 | bf16 | bf16 | ≤ 1.0 |
| Pyth-4 | bf16 or FP8 | FP8 | 5.3 (if mean output is 16K) |
| Goe-8 | FP8 | 4-bit only | 9.0 (if mean output is 16K) |

**Placement rules:**
- 7–8B arms run on a **4090 only**. A 4-bit model on a 5080 is a different model, and would be a separate,
  disclosed arm.
- Precision is pre-registered per arm: vLLM `--quantization fp8` at load time where marked.
- The only measured rate on the fleet: X-022 Kimina-RL-0.6B on ws-rtx4090, 82.6 s per target at n = 64,
  ~2,576 tokens/s, mean 3,324.5 tokens per sample (4,096 cap) [m].
- **The mean generation lengths of Goedel, Pythagoras and Kimina are unpublished.** Cost is linear in them. The
  pilot measures them.

**Environment.**
- vLLM 0.11.0 + torch 2.8.0+cu128 exists in conda env `scmd-hf` on node1 and on ws-rtx4090.
- **Neither 5080 host has vLLM.** Blackwell (sm_120) needs a CUDA 12.8 build; the install effort is UNVERIFIED (D7).
- Weights on disk: only Kimina-RL-0.6B (`/data/scmd/offshelf_v1/hub/`). Goedel-8B has config and tokenizer only.
  Everything else is a download of 4–16 GB per arm.

**Toolchain drift is not repaired** (fairness: one verifier for all). It is tagged (§4.5) and reported per arm.

### 5.4 Claude API arms (X-095, separable, NOT APPROVED)

**Approval.** The maintainer has **not** approved sending test-set text to an external API. Nothing here runs
until he approves:
- (a) the data egress, separately for the public slices (mathlib, Init/Std) and for p2m / ns_euler. Those are ports
  first committed in September 2026, and whether their upstream is public is UNVERIFIED;
- (b) a spend cap.

The cloud premise selector of §5.2 falls under the same rule.

**Models** (claude-api reference, cached 2026-10-06):

| arm | model id | $/MTok in / out | Batch API |
|---|---|---|---|
| **Hk** | `claude-haiku-5-5` | 0.10 / 0.50 (prompt ≤ 100K) | −50% |
| **Sn** | `claude-sonnet-5-5` | 2.00 / 10.00 | −50% |
| **Op** | `claude-opus-5-5` | 4.00 / 20.00 | −50% |

**Settings:**
- Adaptive thinking is always on: `budget_tokens` and `disabled` are 400s on Opus 5.5; thinking tokens are billed
  as output.
- `output_config.effort = "medium"` is set explicitly. It is the Opus and Haiku default; Sonnet's default is
  `high`, so the setting matters there.
- Sampling parameters are rejected, so diversity is the model's default stochasticity.
- One request returns one sample: there is no `n`. So n samples are n requests.
- **No `fallbacks`**: a sample served by another model would contaminate the arm. They are also rejected on
  Batches.
- `stop_reason = refusal` is a failed sample, counted and reported.
- `max_tokens` 32,000 (B4 applies).
- Message Batches: ≤ 100,000 requests per batch, most finished within 1 h, 24 h maximum.
- Prompt caching is not counted on: batch cache hits are best-effort.

**Prompt:**
- System: the task (Lean 4 at the stated toolchain, mathlib), the condition's rule ("use any lemma" or "use only
  the listed premises, plus tactics"), and the output contract: one fenced `lean` block holding the theorem with
  its complete proof, no `sorry`.
- User: the context, the statement and, under BASE, the premise list. All of this is identical to the open-weight
  arms' content.

**Volumes and cost [d].** The formulas, with assumed means:
- Characters to tokens at 3.0 characters per token for Lean text. UNVERIFIED; Haiku 5.5's tokenizer counts ~1.3×
  more.
- **OPEN input ≈ 850 tokens**: ~600 system + context and statement. The statement is a 226 / 507 median / p90
  characters [m].
- **BASE input ≈ 3,050 tokens**: plus the BASE block at a mean of ≈ 6,500 characters, against a 5,195 median /
  11,746 p90 on v5e and a 5,939 median on v6b mathlib [m].
- **Output G is the unknown** that dominates. Assume 3,000 tokens (thinking plus proof) and read the 1k / 10k
  columns for the range.

| arm | scope · n | samples | $ at G = 1k | **$ at G = 3k** | $ at G = 10k |
|---|---|---|---|---|---|
| Hk | all populations, OPEN + BASE · 40 | 376,120 | 133 | **320** | 979 |
| Sn | headline set H, OPEN + BASE · 10 | 31,290 | 225 | **539** | 1,634 |
| Op | headline set H, OPEN + BASE · 10 | 31,290 | 452 | **1,078** | 3,268 |
| **total** | | 438,700 | **~810** | **~1,940** | **~5,880** |

- Hk's sample count: OPEN (1,168 + 3,137) × 40 = 172,200, plus BASE (1,961 + 3,137) × 40 = 203,920.
- Sn and Op: OPEN 1,168 × 10 = 11,680, plus BASE 1,961 × 10 = 19,610.
- **Pilot**: 50 prompts × 4 draws × 2 conditions × 3 models = 1,200 requests, ≈ $40 at G = 3k, at most ≈ $130 at
  G = 10k (standard prices, no batch). It measures G and refusals before any main batch is priced.

**Leakage.**
- Mathlib, Lean core and their GitHub history are in public training data. Each model's training-data cutoff is
  pre-registered from its model card at approval time (UNVERIFIED here).
- The dated stratum (§6) is the read.
- A verbatim-gold rate (accepted proofs whose normalised text equals the gold proof) is reported as a memorisation
  indicator.

**Infrastructure.**
- No `anthropic` SDK in any conda env; `ANTHROPIC_API_KEY` is not set on node1 [m].
- A new env and a key are part of WP-X5.

---

## 6. Contamination: the dated stratum

- **Mathlib.** Full history is at `/data/scmd/import-eval/mathlib4`: 34,946 commits from 2021-05-09 to `83bde34`
  on 2026-09-22, and both pins are ancestors [m]. Its working tree has staged deletions, so use `git log` only.
- **The stratum.** Each mathlib target is dated by the first commit that adds its declaration name in its file
  (file-scoped pickaxe, `--follow` for one level of moves) (WP-X6, CPU, ≈ 1–3 h [d]). Each arm then reads
  **before** vs **after** its model's published training cutoff.
- **Error mode.** A theorem renamed or moved across files reads as newer than it is. The stratum is a lower bound
  on contamination, not a clean split.
- **p2m / ns_euler.** Their repositories start 2026-09-03 (flt_e2e, 358 commits) and 2026-09-08
  (NavierStokesAndEuler, 13 commits) [m]. Those are **port** dates. FLT's upstream project is public and older, so
  no post-cutoff claim is made for p2m without upstream dating. ns_euler's provenance is the maintainer's to state.
- **Init/Std.** No lean4 history is checked out. They are treated as fully contaminated.

---

## 7. Pre-registration (the readings, before any arm runs)

### Reads (descriptive; no gate)

- **R-1.** For every (arm × population × condition): pass@1 and pass@8, plus pass@32 for the cheap tier, with
  95% CIs (§4.4). Headline: v5e complement and v6b mathlib. All-targets beside them.
- **R-2.** The paired difference against SCMD at equal k, on identical targets, under an identical rule:
  - v5e: against `none` seed 1, seed 2 and their mean, and the l1seq row (§2.3);
  - v6b mathlib: against A0 at 1× and at 3×.
  The same resamples are used throughout.
- **R-3.** Complementarity: per population, the targets proved by the arm and never by SCMD's reference (over
  all draws), and the reverse. Also the union's coverage.
- **R-4.** Strata: WP-S1's measurement contract M1 (gold-length bins 1–7 / 8–15 / 16–23 / ≥24 in view ids ×
  D0/NEAR1 twin status, and the non-gold stratum), and §6's dated stratum per arm.
- **R-5.** Diagnostics, report-only:
  - extraction rate, truncation rate, mean generated tokens;
  - the toolchain-drift share of failures;
  - closed-but-`refused_citation` share (BASE);
  - API refusal rate;
  - verbatim-gold rate;
  - hammer's "Try this" outcome.

### Unreadable: no comparison is read at all

- **U-1 gold path.** For every (population, condition), the gold proof sent through the competitor pipeline must
  verify on ≥ 0.99 of the targets whose gold verifies in SCMD's own gold control. The pipeline is render →
  fenced block → extraction → job writer → `v5e-verify` with the condition's rule. If it falls short, that
  (population, condition) is unread for every arm. On v6b this includes the renamed rows (mathlib 315 / p2m 435 /
  ns_euler 150 / init 229 / std 102 [m]): what `--dense-names derive` does with text outside the served names is
  UNVERIFIED, and this control is where it shows.
- **U-2 pin identity.** Competitor verdicts and the SCMD reference verdicts must carry the same oracle checkout,
  workspace and spec. Otherwise no paired read is made until the SCMD side is re-verified.
- **U-3 Hammer environment.** In the Hammer environment, the gold control and the 15-tactic floor must reproduce
  the plain environment's verdicts target for target. Any difference leaves both hammer arms unread until it is
  explained.
- **U-4 sampler identity.** Each arm's manifest must record model revision sha, precision, sampling (or effort),
  `max_tokens` and template id equal to the pre-registration. If not, that arm is unread and re-run.
- **U-5 draw count.** More than 1% of targets below the registered n leaves that arm unread at that k.
- **U-6 BASE identity.** Under BASE, the presented list must equal SCMD's (the `dump_identity` check). If not,
  the BASE rows are unread.
- **U-7 API errors.** If more than 5% of an arm's requests fail other than by refusal or `max_tokens`, the failed
  items are resubmitted before reading. Refusals are failures and are counted.

### Not claimed

- No matched-compute or matched-cost superiority claim, in either direction.
- No statement about C1/C2/C3 from mathlib numbers without the leakage caveat (§0.1).
- No reading of open-weight numbers as those models' capability at their own toolchains (§0.2).
- No post-cutoff claim for p2m / ns_euler (§6).
- No "best configuration" claim (§0.6).

---

## 8. Implementation (what must be built: readiness is **CODE NONE** for every new arm)

| WP | what | reuses | effort [estimate] | owner |
|---|---|---|---|---|
| **X1** exporter | per population: the prompt JSONL (key, c, module, imports, namespace/opens, canonical statement, BASE in real names via the same plan SCMD used, gold proof, strata keys), plus the **gold-path control** (U-1) | X-022 `export.py` shape; release `text/renders.jsonl`, `text/rows.jsonl`, `text/src`, `text/modules`; `assemble2.plan` | 1–1.5 days | V6b specialist |
| **X2** job writer + scorer | generations → `draws.jsonl` + manifest (`slot_consts`, `core` under BASE); scorer: per-target `[n, c]`, pass@k, paired and module-cluster bootstrap, strata, R-5 diagnostics | `v5e_score.join`, `passk`, `contract.py`; X-022 `to_candidates.py`, `score.py` | 1 day | V6b specialist |
| **X3** vLLM sampler | per-model templates (§5.3), resumable per-target shards, token and truncation accounting, manifest (U-4), **always wrapped in `tools/run_until.py`** (it kills the process group: `start_new_session` + `killpg`, `run_until.py:115-156`) | X-022 `sample_vllm.py`; env `scmd-hf` | 1–1.5 days | V6b specialist |
| **X4** LeanHammer | workspace copies at both pins with `require Hammer @ v4.34.0 / v4.33.0`; scmd-bench oracle `--extra-imports`, per-request limit, "Try this" capture; self-hosted premise server or SInE; U-3 controls; `FORBIDDEN_TOKENS += hammer, duper, smt, auto` for SCMD's own verification (no new constant-tactic floor) | — | 3–5 days | scmd-bench session + V6b specialist |
| **X5** API client (X-095) | `tools/bench/claude_batch.py`: Batch API, three model ids, effort medium, no fallbacks, usage and stop_reason logged, `custom_id = pop/cond/target/draw`, resumable; new env with the `anthropic` SDK; key | — | 1 day | after approval only |
| **X6** dating | `tools/bench/date_targets.py` (§6) | — | 0.5 day + 1–3 CPU-h | V6b specialist |

**Inert-first does not apply.** Nothing here touches training or a gated path: the verifier and scorer are reused
as they are. The one oracle change (X4) is controlled by U-3 and never applies to SCMD's verdicts.

---

## 9. Execution, capacity, and X-022's lessons

**Stages.**
1. **Build** (X1–X3, X6; X4 in parallel): about 3–4 working days.
2. **Pilot**:
   - 50 prompts (25 from the v5e complement, 25 from v6b mathlib) × n = 4 × both conditions, per arm.
   - Measures the generation length G, s/sample, extraction, truncation and verify rate.
   - Runs U-1 and U-3.
3. **Main round**: queues emitted from the pilot's measured rates.
4. **Reads**: the v6b reads wait for A0's 1× and 3× draws.

**Round 1 volume** [d], from §5.3 rates (to be replaced by the pilot's):

| arm | scope | samples | 4090 card-days |
|---|---|---|---|
| DSP-nc | all populations, OPEN + BASE, n = 40 | 376,120 | 0.82 |
| DSP-cot | H, OPEN + BASE, n = 10 | 31,290 | 2.15 |
| Kim-1.7 | H, OPEN + BASE, n = 10 | 31,290 | ≈ 1.0 |
| Pyth-4 | H, OPEN, n = 10 | 11,680 | 1.93 |
| Goe-8 | H, OPEN, n = 10 | 11,680 | 3.29 |
| **total** | | | **≈ 9.2** |

- Pyth-4 and Goe-8 under BASE add 19,610 samples each (≈ +3.25 and +5.5 card-days). They are admitted only if the
  pilot's mean G ≤ 8K (the rule is pre-registered; §10 D2).
- Verification: ≈ 0.16 s per drawn candidate at 6 workers (`tools/v6_draw_queue.py:192`, the slowest [S43h]
  rate). 450k candidates ≈ 20 h node1 CPU plus the bisect tail [d]. Duplicates are verified once.

**Capacity** (orchestrator, 2026-10-29):
- **node1's card:** free after ≈ Fri 30 Oct 10:30Z unless X-093's full run is approved. Best used for the pilot,
  then DSP-nc and Kim-1.7.
- **ws-rtx4090:** from ≈ Tue 3 Nov, for DSP-cot and Goe-8.
- **third's 2 × 5080:** free, for Kim-1.7 / Pyth-4 once a vLLM env exists (D7).
- **top's 2 × 5080:** A0/A1 until ≈ 5–7 Nov.
- **CPU:** verification and LeanHammer on node1, or GCP `lean8`.

**Queue shape**, applying every X-022 lesson (that campaign lost 50 of 55 jobs to one timeout):
- **One queue per (host, arm)**, and **no `after` across arms.** X-022 chained training behind a zero-shot draw.
- **Every generation job wrapped in `tools/run_until.py`.** X-022's supervisor timeout killed only the direct
  child, and the surviving vLLM engine held 22 GB, so the next three jobs failed in 5 s.
- **Schema 2, `expected_minutes` from the pilot's measured s/sample × samples, `timeout_s` = 2.5×** (X-043's
  floor is 2×). X-022 priced C1 at 4 GPU-h against ~46 measured.
- **Resumable generation**: per-target shards, so a re-run skips finished targets.
- **Verification queues on node1 gated by a `file_exists:` guard** on the copied generation DONE marker (a guard
  blocks without a timeout). Never a polling job with a 96 h timeout, which is how X-022's node1 collector lost 67
  of 69 jobs.
- **Each arm draws on one card class.** Reads are paired only within a (population, condition), against SCMD's
  verdicts. There is no cross-card pairing of draws (GAP-M7-008 concerns SCMD's own paired arms).

**No queue file is placeable today.** Every model arm needs X1–X3 first, and the hammer needs X4. The first
queues are the pilot's, emitted when X1–X3 land.

---

## 10. Decisions for the maintainer

- **D1. API block (X-095).**
  - Approve sending test-set text to the Anthropic API: (a) mathlib / Init / Std; (b) p2m / ns_euler.
  - Set a spend cap: estimate ≈ $1.9k at G = 3k, range ≈ $0.8k–5.9k; pilot ≤ $130.
  - Provide a key.
- **D2. GPU card-days for Round 1.**
  - ≈ 9.2 4090-days [d].
  - Whether Pyth-4 / Goe-8 also run BASE (≈ +8.8 days), or keep the pre-registered pilot rule (mean G ≤ 8K).
- **D3. LeanHammer.**
  - The scmd-bench oracle change (`--extra-imports`) and who builds it.
  - The premise selector: self-hosted server via Docker on node1, or SInE. The cloud selector stays excluded
    unless approved under the same rule as D1.
- **D4. ANON diagnostic** (name reliance, two cheap arms): yes or no.
- **D5. A decision use.** Default: none, descriptive. If a claim is to rest on it (techreport, C1), name it
  before anything runs.
- **D6. P2M for the hammer** (64 GB workers on a quiet node1): yes or no.
- **D7. A vLLM env on third's two 5080s** (a borrowed box; Blackwell build UNVERIFIED): yes or no.
- **D8. ns_euler's provenance**: whether its upstream is public, for the dated stratum and for D1(b).
