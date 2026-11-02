"""X-094 / X-095: emit the generation queues — schema 2, one queue per (host, arm). Emits; never places.

    PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd-t211/bin/python tools/x094/make_queues.py \\
        --host node1 --arm DSP-nc --checkout /home/maxbrain/LeanDLLM-x094-<sha> \\
        --set pilot50=/data/scmd/data/x094/prompts/pilot50.jsonl --pilot \\
        --s-per-sample 0.4 --rate-source "doc §5.3 [d] 0.07 card-days / 32k samples, a DECLARED ceiling" \\
        --until 2026-11-03T00:00:00.000Z --cuda 0

Writes `<out-dir>/<date>-<host>-x094-<arm>-<set>.toml` (default out-dir /data/scmd/scratch/x094/queues/,
never plan/queue: placement is the orchestrator's) and prints its path. The text is parsed by
`scmd.pm.queue.parse_queue` before it is written.

WHAT X-022 TAUGHT, AS RULES THIS EMITTER CANNOT BREAK (doc §9):
- ONE QUEUE PER (HOST, ARM), and no `after` across arms: the jobs of one queue are one arm's sets.
- EVERY GENERATION JOB RUNS UNDER `tools/run_until.py` (it starts the generator in its own session and kills
  the process GROUP at its deadline or STOP file).
- AND THE JOB BOUNDS ITSELF BELOW ITS OWN `timeout_s`. The supervisor's timeout is `subprocess.run(timeout=)`
  (`scmd/pm/supervisor.py`), which SIGKILLs run_until alone; run_until's child is in its own session and
  survives, and the GPU lease is released under a live vLLM engine — X-022's 22 GB, by the other door.
  run_until's `--deadline` is absolute (the queue's `until`), so it cannot be the bound. The generator's own
  `--max-wall-s` is: no new chunk/call after `MAX_WALL_FACTOR` (2.0) x expected, while `timeout_s` is
  `TIMEOUT_FACTOR` (2.5) x expected (X-043's floor is 2), raised where needed to the bound plus twice
  what may be in flight when it fires (one vLLM chunk at the stated rate, or one Claude call at its
  per-call timeout) plus 5 min.
- `expected_minutes` = start-up + samples x `--s-per-sample` (/ concurrency for the Claude driver), and the
  rate's source is REQUIRED (`--rate-source`: the pilot's measured run, or the words "declared ceiling").
- Generation is resumable (shards / per-call records), so the same argv continues a cut job; DONE.json
  in the set's directory is what a verification queue's `file_exists:` guard keys on (WP-X2's, not here).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
import tomllib
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

PREREG = REPO / "tests" / "fixtures" / "x094_prereg.json"
OUT_DIR = Path("/data/scmd/scratch/x094/queues")
TIMEOUT_FACTOR = 2.5
MAX_WALL_FACTOR = 2.0
#: vLLM start-up (weights from the RAID, CUDA graphs) and the driver's version probe, minutes; a declared
#: allowance, not a measurement — the pilot's log replaces it
STARTUP_MIN = {"vllm": 10.0, "claude": 1.0}
PY_T211 = "/home/maxbrain/miniconda3/envs/scmd-t211/bin/python"
PY_HF = "/home/maxbrain/miniconda3/envs/scmd-hf/bin/python"


def _refuse(msg: str) -> None:
    raise SystemExit(f"make_queues: {msg}")


def host_data_root(host: str, checkout: Path) -> Path:
    for root in (checkout, REPO):
        p = root / "config" / "hosts" / f"{host}.toml"
        if p.is_file():
            return Path(tomllib.loads(p.read_text(encoding="utf-8"))["paths"]["data_root"])
    _refuse(f"no config/hosts/{host}.toml in {checkout} or {REPO}")
    raise AssertionError


def _count_prompts(path: Path, max_prompts: int) -> int:
    ids: set[str] = set()
    with open(path, encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                ids.add(json.loads(ln)["prompt_id"])
    return min(len(ids), max_prompts) if max_prompts else len(ids)


def _q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def build(a: argparse.Namespace) -> tuple[str, str]:
    from scmd.pm.queue import TIMEOUT_FACTOR as FLOOR
    from scmd.pm.queue import parse_queue

    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    arms = {x["id"]: x for x in prereg["arms"]}
    arm = arms.get(a.arm)
    if arm is None or "model" not in arm:
        _refuse(f"{a.arm!r} is not a sampled arm of the pre-registration")
    api = bool(arm.get("api"))
    if api and a.host != "node1":
        _refuse("the Claude arms run on node1 (its two Max subscriptions; doc §5.4)")
    if not a.rate_source.strip():
        _refuse("--rate-source is required (X-043): the pilot's measured run, or 'declared ceiling'")
    if a.s_per_sample <= 0:
        _refuse("--s-per-sample must be positive")
    if not api and not a.cuda:
        _refuse("a vLLM queue names its card: --cuda (cuda_visible_devices)")
    if TIMEOUT_FACTOR < FLOOR or MAX_WALL_FACTOR >= TIMEOUT_FACTOR:
        _refuse("timeout factor below X-043's floor, or the self-bound not below the timeout")
    if not a.sets:
        _refuse("at least one --set name=prompts.jsonl")
    checkout = Path(a.checkout)
    data_root = host_data_root(a.host, checkout)
    n = int(prereg["pilot"]["n"]) if a.pilot else int(arm["n"])
    kind = "claude" if api else "vllm"
    conc = a.concurrency if api else 1

    jobs, lines = [], []
    for spec in a.sets:
        if "=" not in spec:
            _refuse(f"--set {spec!r}: name=path")
        set_name, prompts = spec.split("=", 1)
        n_prompts = _count_prompts(Path(prompts), a.max_prompts) if Path(prompts).is_file() else a.n_prompts
        if not n_prompts:
            _refuse(f"{prompts} is absent here and --n-prompts was not given")
        samples = n_prompts * n
        minutes = round(STARTUP_MIN[kind] + samples * a.s_per_sample / conc / 60.0, 1)
        # what may still be running when the self-bound fires: one vLLM chunk (at the stated rate), or one
        # Claude call (at most its per-call timeout); the timeout covers the bound plus twice that plus 5 min
        inflight_s = (a.chunk * n * a.s_per_sample) if not api else a.timeout_s_call
        max_wall_s = math.floor(MAX_WALL_FACTOR * minutes * 60)
        timeout_s = max(math.ceil(TIMEOUT_FACTOR * minutes * 60), math.ceil(max_wall_s + 2 * inflight_s + 300))
        jid = f"x094-{a.arm}-{set_name}".replace(".", "_")
        stop_file = str(data_root / "pm" / f"{jid}.STOP")
        flags = ["--pilot"] if a.pilot else []
        flags += [x for c in a.admit for x in ("--admit", c)]
        flags += ["--max-prompts", str(a.max_prompts)] if a.max_prompts else []
        if api:
            inner = ["/usr/bin/env", "PYTHONNOUSERSITE=1", a.python, "tools/x094/claude_cli.py", "run",
                     "--arm", a.arm, "--prompts", prompts, "--set-name", set_name,
                     "--out-root", str(data_root / "data" / "x094" / "gen"),
                     "--concurrency", str(conc), "--max-wall-s", str(max_wall_s), *flags]
        else:
            inner = ["/usr/bin/env", "PYTHONNOUSERSITE=1", f"CUDA_VISIBLE_DEVICES={a.cuda}", "HF_HUB_OFFLINE=1",
                     a.python_hf, "tools/x094/sample_vllm.py", "sample", "--arm", a.arm, "--prompts", prompts,
                     "--set-name", set_name, "--out-root", str(data_root / "data" / "x094" / "gen"),
                     "--hub-root", str(data_root / "data" / "x094" / "hub"), "--chunk", str(a.chunk),
                     "--max-wall-s", str(max_wall_s), *flags]
        argv = [a.python, "tools/run_until.py", "--deadline", a.until, "--stop-file", stop_file,
                "--rss-log", str(data_root / "pm" / f"{jid}.rss.json"), "--", *inner]
        src = (f"{n_prompts} prompts x n={n} = {samples:,} samples x {a.s_per_sample:g} s/sample"
               + (f" / {conc} in flight" if api else "") + f" + {STARTUP_MIN[kind]:g} min start-up; rate: "
               + a.rate_source.strip())
        title = (f"X-0{'95' if api else '94'} {a.arm} {'pilot' if a.pilot else 'main'}: {set_name}, "
                 f"{n_prompts} prompts x {n} draws ({'claude -p' if api else 'vLLM'}; resumable)")
        jobs.append({"id": jid, "title": title, "needs_gpu": not api, "timeout_s": timeout_s,
                     "expected_minutes": minutes, "expected_minutes_source": src,
                     "on_fail": "continue" if api else "stop", "cwd": str(checkout), "argv": argv})
        lines.append(f"{jid}: {samples:,} samples, expected {minutes:g} min, self-bound {max_wall_s} s, "
                     f"timeout {timeout_s} s ({timeout_s / (minutes * 60):.2f}x); output {data_root}/data/x094/gen/{a.arm}/{set_name}/ "
                     "(DONE.json when the whole set is drawn)")

    created = a.created_at or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    sets = "-".join(s.split("=", 1)[0] for s in a.sets)
    name = a.name or f"{created[:10]}-{a.host}-x094-{a.arm}-{sets}".replace(".", "_")
    note = "\n".join([
        f"X-0{'95' if api else '94'} — {a.arm} ({arm['model']}), emitted by tools/x094/make_queues.py from "
        "tests/fixtures/x094_prereg.json. One queue per (host, arm); no `after` across arms.",
        "Every job runs under tools/run_until.py and bounds itself (--max-wall-s, 2.0x expected) below its "
        "timeout_s (2.5x): the supervisor's timeout kills run_until alone, never its child's session.",
        f"STOP: touch {data_root}/pm/<job id>.STOP. A stopped job exits 75 and the same argv resumes it.",
        ("Claude arms: an account's first rate-limit signal writes "
         "/data/scmd/scratch/x094/claude-state/STOPPED.<account>.json and exits 75; a restart before the "
         "reset exits 75 at once." if api else "needs_gpu = true: the supervisor takes the card's lease; "
                                               "vLLM does not lease for itself."),
        *lines])
    if '"""' in note or "\\" in note:
        _refuse("note may not carry a backslash or triple quote")
    out = [f"schema = 2", f"name = {_q(name)}", f"created_at = {_q(created)}", f"until = {_q(a.until)}",
           f"host_id = {_q(a.host)}"]
    if not api:
        out.append(f"cuda_visible_devices = {_q(a.cuda)}")
    out += ["", f'note = """\n{note}\n"""', ""]
    for j in jobs:
        out += ["[[job]]", f"id = {_q(j['id'])}", f"title = {_q(j['title'])}",
                f"needs_gpu = {'true' if j['needs_gpu'] else 'false'}", f"timeout_s = {j['timeout_s']}",
                f"expected_minutes = {j['expected_minutes']!r}",
                f"expected_minutes_source = {_q(j['expected_minutes_source'])}",
                f"on_fail = {_q(j['on_fail'])}", f"cwd = {_q(j['cwd'])}",
                "argv = [" + ", ".join(_q(x) for x in j["argv"]) + "]", ""]
    text = "\n".join(out)
    q = parse_queue(text, source=name)
    assert all(not j.after for j in q.jobs)
    return name, text


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--checkout", required=True, help="the frozen checkout the jobs run in (cwd)")
    ap.add_argument("--set", dest="sets", action="append", default=[], help="name=prompts.jsonl (repeatable)")
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--admit", action="append", default=[])
    ap.add_argument("--max-prompts", type=int, default=0)
    ap.add_argument("--n-prompts", type=int, default=0, help="when the prompt file is not on this host")
    ap.add_argument("--s-per-sample", type=float, required=True)
    ap.add_argument("--rate-source", required=True)
    ap.add_argument("--until", required=True, help="the queue's horizon and run_until's deadline (UTC)")
    ap.add_argument("--cuda", default="", help="cuda_visible_devices for a vLLM queue")
    ap.add_argument("--chunk", type=int, default=32)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--timeout-s-call", type=float, default=900.0, help="the Claude driver's per-call timeout")
    ap.add_argument("--python", default=PY_T211)
    ap.add_argument("--python-hf", default=PY_HF)
    ap.add_argument("--name", default="")
    ap.add_argument("--created-at", default="")
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    return ap


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    out_dir = Path(a.out_dir).resolve()
    if (REPO / "plan" / "queue").resolve() in (out_dir, *out_dir.parents):
        _refuse("queues are not written into plan/queue: placement is the orchestrator's")
    name, text = build(a)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.toml"
    path.write_text(text, encoding="utf-8")
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
