"""GPU telemetry sidecar — what the card was doing, sampled beside a run rather than inside it.

    python -m tools.measure.gpu_telemetry --seconds 600 --out /tmp/t.jsonl
    python -m tools.measure.gpu_telemetry --until-idle --out /tmp/t.jsonl   # stop when the card frees
    python -m tools.measure.gpu_telemetry --summary /tmp/t.jsonl            # read one back

WHAT THIS IS, AND WHAT IT IS NOT
────────────────────────────────
`gpu_probes.py` characterises the CARD and `arch_bench.py` times SCMD's STEP; both allocate, both
need the card to themselves. This third thing allocates nothing. It shells `nvidia-smi dmon`, which
is NVML polling — no CUDA context, no VRAM, and therefore **no row in `--query-compute-apps`**. That
property is the whole reason it can run beside a live 4.5-day training run without becoming the
contamination `references/gpu/notes/sustained.md` §2 records: a sampler that appeared in the compute
app list would be exactly the concurrent consumer `foreign_compute_apps` exists to catch.

It is **NOT a gate** and cannot satisfy a `required_measurement`, for the same reason the other two
cannot — `scmd/model/cli.py throughput` remains the only pass that may. What it produces is the
context a throughput figure is read *against*: whether the card was thermally capped, whether it was
power capped, whether PCIe was saturated, and whether anybody else was on the die.

WHY `pviol`/`tviol` RATHER THAN A TEMPERATURE
─────────────────────────────────────────────
A temperature is not a throttle. `nvidia-smi -q` exposes cumulative *counters* (`SW Power Capping`,
`HW Thermal Slowdown`) which are monotonic since driver load, so a delta between two reads is the
only way to attribute one to one run — and the counter resets when the driver unloads, which on a
box with persistence mode DISABLED can happen between two runs with nothing recording that it did.
`dmon`'s `pviol` (percent of the sample interval spent power-capped) and `tviol` (thermal, boolean)
are already per-interval, so a row is attributable to the moment it was taken and no arithmetic
across a driver reload can silently produce a negative.

THE IDLE ATTESTATION IS EMITTED ALWAYS, NEVER CONDITIONALLY
───────────────────────────────────────────────────────────
`references/gpu/` makes `foreign_compute_apps` a CHECKED property — a draw with no such key is
un-attested by construction — because the failure it guards is one that reads as a real result:
power UP while throughput DOWN is contention and looks exactly like a thermal curve. The same rule
applies here with the sign reversed: this sampler is *expected* to run beside a trainer, so the
question a reader has is never "was the card idle" but "was it the EXPECTED occupant". Every record
therefore carries `foreign` — the compute apps that are neither this process nor an declared
`--expect-pid` — and an empty list is a measured fact rather than an absent one.

`compute_apps` is imported from `scmd.train.daemon` rather than reimplemented, and rather than taken
from `gpu_probes.py`, for two reasons: the daemon's copy is the shipped and tested one, and it
imports no torch. A sampler that had to pay a two-second torch import could not be started at the
moment somebody notices a run is behaving strangely, which is the only moment anybody starts one.
"""

from __future__ import annotations

import argparse
import json
import shutil
import socket
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Iterator

from scmd.train.daemon import compute_apps, foreign

#: `dmon` groups: p power/temp, u utilisation, c clocks, v violations, m memory, e ecc, t pcie.
#: All of them, because the sampler's cost is one subprocess and the column a question needs is
#: never the one that was selected.
DMON_GROUPS: str = "pucvmet"

#: `dmon` prints `-` for a field the part does not expose (`mtemp` and the ECC columns on GeForce).
#: Kept as `None` rather than 0, which would make an unsupported counter read as a clean one.
_ABSENT: str = "-"


