# Orchestrator deck — 2026-09-21 12:00Z

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

Second pass of the day, same holder (`6c9b3efe`, node1). The 10:05Z deck is superseded by this one;
its Dropbox copy of this morning stays as the record of what was believed then.

**One sentence if you read nothing else: `ws-rtx5080-bottom` rebooted a THIRD time, at 10:39Z, and
the decision it is waiting on is now costing a card most of every hour.**

---

## 1 — Now

**5 of 7 cards working** (4 of 7 when this pass opened; the fifth was relaunched at 11:53Z).

| card | job | campaign | position at 11:56Z | ETA (basis on slide 4) |
|---|---|---|---|---|
| node1:0 | `sched-ep50` | schedule round arm 4 = **X-032** | step 92,751 / 131,900 · epoch 35/50 | **17:05Z today** |
| ws-rtx4090:0 | `heldout_loss s37-k8-pilot` | **X-048** (arm is X-021's) | ckpt 26/50 | **15:35Z today** |
| ws-rtx5080-top:0 | `heldout_loss s37-v2-control-s1` | **X-048** | ckpt 5/50 · started 10:38Z | **21:40Z today** |
| ws-rtx5080-top:1 | `heldout_loss s37-k16-pilot` | **X-048** (arm is X-021's) | ckpt 18/50 | **18:35Z today** |
| ws-rtx5080-bottom:1 | `heldout_loss s37-k16-pilot-s1` | **X-048** | ckpt 9/50 · **third launch today** | 20:30Z **if the box survives — it has not once today** |
| ws-rtx5080-bottom:0 | — **IDLE** | — | — | cannot fit the family: 13.51 GB free against 13.92 GB allocated |
| hyperlolipop:0 | — **IDLE** | — | — | its only designed candidate is blocked; slide 5 item 3 |

**bottom:0, re-measured this pass.** The foreign reranker now holds 2,790 MiB, leaving **13,513 MiB**
against the **13,916 MiB** the running pass allocates on the twin card. It still does not fit, and
micro-batch 16 would leave the family — `micro_batch` is in the `design_sha`.

**hyperlolipop, checked again this pass.** Its sweeps directory holds per-arm artifacts for `l14`,
`l20`, `l5`, `l7s0` and `l7s2` and **no `sweep-arch-l7s1.json`** — confirming X-027's missing arm is
the only designed, unfinished work that card can reach, and it is blocked on a fork that is the
campaign's to take.

---

## 2 — Since the 10:05Z pass

**Completed.**

- **`s37-tuned-pilot-s1` held-out finished at ~10:38Z**, 50/50, artifact
  `~/scmd/data/heldout_loss/s37-tuned-pilot-s1.json` on ws-rtx5080-top. Its log ends in the
  completion line and a late-window slope; **this deck does not read either** — that is the seed-1
  half of the pair the schedule round is predicated on, and it belongs to the campaign.
  Its calendar entry predicted 10:50Z; it was 12 minutes early.
- The card's chain advanced by itself: **`s37-v2-control-s1` started 10:38Z** and is at 5/50.

**Died — third time today, same box, same job.**

- **`ws-rtx5080-bottom` rebooted at 10:39Z** and killed `s37-k16-pilot-s1` at checkpoint 9/50. It
  had banked three checkpoints (7, 8, 9) in the 40 minutes it was given. Reboots today: **08:31Z,
  09:47Z, 10:39Z** — intervals of **76 and 52 minutes**. The card then sat dark for **74 minutes**,
  because nothing on that box restarts anything.
- Mechanism, again the host's and not the job's: `last reboot` shows the third cold boot, `uptime`
  reads 1:13, GPU 1 fell to 168 MiB, and the pass's log simply ends after a checkpoint line.

**Repaired.**

- Relaunched at **11:53Z, this time under `~/scmd/pm/heldout-k16s1-guard.sh`**, which is now
  running (`attempt 1`, pid 7725). The guard re-runs the pass until its artifact line appears and
  refuses to start a second copy, so a *within-boot* failure now self-heals. **A reboot still kills
  it**, because the `@reboot` crontab line is refused by this session's permission policy.
- The artifact has survived all three deaths: each relaunch printed `resuming: N checkpoints already
  scored` (2, then 6, then 9). The cost of a reboot is one checkpoint, ~12.5 min.

**Launched.** Only that relaunch. No new campaign: the two dark cards are dark for the reasons in
slide 1, not for want of looking.

---

## 3 — Campaigns

**The schedule round — X-029…X-032, node1, sequential by design.** Arm 4 (`sched-ep50`, X-032) is
**70% through** at epoch 35 of 50, holding 7,617 steps/h against the 7,635 measured this morning.
`sched-wsd`, `sched-drop01`, `sched-lr1e4` queued behind it; whole round projected to **~2026-09-26
15:10Z** against the queue's `until` of 2026-10-01. Untouched by this pass.

**X-048 — the held-out re-scoring family.** **Four done** (`s37-tuned-pilot`, `s37-v2-control`,
`s37-v2-control-s1b`, and now **`s37-tuned-pilot-s1`**), four running, three queued behind them
(`s37-v3-pilot-s1` and `s37-v3-pilot` on ws-rtx4090; `s37-v3-tuned-c` on top:1). On today's rates the
family's last pass lands **~07:00Z 22 Sep** — with the exception of `s37-k16-pilot-s1`, whose finish
is a function of the box rather than of the work.

**X-042 — ws-rtx5080-bottom stability — is now the campaign with the largest daily cost.** Three
reboots in four hours, one card dark most of each hour, and a second card on that box that cannot
be used for this family at all. Nothing else on the fleet is losing time at that rate.

**Unchanged this pass:** X-012 (pre-registered, no queue file, one arm admits on a voided
quantity), X-027 (5 arms of 6, `ProvenanceDrift`), X-022 (dead since 2026-09-15).

---

## 4 — ETAs, and what each is computed from

| job | ETA | basis |
|---|---|---|
| `sched-ep50` arm 4 | **2026-09-21 17:05Z** | **measured, this run, this pass**: step 76,123 at 09:45Z → 92,751 at 11:56Z = **7,617 steps/h**; 39,149 steps remain. Agrees with the 7,635 steps/h read from its checkpoint stamps this morning |
| then `sched-wsd` → `sched-drop01` → `sched-lr1e4` | ≈ 09-23 08:30Z, 09-24 23:50Z, **09-26 15:10Z** | the queue's own 1.64 d per arm, itself measured from `s37-tuned-pilot`'s 38.60 h on this card |
| `s37-k8-pilot` | **15:35Z today** | **measured, this job**: 551–552 s/ckpt on every line; 24 of 50 remain at 11:52Z |
| then `s37-v3-pilot-s1` → `s37-v3-pilot` | ≈ 23:15Z, ≈ 06:55Z 22 Sep | 50 × 552 s each, same card, same design |
| `s37-v2-control-s1` | **21:40Z today** | **measured, this job**: 783 s/ckpt; 45 of 50 remain at 11:52Z. Its predecessor on the same card ran 776–780 s |
| `s37-k16-pilot` | **18:35Z today** | **measured, this job**: 758–762 s/ckpt; 32 of 50 remain at 11:52Z |
| then `s37-v3-tuned-c` | ≈ 05:15Z 22 Sep | 50 × 758 s, same card |
| `s37-k16-pilot-s1` | 20:30Z **conditional — do not read as a clock time** | 752 s/ckpt measured; 41 of 50 remain at 11:53Z = **8.6 h of compute**. The box has given this job **40, 50 and ~40 minutes** of life before rebooting. At ~4 checkpoints banked per boot it needs **~10 more boot cycles**, and each cycle currently needs a session to notice |

---

## 5 — Decisions waiting on the maintainer

**Items 1 and 2 are the same decision seen twice and they have now cost a card 74 idle minutes in a
two-hour window.**

1. **ws-rtx5080-bottom: diagnose, or take it out of the schedule.** Eight reboots since 09-06,
   **three today** at 08:31Z, 09:47Z and 10:39Z. Non-ECC memory: a marginal box corrupts silently,
   and this one is rewriting an artifact every 12.5 minutes. The project has paid for an undiagnosed
   box once before.
2. **May the orchestrator install the `@reboot` crontab line there?** The guard script is now
   *running* and handles within-boot failure; the crontab edit that would make it survive a reboot
   was refused by this session's permission policy (`Unauthorized Persistence`). One line:
   `@reboot sleep 150; /home/jiaming/scmd/pm/heldout-k16s1-guard.sh >> /home/jiaming/scmd/pm/heldout-k16s1-guard.out 2>&1`
3. **X-027's fork** — finish `l7s1` alone (it then no longer matches its siblings, which is what
   `ProvenanceDrift` refused), re-run the six-arm ladder, or publish the ranking as 5-of-6. Until
   this is answered hyperlolipop has nothing designed to run.
4. **X-012 cannot be scheduled as it stands** — no queue file anywhere in `plan/queue/`, and
   `wsd_cooldown_beta2` admits on the curvature ratio X-001 amendment 2 voided.
5. **Two `EXPERIMENTS.md` registers, two schemas, neither merged** (`main`'s `X-0xx`;
   `neg/regulariser`'s `NEG-x`). Flagged every pass until one wins.

---

## 6 — What is NOT claimed

- **No result is read here.** `s37-tuned-pilot-s1` completed during this pass and its slope line is
  in its own log; this deck records that it finished and deliberately does not say what it says.
  Four more artifacts are mid-flight.
- **The `s37-k16-pilot-s1` ETA is not a time.** It is 8.6 h of compute on a host that has not once
  today stayed up for two hours.
- **The guard is not proof against a reboot.** It self-heals a crash inside one boot; a reboot ends
  it, and item 2 is what would change that.
- **No threshold moved, no `[m]` figure was edited, no report was emitted.** The only repository
  edits this pass are this deck and its HTML.
- **`fleet.py scan` reports what existed when it looked.** It called bottom:1 BUSY at 09:42Z and the
  card was empty by 09:48Z; this pass it called it IDLE and the reason was 74 minutes old.
- **The 09-21 reboot cadence is described, not modelled.** Three events with intervals of 76 and 52
  minutes are not a failure rate, and this deck does not predict the next one.
