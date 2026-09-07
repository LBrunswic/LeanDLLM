#!/usr/bin/env python3
"""Roll a run's metric index back to a step so a lost-checkpoint arm can restart. CPU only.

    python tools/rollback_run.py --run sweep-s37_screen_s1-s37s1-ctl            # dry run
    python tools/rollback_run.py --run sweep-s37_screen_s1-s37s1-ctl --apply
    python tools/rollback_run.py --run <id> --to-step 5276 --apply

NOT A MEASUREMENT. It writes only to `$data_root/metrics.sqlite3`, through the store's own
`MetricStore.resume`, which appends a `resume` RECORD and then applies it — so the deletion is part
of the replay and a rebuilt index is the same index, not a fuller one. It is not a `DELETE` behind
the store's back and must never become one.

THE FAILURE IT EXISTS FOR, MEASURED 2026-09-07. `ws-rtx5080-bottom` rebooted 8 minutes into the
round. Its two in-flight screen arms had no checkpoint to resume from — `configs/pilot40m-screen.toml`
sets `ckpt.every_steps = 42208` on a 21,104-step arm, so the only write is at the end — and the
supervisors, launched with `setsid nohup`, do not survive a reboot. Restarting them looked like it
would simply cost the elapsed steps. It did not, because of how two correct rules interact:

  * the checkpoint is gone, so `scmd.train.run --resume` starts the arm at step 0 and never calls
    `MetricStore.resume`, which is what a real checkpoint-resume would have triggered;
  * the STORE survived the reboot, and it is append-only: `AppendOnly: step 1 was already logged
    (last = 5884). Steps are strictly increasing; a re-logged step is either a duplicate write or a
    resume that forgot to call resume(), and both would put two values on one point of a curve.`

So the arm dies at step 1, every time, and no amount of relaunching fixes it. `tools/sweep.py`
records `train_rc != 0` and moves on — correctly — which on a screen means the seed silently loses
that arm. Both arms this hit were `ctl`, the control every other arm's delta is measured against, so
the cost was not one arm of twelve but the interpretability of the whole seed.

THE RULE IS RIGHT AND IS NOT WHAT SHOULD CHANGE. Two values on one point of a loss curve is worse
than a refusal, and `resume()` exists precisely so a rollback is recorded rather than silent. What
was missing was a way to CALL it without writing a script against `MetricStore` internals at 2am.

WHY `--to-step 0` IS THE DEFAULT AND USUALLY RIGHT HERE: with no checkpoint the arm restarts from
scratch, so every stored row for it describes a trajectory that no longer exists. Where a checkpoint
DOES survive, pass its step — `--resume` will then continue from it and the rows above it are the
ones that must go.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True, action="append", dest="runs",
                    help="run id; repeatable")
    ap.add_argument("--to-step", type=int, default=0,
                    help="keep steps <= this (default 0 = keep none)")
    ap.add_argument("--host", default="")
    ap.add_argument("--apply", action="store_true",
                    help="without this, print what would be deleted and change nothing")
    a = ap.parse_args()

    from scmd.common.paths import load_host_config
    from scmd.train.metrics import MetricStore

    cfg = load_host_config(a.host or None)
    db = Path(cfg.metrics_db)
    if not db.is_file():
        raise SystemExit(f"no metric store at {db}")

    # REFUSE A LIVE RUN. Rolling back a run whose trainer is still appending would delete rows out
    # from under it and leave the two disagreeing about `last_step`. The store cannot see the
    # process, so this checks the OS — cheap, local, and the one case where being wrong is expensive.
    import subprocess
    live = subprocess.run(["pgrep", "-af", "scmd.train.run"], capture_output=True, text=True).stdout
    # `--run-id <rid>`, not `rid in live`, and the difference is not pedantry: `pgrep -f` matches
    # every process whose command line contains the pattern, INCLUDING the shell this script was
    # typed into, whose command line contains this script's own text. A substring test therefore
    # reported a run id as live because the id appeared in the invocation asking about it. A trainer
    # is always launched with `--run-id`, so that is what to look for.
    for rid in a.runs:
        if any(f"--run-id {rid}" in ln for ln in live.splitlines()):
            raise SystemExit(
                f"REFUSED: {rid} appears in a live `scmd.train.run` command line. Stop it first — "
                "rolling back a store a trainer is appending to would delete rows underneath it.")

    store = MetricStore(db, runs_root=cfg.runs_root)
    rc = 0
    for rid in a.runs:
        row = store._conn.execute(                                        # noqa: SLF001
            "select count(*), max(step) from step_metric where run_id=?", (rid,)).fetchone()
        n, mx = int(row[0]), row[1]
        if not n:
            print(f"{rid}: no step rows — nothing to roll back")
            continue
        doomed = store._conn.execute(                                     # noqa: SLF001
            "select count(*) from step_metric where run_id=? and step>?", (rid, a.to_step)).fetchone()[0]
        print(f"{rid}: {n:,} rows, max_step={mx}; would delete {doomed:,} above step {a.to_step}")
        if not a.apply:
            rc = 1
            continue
        res = store.resume(rid, a.to_step)
        after = store._conn.execute(                                      # noqa: SLF001
            "select count(*), max(step) from step_metric where run_id=?", (rid,)).fetchone()
        print(f"  resume({a.to_step}) -> steps_deleted={res.steps_deleted} "
              f"evals_deleted={res.evals_deleted}; now {after[0]:,} rows, max_step={after[1]}")
    if not a.apply:
        print("\nDRY RUN — nothing was changed. Re-run with --apply.")
    return rc


if __name__ == "__main__":
    sys.exit(main())