def _smi_header() -> dict[str, str]:
    """Host, card, driver — the three fields that decide whether a reading transfers."""
    out: dict[str, str] = {"host": socket.gethostname()}
    exe = shutil.which("nvidia-smi")
    if exe is None:
        return out | {"gpu": None, "driver": None}
    try:
        res = subprocess.run(
            [exe, "--query-gpu=name,driver_version,memory.total,power.limit",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=20)
        parts = [c.strip() for c in res.stdout.strip().splitlines()[0].split(",")]
        out |= {"gpu": parts[0], "driver": parts[1],
                "vram_total_mib": float(parts[2]), "power_limit_w": float(parts[3])}
    except (OSError, subprocess.TimeoutExpired, IndexError, ValueError):
        out |= {"gpu": None, "driver": None}
    return out


def _parse_dmon(stream: Iterator[str]) -> Iterator[dict[str, Any]]:
    """Yield one dict per `dmon` sample, keyed by the header the tool itself printed.

    The column set is read from the `#` lines rather than hardcoded. `dmon`'s layout depends on the
    `-s` groups AND on what the part exposes, so a positional parser is a silent mis-labelling the
    first time it meets a card with a different column count — and mislabelled telemetry is worse
    than none, because it is quoted.
    """
    names: list[str] | None = None
    for line in stream:
        line = line.rstrip("\n")
        if not line.strip():
            continue
        if line.lstrip().startswith("#"):
            cols = line.lstrip("# ").split()
            # Two header lines: names then units. The first one wins; the second is discarded.
            if names is None:
                names = cols
            continue
        if names is None:
            continue
        parts = line.split()
        if len(parts) != len(names):
            continue                      # a torn line during a driver hiccup; skip, never guess
        rec: dict[str, Any] = {}
        for key, raw in zip(names, parts):
            if raw == _ABSENT:
                rec[key] = None
                continue
            try:
                rec[key] = float(raw) if "." in raw else int(raw)
            except ValueError:
                rec[key] = raw
        yield rec


def sample(seconds: float | None, *, interval_s: int = 1, out: Path,
           expect_pid: int | None = None, until_idle: bool = False,
           attest_every: int = 30) -> int:
    """Stream `dmon` into `out` as jsonl until `seconds` elapse or the card goes idle.

    Returns the number of sample rows written. The first line of the file is a header record
    (`kind: "meta"`); every subsequent line is `kind: "sample"`.
    """
    exe = shutil.which("nvidia-smi")
    if exe is None:
        raise RuntimeError("nvidia-smi is not callable, so there is nothing to sample")

    own = {expect_pid} if expect_pid else set()
    out.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    n = 0

    proc = subprocess.Popen(
        [exe, "dmon", "-s", DMON_GROUPS, "-d", str(int(interval_s))],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)

    def _attest() -> dict[str, Any]:
        apps = compute_apps(0)
        if apps is None:
            return {"foreign": None}      # could not ask; NOT the same as "nobody there"
        other = foreign(apps, own_pids=own | {proc.pid})
        return {"foreign": [{"pid": a.pid, "name": a.name, "vram_mb": a.vram_mb} for a in other],
                "n_compute_apps": len(apps)}

    try:
        with out.open("w") as fh:
            meta = {"kind": "meta", "started_at": started, "interval_s": interval_s,
                    "expect_pid": expect_pid, "dmon_groups": DMON_GROUPS}
            meta |= _smi_header()
            meta |= _attest()
            fh.write(json.dumps(meta, sort_keys=True) + "\n")
            fh.flush()

            assert proc.stdout is not None
            for rec in _parse_dmon(proc.stdout):
                now = time.time()
                rec = {"kind": "sample", "ts": now, "elapsed_s": round(now - started, 3)} | rec
                if n % attest_every == 0:
                    rec |= _attest()
                fh.write(json.dumps(rec, sort_keys=True) + "\n")
                fh.flush()
                n += 1
                if seconds is not None and now - started >= seconds:
                    break
                if until_idle and n > 1:
                    apps = compute_apps(0)
                    if apps is not None and not foreign(apps, own_pids=own | {proc.pid}):
                        break
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:      # pragma: no cover - a wedged nvidia-smi
            proc.kill()
    return n


def summarise(path: Path) -> dict[str, Any]:
    """Read a telemetry file back into the handful of numbers a run report would quote."""
    meta: dict[str, Any] = {}
    rows: list[dict[str, Any]] = []
    seen_foreign: dict[int, dict[str, Any]] = {}
    with path.open() as fh:
        for line in fh:
            rec = json.loads(line)
            if rec.get("kind") == "meta":
                meta = rec
            elif rec.get("kind") == "sample":
                rows.append(rec)
            for f in (rec.get("foreign") or []):
                seen_foreign[f["pid"]] = f

    def col(key: str) -> list[float]:
        return [r[key] for r in rows if isinstance(r.get(key), (int, float))]

    out: dict[str, Any] = {
        "file": str(path), "n_samples": len(rows),
        "host": meta.get("host"), "gpu": meta.get("gpu"), "driver": meta.get("driver"),
        "power_limit_w": meta.get("power_limit_w"),
        "span_s": round(rows[-1]["elapsed_s"] - rows[0]["elapsed_s"], 1) if len(rows) > 1 else 0.0,
        # Emitted ALWAYS. An empty dict is "nobody else was there and this run looked";
        # its absence would be "nobody looked", and the two must not read alike.
        "foreign_compute_apps": list(seen_foreign.values()),
    }
    for key in ("sm", "mem", "pwr", "gtemp", "pclk", "mclk", "rxpci", "txpci", "fb"):
        vals = col(key)
        if not vals:
            continue
        out[key] = {"mean": round(statistics.mean(vals), 2), "min": min(vals), "max": max(vals),
                    "p50": round(statistics.median(vals), 2)}
    pviol = col("pviol")
    tviol = col("tviol")
    if pviol:
        out["pviol_pct_mean"] = round(statistics.mean(pviol), 3)
        out["pviol_samples_nonzero"] = sum(1 for v in pviol if v > 0)
    if tviol:
        out["tviol_samples_nonzero"] = sum(1 for v in tviol if v > 0)
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, help="jsonl to write")
    p.add_argument("--seconds", type=float, default=None, help="stop after this long")
    p.add_argument("--interval", type=int, default=1, help="dmon sample interval, seconds")
    p.add_argument("--expect-pid", type=int, default=None,
                   help="a pid whose presence on the card is EXPECTED and not reported as foreign")
    p.add_argument("--until-idle", action="store_true",
                   help="stop once no foreign compute app holds the card")
    p.add_argument("--summary", type=Path, help="read a telemetry file back and print its summary")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.summary:
        print(json.dumps(summarise(args.summary), indent=2, sort_keys=True))
        return 0
    if not args.out:
        build_parser().error("--out is required unless --summary is given")
    if args.seconds is None and not args.until_idle:
        build_parser().error("give --seconds or --until-idle, or this never returns")
    n = sample(args.seconds, interval_s=args.interval, out=args.out,
               expect_pid=args.expect_pid, until_idle=args.until_idle)
    print(json.dumps({"written": n, "out": str(args.out)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
