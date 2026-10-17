# SCMD fleet — the week ahead · 2026-10-17 (12:45Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

**12:45Z addendum.** You asked for the X-075 6+5 queue on top GPU1: it is written and armed (decision 3 is done). And third **rebooted abruptly again at ~10:15Z with its GPUs idle**, five minutes after this deck called it clean, so decision 1's recommendation is withdrawn.

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f took the role at 10:10Z (79eac270's heartbeat was
15.5 h old, so no `--force`). The 18:45Z deck of 2026-10-16 is in git history (`36c04ae`).

**Your standing instructions, unchanged.** *"Schedule as needed."* · [S43h]'s evaluations are the priority · read at
**epoch 100 and each run's minimum-validation-loss epoch**, n = 160 per group.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **[S43h] arms 1–2 + `none`: every group drawn by ~Sun 18 Oct 10:10Z** [d] (node1, seed 1); ws-rtx4090 finishes
  seed 2 tonight ~22:45Z. Verification on node1's CPU pool is keeping up (each group 0.5–7 h).
- **Arm 3 slipped ~8 h: whole stanza drawn ~Wed 21 Oct 10:45Z, verified ~Wed evening** [d]. Seed 1 started on top
  GPU1 3 h late (Fri 23:11Z), and with both top cards training they run 1.320 / 1.373 s/step against 1.257 alone, so
  none_deep reaches epoch 100 **~Tue 17:10Z (s1) / ~19:30Z (s2)**.
- **The 4090s are not dark on Tuesday any more.** X-067 (node1) now runs until Tue 15:00Z and X-066 (ws-rtx4090)
  until Tue 17:30Z, which lets **X-066 seed 2 finish** and X-067 seed 2 get ~46 h of its ~48 h.
- **Gaps:** third (out of service, both GPUs, all week);
  ws-rtx4090 Tue 02:30–19:30Z; both 4090s after Wed ~11:00Z beyond X-068 s1 — tree-train has queued nothing there.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **third: return it to service, or retire it.** It rebooted abruptly again Sat ~10:15Z with its GPUs idle (boot record, no shutdown record), so its stops do not depend on load. The X-075 rungs it was queued for (4+7 s1, 3+4 s1, 4+7 s2) are resumable | third's two GPUs, from now | ~2.4 d per rung; a stop costs ≤ 1 epoch | Hardware, and the box owner's; last pass named someone touching it. |
| 2 | **The min-loss read needs a scorer extension** (unchanged from the last deck). `v5e-score` reads only epochs 16, 50 and the last | — | ~hours of the [S43h] owner's work | It decides what is compared. |
| 3 | ~~A re-dated X-075 6+5 queue for top GPU1~~ **Done at your request:** `2026-10-17-top-gpu1-x075-e6d5` (`752154e`), seeds 1 then 2, armed behind arm 3 s1 | top GPU1, Tue 17:10Z → ~Tue 27 Oct | ~3.4 d per seed [d] | — |
| 4 | **Tree-train: the e100 reads for X-066/X-067**, and X-068 s2 | ws-rtx4090 Tue 02:30–19:30Z, both 4090s from Wed | ~7 h per group | Draw launchers for them do not exist; tree-train designs them. |

**Recommendation:** 1 — retire third or have someone look at it; I no longer recommend putting work back on it.
Ask tree-train for 4.

---

## 3 · What changed since 18:45Z yesterday

- **Finished, all [S43h]:** lean_core_shown s1 last two epochs on top GPU1; init_shown s1 e100 (node1, 6.94 h);
  init_shown s2 e100 and lean_core_shown s2 at its min-loss epoch (ws-rtx4090); validation passes for every arm-1/2 and
  `none` run, so **every arm-1/2 argmin is on disk**; verification of lean_core_shown s2 e100 and e92 and init_shown s2 e100.
- **Running:** node1 draws lean_core_shown s1 e100 (since 06:22Z); ws-rtx4090 draws init_shown s2 at its min-loss
  epoch (since 08:44Z); top GPU0/GPU1 train arm 3 s2/s1 (epochs 15/14 at 09:38Z).
- **Nothing died.** No reboot on node1, ws-rtx4090 or top since the Thu power loss. third has not rebooted since 18:28Z Fri.
- **Repaired before it bit — the arm-3 seed-1 draw launcher would have waited forever.** v6 still asked
  ws-rtx5080-third for none_deep s1's epoch-100 checkpoint after the run moved to top. **v7** (`orch-s43h-draws.v7.sh`)
  points at top and uses node1's `ckpt-archive/` copy (hard-linked into `ckpt/`), so a min-loss epoch the workstation's
  retention deleted is still drawable. Both arm-3 launchers now run v7.
- **Launched / re-dated (on "schedule as needed"), branch `orch/tt-2026-10-16`, pushed:** `5212248` X-067's node1 queue r3
  (deadline Tue 02:00Z → 15:00Z, start window → Mon 12:00Z); `5f02a88` X-066's ws-rtx4090 queue r2 (Mon 22:30Z → Tue
  17:30Z, window → Mon 12:00Z). Each is a renamed copy differing only in those fields; 287 host/queue/tier tests pass;
  `supervisor check` passes on each card. The four [S43h] draw launchers were restarted to name the new queues. Each
  arm-3 launcher gates on its card's tree-train supervisor, so a draw and a trainer never share a card.
- **12:45Z: X-075 6+5 queued on top GPU1** (`752154e`, pushed; checkout `~/LeanDLLM-tt-752154e` on top, clean; `supervisor check` passes there). One queue carries seed 1 then seed 2 and replaces the 2026-10-13 s1 queue (window closed) and the 2026-10-16 s2 queue. Job ids, argv and config are unchanged. The stale chain launcher was stopped and a new one now waits for none_deep s1's epoch 100. Seed 1's aborted one-minute start of Fri 18:04Z left no checkpoint, so it resumes from scratch, and the training code is identical to that start's.
- **Found, not fixed:** the arm-3 s1 chain launcher on top GPU1 failed at 19:50Z Fri (its log path held the queue's
  `../` path) and the run was started by hand at 23:11Z.

---

## 4 · What is not claimed

- **No result is read.** The argmin epochs (s1: 99 for all three; s2: 92, 95, 98) are chosen mechanically by
  `orch-s43h-valloss.sh`; this deck reports the epoch chosen, never a loss, an acceptance count or a score.
- **The selection rule differs by arm** (your ruling): `none` and arm 3 over 100 epochs, lean_core_shown and init_shown
  over their 33–35 retained checkpoints.
- **Every time after now is derived**: arm-3 rates from the archive log's checkpoint timestamps (11 per run since
  midnight), draw durations from same-card siblings (6.94 h node1, ~6.95 h ws-rtx4090). Min-loss draw times are an upper bound.
- **v7 has not yet fired** on an arm-3 checkpoint; its first real test is Tue ~17:10Z.
- **The agenda** carries this deck's ETAs: five events moved (both seeds' arm-1/2 draws, X-066 s2, both arm-3 ends).
