# SCMD fleet — the week ahead · 2026-10-26 (12:45Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Orchestrator session b4b5d23f, holding the role again since 2026-10-25 14:24Z
(8134b68f's heartbeat had lapsed); its 2026-10-24 deck is in git history (`5b06fec`).

**Your instructions.** *"Pending evaluations first"* · *"Finish X-075 first"* · *"K7/K8 tail first on ws-rtx4090"* (the
previous holder's record) · **third's two 5080s to the TRM benchmark** (2026-10-25) · **rerun the v6b view build** (2026-10-25) · **close v5e before v6: get the K7/K8 tree scores** (2026-10-26).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign (green, new: the TRM benchmark). **Solid** = running now. **Tinted** = will
start by itself. **Outlined** = proposed. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **All 6 fleet cards work.** hyperlolipop is UNREACHABLE (12:37Z) — your laptop, not a fleet card; see §3.
- **K7/K8 draws:** node1 is drawing X-067 s2's tree draw now (X-066 s1's flat draw is done); ws-rtx4090 draws X-066 s2.
  The 24 Oct plan's times for the rest of the K7/K8 tail and Stage B (from ~Wed) are carried unchanged.
- **top:** X-071 s2 (GPU0) and X-072 s2 (GPU1) train; X-075 is finished.
- **third:** TRM until ~Tue 27 Oct 03:00–08:00Z [d]; then a gap.
- **K7/K8 tree scoring runs on node1's CPU** (since 06:28Z): print → verify → printer check, serial, as each draw lands;
  scores stay UNREAD until all 6 (arm, seed) jobs are verified — ~Thu 29 Oct [d, from the 24 Oct draw plan]. Verify is
  ~10× WP-M's first estimate (tree s1 ~11 h, ending ~18:00–18:30Z [d, measured call rate]); node1's CPU carries verifies
  through ~Thursday. The K7 date is set by X-068's draws, not by this.
- **The v6b encode view is BUILT** (03:55Z today), so gen-1's arms are no longer blocked by it — by their links and rulings.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Link the v6b view and start gen-1's A0 (X-081)** — WP-O's post-build list (REPORT.md) links it and commits; then A0 needs a card and the open MC rulings | node1 from ~Sat, or third from Tue if you accept an unstable host for a resumable arm | ~2–4 card-days per seed | The integrator's merge and your rulings (MC-01…MC-15). |
| 2 | **third after TRM (~Tue):** the X-075 3+4 s1 remainder, or a gen-1 arm | third ×2 | — | Priority between campaigns. |
| 3 | **node1's memory**: v6b r1 died of SIGSEGV (a GPF inside python) after 7 h; r2 ran clean in 10.7 h. One-off crash, non-ECC RAM, a history of POST memory errors — a Memtest86+ pass is still owed | — | an overnight with node1 dark | Hardware, and when. |

**Recommendation:** 1 — the view exists now; gen-1's critical path is the link commit and the MC rulings, not compute.

---

## 3 · What changed since the 24 Oct deck

- **TRM schedulers no longer wait on your laptop** (12:38Z). hyperlolipop went unreachable; `orch-trm-p2.sh` released a card
  and the watcher marked a seed complete only after the laptop rsync succeeded, so GPU1 would have gone dark after A3_s0
  (~13:00Z). v2/v3 release on the node1-side copy (`/data/scmd/scratch/trm-transfer/results/`); `orch-trm-lappush.sh`
  pushes to the laptop when it returns. **Still blocked by it:** the A1_s0/A5_s0 full-test evals, whose checkpoints live
  only on the laptop — they run when it is back, cards permitting.
- **TRM progress:** 8 of 18 runs done (seed 2 all four; A0/A1/A2 s1; A2_s0); A3_s1 and A3_s0 training.

- **K7/K8 scoring pipeline BUILT and LAUNCHED (2026-10-26).** On your directive, WP-M (science session) built
  `k7_pipeline.sh` (sha256 `67cac3d8…`; printer scmd-bench `exp/tree-print` 67cd1bf = the gold control's; verifier
  release-b5 / db `0b031c70…`, `--timeout-verdict rejected`; floor and gold control the prereg's, not recomputed),
  tested it end to end on an 8-target subset, and I launched it 06:28Z through a serial driver
  (`/data/scmd/pm/k7pipe/orch-k7-chain.sh`; print and verify never overlap, ~30–40 GB each). The ws-rtx4090 jobs
  (X-066 s2, X-068 s2) are copied to node1 by hand as they land. Ride-alongs (WP-M, report-only): K7 by gold-length
  bucket; X-074's pairing scorer.

- **v6b encode-view build:** r1 **died at 01:29Z Sun of SIGSEGV** (GPF inside python3.13; 7 h 15 min, 580,000 rows,
  25.7 GB RSS, under its 40 GB cap) and sat unnoticed ~14 h while no orchestrator was live. On your "rerun now" it
  relaunched 16:34Z (renamed queue r2, `6ab2cfe`; r1's logs kept at `logs-v6b.crash-sigsegv-2026-10-25T0129Z`) and
  **finished clean at 03:55Z today**: build 10 h 44 min, peak RSS 33.9 GB; splits, cores, audit and probes all rc 0.
  The crash did not repeat, which reads against a deterministic code bug. **The view-code freeze for gen-1's integrator
  is lifted.** Output `/data/scmd/scratch/v6/view/v6b-ml-cst2k-encode` (1.9 GB) — NOT yet linked under shards.
- **third → TRM** (another project, your ruling): 8 seed-1/2 runs (seed 2 complete 05:01Z, seed 1 on its last arms),
  then seed-0 arms A2/A3 (915a7ac), A4/A6/A7/A9 (c1f4326), A8/A10 (0e972b6), two full-test evals; four node1-side
  schedulers sync results to your laptop and relaunch on death. My sync watcher's v1 had two defects (synced A0 early;
  counted missing run dirs as done) — fixed in v2 the same evening, nothing ran on a wrong card.
- **top:** X-075 finished; X-071 s2 and X-072 s2 training. **node1:** X-066 s1's flat draw done; X-067 s2's tree draw running.
- **No reboot** anywhere since third's 23 Oct 08:02Z.

---

## 4 · What is not claimed

- **No K7/K8, TRM or gen-1 result is read here.** The K7/K8 scoring's own `runs_complete` gate keeps it UNREAD until 6/6.
- **The v6b view's acceptance** is WP-O's REPORT.md to run; I report only that every step exited 0.
- **Every time after now is derived**; the K7/K8 and Stage B times are the 24 Oct plan's.
