# SCMD fleet — the week ahead · 2026-10-30 (00:40Z)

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

- **All 6 fleet cards work** (00:37Z 29 Oct: A0 step 27,109, A1 33,019, 0 compile events). **Gen-1 is TRAINING on top** since 15:00Z: A0 (X-081) on GPU0 and A1 (X-080, the bridge check)
  on GPU1. Both pre-flights passed — A0 1,174 ms/step and 9.66 GB, A1 872 ms/step and 9.35 GB on the 16.3 GB card
  (read-preflight). Resumed 18:26Z on the compile fix: **1× checkpoints (the first [S50] read) ~Sat 31 Oct 05:30Z (A1) and
  ~Sat 31 Oct 23:30Z (A0); epoch 90 ~Thu 5 Nov 13Z (A1) and ~Sat 7 Nov 13Z (A0)** [d: 866 / 1,140 ms/step measured after the
  resume, plus reads; V6b specialist]. (An earlier version said "Fri 31 Oct" — 31 Oct is a Saturday.)
- **Pointer-channel watch** (the V6b specialist's ask, GAP-RUNS-016's lesson): at A0's step 10,000 (~18:30Z) the bucketed
  pred/gold pointer ratio is checked; below ~0.1 I stop and tell you before the trunk runs on.
- **ws-rtx4090 draws the flat variants' epoch-100 sets** since 03:21Z (your ruling): X-074 s2 → s1 → X-071 s1, s2 → X-072 s2, s1,
  n = 160 at X-066's K7 protocol, reads pre-registered by WP-M (report-only). ~4.9 card-days → ~Tue 3 Nov [measured rates]; each
  job is rsynced to node1 and verified there by `orch-flatvar-driver.sh`.
- **third GPU1 is DARK since ~20:30Z** (X-074 s1 completed; its checkpoint is on ws-rtx4090, drawing since 23:35Z); **GPU0 frees
  ~01:00Z** (X-072 s1). Nothing is queued on third — §2 row 2.
- **X-094 (competitor benchmark)**: Claude pilots done on the default account (two jobs exit 2 on 1–4 errored calls of 200);
  open-weight GPU pilots fire on node1 ~09:15Z after the vb2 re-run (amendment-2 re-cut, or BASE-only fallback).
