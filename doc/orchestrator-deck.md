# SCMD fleet — the week ahead · 2026-10-28 (09:50Z)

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

- **4 of 6 fleet cards work. top is DARK on both GPUs**: X-071 s2 and X-072 s2 completed (epoch-100 checkpoints) ~03:00Z /
  ~04:20Z. You chose gen-1 for them (09:50Z); I asked the V6b specialist for gen1's commit, A0's queues and the exact open
  MC rulings — §2 row 1.
- **third** trains X-072 s1 (GPU0, ~Thu 29 14:00Z) and X-074 s1 (GPU1, ~Thu 29 19:00Z); **ws-rtx4090** X-074 s2 (~Thu 29 03:00Z).
- **node1 runs Stage B**: 69/88 draw jobs and 31/51 verifies, 0 failures; at the last 9 h's pace ~Thu 29 03:00Z [measured pace].

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **The open MC rulings and S50 sign-off for gen-1's A0 (X-081)** — the V6b specialist is compiling the exact list; the v6b view is ALREADY linked (`shards/corpus_v6b_ml_view`, 26 Oct 04:58Z — this row said otherwise until now) and WP-P7 re-pinned every v6 config to it | top ×2 **now**, then third / ws-rtx4090 from Thu | ~2–4 card-days per seed | Your rulings. |
| 3 | **node1's memory**: a Memtest86+ pass is still owed (non-ECC, POST memory errors, one SIGSEGV on 25 Oct) | — | an overnight with node1 dark | Hardware, and when. |

**Recommendation:** 1 — two cards are dark until it is answered.

---

## 3 · What changed since the 28 Oct 00:40Z deck

- **X-071 s2 and X-072 s2 COMPLETED** on top (epoch 100, `step_00252300.done`). Their draws need a 4090 (card-class rule).
- **The flat_ctl s2 race finished** (03:34Z): byte-identical verdicts to the campaign's (62,669 rows, 0 mismatches) in
  20,134 s against 54,190 s — the v6 launcher's new verify default validated on a whole real job (WP-M).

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
