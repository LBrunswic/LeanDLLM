# SCMD fleet — the week ahead · 2026-10-09

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** (what each GPU does for the next seven days) ·
**decisions that fill the gaps** · **what changed** · **what is not claimed**. Re-timed 2026-10-09
12:40Z on node1; first written 2026-10-08 00:40Z. The previous deck is 2026-09-22, and the sixteen
days between are only partly reconciled here (section 3 says which part).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — designed work that needs an OK before it launches. **Grey** =
unfilled, and the reason is on hover. Every training end is derived from **wall-clock** progress:
the steps each run advanced between the 8 Oct ~00:05Z and 9 Oct ~12:10Z observations of its
`metrics.jsonl`. The 8 Oct deck used `step_ms` alone, which leaves out checkpoint pauses and put
lean_core seed 2 2.5 h early.

**What the chart says.**

- **All six runs are 66–87% done, and they finish between tonight and Saturday morning.**
  lean_core s2 (ws-rtx4090) ends ~19:00Z today; top100 s2 (node1) ~21:05Z; none s2 (third:1)
  ~23:35Z; none s1 and lean_core s1 (top:0/1) ~02:55Z Sat; and top100 s1 (third:0) — the last —
  **~09:55Z Sat**, five hours earlier than the 8 Oct deck said. Its step rate recovered from 1,031
  to ~922 ms. hyperlolipop is dark.
- **The first card to free is ws-rtx4090, ~19:00Z tonight, and nothing is set to start on it.**
  The v5e session built the draw driver (`tools/v5e_draw_group.sh`, `88f150a`) but no queue or
  launcher. That makes decision 1 below due today.
- **From Saturday morning the four 5080s have nothing placed.** node1 and ws-rtx4090 carry the
  draws until ~04:40Z (4090) and ~06:45Z (node1) on **Sun 11 Oct**, then go dark too.
- **The epoch-100 draws end ~06:45Z Sun**, 3¾ h earlier than the 8 Oct deck said. They are now
  bound by node1's draw queue, not by training: top100 s1's checkpoint is on node1 ~10:55Z Sat, and
  node1 is busy with the epoch-16 draws until 12:05Z. How long Lean verification takes afterwards
  has not been measured.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Approve the [S43f] draw plan, and say who launches it — due ~19:00Z TODAY.** Epoch 16 + epoch 100 seed 1 on node1; epoch 50 + epoch 100 seed 2 on ws-rtx4090 | 4090 Fri 19:00Z → Sun 04:40Z · node1 Fri 21:05Z → Sun 06:45Z | ~67 h of 4090 time at the measured 140 ms/candidate | The v5e session placed these blocks and owns [S43f]. It may intend to launch them itself, and two launchers on one card is the failure this role exists to prevent. Ready to go: `tools/v5e_fleet_sync.sh ckpt ws-rtx4090 50`, then `tools/v5e_draw_group.sh 50 1` and `… 50 2` on the box. |
| 2 | **What the four 5080s do from Saturday** | third:1 from Fri 23:35Z · top:0/1 from Sat 02:55Z · third:0 from Sat 09:55Z — ~4–5 card-days each to the horizon | — | Nothing designed and unblocked exists. v6a and D1–D7 are ruled in *after* the pilot (BD-020), and their design is not written. Extra [S43f] seeds would be a design change. |
| 3 | **Move the epoch-16 draws to a top 5080** (a permitted draw host) | top:0/1 from Sat 02:55Z | a fit and rate measurement first (18.3 GB peak at batch 64 against 16 GB) | It now **would** bring the seed-1 headline forward, but only by ~70 min (node1 could start it at 10:55Z instead of 12:05Z). Probably not worth the measurement. |
| 4 | **The experiment register** | — | — | Ids X-001…X-061 are spread over several branches, and [S43f] has no X row on this branch. Merging the registers is a decision about which schema wins. |

**Recommendation:** answer 1 before 19:00Z today, or ws-rtx4090 sits idle from tonight. Decide 2
before Saturday, or four 5080s go dark for most of the week.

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
- **9 Oct 12:17Z — a false alarm, recorded.** `fleet.py scan` showed ws-rtx4090 at 0% with its
  trainer resident. It was the epoch-87 checkpoint save (`step_00219501`, written that minute).
  Utilisation was back to 80–89% within 20 s, and the box has been up 43 days.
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
- **Every end time is derived**, from 36 h of wall-clock progress. Per-step rates moved by up to
  13% in both directions over the first two days for reasons not established.
- **The draw blocks are proposed, not committed.** A draw's fit and rate on a 16 GB 5080 is
  unmeasured.
- **Verification time after the draws is unmeasured**, so "the headline result" has no ETA.
- **The six training ETAs are on the calendar**, one event each. Events whose ETA moved by more
  than 30 min were re-timed on 9 Oct. The
  proposed draws have no event because nothing has launched them. `experiments-overview.html` was
  not refreshed this pass.
