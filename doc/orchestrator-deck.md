# Orchestrator deck — 2026-09-21 18:35Z

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Fourth pass of the day, same holder (`6c9b3efe`, node1), 68 minutes after the 17:20Z pass.

**If you read one thing: `ws-rtx5080-bottom` rebooted a FIFTH time today, at 17:56Z — and
`sched-ep50` is still scored nowhere.** The one risk the last pass flagged (top:1's v3 hand-off) did
not happen.

---

## 1 — Now

**5 of 7 cards working.**

| card | job | campaign | position at ~18:30Z | ETA (basis on slide 4) |
|---|---|---|---|---|
| node1:0 | `sched-wsd` (train) | schedule round arm 1 = **X-029** | step 10,719 / 263,800 | **~03:35Z 23 Sep** |
| ws-rtx4090:0 | `heldout_loss s37-v3-pilot-s1` | **X-048**, `v3` design | ckpt 7/50 | **~11:25Z 22 Sep** |
| ws-rtx5080-top:0 | `heldout_loss s37-v2-control-s1` | **X-048**, `v2` design | ckpt 36/50 | **~21:25Z today** |
| ws-rtx5080-top:1 | `heldout_loss s37-v3-tuned-c` | **X-048**, `v3` design | started ~18:29Z · assembled, first ckpt pending | ~21:40Z 22 Sep **derived** |
| ws-rtx5080-bottom:1 | `heldout_loss s37-k16-pilot-s1` | **X-048** | resumed at 36/50, 18:26:40Z | ~21:25Z **conditional** |
| ws-rtx5080-bottom:0 | — **IDLE** | — | — | reranker at 3,262 MiB leaves 13.04 GB; the pass allocates 13.88 GB |
| hyperlolipop:0 | — **IDLE** | — | — | only designed candidate (X-027 `l7s1`) blocked on a fork |

---

## 2 — Since the 17:20Z pass

**Completed.**

- **`s37-k16-pilot` held-out — ~18:29Z**, 50/50, artifact
  `~/scmd/data/heldout_loss/s37-k16-pilot.json` on ws-rtx5080-top, completion line present. The
  17:20Z deck's measured ETA was ~18:32Z.

**The risk the last pass raised — did not materialise, so far.** top:1's chain started
`s37-v3-tuned-c` at ~18:29Z. It assembled 1,947 chunks in 27 s, prints design
**`310bafee303fa203`** — the same `v3` design as `s37-v3-pilot-s1`, so it joins that half of the
family — and has held **8.9–15.0 GB** of the card's 16.3 GB at 99% utilisation over its first three
minutes. The 16,592 MiB seen on ws-rtx4090 was that card's allocator reserving headroom it had, not a
requirement. **Its first checkpoint has not yet been written**, so "fits" means "has not failed yet".

**Died — fifth time today, same box, same job.**

- `ws-rtx5080-bottom` **rebooted at 17:56Z** (`last reboot`: 13:56 local), killing
  `s37-k16-pilot-s1` at checkpoint **36/50**. Card dark **30 minutes** until this pass. Reboots
  today: **08:31Z, 09:47Z, 10:39Z, 15:42Z, 17:56Z** — intervals of 76, 52, ~303 and 134 minutes.

**Repaired.** Guard relaunched **18:26:40Z**; the pass printed `resuming: 36 checkpoints already
scored`. Fifth death, fifth intact resume. 14 checkpoints remain.

**Launched.** Nothing new.

---

## 3 — Campaigns

**The schedule round — X-029…X-032, node1.** Arm 4 done 17:03:49Z; arm 1 `sched-wsd` running at
~7,800 steps/h over its first 1.37 h (warm-up included); `sched-drop01`, `sched-lr1e4` queued.
**Arm 4's primary key — the paired held-out pass the queue places on node1 — is still scheduled
nowhere**, and neither is its pass@32 secondary. Unchanged since 17:20Z; still decision 1.

**X-048 — the held-out family.** `v2` design (`6400b145b6c84fa5`) done: `s37-tuned-pilot`,
`s37-v2-control`, `s37-v2-control-s1b`, `s37-tuned-pilot-s1`, `s37-k8-pilot`, **`s37-k16-pilot`**.
Running: `s37-v2-control-s1` (36/50), `s37-k16-pilot-s1` (36/50). `v3` design (`310bafee303fa203`):
`s37-v3-pilot-s1` and **`s37-v3-tuned-c`** running, `s37-v3-pilot` queued. The `v2` half should be
complete tonight; the `v3` half is the long pole to ~23 Sep.

**X-042.** Five reboots today. X-042's note now lists all five.

**Unchanged:** X-012, X-027, X-022.

---

## 4 — ETAs, and what each is computed from

| job | ETA | basis |
|---|---|---|
| `sched-wsd` | **~03:35Z 23 Sep** | **completed sibling, same card**: `sched-ep50` at 7,634 steps/h incl. eval; 253,081 steps remain at 18:26Z. The queue's own 1.64 d would say ~08:25Z 23 Sep — both quoted, still not chosen between |
| then `sched-drop01` → `sched-lr1e4` | ≈ 14:15Z 24 Sep → ≈ 00:50Z 26 Sep | sibling basis, chained |
| `s37-v3-pilot-s1` | **~11:25Z 22 Sep** | **measured, this job**: 1,424 s/ckpt; 43 of 50 remain at 18:26Z |
| then `s37-v3-pilot` | ~07:10Z 23 Sep | 50 × 1,424 s, same card |
| `s37-v2-control-s1` | **~21:25Z today** | **measured, this job**: 771 s/ckpt; 14 of 50 remain |
| `s37-v3-tuned-c` | ~21:40Z 22 Sep | **derived, not measured**: 1,424 s × the 5080/4090 ratio on the `v2` family (1.37) ≈ 1,955 s/ckpt × 50. Replace with its own rate once a checkpoint line exists |
| `s37-k16-pilot-s1` | ~21:25Z **conditional** | 756 s/ckpt measured; 14 remain = 2.9 h of compute on a host that has rebooted five times today |

---

## 5 — Decisions waiting on the maintainer

1. **Where, and whether, `sched-ep50` gets scored.** Its queue fixes a paired held-out pass on
   node1; node1 is busy until ~23 Sep. Wait for a gap between arms, move ~24 GB of checkpoints and
   score it elsewhere (checking the design line matches `s37-tuned-pilot`'s), or pause the round.
   The queue names the card, so this is the round's call.
2. **ws-rtx5080-bottom: diagnose, or take it out of the schedule.** Five reboots today.
3. **May the orchestrator install the `@reboot` crontab line there?** Still refused by this
   session's permission policy; the card has now spent 74 + 17 + 30 minutes dark waiting for a
   session to notice.
4. **X-027's fork** — until it is answered hyperlolipop has nothing designed to run.
5. **X-012** — no queue file; one arm admits on a voided quantity.
6. **Two `EXPERIMENTS.md` registers** (`main`'s `X-0xx`; `neg/regulariser`'s `NEG-x`), unmerged.

---

## 6 — What is NOT claimed

- **No result is read.** `s37-k16-pilot`'s artifact completed this pass and joins
  `sched-ep50`, `s37-k8-pilot` and `s37-tuned-pilot-s1` as finished and unread here.
- **`s37-v3-tuned-c` fitting is provisional** — three minutes of residency, no checkpoint yet.
- **Its ETA is derived from another card's rate**, not measured on its own.
- **No threshold moved, no `[m]` figure was edited, no report was emitted.** Repository edits:
  this deck, its HTML, and X-042's dated note (fifth reboot).
