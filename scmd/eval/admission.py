"""The admission gate for a RENTED draw card (role `rented-gpu`): idle, and a 15-s bf16 GEMM at speed.

The maintainer, 2026-11-01 ("Go"): gen-1 draws may run on rented RTX 4090s that pass this gate — an
idle card and a 15-s bf16 8192^3 GEMM at >= 120 TFLOPS (a Vast 4090 measured 154.3, node1 161). A
rented container's hostname is a random id, so `draw_hosts` cannot list it; the stanza names the
ROLE instead (`"role:rented-gpu"`), and this record is what v5e-draw requires before it touches CUDA
there (`v5e_cli._device`) and what the draw's manifest carries (`v5e_draw.device_identity`).

The record is bound to the BOOT it was measured on (`/proc/sys/kernel/random/boot_id`) and to the card
name, so a record copied from another rental, or left from before a reboot, is refused rather than
trusted. It decides where a draw may RUN; it is never a throughput figure ([m] stays node1's).

    SCMD_HOST=vast-4090 python -m scmd.eval.admission [--min-tflops 120] [--device-index 0]

writes `<data_root>/pm/admission.json` and exits 0 iff the card passes (3 otherwise). It also creates
the host's empty metric store when there is none: `scmd.pm.supervisor` refuses to run a queue without
one, and a fresh rental has none (2026-11-01: every job of the first rented queues ended at once on it).
"""
from __future__ import annotations

import argparse
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Mapping

FORMAT = "admission/1"
#: The maintainer's bar, 2026-11-01. The draw reads the stanza's `draw_admission_tflops_min`; this is
#: only the CLI's default, so a record written here is checked against the pre-registered value.
MIN_TFLOPS_RULING = 120.0
N = 8192
SECONDS = 15.0


def record_path(data_root: str | Path) -> Path:
    return Path(data_root) / "pm" / "admission.json"


def boot_id() -> str:
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        return ""


def compute_apps(index: int) -> list[str]:
    """The card's running compute processes, from the driver (one line each); [] when idle."""
    out = subprocess.run(["nvidia-smi", "-i", str(index), "--query-compute-apps=pid,process_name,used_memory",
                          "--format=csv,noheader"], capture_output=True, text=True, timeout=60, check=True)
    return [ln.strip() for ln in out.stdout.splitlines() if ln.strip()]


def measure(index: int = 0, *, seconds: float = SECONDS, n: int = N) -> dict[str, Any]:
    """Idle check, then the GEMM. The idle reading is taken BEFORE this process holds the card."""
    apps = compute_apps(index)
    import torch

    dev = torch.device(f"cuda:{index}")
    a = torch.randn(n, n, device=dev, dtype=torch.bfloat16)
    b = torch.randn_like(a)
    for _ in range(5):
        a @ b
    torch.cuda.synchronize(dev)
    t0, k = time.time(), 0
    while time.time() - t0 < seconds:
        for _ in range(10):
            a @ b
        k += 10
    torch.cuda.synchronize(dev)
    dt = time.time() - t0
    return {"format": FORMAT, "host": socket.gethostname(), "boot_id": boot_id(),
            "card": torch.cuda.get_device_name(dev), "card_index": index, "torch": torch.__version__,
            "cuda": torch.version.cuda, "idle": not apps, "compute_apps_before": apps,
            "gemm": {"n": n, "dtype": "bf16", "seconds": round(dt, 3), "iters": k},
            "gemm_tflops": round(2 * n ** 3 * k / dt / 1e12, 2),
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def load(data_root: str | Path) -> dict[str, Any] | None:
    p = record_path(data_root)
    if not p.is_file():
        return None
    return json.loads(p.read_text("utf-8"))


def check(rec: Mapping[str, Any] | None, *, min_tflops: float, card: str | None = None,
          boot: str | None = None, host: str | None = None) -> list[str]:
    """Why `rec` does not admit this card now ([] = admitted). `card`/`boot` default to nothing
    checked only in tests; v5e-draw passes the live card name and boot id."""
    if rec is None:
        return ["no admission record (python -m scmd.eval.admission was not run on this boot)"]
    out = []
    if rec.get("format") != FORMAT:
        out.append(f"admission record format {rec.get('format')!r}, not {FORMAT!r}")
    if not rec.get("idle"):
        out.append(f"the card was not idle when admitted: {rec.get('compute_apps_before')}")
    tf = float(rec.get("gemm_tflops") or 0.0)
    if tf < float(min_tflops):
        out.append(f"bf16 GEMM {tf} TFLOPS < the stanza's {float(min_tflops)}")
    if boot is not None and rec.get("boot_id") != boot:
        out.append(f"admitted on boot {str(rec.get('boot_id'))[:8]}, this is boot {boot[:8]}: re-run the gate")
    if card is not None and rec.get("card") != card:
        out.append(f"admitted card {rec.get('card')!r}, this card is {card!r}")
    if host is not None and rec.get("host") != host:
        out.append(f"admitted on host {rec.get('host')!r}, the draw ran on {host!r}")
    return out


def ensure_store(cfg: Any) -> bool:
    """Create `cfg.metrics_db` (empty) when absent; True iff it was created. The supervisor only ever
    opens it read-only and refuses when it is missing; the store makes its own schema."""
    if Path(cfg.metrics_db).exists():
        return False
    from scmd.train.metrics import MetricStore

    Path(cfg.metrics_db).parent.mkdir(parents=True, exist_ok=True)
    MetricStore(cfg.metrics_db, runs_root=cfg.runs_root).close()
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min-tflops", type=float, default=MIN_TFLOPS_RULING)
    ap.add_argument("--device-index", type=int, default=0)
    ap.add_argument("--seconds", type=float, default=SECONDS)
    a = ap.parse_args(argv)
    from scmd.common.paths import load_host_config

    cfg = load_host_config()
    rec = measure(a.device_index, seconds=a.seconds)
    problems = check(rec, min_tflops=a.min_tflops)
    rec["passed_min_tflops"] = a.min_tflops if not problems else None
    p = record_path(cfg.data_root)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(p)
    created = ensure_store(cfg)
    print(json.dumps({"admission": str(p), "gemm_tflops": rec["gemm_tflops"], "idle": rec["idle"],
                      "card": rec["card"], "problems": problems, "metric_store_created": created}))
    return 0 if not problems else 3


if __name__ == "__main__":
    sys.exit(main())
