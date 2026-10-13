# SCMD fleet — the week ahead · 2026-10-13 (09:50Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** (what each GPU does for the next seven days) ·
**decisions that fill the gaps** · **what changed** · **what is not claimed**. Re-planned 2026-10-13
03:15Z on node1 by the orchestrator session that took the role on 12 Oct 12:49Z. The 12 Oct deck
(`scmd-orchestrator-2026-10-12.html`) holds that day's full account.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — designed work that needs an OK before it launches. **Grey** =
unfilled, and the reason is on hover.

**What the chart says.**

- **6 of 7 cards are working.**
  - **`l1seq160`** is on node1, ws-rtx4090 and top GPU0/1. 93 of 100 chunks were done at 08:27Z (4 in
    flight), so the end is ~Tue 10:30–11:00Z (derived). `wait1000.sh` then merges and scores all 1,000
    targets under key `l1seq160_1000` (the 200-target read is untouched).
  - **[S43h] arm 1 `lean_core_shown`** has trained on third GPU0/1 (seeds 1/2) **since 03:05Z**.
    Both start records read `data.arm = lean_core_shown` and core `lean_core` (sha `0b7e71ab…`, as
    the stanza pins) at code `2653fc8`, clean. Resume guards are on.
- **[S43h] arm 2 `init_shown` starts on top by itself** once `l1seq160`'s workers leave the cards
  (`/data/scmd/pm/orch-s43h-top-launch.sh`, one-shot). The launcher refuses unless `supervisor check`
  names the expected job, so no trainer shares a 16 GB card with a draw.
- **Arms 1–2 end ~Thu 15 Oct** (derived from [S43f]'s 2.30–2.82 d on these cards). Their epoch-100
  draws then run on node1 (s1) and ws-rtx4090 (s2), the only cards [S43h] allows.
- **node1 and ws-rtx4090 take the tree-based DLLM work from Tue ~08:00Z to Thu ~15:00Z** (approved
  ~03:15Z: "a bunch of small bites … resumable"). Queues are pending the code-tree session's hand-off,
  and both cards must be free by Thu 15:00Z for [S43h]'s draws.
- **Arm 3 (`none_deep`)** is unsigned and enters by amendment. It goes on the 5080s after arms 1–2,
  if it fits 16 GB.
- **hyperlolipop is dark all week**: your workstation.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 0 | **Tree-train: sign the pre-registration draft** (`tests/fixtures/tree_train_prereg.json`, `exp/tree-train`), or allow training before the signature; **confirm the scale**: two full 100-epoch pilots (~50 h each), not small bites, with X-067 possibly cut at Thu 14:30Z and resumed after [S43h]'s draws; and **if D27 is still frozen at ~07:30Z**, keep the 4090s idle (recommended) or launch at 79e50e7 with mismatched masks | node1 + ws-rtx4090, Tue ~08:30Z → Thu 14:30Z | ~4.5 card-days | A pre-registration, a scale you approved under a different description, and a design trade-off. |
| 1 | **Arm 3 (`none_deep`): view freeze, the 16 GB measurement, and its amendment.** Your OK (~03:15Z): `init_shown` may be HELD on top for the ~10-minute measurement if the view is ready before `l1seq160` ends. The top launcher (v2) honours `/data/scmd/pm/orch-s43h-top-launch.HOLD` | the 5080s after Thu, if it fits | 2 runs × ~3–4 d (draft estimate) | The amendment is a separate signature. |
| 5 | **The experiment register is split across branches.** X-062's row is now on main too, marked superseded. X-056…X-061 remain on three worktree branches | — | — | A merge decides which is canonical. |

**Recommendation:** only 1 remains open, and only the amendment is yours. The measurement is arranged.

---

## 3 · What changed since the 12 Oct 23:45Z pass

- **09:39Z — v6b's trainer guard fired; the cause is GPU0, not a CPU tenant.**
  - **What fired:** s1's 200-step median read 1.0585× then 1.0516×, while s2 fell to 0.96×. v6b had
    nothing running, and the view build is on core 18.
  - **Cause:** third's **GPU0 runs at 86–91 °C** (fan 50–100%, with software thermal slowdown flagged
    once). GPU1 runs at 57–62 °C.
  - **A daemon caps GPU0.** The box owner runs `/usr/local/bin/gpu-freq-daemon.sh` (up 20 d), which
    clock-caps **GPU0 only**, 08:00–21:00 local (**UTC−4, i.e. 12:00–01:00Z**), down to 2,000 MHz at
    ≥80 °C.
  - **So `lean_core_shown` s1 trains slower 13 h a day**, and its end moves to ~Fri 00:00Z (the [S43f]
    run on this box took 2.81 d). This costs time only and does not change what [S43h] measures.
  - **Guards:** both now count a trip only at an unchanged SM clock. v6b re-baselines with itself
    paused, then resumes.
  - **Hardware:** GPU0's temperature against its neighbour's suggests airflow or a fan. That is a
    hands-on question for the box's owner.