- **node1 runs Stage B**: 82/88 ok, 3 timed out (vb2 kcap8 / kcap16 / kfill128 — budgets too short; re-queued on measured rates,
  kfill128 as a 160-target subset by your ruling, a disclosed deviation). After the last 3 screen jobs (~16:00Z): **X-093's GPU
  smoke** (~1.5 h; tree GRPO commit policy on frozen X-067), then the vb2 re-run (~16 h) — one chain.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **The [S50]/[S50b] signature** (draft `doc/v6-gates-draft-2026-10-19.toml` on gen1): Holm family, decision_stratum all vs 8+, min_abs_gain 0.02, the bridge at 1×, tree gold control per slice. Not needed to LAUNCH (R22) — needed before the first read at epoch 30, ~2.3 days into the runs | needed by ~Sat 31 Oct 05Z (A1's 1×), A0's ~Sat 31 Oct 23:30Z | — | Your signature. |
| 2 | **What third's two cards take from tonight** (GPU1 ~20:30Z, GPU0 ~Fri 00:00Z): the next gen-1 placements (A8 / A1b / A5 / A4 — the V6b specialist; A4 needs expandable_segments on a 5080), or hold | third ×2 | ~2–10 card-days per arm | Priority between campaigns. |
| 2b | **X-093's full run** (~2 card-days on node1), once its smoke is read (go/no-go from its session) | node1 from ~Fri 30 10:30Z | 2 card-days | A new training spend. |
| 3 | **node1's memory**: a Memtest86+ pass is still owed (non-ECC, POST memory errors, one SIGSEGV on 25 Oct) | — | an overnight with node1 dark | Hardware, and when. |

**Recommendation:** 1 — sign before Friday so the epoch-30 read is not held.

---

## 3 · What changed since the 28 Oct 00:40Z deck

- **X-093's GPU smoke ran** (16:29–16:43Z): parity, prescreen, train, resume ok; **smoke-eval failed** on a missing
  `--policy-ckpt`/`--untrained-ok` flag. Its design session is gone — the re-run and the full run are your call.
- **X-094/X-095 designed, settled and piloted** (V6b specialist, `bench/x094-competitors`): Claude arms on the default
  (chopinsatie) account only (your instruction); amendment 2 adds in-file context to OPEN prompts after the pilot showed
  competitors proving blind (75% of v5e gold proofs cite an earlier in-file constant).
- **Stage B vb2 re-run**: kcap16 ok 19:40Z, kcap8 ok 00:26Z; the kfill128 subset runs now.
- **A supervisor hazard** (V6b specialist): a job that hits `timeout_s` while wrapped in `run_until` orphans its trainer on the
  GPU. Nothing current is exposed; every queue I place keeps its own deadline below `timeout_s`.

- **Flatvar draws launched on ws-rtx4090** (03:21Z): three finished checkpoints copied from top (sha256 equal on every hop).
  My driver hung in its launch ssh until 08:56Z — the draws ran, but copy / rsync / verify waited; fixed and re-armed.
- **Stage B**: vb2 kcap8, kcap16 and kfill128 timed out (budget 56 min vs. measured 3–25 h at capped / filled slots); re-run
  queue `5df9d25`/`cb60b57`. **X-093's GPU smoke** slotted after Stage B on node1 (frozen checkout `41fd127`).

- **Gen-1 trunks restarted on the fixed code (your OK).** The step-0 held-out eval exhausted torch.compile's recompile limit, so
  both trunks ran the decoder's flex cross-attention UNFUSED from step 1 (A0 1,418 vs 1,174 ms/step, A1 1,204 vs 872; VRAM
  13.6 vs 9.7 GB) — found by the V6b specialist. Both were stopped at their first checkpoint (step 8,282, 18:25Z) and resumed
  18:26Z on `f143314` (the integrator's fix `a0f8512`: recompile budget 64 + a CompileWatch that records any recurrence;
  pushed with gen1 on your yes). Verified: 336k / 350k tok/s and 0 recompile events. (An interim 21:40Z note claimed a ~14 GB resume spike: WRONG — those rows were the OLD processes', which ran
  past 8,282 before the STOP (A0 to 8,309, A1 to 9,680; metrics.jsonl keeps both processes' rows). New processes only: peak
  allocation 10.30 / 9.82 GB, 0 compile events through the 20k read — V6b specialist.) What IS tight is the allocator's
  RESERVE: nvidia-smi shows 13.8 / 15.2 GB held on the 16.3 GB cards (fragmentation across bucket shapes); not an OOM by
  itself, and not logged by any run row. Wider arms on a 5080 (A4) get `expandable_segments:True` in pre-flight and trunk. **Disclosure:** steps
  1–8,282 of both arms ran the unfused kernel (same function, rounding-level difference, identical in both arms).
  The pointer channel is healthy (pred/gold 0.62 / 0.69 at steps 7,501–10,000; v5e's reference 0.64).

- **GEN-1 LAUNCHED (15:00Z).** Placement commits `9c06fc4` (admissions + pre-flight queues) and `414b12e` (training queues
  from the measured ms/step), both by the V6b specialist and pushed with gen1 `38d3224` on your yes. Both 400-step pre-flights
  ok (14:54Z/14:56Z). A0 is 1.35× slower per step than A1 because its steps carry 1.26× the tokens (it keeps the rows A1's
  family filter drops); tokens/s are within 5%.

- **Gen-1 placed (your 12:40Z answers):** no MC ruling blocks A0 (the V6b specialist: everything is frozen into the v6b view and
  configs, or ruled in R16–R22; R22 made gen-1 launches non-gate). You left the order to me: A0 + A1 on top's two cards, which
  keeps A1-first. gen1 is pushed on your yes. The v6b view was copied to top and checked.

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
