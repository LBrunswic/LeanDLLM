# SCMD fleet — the week ahead · 2026-10-19 (12:30Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f (role re-registered 12:15Z; its heartbeat had gone
stale over Sunday). Earlier decks are in git history.

**Your instructions.** *"Schedule as needed."* · [S43h]'s evaluations are the priority · **"tree pilot is needed"**
(today, 12:20Z) — X-067 seed 2 goes back on node1 now, ahead of X-068.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **node1 was dark 01:53–12:20Z (10.5 h).** X-067 seed 2 died on its own guard and its queue recorded it terminal, so
  nothing restarted it; it is running again since 12:20Z, cut Tue 15:00Z for arm 3's draws, and finished afterwards.
- **Arm 3 is on rate: epochs 67/69; epoch 100 ~Tue 16:30Z (s1) / ~19:30Z (s2)** [d, 26 h of archive timestamps];
  stanza drawn ~Wed 12:35Z.
- **X-066 seed 2 ends ~Tue 02:05Z** [measured 0.704 s/step]; ws-rtx4090 then idles ~17 h until arm 3 s2 lands.
- **X-068 now starts ~Thu 09:40Z** (after X-067 s2's remainder), not Wed. Dark: third, hyperlolipop.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Confirm the recompile-limit wrapper for the tree arms** (tree-train's owner). It is a launch-time change only (limit 8 → 64), no arithmetic, disclosed in the queue notes; seed 1 ran with 8 | X-067 s2 and X-068 | none | The tree campaign's code; the owner may prefer a fix in `compile_model`. |
| 2 | **The min-loss read needs a scorer extension.** All six min-loss groups are verified | — | ~hours | It decides what is compared. |
| 3 | **Tree-train: the e100 reads for X-066/X-067** — X-067 s1 is now at epoch 100 | ws-rtx4090 Tue 02:05–19:30Z | ~7 h per group | No draw launcher exists. |
| 4 | **Hold NVIDIA packages** from unattended-upgrade on node1, ws-rtx4090, top | prevents a repeat | none | Host configuration. |
| 5 | **third: retire or repair** | third | — | Hardware. |

**Recommendation:** 3 — X-067 s1's e100 read would fill ws-rtx4090's Tuesday gap and is the first tree result.

---

## 3 · What changed since 10:05Z yesterday

- **Finished:** X-067 seed 1, all 100 epochs (00:14Z). `none` s1 e99 verified (15:19Z Sun): **all [S43h] arm-1/2 and
  `none` groups are drawn and verified.**
- **Died:** X-067 seed 2 at 01:53Z, step 7,568 (epoch 3). Mechanism: torch's dynamo `recompile_limit` is 8;
  `decode_tree` recompiles per (canvas length, K) bucket, seed 2's data order met a 9th shape, dynamo fell back to eager,
  and `scmd/model/scmd.py`'s A1 guard refused (correctly — eager flex backward is what OOMed the first smoke). Not a
  reboot, not a cap.
- **Repaired and relaunched:** X-067 s2 from its step-5,046 checkpoint through a `python -c` wrapper that sets
  `recompile_limit = 64` and runs `scmd.train.run` unchanged (`562923f`, queue `…-x067-s2-r4`). A post-arm-3 queue
  (`…-x067-s2-then-x068`) finishes s2 and then runs X-068 with the same wrapper; the arm-3 s1 draw launcher was re-armed
  to gate on r4 and start that queue. 287 queue/host tests pass; `supervisor check` on both.
- **Your questions on Sunday:** the early none vs none_deep held-out comparison, its extension to epoch 40, and a
  training-row control — under one measurement the two arms do not differ on seen or unseen rows; the 0.89 is in the
  logged training loss only (artifact `scmd-s43h-curves-2026-10-17.html`).
- **No reboot** anywhere since node1's Sat 21:51Z.

---

## 4 · What is not claimed

- **X-067 s2 has not yet passed step 7,568 with the wrapper** at the time of writing (check armed).
- **The training-loss mechanism** (batching/padding) is a lead, not measured.
- **Every time after now is derived** from measured rates and design estimates.
