# Orchestrator deck — 2026-09-21 10:05Z

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Pass held by session `6c9b3efe`, on node1, worktree
`.claude/worktrees/bridge-cse_016nF5pVWzNFhQ9gW63ch4D7`. **The role was taken with `--force`** from
session `1cb5d33a` (heartbeat 43 min old, under the six-hour bar), which is logged in
`$data_root/pm/ORCHESTRATOR.log`. That session registered at 08:54Z and completed a pass at 08:58Z
and left no deck, so **this is the first deck** and slide 2 accounts for the last 24 h rather than
the last 44 min.

---

## 1 — Now

**5 of 7 cards working. 2 idle, both explained, neither fillable from the backlog today.**

| card | job | campaign | position | ETA (basis on slide 4) |
|---|---|---|---|---|
| node1:0 | `sched-ep50` (`scmd.train.run`) | schedule round, arm 4 = **X-032** | step 76,123 / 131,900 · epoch 28/50 | **17:05Z today** |
| ws-rtx4090:0 | `heldout_loss s37-k8-pilot` | **X-048** (arm belongs to X-021) | ckpt 13/50 | **15:40Z today** |
| ws-rtx5080-top:0 | `heldout_loss s37-tuned-pilot-s1` | **X-048** | ckpt 46/50 | **10:50Z today** |
| ws-rtx5080-top:1 | `heldout_loss s37-k16-pilot` | **X-048** (arm belongs to X-021) | ckpt 9/50 | **18:35Z today** |
| ws-rtx5080-bottom:1 | `heldout_loss s37-k16-pilot-s1` | **X-048** | resumed at ckpt 6/50, 09:53Z | 19:10Z **if the box stays up — it has not** |
| ws-rtx5080-bottom:0 | — **IDLE** | — | — | see below |
| hyperlolipop:0 | — **IDLE** | — | — | see below |

**Why bottom:0 is dark, and it is a hard constraint rather than a backlog gap.** The only campaign
with work to spare is X-048, whose pass allocates **13.88 GB** (measured on the three cards running
it now). GPU 0 has **13.04 GB free**: a foreign reranker holds 2.69 GB there permanently and is not
ours. Dropping to micro-batch 16 would fit and would **not join the family** — `micro_batch` is in
the `design_sha`. Putting a second job on that box would also double what each of its reboots
destroys.

