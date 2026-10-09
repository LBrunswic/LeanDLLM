# SCMD fleet — the week ahead · 2026-10-09 (17:45Z)

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Four sections, always in this order: **the week ahead** (what each GPU does for the next seven days) ·
**decisions that fill the gaps** · **what changed** · **what is not claimed**. Re-timed 2026-10-09
12:40Z on node1; first written 2026-10-08 00:40Z. The previous deck is 2026-09-22, and the sixteen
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

- **Two of the six runs were killed today by their own queue timeouts, and both are resumed.** At
  14:08Z the 24 GB cards' `-r2` queues hit `timeout_s = 168480` (46.8 h). That limit was set from a
  design estimate of ~512 ms/step on a 4090, while the cards measure 737–765. top100 s2 (node1)
  stopped on its epoch-87 checkpoint and lost nothing. lean_core s2 (ws-rtx4090) lost 1,567 steps.
  Both were dark for 2.6 h, until this pass found them, and both resumed at 16:44–16:45Z under
  `-r3` queues (stepping again from 16:51Z). They now end ~23:50Z and ~22:00Z tonight.
- **The 5080s carry the same defect, and it is guarded.** Their `-r2` timeout (62.4 h) fires
  ~05:43Z Sat. none s2, none s1 and lean_core s1 finish before it. **top100 s1 does not** (it needs
  until ~09:55Z), so a resume guard on each 5080 restarts a run from its last epoch checkpoint if
  the timeout cuts it short. top100 s1 is now expected ~10:45Z Sat.
- **The draws are committed** (maintainer, 2026-10-09: the orchestrator launches them). ws-rtx4090
  draws epoch 50, then the epoch-100 seed-2 headline group, from ~22:00Z tonight to ~07:40Z Sun.
  node1 draws epoch 16, then the epoch-100 seed-1 headline group, from ~23:50Z to **~09:30Z Sun**.
  Each chain runs a 2-target smoke test into a scratch directory first.
- **From Saturday morning the four 5080s have nothing placed**, and from Sunday morning neither do
  node1's and the 4090's GPUs. Lean verification and scoring of the draws run on node1's CPU,
  launched by `s43f-verify` as each group completes.

---

## 2 · Decisions that fill the gaps

| # | decision | fills | cost | why it is yours |
|---|---|---|---|---|
| 1 | ~~Who launches Lean verification and `v5e-score`~~ — **taken 9 Oct**: the orchestrator does (`s43f-verify`); the floor and controls have run | node1 CPU, as each group lands | measured ~0.04 s/check (tactics) and ~0.35 s/check (gold proofs), wall, 4 jobs | — |
| 2 | **What the four 5080s do from Saturday** | third:1 from Fri 23:35Z · top:0/1 from Sat 02:55Z · third:0 from Sat ~10:45Z | — | Nothing designed and unblocked exists. v6a and D1–D7 are ruled in *after* the pilot (BD-020). |
| 3 | **The experiment register** | — | — | Ids X-001…X-061 are spread over several branches, and [S43f] has no X row here. |

**Recommendation:** decide 2 before Saturday morning, or four 5080s go dark for the week.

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
