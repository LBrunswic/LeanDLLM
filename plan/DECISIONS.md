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
| BD-019 | 2026-10-07 | **`locals_dense` is adopted AFTER the pilot, with the dynamic-vocabulary redesign (D1–D7)** — not before the `[S43f]` signature | the v5e pilot trains on view `545a1e67…` as it stands; amendment rows A4 (population sha) and A5 (the view) hold; the corpus text layer is not re-emitted now | it does **not** find the index gaps harmless — nobody has measured gap-rate against pointer accuracy, and the 2.9% / 4.7% are measured on `release-b5` as a whole, not on the 178,717 rows this view serves. It does **not** defer `locals_dense` indefinitely: it is adopted *with* D1–D7, so a redesign that slips carries it along. It does **not** sign `[S43f]` | off-repo: the maintainer, in answer to `doc/decks/board-2026-10-07/deck.md` slide BD-019 ("After the pilot, with D1–D7") | standing |
| BD-020 | 2026-10-07 | **The dynamic-vocabulary redesign (D1–D7) lands AFTER the pilot**, as the amendment proposed | the pilot runs on the static `x₀…x₆₃` / `h₀…h₆₃` vocabulary; the model, geometry and tokenizer stay as `[S43f]` has them | it does **not** scope or schedule D1–D7 — nobody has costed that work, and the deck's "past this week" was an assumption. It does **not** settle whether the pilot's results transfer to the redesigned vocabulary, which is the real and unquantified cost of this ordering. It does **not** sign `[S43f]` | off-repo: the maintainer, in answer to `doc/decks/board-2026-10-07/deck.md` slide BD-020 ("After the pilot, as proposed") | standing |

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
| — | *empty* | | |

---

## 5. Withdrawn or moot

| id | question | why it stopped being a question | date |
|---|---|---|---|
| — | *empty* | | |
