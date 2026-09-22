"""The gcloud seam. Every `gcloud` invocation in this project goes through `run_gcloud`.

WHY A SEAM RATHER THAN CALLING gcloud INLINE
────────────────────────────────────────────
Three reasons, in ascending order of how much they cost when absent.

1. `gcloud` is not on node1's PATH. It is an unpacked tarball in $HOME, and a session that assumes
   `gcloud` resolves gets "command not found" from inside a helper three layers down. `sdk_bin()`
   finds it once and says where it looked when it cannot.

2. Every create must be PRE-FLIGHTED against a shared, fixed credit. The checks that matter
   (`max_live_instances`, `CPUS_ALL_REGIONS`, remaining balance) are properties of the account, not
   of the caller, so they belong on the one path everyone takes rather than in each caller's good
   intentions.

3. The account is shared by concurrent sessions that cannot see each other. `live_instances()`
   reading the real API is the only way a session learns that another one already created something
   — there is no local state file that could be trusted here, and a stale one would be worse than
   none.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Sequence

from scmd.common.paths import repo_root

#: Where the CLI looks for the SDK when it is not on PATH, in order. An unpacked tarball in $HOME is
#: how it is installed on node1 (there is no apt package pinned by this project).
SDK_CANDIDATES: Final[tuple[str, ...]] = (
    "~/google-cloud-sdk/bin/gcloud",
    "/usr/lib/google-cloud-sdk/bin/gcloud",
    "/snap/bin/gcloud",
    "/opt/google-cloud-sdk/bin/gcloud",
)

#: Instance label carrying the wall-clock hour the VM shuts itself down. Read by `cli ls` so an
#: expired-but-alive instance is visible without ssh-ing into it.
LABEL_TTL: Final[str] = "scmd-ttl-h"
LABEL_PROFILE: Final[str] = "scmd-profile"
LABEL_OWNER: Final[str] = "scmd-owner"


class CloudError(RuntimeError):
    """A cloud precondition failed. Always carries what to do about it."""


# ── config ───────────────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Profile:
    """One committed machine shape. Nothing may be created that is not one of these."""

    name: str
    machine_type: str
    vcpu: int
    ram_gb: float
    disk_gb: int
    disk_type: str
    image_family: str
    image_project: str
    accelerator: str
    host_config: str
    needs_lean: bool
    needs_torch: bool
    usable_now: bool


@dataclass(frozen=True)
class CloudConfig:
    source: Path
    project: str
    project_number: str
    billing_account: str
    billing_currency: str
    budget_id: str
    budget_amount: float
    region: str
    zone: str
    bucket: str
    vm_service_account: str
    max_live_instances: int
    default_ttl_hours: int
    max_ttl_hours: int
    min_balance_to_launch: float
    profiles: dict[str, Profile]
    on_demand: dict[str, float]
    spot: dict[str, float]
    storage: dict[str, float]
    priced_on: str

    def profile(self, name: str) -> Profile:
        try:
            return self.profiles[name]
        except KeyError:
            raise CloudError(
                f"unknown profile {name!r}. Committed profiles: "
                f"{', '.join(sorted(self.profiles))}. Add a shape to {self.source} rather than "
                "passing a machine type on the command line — see that file's header for why."
            ) from None


def config_path() -> Path:
    """`$SCMD_CONFIG_DIR/cloud/gcp.toml` if set, else the repo's. Mirrors `scmd.common.paths`."""
    if override := os.environ.get("SCMD_CONFIG_DIR"):
        cand = Path(override) / "cloud" / "gcp.toml"
        if cand.exists():
            return cand
    return repo_root() / "config" / "cloud" / "gcp.toml"


def load_cloud_config() -> CloudConfig:
    path = config_path()
    if not path.exists():
        raise CloudError(f"no cloud config at {path}")
    raw = tomllib.loads(path.read_text())
    acct, lim, pr = raw["account"], raw["limits"], raw["prices"]
    profiles = {
        name: Profile(
            name=name,
            machine_type=p["machine_type"],
            vcpu=int(p["vcpu"]),
            ram_gb=float(p["ram_gb"]),
            disk_gb=int(p["disk_gb"]),
            disk_type=p["disk_type"],
            image_family=p["image_family"],
            image_project=p["image_project"],
            accelerator=p.get("accelerator", ""),
            host_config=p["host_config"],
            needs_lean=bool(p.get("needs_lean", False)),
            needs_torch=bool(p.get("needs_torch", False)),
            usable_now=bool(p.get("usable_now", False)),
        )
        for name, p in raw["profiles"].items()
    }
    return CloudConfig(
        source=path,
        project=acct["project"],
        project_number=str(acct["project_number"]),
        billing_account=acct["billing_account"],
        billing_currency=acct["billing_currency"],
        budget_id=acct["budget_id"],
        budget_amount=float(acct["budget_amount"]),
        region=acct["region"],
        zone=acct["zone"],
        bucket=acct["bucket"],
        vm_service_account=acct["vm_service_account"],
        max_live_instances=int(lim["max_live_instances"]),
        default_ttl_hours=int(lim["default_ttl_hours"]),
        max_ttl_hours=int(lim["max_ttl_hours"]),
        min_balance_to_launch=float(lim["min_balance_to_launch"]),
        profiles=profiles,
        on_demand=dict(pr["on_demand_usd_hr"]),
        spot=dict(pr["spot_usd_hr"]),
        storage=dict(pr["storage_usd_gb_month"]),
        priced_on=str(pr["priced_on"]),
    )


