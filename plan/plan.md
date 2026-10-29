# SCMD — the staged build plan

**Fifteen phases along the module dependency DAG** — P0…P13 build it, and **P14 tunes it**. Each phase states an objective, its order, and what
it depends on. Each phase carries four support documents so that the agent executing it does not
have to rediscover what an earlier stage already paid for.

*(P14 was added 2026-08-09 as P10, after the first training round, and renumbered at the
2026-08-19 rebase because the corpus lineage had taken P10 meanwhile. It is the only phase that
is not on the build DAG: it depends on nothing for its own stages, declares no threshold, and is
deliberately unable to satisfy a `required_measurement`. It exists because the round finished
with every hyperparameter still chosen from the literature rather than from this corpus.)*

This file is the **index and the scheduler**. It is deliberately short. Everything that would make
it long lives in the phase directories.

---

## How to use this

**If you are executing a stage**, read exactly three things and then start:

1. this file's row for your phase — the objective, the order, what must be green before you begin;
2. your phase's four support documents;
3. `reports/SCOREBOARD.md` — the authoritative state of what is actually green.

Reading more is not diligence. The support documents exist so that the caveats, the gate semantics
and the grounding are already assembled for you; if something you need is missing from them, the
fix is to add it there, not to go spelunking and leave the next agent to repeat the trip.

**If you are auditing**, the `stage-audit` skill audits *the built work against these documents*.
A phase document is a claim about what the work should be, and it is as auditable as the work.

