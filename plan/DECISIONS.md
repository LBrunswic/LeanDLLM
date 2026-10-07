# DECISIONS — the precedent ledger and the board docket

**What this file is.** Every decision this project has taken that a later session would otherwise
re-ask, and every open question waiting on the maintainer. One row per decision. It is the first
place `/board-secretary` looks before putting anything to the board, and the place every ruling is
recorded after.

**What this file is not.** It is not an authority on anything but *who decided what, when*.
`plan/plan.md`'s authority table still binds: thresholds are `config/gates.toml`, status is
`reports/SCOREBOARD.md`, `[m]` figures are `reports/*.json`, gap state is `reports/gaps/*.json`.
A row here **points** at the record; it never restates a threshold or a measurement.

**Rules.**

1. **Append-only. Rows are kept, never deleted, and `BD-0NN` ids are never reused** — a decision
   that was reversed is more useful than one that vanished. Reversal is a new row that names the old.
2. **Every standing row carries what it does NOT settle.** This is the field that stops a real
   ruling being stretched past what the maintainer actually said (GAP-M7-008 was stretched into a
   fleet rule and withdrawn; `856e3a4`).
3. **Every row is anchored** — `file:line`, a commit, or, when the ruling was made in chat or in a
   Claude doc and never reached the repo, `off-repo: <where>` plus the quote. An unanchored row is
   hearsay and `board.py check` fails it.
4. **The maintainer's words are quoted, not paraphrased**, wherever they exist.
5. **A worker-settled question is recorded too** (§3). The point of the lane is that nobody asks it
   again; that only works if the reasoning is written down with the principle it used.
6. **Silence is not a decision.** An unanswered board item stays in §2 or moves to §4; it never
   becomes a ruling by having been asked.

State vocabulary: `standing` · `narrowed <date>` · `superseded by BD-0NN` · `withdrawn <date>`.

Intent tests (why a question is the board's, §2's own column): `objective` · `spend` ·
`foreclosure` · `scope` · `rule-change` · `claim` · `precedent-conflict`. See
`.claude/skills/board-secretary/SKILL.md` §2.

---

## 1. Standing decisions

**Bootstrapped 2026-10-07** by the first `/board-secretary` pass, from the dated maintainer-voice
passages in this tree at `9864417`. It is a seed, not a census: rulings recorded only in a session
transcript are absent until someone adds them, and §1's own gap is that nobody knows how many there
are. Add a row the moment a ruling is made, not at the end of a campaign.

