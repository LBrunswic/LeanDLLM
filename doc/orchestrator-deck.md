# SCMD fleet — the week ahead · 2026-10-23 (11:45Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session 8134b68f. Earlier decks are in git history.

**Your instructions.** **"Pending evaluations first, then you chose the next training"** (2026-10-22) ·
*"Schedule as needed."* · *"tree pilot is needed."* · *"leverage what we have."*

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself.
**Outlined** = proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **6 of 7 cards work** after third was dark 9.5 h overnight (§3). hyperlolipop is dark on purpose.
- **The K7/K8 headline draws cost ~152 h on node1, not ~28.** The 8-target pilot was 4–9× too fast. Measured: ~32 h per
  tree run and ~44 h per flat run. The queue now ends ~Thu 29 Oct 19:30Z [d]. **ws-rtx4090 can take its tail** after
  X-068 s2 (~Sun 22:00Z), because the pre-registration allows any card of the 4090 class.
- **The WP-M (v6 gen 1) window is cancelled**: you skipped the pre-flight, and K7 keeps node1 through ~Thu 19:30Z.
- **Next training is all on:** X-071 s1 is training (smoke ok). X-071 s2 and X-072 s1/s2 chain from X-075 on Sat; X-068 s2
  chains from seed 1 tonight.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **X-068's draw policy:** the prereg says `sequential`, but the causal tree-AR model can only decode `preorder` (`tree_sample.py:586`; `tt_score.py:641`). No ruling found. | ws-rtx4090 from ~Sun 22:00Z | none | It reads a signed pre-registration. |
| 2 | **Tree printing for scoring:** `v5e-print-trees` exists only on `v6/wp-i-tree` (Lean v4.34). | blocks the K7/K8 read | CPU, ≤ 16 h [design] | Tree-train's code. |
| 3 | **Draw cost:** K7/K8 needs ~6 draws × 32–44 h on the 4090 class (~10 card-days). A larger batch might be faster, but changing it now would make the arms differ in batch, and only you can trade that against the pre-registration's "no sampler knob after seeing draws". | — | — | It touches a signed protocol. |
| 4 | **X-075 6+5 on a 24 GB card** | after K7 | ~61 card-h per seed | Your 10-13 ruling. |
| 5 | **third:** two stops in three days (a console reboot 10-20, an abrupt stop 10-23). It only gets resumable work. | — | — | Hardware the box owner controls. |
| 6 | ~~WP-M's node1 pre-flight~~ — **you skipped it (15:30Z)**; O1/O4 move to the v6 trunk's launch commit | — | — | Decided. |

**Recommendation:** rule on 1 before Sunday 22:00Z. ws-rtx4090 then draws X-068 as soon as seed 2 lands.

---

## 3 · What changed since 22 Oct 22:05Z

- **The K7 draws were relaunched as r2 (`be2d59f`) after the pilot proved 4–9× optimistic.** X-067 s1's tree draw drew
  58,559 valid candidates over 366 targets in 11.75 h (0.72 s each, against the pilot's 0.080) and hit its 12 h timeout.
  X-066 s1's flat draw measured 0.99 s each (pilot 0.234). It was stopped by hand at ~11:30Z before its 30 h timeout cut
  it at ~70%. Both partials have no manifest, so they cannot be scored. They are kept in `/data/scmd/quarantine/`.
  Timeouts are now 48 h / 70 h, and nothing else changed. About 14 GPU-hours were lost to my pilot's sampling choice: its
  first 8 population targets are unrepresentatively short.
- **third stopped abruptly ~02:02Z.** The journal ends with no shutdown sequence (unlike 10-20's console reboot). Both
  X-075 runs' metrics had NUL tails (15,366 and 3,535 bytes). The originals are quarantined, the live files truncated at
  the last complete line, and both runs resumed at 11:31Z from their checkpoints. The old queues' horizon had passed, so
  they run as re-dated copies (`af666fc`).
- **X-075 3+4 s2 completed** on top GPU0. The chain started **X-071 s1** at 04:09Z, and its 400-step smoke passed.
- **WP-M** (v6 gen-1 hardening, maintainer-approved) asked for GPU time. It has a ≤ 4 h node1 window at the first K7
  boundary for O1 (pre-flight) + O4 (micro-v6 smoke). `orch-k7-window.sh` opens it and closes it on `k7-window.DONE`
  or at the cap. O2/O3 are CPU work and wait on the owner of the P2M dump (`scmd-bench-lead/v6-wpd`). **Update 15:30Z: you skipped the pre-flight.** The window watcher is cancelled (`k7-window.STOP`, logged), and the K7 queue keeps node1 straight through, so its tail lands ~4 h earlier (~Thu 29 Oct 19:30Z [d]). O1/O4 wait for the v6 trunk's launch commit, which is where the real tier admission belongs. No overlay was written; WP-M's unapproved draft stays renamed. Three WP-M findings bear on that launch whenever it happens (WP-M's own report; I have not verified them): **V02-01** run provenance records the v5e tokenizer for every v6 run, so the fix must land before the first gen-1 store row; **V07-02** a run launched without `--stop-at-step` overshoots by 2,452 floor-LR steps past 756,900; **V04-01** each epoch start idles the leased card ~8–11 min [d] (fix in batch B13).

## 4 · What is not claimed

- **No K7/K8 result exists.** Reading it also needs the tree printing pass, verification, the tree gold control in the
  campaign directory, and X-068's two seeds.
- **Every time after now is derived**, now from the full-population rates measured overnight.
- **X-071 and X-072 have never run on a GPU.** Their smokes are the first test.
- **Unread report-only rows:** the e16/e50 draws (draw counts not pinned) and X-077 are not scheduled.
- **The calendar is not updated:** `coloc.fourcade@gmail.com` is not reachable from this session.
