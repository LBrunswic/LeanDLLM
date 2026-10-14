# SCMD fleet — the week ahead · 2026-10-14 (09:50Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Re-planned 2026-10-14 09:50Z on node1 by a new orchestrator session (the role was taken with `--force` at 18:43Z: the previous holder's process was gone and its session offline). Earlier passes are in git
history (`doc/orchestrator-deck.md` on `main`); the 12 Oct deck is `scmd-orchestrator-2026-10-12.html`.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK before it launches. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **6 of 6 cards are working** (ws-rtx5080-bottom is retired, your call of 2026-09-21).
  - **[S43h] arms 1–2** run on all four 5080s: `lean_core_shown` on third, `init_shown` on top.
  - **X-066 (tree-train's flat control)** runs on ws-rtx4090 since 15:05Z.
- **X-067 (tree pilot) runs on node1 since 20:45Z** on your "Schedule X-067": a 400-step smoke, then the
  pilot, cut at Thu 14:30Z (~42 h of ~48 h [d]) and resumed after the draws.
- **X-067 is at epoch 25/100** (09:46Z Wed), with torch's own peak flat at 10.09 GB. The 21.8 GB that
  `nvidia-smi` shows is the caching allocator. At the Thu 14:30Z cut it will be around epoch 80 [d].
- **node1, Thu 14:30Z → ~21:00Z:** a one-shot LeanPTX flash-vs-SDPA benchmark (~30–60 min, outside SCMD;
  your "wait for node1"), then the [S43h] s1 draws. It abandons itself if the card isn't free by 19:30Z.
- **[S43h] arm 3 (`none_deep`) starts by itself** on third GPU1 (~Thu 14:00Z) and top GPU0
  (~Thu 21:00Z); both one-shot launchers are alive. Ends ~Sun–Mon (design estimate 3.9–4.2 d).
- **Epoch-100 draws for arms 1–2** follow tree-train's Thu 14:30Z deadline: s2 on ws-rtx4090, s1 on node1.
- **No card is unfilled this week.** The X-075 ladder trains on the two 5080s that free up Thu–Fri: 6+5 on top
  GPU1 and 4+7 on third GPU0. Their launchers are armed, and their draws go on a 4090 later.
- **After the draws, the 4090s go to tree-train's tails and second seeds:** X-066 s2 on ws-rtx4090 from ~Fri,
  X-067 s2 on node1 from ~Fri (cut Sun 15:30Z for arm 3's draws). Their launchers are armed together with the
  [S43h] draw launchers before Thu 14:30Z.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 3 | **Third GPU0's heat** (86–91 °C; the owner's daemon caps it 12:00–01:00Z) | — | slower s1 | The box owner's. |
| 6 | **[S43h] arm 3's timeout margin.** Its queues set `timeout_s = 432000` (5 d) against a 3.9–4.2 d estimate projected from node1's 4090: about 1.2×, X-043's exact case. If a 5080 runs slow, the supervisor kills the run and the card stays dark until someone resumes it (`--resume` keeps the epochs). Raising the timeout changes no rule, but the queue sits in the signed arm-3 checkouts | third GPU1 / top GPU0, Sun–Mon | a dark card for hours if it fires | A change to a signed launch. |

**Recommendation:** decide arm 3's timeout (row 6) before Thursday, when its launchers fire.

---

## 3 · What changed since the 15:30Z pass

- **[S43h] epoch-16 stop clause, arm 2: both seeds pass** (0.5 bar, all four checks OK). `init_shown` s2
  **0.6783** (19:38Z), s1 **0.6994** (19:44Z), read on node1 during the flat pre-flights. All four arm-1/2
  runs are now read; no ALERT was written. The readings went to the post-mortem session, which routes the stanza to you.
- **LeanPTX has a CPU compile allocation on ws-rtx5080-third** (your instruction, 2026-10-14). A shared user
  slice `leanptx.slice` caps all its workers at 40 GB (no swap) and 12 of 24 cores, at nice 10 with half CPU/IO
  weight. Workers run via `~/leanptx/bin/leanptx-run`. The SCMD trainers on that box keep the rest. Terms sent to the LeanPTX lead.
- **The LeanPTX benchmark is placed on node1** (`/data/scmd/pm/orch-flashbench-node1.sh`). It writes only
  under `~/flash-bench`; the summary lands in `/data/scmd/pm/flash-bench-node1.summary.txt`. hyperlolipop is
  unreachable, so it runs on the CUDA 12.8 `ptxas` fallback and its header says so.

- **20:45Z, on your "Merge and clean worktrees, then schedule X-067":**
  - **X-067 launched** on node1 from `~/LeanDLLM-treerun` @ `bc173f3` (r2 queue).
    - Its one-shot launcher never fired: it waited on `pgrep`, and an orchestrator watcher shell
      carrying the same pattern matched it. Stopping that shell was blocked by the permission check,
      so the launcher was cancelled through its own STOP file and the queue started by hand. The
      watcher shell (pid 2875084) has since been stopped by its background time limit.
  - **The register split is closed on `main`** (`b584b92`): X-065…X-078 copied from `exp/tree-train`.
    `exp/tree-train` itself is not merged into `main` (it carries the v5e lineage).
  - **21 clean, pushed, idle worktrees removed** (tree-train subagent checkouts, finished placement and
    experiment checkouts); branches kept. Their `reports/_raw/` session records (32 MB) are in
    `/data/scmd/pm/worktree-archive/`. Kept: anything dirty, locked, unpushed, busy or script-referenced,
    and every `bridge-cse_*` session worktree (an offline session may be resumed into it).
- **Your placement rulings, relayed by the tree-train session:** the ladder may TRAIN on 5080s, and every
  compared group is DRAWN on one 4090 class with X-066. The tree arms take the 4090s first (X-066 s2, X-067 s2,
  X-068), then the ladder. Four queues at `exp/tree-train` `b91067d`: the two 5080 ones are armed
  (`orch-tt-5080-launch.sh`, from new clean checkouts `~/LeanDLLM-tt-b91067d` on top and third), and the two 4090 ones are placed.
- **Tree-train's four flat pre-flights all ran ok** (19:21–19:54Z, 7–9 min each). Their readings are the
  tree-train session's.

- **X-067's OOM is diagnosed and fixed** in the code-tree session's ≤90-min bite on node1.
  - Cause: eager FlexAttention in `decode_tree`. Fix: `6ccffea`, merged `a0cda85`; smoke at 10.01 GB / 689 ms.
  - `run_until` now logs PSS beside summed RSS (`e4fad85`).
  - **A1 is recorded PROPOSED** (`04e47c9`, 17:53Z). X-067 does not relaunch before your OK.
  - **node1's GPU has been idle since ~17:55Z** (found empty 18:44Z).
- **No host rebooted.** Uptimes: ws-rtx4090 48 d, top 63 d, third 20 d, node1 10 d.
- **The orchestrator role changed hands.** The 15:30Z holder's process (pid 2947568) was gone; the role was
  taken with `--force` at 18:43Z (logged in `/data/scmd/pm/ORCHESTRATOR.log`).
- **Nothing launched, finished or died** on the five working cards since 15:30Z.
- **19:00Z, on your word:** A1 approved and recorded (`51df1bd`, origin/exp/tree-train); the relaunch was
  blocked by the permission check. `pm/v5e-postmortem-followup` (`198622a`, docs and tools) merged: `main` = `5779c07`.
  The `init_shown` epoch-16 reads moved to node1 (v3 armed 19:03Z; v2 stopped by its STOP file, kept as `.v2.sh`).
- **node1 runs tree-train's four flat pre-flights since 19:21Z** (4+7, 3+4, 6+5, natural AR; 400 steps each), from a new checkout `~/LeanDLLM-tt-preflight` at `bc173f3`, where node1 admits their tiers. They give peak VRAM and ms/step before any of these arms gets a multi-day slot. The `init_shown` epoch-16 reads queue behind them on the card.
- **Tree-train specification now belongs to the "Tree-based training" session**, briefed 19:00Z.
- **Your post-mortem rulings (~19:00Z), relayed by its session — off the open list:**
  - (6) `l1seq` is the default sampler for every v5e campaign pre-registered from now on, not v6. [S43h] stays as signed: headline on the original sampler, `l1seq` beside it.
  - (1) `v5e-score` refuses without `--population` and `--r9` (branch `pm/v5e-postmortem-actions`, not merged yet). [S43h]'s R9 file is `/data/scmd/data/s43h_v1/r9/r9_at_construction.json`; the epoch-100 scoring this role writes will pass it.
  - (2) The [S43f] report's Corrections section is merged (`b42e920`).
  - (5) Checked, and the claim holds: every v5e run starts from the `init_seed = 0` draw. No code change.
  - The post-mortem actions (`0763a70`: the `v5e-score` refusal, `v5e-draw`'s full-shape pre-flight) went onto the v5e lineage, not `main`. `v5e/s43h-arm3` fast-forwarded to `0763a70`; `orch/s43h-arm3-placement` merged it as `ce412a8`, six eval/draw files and 28 unit tests passing. Pushed to origin only; no checkout moved. Thursday's draw checkouts must be at `ce412a8` or later.
  - (4) The X-043 duration guard is merged (`pm/x043-queue-duration`, `ce84319`; 66 queue/supervisor tests pass). Queue schema 2 is required for plan/queue files dated 2026-10-16 or later.

---

## 4 · What is not claimed

- **No result is read by this role** beyond the four epoch-16 stop-clause readings (0.6938 / 0.6891 /
  0.6783 / 0.6994), which the stanza routes to you.
- **A1's smoke figures (10.01 GB, 689 ms/step) are the code-tree session's**, quoted from `a0cda85`;
  this role did not re-run the smoke. `l1seq160_1000` is quoted only through the post-mortem.
- **Arm 3's per-run time (3.9–4.2 d) is the design's derivation** from the 4090 probe and [S43f]'s
  5080 rate, not a 5080 measurement.
- **Every other end time is derived** from sibling runs on the same cards.
- **The agenda:** the calendar connector loads, but its account (`chopinsatiess@gmail.com`) cannot see
  `coloc.fourcade@gmail.com`; no events are created rather than writing to a calendar you do not read.
