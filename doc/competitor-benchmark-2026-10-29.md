# X-094 / X-095: a benchmark of competing provers on SCMD's own test sets (design, 2026-10-29)

**Analysis, not evidence.** This document gives no results. Status: DESIGN, with every decision SETTLED on
2026-10-29 under the maintainer's delegation of technical questions (§10). The pre-registration is
`tests/fixtures/x094_prereg.json` (held by `tests/unit/test_x094_prereg.py`).

Requested by the maintainer through the orchestrator on 2026-10-29, in his words: *"lean Hammer, opus, haiku,
sonnet, open weight provers"*. The test sets are v5e (test1000 and its 881-target floor complement) and v6b
(gen-1's evaluated pools).

There are two register rows:
- **X-094**: the floor, LeanHammer and the open-weight provers. It runs on our own hardware.
- **X-095**: the Claude arms, run with `claude -p` on node1's two Max subscriptions (the maintainer's route,
  2026-10-29). This is a separable block with its own load line; its account split and limits are settled in §10 D1.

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
   - §10 D5 settles it: none. A later claim cites the pre-registered reads and their caveats, and decides nothing
     by itself.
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
  are 40–170× larger, or with frontier Claude models? This is C1 stated as a benchmark.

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
  - 1,168 unique statements under OPEN, but **1,677 unique prompts** [m]. Only 284 of the 961 shared targets render
    the same prompt at both pins: the imports, the scope preamble, the render or the file's earlier source (§3,
    amendment 2) differ between mathlib `db584cd6` and `5ed2965`. Each pin's prompt is what its verifier checks, so
    they are not merged. Amendment 1, made before any run, counted 1,341 prompts (620 shared targets the same) on
    the prompt without the file's earlier source;
  - 1,961 prompts under BASE (the same statement gets a different BASE in each view).
- All five v6b slices plus v5e come to 4,305 unique statements, which make **4,814** unique OPEN prompts [m]
  (4,478 before amendment 2).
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
| **OPEN** | the target's Lean context (module imports, namespace and `open`s at the declaration), **the file's own source before the declaration, verbatim** (amendment 2; front-truncated to 24,000 characters), and the statement, exactly as the verifier renders it | closed ∧ text guard ∧ axioms ⊆ {propext, Classical.choice, Quot.sound}; **citations off** | v5e: [S43f] as committed. v6b: A0's draws re-verified with citations off |
| **BASE** | the Lean context and the statement as under OPEN, **without** the file's earlier source, plus the BASE SCMD was shown, as one `name : statement` line per premise in **real names**, with the instruction to use only these and tactics | the same, plus **citations on**: named constants ⊆ target ∪ BASE slots ∪ arm core ∪ release `ambient.jsonl`; search tactics refused (`v5e_verify.py:173-191, 287-398`) | v5e: [S43f] re-verified with citations on. v6b: A0 under [S50] as drawn |

**Amendment 2 (2026-10-29, code `30aa607` + `43cc622`, merged `14d0682`; recorded here 2026-10-30): OPEN shows the
file's earlier source.**
- **Why.** The first Claude pilot showed OPEN's prompt was missing context the verifier has. Sonnet's first reply
  said the file "doesn't import the definition of `DirichletCharacter.annihilator`, so I guessed". The verifier
  elaborates the target in its file prefix, so every earlier declaration of the same file is in scope and citable
  under OPEN. 752 of v5e's 1,000 gold proofs cite one, and 712 of the 881-target complement do [m]. A prompt
  without them asks the competitor to prove the target blind to lemmas the gold proof uses.
- **What.** OPEN records carry `file_prefix`, which is `src[header_end : s]`, the source between the imports and the
  declaration's own command, so the target and its gold proof are never shown. The record also carries
  `file_prefix_truncated`. A prefix over 24,000 characters keeps its last 24,000, says so, and gives the scope in
  force as comments. Truncation affects 137 of v5e's 1,000 prompts, 126 of v6b mathlib's 961, 303 / 722 / 68 / 63
  of p2m / std / init / ns_euler [m]. `prompt_id` covers the prefix, so the OPEN counts in §2.1 moved. Every BASE and
  ANON `prompt_id` is unchanged: the BASE pilot's 50 ids equal the current set's.
