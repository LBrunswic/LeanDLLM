#!/usr/bin/env python3
"""Where the 2026-09-07 six-card round has got to — one line per card, from the workers' own stores.

    python tools/round_status.py                 # every card
    python tools/round_status.py --card node1    # one

NOT A MEASUREMENT AND NOT A GATE. It ssh's out, reads each worker's `metrics.sqlite3` read-only and
its `data/sweeps/<batch>.json`, and prints. It writes nothing anywhere, satisfies no
`required_measurement`, and no number it prints may be quoted as an `[m]` figure — the wall-clock
and step-rate columns in particular are cross-architecture by construction and exist to answer "is
this card still moving", not "how fast is this model".

WHY IT READS THE WORKER'S STORE RATHER THAN THE JOB LOG. `scmd.pm.supervisor`'s log says which JOB
is running; a job here is a whole 12-arm sweep, so for ~44 hours it says the same thing. The store
says which ARM and which step, which is the only thing that distinguishes "running" from "stuck".
`connect_readonly`'s double refusal (`mode=ro` plus `query_only`) is what makes reading a store a
33-hour run is appending to safe.

THE `IDLE` LINE IS THE ONE TO ACT ON. A card whose newest step is older than `--stale-min` is either
finished or dead, and those look identical from here — check its supervisor log to tell them apart.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

#: (label, ssh host or "" for local, SCMD_HOST, data_root, sweep batch or "" for a plain run).
#: Hard-coded rather than read from `config/fleet.toml` because the manifest knows which CARDS
#: exist and this table is which WORK is on them, which is a property of the round and not of the
#: hardware. When the round ends this file is deleted; the manifest is not.
CARDS: list[tuple[str, str, str, str, str]] = [
    ("node1 seed0",     "",                  "node1",               "/data/scmd",         "s37_screen"),
    ("ws4090 corpus",   "ws-rtx4090",        "jiaming-US-Desktop-Infinite-RS",
                                                                    "/home/jiaming/scmd", ""),
    # ws-rtx5080-bottom cards 0 and 1 — seeds 1 and 2 — WITHDRAWN FROM THE ROUND, maintainer
    # decision 2026-09-08. The box crashed uncleanly three times in the round's first four hours
    # (journals ending mid-line at 01:20:01 and 01:52:23 EDT with no shutdown sequence, then
    # unreachable from 04:53Z onward) and completed ZERO of its twelve arms across three launches,
    # while the identical ws-rtx5080-top cards ran continuously. Each recovery also cost a store
    # rollback, because a crash that takes the checkpoint and spares the append-only store leaves
    # the arm unrestartable (`tools/rollback_run.py`).
    #
    # THE SCREEN IS THEREFORE THREE SEEDS, NOT FIVE — 0 on node1, 3 and 4 on ws-rtx5080-top — and
    # that is a hardware loss rather than a design choice. It must be reported as one. The
    # promotion rule survives it: sign agreement across three seeds is what ranks an arm, against
    # `[S30]`'s two, so the round is stronger than its predecessors on that axis and weaker than
    # this round intended. One-seed-per-card is why the loss is clean: two whole seeds are absent,
    # rather than every contrast being half-missing.
    ("5080t/0 seed3",   "ws-rtx5080-top",    "ws-rtx5080-top",      "/home/ladmin/scmd",  "s37_screen_s3"),
    ("5080t/1 seed4",   "ws-rtx5080-top",    "ws-rtx5080-top-gpu1", "/home/ladmin/scmd",  "s37_screen_s4"),
]

_PROBE = r'''
import json, os, sqlite3, subprocess, sys, time
db, batch, host_id = sys.argv[1], sys.argv[2], sys.argv[3]
out = {"arms_done": None, "arms_total": None, "run": None, "step": None, "age_s": None,
       "ms": None, "evals": None}
try:
    c = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    c.execute("PRAGMA query_only = 1")
    # The newest run that has logged a step. `heartbeat_at` is not it: a killed trainer leaves a
    # stale heartbeat, and a step row cannot be written by a process that is gone. Ordered through
    # the `run` table's `created_at` rather than by `rowid`, because `step_metric` is WITHOUT
    # ROWID and selecting one raises `no such column` rather than returning anything.
    # FILTERED ON `run.host`, WHICH IS THE WHOLE REASON THIS IS PER-CARD AND NOT PER-BOX. Both
    # cards of a dual-card machine share one `metrics.sqlite3`, so without this every row on that
    # box reports whichever arm wrote last — the two cards would look like one. `run.host` is
    # stamped from the host TOML, and the per-card host ids (`ws-rtx5080-bottom` /
    # `ws-rtx5080-gpu1`) are exactly what makes the two separable.
    #
    # ORDERED BY `heartbeat_at`, NOT `created_at`, AND THE DIFFERENCE IS NOT COSMETIC. `created_at`
    # is stamped once when a run id is first registered and does NOT move on `--resume`, so a long
    # sweep arm that resumed looks older than any short run started since — this file reported a
    # 60-step preflight as the live job on a card that was 1,436 steps into its screen. Ordering by
    # the heartbeat asks "which run is writing NOW", which is the actual question. A killed trainer
    # does leave a stale heartbeat, and that is handled the other way: `age_s` below is the store's
    # file mtime, so a card whose newest heartbeat is old reads IDLE regardless of what it names.
    r = c.execute("select s.run_id, max(s.step) from step_metric s "
                  "join run r on r.run_id = s.run_id where r.host = ? "
                  "group by s.run_id "
                  "order by max(coalesce(r.heartbeat_at, r.created_at)) desc limit 1",
                  (host_id,)).fetchone()
    if r:
        out["run"], out["step"] = r[0], r[1]
        w = c.execute("select max(wall_s), avg(step_ms), count(*) from step_metric "
                      "where run_id=?", (r[0],)).fetchone()
        out["ms"] = w[1]
        out["evals"] = c.execute("select count(*) from eval_metric where run_id=?",
                                 (r[0],)).fetchone()[0]
    # File mtime, not a stored timestamp: it moves whenever ANY writer touches the store, which is
    # the question ("is something alive") rather than what the newest row happens to say.
    out["age_s"] = time.time() - os.path.getmtime(db)
except Exception as e:
    out["err"] = "%s: %s" % (type(e).__name__, e)
# LIVE PROCESSES, BECAUSE THE STORE IS NOT THE ONLY KIND OF WORK. An EVAL campaign —
# `sampler_screen.py` drawing, `verify_pool.py` judging — writes no `step_metric` row at all, so a
# card at 99% utilisation for six hours reads IDLE off the store alone. Measured 2026-09-08: node1
# was sampling [S38] at 8.9 GB and 99% while this file called it "IDLE 99m". A check-in acting on
# that would have relaunched a busy card, which is the one thing the never-relaunch rule exists to
# prevent — and it would have done it to the card that was NOT unreachable.
try:
    ps = subprocess.run(["pgrep", "-af", "scmd.train.run|sampler_screen|verify_pool|sweep.py"],
                        capture_output=True, text=True, timeout=20).stdout
    out["live"] = [ln.split()[1].split("/")[-1] if len(ln.split()) > 1 else "?"
                   for ln in ps.splitlines() if "pgrep" not in ln][:3]
except Exception:
    out["live"] = None
if batch:
    # ARMS DONE COMES FROM THE STORE, NOT FROM THE SWEEP ARTIFACT, and that is the difference
    # between a useful column and a useless one. `tools/sweep.py` writes
    # `data/sweeps/<batch>.json` ONCE, when the whole batch ends — so on a 44-hour twelve-arm
    # sweep the artifact reads 0 for 44 hours and then 12. The store is appended per step, so an
    # arm that has reached the budget is visible the moment it does.
    #
    # `>= budget` rather than `== budget`: `--steps N` means N MORE steps on a resume, and a
    # re-run arm can overshoot its nominal total by the tail of a partial epoch.
    try:
        rows = c.execute(
            "select s.run_id, max(s.step) from step_metric s join run r on r.run_id = s.run_id "
            "where r.host = ? and s.run_id like ? group by s.run_id",
            (host_id, "sweep-%s-%%" % batch)).fetchall()
        out["arms_total"] = 12
        out["arms_done"] = sum(1 for _rid, st in rows if (st or 0) >= 21104)
        out["arms_seen"] = len(rows)
    except Exception as e:
        out["err"] = (out.get("err") or "") + " sweep: %s" % e
print(json.dumps(out))
'''

REMOTE_PY = {
    "": "/home/maxbrain/miniconda3/envs/scmd/bin/python",
    "ws-rtx4090": "/home/jiaming/anaconda3/envs/scmd/bin/python",
    "ws-rtx5080-bottom": "/home/jiaming/miniconda3/envs/scmd/bin/python",
    "ws-rtx5080-top": "/home/ladmin/miniconda3/envs/scmd/bin/python",
}


def probe(host: str, data_root: str, batch: str, host_id: str, timeout: float) -> dict:
    py = REMOTE_PY[host]
    inner = [py, "-c", _PROBE, f"{data_root}/metrics.sqlite3", batch, host_id]
    cmd = inner if not host else ["ssh", "-n", "-o", "BatchMode=yes",
                                  "-o", f"ConnectTimeout={int(timeout)}", host,
                                  " ".join(_q(a) for a in inner)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"err": "ssh timeout"}
    if r.returncode != 0:
        return {"err": (r.stderr or "").strip().splitlines()[-1:] or ["exit %d" % r.returncode]}
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception as e:
        return {"err": f"unparseable: {e}"}


def _q(s: str) -> str:
    return "'" + s.replace("'", "'\\''") + "'"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--card", default="", help="substring; default every card")
    ap.add_argument("--stale-min", type=float, default=20.0,
                    help="a store untouched for longer than this is reported IDLE")
    ap.add_argument("--timeout", type=float, default=60.0)
    a = ap.parse_args()

    print(f"round status · {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}")
    print(f"{'card':16s} {'arms':>7s}  {'run':38s} {'step':>8s} {'ms':>7s} {'ev':>4s}  state")
    idle = 0
    for label, host, scmd_host, root, batch in CARDS:
        if a.card and a.card not in label:
            continue
        d = probe(host, root, batch, scmd_host, a.timeout)
        if d.get("err"):
            print(f"{label:16s} {'?':>7s}  {'-':38s} {'-':>8s} {'-':>7s} {'-':>4s}  ERROR {d['err']}")
            idle += 1
            continue
        arms = (f"{d['arms_done']}/{d['arms_total']}"
                if d.get("arms_total") is not None else "n/a")
        age = d.get("age_s") or 0.0
        live = d.get("live") or []
        # EITHER SIGNAL IS ENOUGH TO BE ALIVE. The store moving covers training; a live process
        # covers eval, which writes no step rows. Only both being quiet is idle.
        if age < a.stale_min * 60:
            state = "running"
        elif live:
            state = f"running (eval: {len(live)} proc)"
        else:
            state = f"IDLE {age/60:.0f}m"
            idle += 1
        print(f"{label:16s} {arms:>7s}  {str(d.get('run'))[:38]:38s} "
              f"{d.get('step') or 0:>8d} {d.get('ms') or 0:>7.1f} {d.get('evals') or 0:>4d}  {state}")
    print(f"\n{len(CARDS) - idle} of {len(CARDS)} card(s) moving.")
    # Non-zero when anything needs a human: a check-in can then be one command whose exit code is
    # the answer, rather than a table someone has to read.
    return 1 if idle else 0


if __name__ == "__main__":
    sys.exit(main())
