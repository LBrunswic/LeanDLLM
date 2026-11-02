# SCMD fleet — the week ahead · 2026-11-02 (12:40Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f; previous deck in git history.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself. **Outlined** =
proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **All 6 fleet cards work, plus 4 rented Vast 4090s** drawing A0's 1× read. No reboot since the last deck.
  - The trainings are on rate. Epoch 90 lands ~Thu 5 Nov for A1, ~Sat 7 for A0, ~Mon 9 for A4 and A8 [d].
  - A4's 1× checkpoint is due ~18:00Z today, A8's ~22:00Z. Their three rentals start themselves then, credit
    permitting.
- **node1** draws A1's 1× headline at torch 2.11: a 5 h prefix, then the 849-target suffix to ~Tue 11:30Z. The
  assembly into the campaign then runs on its own. After that come perf/draw-speed (a) and (b) to ~Wed 00:00Z, then
  X-096 if signed.
- **The long pole is A0's headline on va0a**, a 300 W-capped host. It is at 45,439/153,760 and lands ~Thu–Fri. A
  suffix split across 2–3 cards, by the method that rescued A1, is proposed to the V6b specialist and would bring it
  to ~Tue. The other A0 jobs end between today ~14:30Z and Tue ~12:00Z.
- **ws-rtx4090:** X-072 s2 is drawn and verified (05:43Z). s1 runs at ~3,345 cand/h to ~Wed 04:40Z, later than the
  Tue estimate.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Top up Vast credit** | $26 left. It runs out ~19:30Z once A4/A8's rentals start, and they need ≥$15 to start at all | ~$150 for the rest of the 1× reads; more for the 3× | Billing. |
| 2 | **Sign X-096** (spec §4; CODE READY; R1–R5 green) | node1 from ~Wed 00:00Z | ~39 card-h [owner, d] | Your hypothesis. |
| 3 | **[S50b] bridge reference**: re-draw under bf16+cap (~4–5 h on a 4090; V6b specialist recommends) or `--no-bridge` | before any [S50b] queue | 4–5 card-h | Your ruling. |
| 4 | **Rented 5090s for the trainings?** (1.67× a 5080, measured) | campaign ends ~Sat 7 instead of ~Wed 11 Nov [d] | ~$300 | Moves training arms mid-run. |
| 5 | Push the local commits (specialist's branches; perf/draw-speed) · the [S50]/[S50b] signature · third GPU0 cooling · node1 Memtest | — | — | Unchanged. |

**Recommendation:** 1 before 18:00Z, so the A4/A8 rentals actually start.

---

## 3 · What changed since the 2 Nov 00:45Z deck

- **A1's draws.**
  - The 2.10 file was fully recovered and verified: 959/959 same-host overlap, every in-process figure exact.
  - node1 at torch 2.11 matched the rental va1a 1,280/1,280, so node1 took the 2.11 headline and va1a was destroyed.
  - A1 c1 finished on va1b (153,760 lines, sha OK), and va1b was destroyed.
- **My second error.** I stopped node1's A1 headline after 5 h, believing it was 12 min, to slot X-096's smoke r2.
  The 18,874 lines are kept. The suffix re-draw plus assembly costs ~4 h net instead of ~35 h.
- **X-096:** r2 passed, all of R1–R5 green, CODE READY in main's register (`9adb353`).
- **perf/draw-speed (Leo's rulings).** bf16 plus a step-256 cap are the default for [S50b] onward, ~6× per card [d].
  Its node1 identity, throughput and bf16 control queues are chained behind A1's tail.
- **X-072:** s1 is back on ws-rtx4090. The rental drew 2,760/h against ws-rtx4090's ~3,350–4,025.

---

## 4 · What is not claimed

- **No gen-1, X-072, X-096 or perf-draw result is read here.** Every rental and node1 ETA is derived from measured
  rates that swing with the targets drawn.
- **The A0 headline split is a proposal, not placed.**
