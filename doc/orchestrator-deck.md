# SCMD fleet — the week ahead · 2026-10-11 (00:45Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** (what each GPU does for the next seven days) ·
**decisions that fill the gaps** · **what changed** · **what is not claimed**. Re-planned 2026-10-11 00:45Z on node1; first written 2026-10-08 00:40Z. The previous deck is 2026-09-22, and the sixteen
days between are only partly reconciled here (section 3 says which part).

---

## 1 · The week ahead — every GPU, seven days

<!--GANTT-->

**How to read it.** Colour is the campaign. **Solid** = running now. **Tinted** = will start by
itself. **Outlined** = proposed — designed work that needs an OK before it launches. **Grey** =
unfilled, and the reason is on hover. Every training end is derived from **wall-clock** progress:
the steps each run advanced between the 8 Oct ~00:05Z and 9 Oct ~12:10Z observations of its
`metrics.jsonl`. The 8 Oct deck used `step_ms` alone, which leaves out checkpoint pauses and put
lean_core seed 2 2.5 h early.

**What the chart says.**

- **[S43f] is in its last arm of headline draws.** top100 runs on ws-rtx4090 (seed 2, ETA ~07:35Z)
  and on node1 (seed 1, ETA ~08:40Z), measured at 0.189 / 0.194 s per draw. Four of the six
  epoch-100 arms are already drawn. **`score-headline/` (paired gains, CI, D7) is due ~09:30Z**,
  after ~40 min of verification per arm.
- **4 of 7 cards work.** **third (both GPUs) and top GPU1 are dark.** third finished its held-out
  loss pass at 14:02Z Sat and cannot draw; top GPU1's interim group finished early. The only
  designed work that targets them is **X-062** (below), and it is held.
- **node1's CPU is shared through Sunday.** The [S43f] verify pool runs to ~18:00Z (8 workers,
  32 GB slice). scmd-lead's v6a rehearsal runs beside it at ≤ 4 jobs / 24 GB / no swap, and pauses
  on `/tmp/lead-scmd-HOLD`. scmd-lead's **P5 build** (~44 h, peak ~57 GB, never beside a verify pool)
  then takes node1 from ~Sun 18:00Z to ~Tue 14:00Z, on this role's signal.
- **From Sunday evening every GPU is dark** unless X-062 is approved.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | **Sign [S43g] and create X-062's marker** (`ws-rtx5080-third:~/scmd/pm/s43g-foundation.signed`). The foundation arm is **ready and installed**: core list frozen (401 constants, sha `75d181d1…`), code in, placed on third, both supervisors running and **held on the marker** | third GPU0/1 for ~2.5 d (training), then node1 + ws-rtx4090 for ~9 h (draws) | 2 runs | The marker releases training within a minute. The [S43g] draft (spec §10) differs from [S43f] on purpose: no 60-epoch fallback, and draws pinned to batch 32 on node1/ws-rtx4090. Also yours: whether to draw interim groups. **Reading note:** the list is the Lean 4 foundation you ruled. It names 10.1% of training-hole uses and grounds 46.3% through types; under v5e's type-only slots, Mathlib classes stay anonymous. A null therefore doesn't refute anchoring in general (spec §11). |
| 2 | **Sequence P5 and X-062 on node1** | node1, Mon–Thu | P5 ~44 h at ~57 GB; X-062 needs node1's GPU and a verify pool | They cannot share node1 (scmd-lead, 11 Oct). With P5 from Sun ~18:00Z it ends ~Tue 14:00Z, before X-062 could draw (Thu at the earliest), so no conflict yet. |
| 3 | **The experiment register** | — | — | Ids X-001…X-063 are spread over several branches (X-062 on `orch/v5e-foundation-pilot`, X-063 here). |

**Recommendation:** D7 lands ~09:30Z, before X-062 can launch anyway (its list is not frozen), so
"after D7" costs nothing. X-062 was designed *before* D7 is read.

---

## 3 · What changed since the last deck (2026-09-22)

- **[S43f] launched 2026-10-07.** The first launch (~14:20Z, launch commit `8d89663`) died at steps 3/13
  on `MfuAboveOne`. It was fixed in `e6af650` and relaunched ~14:45Z. A second relaunch from
  `85c2523` priced MFU at real encoder tokens and moved node1 and ws-rtx4090 to the `scmd-t211`
  env (torch 2.11.0+cu128), because torch 2.10's Inductor failed on the v5e graphs; its queues are
  renamed `-r2`. The third 5080's runs resumed from `e6af650` checkpoints at step 2,523.
