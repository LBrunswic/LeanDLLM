# Orchestrator deck — 2026-09-21 17:20Z

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Third full pass of the day, same holder (`6c9b3efe`, node1). The heartbeat was 317 minutes old at
the start of this pass; one out-of-band check at 16:00Z relaunched a job and did not refresh the
deck, so this pass also accounts for that window.

**If you read one thing: `sched-ep50` — schedule-round arm 4 — COMPLETED at 17:03:49Z, and its
scoring pass is scheduled nowhere, while the card its queue named for that scoring is now occupied
for ~1.5 days by the next arm.** Slide 5, item 1.

---

## 1 — Now

**5 of 7 cards working.**

| card | job | campaign | position at ~17:16Z | ETA (basis on slide 4) |
|---|---|---|---|---|
| node1:0 | `sched-wsd` (train) | schedule round arm 1 = **X-029** | step 1,548 / 263,800 · started 17:03:49Z | **~03:40Z 23 Sep** |
| ws-rtx4090:0 | `heldout_loss s37-v3-pilot-s1` | **X-048**, `v3` design | ckpt 4/50 · 1,424 s/ckpt | **~11:25Z 22 Sep** |
| ws-rtx5080-top:0 | `heldout_loss s37-v2-control-s1` | **X-048** | ckpt 30/50 | **~21:35Z today** |
| ws-rtx5080-top:1 | `heldout_loss s37-k16-pilot` | **X-048** (arm is X-021's) | ckpt 44/50 | **~18:32Z today** |
| ws-rtx5080-bottom:1 | `heldout_loss s37-k16-pilot-s1` | **X-048** | ckpt 33/50 · guard attempt 1 since 15:59:59Z | ~20:50Z **conditional** |
| ws-rtx5080-bottom:0 | — **IDLE** | — | — | 13.51 GB free against 13.92 GB allocated — cannot join the family |
| hyperlolipop:0 | — **IDLE** | — | — | its only designed candidate (X-027 `l7s1`) is blocked on a fork |

The two dark cards are dark for the same reasons as at 12:00Z, re-checked: bottom:0's reranker still
holds 2,790 MiB, and no decision has arrived on X-027.

---

## 2 — Since the 12:00Z pass

**Completed.**

- **`sched-ep50` (X-032) — 17:03:49Z, `returncode 0`**, terminal checkpoint `step_00131900` written,
  62,200.8 s wall (17.28 h) per `supervisor-schedule-round.log`. The 10:05Z deck predicted 17:05Z
  from the run's own step rate. The supervisor advanced to `sched-wsd` in the same second.
- **`s37-k8-pilot` held-out — ~15:33Z**, 50/50, artifact `~/scmd/data/heldout_loss/s37-k8-pilot.json`
  on ws-rtx4090, completion line present; the chain advanced to `s37-v3-pilot-s1`.

**Died — the fourth time today, same box, same job.**

- `ws-rtx5080-bottom` **rebooted at 15:42Z** (`last reboot`: *Mon Sep 21 11:42* local = 15:42Z),
  killing `s37-k16-pilot-s1` and its guard at checkpoint **27/50**. Before that the box had given
  the job its longest life of the day, ~5 h, and the pass went from 9 to 27. Reboots today:
  **08:31Z, 09:47Z, 10:39Z, 15:42Z.** The card was dark 17 minutes before the 16:00Z check found it.

**Repaired.** Guard relaunched **15:59:59Z**; it is still on `attempt 1` and the pass has since gone
27 → 33. The box has now been up 1 h 33 m.

**Found, not repaired.**

- **The `v3` held-out passes are a different design and 2.6× slower than this deck assumed.**
  `s37-v3-pilot-s1` prints design **`310bafee303fa203`** over a **62,198-row** `corpus_v3`
  complement, at **1,424 s per checkpoint** — against `6400b145b6c84fa5`, 24,029 rows and 552 s for
  the `v2` passes on the same card. The 12:00Z deck projected the ws-rtx4090 chain from 552 s; those
  ETAs were wrong by ~12 h and ~24 h and are corrected on slide 4. X-048's row now records the
  design split: a `v3` delta pairs only with another `v3` pass.
- **The next job on top:1 may not fit its card.** `s37-v3-tuned-c` starts automatically when
  `s37-k16-pilot` finishes (~18:32Z). The one `v3` pass running anywhere holds **16,592 MiB** on
  ws-rtx4090 — and top:1 is a 16,303 MiB card. That figure is the allocator's reservation, not a
  measured requirement, so this is a **risk, not a finding**; but if it OOMs, the chain script simply
  ends and top:1 goes dark with no one watching. The rule is "run a short real job before a long one"
  and there is no free card to run it on before 18:32Z.

**Launched.** Nothing new this pass.

---

## 3 — Campaigns

**The schedule round — X-029…X-032, node1, sequential by design.** **Arm 4 done** (17.28 h — half
the queue's per-arm figure, as a 50-epoch arm should be). Arm 1 `sched-wsd` running; `sched-drop01`
and `sched-lr1e4` queued. **But the round's primary key is a paired held-out pass that its queue
says runs "on THIS card", and no queue, chain or supervisor holds that pass for `sched-ep50`.**
node1's card now carries `sched-wsd` at 19 GB of 24.6 — 5.5 GB free, a held-out pass needs ~13.9 —
so it cannot co-reside. The secondary key, verified pass@32 with the ambient floor, is likewise
scheduled nowhere.

**X-048 — the held-out re-scoring family, now two designs.** Done on `6400b145b6c84fa5`:
`s37-tuned-pilot`, `s37-v2-control`, `s37-v2-control-s1b`, `s37-tuned-pilot-s1`, **`s37-k8-pilot`**.
Running: `s37-v2-control-s1`, `s37-k16-pilot`, `s37-k16-pilot-s1`. On `310bafee303fa203`: `s37-v3-pilot-s1`
running, `s37-v3-pilot` and `s37-v3-tuned-c` queued. The `v3` half is now the long pole of the
family by ~a day.

**X-042 — ws-rtx5080-bottom.** Four reboots today; the X-042 note now lists all four. Its one job
has survived every death because `heldout_loss.py` keeps its artifact, not because the box is fit.

**Unchanged:** X-012 (no queue file; one arm admits on a voided quantity), X-027 (5 of 6 arms,
`ProvenanceDrift`), X-022 (dead since 2026-09-15).

---

## 4 — ETAs, and what each is computed from

| job | ETA | basis |
|---|---|---|
| `sched-wsd` (X-029) | **~03:40Z 23 Sep** | **completed sibling, same card, same config but one key**: `sched-ep50` ran 131,900 steps in 62,200.8 s = 7,634 steps/h including in-loop eval; 263,800 steps → 34.6 h. The queue's own figure (1.64 d, from `s37-tuned-pilot`'s 38.60 h) would give ~08:25Z 23 Sep — **both are quoted because they disagree by ~5 h** and one arm is not enough to say which holds |
| then `sched-drop01` → `sched-lr1e4` | ≈ 14:15Z 24 Sep → ≈ 00:50Z 26 Sep | same sibling basis, chained; +~5 h each on the queue's basis. Inside the queue's `until` of 2026-10-01 on either |
| `s37-v3-pilot-s1` | **~11:25Z 22 Sep** | **measured, this job**: 1,424 s/ckpt; 46 of 50 remain at 17:16Z. *Replaces the 12:00Z deck's ~23:15Z, which used the `v2` rate* |
| then `s37-v3-pilot` | ~07:10Z 23 Sep | 50 × 1,424 s, same card, same `v3` design |
| `s37-v2-control-s1` | **~21:35Z today** | **measured, this job**: 771–783 s/ckpt; 20 of 50 remain |
| `s37-k16-pilot` | **~18:32Z today** | **measured, this job**: 758 s/ckpt; 6 of 50 remain |
| then `s37-v3-tuned-c` | ~21:45Z 22 Sep **if it fits the card** | **derived, not measured**: 1,424 s × the 5080/4090 ratio on the `v2` family (758 / 552 = 1.37) ≈ 1,955 s/ckpt × 50. *Replaces the 12:00Z deck's ~05:15Z.* See the VRAM risk on slide 2 |
| `s37-k16-pilot-s1` | ~20:50Z **conditional** | 756 s/ckpt measured; 17 of 50 remain = 3.6 h of compute, on a host that rebooted four times today |

---

## 5 — Decisions waiting on the maintainer

1. **Where, and whether, `sched-ep50` gets scored.** Its queue fixes the primary key as a paired
   held-out pass on node1 against `s37-tuned-pilot`, and node1 is now busy until ~23 Sep. The
   choices are the round's, not mine: (a) wait for node1 to free up between arms — a ~9-hour hole
   in the sequential round each time; (b) score it elsewhere — held-out loss is a property of
   weights and data, but its checkpoints (~24 GB) live on node1 and would have to move, and the
   design line must be checked to match `s37-tuned-pilot`'s before it runs; (c) pause the round
   after `sched-wsd`. I have not done any of them because the queue's own note names the card.
2. **ws-rtx5080-bottom: diagnose, or take it out of the schedule.** Four reboots today, eight
   before that since 09-06. Non-ECC memory, rewriting an artifact every 12.5 minutes.
3. **May the orchestrator install the `@reboot` crontab line there?** Still refused by this
   session's permission policy. The line is in the job's calendar entry.
4. **X-027's fork** — finish `l7s1` alone, re-run six arms, or publish 5-of-6. Until then
   hyperlolipop has nothing designed to run.
5. **X-012** — no queue file, and `wsd_cooldown_beta2` admits on a voided quantity.
6. **Two `EXPERIMENTS.md` registers** (`main`'s `X-0xx`; `neg/regulariser`'s `NEG-x`), neither
   merged.

---

## 6 — What is NOT claimed

- **No result is read.** `sched-ep50`'s terminal checkpoint exists and nothing has scored it; the
  `s37-k8-pilot` artifact is complete and unread here, as is `s37-tuned-pilot-s1`'s.
- **The top:1 VRAM risk is not a measurement.** 16,592 MiB is what the 4090's allocator reserved for
  a `v3` pass; the requirement could be lower, and the 18:32Z hand-off will say which.
- **The `sched-wsd` ETA spans two bases 5 h apart**, and this deck does not choose between them.
- **The `s37-k16-pilot-s1` ETA is compute, not a clock time.**
- **No threshold moved, no `[m]` figure was edited, no report was emitted.** The repository edits
  this pass are this deck, its HTML, and two dated notes in `plan/EXPERIMENTS.md` (X-042's fourth
  reboot; X-048's design split).