- **09:00Z — third's CPU carries two guarded tenants beside arm 1's trainers.**
  - The post-mortem's arm-3 view build: `~/LeanDLLM-v5e-deep` 6c2ee78, cores 12–23, 16 G, ~2.5–3 h. The
    oracle step needs Lean and runs on node1 later.
  - v6b's scmd-build full-scale parity, on your go to v6b: `~/scmd-v6b-parity`, scopes `v6b-*`, cores 2–11,
    CPUQuota 1000%, MemoryMax 48G, no swap. It measures merge's peak, which was unmeasured (est.
    28–30 GB).
  - Both run a trainer guard: median step_ms over the last 200 steps, against 792.8 / 799.8 ms. At
    1.05× they freeze, v6b first.
- **For scmd-lead (no channel reaches them; please pass on):** from 09:01Z, v6b copies P5's seven
  COMPLETED stage dirs read-only (attest, export, eqns, merge-241eae5a, ambient, relations, examples,
  ~108 GB, under `/home/maxbrain/nvme/scmd-bench/builds/v6a/`) to third. Nothing under `render/` or
  any `.partial` is touched. The copy runs in a 2 GB scope, so it cannot flood node1's page cache, at
  ionice idle, 60 MB/s, and pauses above PSI 30%.
- **08:30Z.**
  - **Tree-train final hand-off: `e10a0c1`**, with D27 merged. Training and sampling share one
    render-safe mask, and a silent widening back to D10 is fixed. The node1 queue passes
    `supervisor check` from `~/LeanDLLM-treerun`.
  - **Not launched**: both 4090s draw `l1seq160` until ~11:00Z, and your signature and scale OK are
    open. From an ~11:00Z start, X-067 (50–53 h [est]) will very likely be cut at Thu 14:30Z.
  - **node1 has stayed at PSI full ~22–25% since 04:00Z** (scmd-lead's render steps restart; pid
    1695381, 62.5 GB). The code-tree slice is still frozen, and the arm-3 view build too.
  - **The arm-3 view build is placed on third's CPU** under guards: a new checkout (third's run
    checkout is untouched), 16 GB cap, cores 12–23, nice 19, and a freeze if either arm-1 trainer
    slows by more than 5%.
  - **Third's arm-1 runs reached epoch 9 at 08:27Z** (~0.6 h/epoch → ~2.5 d). The 0% read on GPU0 at
    08:27 was an epoch-end checkpoint.
  - **The `l1seq160` 1,000-target finalize had no trigger.** `wait1000.sh` is armed: NVMe staging, a
    16 GB scope, and a start only when node1's PSI is < 10%.
- **04:00–04:30Z — node1 thrashing.** scmd-lead's v6a `scmd-export render` (pid 1431939) sits at its own
  60 GiB scope cap, at 62.5 GB. At 04:22Z: 5 GB available, swap full, PSI full avg300 82%. No scmd-lead
  session is reachable from here. The orchestrator had the CPU tenants free what they held: the
  code-tree session KILLED its frozen 7 GB pytest, and the post-mortem session SIGSTOPped its arm-3 view
  build (2.5 GB). By 04:23Z: 11 GB available, avg60 41%. GPU jobs are unaffected (`l1seq160` 81/100,
  third at 83–98%). **Consequence: arm 3 is not ready before `l1seq160` ends**, so `init_shown` starts
  on top without a HOLD.
