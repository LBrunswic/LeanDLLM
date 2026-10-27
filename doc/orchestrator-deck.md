# SCMD fleet — the week ahead · 2026-10-27 (12:40Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f; its previous deck is in git history (`daaeab2`).

**Your instructions.** *"Pending evaluations first"* · *"Finish X-075 first"* · *"K7/K8 tail first on ws-rtx4090"* (the
previous holder's record) · **third's two 5080s to the TRM benchmark** (2026-10-25) · **close v5e before v6: get the K7/K8
tree scores** (2026-10-26).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by itself. **Outlined** =
proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **All 6 fleet cards work.** third is back on LeanDLLM: **X-072 s1 on GPU0** (10:12Z) and **X-074 s1 on GPU1** (~12:07Z),
  both moved from top on your calls, ~1–2 days earlier. **top frees ~Wed 28 Oct 03:00Z on both GPUs** with no queue —
  §2, row 1.
- **node1 runs Stage B (X-090)** since 01:41Z — 1.5 days earlier than planned, because the K8 X-068 s1 draw ended early.
  47/88 draw jobs and 9/51 verifies are done (11:09Z); ~Wed 28 Oct 18:00Z [d] to finish.
- **ws-rtx4090 trains X-074 s2** since 02:04Z (~Thu 29 Oct 02:40Z [measured ms/step]). **top** trains X-071 s2 and X-072 s2.
- **K7/K8 tree scoring on node1's CPU: 5 of 6 jobs verified** (X-068 s2 done 11:29Z); the last, X-066 s2 flat, has sat on
  call 20/36 since ~10:05Z — by WP-M's reading a bisect of a kernel-hanging candidate, not a stall. E3 took the freed slot.
  Check + score start automatically at 6/6. Time per job is set by how many candidates hang the Lean kernel, not by size
  (X-067 s1: 21.5 h, 63,022 s of it bisecting hangs; X-068 s1: 51 min) — so no date is claimed.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **top GPU0 and GPU1 from ~Wed 28 Oct 03:00Z** (after X-071 s2 / X-072 s2): gen-1 arms, Stage B overflow, or the K7/K8 follow-ups the tree-train session names | top ×2 | — | Priority between campaigns. |
| 2 | **Link the v6b view and start gen-1's A0 (X-081)** — WP-O's post-build list links it; A0 needs a card and the MC-01…MC-15 rulings | node1 after Stage B (~Wed 18:00Z), third, or ws-rtx4090 after X-074 s2 | ~2–4 card-days per seed | The integrator's merge and your rulings. |
| 3 | **node1's memory**: a Memtest86+ pass is still owed (non-ECC, POST memory errors, one SIGSEGV on 25 Oct) | — | an overnight with node1 dark | Hardware, and when. |

**Recommendation:** 2 — linking v6b and the MC rulings is what lets top's two cards take gen-1 work on Wednesday.

---

## 3 · What changed since the 27 Oct 00:45Z deck

- **Stage B launched by itself at 01:41Z** (`orch-stageb-chain.sh`, armed 24 Oct, fired when the K8 X-068 s1 draw was
  terminal). **X-074 s2 launched by itself at 02:04Z** on ws-rtx4090 (`orch-ws-x074-chain.sh`, same pattern).
- **K7/K8 scoring:** X-067 s1 (21.5 h), X-066 s1, X-068 s1 (51 min) and X-067 s2 verified, each with its
  `.meta.json`; X-068 s2 copied from ws-rtx4090 at 02:14Z by lane C and verifying in a parallel lane D since 07:41Z.
  **WP-M corrected its diagnosis**: the slow stretch was bisection of six kernel-hanging candidates, not single-worker
  modules; 7 candidates ended `module_failed`, scored rejected per A2.
- **WP-S3/S4 evidence (verifier fixes for v6, not K7):** E1 and E2 finished — 0 mismatches against the committed
  verdicts, byte-identical between packings; the integrator merged WP-S3 into gen1 (`c5b1a8e`). **E3** (the bisect fix)
  is armed (`orch-e3-gate.sh`) to start in the first verify slot a K7 job frees.
- **X-072 s1 moved from top GPU0 to third GPU0** (your ruling, 10:12Z; queue `4d96716`). Correction: I first proposed
  the X-075 3+4 s1 remainder, but the top rescue queue had already finished it (step 252,300) — X-075 is complete. To keep
  X-072 s1 from training twice, top GPU0's queue supervisor was killed with your OK; X-071 s2's trainer runs on.
- **TRM COMPLETE** (11:37Z): all 18 runs and both delegated full-test evals landed on the laptop; the TRM session confirmed and
  released third. Schedulers exited; the laptop pusher stopped.
- **X-074 s1 moved from top GPU1 to third GPU1** (your ruling; queue `94447d2`); the top GPU1 chain launcher was disarmed
  (12:03Z) so it cannot also start there. Its first launch refused itself at third GPU1's host tier guard (`ar40m-v5e`
  had been admitted only on top GPU1 and ws-rtx4090); the admission was added (`2c2dc6e`, 287 unit tests pass) and r2's
  smoke passed 12:15Z — 781 ms/step measured, ~Thu 29 Oct 19:00Z.
- **No reboot** anywhere (node1 up since 17 Oct; ws-rtx4090 and top since 15 Oct; third since 23 Oct).

---

## 4 · What is not claimed

- **No K7/K8, Stage B, TRM or gen-1 result is read here.** K7/K8 stays UNREAD until 6/6 (tt-score's `runs_complete`).
- **Every time after now is derived**, and each states its basis in the schedule.
- The E1/E2 comparisons are WP-M's; this deck reports only that they were run and what WP-M reported.
