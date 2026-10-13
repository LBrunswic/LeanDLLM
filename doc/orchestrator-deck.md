# SCMD fleet — the week ahead · 2026-10-13 (01:40Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** (what each GPU does for the next seven days) ·
**decisions that fill the gaps** · **what changed** · **what is not claimed**. Re-planned 2026-10-12
13:05Z on node1 by a new orchestrator session. The previous holder's last logged pass was 11 Oct
01:46Z, but it kept working until about 11 Oct 23:00Z, so section 3 covers that unlogged stretch too.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — designed work that needs an OK before it launches. **Grey** =
unfilled, and the reason is on hover.

**What the chart says.**

- **4 of 7 cards are working, all on one job: `l1seq160`.** It is X-064's pass@128 re-read: the
  sequential sampler with its exact early stop, drawn on all 1,000 [S43f] test targets, seed 1, three
  arms. It runs as a claim queue of 100 chunks on node1, ws-rtx4090 and top GPU0/1. **26 of 100
  chunks were done at 12:40Z**. Re-derived at 23:43Z (67 of 100 done, 32 in the last 8 h) the end is **Tue 13 Oct ~07:00–09:00Z**; verification has caught up (0 pending)
  (basis below). After that, top's CPU verifies the tail and node1 merges and scores.
- **third (both GPUs) has been dark since Sat 10 Oct 14:02Z, on purpose.** It is reserved for X-062.
  Both of X-062's supervisors are installed there and have been **waiting on your [S43g] marker for
  35 h**.
- **From Tuesday morning every card is dark** unless X-062 is signed. X-062 is the only designed,
  unblocked work on the v5e line. Signed today, it trains on third until about Thu 15 Oct 04:00Z,
  then draws on node1 and ws-rtx4090 on Thursday.
- **node1's CPU is shared:** cores 0–15 run scmd-lead's v6a **P5 build** (started 08:44Z today,
  ~44 h by its own estimate, so to about Wed 04:45Z; MemoryMax 64 GB). Cores 16–31 are left for
  X-064's finalize.
- **hyperlolipop is dark all week.** It is your workstation, it reboots thermally under sustained
  load, and nothing for v5e is staged on it.

**ETA basis (l1seq160, derived; superseded at 15:43Z by 3 chunks/h over 12:40–15:43Z → Tue ~13:30Z).** 20 chunks completed between 06:10Z and 12:40Z with four cards
(3.1/h), 10 of them in the last two hours (5/h). The chunks numbered from c20 up run faster on top
than c00–c19 did. 74 remaining → 15–24 h. Source: the claim directory's `who`/`done` timestamps on
`ws-rtx5080-top:/home/ladmin/x064verify/seqdata/claim/`.

---

## 2 · Decisions that fill the gaps

