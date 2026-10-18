# SCMD fleet — the week ahead · 2026-10-18 (10:05Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f (role taken 2026-10-17 10:10Z). Yesterday's decks
are in git history.

**Your standing instructions, unchanged.** *"Schedule as needed."* · [S43h]'s evaluations are the priority · read at
**epoch 100 and each run's minimum-validation-loss epoch**, n = 160 per group.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **Arms 1–2 + `none` are one group from fully drawn**: `none` s1 e99 finishes on node1 ~12:05Z today [d], then
  X-067 starts by itself. Minimum-loss groups verified: **5 of 6**.
- **Arm 3 is on rate: epoch 40 on both seeds; epoch 100 ~Tue 16:35Z (s1) / ~19:20Z (s2)** [d, 24 h of archive
  timestamps], whole stanza drawn ~Wed 12:40Z.
- **ws-rtx4090 runs X-066 seed 2 to completion (~Tue 01:30Z), then sits ~18 h** until arm 3 s2 lands; tree-train
  has no draw launcher for the X-066/X-067 reads that would fill it.
- **Dark:** third (out of service), hyperlolipop (off the network since before 01:49Z, presumably suspended).

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **The min-loss read needs a scorer extension.** Seed 2 is now complete on every arm, seed 1 by ~12:05Z; `v5e-score` reads only epochs 16, 50 and the last | — | ~hours of the [S43h] owner's work | It decides what is compared. |
| 2 | **Hold NVIDIA packages from unattended-upgrade** on node1, ws-rtx4090 and top | prevents a repeat | none | Host configuration. |
| 3 | **Tree-train: the e100 reads for X-066/X-067** | ws-rtx4090 Tue 01:30–19:20Z, both 4090s from Wed | ~7 h per group | Draw launchers for them do not exist. |
| 4 | **third: retire it, or have someone look at it** (review in chat, 2026-10-17) | third's two GPUs | — | Hardware, and the box owner's. |

**Recommendation:** 1 today, so the min-loss comparison is readable when seed 1's last group verifies this evening.

---

## 3 · What changed since 22:05Z yesterday

- **Your early held-out comparison is done** (you: *"get it done"*). hyperlolipop dropped off the network mid-run;
  node1 redid it between two draws (04:45–05:10Z), 14 none_deep checkpoints, epochs 1–29. Same design
  (`6c720421001cf849`) and identical denominators as `none`'s curve. **Held-out none_deep / none: 0.997–1.003;
  training: 0.89–0.90.** In the [S43h] artifact (Dropbox `scmd-s43h-curves-2026-10-17.html`), new section. It cost
  `none` s1 e99 a 25-min later start.
- **Drawn and verified:** init_shown s1 e99 (verified 08:23Z), `none` s2 e98 (verified 01:46Z). Seed 2 is complete.
- **Finished:** X-066 seed 1 (00:42Z); its seed 2 started immediately.
- **Repaired (mine):** last night's `fleet.py` change printed an unreachable host as a DRIVER fault. An ssh error now
  reads UNREACH.
- **No reboot** on node1 (since your 21:51Z one), ws-rtx4090, top or third.

---

## 4 · What is not claimed

- **The early held-out result is 7 epochs of 100**, report-only, outside `val/loss/`. Arm 3's official full-curve
  pass runs after its epoch 100. Held-out loss is not pass@k.
- **No min-loss comparison exists yet**, and two seed-1 groups (init_shown e99, `none` e99) drew on driver 615 where
  every other node1 group drew on 610.
- **Every time after now is derived** from measured rates and same-card durations.
