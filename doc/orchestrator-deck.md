# SCMD fleet — the week ahead · 2026-10-28 (00:40Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f; its previous deck is in git history (`4ff3a6d`).

**Your instructions.** *"Pending evaluations first"* · *"K7/K8 tail first on ws-rtx4090"* (the previous holder's record) ·
**close v5e before v6: get the K7/K8 tree scores** (2026-10-26) — **DONE, scored 2026-10-27 23:58Z** · X-072 s1 and X-074 s1
to third (2026-10-27).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself. **Outlined** =
proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **All 6 fleet cards work.** hyperlolipop (your laptop) is idle, as usual.
- **top frees this morning on both GPUs with no queue**: GPU0 ~03:00Z (X-071 s2 ends) and GPU1 ~04:20Z (X-072 s2 ends)
  [measured step rates]. That is §2's row 1.
- **third** trains X-072 s1 (GPU0, ~Thu 29 14:00Z) and X-074 s1 (GPU1, ~Thu 29 19:00Z); **ws-rtx4090** X-074 s2 (~Thu 29 03:00Z).
- **node1 runs Stage B**: 55/88 draw jobs and 17/51 verifies, 0 failures; at the last 10 h's pace ~Fri 30 06:00Z [measured pace].

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **What follows the K7/K8 read on top's two cards** (free ~03:00Z / ~04:20Z today): gen-1 arms (needs row 2), the tree-train session's next arms after K7/K8, or Stage B overflow | top ×2, then third and ws-rtx4090 from Thu | — | Priority between campaigns, and K7/K8's consequences are the campaign's and yours. |
| 2 | **Link the v6b view and make the MC-01…MC-15 rulings** so gen-1's A0 (X-081) can launch | any card from today | ~2–4 card-days per seed | The integrator's merge and your rulings. |
| 3 | **node1's memory**: a Memtest86+ pass is still owed (non-ECC, POST memory errors, one SIGSEGV on 25 Oct) | — | an overnight with node1 dark | Hardware, and when. |

**Recommendation:** 2 — v5e is closed; the gen-1 rulings are what lets two cards that free today take v6 work.

---

## 3 · What changed since the 27 Oct 12:40Z deck

- **K7/K8 SCORED (23:58Z), v5e's last open measurement.** The final job (X-066 s2 flat) spent ~13.7 h bisecting candidates
  that hang the Lean kernel inside one module (`MeasureTheory.Measure.Typeclasses.Finite`, 160 candidates for one target);
  it finished rc 0 at 23:44Z in 54,201 s. tt-score at 6/6: every validity row passes (gold control 0.997, 1 unverified of
  960,000, 0 conflicts). By the signed rule **K7 and K8 both read `FIRES`**. Artifact:
  `/data/scmd/data/tt_v1/score/tt-score/SUMMARY.json`; the reading is WP-M's and the tree-train session's.
- **A race verify** of that job (WP-S4's new driver: heavy packing + shared bisect at arity 16) runs beside it as an identity
  check only — the campaign's own verify won. WP-M compares the two files one-for-one when it ends; the result matters for v6,
  whose launcher now defaults to that driver. **E3** finished all three modes (rc 0).
- **TRM complete** (27 Oct 11:37Z): all 18 runs and both delegated evals on the laptop; third released.
- **X-074 s1 moved to third GPU1** (your ruling): the first launch refused itself at the host's tier guard; `ar40m-v5e` was
  admitted there (`2c2dc6e`, 287 unit tests pass) and r2 trains at 781 ms/step. **X-072 s1** trains on third GPU0.
- **No reboot** anywhere (node1 up since 17 Oct; ws-rtx4090 and top since 15 Oct; third since 23 Oct).

---

## 4 · What is not claimed

- **No interpretation of K7/K8.** The deck quotes the rule's output; what it means for the tree-train programme and v6 is
  WP-M's and the tree-train session's to write, and yours to decide.
- **No Stage B, E3, race or gen-1 result is read here.**
- **Every time after now is derived**, and each states its basis in the schedule.