- **Not under BASE.** BASE's citation rule refuses an earlier in-file declaration that is not a BASE slot. Showing
  the prefix there would invite a citation the rule then refuses.
- **The in-file-context stratum.** `export.py leakcheck` re-reads every OPEN render (`prompts/leakcheck.json`). No
  target's own declaration is shown; this is asserted per record. It does flag context the verifier also has:
  - a namesake declared earlier in another namespace;
  - a same-named structure field;
  - an earlier sibling whose proof text is identical.
  The flagged counts are v5e 26 / 1,000, v6b mathlib 25 / 961, std 23, init 7, p2m 4 and ns_euler 1 [m]. Each OPEN
  record carries `strata.prefix`, which is not in the `prompt_id`. **R-4 reads every OPEN pass@k with and without
  the flagged targets.**
- **What it changes for SCMD's comparison.** Nothing in SCMD's row. SCMD never saw the prefix: under OPEN it is
  read with its BASE and the open rule. The OPEN comparison therefore pits SCMD-with-BASE against
  prover-with-the-file-and-library. That is closer to the setting `hu2024minictx` evaluates provers in (conditioning
  on the file's preceding context), and it is in the competitor's favour.
- **The variant without the prefix** (`OPEN-nofile`, the first pilot's prompt) is pilot data only, never a main-round
  condition. The pilot ran both, and its paired read is a diagnostic of what the file context is worth.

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

**Diagnostic, ANON (§10 D4: settled yes).** BASE with SCMD's randomised slot names, back-translated atom by atom
(X-022 `common.py:129-169`). It runs on the two cheapest arms only. It measures how much the real names are
worth to a competitor (R1). DSP-nc runs it at n = 40 and Hk at n = 10, on the headline set's BASE prompts.

**Rendering, and what the extraction keeps.**
- Statement: the release's `text/renders.jsonl` `stmt` form, the exact binders and type the verifier checks.
- Context: the module's own imports and the `namespace` / `open` lines in force at the declaration. These come
  from `text/src/<module>.lean` cut at the declaration's start, which is required because the file holds the
  gold proof and later declarations (`text/modules/<module>.jsonl` gives the byte regions). Under OPEN, the source
  before the cut is shown verbatim as well (amendment 2, above). The `namespace` / `open` lines are then carried by
  that source and not repeated, and only a truncated prefix gets them as comments.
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
     - Every arm records GPU-hours with card class, CPU-hours (verify and hammer), and for the Claude arms the notional dollars and
       wall-hours they draw on the subscriptions.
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
     - The Claude 5.5 models take no sampling parameters, so `--effort medium` is set explicitly on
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
| **H-BASE** | `by hammer [b₁, …, b_K] {aesopPremises := 0, duperPremisesShort := 0, duperPremisesLong := 0, grindPremises := 0, smtPremises := 0}` at v4.34.0; `{aesopPremises := 0, duperPremises := 0, grindPremises := 0, smtPremises := 0}` at v4.33.0 (amendment 3) | citations **on** | the analogue of the paper's 43.0% ground-truth-premise setting, *with our distractors present* |

- A premise count of 0 skips the selector (`if maxSuggestions == 0 then pure #[]`, `Hammer/Tactic.lean` at v4.34.0).
- **Option keys differ per tag, measured by elaboration.** v4.34.0 parses `duperPremisesShort` / `Long` and
  refuses `duperPremises`; v4.33.0 is the reverse. The pre-registered text did not parse at v4.33.0, so amendment 3
  fixes it per pin.
- **H-BASE's premise list has environment scope** (amendment 3). It passes only the BASE names that exist where
  rowcheck checks the target: the module's import closure, Hammer's imports, core, the module's earlier
  declarations, and generated helpers whose parent is in scope.
  - About 30% of BASE slots are distractors outside the target's imports: 460 of 1,601 on the v5e pilot.
  - Hammer v4.33.0 throws `Unknown constant` on such a name before any backend runs: the pilot scored 0/25 with all
    names and 7/25 with environment scope [m].
  - No arm, SCMD included, can cite a name absent from the environment.
  - 0 gold slots are dropped. Each target's dropped names are recorded.
- **The hammer arms do not run on init / std.** Hammer's imports pull in Lean core, so a core module would import
  itself; the oracle refuses it. This is an exclusion, disclosed, not a choice.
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
- Other slices: ns_euler and p2m at the defaults only (p2m on 64 GB workers at `--jobs 1`, D6); init / std are
  impossible (above).
- **Measured on the 50-target pilot [m]**, every gold control 25/25 and 0 `time_limit` cuts:
  - H-OPEN: 8/25 (v5e) and 8/25 (v6b), at a p50 of 6.6 s per target (v6b `request_ms`).
  - H-BASE (environment scope): 7/25 and 9/25.
  - Try-this re-checks show some H-BASE successes rest on lemmas outside BASE, for example `Exists.intro`. That is
    the R-5 diagnostic.
  - The emitted queues total ≈ 114 CPU-h at the measured rates, dominated by p2m and the paper budget.
- **U-3 ruled** (amendment 3). In the Hammer environment, 4 floor verdicts flip per pin, all `by aesop` in modules
  that never import Aesop: Hammer brings Aesop with it. The hammer arms are read with those targets flagged, with a
  sensitivity read that excludes them, and with a floor computed in the Hammer environment beside the plain one.
  The gold control matched target for target on both pins. scmd-bench's review concurs.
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
- Leanstral 1.5: a 119B agent. Its free API is a third-party external API, not covered by X-095's route.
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

### 5.4 Claude arms via `claude -p` on node1's two Max subscriptions (X-095, separable)

**Route.** The maintainer, 2026-10-29: *"For claude you can use `claude -p` leveraging the subscription. There is
another configuration you can leverage as well (both on node1)."* Measured on node1 that day [m]:
- **Two logged-in configurations**, both `subscriptionType: max`, `authMethod: claude.ai`, on Claude Code 2.1.302
  (`~/.local/bin/claude`):
  - **default**: `CLAUDE_CONFIG_DIR` unset, which reads `~/.claude` and `~/.claude.json`;
  - **main**: `CLAUDE_CONFIG_DIR=~/.claude-main`.
- So there is no API key, no SDK, no Batch API and no per-token bill. **The constraint is the subscriptions' usage
  limits.**

**The call: one sample per process.** A probe made 3 calls [m] on a toy `Nat` statement that is not test data:

```
cd <an empty directory outside /home/maxbrain>    # CLAUDE.md discovery walks up from cwd; /home/maxbrain/CLAUDE.md exists
env -u CLAUDE_CONFIG_DIR                          # the default account, the only one the evaluation uses
claude -p "<prompt>" --model {haiku|sonnet|opus} --effort medium \
  --system-prompt "<the benchmark's system prompt>" --tools "" --strict-mcp-config \
  --disable-slash-commands --setting-sources "" --no-session-persistence --output-format json
```

- **`--system-prompt` replaces Claude Code's own.** With tools off and no settings, the probe's whole input was 606
  to 631 tokens (cache creation 604 / 626 / 629, plus 2 uncached) [m]. No CLAUDE.md, memory or tool schema reaches
  the model.
- **`--model` is always explicit.** The default configuration's `settings.json` pins `claude-haiku-4-5-20251001`.
  - Aliases resolved [m]: `haiku` → `claude-haiku-5-5`, `opus` → `claude-opus-5-5`. `sonnet` →
    `claude-sonnet-5-5` is confirmed by the pilot.
  - The JSON's `modelUsage` key records the model that served each sample, and U-4 checks it. A sample served by
    any other model is refused, not counted.
  - No `--fallback-model`: a fallback's sample would contaminate the arm.
- **Recorded per sample:**
  - `result` (the reply), `stop_reason`, `is_error`, `api_error_status`, `safety_stops`;
  - `usage`: input, cache and output tokens;
  - `duration_ms` and `duration_api_ms`;
  - `total_cost_usd`: notional, priced at API rates. It measures load; it is not a bill.
- **Latency [m]:** 3.8–4.8 s wall per toy call, of which 1.4–1.8 s is API time. The rest, ≈ 2.5 s, is CLI
  start-up. On real targets API time dominates.
- **Settings:**
  - Sampling parameters are not exposed, and the 5.5 models reject them anyway.
  - Adaptive thinking is on. Effort is `medium` on all three models.
  - The output cap is the CLI's own: `modelUsage` reports `maxOutputTokens` 128,000 for these models [m],
    whatever `CLAUDE_CODE_MAX_OUTPUT_TOKENS` says (the driver sets it to 32000; it is not honoured as far as the
    smoke shows). B4's truncation rate is reported against that 128K cap.
  - `stop_reason = refusal`, or a non-empty `safety_stops`, is a failed sample and is counted.

**Two caveats the route adds.**
1. **The fleet shares these subscriptions.**
   - `~/.claude-main` carries this session, the orchestrator and the integrator. The default configuration carries
     the science session.
   - Benchmark load draws on the same 5-hour and weekly limits that have stopped fleet agents before. WP-L's agent
     was cut by a weekly limit on 2026-10-23.
   - So the driver caps concurrency per account. It starts at 4 and is raised only on the pilot's evidence.
   - It stops an account's queue at the first rate-limit signal (`api_error_status` 429, or a usage-limit message)
     and resumes after the window.
   - It prefers off-hours.
   - Every Claude arm runs on the default account, which the maintainer named for the evaluation on 2026-10-29
     (§10 D1). `~/.claude-main` is not used.
2. **Consumer-plan data settings.**
   - These are consumer (Max) accounts, not API accounts. On consumer plans, whether conversations may be used to
     train models is an account privacy setting.
   - If it is on, the test statements could enter a future model's training data and contaminate every later
     evaluation on these sets. For p2m / ns_euler that may include unpublished text.
   - Every text sent is public (§10 D8), so this is not a blocker. Whether these conversations may be used for
     training stays a setting on the maintainer's accounts (§10 D1).

**Prompt.**
- System: the task (Lean 4 at the stated toolchain, mathlib), the condition's rule ("use any lemma" or "use only
  the listed premises, plus tactics"), and the output contract: one fenced `lean` block holding the theorem with its
  complete proof, no `sorry`.
- User: the context, the statement and, under BASE, the premise list. All of this is identical to the open-weight
  arms' content.

**Volumes and load, re-priced from the pilot (amendment 2, 2026-10-30) [d] on [m] rates.**

Call counts are amendment 2's (§2.1). The per-call rates are the Claude pilot's, measured on node1's default account
at 4 calls in flight. OPEN comes from the re-pilot `pilot-OPENfile` (the main round's prompt), BASE from
`pilot-BASE`, and ANON uses BASE's rate. Notional $ is the CLI's own `total_cost_usd` (its price table; nobody is
billed).

| arm | account (§10 D1) | scope · n | calls | mean $/call OPEN · BASE [m] | mean s/call OPEN · BASE [m] | notional $ | wall at 4 in flight |
|---|---|---|---|---|---|---|---|
| Hk, as designed | default | all populations, OPEN + BASE · 40 | 396,480 | 0.0037 · 0.0029 | 24.3 · 20.6 | ≈ 1,300 | **≈ 618 h** |
| **Hk, scope rule applied** | default | headline set H, OPEN + BASE · 40 | **145,520** | same | same | ≈ 475 | **≈ 226 h** |
| Sn | default | headline set H, OPEN + BASE · 10 | 36,380 | 0.0202 · 0.0207 | 9.9 · 9.3 | ≈ 746 | ≈ 24 h |
| Op | default | headline set H, OPEN + BASE · 10 | 36,380 | 0.0419 · 0.0457 | 13.4 · 14.8 | ≈ 1,599 | ≈ 36 h |
| Hk ANON | default | headline set H, ANON · 10 | 19,610 | · 0.0029 | · 20.6 | ≈ 57 | ≈ 28 h |
| **total, scope rule applied** | | | **237,890** | | | **≈ 2,877** | **≈ 314 h ≈ 13 days** |

- **Hk's calls as designed:** OPEN 4,814 × 40 = 192,560, plus BASE (1,961 + 3,137) × 40 = 203,920.
- **Hk's calls at headline scope:** OPEN 1,677 × 40 = 67,080, plus BASE 1,961 × 40 = 78,440.
- **Sn and Op:** OPEN 1,677 × 10 = 16,770, plus BASE 1,961 × 10 = 19,610.
- **What the pilot measured:**
  - **Input:** the mean is ≈ 6,500 tokens under OPEN with the file context (≈ 1,100 without it) and ≈ 5,800–6,100
    under BASE.
  - **Output G (thinking plus proof), mean:**
    - Hk: 6,540 OPEN / 5,028 BASE, p90 12,876 / 10,546.
    - Sn: 1,235 / 1,165.
    - Op: 1,357 / 1,523.
  - **Failures:** 1,760 pilot calls made 1,756 replies and 4 recorded failures, none of them in the re-pilot.
    - One Hk BASE call exceeded the 32,000-token output cap (1 of 200, below the 10% raise-the-cap rule).
    - One Op `OPEN-nofile` prompt drew two safeguard flags, after 54,515 and 92,916 thinking tokens, and then a
      900 s timeout.
  - **Rate limits:** zero rate-limit signals.
- **The design's projection is superseded.** It was ≈ $852 / 2,044 / 6,214 at G = 1k / 3k / 10k, assuming OPEN
  input ≈ 850 tokens, and Hk ≈ 80 h at 8 in flight on two accounts. The measured Hk call is ~4× slower than its
  assumed 6 s, and the arms now share one account at 4.
- **Notional dollars**, as first designed, were API list prices on the assumptions below. They are kept as the
  design's record and sized the load against the limits; nobody is billed.
  - 3.0 characters per token for Lean text (UNVERIFIED).
  - OPEN input ≈ 850 tokens: the measured ~600-token system prompt plus context and statement. Statements are 226 /
    507 characters median / p90 [m].
  - BASE input ≈ 3,050 tokens: adds a BASE block of ≈ 6,500 characters on average, against a 5,195 median / 11,746
    p90 on v5e and a 5,939 median on v6b mathlib [m].
  - Output G (thinking plus proof) is the dominant unknown.
- **Wall time** is calls × (API time + ≈ 2.5 s CLI) ÷ concurrency.
  - Hk: at ~6 s per call and 4 calls in flight on each of two accounts, ≈ 383,040 × 6 / 8 ≈ 80 h.
  - Sn and Op: at an assumed 30–60 s per call (UNVERIFIED), ≈ 33–65 h each.
- **The arms are sized by the subscriptions, not by money.**
- **Pre-registered scope rule:** if the pilot projects more than 72 h wall for Hk at the measured safe concurrency,
  Hk's scope drops to the headline set. The decision is made and recorded before the main run.
  - **Count corrected by amendment 2.** The headline-set count was 125,160 as first written, i.e. 40 × (1,168 +
    1,961) on statements. Amendment 1 should have made it 132,080 and did not. On amendment 2's prompts it is
    40 × (1,677 + 1,961) = **145,520**.
  - **FIRED, recorded 2026-10-30 before any main-round call.** The safe concurrency is 4 under §10 D1's settled
    rule. That rule moves to 8 only with zero rate-limit signals **and** p95 latency ≤ 1.5 × median. The first limb
    holds, but p95 / median is 3.45–6.85 across the pilot's arms × conditions, so the cap stays 4. At 4 in flight,
    Hk as designed projects ≈ 618 h > 72 h, so **Hk runs the headline set: 145,520 calls, ≈ 226 h.**
  - **Note on the latency limb.** It reads output-length variance (a reasoning model's call time is set by its
    thinking length), not congestion, so it can rarely pass for these arms. It is kept as written. It only makes
    the run slower; no read depends on it.
  - **The rule has no second step.** Hk at the headline set still projects ≈ 226 h, and the four Claude arms total
    ≈ 314 h ≈ 13 days on one account. The subscription's 5-hour and weekly windows, not this projection, may set the
    real wall time (§10 D1's stop-and-resume rule handles them). Scheduling is the orchestrator's.
- **Pilot:** 50 prompts × 4 draws × 2 conditions × 3 models = 1,200 calls. That is ≈ 1 h at concurrency 8 and
  ≈ $40–130 notional. It measures G, latency, the safe concurrency, the rate-limit behaviour, the output cap and
  `sonnet`'s alias.

**Leakage.**
- Mathlib, Lean core and their GitHub history are in public training data. Each model's training-data cutoff is
  pre-registered from its model card before the main run (UNVERIFIED here).
- The dated stratum (§6) is the read.
- A verbatim-gold rate (accepted proofs whose normalised text equals the gold proof) is reported as a memorisation
  indicator.

**Infrastructure.** Claude Code 2.1.302 is already on node1; nothing to install. The driver is WP-X5, run on
node1's CPU. Each call is one short-lived CLI process of ~0.2–0.3 GB.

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
  (NavierStokesAndEuler, 13 commits) [m]. Both are public research releases (§10 D8).
  - ns_euler is dated 2026-09.
  - p2m is dated per file through flt_e2e's `ATTRIBUTION.md`: material copied from ImperialCollegeLondon/FLT on
    2026-05-21 against the release's own 2026-09 text.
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
- **R-4.** Strata:
  - WP-S1's measurement contract M1: gold-length bins 1–7 / 8–15 / 16–23 / ≥24 in view ids × D0/NEAR1 twin status,
    and the non-gold stratum;
  - §6's dated stratum per arm. WP-X6 dated all 5,098 targets, 0 undated, with mathlib spanning 2022–2026 [m];
  - the **render status** of the shown statement, faithful vs non-faithful (`elab_error` / `mismatch`): v5e 157 /
    1,000, v6b mathlib 150 / 961, p2m 128, std 113, init 90, ns_euler 3 [m]. The verifier checks the kernel type,
    not the shown text, and SCMD reads the same renders.
- **R-5.** Diagnostics, report-only:
  - extraction rate, truncation rate, mean generated tokens;
  - the toolchain-drift share of failures;
  - closed-but-`refused_citation` share (BASE);
  - Claude refusal rate;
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
  workspace and spec. Measured by the gold path: v6b `~/scmd-bench-lead/v6-wpd` @ `a2233c6`; v5e
  `~/scmd-bench-probe` @ `9491050`. Otherwise no paired read is made until the SCMD side is re-verified.
- **U-3 Hammer environment.** In the Hammer environment, the gold control and the 15-tactic floor must reproduce
  the plain environment's verdicts target for target. Any difference leaves both hammer arms unread until it is
  explained.
- **U-4 sampler identity.** Each arm's manifest must record model revision sha, precision, sampling (or effort),
  `max_tokens` and template id equal to the pre-registration. If not, that arm is unread and re-run.
- **U-5 draw count.** More than 1% of targets below the registered n leaves that arm unread at that k.
- **U-6 BASE identity.** Under BASE, the presented list must equal SCMD's (the `dump_identity` check). If not,
  the BASE rows are unread.
- **U-7 Claude call errors.** Rate-limit stops are resumed and not counted. If more than 5% of an arm's calls
  fail other than by refusal or the output cap, the failed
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
| **X5** `claude -p` driver (X-095) | `tools/x094/claude_cli.py`: one CLI process per sample with §5.4's flags, from an empty cwd outside `/home/maxbrain`; per-account concurrency cap; stop at the first rate-limit signal and resume after the window; records `modelUsage`, usage, `stop_reason`, `safety_stops`, `api_error_status`; resumable by `pop/cond/target/draw`; always under `tools/run_until.py` | the probe in §5.4 | 0.5–1 day | V6b specialist; runs only after D1 |
| **X6** dating | `tools/x094/date_targets.py` (§6) | — | 0.5 day + 1–3 CPU-h | V6b specialist |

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

**Round 1 volume** [d], from §5.3 rates (to be replaced by the pilot's). Samples are re-derived for amendment 2's
prompt counts. The card-days hold §5.3's per-sample rate fixed, which understates OPEN: its prompt is now ≈ 6,500
tokens against ≈ 1,100 (the Claude pilot's measured input). The GPU pilot (`pilot-b69cc58`, both OPEN variants)
re-prices it:

| arm | scope | samples | 4090 card-days |
|---|---|---|---|
| DSP-nc | all populations, OPEN + BASE, n = 40 | 396,480 (383,040 before amendment 2) | ≈ 0.87 |
| DSP-cot | H, OPEN + BASE, n = 10 | 36,380 (33,020) | ≈ 2.50 |
| Kim-1.7 | H, OPEN + BASE, n = 10 | 36,380 (33,020) | ≈ 1.13 |
| Pyth-4 | H, OPEN, n = 10 | 16,770 (13,410) | ≈ 2.78 |
| Goe-8 | H, OPEN, n = 10 | 16,770 (13,410) | ≈ 4.71 |
| DSP-nc ANON | H, ANON, n = 40 | 78,440 | 0.17 |
| **total** | | | **≈ 12.2** (≈ 10.3 before amendment 2) |

- Pyth-4 and Goe-8 under BASE add 19,610 samples each (≈ +3.25 and +5.5 card-days). They are admitted only if the
  pilot's mean G ≤ 8K (the rule is pre-registered; §10 D2).
- Verification: ≈ 0.16 s per drawn candidate at 6 workers (`tools/v6_draw_queue.py:192`, the slowest [S43h]
  rate). ≈ 550k candidates (a shared prompt's draws are verified at each pin) ≈ 24 h node1 CPU plus the bisect
  tail [d]. Duplicates are verified once. The gold path measured ~10 min per mathlib run of ≈ 1,000 candidates
  at `--jobs 2` [m].

**Capacity** (orchestrator, 2026-10-29):
- **node1's card:** free after ≈ Fri 30 Oct 10:30Z unless X-093's full run is approved. Best used for the pilot,
  then DSP-nc and Kim-1.7.
- **ws-rtx4090:** from ≈ Tue 3 Nov, for DSP-cot and Goe-8.
- **third's 2 × 5080:** free, for Kim-1.7 / Pyth-4 once a vLLM env exists (D7).
- **top's 2 × 5080:** A0/A1 until ≈ 5–7 Nov.
- **CPU:** verification and LeanHammer on node1, or GCP `lean8`.
- **Claude arms:** node1's CPU runs the `claude -p` driver (light). The binding limits are the two Max
  subscriptions' 5-hour and weekly windows, shared with the fleet's sessions (§5.4).

**Queue shape**, applying every X-022 lesson (that campaign lost 50 of 55 jobs to one timeout):
- **One queue per (host, arm)**, and **no `after` across arms.** X-022 chained training behind a zero-shot draw.
- **Every generation job wrapped in `tools/run_until.py`, and every job stops ITSELF before the supervisor's
  timeout.** X-022's supervisor timeout killed only the direct child, and the surviving vLLM engine held 22 GB, so
  the next three jobs failed in 5 s. The supervisor still does this:
  - `subprocess.run(timeout=)` (`scmd/pm/supervisor.py:147-155`) SIGKILLs `run_until`;
  - a SIGKILL cannot be caught, so `run_until`'s child, in its own session, survives.
  `make_queues.py` therefore sets each job's own `--max-wall-s` at 2.0× its expected time, and `timeout_s` above
  that bound plus the in-flight work.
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

## 10. Decisions, SETTLED 2026-10-29

The maintainer, 2026-10-29: *"Most of the questions are purely technical and you should settle them."* Each item
below is settled on technical grounds. The reason is given with each, so a later reader can disagree with the
reason rather than with a bare value.

- **D1. Claude block. Settled.**
  - **Accounts.** Every Claude arm runs on the **default** configuration (`CLAUDE_CONFIG_DIR` unset). The
    maintainer named that account for the evaluation on 2026-10-29. Sn's pilot had already run on main (400
    samples); they are kept as pilot data, since the account does not change the model's outputs.
  - **Concurrency.**
    - Start at 4 calls in flight on the one account, shared by all Claude arms.
    - Raise to 8 only if the pilot shows zero rate-limit signals and p95 latency within 1.5× the median.
    - Never above 8.
  - **Rate limits.** Stop an account at its first rate-limit signal and resume after the reported reset, or after
    60 min if none is reported.
  - **p2m / ns_euler may be sent.** Both are public research releases (D8), so no unpublished text leaves node1.
  - **Privacy setting.** The consumer training-use setting is **not a blocker**. Every text sent is public:
    mathlib, Lean core, the flt_e2e release, OpenAI's NS/Euler. The marginal exposure is our BASE lists and the
    models' own attempts. Whether these conversations may be used for training remains a setting on the
    maintainer's accounts, if he prefers it off.
- **D2. GPU. Settled.**
  - Round 1 is as designed: ≈ 10.3 RTX-4090 card-days [d] with the ANON diagnostic, on the measured prompt counts,
    re-priced by the pilot. Amendment 2's counts make it ≈ 12.2 at the same per-sample rates (§9).
  - Pyth-4 / Goe-8 run BASE only under the pre-registered pilot rule (mean G ≤ 8K). That rule is a cost guard
    fixed before the data, so applying it needs no further choice.
  - Placement is the orchestrator's.
- **D3. LeanHammer. Settled.**
  - **Selector:** a **self-hosted `lean-premise-server`, CPU mode, via Docker on node1**, with the `l3lab/lean-premises`
    index at the pin's branch. That is the paper's own selector, so H-OPEN measures the shipped hammer; CPU mode
    avoids contending for node1's card.
  - **If it does not serve within half a day of trying,** the arm runs the local Sine Qua Non selector and is
    labelled `H-OPEN(SInE)`.
  - **The oracle change** (`--extra-imports`, per-request limit, "Try this" capture) is built on a branch of
    scmd-bench in coordination with that repository's session, and lands with the U-3 controls.
- **D4. ANON diagnostic. Settled: YES.**
  - Arms: **DSP-nc at n = 40** and **Hk at n = 10**, on the headline set's 1,961 BASE prompts.
  - Cost: +0.17 card-days and +19,610 calls.
  - Why: R1 (name leakage) is the first question any BASE gap raises, and this is its cheapest answer.
- **D5. Decision use. Settled: none.**
  - The benchmark stays descriptive.
  - Any claim later made from it (techreport, C1) cites the pre-registered reads and their caveats, and decides
    nothing by itself.
- **D6. P2M for the hammer. Settled: YES.**
  - Both modes, at the defaults only.
  - A dedicated node1 job with 64 GB workers at `--jobs 1`, after the other slices.
  - Cost: 702 targets × ≈ 20–30 CPU-s per mode [d].
- **D7. vLLM on third's 5080s. Settled: YES.**
  - A new, separate conda env (`scmd-vllm-bw`); the existing `scmd` and `trm` envs are untouched.
  - Validated by a 0.6B smoke (Kimina-RL-0.6B is already on node1) before any arm.
  - If the Blackwell build fails, Kim-1.7 and Pyth-4 move to the 4090s.
- **D8. ns_euler / p2m provenance. Settled from the checkouts** (`/data/scmd/lean/library-v4.34.0/{flt,ns}`).
  - **`NavierStokesAndEuler`** is OpenAI's public formalization, with commits 2026-09-08 to 09-10. Its README links
    OpenAI's blog post and papers.
  - **`flt_e2e`** is a published FLT research artifact. Its README says *"Research artifact. Not maintained"*; it
    was first committed 2026-09-03 and assembled by AI agents. Its `ATTRIBUTION.md` lists, file by file, the
    material copied from `ImperialCollegeLondon/FLT` on 2026-05-21.
  - **The dated stratum (§6, WP-X6):**
    - ns_euler targets are dated 2026-09.
    - p2m targets are dated per file through `ATTRIBUTION.md`: upstream-copied files as ≤ 2026-05-21, the others
      as 2026-09.
    - ns_euler is therefore **post-cutoff for every open-weight arm**, and the cleanest slice in the benchmark.
      For the Claude arms it is post-cutoff only if their model cards say so.