- **Tree-train hand-off (04:00Z)**, on `exp/tree-train` 79e50e7, not final:
  - register rows X-065…X-078 via /experiment-spec, with X-066 READY and X-067 PARTIAL until the GPU smoke;
  - host admissions (`pilot40m-tree` on node1, `pilot40m-v5e-ctl` on `jiaming-US-Desktop-Infinite-RS`);
  - queues for node1 (A1: smoke, ~10 min; A2: X-067 tree pilot, ~50–53 h [est]) and ws-rtx4090 (B1:
    X-066 flat control, ~48.6–50.5 h [d]), both under a deadline/STOP wrapper ending Thu 14:30Z;
  - a **draft, unsigned** pre-registration (`tests/fixtures/tree_train_prereg.json`: K7/K8 in
    [S43f]'s rule form).

  **Not launched**: the final sha waits on D27 (the training mask made render-safe like the
  sampler's), which is frozen behind node1's pressure. The orchestrator will not launch at 79e50e7.
- **03:15Z — your rulings:** (1) the tree-based spec fills node1 and ws-rtx4090 Tue–Thu, with queues
  requested from the code-tree session; (2) `init_shown` may be held for arm 3's measurement, so the top
  launcher was re-armed as v2 with HOLD support (the first copy launched nothing); (3) manual approval is
  on. **[S43f]'s `score/` is now replaced by the rescore**: byte-identical by `cmp`, the original kept at
  `score.unread-orig-2026-10-11/`, provenance in `score.REPLACED-2026-10-13.txt`, and
  `score-headline/` untouched.
- **03:05Z — [S43h] arms 1–2 launched** (your instruction: "Arm 1 and 2 can already start"). The
  maintainer's signature for arms 1–2 is in `config/gates.toml` at `ae7ffc8` (post-mortem session; arm 3
  is explicitly not signed). Placement is `orch/s43h-placement` `243c66e`: each shown tier is admitted
  on exactly its two cards and pinned by a test, with four queues at timeout 4 d and `--resume`. The
  unit suite gives 4,945 passed / 0 failed. Merged with the stanza at `2653fc8`, pushed, and shipped
  to third. The view sha matches node1's.
- **X-062 retired (your ruling: "S43h replaces S43g", 13 Oct ~01:45Z).** The [S43g] marker was never
  created. At ~01:50Z the orchestrator stopped X-062's two held supervisors on third (pids
  1095091/1095092), so a stray marker can no longer start it. Their unused resume queues are in
  `third:~/scmd/quarantine/x062-retired-2026-10-13/`. Code and list stay on `orch/v5e-foundation-pilot`.
  The register now carries X-062 as **SUPERSEDED by [S43h]**.
- **[S43h] was drafted** by the post-mortem session. It has three arms, each against [S43f]'s reused
  `none`:
  - `lean_core_shown`: the 164 constants shown as slots, with a static id;
  - `init_shown`: 1,164 Init constants shown the same way;
  - `none_deep`: `none` on a view that also shows structure fields, owners, instances and depth-2
    ancestors.

  Status at signing: code for arms 1–2 is on `v5e/core-shown` with 182 targeted tests and an inert
  proof. Both lists resolve with 0 misses, and R9 at construction is in band (0.045 and 0.033). Arms
  1–2 were signed at `ae7ffc8` and launched (above). Arm 3 is unsigned.
- **CF-18 confirmed and fixed** (`exp/tree-train` `bd0f6dd`, `scmd/train/{ckpt,loop,run}.py`). Before
  it, every resumed flat run restarted its masking stream at the seed. A run that never resumes is
  byte-identical either way; the orchestrator read the diff, and the code-tree session confirmed it.
  [S43f]'s resumed runs were affected, `none` s2 among them. The post-mortem's first assessment is
  "doesn't move D7" (reasoning, recorded as a caveat). [S43h] requires the fix on its launch branch.
  So far it is on `exp/tree-train` and `tt3/fix` only.
- **Memory stalls on node1, 01:19–01:32Z** (PSI full avg60 up to 14%), from scmd-lead's v6a build.
  The code-tree slice froze for 11 min, and the post-mortem session killed its smoke and paused.
  Both resumed under their rules. The code-tree session now runs its rule as a service
  (`treetrain-governor`), and its two Lean passes are approved for ~02:30–05:30Z (stop by 07:30Z).
- **Carried from 12 Oct:**
  - `origin/main` carries everything merged that day;
  - 10 idle worktrees were removed;
  - [S43f]'s headline is written up (post-mortem: D7 = `none`);
  - the previous orchestrator's scorer-flag defect is recorded;
  - v6b finished and holds nothing.

---

## 4 · What is not claimed

- **No result is read by this role.** `l1seq160`'s 200-target scores and the [S43f] headline are
  quoted only from the post-mortem's write-up. The 1,000-target scores go to the post-mortem session
  when they land.
- **[S43h]'s end times are derived** from [S43f]'s run lengths on the same cards. `init_shown`'s start
  depends on `l1seq160`'s end. Arm 3's cost (3–4 d) is the draft's estimate, and its 16 GB fit is
  unmeasured.
- **The [S43h] runs' training store is not read here** beyond the start record. The
  launch checks are the arm and core-list fields, as the post-mortem session asked.
- **The `l1seq160` end is derived** from 8 h of chunk completions.
- **The agenda:** this session's calendar connector does not load. The previous orchestrator's
  events stand, and no new event exists for `l1seq160`'s end or for [S43h].
