# P15 — caveats

Four of these shape the **design** and not merely the reporting. Each has already cost this project
time or GPU-days; none is hypothetical.

## 1 · A draw is host-dependent, so a contrast is a property of a card

GAP-M7-008: the same checkpoint flips **11 of 200** targets across machines. That is why every
cross-arm draw in this round happens on ONE card and why node1 stops training once it becomes the
measurement host. It is not a caveat to attach to a number afterwards — a contrast drawn across two
cards cannot be repaired by disclosure, because the difference and the effect are confounded.

Verification is the other half and is deterministic: 12,800 candidates over two hosts, **zero
conflicts**. It may shard anywhere Lean exists, which is why `eval.s38_verdict_conflicts` is gated at
0 rather than merely reported — that row is what says the deterministic half still is.

## 2 · A draw stream is not shared across runs

GAP-RUNS-013. `--per-draw-seed` (`seed*1000003 + draw`) is what makes multi-process pairing sound,
and `--resume` is REFUSED without it. The resume key is `(variant, decl, draw)` with **no checkpoint
or seed identity in it**, so two sweep points merged into one out-dir collide silently. Every
campaign gets its own out-dir and its own verdicts file.

## 3 · `needs_gpu` means "the supervisor must hold the lease FOR this job"

It does **not** mean "this job uses the card". `scmd.train.run` and `tools/sweep.py` take their own
lease, so `needs_gpu = true` deadlocks the trainer against a lock held on its behalf (the S32
deadlock, `049764e`). `tools/measure/*` sampling takes no lease of its own and needs `true`. A queue
that gets this backwards is parse-refused, which is the only reason it is a caveat rather than a
recurring incident.

## 4 · A checkpoint policy decides which questions are askable later

The shipped `retain = 16 / pin_first = 16` keeps epochs 0–15 and 85–100 and **deletes the middle**,
which is why the ceiling review's checkpoint sweep could read epochs 1/4/16/40/67/70/100 and no
others — and why `[S34.promotion]`'s best-epoch rule was moot as well as wrong. Every arm of this
round runs `every_steps` = two epochs, `retain = 50`, `pin_first = 50`: the whole curve at 2-epoch
resolution, ~47 GB per arm. **A validation curve cannot be measured on checkpoints that no longer
exist.**

---

## The operational ones, each paid for once

- **A drained queue is invisible unless the monitor is per-CARD.** Both cards of a dual-card box
  share one `metrics.sqlite3`, so a liveness signal taken from the store's file mtime reads FRESH on
  an idle card for as long as its neighbour trains. That printed `running` for a card that had been
  at 0% for two hours (2026-09-11); the earlier form of the same error called a card at 99%
  utilisation `IDLE 99m`, because an eval campaign writes no `step_metric` row. `tools/round_status.py`
  now reads the card's own heartbeat and the driver's own per-index utilisation.
- **Cron check-ins are session-only.** A ~40-hour fleet idle (~2.5 GPU-days) followed a check-in
  schedule dying with its session. Queues survive; the thing that refills them does not.
- **A crash that takes the checkpoint and spares the append-only store leaves an arm
  unrestartable.** `AppendOnly: step N was already logged`. `tools/rollback_run.py --run <id>
  --to-step N --apply` is the repair, and it refuses a run whose id appears in a live command line.
- **`git merge --ff-only ... 2>/dev/null` hides an abort.** It silently failed on a file that had
  gone from untracked to tracked, letting a launch race a missing config: the tuned arm exited 2 and
  the control ran first, inverting the queue's own stated order.
- **zsh does not word-split an unquoted expansion.** `set -- $pair` broke a launch loop; write the
  loop out.
- **`pkill -f` matches your own ssh command line.** It killed the session that issued it. Kill by
  PID.
- **Two rsyncs to one destination race.** Backgrounding a `nohup rsync &` inside a wrapper reports
  the WRAPPER's exit, not the transfer's; acting on that notification started a second rsync beside
  the first, and both left partial temp files.

## And one about the screen itself

**A micro-tier screen does not transfer.** At pilot scale the gains shrink ~3.5× and the ranking
INVERTS. That is why this round's screen is at pilot tier with a cosine that finishes, at 3× the
cost, and why an arm changing several knobs at once waits behind it.