- **The epoch-16 stop clause has read all six runs, and none fires.** The bar is
  `pointer_emission_ratio_epoch16_min = 0.5`. Seed 1: none **0.666**, lean_core **0.698**, top100
  **0.705**. Seed 2: none **0.676**, lean_core **0.712**, top100 **0.715**. Each is EMA weights at
  step 40,368 on the final 1,000-row population (sha `6d09b412…`). Source: the pre-registered reader
  `s43f-e16-ptr` → `/data/scmd/data/s43f_v1/ptr/*.json`, 00:18–02:21Z 8 Oct; the unit logged
  "all six read" at 02:36:51Z and exited.
- **The fleet is node1, ws-rtx4090, top (2 GPUs) and third (2 GPUs).** ws-rtx5080-bottom stays
  retired, and [S43f]'s draw hosts are node1, ws-rtx4090 and top.
- **The orchestrator role was unheld from 2026-09-24 until 9 Oct 16:41Z.** The 22 Sep schedule (schedule
  round X-029…X-032, noise curriculum X-049…X-053) is replaced by the [S43f] plan the v5e session
  wrote at `corpus/v5e` `4295cef`.
- **Housekeeping:** `main` merged into `p15/round` (`3359d1a`, 4,319 passed / 0 failed). 28 idle,
  clean agent worktrees removed (`.claude/worktrees` 36 → 9.8 GB; branches kept).
- **11 Oct 01:45Z — X-062 placed and held.** The foundation tier is admitted on third GPU0/1 only
  (`a83e501`, `orch/x062-placement`, unit 4,918 passed). third's checkout was pushed to it. Both
  queues pass `supervisor check` and resolve their configs, and both supervisors are installed,
  **blocked on the maintainer's marker**.
- **11 Oct 01:15Z — `lean_core` seed 1, epoch 100:** −0.0130 at pass@32 and −0.0182 at pass@128
  against `none` (one seed; see the report).
- **11 Oct 00:28Z — the verifier spent 1 h on an interim group** (`top100` s1 e50) while a finished
  headline arm waited. Two causes:
  1. The launcher finished all available interim groups before rescanning for headline ones. It now
     rescans from epoch 100 after every job.
  2. A single straggler held one oracle worker (node1 load 3.6 with 8 jobs).
  The interim group was interrupted and reruns later; no partial verdict was left.
- **10 Oct 16:40–17:50Z — the first pass@k reads**, `none` s2 and s1 (`score-arm/`); in the report.
- **10 Oct 14:02Z — held-out loss complete** on all six runs (third). No run overfits at 100 epochs.
- **[S43f]'s evaluation is registered as X-063** (this branch). X-062 is a separate designed arm on
  another branch.
- **10 Oct — four protocol and placement decisions (maintainer), all recorded in `doc/s43f-report-2026-10-10.md` §3:**
  1. **Batch 32** for draw groups on the 24 GB 4090s. Batch 64 ran out of memory at target 11 of
     `none` s1 e50, and the partial file was quarantined on ws-rtx4090.
  2. **Headline groups first.**
  3. **Batch 16 on the 5080s**, for the interim groups (0.27–0.28 s/candidate, 10.2 GB peak).
  4. **Held-out loss on the 5080s**, via a v5e port of the held-out pass
     (`/data/scmd/pm/v5e_heldout_loss.py`), because `heldout_loss.py` refuses the v5e view. It uses
     the run's own training objective and EMA weights, 4 draws × 1,000 test rows, and scores 33
     common epochs (1–16, 50, 85–100) against identical corruptions. Verification goes to 8 workers
     after 18:00Z Sat.
- **10 Oct ~00:00–09:07Z — both draw cards dark** while the batch question waited for an answer.
  Before that, ws-rtx4090 sat dark for 37 min (21:57–22:34Z Fri): the orchestrator's driver checked
  for the trainer with a `pgrep` that matched its own ssh command line. Fixed with `[s]43f`.
- **10 Oct 05:43Z — the 5080 guard fired as designed** on top100 s1 (resumed at step 234,639). The
  other three guards logged "completed — nothing to do".
