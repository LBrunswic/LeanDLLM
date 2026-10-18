#!/usr/bin/env python3
"""The orchestrator's mechanical half: who holds the role, and what every card is doing.

WHY THIS IS A SCRIPT AND NOT PROSE IN THE SKILL. Two sessions both believing they are the
orchestrator is the failure this file exists to prevent, and a rule written in a document cannot
refuse. `register` refuses. The fleet scan is here for the same reason `scmd/pm/jobs.py` exists
rather than a paragraph telling you to read the store: a survey re-typed by hand each time drifts,
and the thing it drifts about is which card is idle.

NOT A GATE. Nothing here reads or writes `config/gates.toml`, `reports/`, or any `[m]` figure, and
no output can satisfy a `required_measurement`. It is operations state, so it lives under
`$data_root/pm/` — outside the repo tree, like every other thing `scmd/pm/` writes.

    python fleet.py register [--force]   # claim the role, refusing a live holder
    python fleet.py whoami               # who holds it, and how stale
    python fleet.py scan [--json]        # every card, what is on it, and for how long
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

#: Where the role is recorded. Under `$data_root/pm/` because it is operations state and a path
#: that cannot be committed, which is exactly right for something that names a live process.
PM_DIR = Path(os.environ.get("SCMD_DATA_ROOT", "/data/scmd")) / "pm"
REGISTRY = PM_DIR / "ORCHESTRATOR.json"
HANDOVER_LOG = PM_DIR / "ORCHESTRATOR.log"

#: How long a registration stays authoritative without a heartbeat. Six hours: longer than any
#: single `update` pass, short enough that a session killed overnight does not block the morning.
#: A `--force` claim is always available and is always logged, so the cost of getting this wrong is
#: a line in the log rather than a standoff.
STALE_AFTER_S = 6 * 3600

#: The fleet, and the launch facts that differ per host. EVERY ONE OF THESE WAS LEARNED BY A
#: REFUSAL OR A FAILURE, not read off a config: the interpreter paths differ by host and by user,
#: `ws-rtx4090`'s hostname is not its ssh alias, and the two RTX 5080 boxes address GPU 1 through a
#: `host_id` that is not the machine name.
HOSTS: dict[str, dict[str, object]] = {
    "node1": {
        "ssh": None,                      # this is where the orchestrator runs
        "hostname": "node1",
        "python": "/home/maxbrain/miniconda3/envs/scmd/bin/python",
        "repo": "/home/maxbrain/LeanDLLM",
        "data_root": "/data/scmd",
        "gpus": {0: {"scmd_host": "node1"}},
        "note": "the reference card. The ONLY host that may carry a throughput/MFU/peak-VRAM claim.",
    },
    "ws-rtx4090": {
        "ssh": "ws-rtx4090",
        "hostname": "jiaming-US-Desktop-Infinite-RS",
        "python": "/home/jiaming/anaconda3/envs/scmd/bin/python",
        "repo": "/home/jiaming/LeanDLLM",
        "data_root": "/home/jiaming/scmd",
        "gpus": {0: {"scmd_host": "jiaming-US-Desktop-Infinite-RS"}},
        "note": "fastest card measured: 284.6 ms/step pilot-40M. anaconda3, NOT miniconda3.",
    },
    "ws-rtx5080-top": {
        "ssh": "ws-rtx5080-top",
        "hostname": "ws-rtx5080-top",
        "python": "/home/ladmin/miniconda3/envs/scmd/bin/python",
        "repo": "/home/ladmin/LeanDLLM",
        "data_root": "/home/ladmin/scmd",
        "gpus": {0: {"scmd_host": "ws-rtx5080-top"},
                 1: {"scmd_host": "ws-rtx5080-top-gpu1"}},
        "note": "two cards, 16 GB each. user is `ladmin`, not `jiaming`.",
    },
    # `ws-rtx5080-bottom` is RETIRED (maintainer, 2026-09-21: "Bottom should not be used anymore,
    # jiaming takes over on it") after seven reboots that day and two foreign GPU tenants — X-042.
    # It is deliberately ABSENT from this table: a scan that listed it would report two idle cards
    # the orchestrator must never fill. `config/fleet.toml` keeps it at `provisioned = false`.
    "ws-rtx5080-third": {
        "ssh": "ws-rtx5080-third",
        "hostname": "ladmin-System-Product-Name",
        "python": "/home/jiaming/miniconda3/envs/scmd/bin/python",
        "repo": "/home/jiaming/LeanDLLM",
        "data_root": "/home/jiaming/scmd",
        "gpus": {0: {"scmd_host": "ws-rtx5080-third"},
                 1: {"scmd_host": "ws-rtx5080-third-gpu1"}},
        "note": "bottom's replacement, 2026-09-21. Hostname is a vendor default naming neither box "
                "nor card — ALWAYS set SCMD_HOST. Provisioned by tools/stage_ws5080_third.sh (node1) "
                "then tools/setup_ws5080_third.sh (on the box); until that runs clean there is no "
                "python at the path above, and the scan says so.",
    },
    "hyperlolipop": {
        "ssh": "hyperlolipop",
        "hostname": "hyperlolipop",
        "python": "/home/maxbrain/miniconda3/bin/python",   # base env, there is no `scmd` env here
        "repo": "/home/maxbrain/LeanDLLM",
        "data_root": "/media/maxbrain/DATA/scmd",
        "gpus": {0: {"scmd_host": "hyperlolipop"}},
        "note": "RTX 4090 LAPTOP, 16 GB — a different part. pilot-40M does NOT fit at "
                "micro-batch 32 (20.3 GB); micro-16 fits at 10.5 GB but micro_batch is IN the "
                "held-out design_sha, so a micro-16 pass is NOT joinable. Thermal reboots under "
                "sustained load have lost runs here: prefer work that is resumable per unit.",
    },
}

#: Process patterns that mean a card is ours and busy. `heldout_loss.py` is here even though it
#: takes NO `GpuLease` (X-041) — it is invisible to `scmd.pm.supervisor`, so a scan that only read
#: leases would call a working card idle and queue on top of it.
JOB_PATTERNS = ("scmd.train.run", "heldout_loss.py", "sampler_screen.py",
                "verify_pool.py", "scmd.pm.supervisor", "negation_probe.py", "negate_ckpt.py")


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _run(host: str | None, cmd: str, timeout: int = 30) -> str:
    """Run `cmd` locally or over ssh. Returns stderr-merged output, '' on failure."""
    argv = ["bash", "-lc", cmd] if host is None else [
        "ssh", "-o", "ConnectTimeout=8", "-o", "BatchMode=yes", host, cmd]
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
        return (p.stdout or "") + (p.stderr or "")
    except (subprocess.TimeoutExpired, OSError):
        return ""


# ══ the role ═════════════════════════════════════════════════════════════════════════════════

def _session_id() -> str:
    """This session's id. `CLAUDE_CODE_SESSION_ID` is set by the harness; the worktree basename is
    the fallback because it is stable and human-recognisable in a handover log."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()
    if sid:
        return sid
    top = _run(None, "git rev-parse --show-toplevel").strip()
    return f"worktree:{Path(top).name}" if top else f"pid:{os.getpid()}@{socket.gethostname()}"