**Your rulings, 2026-10-12 ~17:15Z:** **1 (sign [S43g]) — OK. 4 (replace `score/`) — OK. 3 — the
tree-based DLLM specifications are underway and should land tonight.** Neither OK has been carried
out yet: this session's permission guard refused both actions. The refused actions are (a) creating
the marker plus a resume guard per run on third, and (b) copying the rescore over `score/`. Nothing
partial was left behind. Section 4 lists exactly what is owed. Both the -r2 resume queues on third
exist (`~/scmd/pm/queues/2026-10-12-third-gpu{0,1}-s43g-foundation-seed{1,2}-r2.toml`, which
`supervisor check` passes). The list sha `75d181d1…` was re-verified on third's checkout
(`a83e501`, clean).

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **(OK given 12 Oct; reportedly superseded by [S43h], to confirm)** **Sign [S43g] and create X-062's marker** (`ws-rtx5080-third:~/scmd/pm/s43g-foundation.signed`). Unchanged since the 11 Oct deck: the core list is frozen (401 constants, sha `75d181d1…`), the code is in, and both supervisors are installed and pass `supervisor check` | third GPU0/1 now → ~Thu 04:00Z; then node1 + ws-rtx4090 Thu ~05:00–14:00Z for draws | 2 pilot runs (~2.3–2.8 d each, measured on [S43f]'s runs on these cards) | It is a signature on a pre-registration. The [S43g] draft differs from [S43f] on purpose (no 60-epoch fallback; draws pinned to batch 32 on node1/ws-rtx4090). The 11 Oct reading note still applies: a null does not refute anchoring in general (spec §11). |
| 2 | **If you will not sign [S43g] today: lend third to `l1seq160`** until you do. Two more workers on the same claim queue, each set to stop between chunks once the marker exists | third GPU0/1, now → Tue morning | none beyond the cards; would pull the end forward by roughly a third | It reverses the previous orchestrator's explicit "third stays held for X-062". A draw in flight when the marker lands could still collide with the trainer's start on a 16 GB card. |
| 3 | **What follows `l1seq160` on four cards from Tuesday.** Nothing on the v5e line is designed for them. The natural candidates are `l1seq160` at seed 2 (the [S43f] pairs have two seeds), or whatever X-064 §6 decides (tree vs sampler) | node1, ws-rtx4090, top GPU0/1, Tue → | — | X-064 §6 is explicitly your decision, and a seed-2 re-read is a design the campaign has not written. |
| 4 | **Replace [S43f]'s `score/` with the rescore** (post-mortem action 1) | — | none | It rewrites a campaign's committed evaluation record. |
| 6 | **X-062 and CF-18: launch from `a83e501` as is, or with the resume fix `bd0f6dd`?** CF-18, confirmed by the code-tree smoke: before `bd0f6dd`, every resumed flat run restarted its masking stream at the seed. A run that never resumes is byte-identical either way. X-062 resumes only if its 4-day timeout or a crash cuts it | — | none | **As is** matches [S43f]'s comparator, whose `none` s2 resumed under the old behaviour. **With the fix**, any X-062 resume is exact but differs from how its comparator resumed. Recommendation: as is, and record any resume. |
| 5 | **The experiment register is split across branches.** This deck's branch carries X-063/X-064. X-062 is on `orch/v5e-foundation-pilot`, and X-056…X-061 are on three other worktree branches | — | — | A merge decides which register is canonical. |

**Recommendation:** 1. It is the only designed work that fills cards beyond Tuesday, and it costs
nothing to approve before `l1seq160` ends. If 1 waits, take 2 for today only.

---

## 3 · What changed since the last deck (2026-10-11 00:45Z)

- **[S43f]'s headline is scored and now has a committed write-up**: the v5e post-mortem,
  `doc/v5e-postmortem-2026-10-12.md` (`2b5321a`, `pm/v5e-postmortem`, local), Dropbox
  `scmd-v5e-postmortem-2026-10-12.html`. Quoted from its §0: **"D7 = `none`"**, with
  `lean_core` **−0.0226 [−0.0331, −0.0122]** and `top100` **−0.0245 [−0.0347, −0.0144]**.
- **An orchestrator defect, found by the post-mortem.** The previous orchestrator's launcher
  `/data/scmd/pm/orch-s43f-verify-v2.sh` (lines 62 and 67) ran `v5e-score` **without `--population`
  and `--r9`**. So the committed record `score/` reads D7 as "UNREAD", and its rc=1, logged
  11 Oct 15:28:47Z, was never read. The post-mortem's scratch rescore, with both inputs, passes
  every validity row and moves no number (`/data/scmd/data/s43f_v1/postmortem/score-rescored/`).
  `score/` and `score-headline/` are untouched. **Replacing `score/` is the post-mortem's
  action 1 and is yours.** The lesson for this role: a launcher that logs an rc must also be read.
- **X-064 (tree-structured proofs, M0–M5) ran and reported.** The report and spec are committed on
  `exp/tree-fullcorpus` (`33630c7`), with an adversarial check (`29e11cf`, `7a6f54f`: 152 of 169
  figures reproduce, 7 refuted, 10 unverifiable) and an erratum (`1b89808`). Its morning report is
  `doc/x064-morning-2026-10-12.md` on that branch. None of these is merged into the register
  branch yet.
- **The previous orchestrator launched `l1seq160` on four cards (11 Oct ~23:50Z).** top GPU0/1
  started on c00–c19, the 200 M0 targets. node1 and ws-rtx4090 joined at 06:10Z today.
  `watch_step6.sh` then appended c20–c99, the other 800 targets, and keeps all four workers alive.
  Verification shares one lock on top (`verify.lock`), and `l1seq160` has precedence there.
- **The X-064 M0 seed-2 chain finished** at 04:28Z today. Its verdict keys cover every decoded draw
  (54,366 = 54,366; `/data/scmd/pm/x064_seed2_watch.log`).