**If you are picking up work that is not a phase yet**, read [`TO-PLAN.md`](TO-PLAN.md). It is a
post-it, not a plan: items raised but not yet given a phase, each with what is ALREADY measured
about it so the next session does not rediscover it. Eight items stand as of 2026-08-11, and the
file's own ordering section was re-cut by
[the 2026-08-11 executive decision](#the-2026-08-11-executive-decision--r4-retired-method-first) —
notably §5's diagnosis half (WR-83) is **withdrawn, risk accepted**, and §7's verdict build is
**discharged and superseded** by R4's retirement. Nothing there is a
commitment; when an item is planned it moves into a `plan/P*/` directory with the four support
documents and its row becomes a pointer.

### The four support documents

| file | answers | authority |
|---|---|---|
| `objective.md` | *What am I building, and what property must hold when I stop?* Module contract (owns / must not own), per-stage deliverables, the design decisions already taken and why. | **This is authoritative.** It is the plan text a stage is audited against. |
| `caveats.md` | *What will bite me?* Hard-won facts, each with the mechanism, the cost when it was learned, and the rule that follows. Do / don't. | Digest. Every entry names the primary source. |
| `gates.md` | *How is this stage judged?* Required tiers, required measurements, the `do_not_proceed_if` clause and what a firing **means** — stop, fork, or report-only. | **Digest only.** `config/gates.toml` is authoritative for every threshold. |
| `grounding.md` | *What is this built on?* Whitepaper sections, `references/` bib keys, `references/lean/` notes and their probes, gap-ledger entries, re-derivation commands. | Pointers. |

### Authority order — read this before copying a number anywhere

The project has already been bitten by prose restating a measurement that later moved
(`WORK_REVIEW` WR-40, and `tests/unit/test_reports_gap_prose.py` exists because of it). These
documents are prose. So:

| for | the authority is | never |
|---|---|---|
| a gate threshold | `config/gates.toml` | a number in `gates.md` |
| whether a stage is green | `reports/SCOREBOARD.md` (computed) | a status word in `objective.md` |
| a measured `[m]` figure | the committed `reports/<stage>-*.json` | a figure quoted in `caveats.md` |
| a gap's state | `reports/gaps/<stage>.json` | a sentence in `grounding.md` |
| what a paper says | `references/notes/<key>.md`, verbatim quote | a summary anywhere |
| what Lean does | `references/lean/notes/*` + its probe | anything, including this plan |
| how a corpus row is constructed (what is a reference, what is ambient, what BASE must carry) | `doc/corpus-constitution.md`, enforced by `tests/compliance/` | a builder default, a host config, or a review's prose |

Numbers appear in these documents anyway, because a caveat with the number redacted is not a
caveat. Every one is marked with where it came from, and it is a **snapshot**: if it disagrees with
the authority, the authority wins and the document is stale — fix it in the same commit.

---

## The phases

Order is strict **within a track**. A phase does not start before everything it depends on is
`green` on `SCOREBOARD.md`. `green` is computed — required tiers executed, zero failures, zero
XPASS, every capability attestation validating — and `INCOMPLETE` is not a milder green.

**And that is not the rule Track A actually ran under, so here is the one that was**
([WR-57](../WORK_REVIEW.md#wr-57)). P4 started on a RED S8b and P5 on a RED S9. Each of those
decisions was sound and each was disclosed where its threshold lives, but the reconciliation was
written nowhere, so an agent reading the three documents this file tells it to read concluded that
P4 through P7 had never started. **A RED dependency does not stop a phase**, provided both of the
following hold — and the burden is on the *starting* phase to show them, in a document rather than
in a commit message:

1. **No `do_not_proceed_if` clause fired.** A stage's colour and its stage *gate* are different
   instruments. `[S8b]`'s clause names sufficiency, leakage, name collisions, position-impossible
   deps, `readers_refuse_v1`, the in-closure filter and `paraphrase.py`; neither of the two rows
   that fired is in it, so nothing was overridden.
2. **Every red row is named and routed forward** to a phase that will decide it.
   `plan/P4-model/objective.md` routed both of S8b's, and `[S8b]` §1b decided them at P4's entry by
   **adding** rows rather than widening the two that fired — which is the WR-20 test, applied.

**A fired `do_not_proceed_if` is the other thing entirely, and it does stop the phase.** `[S15]`'s
fired on 2026-08-03 and stopped P8 while its three mechanisms were repaired; it is **resolved**
(WR-58 CLOSED, `eval.gold_oracle_pass1` = 1.000000 re-measured beside `tok.repl_clean_canonical_frac`
over the regenerated fixture), and P8 is free to start.
The `state` column below records that; the `objective` column never does, because an objective is
what a phase is *for*, not where it is. `SCOREBOARD.md` remains the authority for any stage's
colour, and `WORK_REVIEW.md` for whether a stop clause is live.

**Reorganised 2026-08-02: pretraining first.** P3 split into two tracks at the artifact level —
see [the reorganisation](#the-2026-08-02-reorganisation--pretraining-first) below for what moved
and why the R4 gate survives the split intact.

| # | phase | module | stages | objective — the property that must hold when the phase ends | depends on | state |
|---|---|---|---|---|---|---|
| **P0** | [harness](P0-harness/) | M0 `scmd.common` | S0, S0b | The repo can **judge itself**: frozen schemas, declared test tiers with capability attestation, a report generator no human can hand-edit past, and two hosts running provably the same code. | — | green |
| **P1** | [lean](P1-lean/) | M1 `scmd.lean` | S1, S2, S3 | Lean is a **library**, not a subprocess: a poison-on-timeout REPL pool, the corpus extracted in its true prefix environment, dependencies resolved through the real environment with zero local hypotheses, and a two-stage verifier whose gold-proof oracle is 1.000. | P0 | green |
| **P2** | [tokenizer](P2-tokenizer/) | M4 `scmd.tok` | S4, S5 | Lean **survives the round trip**: `decode(encode(p))` is byte-exact and re-elaborates clean, tactic spans align to token boundaries, and a pointer label renders the source it was cut from. | P1 | green |
| **P3** | [dataset](P3-dataset/) | M2 `scmd.data` | S6, S7, S7b, S7c, **S8b**, S8 | An example is **sufficient, true and unfilterable**: `gold_deps ⊆ BASE` without exception, no split leakage, every slot a true statement, distractors not separable by lexical score, and per-epoch assembly pure in `(seed, epoch, id)`. | P1, P2 | **split** — Track A: S6/S8 green, **S8b BUILT** (`corpus_v2`, 192,836 examples at `Lp = 80`); Track B: S7 RED on a withdrawn tier, S7b/S7c on the maintainer's scope + substrate decision |
| **P4** | [model](P4-model/) | M3 `scmd.model` | S9, S10 | The architecture **is what the paper describes**: permutation invariance measured not asserted, pad slots inert, the `1/t` objective checked against a closed form, and repair that re-masks exactly one span. | P0, P2, **S8b** | **built** (2026-08-03) — S10 `76cc4ac9e416d7a0`; S9 RED on one row (GAP-M3-003, `xfail(strict)`, pilot tier 1.000000), started on a RED S8b under the two-condition rule above |
| **P5** | [train](P5-train/) | M5 `scmd.train` | S11, S12 | A 100-epoch run is **resumable and honest**: bitwise resume across a process boundary, grad accumulation correct under unequal token counts, and a crash-safe store whose logged grad norm is pre-clip. | S8b, P4 | **done** (2026-08-03) — S11 `21ed65b768263c8a`, S12 `252767dd994af569`, both from node1 with `gpu24` executed |
| **P6** | [report](P6-report/) | M6 `scmd.report` | S13 | The dashboard and the committed report are **the same renderer**, byte-stable, read-only, and structurally unable to show green for an INCOMPLETE manifest. | P5 | **done** (2026-08-03) — S13 `9344630aac701f19`, 933.7 ms on 3M rows |
| **P7** | [eval](P7-eval/) | M7 `scmd.eval` | S14, S15 | pass@k **measures the model, not the harness**: the estimator checked against brute force, `n > k` enforced, and the gold-proof oracle at 1.000 on **pretraining-substrate** targets before any checkpoint is scored. | P1, P2, P4, P5 *(S14: P0 only)* | **done** — S14 green (2026-08-02, `1942c8a`), S15 green (2026-08-03) after the fired stop clause's three mechanisms were repaired and re-measured (WR-58, CLOSED) |
| **P8** | [gate](P8-gate/) | runs · **R4** | S16, S17 | **The kill gate.** R1 first (deps-removed ≤ 0.20× and ≤ 5 pp), then a paired McNemar comparison against a matched AR arm, then not-worse on `novel_premises`. Pre-registered before the runs finish. **Verification runs on the pretraining substrate** — the fork does not gate it. | P5, P6, P7 | **retired (2026-08-11)** — entered 2026-08-03 once `[S15]`'s fired clause was resolved (`eval.gold_oracle_pass1` 1.000000; WR-58 CLOSED). S16 **emitted RED** on one row (`run.grad_norm_settled`, `a67f14e`) and routed. **BOTH S17 ARMS COMPLETE**: SCMD at epoch 99, 263,800 steps, **33.67 h = 1.403 days** [m] node1 (across the Xid-79 fault), matched-AR at the same 263,800 steps, **34.60 h** [m], finished 2026-08-08T23:13Z — pair **68.36 h = 2.848 days**. **The 200-target n=4 comparison reads AGAINST SCMD**: AR **0.18125** (145/800) vs SCMD **0.10750** (86/800), +7.375 pp to AR, McNemar b=6/c=17 exact **p = 0.0347**, widening to b=2/c=19 **p = 0.0002** at AR's held-out best (`doc/r4-pilot-comparison.md`, GAP-RUNS-011) — with its two standing qualifications (200 targets at n = 4 is **NOT the R4 protocol**; host nondeterminism flips 11 of 200 against b+c = 23, GAP-M7-008) and **both arms below GAP-M7-007's zero-parameter ambient floor** (53/200). The six `gate.*` producers **LANDED 2026-08-10** (`scmd/eval/verdict.py`; `s17-pass1`/`s17-score`/`s17-gate`/`r4-decide` in `scmd/eval/cli.py`; `de5ec9e`/`068f46b`) — this cell's earlier "no implementation" reading was discharged by those commits, which is WR-79's build half closed. The pre-registered ~46.5 h verdict campaign (`plan/queue/2026-08-10-node1-r4-verdict-pooled.toml`, revision 3) started 2026-08-10T18:16Z and was **CANCELLED mid-flight 2026-08-11** — the running AR sampling job stopped, all 15 jobs terminal `cancelled` in node1's queue log. Cause: **EXECUTIVE DECISION 2026-08-11 — R4 IS RETIRED AS MIS-SPECIFIED.** The maintainer's reading: a paired single-success pass@1 headline mismeasures a diversity method — SCMD's pass@k curve saturates more slowly than the matched AR arm's, verified pass@32+ is already the ranking key (executive decision 2026-08-09, `laptop-architecture-track.md` §3), and the pass@256 saturation POC (`doc/pass256-audit.md`: pass@128 **0.215044** shipped sampler / **0.291383** under a screened scheduling variant; **24 of the 147 ambient-hard targets** solved that no zero-parameter tactic reaches; unexpected at 40M) already answers what the gate was asking. **The authority for this cell is the retirement block above `[S17]` in `config/gates.toml`** (pre-registration table row 16), which records equally what is NOT claimed — **R4 did not pass**; the protocol never ran; the only paired evidence reads against SCMD on the gate's own metric — and the falsifiability answer (the retirement would not have been written had that evidence read FOR SCMD). S17 emits no report and gets no SCOREBOARD row; every threshold is unmoved; the protocol stays runnable by a later decision. See [the 2026-08-11 executive decision](#the-2026-08-11-executive-decision--r4-retired-method-first) below for the re-cut priorities. **WORK_REVIEW's fourteenth edition (2026-08-11) settled them: WR-79 CLOSED** (producers at `de5ec9e`/`068f46b`, gate retired — the BLOCKER since 2026-08-09 is gone) **and WR-83 CLOSED** against the dated skip-decision, risk accepted. WR-80 stays open and its subject moved: `doc/techreport/` still presents R4 as live and its rank-1 recommendation F-20 still says the six rows have no producer ([WR-108](../WORK_REVIEW.md#wr-108), edition 13b — filed as WR-88), and `plan/P9-main/`'s three documents still gate S18 on the replaced limb ([WR-109](../WORK_REVIEW.md#wr-109), filed as WR-89). |
| **P9** | [main](P9-main/) | runs | S18, S27, S28, S29, S30, S31, S33, S34 | main-150M trained and evaluated, reported against the 43.0% LeanHammer calibration line **with both of §9's qualifications attached**. | P8 **retired by executive decision 2026-08-11** — the "passed, no exceptions" requirement is replaced by the decision (`config/gates.toml` pre-registration row 16; the amended `[S18].do_not_proceed_if`) · WR-83 **withdrawn — risk accepted** (maintainer, 2026-08-11; the dated skip-decision the finding said was missing is recorded beside `[S18.thresholds]`) | **run COMPLETE 2026-08-16 12:59:47 UTC** — launched 2026-08-12 17:00 UTC after the sequencing limb was reversed (row 18: the card was idle and P10's freeze is CPU work), `s18-main150m`, 100 epochs / 263,800 steps, terminal checkpoint step 263,800; 26.09 epochs/day within the 25.28 ± 10% band, peak VRAM **14.206 GB against the 13.870 bar — RED by decision** (GAP-RUNS-015); both read from the store by `s18-gate` on 2026-08-16, neither yet a committed report row. **Evaluation campaign in flight** (pre-registered `tests/fixtures/main150m_eval_prereg.json`; queue `plan/queue/2026-08-16-node1-main150m-eval.toml`: gold control, pass@64→256 on the pilot's 200 targets, held-out loss over 80 checkpoints, novel_premises/temporal paired with the pilot); the emitter exists (`scmd.report.cli s18-gate`, `make s18-measure` / `report-S18`); **the S18 report is owed** — no `reports/S18-*.json` yet. **S27 ADDED 2026-08-16 (pre-registration row 23): the GAP-RUNS-016 correction ladder's first rung** — a real-shard smoke PAIR (200k examples/tier: pilot on corpus_v2 as control, main on `corpus_v2_ms32k`, the per-tier re-encode built the same day, corpus_id `37a4dffa1fb8eb4e`), gated on the instruments whose absence let s18 train pointer-blind (per-shard `ptr_frac_gold` bands, R9, gold-control ≥ 0.90, loss-fell) with pass@{1,32,128} report-only; emitter `scmd.report.cli s27-gate`, queue `plan/queue/2026-08-16-node1-s27-smoke.toml`. The 100-epoch rungs (pilot-v2 reproduction control, main-v2 on the sibling, then the corpus_v3 pair after P10's freeze) each get their own pre-registered block before their spend, and none starts unless S27 is green — `[S27].do_not_proceed_if` is the go/no-go. **S28/S29 pre-registered overnight 2026-08-16/17** (rows 24–25, under the maintainer's until-9am mandate): S28 = pilot-v2 100-epoch reproduction control (every pin a reused measured pin; the ±0.08 pass@128 reproduction bands are the one new gate), S29 = main on the ms32k sibling (VRAM pin 14.50, the GAP-RUNS-015 successor derivation, two measurements' basis stated in place; pass@k unbarred). Emitter `scmd.report.cli ladder-gate --stage S28|S29`. **[S27]'s REPORT IS OWED** — its gate pass read 26 of 26 rows passing when it was run on 2026-08-17, but no `reports/S27-*.json` is committed and `SCOREBOARD.md` computes no row for it, so nothing here is a verdict (GAP-RUNS-017 found by its protocol row and fixed — a hanging candidate now yields a `verify-error` verdict, never a job-sized hole). *Reworded 2026-08-17: this cell asserted the stage done in bold, which `test_no_phase_keyed_row_calls_a_stage_done_that_the_scoreboard_does_not_carry` had been failing on at HEAD ever since `ac08c4d`. `status` is COMPUTED, never written; `make report-S27` is what turns the pass into a row.* **S28 DEFERRED by the maintainer 2026-08-17** (row 26, quoted there): the reproduction control moves to the corpus_v3 pilot; **S29 is the live rung** — main-150M on corpus_v2_ms32k. **S29 run COMPLETE 2026-08-21** — 13/13 measured rows pass in `$data_root/data/s29_v1`; the report is owed and the terminal pass@k reads ~flat beside the s17 pilot (the deliverable the stage promised, whichever value it lands). **The WL-channel campaign was pre-registered 2026-08-21** on the strength of `doc/graph-tokenizer-wl.md` (GraphTokennizer's measured verdicts: telescope keys largest effect, keys-as-channel confirmed, constant anonymisation refuted, the library graph named as the unused object): S28 is RESURRECTED as its same-code control (maintainer decision, pre-registration row 27 — deferral reversed, no gate moved), S30 = sig-key channel + premise-graph seam + the 7-arm micro screen, S31 = three 100-epoch pilot arms beside the control (rows 28-29; `[S30]`/`[S31]` are authoritative; pass@k unbarred, transfer decided on held-out pointer MRR, the ambient-complement MDE stated in the clause) **S33 pre-registered 2026-08-25 — the CONTENT-DEPTH arm.** The third `--sig` family: the same conclusion and the same alphabet as `d8`, but the budget spent only on descent into an application argument (GraphTokennizer's `cdepth` rule, vendored into `tools/measure/signature_keys.py::CDEPTH_TEMPLATE`, bank `sigkeys_cdepth_v1`), with its matched broken control `cdepthrand` — same structure, same atom count, constants redrawn from the declaration's own pool. **It fills no [S31] slot**, exactly as the d8 screen fills none: [S28], [S30] and [S31] have emitted nothing and their entry tickets are unpunched. Its clause gates on model-intrinsic rows only, because node1's card is out for repair and the arms draw on a borrowed one; the launch is gated on GraphTokennizer's v4 E1/E3 report and on the micro screen, both branch rules written before either exists. Nothing here has run. **S34 pre-registered 2026-08-28 — the DUAL POINTER KEY, and it is a READOUT rather than a channel.** GraphTokennizer's v5 campaign withdrew v4's null outcome by changing one thing: a channel appended to a slot and pooled with its text is averaged away (-0.0085 MRR), while the same symbols given their own pooled vector and concatenated win +0.0280/+0.0333 against a NULL-CHANNEL arm, architecture control +0.0286/+0.0302, three seeds, both folds. SCMD's sig arms are the appended form at 28.9% (d8) to 47.0% (tele) of a slot's tokens, and the dilution lands only on the pointer key — the decoder cross-attends to every premise token unpooled. `dual_key` splits at the `<sig>` marker and concatenates (+1.11% pilot / +1.18% micro); `pilot_dual` and `micro_dual` are registered. Its six-arm micro screen pairs every dual arm with a single-stream TWIN on the same shard and the same card, because beating the CONTROL only says an arm has a channel. Promotion needs the twin beaten across both seeds; the negative exit — no 100-epoch slot at all — is written into the clause. Nothing here has run either. |
| **P10** | [corpus](P10-corpus/) | M2 `scmd.data` · M1 `scmd.lean` | S19, S20, S21 | The corpus knows **which library and which pin** each example came from: a source LIST where there was a scalar `mathlib_root`, an ambient theory `A` resolved per source rather than by one hardcoded string, no cross-source duplicate, and corpus_v2 still re-deriving byte-identically from the same code. | P1, P2, P3 (Track A) | **in flight** (2026-08-15) — Track B, CPU/REPL, deliberately alongside P8's GPU work. **S19 GREEN** (`38e3e64cbac6eec5`, hyperlolipop): 249 of 796 Reservoir packages name a revision that builds at our exact pin and 196 build AS COMMITTED, so the port is replaced by a checkout. **78 admitted / 118 rejected**, now EMITTED by `tools/corpus/source_admit.py` rather than asserted in prose — the eight `sources.*` rows had no producer, which was WR-79's shape in a new phase. Non-mathlib admitted **127,798 usable proof declarations = 68.9% of mathlib's 185,370** (lexical declaration heads, a FLOOR, and all proof domains: program certification, mathematics, logic, exercises). **THE NEGATIVE CONTROL REFUTED ITS OWN PREMISE**: `[S19]`'s stop clause named four repos the rubric must reject and none had ever been drawn; drawn, all four are corpora — con-nf ZERO sorries in 2,844 theorems, equational_theories two in 8,617 — outside cohort A by PIN, not by content, so they are cohort-B candidates worth 11,459 proved theorems. The gate now asserts that the instrument DISCRIMINATES (`sorry_frac` spread 0.661) and reports the admitted count. **S20 GREEN** (`0e1b328e26e84589`, node1) and landed INERT: `scoreboard verify` EXIT=0, `AMBIENT_V1.digest` unmoved at `0d7206a64be4000c`, both legacy corpus ids unmoved, enumeration 8,169 files in identical order. The source list now reaches enumeration, both splits, `corpus_id`, the record's `library`/`pin`, per-source `verify_pins` and the ambient table. **S21c BUILT (2026-08-11; no `reports/S21-*.json` yet, so nothing here is a computed verdict)** — the blocking item: batteries end to end. corpus_v3_pilot builds clean from two sources: 192,272 examples (1,196 batteries), sufficiency 1.0 with 0 violations, leakage 0, near-dup 0.002657, novel_premises 0.049999, mathlib's 408-file holdout byte-identical (sha 76acfc79) beside batteries' 8/175, temporal cut GLOBAL at 2026-03-24 with 0 undated, cross-source duplicate names 0, `corpus_id cf260241367513e2`. The boundary widening is controlled by EXPERIMENT: same-code narrow-vs-wide over the 1,630 affected modules — 0 superset violations, 0 drift, 2,091 decls gaining 2,191 Batteries deps; the naive v3-vs-v3b comparison FAILS (249 shrinks, 1.23% drift) and every deviation is the S15 resolver evolution, isolated and named (caveat 16). Paid for along the way: the owner-map bug, the `ci.isThm` mathlib-helper assumption (all 175 batteries dumps failed inside a green summary), the CoreM floor (74 files, bounded), the guillemet lexer hang (13 CPU-hours, 2-char repro, GAP-M1-007 filed for the char-literal desync it exposed), and the `Z?$` timezone parser (mathlib is bot-UTC; batteries is humans — caveat 15/17). deps_v4 is NOT touched: reserved by GAP-RUNS-009's fired pre-flight; the boundary artifact is deps_v3b. **THE YIELD RULE IS PRE-REGISTERED (written 2026-08-11 13:09 UTC in the laptop's tree as table row 17; committed 2026-08-16 at the reconciliation as ROW 22, still before any v3 shard exists)**: `yield_ladder = [1.25, 1.50]` and `yield_refuse_below = 1.25` — below 1.25 × corpus_v2's 192,836 (= 241,045 examples) the FREEZE IS REFUSED (`shard.yield_vs_v2`), so P11 cannot start on a corpus that is not materially bigger; `shard.n_examples` stays UNPINNED and what is bound is the RESPONSE, `[S8b]`'s `lp_ladder` shape. It answers GAP-M2-018 (the two-source pilot's −564: the widened boundary makes batteries' missing types mathlib's problem, `n_unrenderable_premise` 139 → 2,142, until the bank join runs at S21e); the pilot's −564 is the worst case, not a rate — only 2 of the admitted sources (batteries, aesop) are mathlib DEPENDENCIES that can take mathlib rows away. **S21d BUILT (2026-08-13; same caveat — the S21 report lands with the S21e freeze)** — acquire.py, 78 repos acquired, and the source list FROZEN at `7ee30de`: 79 `[[lean.sources]]` in `config/hosts/node1-v3.toml`, order pinned because `corpus_id` hashes it. **S21e IN FLIGHT and its sweep is STOPPED** — three code fixes were needed inside two running sweeps (`9bcd8b6`, `27e5efb`, `b6626e8`; v3c 8.89 h, v3d 16.30 h, 24.27 h of commit time end to end), each invalidating the tables written before it, and P10 caveats 18–22 are what they cost. **SUPERSEDED 2026-08-17 — read the next sentences, not this one, which is kept because it is what the amendment was written against.** As of 2026-08-15 13:08Z `v3d/sweep.json` reads env-names 77/79 (`linglib`, `utils` failed), extract 34 done / 2 failed / 1 `zero_yield` / 1 `running`, deps 0. **STATE ON 2026-08-17, read from the ARTIFACT and not from `sweep.json`, which is four phases stale**: `v3d/extract/records.jsonl` (deduped last-wins by module, because the 2026-08-15 redo pass appended fresh rows for 385 modules) is **17,165 files · 401,694 declarations · 261,571 parsed theorem/proof pairs**, and all nine screen rows PASS with `span_mismatches` 0. mathlib contributes 182,860 pairs, so the NEW material is **78,711 pairs**, of which **linglib is 20,431 (26.0%)**. **DEPS STARTED 2026-08-17T18:59:59Z AND IS IN FLIGHT** — superseding this cell's "0 of 79" two sentences on, which was true when written: `tools/corpus/sweep_sources.py --out /data/scmd/corpus/v3d --host node1-v3 --phase deps -w 8` over the 67 non-excluded sources, mathlib resolved in 9,875 s, **16 of 67 done at 2026-08-18T00:03Z** at ~452 s per non-mathlib source, so 8–24 h remains with `linglib` (plan position 41) the long pole. Two consequences bind while it runs: **`deps.jsonl`'s sha is an input to `corpus_id`, so there is no corpus_v3 identity until the file stops growing**, and `deps/measurements.json` is rewritten after every step, so a figure read from it mid-run is a timestamp and not a measurement — WR-101's defect one artifact along. Three readings in the paragraph above are now corrected by measurement. (a) **The zero-declaration sources were already repaired** by the redo pass — `existentialrules` 883 decls / 550 pairs, `foam` 450/356, `itree` 190/64, `coinductive` 43/24, `heaplang` 86/3 — and `sweep.json` shows them at 0 only because the redo ran outside the driver. (b) **The stale lock is a non-issue and "must be cleared" is wrong**: `SweepLock` (`tools/corpus/sweep_sources.py:732-776`) uses `fcntl.flock`, which the kernel releases when the holder dies; the pid line is advisory text and nothing compares it to a live process. Deleting the file is harmless and unnecessary. (c) **`env-names` costs ~200 s per source, not the ~7 s two docstrings claim** — that figure is the inner `dump_env_names` timer, started after the import; measured over v3d's 79 steps, median 208.5 s, max 744.9 s, mathlib 630.5 s. **READ BEFORE THE v3 BUILD: WR-101, WR-102, WR-103, and `plan/P10-corpus/AMENDMENT-2026-08-15.md`.** WR-103 was the binding one — `[S21]` bounded neither `shard.source_count` nor `shard.examples_per_source`, so a corpus built from the 48 sources that currently work went GREEN with nothing red. **THAT IS CLOSED: the amendment's item 1 was APPROVED and LANDED on 2026-08-15** as `source_accounting = true` (`config/gates.toml:3190`), with the producer at `scmd/data/cli.py:2404-2425` comparing `n_sources + |exclusions| == 79`; this cell called it "still awaiting the maintainer" for two days after it was committed. Landed with the amendment (2026-08-15): `env-names` now REFUSES a source whose name table holds no row from its own module tree and quarantines that table (GAP-M1-009 — the `#check Nat` probe was defeated by `b6626e8`'s own `import Lean`, and `leanbridge`/`flttest` were recorded `done` against tables containing none of themselves); `config/sources/v3-exclusions.json` makes the freeze's disposal prose machine-checked; and the **mathlib-free decision is taken** — admit the 9 proof sources (3,682 theorem/lemma), exclude `manual` and `tutorial` as documentation. Still owed at S21e: the deps sweep (**IN FLIGHT since 2026-08-17T18:59Z, 16 of 67**), bank-render the missing Batteries types (caveat 17 — **no v3 bank exists**; `corpus/hypo_v1/hypo.jsonl` is dated 2026-08-01 and its sha `46bef475…` is corpus_v2's pinned `hyp_bank_sha`, so the v3 render must go to a NEW directory or `[S20].v2_reverify_exit = 0` fails), cross-source Jaccard dedup (**the code is complete at `scmd/data/splits.py:675`; what is owed is running it on the real merge, and note the statement half has a zero-tolerance gate and NO resolution path**), the freeze at AMBIENT_VERSION 2, the `[S16]`/`[S18]`/`[S22]` re-pin, and the S21 report. **Two further pre-build obligations found 2026-08-18**: `Mathlib.Data.Prod.Basic` is ABSENT from `v3d/extract/records.jsonl` (mathlib wrote 8,168 of 8,169) though it is present in both `extract_v2` and `extract_v3`, and `_recover_init_crashes` — the fix GAP-M1-013 records as "LANDED at S21e" — is uncommitted in `scmd/lean/corpus.py`; and `config/sources/v3-exclusions.json` carries 12 exclusions in the working tree against **4 at HEAD**, while the build reads it at `scmd/data/cli.py:2183` and it is the identity's right-hand side, so it and `config/sources/v3-module-drops.json` (untracked) must be committed before the build. **Landed 2026-08-17**: caveat 25's pre-registered linglib pre-flight RAN and linglib is **ADMITTED** — within-source near-dup **0.040243** against the >0.05 bar that would have made it report-only (8.05× the 0.005 split gate, and the offenders are exactly the per-language boilerplate the caveat predicted: `Basque.Pronouns.has_all_persons` vs `Galician.Pronouns.has_all_persons` at Jaccard 1.0); nine sources moved into `config/sources/v3-exclusions.json` (eight `no_declarations`, measured by two independent instruments, plus `leanbridge` `unbuildable_library` at 2,216 `.lean` against 2 oleans), so the identity is now **67 of 79 must emit ≥ 1 example** and the remainder is a build-time verdict. **The yield rule is live, not a formality**: +48,209 examples are needed over corpus_v2, the new material is 78,711 pairs, so the required pairs→examples conversion is **0.613 with linglib and 0.827 without**, against batteries' realised **0.795** — linglib alone decides whether the freeze passes its own gate, which is why its repair was taken first. corpus_v3 stays a DIFFERENT TASK: every v2-keyed figure incomparable, R4's two completed arms included. |
| **P11** | [v3pilot](P11-v3pilot/) | runs | S22 | pilot-40M trained on the **frozen corpus_v3**, evaluated at **verified pass@32** on the mathlib-`fabf563a` eval pin — the first run under the post-R4 evaluation standard, and the measurement behind the decision's expectation that a larger corpus improves the method. | P10 (the S21e freeze — `[S22]` refuses an unfrozen `ambient_version_required`) | not started — **priority 1** of the 2026-08-11 decision; `[S22]`'s throughput rows are owed by the S21e freeze commit |
| **P12** | [rl](P12-rl/) | M9 `scmd.rl` | S23, S24 | The denoising strategy is **trainable against Lean's verifiable reward**: an env whose fixed policy reproduces `ConfidenceSampler` exactly (`env_parity_frac_min = 1.0`), a reward adapter that agrees with S3's gold oracle (1.0), a shallow-CNN policy baseline, and BOTH trainers — GRPO-style and GFN trajectory-balance — behind one interface; then S24's policy-only smoke finetune on the pilot checkpoint, its pass@32 delta pre-registered without a success bar. | P4, P5, P7 + the `s17-pilot40m-scmd` terminal checkpoint (S24's substrate) | **S23 GREEN** (2026-08-11 from node1, evidence 7b73a47504148a72: env parity 1.0 over the six-case committed battery, reward-oracle agreement 1.0 over 324 cases — 200 gold verified live, 124 ids-corrupted rejected, 76 term-mode excluded from the corrupted arm and counted; policy baseline 2,529 params, 12.06 ms/step CPU report-only) — **priority 2**; S23 was CPU work, concurrent with P11 (the S12 core split). S24 is next and needs the card at a P11 boundary |
| **P13** | [masking](P13-masking/) | M2 `scmd.data` · M4 `scmd.tok` | S25, S26 | Tactic-granular masking is **switchable and priced**: the shard carries the tactic spans S5 already aligned (GAP-M5-007's "one missing column"), `p_tac > 0` draws against real spans through the real `collate` path with `[S10]`'s atomicity bound re-measured over corpus spans, every frozen base tactic is a single token in **NEW artifact keys** (`ms16kt`/`ms32kt` — ms16k/ms32k stay byte-frozen so corpus_v1/v2, the S21c pilot and the s17 checkpoints keep re-deriving), and the `p_tac` value S22 adopts is a **measured decision** (three pre-registered one-epoch arms), not an inherited default — `noise.P_TAC = 0.5` is supported by no source. | P2 (S5's span alignment), P4 (S10, the consumer), P3 Track A (the S8b builder) — and the S25 M2 commits must **merge before P10's S21e freeze build** so corpus_v3 ships spans natively (`corpus_id` moves at the freeze anyway; the `Lt` rider slot) | **in flight** (2026-08-11) — **S26 GREEN** (`cc5e56161cbd0517`, node1: `tactic_single_frac` 83/83 on both twins through the pure path, ms16kt corpus roundtrip 1.0, the `[S5]`-hazard pair re-measured ABOVE its own bars — alignment 0.99723, separability 1.000000 — ms16k/ms32k byte-frozen, chars/token 3.8204 so the splice is ~free). S25: the mechanism is end-to-end and AUDITED on node1 against corpus_v2s (spans_exact 0.996833 over 303,422; zero boundary-in-occurrence, zero map errors; seeded re-derivation 1.0; `[S10]`'s bound 1.0 over the REAL collate path) with ONE red row — `v2_array_identity` as registered, GAP-M2-017 (filed as GAP-M2-016 on p13/masking; renumbered at the 2026-08-16 reconciliation — node1's lineage had taken M2-016 for the lexical admission bar): input evolution, proven by the same-inputs control at the refactor's parent reproducing the rebuild byte-for-byte. The p_tac smoke arms are running; the S25 report lands with them |
| **P14** | [tuning](P14-tuning/) | M5 · M3 · no gate | — | **Answer "which value" from THIS corpus.** No hyperparameter here has ever been chosen by a search: 14 of `A-provenance`'s 42 rows are contradicted, inconsistent or untested, `betas`/`eps` are unreachable from any config, and decoder dropout is specified at 0.1 and does not exist. Ranks on held-out loss at the `micro` tier, which **cannot gate** — `config/hosts/node1.toml` does not allow the tier. | **Stages 0–4: none** (laptop-only, does not contend with node1). Pilot-tier confirmation: P8's verdict | **in flight** (2026-08-19) — the block is GONE: `optim.schedule_total_steps` landed with this phase at the rebase, and `tools/sweep.py` sets it to the step budget on every arm, so an arm anneals over its own budget. **The first batch is `arch`, the DEPTH LADDER**, pre-registered at `tests/fixtures/arch_ladder_prereg.json` before any arm drew: four architectures at depth 5/7/14/20 matched on BODY parameters (6.740M–6.940M, 3.0% spread — matching on TOTAL would hand the deep narrow arm a larger body, because the fixed 16,384 vocabulary is a flat tax) with the encoder:decoder ratio held in [0.67, 0.75], plus **the control at seeds 0/1/2 so the batch measures its own noise floor**, which rule 2 needs and this project had never measured. Queue: `plan/queue/2026-08-19-laptop-arch-ladder.toml`, two nights. **The pre-flight earned its keep**: `micro_l20` OOMs at the config's shipped micro-batch 32 and both deep rungs refuse 16, so the micro-batch is per arm with the effective batch held at 64 — two of six arms would otherwise have died hours in. And the wall-clock column is a result: at near-iso-FLOPs (depth × d² = 462k vs 459k) `l20` costs **6.2×** the control per optimizer step, which is occupancy at head_dim 19, not arithmetic. `doc/training-retrospective.md` §5 |
| **P15** | [round](P15-round/) | runs · M7 `scmd.eval` | S37, S37c, S38, S38b, S38c | **Break the 30% landmark, or find out what actually stops it — with validation loss, success/failure case analysis and a synthesis, the three things every previous round omitted** (`eval_metric` had 0 rows across all 19 runs). `doc/ceiling-review-2026-09.md` already answered *why* 30%: it is a property of the population — pass@128 0.291383 on the pinned 200 is 53 ambient-trivial + 17 unwinnable + 130 informative — and on an honest held-out set the model ties the tactic battery (0.163704 against a 0.163333 floor), so the real number is the complement's **0.070565**. Scale is refuted a third time and the sampler branch is closed, which leaves corpus and config — and **every LR/warmup sweep ever run was invalid**, because `--steps` capped the run and not the cosine (every arm finished at ≥99.98% of peak LR). `optim.schedule_total_steps` is the repair and this is its first use outside the sweep driver. Ranks on **held-out complement pass@32**, always printed beside the ambient floor and the gold ceiling; pinned-200 is a continuity row and never the headline. **[S38] has emitted and is RETROSPECTIVE and says so** — its four gated rows bound the campaign's VALIDITY (arm count, a conflict-free verdict join, the draw floor `pass_at_k` refuses below) and not one bounds a result. §9's ablation suite had never run against a trained model (`GoldOnly.apply` was `return ex`; `ShardSource.from_host` took no ablation at all) and now has: `gold_only` 0.131918 against the headline's 0.070565, `deps_removed` 0.026631, both p ≈ 2e-07 paired. The |BASE| dose curve then separates the two things `gold_only` moves at once, and proving falls with the NUMBER of slots and is flat from 32 to 64 at **both** tiers — 3.08× the parameters does not move it, so it is geometry and not capacity. **[S37] has since emitted** (`screen.promoted_arms` 3: `ptraux`, `w2000b999`, `w40b999` — the latter
two are the same fix, `beta2: 0.95 → 0.999`, resolving a 50× `warmup`/`beta2` inconsistency shipped
since S9; `ptraux`'s large MRR gain was tested directly by `[S37c]` and came back inconclusive,
signs disagreeing across its two seeds). Four cards, one seed per card, every cross-arm draw on one
of them (GAP-M7-008); ws-rtx5080-bottom withdrawn by the maintainer 2026-09-08 after three unclean
crashes and zero completed arms, so the screen is three seeds rather than five and that is a
hardware loss reported as one. **The deliverable, `doc/round-2026-09-13.md`, is now written** —
read it for the synthesis; its own §6 is still owed: the beta2 correction is promoted on held-out
NELBO and has no confirmed pass@32 delta yet, and the 100-epoch confirmation campaign that would
supply one (seed-1 replicates, the corpus_v3 arms, the `K`-dose replication) is 54–92% complete and
has not progressed since 2026-09-24. |
| **P16** | [corpus-v5](P16-corpus-v5/) | M2 `scmd.data` · M1 `scmd.lean` | S40, S41, S42, S43, S43c, S43d, S43e, S43f, S43h | **The data-constrained regime ends.** `anthropics/fermats-last-theorem` is **12.36x mathlib's source volume** [m] 2026-09-11 (1,170,622,459 `.lean` bytes over 60,478 files against 94,723,694; the 2026-09-09 planning figures were tree-API FLOORS and are now measurements), Apache-2.0, and it is a **checkout not a port** at its own pin `v4.33.1` / mathlib `db584cd6`. An example carries its library, its pin, and the ambient theory of **its own module** — FLT narrows `A` per file with `attribute [-simp]`/`[-instance]` in 48.4% of `P2M/Sol` and 54.5% of `Theorems` [m], which nothing in the pipeline models. `AMBIENT_VERSION = 3`, computed at the call site; `eval_source_pin` MOVES (the one thing P10 deferred and named). | P10 (S21e freeze), P11 (S22 off the card) — **CPU/REPL only, so it runs CONCURRENTLY with P11's GPU pilot** | **in flight** (planned 2026-09-09 as P13/S25-S28, renumbered at the 2026-09-11 refold — see `P16-corpus-v5/gates.md`). Two forks decided by the maintainer on 2026-09-09: pin = **v4.33.1** (FLT as-committed; `openai/NavierStokesAndEuler` at v4.34.0-rc2 is DEFERRED), and corpus_v3 is **frozen AND its pilot runs first**. **`[S40]`–`[S43]` landed `a57b88e` 2026-09-11 13:12Z** ([S40] post-hoc, [S41] half, [S42]/[S43] genuine pre-registrations by timestamp). **`[S40]`: all eight rows pass** on node1 (emitted 2026-09-19 as `reports/S40-M6-dashboard.md`; the board carries its colour — WR-126). **S41 build half complete**: mathlib `db584cd6` from source 1,847 s; `Definitions` 1,691 s; `Theorems` IS the P2M build (every shim imports its solution — `6ac0e8c`), so the full build is one pass: **60,475/60,475 modules, 0 errors, 51,934 s** (`56af37d`); `.ilean` census exact — P2M 680,123 decls, Theorems 29,558, Definitions 30,033, `local_lemma_count` **650,612** (`40fec6f`). S41's audit rows (per-`lean_lib` parse fraction, elaborated subtractive-ambient and sorry counts, the helper arbiter) are NOT yet measured. **S42 extraction IN FLIGHT on GCP** (`v5x`, n2-highmem-80, skeleton REPL `c0e00824`, record-identical to stock on 39/39 comparable files): P2M **23,931 of 29,306 admitted modules** extracted by 2026-09-14 (all 22,932 light files that finished + the 1,000-file stratified heavy sample), 240,408 pairs, 255,627 deps rows, |deps| mean 6.35 with 56.8% of rows at 3+ premises; the maintainer's v7 round (the remaining 5,372 heavy files) failed to start on 2026-09-15 (zone stockout) and was **started 2026-09-19 23:26Z**. Definitions, Theorems and mathlib-at-`db584cd6` are not yet extracted; none of `[S42]`'s seven rows is computed; no gold control has run on FLT rows (WR-129: the eval entry points pass no `sources`). **WR-128** (MAJOR): the extraction artifact carries no run/binary/options marker. **S43 not started** — `ambient_version` 2-vs-3 is `open-2026-09-12`, the temporal cut and eval pin are per-source RULES with no value taken. Evidence: `doc/corpus-v5-{preflight,buildcost,variants}-2026-09-11.md`, `doc/corpus-v5-gcp-run-2026-09-13.md`, `doc/corpus-v5-gcp-run-2026-09-14-skeleton.md`, `WORK_REVIEW.md` eighteenth edition. **UPDATED 2026-09-20, and the three spans above that this replaces are kept because they are the record of what was known then:** the extraction COMPLETED (68,440 modules, 679,312 proof blocks, 711,200 dep rows), **`[S42]` is EMITTED GREEN** on every required row from an artifact (`181e2b512102a27c`), so *"none of `[S42]`'s seven rows is computed"* and *"S42 extraction IN FLIGHT"* are both superseded; **`[S41]` is EMITTED RED** on `flt.build_peak_rss_gb` alone (76.0 GB against 70.0, GAP-M1-017, minor); and S43 is no longer *"not started"* — `doc/corpus-v5-releases.md` records the maintainer's **rolling release** (v5a at the frozen constants, v5b at `8192 x 16384 x 256 x 208`), both of which have been built once and are being rebuilt with declaration provenance. What has NOT moved is the part that gates the freeze: **`ambient_version` 2-vs-3 is still `open-2026-09-12`** — so this cell's own *"`AMBIENT_VERSION = 3`, computed at the call site"* above states a DESIGN, not a decision taken, and `scmd/lean/ambient.py` still returns only 1 or 2 — the temporal cut and eval pin are still per-source rules with no value taken, and `near_dup_frac` 0.269 / cross-library 0.026 against a gated 0.005 have no freeze rule. Six open decisions: `doc/corpus-v5-handout-2026-09-20.md` §8. **`[S43c]` EMITTED GREEN 2026-09-28** (corpus_v5c, the premise-boundary repair: 697,393 rows, `corpus_id d8edcd7502f2560e`, `reports/S43c-M2-dataset.md`; the compliance suite recorded not judged by the maintainer's decision, GAP-M2-032..035 disclosed — `doc/corpus-v5-releases.md` v5c Phase 3). **`[S43d]` PRE-REGISTERED 2026-09-30** (corpus_v5d: a tokenizer-agnostic declaration database built in scmd-bench, and the first view of it built here; the bounds are the 2026-09-29 draft's, unmoved, committed after scmd-bench's pilot and probe runs measured the database's refusal rates on a sample — disclosed in the block). **`[S43e]` and `[S43f]` PRE-REGISTERED 2026-10-04.** These are corpus v5e: the view of the scmd-bench Phase B database, with the cst2k tokenizer, and the first v5e pilot's three D7 arms. The maintainer signed both in session, before the view was measured and before any arm launched. The drafts are `doc/v5e-S43e-draft-2026-10-04.md` and `doc/v5e-S43f-draft-2026-10-04.md`, and the changes made at signing are recorded in each block. |

### Dependency graph

```
P0 harness ─┬──────────────────────────────────────────────────────────────────► every phase
            │   frozen schemas · tiers + attestation · scoreboard · host config
            │
            └─► P1 lean ─┬─► corpus_mini + verbatim infotree JSON ──► P2 P3 P4 P7
                         │      (the edge that decouples every downstream test from live Lean)
                         ├─► TacticSpan, stmt_canonical, DepResolution ──► P2 P3
                         ├─► ReplPool, verify, EnvCache ─────────────────────► P7
                         │
                         └─► P2 tokenizer ─┬─► encode, align_spans, align_deps ──► P3
                                           ├─► V, special ids, out_dim = V+K ────► P4
                                           └─► decode, render_proof ────────────► P7
                                                     │
                              P3 Track A ◄───────────┘
                              (S8b corpus_v2 — Lean-free)
                                  │  ├─► batch_golden.npz ─────────────────────► P4
                                  │  └─► ScmdDataset, collate, set_epoch ──────► P5
                                  ▼
                              P4 model ─┬─► SCMD, objectives, n_params ────────► P5
                                        └─► samplers, RepairLoop ──────────────► P7
                                  │
                              P5 train ─┬─► metric store, ckpt_tiny ──────► P6 P7
                                  │
                              P6 report ◄── GateReport ◄── P7 eval
                                                              │
                                        ══ P8  R4 KILL GATE ══╡   (RETIRED 2026-08-11 —
                                                              ▼    executive decision)
                                                          P9 main  (priority 3, after P11
                                                              ▲     on the card)
   The 2026-08-11 re-cut:                                     │
       P10 corpus_v3 (S21d/S21e freeze) ─► P11 v3pilot ───────┘
                                              (priority 1 — pass@32 headline)
       P4/P5/P7 + pilot checkpoint ─► P12 rl (S23 CPU-concurrent; S24 smoke on the card)

   The 2026-09-09 re-cut (FLT), renumbered at the 2026-09-11 refold:
       P10 (S21e) ─► P11 v3pilot [GPU] ────────────────────────────┐
                └─► P16 corpus_v5 [CPU/REPL, CONCURRENT] ─► P17 v5pilot [GPU]
                        S40 toolchain ─► S41 FLT ─► S42 extract ─► S43 freeze
       The GPU and the CPU tracks do not contend, which is why "run the v3 pilot
       first" costs ~1.5 GPU-days and almost no calendar.
                                              (priority 2 — trainable denoising policy)
       P2/P3/P4 ─► P13 masking (S25 spans + S26 ms16kt) ─► merges BEFORE the S21e freeze,
                                              so P11's corpus_v3 ships tactic spans natively

   P3 Track B (concurrent with Track A's GPU runs — CPU/REPL work):
       scope decision ─► substrate fork ─► paraphrase.py + finetune corpus ─► post-P9 finetuning
                                        └─► P7 S15's substrate-appropriate verify layer (deferred)
```

P6's tests need only `METRIC_SCHEMA = 1` and a fixture sqlite, so it is the one phase buildable any
time after P0. Under strict staging it is still built in DAG order, and that is deliberate: the
value of strict order is that a green phase means its predecessors were green when it ran.

---

## The 2026-08-11 executive decision — R4 retired, method-first

**The decision, in the maintainer's own five points.** (1) The pass@256 saturation POC already
validates what R4 was asking, from the project-leader viewpoint: it shows **diversity** — SCMD's
pass@k curve saturates more slowly than the matched AR arm's — and targets solved by SCMD that no
zero-parameter tactic reaches are a key result (`doc/pass256-audit.md`: pass@128 0.215044 shipped /
0.291383 screened variant; 24 of the 147 ambient-hard targets). (2) Obtaining such results at 40M
was unexpected. (3) A larger corpus is expected to bring significant improvement. (4) A larger
model is expected to handle more sophisticated proofs. (5) The sampler is very naive, and
lightweight improvements plus sampler-aware training and RL/GFN finetuning of the denoising
strategy are available because Lean provides a **verifiable reward**.

**What was decided.** Spending ~46.5 h of GPU on the pre-registered pass@1 verdict campaign for a
result already in hand does not make sense; the priority is pushing the method out. **R4 is
RETIRED AS MIS-SPECIFIED** — the wording is deliberate: the gate's single-success pass@1 headline
mismeasures a diversity method, and the 2026-08-09 decision that verified pass@32+ is the ranking
key had already moved the project's evaluation standard off pass@1. The authority record is the
retirement block above `[S17]` in `config/gates.toml` (pre-registration table row 16), and it
carries the two disclosures this plan repeats wherever the retirement is quoted: **R4 did not
PASS** (the protocol never ran, and the only paired evidence — AR 0.18125 vs SCMD 0.10750 at
200×4, p = 0.0347 — reads against SCMD on the gate's own metric), and retiring a gate after
watching its metric read the other way is the move WR-20 refuses, taken here as an executive
decision with the adverse evidence recorded beside it. The verdict campaign was cancelled
mid-flight on node1 (all 15 jobs terminal `cancelled` in the queue log); the six `gate.*`
producers stay in the tree, so the protocol remains runnable by a later decision. **WR-83 is
withdrawn the same day** — risk accepted, the dated line beside `[S18.thresholds]`.

**The three priorities** (a fourth was added 2026-09-09 — see the FLT section below).

1. **Pilot training on corpus_v3** — P10 finishes S21d/S21e (the 77-source sweep, the bank
   render, the freeze at `AMBIENT_VERSION = 2`), then the v3 pilot phase trains pilot-40M on the
   frozen shard, evaluated at verified pass@32 on the mathlib-`fabf563a` eval pin. The S19
   projection over all 78 admitted sources is a **+68.9% declaration floor** over mathlib alone;
   the realised two-source pilot shard is 192,272 examples until S21e's bank join repairs the
   widened-boundary drop (P10 caveat 17). **The declaration floor is not a corpus multiplier** — it
   counts lexical heads against a mathlib audited at a revision the corpus does not build from, and
   nothing built on it subtracts cross-source dedup. The example-count projections are **×1.41 to
   ×1.64** (`P10-corpus/objective.md`), and since 2026-08-11 a shard below **×1.25** REFUSES the
   freeze (`[S21.thresholds].yield_refuse_below`, pre-registration row 17) rather than proceeding
   quietly — so priority 1 cannot start on a corpus that did not grow.
2. **An RL/GFN module** — a new module that finetunes the denoising strategy against Lean's
   verifiable reward. Environment: observable = per-position logits/probabilities; action = which
   token to demask/remask. It must support a simple trainable denoising policy (a shallow CNN on
   logits with max-pooling) and both a GRPO-style group-relative trainer and a GFN
   trajectory-balance trainer, for the policy alone (frozen model) or the whole model. CPU-side
   build, concurrent with the GPU runs.
3. **Main training on corpus_v2** — S18/P9 as specified, authorised by this decision in place of
   the retired gate, sequenced after priority 1 on the one card.
4. **corpus_v5 / FLT** — added **2026-09-09** on the maintainer's reading that
   `anthropics/fermats-last-theorem`'s mathlib-dwarfing source volume makes it unavoidable and
   that the cost is CPU, not GPU and not tokens. P16 builds the corpus; P17 trains on it. It slots
   in as a *concurrent* track rather than displacing 1-3: **all of P16 is CPU/REPL and P11 holds
   the card**, so priority 1 keeps the GPU and priority 4 keeps the cores. See
   `plan/P16-corpus-v5/` — objective, caveats, gates, grounding.

### The FLT re-cut, 2026-09-09 — and what the checkout said when it was measured

**Two forks, put with their costs and decided by the maintainer.** (1) The pin is **v4.33.1** /
mathlib `db584cd6`, FLT's own, so FLT is a *checkout, not a port* — `[S19.thresholds]`'s rule
applied to a repo that was never in Reservoir's cohort because it did not exist. `v4.34.0-rc2`
(taking `openai/NavierStokesAndEuler` as-committed and porting FLT forward) and staying at v4.31
(porting FLT back) were both refused, and the refusals are recorded in
`plan/P16-corpus-v5/objective.md`. (2) corpus_v3 is **frozen and its pilot runs first** — S21e
closes P10 honestly rather than leaving S21 an orphan stage, and S22 is the last measurement taken
on the v4.31 pin.

**What is NOT claimed.** corpus_v5 is not a response to R4 — the pilot pair still reads against
SCMD (AR 0.18125 vs 0.10750, McNemar p = 0.0347) with both arms under a 0.2650 zero-parameter
ambient floor. And an order of magnitude more data does not test **C2**; it *retires the premise
C2 was an argument about*, because R_D\* ≈ 513 is a statement about a data-constrained regime and
FLT's volume is not one. Say that in the report rather than reporting a better number quietly.
Separately: 29,511 of these proofs are one model's output in 11 days, so "an AI prover trained on
another AI's proofs" is a distinct methodological claim and belongs in the first paragraph
(`caveats.md` §9).

**What the refold of 2026-09-11 changed.** The phase was drafted against a tree at `3616c91` as
P13 / S25-S28; on the live trunk `plan/P13-masking/`, `plan/P14-tuning/` and `[S25]`...`[S28]` all
exist, so it is renumbered **P16 / S40-S43** (P17's pilot at S44) and the two stage regexes that
capped at 39 by construction — `.githooks/commit-msg` and `_S` in `tests/unit/test_plan_tree.py` —
are widened to two digits in the same commits. Four planning claims moved when the checkout was
measured on node1, and each is amended in place with the sentence it corrects kept beside it:
`cache get` does **not** serve mathlib here because FLT's own two pins disagree (its
`lean-toolchain` says v4.33.1, its mathlib `db584cd6` is a v4.33.0 mathlib); the "presented set
delimited for free by the imports" asset holds for **5,491** of 29,511 `P2M/Sol` files rather than
all of them, because 76.4% `import Mathlib`; the subtractive ambient is **half the corpus**
(48.4% / 54.5%) rather than a corner case; and `p2m_open` is in 31.1% of Sol files while
`import P2M.Util` is in 100%. Evidence: `doc/corpus-v5-preflight-2026-09-11.md`.

**What did not move.** Zero numeric thresholds; no `[m]` figure; no gate key added or removed.
The moving parts are prose, one refusal clause (`[S18].do_not_proceed_if`), and the plan tree
itself — which is why this section exists in the same commit as the gates.toml record.

## The 2026-08-02 reorganisation — pretraining first

**Why the plan was re-cut.** The substrate question did not converge — it deepened. GAP-M2-008
fired the fork (hypothesis-style loses ~93% of targets to universe rigidity), the minted-globals
candidate dissolved the rigidity at probe scale — and then S7c measured the question the gap's own
sample could not ask, because that sample carried **no distractor slots**: an instance is verified
in the target's **header env** while the bank renders in **root `import Mathlib` scope**, and a
premise outside the target's import closure is simply not nameable there. Per-tier resolvability
(node1, 5,000 targets, `[m]`): gold ~0.99 on both substrates, `retrieval_hard` 0.65/0.74,
`random` 0.18/0.27 — P(all 64 slots usable) **2.4e-13** minted, **7.9e-10** hypothesis. Neither
escape route survives its own measurement: verify-under-`import Mathlib` is dead three ways
(statements elaborate in root scope at ~2.5%; 24.2% of corpus theorems are `@[simp]`, so `by simp`
closes them name-free and corrupts R4), and the in-closure filtered draw clears the pre-registered
`slot_closure_per_example_usable_frac_min = 0.99` on **neither** substrate — minted_full 0.947006,
hypothesis_full 0.952118, full-population `[m]` node1 — while collapsing the realised mixture to
0.146/0.244/0.610 against the 0.65/0.25/0.10 endpoint. Authority: `config/gates.toml` `[S7c]`,
`tests/fixtures/slot_closure.json`, commits `d08a6f1`…`b35244c`.

**The observation the re-cut rests on: every decision that keeps failing gates *verification*, not
*pretraining*.** Pretraining consumes Lean statements as text — the shard, the tokenizer, the
assembler. It never elaborates anything, so slot scope, substrate, and paraphrase soundness cannot
block it; they bind the corpus the *verifier* must accept, which is the eval + finetuning corpus.
And the R4 comparison itself is measurable without the fork: emitted proofs verify in each
target's **true prefix environment** through S3's two-stage verifier, whose gold-proof oracle is
already 1.000 — the substrate question was about making admissibility structural and paraphrase
sound, and GAP-M2-009 already withdrew the structural-admissibility claim. So the kill gate runs
on the pretraining substrate, and the fork gates the *finetuning* corpus and the
deployment-realism arm (R12/R15), not the project.

### Track A — pretraining. The critical path, Lean-free after S8b's gates are pre-registered.

1. **S8b — pretraining corpus freeze** (`corpus_v2`). The S6/S8 re-entry executed now, minus
   everything that waits on the fork: the 3-tier mixture schema major bump, **randomised slot
   names** (the decided default; legality probes committed), the position-impossible dep filter
   (S7c found 958 self-citing targets + 135 below-target cites shipping as slots), and the
   GAP-M2-001 bank join decided by the `under_lp` gate on the mixed population. Slot text stays
   **SOURCE-rendered**; draws stay **unfiltered** (the byte-stable default path — the in-closure
   filter belongs to Track B). Detail: `P3-dataset/objective.md` §S8b.
2. **P4 model** (S9, S10) — entry criterion now decided against `corpus_v2` at the `Lp` S8b
   resolves; §5.4 re-pinned there. See `P4-model/objective.md`.
3. **P5 train** (S11, S12), then **P6 report** (S13).
4. **The pretraining runs**: pilot-40M **and the matched AR arm**, both on `corpus_v2`, multi-day
   on node1. They start when P5 is green — **not** when P7 is; the probe-eval protocol joins the
   run when P7 lands (it samples every 10 epochs, so days of lag cost little, and the cost is
   accepted and recorded).

### Track B — the Lean side, concurrent with Track A's GPU runs.

CPU/REPL work; S12's core split (trainer 0–3, REPL pool 16–31, `MemoryHigh=32G`) was designed for
exactly this coexistence on node1.

1. **The maintainer's scope decision, then the substrate fork** — unchanged in substance, no
   longer on the critical path. Live options and their measured state: `P3-dataset/objective.md`
   §S7b/§S7c. `paraphrase.py` stays unwritten until both are taken.
2. **P7 eval** — S14 (estimator, diagnostics) is pure Python and buildable any time after P0.
   S15's harness lands in two layers: the **R4 layer** (verify on the pretraining substrate via
   S3's verifier, pointer-decode to real names) blocks P8 and needs no fork; the
   **substrate-appropriate layer** (rewritten targets, minted preludes or binder lists) waits on
   Track B's decisions and is *not* an R4 precondition.
3. **The finetuning corpus** (paraphrase tier, decided substrate, in-closure or synthesized-header
   scope) — feeds the post-P9 Lean-reward finetuning step, and is where
   `slot_closure_per_example_usable_frac_min = 0.99` must finally be cleared.

### What the re-cut costs, priced rather than hidden

- **The pretraining slot surface may differ from the eventual finetuning surface** (SOURCE
  signatures vs a decided substrate's renderings, ~2.28× longer). That is a distribution shift
  finetuning exists to absorb, and the bank join at S8b narrows it — but it is a real risk and it
  is recorded here, not discovered later.
- **Early probe-evals may be missed** if P7 lands after the pilot run starts. Accepted: the run's
  durable record is the metric store, and pass@k on any epoch's EMA checkpoint is recomputable.
- **C2's repetition argument must stay clean**: whether randomised names re-draw per epoch changes
  what "repeated data" means, so S8b decides that knob explicitly (recommendation: fixed per
  example) and records it.

**The R4 gate at P8 still kills the project.** Nothing in this re-cut weakens it: the comparison
is paired, pre-registered, and runs on the same corpus both arms trained on. Every Track A phase
is a precondition for making that comparison mean something — that is what the order buys.

---

## Conventions that bind every phase

These are enforced by hooks and tests, not by discipline. Each is stated once here rather than
repeated in ten phase documents.

**One commit per stage**, carrying `Plan item:`, `Tests:`, `Host:`, `Report:` trailers.
`.githooks/commit-msg` checks the report path exists in the index and verifies `Host:` against
`hostname` — you cannot commit `Host: node1` from the laptop.

**Reports are generated, never written.** `make report STAGE=S1 MODULE=M1` runs the suite itself;
no code path writes a report from anything but a live pytest session. `tools/scoreboard.py verify`
re-derives every committed report and runs in `pre-commit`.

**Tiers, not skips.** `SCMD_TIERS` selects. An unselected tier is *deselected at collection* and
recorded as `not_run(tier-not-selected)`; a **selected** tier whose dependency is missing is a
**session error**. The standard `skipif(not shutil.which(...))` idiom is exactly wrong here — it
makes the suite green on a machine that can test nothing, and green is what gets committed.

| tier | marker | needs | budget | runs on |
|---|---|---|---|---|
| unit | *(unmarked)* | stdlib + torch CPU | < 90 s | both hosts |
| cpu | `cpu_int` | committed fixtures | < 5 min | both |
| lean | `lean` | REPL @`0cc6026` + built mathlib | < 12 min | both |
| gpu / gpu24 | `gpu`, `gpu24` | CUDA; `gpu` fits 16 GB | < 8 min | laptop / node1 |
| measure | `measure` | full corpus or long GPU | unbounded | either host, attested |

**`xfail(strict=True)` with a GAP id is the only way to record a known gap** — fixing it turns the
suite red, which forces the report update.

**Fixtures are never regenerated as a side effect of anything.** `make fixtures-review` refuses to
write without `--accept "<reason>"`, which appends to `fixtures/CHANGELOG.md`.

**A gate is not moved to fit a result.** Moving one needs a commit that says why, and `gates.toml`
discloses it as a `DEVIATION` block that `SCOREBOARD.md` counts in its `dev` column.

---

## Where you are, and where node1 is

You are almost certainly on the laptop `hyperlolipop` (RTX 4090 *Laptop*, 16 GB VRAM, 45 GB RAM, no
`/data`). node1 is remote at `ssh node1` (i9-14900K / 94 GB / RTX 4090 24 GB). The laptop **can**
run the Lean tier; it **cannot** carry a throughput, MFU or peak-VRAM claim — those are the `gpu24`
tier and the gate refuses an attestation from a card under 23 GB. `origin` is a bare repo on node1
at `/data/git/LeanDLLM.git`, so a multi-day run records its own results with no network. Run
`make doctor` first when anything looks wrong; an unknown host is a hard error by design.

---

## Frozen at S0

`V ∈ {16384, 32768}` · `K_MAX = 64` · `D_MAX = 208` · `Lt = 128` · `Ly = 384` ·
`Lp` **not frozen** *(32 at S0; 64 committed at S6; resolved for the pretraining corpus at S8b by
the `under_lp` gate on the mixed population, then re-pinned into §5.4 at P4's entry; the 128 /
8,320-tokens-per-example question belongs to Track B's finetuning corpus, not to pretraining)* ·
specials `PAD=0 MASK=1 TARGET=2 BASE=3 PREMISE=4 PROOF=5 EOS=6 UNK=7` ·
`PINNED_MATHLIB_REV = fabf563a…` · `PINNED_LEAN_TOOLCHAIN = leanprover/lean4:v4.31.0` ·
`PINNED_REPL_COMMIT = 0cc6026` · `AMBIENT_VERSION = 1` · dashboard port `8787` ·
`SHARD/METRIC/CKPT/CONFIG_SCHEMA = 1`.

Versioning is enforced by tests: **additive-only** within a major, **readers refuse unknown
majors** with no best-effort path, and **content-addressed identity everywhere** (`tokenizer_id`,
`corpus_id`, `config_hash`, `shard_manifest_sha`, `git_sha`, `git_dirty` in every checkpoint and
every run row) — which is what makes "the AR baseline saw the same data" checkable rather than
promised. §9's whole argument rests on it.

---

## The three claims, and the gate

- **C1** — with `BASE` given and sufficient, proving becomes *selection and arrangement over a
  finite presented set*, the regime where discrete diffusion beats autoregression.
- **C2** — masked diffusion tolerates ~100 epochs of repeated data (R_D\* ≈ 513) where AR saturates
  far sooner, so the same 31.6M-token corpus supports a much larger diffusion model.
- **C3** — masked diffusion makes *localised*, verifier-guided proof repair native rather than
  bolted on.

**R4 killed nothing, and it no longer can: it was RETIRED AS MIS-SPECIFIED on 2026-08-11** by
executive decision. The sentence this paragraph carried since S0 — do not start the main run until
pilot-40M beats a matched autoregressive baseline on verified pass@1 — is kept above as history;
the maintainer's reading is that single-success pass@1 mismeasures a diversity method, and the
project's evaluation standard is **verified pass@32+** (executive decision 2026-08-09). The full
record, including the adverse paired evidence and the falsifiability answer, is the retirement
block above `[S17]` in `config/gates.toml`; the re-cut priorities are in
[the 2026-08-11 decision section](#the-2026-08-11-executive-decision--r4-retired-method-first).

---

## Provenance

This tree supersedes the single-document plan at
`~/.claude/plans/read-the-whitepaper-design-warm-micali.md`, which is kept unmodified as the
historical record — it is what the first six editions of `WORK_REVIEW.md` audited against, and
rewriting it would invalidate those findings. Where the two disagree, **this tree is current** and
the divergence should be recorded rather than silently resolved.

Related, and not superseded by anything here:

- `reports/SCOREBOARD.md` — computed state, authoritative.
- `WORK_REVIEW.md` — the audit of built work against the plan. **Sixteenth edition, 2026-08-18 10:48
  UTC at `bf555dd`, reconciled at `973d93c` 2026-08-19: 117 findings, **39 open**, none BLOCKER.** The 43 commits since the
  fifteenth edition. **If you are running or reading S27/S28/S29, read WR-115 first**:
  `[S29].do_not_proceed_if` cites a green that no report computes. Its sibling **WR-114 is CLOSED**
  (`79b356d` + `e4c8b90`) — HEAD was RED on three committed guards from `ae8a29c`, which wrote the
  bold span *"[S27] EMITTED GREEN"* into this file against a stage `SCOREBOARD.md` carries no row
  for, until the repairs were committed four hours later; `s29-main150m` still records the red HEAD
  with `git_dirty = 0`.
  **`make report-S27` is owed before its result is quoted.** The 26 rows themselves all pass in `$data_root`, and the correction they
  gate is working: `ptr_frac_gold` reads **0.005481** where s18 read **0.0**. **If you are executing
  P10/S21**, WR-101 still binds; **WR-102 and WR-117 are CLOSED** — WR-102 by `27e5efb`, which
  drops `import Mathlib` per-source and names all 11 mathlib-less workspaces in place.
  **The fifteenth edition's note follows.** **Fifteenth edition, 2026-08-14 08:20
  UTC at `bc1f02a`: 107 findings, 36 open, none BLOCKER.** A trust pass over the fourteenth edition
  plus the first audit of `9bcd8b6`. **If you are executing P10/S21, read WR-101, WR-102 and WR-103
  before the v3 build**: `9bcd8b6`'s *"cohort 14 of 79, filesystem-verifiable without Lean"* is a
  snapshot of mutable filesystem state (10 at 08:07, 8 at 08:20) and the empty-environment class is
  **27 of the 75 swept sources**, of which the filesystem check sees 10 — the other 17 have a built
  root `.olean`, and for **11** of them the workspace holds **no mathlib at all**, so the import that
  did not resolve is `Mathlib` and not the module the diagnostic blames. `[S21]` pins no relation
  between the frozen 79 sources and `shard.source_count`, and the freeze's own verification
  (`selfcheck`) is a directory-existence test, so a corpus built from the 48 sources that currently
  work would go green with nothing red. Also new: **WR-105** — the two `gpu24` commands WR-64/WR-65
  call "one command from discharged" were run 2026-08-12 and both failed, on an interpreter whose
  torch comes from the orphaned `~/.local` user-site tree, recorded nowhere. **WR-100 closed**
  (`bc1f02a` corrected 3,551 → 3,511 and withdrew the 37.2% headline in all four loci). The
  thirteenth edition's line follows.
  **Thirteenth edition, 2026-08-09 at
  `ff4008b`: 87 findings, 20 open, ONE BLOCKER** (the twelfth edition, at `b38bf58`, was found
  complete but unpublished and is committed byte-identical at `0daa5c9`; the thirteenth re-verified
  all fifteen of its open findings — every one reproduces). **Read WR-79 first, then WR-83, WR-71
  and WR-80, before reading anything R4 produces — or committing the main run.** **WR-83** (MAJOR,
  new): `CLAUDE.md`'s DIAGNOSE FIRST list (Memtest86+, DRAM downclock, PSU check) was executed
  nowhere and no decision to skip it is recorded, while the AR arm's 34.6 h ran on the undiagnosed
  box — and P9's 3.96-day main run is next on it. (WR-83 CLOSED at the fourteenth edition: the
  maintainer's recorded risk-acceptance sits beside `[S18.thresholds]`, dated before the launch; the
  diagnostics were still never run, and that residual is WR-93.) **WR-79 (was BLOCKER, re-scoped
  MAJOR at the fourteenth edition, 2026-08-14)**: `[S17]`'s six `required_measurements` have no
  implementation and the absence is held only by prose — no gap-ledger entry, no `xfail(strict)`, and
  the guard named for the job checks only that the keys are dotted strings. The rows now have
  producers and the obligation is void under R4's retirement, so it no longer blocks; **its durable
  half recurred as WR-91**, where `[S22]` — priority 1 — declares two `eval.*` rows with zero
  producers. **WR-71**: the
  pre-registration guard on the R4 comparison cannot fire on node1 (`finished_at` is never written,
  so both `finished_at is not None` checks pass vacuously) and both arms ran `is_gate = 0`.
  **WR-80**: `CLAUDE.md` and `HANDOFF.md` still do not record that the AR arm finished and won by
  7.375 pp (the third limb — the P8 cell below — closed 2026-08-09 when the cell was corrected;
  the cell now carries the result with both qualifications). **WR-70** also stands: the two decisions this tree keys to S16 did not land,
  with the escalation clause written for that case unexercised. *(The eleventh edition's line here
  read "78 findings, 16 open" against that edition's own table of 11 open; the count is re-derived
  from the table this time.)* The tenth edition's line follows.
  **Tenth edition, 2026-08-04 at `631452d`: 69 findings, 7 open, none BLOCKER.** It audits the adopted stack, and its
  documentation findings were acted on the same day — this tree's figures now answer to
  `config/gates.toml`. **Read WR-63…WR-66
  before P8**: `make s9-measure` no longer re-derives `[S9]`'s four throughput rows (it passes
  neither perf flag), the invariance suite and `train.resume_bitwise` have never been taken under the
  configuration that now ships although `[S9.thresholds]` pre-registered both, and `[S16]`'s VRAM row
  is still the micro-32 bound although the micro-16 measurement its own block promised would tighten
  it now exists at 10.485 GB. **WR-67 was this tree's and is CLOSED**: `plan/P8-gate/objective.md` now
  reads 63.57 ± 15% and 11.533 GB, `plan/P9-main/objective.md` 22.13 ± 10% and 13.870, and eight
  documents restate the adopted-stack calendars. **WR-69 is the durable half and is open** — nothing
  yet checks a plan document's restated threshold against `config/gates.toml`, which is how this
  class recurred three times. **The ninth edition's entry follows.** **Ninth edition, 2026-08-03 at
  `d273b3d`: 59 findings, 10 open.** Nothing filed BLOCKER, but **`[S15]`'s `do_not_proceed_if` has
  fired** and P8 is stopped on it. **Read WR-58 before touching P7 or P8**: S15's three failing gold
  proofs are GAP-M4-001's three named residuals, on the same 200-target fixture S3 scores 1.000 on,
  and the 0.985 `eval.gold_oracle_pass1` read at that edition is the same 197/200 the S5 report
  committed as a report-only `pass`. Both rows now read 1.000000 — see the update below.
  **Updated 2026-08-03 by the unblocking pass. Standing: 59 findings, 52 closed, 7 open.** WR-53,
  WR-54 and WR-59 are closed — `[S16]`/`[S18]` re-pinned against P4, the `dev` column fixed, and
  §5.4 plus this tree restated (note the collision: "2.39 days / 41.9 epochs/day" was **main's** at
  `Lp = 32` and is the **pilot's** at 80). WR-58 is narrowed and **its own mechanism reading is
  corrected on two of three** — the three failures are three different mechanisms in two modules,
  and the offsets pass closes only one; `plan/P7-eval/gates.md` carries the table and
  `references/lean/notes/syntax-and-parsing.md` the derivation with two new probes. S8b's two RED
  rows now have pre-registered rules (`[S8b]` §1b) and a §7.1 amendment behind them; see
  `references/lean/notes/library-structure.md`. Still open: WR-48, WR-50, WR-51, WR-55, WR-56,
  WR-57 and the narrowed WR-58.
- `config/gates.toml` — pre-registered thresholds, authoritative.
- `CLAUDE.md` — the operating brief: environment, repo map, enforced rules.
- `whitepaper.md` (v1.1 → v1.2) — the spec every tolerance derives from.
- `references/INDEX.md`, `references/lean/INDEX.md`, `references/SOLUTIONS.md` — read before
  searching for a library or rediscovering a Lean fact.