- **9 Oct 17:42–20:56Z — the evaluation's draw-independent passes have run on node1** (CPU, kernel
  mode, the dry run's settings: 4 jobs, 8/16/32 GB caps). Each figure is quoted from its own instrument.
  - **Ambient floor** (`v5e-floor`, `floor/floor.json`): the 15-tactic battery closes **119 / 1,000**
    targets, so the headline is scored on the other 881. 15,000 checks in 10 min 20 s, 1.9 GB peak.
  - **Verifier controls** (`controls/<arm>/{gold,corrupt}.verdicts.jsonl`, not read by `v5e-score`):
    gold is accepted on **997 / 1,000** targets in every arm, and corrupted gold is rejected on
    **3,870 / 3,648 / 3,647 of 3,870 / 3,648 / 3,647** distinct near misses (none / lean_core / top100).
    The same 3 gold proofs fail in all three arms, each a rendering defect, not a verifier fault:
    an ambiguous bare `trans` (`mul_inv_le_one_iff`), a `let` layout error
    (`LinearIsometry.im_apply_eq_im_or_neg_of_re_apply_eq_re`), and an unknown universe name
    (`CategoryTheory.Presheaf.isSheaf_iff_of_isGeneratedByOneHypercovers`). The gold ceiling is 0.997.
  - **The verification launcher** `s43f-verify` (`/data/scmd/pm/orch-s43f-verify.sh`) verifies each
    draw group once it is complete (manifest + line count), then runs `v5e-score` when all 18 exist.
- **9 Oct 14:08Z — two runs killed by their queues' own timeouts; both resumed 16:44Z.**
  `s43f-top100-s2` (node1) and `s43f-leancore-s2` (ws-rtx4090) logged `timeout — exceeded
  timeout_s = 168480`. The `-r3` resume queues are `/data/scmd/pm/queues/2026-10-09-node1-…-r3.toml`
  and `~/scmd/pm/queues/2026-10-09-ws4090-…-r3.toml` on the box. `scmd/` and `configs/` are
  identical between the launch commit `85c2523` and the checkouts' `4e68c2c`.
- **9 Oct 17:38Z — resume guards on the 5080s** (maintainer's OK): `~/scmd/pm/orch-s43f-resume-guard.sh`,
  one per run, each watching its `-r2` supervisor pid and holding a `-r3` queue. Each logs to
  `~/scmd/pm/orch-s43f-resume-guard-<run>.log`. A run that completes is left alone.
- **9 Oct 16:58Z — the draw launchers** are systemd --user units on node1: `s43f-draws-node1` and
  `s43f-draws-ws4090` (scripts and logs in `/data/scmd/pm/orch-s43f-draws-*`). Epoch-50
  checkpoints were staged on ws-rtx4090 at ~16:55Z.
- **The orchestrator role is registered** to this session (`/data/scmd/pm/ORCHESTRATOR.json`).
- **node1 is shared with scmd-lead's v6a rehearsal**: jobs ≤ 4, MemoryMax 24G, ionice -c2 -n7,
  until Sat 18:00Z. The full v6a build waits for this role's "node1 free" after verification.
- **9 Oct 12:17Z — a false alarm, recorded.** `fleet.py scan` showed ws-rtx4090 at 0% with its
  trainer resident. It was the epoch-87 checkpoint save (`step_00219501`, written that minute).
  Utilisation was back to 80–89% within 20 s, and the box has been up 43 days.
- **Not reconciled this pass:** what the schedule round, the noise curriculum and X-056's pass@k
  draws produced between 09-22 and 10-07. Their write-ups are *not located* here.

---

## 4 · What is not claimed

- **No [S43f] pass@k exists yet.** The training store's per-step `ptr_frac_*` was not read: a
  per-step rate over a rare class is noise.
- **The epoch-16 ratios rank no arm.** In both seeds they run none < lean_core < top100, but this
  is a pointer-emission rate, not pass@k.
- **A provenance question for the v5e session:** all six epoch-16 records give the checkpoint's
  `git_sha` as `8d89663` (the first launch commit). The runs were relaunched from `85c2523`, and
  third's two runs resumed from `e6af650` checkpoints. Whether that field records the first launch
  or the code that trained the weights has not been checked.
- **Every end time is derived**, from 36 h of wall-clock progress. Per-step rates moved by up to
  13% in both directions over the first two days for reasons not established.
- **The draw launchers have not fired yet.** Each has a smoke step, but neither has run a draw.
- **Verification time after the draws is unmeasured**, so "the headline result" has no ETA.
- **The six training ETAs are on the calendar**, one event each. Events whose ETA moved by more
  than 30 min were re-timed on 9 Oct. The
  proposed draws have no event because nothing has launched them. `experiments-overview.html` was
  not refreshed this pass.