# ── the gcloud seam ──────────────────────────────────────────────────────────────────────────────


def sdk_bin() -> str:
    """Absolute path to `gcloud`, or a CloudError naming every place that was tried."""
    if found := shutil.which("gcloud"):
        return found
    for cand in SDK_CANDIDATES:
        p = Path(cand).expanduser()
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    raise CloudError(
        "gcloud not found on PATH nor at any of: "
        + ", ".join(SDK_CANDIDATES)
        + ". Install with: curl -sSL https://sdk.cloud.google.com | bash"
    )


def run_gcloud(
    args: Sequence[str], *, cfg: CloudConfig | None = None, json_out: bool = False,
    check: bool = True, timeout: float = 300.0, capture: bool = True,
) -> Any:
    """Run one gcloud command. `--project` is injected so no caller can target the wrong project."""
    cmd = [sdk_bin(), *args]
    if cfg is not None and not any(a.startswith("--project") for a in args):
        cmd.append(f"--project={cfg.project}")
    if json_out:
        cmd.append("--format=json")
    proc = subprocess.run(
        cmd, capture_output=capture, text=True, timeout=timeout,
        env={**os.environ, "CLOUDSDK_CORE_DISABLE_PROMPTS": "1"},
    )
    if check and proc.returncode != 0:
        raise CloudError(
            f"gcloud failed ({proc.returncode}): {' '.join(args)}\n"
            f"{(proc.stderr or '').strip()[:2000]}"
        )
    if not capture:
        return proc.returncode
    if json_out:
        out = (proc.stdout or "").strip()
        return json.loads(out) if out else []
    return (proc.stdout or "").strip()


def active_account(cfg: CloudConfig | None = None) -> str:
    out = run_gcloud(["auth", "list", "--filter=status:ACTIVE", "--format=value(account)"])
    return out.strip()


# ── account state ────────────────────────────────────────────────────────────────────────────────


def live_instances(cfg: CloudConfig) -> list[dict[str, Any]]:
    """Every instance in the project, from the API. There is no local cache on purpose."""
    return run_gcloud(["compute", "instances", "list"], cfg=cfg, json_out=True) or []


def quota_snapshot(cfg: CloudConfig) -> dict[str, float]:
    """The four limits that decide what can be created. LIVE — the TOML's copy is provenance only."""
    out: dict[str, float] = {}
    proj = run_gcloud(["compute", "project-info", "describe"], cfg=cfg, json_out=True)
    for q in (proj or {}).get("quotas", []):
        if q["metric"] in ("CPUS_ALL_REGIONS", "GPUS_ALL_REGIONS"):
            out[q["metric"]] = float(q["limit"])
            out[q["metric"] + "_USED"] = float(q["usage"])
    reg = run_gcloud(["compute", "regions", "describe", cfg.region], cfg=cfg, json_out=True)
    for q in (reg or {}).get("quotas", []):
        if q["metric"] in ("PREEMPTIBLE_CPUS", "NVIDIA_L4_GPUS", "CPUS"):
            out[q["metric"]] = float(q["limit"])
            out[q["metric"] + "_USED"] = float(q["usage"])
    return out


def hourly_usd(cfg: CloudConfig, prof: Profile, *, spot: bool) -> float:
    """Compute + disk, per hour. Returns 0.0 for an unpriced shape rather than guessing."""
    table = cfg.spot if spot else cfg.on_demand
    compute = float(table.get(prof.machine_type, 0.0))
    disk_month = prof.disk_gb * float(cfg.storage.get(prof.disk_type, 0.0))
    return compute + disk_month / 730.0


def preflight(cfg: CloudConfig, prof: Profile, *, spot: bool) -> list[str]:
    """Every reason this creation must not happen, collected. Empty list means go.

    Reports ALL failures at once, for the reason `scmd.common.paths.validate` does: being told one
    blocker per attempt is how a first-run setup burns an afternoon.
    """
    problems: list[str] = []
    if not prof.usable_now:
        problems.append(
            f"profile {prof.name!r} is marked usable_now = false in {cfg.source.name} — it is "
            "waiting on a quota that has not been granted. Run `doctor` for the live values."
        )
    live = live_instances(cfg)
    if len(live) >= cfg.max_live_instances:
        names = ", ".join(i["name"] for i in live) or "(none listed)"
        problems.append(
            f"{len(live)} instance(s) already live ({names}) and max_live_instances is "
            f"{cfg.max_live_instances}. Another session may own these — check before deleting."
        )
    q = quota_snapshot(cfg)
    cpus_free = q.get("CPUS_ALL_REGIONS", 0.0) - q.get("CPUS_ALL_REGIONS_USED", 0.0)
    if prof.vcpu > cpus_free:
        problems.append(
            f"profile needs {prof.vcpu} vCPU, CPUS_ALL_REGIONS leaves {cpus_free:.0f}."
        )
    if prof.accelerator and q.get("GPUS_ALL_REGIONS", 0.0) < 1:
        problems.append(
            "GPUS_ALL_REGIONS is 0 — no GPU can be attached in any region. This is the free-trial "
            "posture; the billing account must be upgraded to a paid account before a GPU quota "
            "increase is granted. See doc/gcloud-ops.md § 'The GPU blocker'."
        )
    if spot and q.get("PREEMPTIBLE_CPUS", 0.0) < prof.vcpu:
        problems.append(
            f"spot requested but PREEMPTIBLE_CPUS in {cfg.region} is "
            f"{q.get('PREEMPTIBLE_CPUS', 0.0):.0f}, need {prof.vcpu}."
        )
    return problems
