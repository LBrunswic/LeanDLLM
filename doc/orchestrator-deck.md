# SCMD fleet — the week ahead · 2026-10-08

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** (what each GPU does for the next seven days) ·
**decisions that fill the gaps** · **what changed** · **what is not claimed**. Written 2026-10-08
00:40Z on node1. The previous deck is 2026-09-22; the sixteen days between are only partly
reconciled here (section 3 says which part).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — designed work that needs an OK before it launches. **Grey** =
unfilled, and the reason is on hover. Every end time is derived from the run's own metrics:
mean `step_ms` over its last 2,000 steps × the steps left of 252,300.

**What the chart says.**

- **Through Friday the fleet is full.** 6 of 6 training cards run the [S43f] pilot (3 arms × 2
  seeds × 100 epochs, launched 2026-10-07 from `corpus/v5e` `85c2523`). The runs are 13–17% done.
  hyperlolipop is dark.
- **Every end has slipped since yesterday's plan**, by 0 to 8 h. Five of the six cards now take
  6–13% longer per step than they measured at 15:30Z yesterday. The last run, top100 seed 1 on
  third GPU0, now ends **Sat 10 Oct 14:50Z** instead of 06:30Z. The ws-rtx4090 is the only card
  that has not slowed.
- **From Saturday the fleet empties.** The four 5080s free between Sat 00:05Z and 14:50Z, and
  nothing designed is placed after them. node1 and ws-rtx4090 carry the draws until about Sun
  11 Oct 10:30Z, then go dark too. **By Sunday midday no card has anything placed.**
- **The headline is the epoch-100 draws plus Lean verification on node1.** The draws (pass@32,
  the decision metric) end about **Sun 11 Oct 10:30Z**. That time is bound by the slowest training
  run, not by draw capacity. How long verification then takes has not been measured.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Approve the [S43f] draw plan, and say who launches it.** epoch 16 + epoch 100 seed 1 on node1; epoch 50 + epoch 100 seed 2 on ws-rtx4090 | node1 Fri 21:45Z → Sun 10:30Z · 4090 Fri 16:30Z → Sun 02:10Z | ~67 h of 4090 time at the measured 140 ms/candidate | The v5e session placed these blocks and owns [S43f]. It may intend to launch them itself, and two launchers filling one card is the failure this role exists to prevent. |
| 2 | **What the four 5080s do from Saturday** | top:0/1 from Sat ~03:30Z · third:1 from Sat 00:05Z · third:0 from Sat 14:50Z — ~4 card-days each to the horizon | — | Nothing designed and unblocked exists. v6a and D1–D7 are ruled in *after* the pilot (BD-020), and their design is not written. Extra [S43f] seeds would be a design change. |
| 3 | **Moving a draw group to a top 5080** (a permitted draw host) | top:0/1 Saturday | a fit and rate measurement first (18.3 GB peak at batch 64 against 16 GB) | It would **not** bring the headline forward, because the headline waits on top100 seed 1's training. Listed so it isn't proposed again for that reason. |
| 4 | **The experiment register** | — | — | Ids X-001…X-061 are spread over several branches, and [S43f] has no X row on this branch. Merging the registers is a decision about which schema wins. |

**Recommendation:** answer 1 before Friday 16:30Z, when ws-rtx4090 frees. Decide 2 before
Saturday, or four 5080s go dark for most of the week.

---

## 3 · What changed since the last deck (2026-09-22)

- **[S43f] launched 2026-10-07.** The first launch (~14:20Z, launch commit `8d89663`) died at steps 3/13
  on `MfuAboveOne`. It was fixed in `e6af650` and relaunched ~14:45Z. A second relaunch from
  `85c2523` priced MFU at real encoder tokens and moved node1 and ws-rtx4090 to the `scmd-t211`
  env (torch 2.11.0+cu128), because torch 2.10's Inductor failed on the v5e graphs; its queues are
  renamed `-r2`. The third 5080's runs resumed from `e6af650` checkpoints at step 2,523.
- **The epoch-16 stop clause has read all six runs, and none fires.** The bar is
  `pointer_emission_ratio_epoch16_min = 0.5`. Seed 1: none **0.666**, lean_core **0.698**, top100
  **0.705**. Seed 2: none **0.676**, lean_core **0.712**, top100 **0.715**. Each is EMA weights at
  step 40,368 on the final 1,000-row population (sha `6d09b412…`). Source: the pre-registered reader
  `s43f-e16-ptr` → `/data/scmd/data/s43f_v1/ptr/*.json`, 00:18–02:21Z 8 Oct; the unit logged
  "all six read" at 02:36:51Z and exited.
- **The fleet is node1, ws-rtx4090, top (2 GPUs) and third (2 GPUs).** ws-rtx5080-bottom stays
  retired, and [S43f]'s draw hosts are node1, ws-rtx4090 and top.
- **The orchestrator role was unheld from 2026-09-24 until this pass**, and this pass did **not**
  register it (that step is waiting on the maintainer's go-ahead). The 22 Sep schedule (schedule
  round X-029…X-032, noise curriculum X-049…X-053) is replaced by the [S43f] plan the v5e session
  wrote at `corpus/v5e` `4295cef`.
- **Housekeeping:** `main` merged into `p15/round` (`3359d1a`, 4,319 passed / 0 failed). 28 idle,
  clean agent worktrees removed (`.claude/worktrees` 36 → 9.8 GB; branches kept).
- **Not reconciled this pass:** what the schedule round, the noise curriculum and X-056's pass@k
  draws produced between 09-22 and 10-07. Their write-ups are *not located* here.

---

## 4 · What is not claimed

- **No [S43f] pass@k exists yet.** The training store's per-step `ptr_frac_*` was not read: a
  per-step rate over a rare class is noise.
- **The epoch-16 ratios rank no arm.** In both seeds they run none < lean_core < top100, but this
  is a pointer-emission rate, not pass@k.
- **A provenance question for the v5e session:** all six epoch-16 records give the checkpoint's
  `git_sha` as `8d89663` (the first launch commit). The runs were relaunched from `85c2523`, and
  third's two runs resumed from `e6af650` checkpoints. Whether that field records the first launch
  or the code that trained the weights has not been checked.
- **Every end time is derived**, from a 2,000-step mean. The slowdown since launch is unexplained
  (bucket mix, thermals, or contention). If it continues, the ends slip again, and the headline
  with them.
- **The draw blocks are proposed, not committed.** A draw's fit and rate on a 16 GB 5080 is
  unmeasured.
- **Verification time after the draws is unmeasured**, so "the headline result" has no ETA.
- **The six training ETAs are on the calendar**, one event each, at the derived ends above. The
  proposed draws have no event because nothing has launched them. `experiments-overview.html` was
  not refreshed this pass.