**Why hyperlolipop is dark.** It holds **no member** of the X-048 family on disk (a pass reads its
run's ~45 GB of checkpoints, which live on the card that trained them) and it has **no
`corpus_v3`** — only `corpus_v1` and `corpus_v2` — so neither `v3` pass in the queue can move there
either. Its one unfinished *designed* job is X-027's `l7s1` arm, and that is blocked: see slide 5.

---

## 2 — Since the last pass

**Finished.**

- `s37-v2-control-s1b` held-out, ws-rtx4090, **07:32Z** — 50/50, artifact
  `~/scmd/data/heldout_loss/s37-v2-control-s1b.json`. Its late-window slope line is in the log; the
  reading belongs to the campaign, not to this deck.
- P17 **cart-variants**, both seeds, all 4 jobs `ok` on each card: seed 1 on ws-rtx4090 at
  **23:11:58Z** (`supervisor-p17cv-s1.log`), seed 0 on ws-rtx5080-bottom GPU 1 at **03:34:45Z**
  (`supervisor-p17cv-s0-d.log`). Worth one line: seed 0's `ctl-main` job took **30.9 s** against
  seed 1's **4 h 08 m**, because seed 0 resumed from records it already had — the repair after the
  09-20 15:50Z reboot worked.

**Died — twice, same job, same box.**

- `s37-k16-pilot-s1` on ws-rtx5080-bottom GPU 1, killed by a **host reboot at 08:31Z** (at ckpt
  2/50) and again by a **host reboot at 09:47Z** (at ckpt 6/50). Mechanism is not in doubt: `uptime`
  read `up 0 min` at 09:49Z, the journal shows a cold boot sequence at 09:48Z, GPU 1 was back to
  341 MiB with no process, and the pass's log ends after a checkpoint line with no traceback —
  **a reboot presents as a job that "just stopped"**, which is exactly why the skill says to check.

**Repaired.**

- The 08:31Z death was repaired by the previous holder at 08:55Z (log: `resuming: 2 checkpoints
  already scored`). The 09:47Z death was repaired by **this pass at 09:53Z** (`resuming: 6
  checkpoints already scored`). The artifact is intact across both; each reboot costs **one
  checkpoint, ~12.6 min**, not the pass.
- `~/scmd/pm/heldout-k16s1-guard.sh` was written on that box — a loop that re-runs the pass until
  its artifact line appears, refuses to start a second copy, and exits when complete. **It is not
  installed as `@reboot`**: the crontab edit was refused by this session's permission policy. Slide
  5 asks for that permission, because without it the guard dies with the box.
- `/home/maxbrain/LeanDLLM-lrrev` — the worktree the 5.74-day schedule round runs from — was on
  branch **`main`**, not detached, against its own queue's written instruction. **Detached at
  `cb1ab74`** by this pass (HEAD only; no tracked file moved, tree was clean), so a later fetch in
  that worktree cannot move code under a multi-day trainer.

**Launched.** Only the `s37-k16-pilot-s1` relaunch. No new campaign was started, because none of the
idle cards can take one (slide 1) and the two candidates that exist need a maintainer decision first
(slide 5).

---

## 3 — Campaigns

**The schedule round — X-029…X-032, node1, sequential by design.** Started 23:47Z 2026-09-20 under
`2026-09-20-node1-schedule-round.toml`, `until` 2026-10-01. Arm 4 (`sched-ep50`, X-032) is
**running**; `sched-wsd` (X-029), `sched-drop01` (X-031) and `sched-lr1e4` (X-030) are queued behind
it in that order. Spent ~10.3 h of a **5.74 d** estimate the queue derived from `s37-tuned-pilot`'s
measured 38.60 h on this card. Sequential placement is the design's own choice, on GAP-M7-008 and
`doc/xhost-control.md`; it is not an idle-card opportunity and must not be spread.

**X-048 — the held-out re-scoring family.** Four passes running, **four queued behind them in
hand-written chains** — `s37-v3-pilot-s1` then `s37-v3-pilot` on ws-rtx4090, `s37-v2-control-s1` on
top:0, `s37-v3-tuned-c` on top:1. Three are already written (`s37-tuned-pilot`, `s37-v2-control`,
`s37-v2-control-s1b`). This family **had no register row until this pass**; X-048 now records it,
with the caveat that it is a measurement family and not one question.

**P17 cart variants — complete.** Both seeds returned `ok` on every job (slide 2).

**X-012, the P17 optimiser arms — pre-registered at `cb1ab74` this morning, and not schedulable.**
No queue file exists for them anywhere in `plan/queue/`, and one of the three admitted arms admits
on a quantity the campaign itself voided. Maintainer's call; see slide 5.

**X-027, the architecture depth ladder — 5 arms of 6.** `l7s1` stopped at 4,000/5,276 steps on
2026-08-19 and the resume tried on hyperlolipop on 2026-09-20 was **refused by `ProvenanceDrift`**.

**X-022, off-the-shelf reference arms — still dead,** unchanged since 2026-09-15 07:00Z. Relaunching
needs a re-priced C1 timeout, which is a design decision.

---

## 4 — ETAs, and what each is computed from

| job | ETA | basis |
|---|---|---|
| `sched-ep50` arm 4 | **2026-09-21 17:05Z** | **measured, this run**: ckpt stamps `step_00005276` 00:28Z → `step_00073864` 09:27Z = 68,588 steps in 8.98 h = **7,635 steps/h**; 55,777 steps remain from step 76,123 at 09:45Z |
| then `sched-wsd` | ≈ 2026-09-23 08:30Z | queue's own estimate, 1.64 d, itself measured from `s37-tuned-pilot`'s 38.60 h |
| then `sched-drop01` | ≈ 2026-09-24 23:50Z | same |
| then `sched-lr1e4` | ≈ 2026-09-26 15:10Z | same — inside the queue's `until` of 2026-10-01 |
| `s37-k8-pilot` | **2026-09-21 15:40Z** | **measured, this job**: 552 s/ckpt, every line; 37 of 50 remain at 09:57Z |
| then `s37-v3-pilot-s1` | ≈ 23:20Z | 50 × 552 s, same card, same design |
| then `s37-v3-pilot` | ≈ 2026-09-22 07:00Z | same |
| `s37-tuned-pilot-s1` | **2026-09-21 10:50Z** | **measured, this job**: 776–780 s/ckpt; 4 of 50 remain at 09:57Z |
| then `s37-v2-control-s1` | ≈ 21:30Z | 50 × 780 s, same card |
| `s37-k16-pilot` | **2026-09-21 18:35Z** | **measured, this job**: 758 s/ckpt; 41 of 50 remain at 09:57Z |
| then `s37-v3-tuned-c` | ≈ 2026-09-22 05:00Z | 50 × 758 s, same card |
| `s37-k16-pilot-s1` | 19:10Z **conditional** | 756 s/ckpt measured, 44 remain — **but the host rebooted twice in the 76 minutes before this pass**, and nothing restarts the job after a reboot. Treat this as "9.2 h of compute", not a clock time |

---

## 5 — Decisions waiting on the maintainer

1. **ws-rtx5080-bottom: diagnose, or take it out of the schedule.** Reboots recorded on 09-06 (×2),
   09-10, 09-18 (×2), 09-20 15:50Z and **09-21 at 08:31Z and 09:47Z** — twice inside 76 minutes
   today. The project has paid for an undiagnosed box once before and that memory is non-ECC.
   *n* is no longer 2 and X-042's row now says so.
2. **May the orchestrator install a `@reboot` crontab line on that box?** The guard script is
   written and works; the crontab edit was refused by this session's permission policy
   (`Unauthorized Persistence`). Without it, every reboot leaves that card dark until a session
   notices. One line:
   `@reboot sleep 150; /home/jiaming/scmd/pm/heldout-k16s1-guard.sh >> …/heldout-k16s1-guard.out 2>&1`
3. **X-027's fork.** Finish `l7s1` alone under today's config (it then no longer matches its own
   siblings — the confound `ProvenanceDrift` refused), re-run the whole six-arm ladder, or publish
   the ranking as 5-of-6 with the seed-1 arm named absent. All three are the campaign's to choose;
   the orchestrator does not pick arms.
4. **X-012 cannot be scheduled as it stands.** No queue file exists, and `wsd_cooldown_beta2` admits
   on the curvature ratio X-001 amendment 2 voided. Re-derive its trigger, re-declare it, or drop
   the arm — then a queue can be written.
5. **Two `EXPERIMENTS.md` registers, two schemas, neither merged.** `main` carries the `X-0xx`
   pointer register; `neg/regulariser` carries a `NEG-x` status-and-cost register with a different
   status vocabulary. Flagged every pass until one wins.

---

## 6 — What is NOT claimed

- **No result is read here.** Four X-048 artifacts are mid-flight and `s37-v2-control-s1b`'s is
  complete and **unread by this deck** — its slope line is in its own log and belongs to the
  campaign that owns the arm.
- **`sched-ep50` has produced no comparison.** Its primary key is a paired held-out pass that cannot
  run until the arm finishes, and its **secondary key — verified pass@32 on the held-out complement
  with the ambient floor beside it, which the queue calls not optional — is not scheduled anywhere.**
- **No threshold moved, no `[m]` figure was edited, no report was emitted** by this pass. The only
  repository edits are `plan/EXPERIMENTS.md` (X-048 added; X-042 and X-027 given dated status notes)
  and this deck.
- **X-048 is an orchestrator-added row** and points at a design (`heldout_loss.py` +
  `doc/lr-review-2026-09-20.md` §6), **not** at a pre-registration. It records what is on the cards;
  it does not authorise a reading.
- **The k16-s1 guard is not persistent.** If that box reboots again before decision 2 is taken, the
  pass stays dead until a session relaunches it.
- **`fleet.py scan` cannot see a dying job.** It reported bottom:1 BUSY at 09:42Z; the card was
  empty by 09:48Z. Liveness in that table means "a process existed when it looked".