| id | date | decision | scope — what it binds | what it does NOT settle | authority | state |
|---|---|---|---|---|---|---|
| BD-001 | 2026-08-09 | **Verified pass@32+ is the project's ranking key**, not pass@1 | every evaluation that ranks arms or reports a headline | it does not retire pass@1 as a *reported* figure, and it sets no threshold | `config/gates.toml:2607`; `plan/plan.md:437` | standing |
| BD-002 | 2026-08-11 | **R4 retired as mis-specified** — a single-success pass@1 headline mismeasures a diversity method; the priority order becomes (1) corpus_v3 pilot, (2) RL/GFN denoising policy, (3) main-150M | the kill gate no longer stops the main run; `[S18]` is authorised as priority 3 | it does **not** claim R4 passed. The only paired evidence reads against SCMD (AR 0.18125 vs 0.10750 at 200x4, p = 0.0347) and the pre-registered protocol never ran | the retirement block above `[S17]` in `config/gates.toml` (pre-registration row 16); `plan/plan.md:184` | standing |
| BD-003 | 2026-08-11 | **Both trainers from day one** for the RL/GFN module | P12's interface design | nothing about which policy is adopted | `plan/P12-rl/objective.md:79` | standing |
| BD-004 | 2026-08-11 | **WR-83's DIAGNOSE-FIRST list withdrawn on its diagnosis half — risk accepted** | the GPU campaigns that ran on the undiagnosed box | the Q-Code 52 POST memory-init limb and the AC-cut requirement are still owed; the connector finding of 2026-08-24 does not cover them | `config/gates.toml:2901`; `plan/TO-PLAN.md:339` | narrowed 2026-09-06 |
| BD-005 | 2026-08-12 | **`[S18]`'s sequencing limb reversed** — the main run may start while the corpus_v3 freeze is building, because the freeze is CPU/REPL work and does not contend for the card | that one launch | it does not make GPU and CPU work non-contending in general | `config/gates.toml:2890` (pre-registration row 18) | standing |
| BD-006 | 2026-08-22 | **Drop linglib** from the corpus sources | the S32 pre-registration's base, amended the same day | nothing about the other 65 libraries | `doc/S32-prereg-DRAFT-2026-08-22.md:125` | standing |
| BD-007 | 2026-09-19 | **SCMD quality is the target; the autoregressive comparison is deferred** | campaign priority; NEG-1 is the headline, NEG-2 is built-and-deferred | it does not withdraw the AR arm, and a deferral is not a veto | `doc/negation-restart.md:12`; `plan/EXPERIMENTS.md:140` | standing |
| BD-008 | 2026-09-19 | **X-035 deferred** — "I am interested mostly in …" | that row's place in the queue | the row stays `CODE READY`; re-confirm rather than treating it as withdrawn | `plan/EXPERIMENTS.md:160` | standing |
| BD-009 | 2026-09-20 | **The corpus_v5 release is a SERIES, not a single freeze** | how P16 ships: v5a, v5b, … each with its own constants | it does not say which variant is the training corpus | `plan/P16-corpus-v5/objective.md:117`; `doc/corpus-v5-releases.md` | standing |
| BD-010 | 2026-09-21 | **`ws-rtx5080-bottom` retired from the schedule** — "Bottom should not be used anymore, jiaming takes over on it" | the dispatcher stops offering its cards (`provisioned = false`) | the artifacts and 45 GB of checkpoints still on that box are not written off | `config/fleet.toml:114` | standing |
| BD-011 | 2026-09-22 | **Schedule ahead, not one experiment at a time** — "The point of scheduling is to have some visibility ahead" | `plan/SCHEDULE.toml` is extended to seven days every orchestrator pass; a card that frees Thursday shows as a gap on Monday | it does not authorise launching `proposed` blocks without an OK | `plan/SCHEDULE.toml:4` | standing |
| BD-012 | 2026-09-23 | **GAP-M7-008 is about ONE model at ONE seed** — a model's seeds may split across cards and be pooled; two models on two cards may be compared, with the host term stated | cross-card comparison rules for drawn evaluations | a re-draw on another card is a new sample, never a replication; it does not make draws reproducible | `config/fleet.toml:34`; `doc/xhost-control.md` | narrowed from "one card per contrast" on 2026-09-23 (`856e3a4`) |
| BD-013 | 2026-09-23 | **"On THIS card" with no reason is a statement, not a justification** | a design's card choice binds only when its reason still holds; a resume, a tier that does not fit, a Lean pool are reasons | moving a training arm is still `proposed`, i.e. the maintainer's | `.claude/skills/main-orchestrator/SKILL.md:116` | standing |
| BD-014 | 2026-09-23 | **The 4090 takes evaluation work** — "we should allow jiaming's 4090 to also take evaluation work" | held-out loss passes and sampled draws named for node1 go to `ws-rtx4090` with no per-item OK | it cannot verify (31 GB RAM, one job at a time); candidates rsync to node1's CPU pool | `.claude/skills/main-orchestrator/SKILL.md:132` | standing |
| BD-015 | 2026-09-28 | **corpus_v2 and corpus_v5b ("v4") failed, and v5c still fails all three reasons** — docstrings, no DAG, names rather than structure | what a corpus has to fix to be accepted | it does not specify the repair, and it does not withdraw v5c as a measurement substrate | off-repo: maintainer, recorded in memory `corpus-v2-v4-verdict`; see `doc/corpus-v5-releases.md` | standing |
| BD-016 | 2026-10-03 | **Kernel term = record; L0 is print-only, with a verdict. Names are NOT provided** — views are types with index tokens | corpus_v5d's rendering: Q1 and Q2 of the v5d-mathlibonly review | the name cutoff is explicitly undecided, and five further review questions are unruled | off-repo: Claude doc `Lr2hvvDT5MxfMtSg8ev5qF`; memory `v5d-mathlibonly-review` | standing |
| BD-017 | 2026-09-11 | **corpus_v4 dropped by executive decision; corpus_v5 and its variants take over** | which corpus lineage the project builds on | nothing in the v4 audit is retracted — its finding that *"corpus_v4 does not exist as an artifact"* is why the retirement is clean | `doc/corpus-v4-audit-2026-08-22.md:1`; `doc/corpus-quality-criteria.md:541` | standing |
| BD-018 | 2026-10-07 | **B-7 retired — v5d is outdated, v5e is built, and certification leads to v6a** | the v5d database build stops; node1's RAM is free for the pilot's node1 seed and its evaluation; streaming `verify()` continues for v5e/v6 on `lead/stream-verify` (`248efc6`) | it does **not** retract the v5d review's findings, and it does not by itself moot BD-016's five unruled rendering questions — v5e inherits the cst2k rendering decisions, so they must be re-asked against v5e rather than dropped | off-repo: the maintainer via the `scmd-lead` session, ~10:00Z; recorded in memory `v5e-program` ("B-7 RETIRED … certification → v6a") | standing |
| BD-019 | 2026-10-07 | **`locals_dense` is adopted AFTER the pilot, with the dynamic-vocabulary redesign (D1–D7)** — not before the `[S43f]` signature | the v5e pilot trains on view `545a1e67…` as it stands; amendment rows A4 (population sha) and A5 (the view) hold; the corpus text layer is not re-emitted now | it does **not** find the index gaps harmless — nobody has measured gap-rate against pointer accuracy, and the 2.9% / 4.7% are measured on `release-b5` as a whole, not on the 178,717 rows this view serves. It does **not** defer `locals_dense` indefinitely: it is adopted *with* D1–D7, so a redesign that slips carries it along. It does **not** sign `[S43f]`. **Addendum 2026-10-07**, measured after the ruling and changing nothing in it: the served-fraction gap this row named is now CLOSED — **4,754 of the 178,717 rows view `545a1e67…` serves are non-dense (2.66%)**, print 3,469/144,049 (2.41%) and term 1,285/34,668 (3.71%), measured by `scmd-bench` `lead/compaction` `3b8a077` `scmdb/compact.py` over `examples/const.i64` (sha256 `c8da819e…353a`, matching the manifest), read-only on node1. Not a re-derivation of the release-wide 5,324/186,012 — a different population. The term figures read the DATABASE text, and cst2k re-folds locals per scope, so a term row's statement may already be dense in what the model sees; the true served rate is therefore at or below 2.66%. The **gap-rate-against-pointer-accuracy** gap stays OPEN and needs the pilot | off-repo: the maintainer, in answer to `doc/decks/board-2026-10-07/deck.md` slide BD-019 ("After the pilot, with D1–D7") | standing |
| BD-020 | 2026-10-07 | **The dynamic-vocabulary redesign (D1–D7) lands AFTER the pilot**, as the amendment proposed | the pilot runs on the static `x₀…x₆₃` / `h₀…h₆₃` vocabulary; the model, geometry and tokenizer stay as `[S43f]` has them | it does **not** scope or schedule D1–D7 — nobody has costed that work, and the deck's "past this week" was an assumption. It does **not** settle whether the pilot's results transfer to the redesigned vocabulary, which is the real and unquantified cost of this ordering. It does **not** sign `[S43f]` | off-repo: the maintainer, in answer to `doc/decks/board-2026-10-07/deck.md` slide BD-020 ("After the pilot, as proposed") | standing |
| BD-026 | 2026-08-22 | **ALL TRAINING ON HOLD** until (1) the sampler is ablated over the SCHEDULE on pilot and main and (2) s29's overfitting is measured — *"the shipped schedule makes short complex proofs effectively one-step while the rest is pad, so proof variations are mangled at birth"*; the same directive added the sequential-prefix variants `E1`/`E2` and, the same day, `E3`/`E4` (positional rather than confidence-ordered), to separate *sequentialise early* from *sequentialise where the mode is chosen* | the hold as imposed, and the sampler screen's E family; `SamplerConfig.seq_prefix_frac` landed inert at 0.0 the same day | **it does not record its own discharge.** Training has demonstrably proceeded since (S28, S29, S37, the v5e arms), and the hold is conditional rather than indefinite — but *whether each of the two conditions was satisfied, and by what evidence, is anchored in no single place*, and no separate lifting ruling exists. Treat the two conditions as the thing to check, not the hold as live | `doc/ceiling-review-2026-08.md:10`; `plan/P8-gate/sampler-screen.md:161`; `plan/queue/2026-08-22-node1-ceiling-phase1.toml:58` | standing |
| BD-027 | 2026-09-20 | **The AR-ep100 re-run is NOT a prerequisite for NEG-1** — *"it is simply owed"* | NEG-1 may proceed with that column unsourced | it does **not** excuse the figure: the `AR ep100` column has no artifact, and findings 3 and 4 of that document — finding 4 being the sentence that selects the primary arm — rest entirely on it. The re-run is 25 seconds and needs no card | `doc/negation-restart.md:153`, `:629` | standing |
| BD-028 | 2026-09-08 | **`ws-rtx5080-bottom` ×2 withdrawn from the P15 round** after three unclean crashes and zero completed arms | that round's card list | it is the **predecessor** of BD-010, not the same decision: this withdrew the box from one round, BD-010 retired it from the fleet on 2026-09-21. Reading BD-010's date as the first time the box was dropped loses two weeks of history | `plan/P15-round/grounding.md:75` | superseded by BD-010 |
| BD-029 | 2026-08-15 | **The source-accounting rule approved and pre-registered** — landed the same day as `[S21.thresholds].source_accounting = true`, before any v3 shard existed | the identity `shard.source_count + 12 == 79`, i.e. 67 sources must each emit at least one example | it does not say what happens to a source that emits none beyond naming it; the producer names any UNACCOUNTED source in the row's own `source` string | `plan/P10-corpus/AMENDMENT-2026-08-15.md:186` (`ee6226d`) | standing |
| BD-030 | 2026-09-09 | **corpus_v5 / P16 commissioned** — the phase was written on the maintainer's decision of the same day, and the two forks it rests on were put and answered before a line of it existed | that P16 exists and what it is for | it does not fix the numbering (refolded 2026-09-11 from P13 / S25–S28 to **P16 / S40–S43**, P17's pilot at S44, with no change of content), and it does not settle which variant becomes the training corpus — that is BD-009 | `plan/P16-corpus-v5/objective.md:10` | standing |
| BD-033 | 2026-10-07 | **`[S43f]` SIGNED as amended, pins as proposed** — "Signed, pins as proposed" | the six-arm v5e pilot is authorised (three `n_core` arms × two seeds, ~12 card-days). A1–A5 become the block's AMENDED 2026-10-07 text: `pilot_v5e` geometry (2+9, 47,488,513 params), `eos_terminator = true` with `pad_weight = 0.1`, `epochs = 100` (A3 came in under the 2.4 d fallback, so that clause does not fire), `test1000_population_sha = 6d09b412…`, view `545a1e67…`. B's three keys enter `[S43f.thresholds]`: `ConfidenceSampler` / `sampler_steps = 32` / `sampler_temperature = 0.7`; `draw_host` = node1's RTX 4090 for every draw of every arm and checkpoint; headline draws `--n 160` with the default staying 64. The host-file tiers land with the guard test flipped, and the supervisors start | it does **not** alter the decision rule, the arms, the seeds, the stop clause's value or the validity bounds — all unchanged from the 2026-10-04 signature. It does **not** pre-judge the stop clause: `pointer_emission_ratio_epoch16_min = 0.5` has never been read at the pilot tier and **may fire**; if it does, it fired as pre-registered and is honoured, not re-read. It does **not** endorse RV-07's 2×2 rule, which failed for every arm at 672 / 2,520 steps — that failure stays recorded and is not read as a pass. It does **not** settle whether the pilot's results transfer to the vocabulary BD-020 schedules after it | off-repo: the maintainer, in answer to `doc/decks/board-2026-10-07/deck-signature.md` slide BD-033 | standing |

