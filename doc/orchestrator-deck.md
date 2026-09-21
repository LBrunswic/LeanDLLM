# Orchestrator deck — 2026-09-21 20:40Z

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Fifth pass of the day, same holder (`6c9b3efe`, node1), 120 minutes after the 18:35Z pass.

**If you read one thing: the box that keeps rebooting is `ws-rtx5080-bottom` — six times today —
and it now also carries a second foreign GPU tenant.** `sched-ep50` is still scored nowhere.

---

## 1 — Now

**5 of 7 cards working.**

| card | job | campaign | position at ~20:35Z | ETA (basis on slide 4) |
|---|---|---|---|---|
| node1:0 | `sched-wsd` (train) | schedule round arm 1 = **X-029** | step 26,966 / 263,800 | **~03:35Z 23 Sep** |
| ws-rtx4090:0 | `heldout_loss s37-v3-pilot-s1` | **X-048**, `v3` | ckpt 12/50 | **~11:35Z 22 Sep** |
| ws-rtx5080-top:0 | `heldout_loss s37-v2-control-s1` | **X-048**, `v2` | ckpt 46/50 | **~21:25Z today** |
| ws-rtx5080-top:1 | `heldout_loss s37-v3-tuned-c` | **X-048**, `v3` | ckpt 3/50 | **~22:05Z 22 Sep** |
| ws-rtx5080-bottom:1 | `heldout_loss s37-k16-pilot-s1` | **X-048**, `v2` | resumed at 37/50, 20:36:18Z | ~23:20Z **conditional** |
| ws-rtx5080-bottom:0 | — **IDLE** | — | — | foreign reranker at 3,842 MiB leaves 12.46 GB; the pass allocates 13.88 GB |
| hyperlolipop:0 | — **IDLE** | — | — | only designed candidate (X-027 `l7s1`) blocked on a fork |

---

## 2 — Since the 18:35Z pass

**Died — sixth time today.** `ws-rtx5080-bottom` **rebooted at 18:50Z** (`last reboot`: 14:50
local), 24 minutes after the previous relaunch, killing `s37-k16-pilot-s1` at **37/50** — it had
banked one checkpoint. The card then sat dark **1 h 46 m** until this pass. Reboots today: **08:31Z,
09:47Z, 10:39Z, 15:42Z, 17:56Z, 18:50Z.**

**Something new on that box.** At 20:26:47Z a **foreign `ollama` `llama-server`** (uid 166535,
models under `/home/viking/.ollama`) loaded **4,470 MiB onto GPU 1** — our card. That left 11.2 GB
free against the pass's 13.88 GB. It unloaded within ~10 minutes. It is somebody else's service and
was not touched; but a pass started into it would OOM, and a guard that retries on failure would burn
its attempts doing so.

**Repaired.** The guard script was **amended** — before each attempt it now waits until GPU 1 has
≥ 14.5 GB free, logging once when it starts waiting. The previous version is preserved at
`~/scmd/quarantine/heldout-k16s1-guard.sh.v1-no-vram-wait`. Relaunched 20:34:18Z; it logged
`waiting: GPU1 free 11233 MiB`, the runner unloaded, and **attempt 1 began at 20:36:18Z** (12.4 GB,
99%). Six deaths, and the artifact has resumed intact after every one.

**Measured rather than derived.** `s37-v3-tuned-c` has written three checkpoints at **1,954–1,955 s
each** — the 18:35Z deck's derived 1,955 s was right, and its ETA is now measured.

**Completed / launched.** Nothing completed; nothing new launched.

---

## 3 — Campaigns

**The schedule round — node1.** Arm 4 done; arm 1 `sched-wsd` at step 26,966, running ~7,700
steps/h. **Arm 4's scoring is still scheduled nowhere** — decision 1.

**X-048.** `v2` design: six done, two running (`s37-v2-control-s1` 46/50, `s37-k16-pilot-s1` 37/50) —
the `v2` half closes tonight if bottom holds. `v3` design: `s37-v3-pilot-s1` 12/50 and
`s37-v3-tuned-c` 3/50 running, `s37-v3-pilot` queued. The `v3` half runs to ~23 Sep.

**X-042 — ws-rtx5080-bottom.** Six reboots and now two foreign tenants (a reranker on GPU 0, an
on-demand `ollama` runner on GPU 1). X-042's note records both.

**Unchanged:** X-012, X-027, X-022.

---

## 4 — ETAs, and what each is computed from

| job | ETA | basis |
|---|---|---|
| `sched-wsd` | **~03:35Z 23 Sep** | **completed sibling, same card** (`sched-ep50`, 7,634 steps/h incl. eval); 236,834 steps remain. The queue's own 1.64 d says ~08:25Z 23 Sep — both quoted |
| then `sched-drop01` → `sched-lr1e4` | ≈ 14:15Z 24 Sep → ≈ 00:50Z 26 Sep | sibling basis, chained |
| `s37-v3-pilot-s1` | **~11:35Z 22 Sep** | **measured**: 1,424 s/ckpt; 38 remain |
| then `s37-v3-pilot` | ~07:20Z 23 Sep | 50 × 1,424 s |
| `s37-v2-control-s1` | **~21:25Z today** | **measured**: 770 s/ckpt; 4 remain |
| `s37-v3-tuned-c` | **~22:05Z 22 Sep** | **measured, this job, now**: 1,954–1,955 s/ckpt; 47 remain |
| `s37-k16-pilot-s1` | ~23:20Z **conditional** | 756 s/ckpt measured; 13 remain = 2.7 h of compute, on a box that rebooted six times today |

---

## 5 — Decisions waiting on the maintainer

1. **Where, and whether, `sched-ep50` gets scored.** The queue places it on node1, busy until ~23
   Sep. Wait for a gap, move ~24 GB of checkpoints elsewhere, or pause the round.
2. **ws-rtx5080-bottom: diagnose, or take it out of the schedule.** Six reboots today; non-ECC; and
   now shared on both cards with services we do not own.
3. **May the orchestrator install the `@reboot` crontab line?** Refused by this session's permission
   policy. Dark time today waiting for a session to notice: **74 + 17 + 30 + 106 minutes.**
4. **X-027's fork** — until answered, hyperlolipop has nothing designed to run.
5. **X-012** — no queue file; one arm admits on a voided quantity.
6. **Two `EXPERIMENTS.md` registers**, unmerged.

---

## 6 — What is NOT claimed

- **No result is read.** Finished and unread: `sched-ep50`, `s37-k8-pilot`, `s37-tuned-pilot-s1`,
  `s37-k16-pilot`.
- **The ollama runner's schedule is unknown.** It loaded and unloaded once; this deck does not know
  when it will next load, and the guard only protects the *start* of an attempt, not a pass already
  running when it loads.
- **The `s37-k16-pilot-s1` ETA is compute, not a clock time.**
- **No threshold moved, no `[m]` figure was edited, no report was emitted.** Repository edits: this
  deck, its HTML, X-042's dated note. The guard amendment is on the host, outside the repository.