- **scmd-lead's v6a P5 build started on node1** at 08:44Z (`scmd-v6a-p5.service`, CPUs 0–15,
  64 GB cap).
- **No reboot on any host.** Uptimes: node1 8 d, ws-rtx4090 46 d, top 62 d, third 19 d.
- **X-064's fork role changed hands at 13:15Z** (your request): session `bridge-cse-01w1x2hvvc3rmrvws4959v56` now holds it and is writing a v5e ([S43f]) post-mortem that reads `score-headline/` (CPU only, nothing launched). `l1seq160` results go to it. The orchestrator is not writing up `score-headline/`.
- **The orchestrator role changed hands** at 12:49Z. The previous heartbeat was 35 h stale, so this
  session took the role without `--force`. The log records the handover.
- **01:30Z: reported, not confirmed — [S43h] replaces X-062.** The post-mortem session relays that you have replaced X-062 with [S43h]: arms `lean_core_shown`, `init_shown` and `none_deep` against [S43f]'s `none`, on a launch branch that must carry `bd0f6dd`. That fix is only on `exp/tree-train` and `tt3/fix`. **This role has taken no action on a relayed decision.** X-062's supervisors on third stay installed and held, with no marker. **Do not create the [S43g] marker if [S43h] replaces it**: that would start X-062. [S43h] is unsigned and unplaced. Its proposal is arms 1–2 on third and top, and arm 3 on node1 and ws-rtx4090 after `l1seq160`. At 01:20–01:35Z node1 PSI reached 14%, so the code-tree slice froze and the post-mortem's CPU smoke and view build paused (a partial CPU smoke dir `/data/scmd/runs/smoke-s43h-leancore-shown-cpu-20261013T012335Z` is to be ignored).
- **01:15Z: CF-18 confirmed and fixed** (`exp/tree-train` `bd0f6dd`, `scmd/train/ckpt.py`). The flat objective's private mask generator was outside `RngSnapshot`, so every resume before the fix restarted the masking stream at the seed. **[S43f] runs that resumed were affected, `none` s2 among them.** This is passed to the post-mortem session to assess. The code-tree session's two Lean passes are approved for ~02:30–05:30Z (≤4 jobs, `treetrain.slice`, cores 16–27) and must be done by 07:30Z.
- **Evening (17:45–23:45Z).** v6b finished (its pilot is complete, its gtok test passed) and holds nothing. Its NVMe scratch `/home/maxbrain/nvme/scmd-bench/v6b/` waits for your word. scmd-lead's v6a heavy steps twice took node1 below 25 GB available (~17:30Z, and 23:42Z with `scmdb build` at 45.8 GB). Each time, the code-tree build froze itself in its 24 GB `treetrain.slice` and thawed on its rule. Its stage 1 is merged (`exp/tree-train` 01d3d35). **The two owed actions are still not executed** (no marker on third at 23:43Z, `score/` unchanged).
- **17:03Z: `l1seq160`'s 200-target scores landed.** Only 2 of 97,057 candidates are unverified. The
  post-mortem session read them (report-only, one seed) as §4b of `doc/v5e-postmortem-2026-10-12.md`
  (`750d952`). Quoted: under the sequential sampler, complement pass@32 for `none` goes
  0.122 → 0.215 (+0.093 [+0.050, +0.137]); "the D7 ranking holds"; sequential costs 4.2–7.6× per
  candidate. **Its proposal (§10.6, yours): if the 1,000-target read agrees, pin the sequential sampler
  as v5e's default before any [S43g] draw.** That would be an amendment to [S43g], whose draft pins
  `ConfidenceSampler`. It does not touch training.
- **Merged and pushed (your instruction).** `origin/main` 9864417 → **188d4f3**. It carries this
  branch, `p15/round`'s 26 commits that were not yet on main, and the post-mortem (`pm/v5e-postmortem`
  750d952). The one conflict was `plan/EXPERIMENTS.md`: main's newer X-055 row is kept beside
  X-063/X-064. Unit suite on the merged tree: **4,085 passed, 0 failed** after the legacy artifact was
  made read-only (`chmod 444`, the known fresh-worktree mode issue). Branches `orch/2026-10-12` and
  `pm/v5e-postmortem` are pushed too.
