# SCMD fleet — the week ahead · 2026-10-17 (21:20Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f (role taken 2026-10-17 10:10Z). Today's 10:30Z
and 12:45Z decks are in git history (`dadac5e`, `0c1a3b8`).

**Your standing instructions, unchanged.** *"Schedule as needed."* · [S43h]'s evaluations are the priority · read at
**epoch 100 and each run's minimum-validation-loss epoch**, n = 160 per group. **node1's driver: "Leave it, I'll
handle it"** (17:00Z).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **node1 has been dark since 20:05Z on the driver mismatch**, and everything on its lane after that slides by the
  outage. The chart assumes a fix by **Sun 08:00Z**; that is an assumption, not an ETA.
- **[S43h] epoch-100 headline for arms 1–2 + `none`: scored at 13:42Z.** Minimum-loss groups: **3 of 6 verified**
  (lean_core_shown s1 e99 and s2 e92, init_shown s2 e95); `none` s2 e98 is drawing on ws-rtx4090 (~22:45Z); `none`
  s1 e99 and init_shown s1 e99 wait for node1 (~14 h of drawing once it answers).
- **Arm 3 is unchanged: epoch 100 Tue ~17:10Z (s1) / ~19:30Z (s2)** [d], stanza drawn ~Wed 10:45Z, provided node1
  is fixed by Tuesday.
- **ws-rtx4090 starts X-066 by itself after tonight's draw.** top GPU1 has X-075 6+5 queued behind arm 3 s1.
  third stays out (no reboot since 10:15Z, still idle).

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **node1's driver** (you are handling it). Every hour it stays down delays seed 1's last two min-loss groups by an hour; **past ~Sun 15:00Z, X-067 seed 2 misses its queue's start window** (Mon 12:00Z) and needs another re-dated copy; **past Tue ~17:10Z, arm 3 s1's validation passes and draws stall too** | node1, now | — | System package state on node1. |
| 2 | **Hold NVIDIA packages from unattended-upgrade** on node1, ws-rtx4090 and top. Both workstations run it too | prevents a repeat on any card | none | Host configuration. |
| 3 | **The min-loss read needs a scorer extension** (unchanged). `v5e-score` reads only epochs 16, 50 and the last | — | ~hours of the [S43h] owner's work | It decides what is compared. |
| 4 | **third: retire it, or have someone look at it** | third's two GPUs | — | Hardware, and the box owner's. |
| 5 | **Tree-train: the e100 reads for X-066/X-067**, and X-068 s2 | ws-rtx4090 Tue 02:30–19:30Z, both 4090s from Wed | ~7 h per group | Draw launchers for them do not exist. |

**Recommendation:** 1 before Sunday afternoon; 2 the same day, so it cannot happen on a workstation mid-run.

---

## 3 · What changed since 12:45Z

- **The headline score landed at 13:42Z**: `score-headline/` from all six epoch-100 verdict files, 0 conflicts. Exit 1
  is `eval.s43h_runs_complete` reading 6 of 8 — arm 3 is not drawn yet. Every other row passed its own check.
- **Drawn and verified:** lean_core_shown s1 e99 (node1, 24,692 s, verified 21:00Z); init_shown s2 e95 (ws-rtx4090,
  verified 20:29Z after 16,652 s of verification).
- **Broke: node1's NVIDIA userspace.** unattended-upgrade installed driver 615 at 13:51Z over the loaded 610.57.04
  module, so no new CUDA process can start. The draw already running finished; the launcher then saw the error as a
  busy card and is waiting, so nothing half-ran. You chose to handle it.
- **Repaired: `fleet.py scan` silently dropped node1** when nvidia-smi answered with an error, which hid the outage.
  It now prints a `DRIVER` row and counts the card as dark.
- **Built at your request:** the [S43h] artifact (loss curves, pass@k), in Dropbox as
  `scmd-s43h-curves-2026-10-17.html`.
- **No reboot** on node1, ws-rtx4090 or top. third: none since 10:15Z.

---

## 4 · What is not claimed

- **This deck reads no result.** The scorer's rows and the curves are in the artifact, which quotes the scorer
  verbatim and recomputes only pass@k at other k with the same estimator (it reproduces pass@32 to 6 decimals).
- **The min-loss comparison does not exist yet**: three groups are missing and the scorer does not read those epochs.
- **node1's times are conditional** on a driver fix; the Sun 08:00Z start is a placeholder.
- **v7 (the arm-3 draw launcher) has not fired** on a real checkpoint; first test Tue ~17:10Z.