---

## 2. The docket — open, and the board's

| id | question | raised by | intent test | options and their cost | deck | asked on |
|---|---|---|---|---|---|---|
| BD-021 | Does M1 split — a `scmd.lean.syntax` layer, or a move into M0? | `doc/module-contracts-review.md:479` | `claim` | dissolves most of `data → lean` and all of `align.py`'s `MC.TOK.07` breach, at the cost of one package boundary | — | — · **queued behind BD-019/020** |
| BD-022 | Which sufficiency is the contract — `MC.KER.01` or `MC.KER.02` (CF-31)? | `doc/module-contracts-review.md:481` | `claim` | both stay filed intent / decision-pending until ruled | — | — · **queued**; already on the maintainer's list, and adjacent to BD-016 |

---

## 3. Settled by the worker

| id | question | how it was settled | precedent or principle used | recorded at | date |
|---|---|---|---|---|---|
| BD-023 | Do `[S43f]`'s §B pins (`sampler`, `draw_host`, the `draws` CLI default) need a board question of their own? | **No.** Each records the value both dry runs already used, so none can move a headline; the diff is new keys only, nothing loosened — the direction a pre-registration may move *before* data. §2's trap "a sampler default, when the sampler is what is being measured" does not apply: `[S43f]`'s arms are `n_core` variants (none / lean_core / top100) and the sampler is held fixed across all three. `draw_host = node1 4090` makes BD-012's required host term explicit rather than adding a rule. They travel with the signature reply, which the amendment already invites ("with any changes to B"). | BD-012; WR-20 — tighten before the data, never widen after | `doc/v5e-S43f-amendment-2026-10-07.md` §B; stated in BD-019's ask | 2026-10-07 |
| BD-024 | Are CLIs bound by the module-contract import rules? | **The rule stays as written**, so `tok/cli.py`'s and `data/cli.py`'s breaches are findings, not candidates for exemption — writing the exemption now would widen a rule from the position of having seen which files breach it. Checked rather than assumed: a count of `scmd.lean` import statements gives **8** in `scmd/tok/cli.py` and **3** in `scmd/tok/align.py`, re-deriving the review's Appendix A to the unit; **4 of the 8 are one constant** (`from scmd.lean.corpus import ARTIFACT_DIRS`), which is why the cheapest repair is BD-021's M1 split and not an exemption. Any exemption is a **prospective** amendment, filed as such. | WR-20; `[S8b]`'s rule that a clause's cheaper branch is reached only if no rung clears | `doc/module-contracts-review.md` §7; this row | 2026-10-07 |
| BD-025 | Is a runtime identity check at a seam "structural"? | **The review's filing stands as the default** — `SHD.02` is intent, and the *composition* of those checks (`SYS.01`) is structural. Settled rather than asked because nothing measured, gated or claimed turns on which way it files: the only consequence is the register's own counts (the alternative reading moves six clauses, giving 20 structural / 36 boilerplate, and the review states both). It is a vocabulary question, so it belongs with MCR-01's taxonomy ratification — "once the vocabulary is ratified, move it into the spec as tags" — not as a separate ask. Re-openable there at no cost. | the intent test: no `objective`, `spend`, `foreclosure` or `rule-change` limb is touched; MCR-01 | `doc/module-contracts-review.md` §7 and §3.2; this row | 2026-10-07 |

---

## 4. On hold — real, not yet decidable

| id | question | what would make it decidable | blocked on |
|---|---|---|---|
| BD-031 | Are the other **5,372 heavy files** extracted for the corpus, or left out? | a decision on whether the heavy tail is wanted at all under the v5e/v6a lineage, which did not exist when the question was written | the question was raised against the 2026-09-14 GCP skeleton run and is probably moot under v5e; it is held rather than dropped because nothing records it as withdrawn. Re-ask against v6a, or close it. `doc/corpus-v5-gcp-run-2026-09-14-skeleton.md:70` |

---

## 5. Withdrawn or moot

| id | question | why it stopped being a question | date |
|---|---|---|---|
| BD-032 | Does main-150M get retrained — MAIN tier at the shard's vocab (16,384), or an ms32k re-encoding of corpus_v2? ~4 days on the card either way | **Moot: both of its options are builds on corpus_v2, which BD-015 failed.** Recorded as an inference from BD-015 rather than as a maintainer statement — nobody declared this question closed, and it would be re-asked if corpus_v2 were ever revived. The pointer-blind finding it came from (GAP-RUNS-016) is not retracted. `doc/main150m-eval.md:167` | 2026-10-07 |
