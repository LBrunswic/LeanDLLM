# SCMD fleet — the week ahead · 2026-10-13 (11:35Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** · **decisions that fill the gaps** · **what
changed** · **what is not claimed**. Re-planned 2026-10-13 10:20Z on node1 by the orchestrator session
that took the role on 12 Oct 12:49Z. Earlier passes today are in git history (`doc/orchestrator-deck.md`
on `main`); the 12 Oct deck is `scmd-orchestrator-2026-10-12.html`.

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — needs an OK before it launches. **Grey** = unfilled, reason on hover.

**What the chart says.**

- **4 of 7 cards are working** (as of 11:30Z; ws-rtx4090 finished `l1seq160`'s last chunk ~11:00Z).
  - **[S43h] arms 1–2 (X-079) train on all four 5080s**: `lean_core_shown` on third since 03:05Z,
    and `init_shown` on top since 09:47Z / ~10:05Z. Every start record is checked (arm, core list,
    core sha, clean code at `2653fc8`), and resume guards are on.
- **node1's GPU (since 09:38Z) and ws-rtx4090's (since ~11:00Z) are dark, waiting on you**: tree-train's X-067 needs your signature and
  scale OK (section 2). Meanwhile **[S43h]'s epoch-16 stop-clause reads run there automatically** as
  each checkpoint lands, from ~12:45Z (~25 s each).
- **[S43h]'s training ends Thu–Fri.** `lean_core_shown` s2 ~Thu 14:00Z; `init_shown` ~Thu 21:00Z;
  `lean_core_shown` s1 ~Fri 00:00Z, later because **third's GPU0 is clock-capped 12:00–01:00Z daily
  by the box owner's daemon**. Epoch-100 draws follow on ws-rtx4090 (s2, from Thu 14:35Z) and node1
  (s1, from Thu 21:00Z).
- **Tree-train fills the two 4090s until Thu 14:30Z if signed** (X-066 on ws-rtx4090, X-067 on node1).
  Both stop cleanly at the deadline and resume after [S43h]'s draws.
- **hyperlolipop is dark all week**: your workstation.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Tree-train: sign `tests/fixtures/tree_train_prereg.json`** (`exp/tree-train` `e10a0c1`: K7 = X-067 vs X-066 and K8 = X-067 vs X-068 in [S43f]'s rule form, horizon e100), or allow training before the signature. **Confirm the scale**: two full 100-epoch pilots, ~50 h each, not "small bites"; X-067 will be cut at Thu 14:30Z and resume after the draws | node1 + ws-rtx4090 now → Thu 14:30Z | ~4.5 card-days | A pre-registration, and a scale you approved under a different description. Queues pass `supervisor check`; the launch takes minutes once you answer. |
| 2 | **[S43h] arm 3 (`none_deep`)**: its amendment, once the view is built (on third's CPU now, ~12:00Z) and its 16 GB step/VRAM measurement is taken | the 5080s after Thu | 2 runs × ~3–4 d (draft estimate) | A separate signature. |
| 3 | **Third's GPU0 runs 86–91 °C** against GPU1's 57–62 °C; the owner's `gpu-freq-daemon.sh` caps it daily | — | `lean_core_shown` s1 ~10 h later than s2 | The hardware, airflow or fan, is the box owner's. |
| 4 | **The tree-train design rulings** the code-tree session lists: eos/pad under AR (X-074), 6+5 (X-075), K = 500, timeout scored as rejected or unverified | — | — | Design choices. None blocks X-066/X-067. |
| 5 | **The register is split across branches**: X-065…X-078 are on `exp/tree-train`, X-079 on main | — | — | A merge makes one canonical. |

**Recommendation:** 1, now. It is the only thing between node1's idle GPU and two days of designed
work.

---

## 3 · What changed since the 09:50Z pass

- **11:35Z.**
  - **`l1seq160` is fully drawn** (100/100, ~11:00Z). The 1,000-target finalize waits on top's
    verifier, which is again on a slow module: batch p324, 1,792 candidates, a single `rowcheck` at
    100% since 09:11Z.
  - **The finalize watcher had a bug**: `pending.py` hard-reads `m0_targets_200.txt` from its staging
    dir, so the 1,000-target staging returned an empty count. It is patched and re-armed.
  - **v6b's parity on third, full v6a scale against P5's own outputs**: merge 14/14 files
    byte-identical (1,398 s, anon peak 49.2 GB, scope peak 65.7 GB with cache, min available 67.3 GB);
    ambient and relations also at parity. `examples`, the last stage, is running.
    - **Its `AllowedCPUs=2-11` was not enforced**: third's user@1003 delegates only `cpu memory pids`, no cpuset, so its
      process ran on core 15. It now runs under `taskset` (every task 2–11), one heavy process at a
      time.
  - **The arm-3 pipeline's CPU part on third finished at 11:22Z**: build, splits, audit and probes ok;
    the inert proof identical, 38/38 files. **Its guard tripped at a normal clock** on
    `lean_core_shown` s2 (1.056×, 1.055×). The source is ambiguous between its own job and v6b's.
    **That guard could detect but not freeze from 10:49 to 11:22Z** (a wrong process group after a
    relaunch); disclosed by the post-mortem session. s2 has stayed at ~1.03–1.05× since, with only
    v6b beside it. This is under the 5% rule, and costs ~2–3 h over the run.
  - **`deep_gates` and the Lean oracle move to node1** (PSI ~0 at 11:24Z, 37 GB available), in
    capped scopes on cores 16–31, so third carries only the trainers and one v6b process.
- **`l1seq160` drew 99 of 100 chunks.** node1's worker finished at 09:38Z and top's at ~09:46Z. The
  last chunk (c54) is on ws-rtx4090. `wait1000.sh` merges and scores all 1,000 targets once it lands
  and top's verifier has caught up, under key `l1seq160_1000`, staged on NVMe in a 16 GB scope.
- **[S43h] arm 2 launched on top.** The one-shot launcher started `init_shown` s1 on GPU0 at 09:46Z,
  then **hung**: its `ssh` never returned, because the remote `bash -c` stayed the supervisor's
  parent. The orchestrator stopped it, then started s2 on GPU1 and both resume guards by hand with
  `setsid -f`, which returns. Both start records pass: `init_shown`, `init_core` `7c887b15…`, 1,164
  constants, 48,084,481 params, `2653fc8` clean. The lesson is recorded in the launcher's log.
- **[S43h] registered as X-079** (`plan/EXPERIMENTS.md`). X-065…X-078 are taken on `exp/tree-train`.
- **The epoch-16 stop clause is armed.** `/data/scmd/pm/orch-s43h-e16-ptr.sh` waits for each run's
  step-40,368 checkpoint, copies only that checkpoint to node1, runs `v5e-ptr` with the argv the
  stanza's author confirmed, and checks model tier, `epochs_completed = 16`, arm and population sha.
  A ratio below 0.5 or a failed check writes an ALERT, which goes to you.
  - **Piloted first** on `lean_core_shown` s2's epoch-11 checkpoint: 24 s, and the tier, arm and
    population came out right. That pilot's value is not a reading and is not reported.
  - **Two script bugs were caught before any read**: an empty associative array is "unbound" under
    `set -u`, and a variable name mismatch. Both are fixed and logged.
- **On third's CPU:**
  - The arm-3 view build has run since 09:02Z (cores 12–23, 16 G).
  - v6b's builder parity merge has run since 09:59Z (cores 2–11, 92 G on your word to v6b). It
    measures the merge's peak: anon 40.7 GB at 10:00Z against an estimated 28–30, with 74 GB still
    available.
  - Both guards now trip only at an unchanged GPU clock, after v6b's guard tripped at 09:39Z on GPU0's
    heat rather than on contention.
- **node1** has stayed under memory pressure all morning from scmd-lead's v6a render (PSI full
  ~20–25%). The code-tree slice is frozen by its governor.

---

## 4 · What is not claimed

- **No result is read by this role.**
  - `l1seq160`'s 200-target scores are quoted only through the post-mortem.
  - The 1,000-target scores go to the post-mortem session when they land.
  - The epoch-11 pilot value of the e16 reader is not a measurement of anything gated.
- **Every end time is derived:**
  - [S43h]'s from [S43f]'s run lengths on the same cards;
  - `lean_core_shown` s1's with the daily clock cap folded in as [S43f]'s 2.81 d run on this box;
  - `l1seq160`'s last chunk from this card's chunk rate.
- **Tree-train is outlined as proposed** until you sign. Its lengths are its design's estimates.
- **The agenda:** this session's calendar connector does not load. The previous orchestrator's events
  stand; no new event exists for [S43h] or tree-train.