def _read_registry() -> dict | None:
    if not REGISTRY.is_file():
        return None
    try:
        return json.loads(REGISTRY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _age_s(rec: dict) -> float:
    stamp = rec.get("heartbeat_at") or rec.get("registered_at") or ""
    try:
        return (datetime.now(UTC) - datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
                .replace(tzinfo=UTC)).total_seconds()
    except ValueError:
        return float("inf")


def _append_log(line: str) -> None:
    PM_DIR.mkdir(parents=True, exist_ok=True)
    with HANDOVER_LOG.open("a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {line}\n")


def cmd_register(args: argparse.Namespace) -> int:
    me = _session_id()
    prev = _read_registry()
    if prev and prev.get("session_id") != me:
        age = _age_s(prev)
        if age < STALE_AFTER_S and not args.force:
            print(f"REFUSING: {prev.get('session_id')} holds the role, last heartbeat "
                  f"{age / 60:.0f} min ago on {prev.get('host')} (stale after "
                  f"{STALE_AFTER_S / 3600:.0f} h).\n"
                  f"Two orchestrators double-queue idle cards. Either wait, or take it "
                  f"deliberately with --force, which is logged.", file=sys.stderr)
            return 1
        _append_log(f"CLAIM  {me} took the role from {prev.get('session_id')} "
                    f"(age {age / 60:.0f} min, force={bool(args.force)})")
    elif not prev:
        _append_log(f"CLAIM  {me} registered (no previous holder)")

    rec = {
        "session_id": me,
        "host": socket.gethostname(),
        "worktree": _run(None, "git rev-parse --show-toplevel").strip(),
        "git_sha": _run(None, "git rev-parse --short HEAD").strip(),
        "pid": os.getpid(),
        "registered_at": (prev or {}).get("registered_at")
        if prev and prev.get("session_id") == me else _now(),
        "heartbeat_at": _now(),
        "last_update_at": (prev or {}).get("last_update_at") if prev else None,
        "deck": (prev or {}).get("deck") if prev else None,
    }
    rec["registered_at"] = rec["registered_at"] or _now()
    PM_DIR.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(f"registered {me}\n  host      {rec['host']}\n  worktree  {rec['worktree']} "
          f"@ {rec['git_sha']}\n  registry  {REGISTRY}")
    return 0


def cmd_whoami(_args: argparse.Namespace) -> int:
    rec = _read_registry()
    if not rec:
        print(f"no orchestrator registered ({REGISTRY} absent)")
        return 0
    age = _age_s(rec)
    state = "LIVE" if age < STALE_AFTER_S else "STALE"
    mine = " (this session)" if rec.get("session_id") == _session_id() else ""
    print(f"{state}{mine}  {rec.get('session_id')}\n"
          f"  host         {rec.get('host')}\n"
          f"  heartbeat    {rec.get('heartbeat_at')}  ({age / 60:.0f} min ago)\n"
          f"  last update  {rec.get('last_update_at') or '(never)'}\n"
          f"  deck         {rec.get('deck') or '(none yet)'}")
    return 0


def cmd_touch(_args: argparse.Namespace) -> int:
    """Record that an `update` pass completed. Separate from `register` so the log distinguishes
    'a session is alive' from 'the schedule was actually reconciled'."""
    rec = _read_registry() or {}
    rec["heartbeat_at"] = rec["last_update_at"] = _now()
    rec.setdefault("session_id", _session_id())
    PM_DIR.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    _append_log(f"UPDATE {rec.get('session_id')} completed an update pass")
    print(f"update recorded at {rec['last_update_at']}")
    return 0


# ══ the fleet ════════════════════════════════════════════════════════════════════════════════

def _scan_host(name: str, spec: dict) -> dict:
    ssh = spec["ssh"]
    gpu_raw = _run(ssh, "nvidia-smi --query-gpu=index,memory.used,memory.total,"
                        "utilization.gpu,power.draw --format=csv,noheader,nounits")
    pat = "|".join(p.replace(".", r"\.") for p in JOB_PATTERNS)
    proc_raw = _run(ssh, f"ps -eo etimes,pid,args | grep -E '{pat}' | grep -v grep | "
                         f"grep -v 'bash -lc' || true")
    # An ssh failure prints its own error where nvidia-smi's rows would be; that is an unreachable host,
    # not a driver fault (the DRIVER row below misread a suspended laptop that way on 2026-10-18).
    if not gpu_raw.strip() or gpu_raw.lstrip().startswith(("ssh:", "kex_exchange", "Connection")):
        return {"host": name, "reachable": False, "gpus": [], "jobs": [], "note": spec["note"]}

    # WHICH CARD A JOB IS ON IS ANSWERED BY THE DRIVER, NOT BY THE COMMAND LINE. The first draft
    # printed one `ps` list against every GPU of a host, so ws-rtx5080-top's two cards both claimed
    # all three jobs and a reader could not tell which was which. `--query-compute-apps` maps pid ->
    # card authoritatively, and `CUDA_VISIBLE_DEVICES` in the argv would not: it is the MASK, so a
    # job launched with `CUDA_VISIBLE_DEVICES=1` reports device 0 to torch.
    apps_raw = _run(ssh, "nvidia-smi --query-compute-apps=pid,used_memory "
                         "--format=csv,noheader,nounits")
    pid2mem = {}
    for line in apps_raw.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 2 and parts[0].isdigit():
            pid2mem[parts[0]] = int(float(parts[1]))
    # nvidia-smi does not report the index in this query on every driver, so resolve pid -> index
    # through the per-GPU app listing, which does.
    pid2gpu = {}
    for idx in spec["gpus"]:
        out = _run(ssh, f"nvidia-smi -i {idx} --query-compute-apps=pid "
                        f"--format=csv,noheader,nounits")
        for line in out.strip().splitlines():
            if line.strip().isdigit():
                pid2gpu[line.strip()] = idx

    jobs = []
    for line in proc_raw.splitlines():
        line = line.strip()
        if not line:
            continue
        secs, _, rest = line.partition(" ")
        pid, _, args = rest.strip().partition(" ")
        try:
            age = int(secs)
        except ValueError:
            continue
        tool = next((p for p in JOB_PATTERNS if p in args), "?")
        run_id = ""
        for tok in ("--run ", "--run-id ", "--config "):
            if tok in args:
                run_id = args.split(tok, 1)[1].split()[0]
                break
        jobs.append({"tool": tool, "run": run_id, "age_h": round(age / 3600, 2),
                     "pid": pid, "gpu": pid2gpu.get(pid), "mem_mib": pid2mem.get(pid)})

    gpus = []
    for line in gpu_raw.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            continue
        idx, used, total, util, watt = parts[:5]
        try:
            used_i, util_i = int(float(used)), int(float(util))
        except ValueError:
            continue
        # FOREIGN-PROCESS RULE: memory held at 0% utilisation is somebody else's resident service,
        # not our stalled job. ws-rtx5080-bottom GPU 0 is the standing example.
        busy = util_i >= 10
        gpus.append({"index": int(idx), "mem_used_mib": used_i, "mem_total_mib": int(float(total)),
                     "util_pct": util_i, "watts": float(watt), "busy": busy,
                     "scmd_host": spec["gpus"].get(int(idx), {}).get("scmd_host", "?")})
    # A REACHABLE HOST WHOSE DRIVER ANSWERS WITH AN ERROR IS NOT AN EMPTY HOST. On 2026-10-17 an
    # unattended-upgrade put driver 615 userspace over node1's loaded 610 module; nvidia-smi printed
    # "Failed to initialize NVML: Driver/library version mismatch", no line parsed as a GPU, and the
    # scan silently dropped node1 from the table while its card sat idle. Say so instead.
    driver_error = None if gpus else (gpu_raw.strip().splitlines() or ["no GPU rows"])[0][:90]
    return {"host": name, "reachable": True, "gpus": gpus, "jobs": jobs, "note": spec["note"],
            "driver_error": driver_error,
            "python": spec["python"], "repo": spec["repo"], "data_root": spec["data_root"]}


def cmd_scan(args: argparse.Namespace) -> int:
    report = {"at": _now(), "hosts": [_scan_host(n, s) for n, s in HOSTS.items()]}
    if args.json:
        print(json.dumps(report, indent=1))
        return 0

    idle: list[str] = []
    print(f"FLEET {report['at']}\n")
    print(f"{'host':<20} {'gpu':>3}  {'state':<6} {'vram':>13} {'util':>5}  jobs")
    print("─" * 96)
    for h in report["hosts"]:
        if not h["reachable"]:
            print(f"{h['host']:<20} {'—':>3}  {'UNREACH':<6}")
            continue
        if h.get("driver_error"):
            print(f"{h['host']:<20} {'—':>3}  {'DRIVER':<6} {h['driver_error']}")
            idle.extend(f"{h['host']}:{i}(driver)" for i in HOSTS[h['host']]["gpus"])
            continue
        for g in h["gpus"]:
            state = "BUSY" if g["busy"] else "IDLE"
            vram = f"{g['mem_used_mib']}/{g['mem_total_mib']}"
            mine = [j for j in h["jobs"] if j.get("gpu") == g["index"]]
            js = ", ".join(f"{j['tool'].split('.')[-1].replace('.py', '')}:{j['run'] or '?'}"
                           f"({j['age_h']}h)" for j in mine) or "—"
            print(f"{h['host']:<20} {g['index']:>3}  {state:<6} {vram:>13} "
                  f"{g['util_pct']:>4}%  {js}")
            if not g["busy"]:
                idle.append(f"{h['host']}:{g['index']}")
    print()
    if idle:
        print(f"IDLE ({len(idle)}): {', '.join(idle)}")
        print("Each idle card is the orchestrator's problem. Fill it from plan/EXPERIMENTS.md or "
              "say in the deck why it is deliberately dark.")
    else:
        print("IDLE (0): every card is working.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("register", help="claim the orchestrator role")
    r.add_argument("--force", action="store_true", help="take it from a LIVE holder; always logged")
    r.set_defaults(fn=cmd_register)
    sub.add_parser("whoami", help="who holds the role").set_defaults(fn=cmd_whoami)
    sub.add_parser("touch", help="record that an update pass completed").set_defaults(fn=cmd_touch)
    s = sub.add_parser("scan", help="every card, what is on it, what is idle")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_scan)
    args = ap.parse_args()
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