- **Worktrees cleaned (your instruction).** 10 removed, about 9.5 GB, branches kept: constitution,
  contracts, eval, v5d-view, v5e-{eval,model,tok,view}, x056, and one bridge worktree. Each was clean
  (no modified or untracked files), idle (no process inside), unreferenced by any script or unit, and
  at least 2 days old. **Kept:** worktrees with live processes or sessions, uncommitted or untracked
  work (`p17`, `s29`, `canvas`, `v5e`, `v5e-pipe*`, four bridge worktrees), `v5e-train` (used by the
  hourly fleet pull), `x064seq` (`l1seq160`'s finalize), one locked by a registered agent, and the
  1-day-old X-062/X-064 worktrees (next pass).
- **16:40Z: a second verifier stall**, on `Mathlib.MeasureTheory.SpecificCodomains.ContinuousMapZero` (batch `p006`, since 15:42Z). The 200-target count has been stuck at 11,741 since 16:19Z, and its scores slip to **~19:00–20:30Z** (derived from the first stall's ~3.7 h). No verifier parameter is changed mid-campaign, because the per-call timeout decides which candidates end "unverified". The staged third-CPU verifier is still held: the draws run to Tuesday, so the verifier has slack.
- **node1 cores 16–31 gained a fourth tenant**: the code-tree training session's build workflow (5 builders, CPU only). It is granted ≤24 GB summed and must pause on PSI > 10% or < 25 GB available. Its two Lean passes need notice and must be done by Tue ~13:00Z, before `l1seq160`'s finalize. v6b resumed at 15:52Z after 10 min of PSI 0.
- **15:43Z: the stall cleared.** The 200-target pending count fell 35,741 → 17,741, and top is on batch `p006`. node1's v6b stays paused until memory pressure holds low for 10 min.
- **To watch (13:05Z) — top's verifier is stalled on one module.** Verify batch `p002` has been on
  `Mathlib.CategoryTheory.Abelian.SerreClass.Localization` since 11:48Z, bisecting 256 candidates
  at ~10 min per attempt. The 200-target scoring watcher (`wait200.sh` on node1) has read
  `pending 35741` unchanged since 12:12Z. The previous orchestrator estimated the stall clears
  14:30–15:30Z and the **200-target pass@128 scores land ~15:00–16:00Z** in
  `/data/scmd/data/x064/passk_variants.json`. Hanging candidates end "unverified" and count as
  failures, so the stall costs time, not correctness.
- **A second verifier is staged but not active.** Copies of the flt workspace, release-b5 and the
  oracle sit on third (`~/x064seqv`) and hyperlolipop (`~/x064verify`), ~30 GB each. They were made
  by the previous orchestrator and nothing executes. This session will activate the copy on third's
  CPU only if the 1,000-target tail stalls the same way. hyperlolipop's copy stays inert because it
  is your workstation.
- **node1 cores 16–31 are shared three ways:** the X-064 fork (≤24 GB), v6b (≤16 GB, granted by
  the previous orchestrator 12:55Z, freezes on pressure) and `l1seq160`'s finalize. 69 GB was
  available at 13:05Z.

---

## 4 · What is not claimed

- **No result is read here.** These are in hand but not read:
  - `l1seq160`'s partial verdicts (`verdicts/v001.jsonl`);
  - X-064's figures, which are quoted only in `experiments-overview` from its own report.
- **The `l1seq160` end time is derived** from 6.5 h of chunk completions whose per-chunk time
  varies 4× between chunk ranges. It is a range, not a measurement.
- **Every outlined block is a proposal.** X-062's times assume a marker at ~14:00Z today.
- **Owed, approved but not executed:**
  - (1) `ws-rtx5080-third`: create `/home/jiaming/scmd/pm/s43g-foundation.signed`, and start one
    `orch-s43f-resume-guard.sh` per run (supervisor pids 1095091 / 1095092, the -r2 queues above).
  - (2) node1: copy `score/` to `score.unread-orig-2026-10-11/`, then copy
    `postmortem/score-rescored/` into `score/`.
  - Both need the permission rule, or you running them. **[S43g] also still has to land in
    `config/gates.toml`.** Its draft `required_measurements` is a placeholder, so a design session
    must write that block. The orchestrator may not.
- **Nothing was launched or stopped this pass.**
- **The agenda was not updated by this session.** Its calendar connector does not load mid-session.
  The previous orchestrator's event for the 200-target scores (15:30Z today, revised 12:40Z) stands.
  It has no event for the 1,000-target end (Tue 13 Oct ~08:30Z).
