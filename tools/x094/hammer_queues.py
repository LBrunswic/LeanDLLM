"""X-094 WP-X4: emit the LeanHammer arms' CPU queues — schema 2, one queue per (pin, arm, budget). Emits; never
places (placement is the orchestrator's, after scmd-bench's review).

    PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd-t211/bin/python tools/x094/hammer_queues.py \\
        --commands /data/scmd/data/x094/jobs/commands-headline-primary.json \\
        --rates /data/scmd/scratch/x094/hammer-pilot/rates.json --checkout /home/maxbrain/LeanDLLM-x094-<sha> \\
        --until 2026-11-03T00:00:00.000Z

Reads a `hammer_jobs.py build` commands file and writes `<out-dir>/<date>-node1-x094-<label>-<pin>-<set>.toml`
(default out-dir /data/scmd/scratch/x094/queues/hammer/, never plan/queue). Each (population, condition) of the
queue's (pin, arm, budget) is three jobs, in order:
- the arm's `v5e-verify` (H-OPEN inside its premise server: `hammer_jobs.py run --server`, which brings the
  server up, health-checks /retrieve before the verify starts and brings it down after, whatever happened);
- its GOLD CONTROL, the same targets' gold proofs in the same environment, profile and rule (scmd-bench's
  review: the extra imports change the environment the module's own declarations elaborate in);
- the "Try this" re-verification (R-5), `after` the arm's verify: every captured script, an ordinary candidate
  (an H-OPEN arm's inside its premise server too, as the pilot measured it: the same environment as the arm).

THE ORPHAN RULE (make_queues' X-022 lessons, for CPU jobs): the supervisor's timeout kills its direct child
only. So every job runs under `hammer_jobs.py run --max-wall-s B`, which kills its WHOLE process tree (the
scmdb workers included, which live in sessions of their own) at B = 2.0 x expected, while `timeout_s` =
2.5 x expected, raised to B + the kill grace + 5 min where needed. A stopped job exits 75; v5e-verify is not
resumable, so a stopped job re-runs whole.

RATES: `--rates` names the measured rates file (`hammer_jobs.py`'s pilot, scripts/pilot rates) with its source
recorded per job; one rate per (pin, kind) for kinds `arm-H-OPEN`, `arm-H-BASE`, `gold`, `trythis`, in wall
seconds per target at the measured `--jobs`, scaled to the queue's `--jobs` linearly (a DECLARED assumption,
written into each job's `expected_minutes_source`), plus `server_up_s` for an H-OPEN job.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

OUT_DIR = Path("/data/scmd/scratch/x094/queues/hammer")
TIMEOUT_FACTOR = 2.5
MAX_WALL_FACTOR = 2.0
GRACE_S = 60
#: the verify's own start-up (pins, release layer, the oracle's lake build no-op) and the extra imports'
#: resolution (sha256 of the closure), minutes: measured by the pilot's run log as a floor, declared here
STARTUP_MIN = 2.0
PY = "/home/maxbrain/miniconda3/envs/scmd-t211/bin/python"
DATA_ROOT = Path("/data/scmd")


def _refuse(msg: str) -> None:
    raise SystemExit(f"hammer_queues: {msg}")


def _q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def _rate(rates: dict, pin: str, kind: str) -> tuple[float, int, str]:
    r = (rates.get("rates") or {}).get(pin, {}).get(kind)
    if not r:
        _refuse(f"no measured rate for ({pin}, {kind}) in --rates")
    return float(r["s_per_target"]), int(r["jobs"]), str(r["source"])


def job_spec(jid: str, title: str, argv_inner: list[str], *, minutes: float, src: str, cwd: str,
             server: str | None, after: list[str], stop_dir: Path) -> dict[str, Any]:
    max_wall_s = math.floor(MAX_WALL_FACTOR * minutes * 60)
    timeout_s = max(math.ceil(TIMEOUT_FACTOR * minutes * 60), max_wall_s + GRACE_S + 300)
    argv = [PY, "tools/x094/hammer_jobs.py", "run", "--max-wall-s", str(max_wall_s),
            "--stop-file", str(stop_dir / f"{jid}.STOP"), *(["--server", server] if server else []), "--",
            *argv_inner]
    return {"id": jid, "title": title, "needs_gpu": False, "timeout_s": timeout_s, "expected_minutes": minutes,
            "expected_minutes_source": src, "on_fail": "continue", "cwd": cwd, "argv": argv, "after": after,
            "max_wall_s": max_wall_s}


def build(commands: dict, rates: dict, *, checkout: str, until: str, jobs: int, created: str = "",
          rates_path: str = "") -> list[tuple[str, str]]:
    """`[(name, toml text)]`, one queue per (pin, label) of the commands file."""
    from scmd.pm.queue import TIMEOUT_FACTOR as FLOOR
    from scmd.pm.queue import parse_queue

    if TIMEOUT_FACTOR < FLOOR or MAX_WALL_FACTOR >= TIMEOUT_FACTOR:
        _refuse("timeout factor below X-043's floor, or the self-bound not below the timeout")
    created = created or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for j in commands["jobs"]:
        groups[(j["pin"], j["label"])].append(j)
    stop_dir = DATA_ROOT / "pm"
    out = []
    for (pin, label), js in sorted(groups.items()):
        specs, lines = [], []
        for j in sorted(js, key=lambda x: (x["pop"], x["cond"])):
            n = int(j["n_targets"])
            p2m = j["pop"] == "v6b_p2m"
            jj = 1 if p2m else jobs
            for kind, argv, n_units, extra in (
                    (f"arm-{j['arm']}", j["argv"], n, j["server"]),
                    ("gold", j["gold"]["argv"], int(j["gold"]["n_targets"]), None),
                    ("trythis", j["trythis_argv"], n, j["server"])):
                s, at_jobs, rsrc = _rate(rates, pin, kind)
                if p2m:
                    s, at_jobs = s * 8.0, 1        # P2M: 64 GB workers one at a time, modules ~8x mathlib's
                minutes = round(STARTUP_MIN + (rates.get("server_up_s", 90) / 60.0 if extra else 0.0)
                                + n_units * s * at_jobs / jj / 60.0, 1)
                src = (f"{n_units} targets x {s:g} s/target measured at --jobs {at_jobs} ({rsrc}; {rates_path}), "
                       f"scaled linearly to --jobs {jj} (declared), + {STARTUP_MIN:g} min start-up"
                       + (f" + {rates.get('server_up_s', 90):g} s premise-server up/health" if extra else "")
                       + ("; P2M x8 per target and --jobs 1 (D6, declared)" if p2m else ""))
                argv = [*argv]
                if kind != "trythis" and "--jobs" in argv:
                    argv[argv.index("--jobs") + 1] = str(jj)
                if kind == "trythis":
                    argv[argv.index("--jobs") + 1] = str(jj)
                base_id = f"x094-{label}-{pin}-{j['pop']}-{j['cond']}".replace(".", "_")
                jid = base_id + {"gold": "-gold", "trythis": "-trythis"}.get(kind, "")
                title = {"gold": f"X-094 gold control beside {label} ({pin} {j['pop']} {j['cond']}), same profile",
                         "trythis": f"X-094 {label} Try-this re-verification (R-5), {pin} {j['pop']} {j['cond']}"
                         + (f", premise server {extra}" if extra else "")
                         }.get(kind, f"X-094 {label} {pin} {j['pop']} {j['cond']}: {n} targets, n = 1"
                               + (f", premise server {extra}" if extra else ""))
                after = [base_id] if kind == "trythis" else []
                specs.append(job_spec(jid, title, argv, minutes=minutes, src=src, cwd=checkout, server=extra,
                                      after=after, stop_dir=stop_dir))
                lines.append(f"{jid}: expected {minutes:g} min, self-bound {specs[-1]['max_wall_s']} s, "
                             f"timeout {specs[-1]['timeout_s']} s")
        set_name = commands["set"]
        name = f"{created[:10]}-node1-x094-{label}-{pin}-{set_name}".replace(".", "_")
        note = "\n".join([
            f"X-094 WP-X4 — LeanHammer arm {label} at {pin} ({commands['budget']} budget), set {set_name}; emitted by "
            "tools/x094/hammer_queues.py from " + str(commands.get("out", "")) + ". One queue per (pin, arm, budget).",
            "CPU only (node1 CPUs 16-31 via taskset, a capped scope around each driver, TMPDIR on NVMe). Every job runs "
            "under hammer_jobs.py run --max-wall-s (2.0x expected), below its timeout_s (2.5x): the supervisor's timeout "
            "kills its child only, and the scmdb workers live in sessions of their own.",
            f"STOP: touch {stop_dir}/<job id>.STOP; a stopped job exits 75 and re-runs whole (v5e-verify is not resumable).",
            "Placement waits for scmd-bench's review and the orchestrator; nothing here was run on the test populations.",
            "ONE H-OPEN QUEUE PER HAMMER TAG AT A TIME: each H-OPEN job brings its tag's premise server down when it ends, "
            "so a second queue of the same tag running beside it would lose its server mid-verify.",
            *lines])
        if '"""' in note or "\\" in note:
            _refuse("note may not carry a backslash or triple quote")
        text = [f"schema = 2", f"name = {_q(name)}", f"created_at = {_q(created)}", f"until = {_q(until)}",
                f"host_id = {_q('node1')}", "", f'note = """\n{note}\n"""', ""]
        for sp in specs:
            text += ["[[job]]", f"id = {_q(sp['id'])}", f"title = {_q(sp['title'])}", "needs_gpu = false",
                     f"timeout_s = {sp['timeout_s']}", f"expected_minutes = {sp['expected_minutes']!r}",
                     f"expected_minutes_source = {_q(sp['expected_minutes_source'])}",
                     f"on_fail = {_q(sp['on_fail'])}", f"cwd = {_q(sp['cwd'])}"]
            if sp["after"]:
                text.append("after = [" + ", ".join(_q(a) for a in sp["after"]) + "]")
            text += ["argv = [" + ", ".join(_q(x) for x in sp["argv"]) + "]", ""]
        t = "\n".join(text)
        q = parse_queue(t, source=name)
        ids = {j.id for j in q.jobs}
        assert all(set(j.after) <= ids for j in q.jobs)
        out.append((name, t))
    return out


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--commands", required=True, help="a hammer_jobs.py build commands-<set>-<budget>.json")
    ap.add_argument("--rates", required=True, help="the measured rates (JSON; see the module docstring)")
    ap.add_argument("--checkout", required=True, help="the frozen LeanDLLM checkout the jobs run in (cwd)")
    ap.add_argument("--until", required=True)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--created-at", default="")
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    return ap


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    out_dir = Path(a.out_dir).resolve()
    if (REPO / "plan" / "queue").resolve() in (out_dir, *out_dir.parents):
        _refuse("queues are not written into plan/queue: placement is the orchestrator's")
    commands = json.loads(Path(a.commands).read_text("utf-8"))
    rates = json.loads(Path(a.rates).read_text("utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, text in build(commands, rates, checkout=a.checkout, until=a.until, jobs=a.jobs,
                            created=a.created_at, rates_path=str(a.rates)):
        p = out_dir / f"{name}.toml"
        p.write_text(text, encoding="utf-8")
        print(p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
