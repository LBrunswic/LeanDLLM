"""`python -m scmd.cloud.cli` — create GCP instances, set them up, and launch jobs.

    doctor                     auth, project, LIVE quota, budget, what is running and what it costs
    profiles                   the committed machine shapes and their hourly price
    up      --profile lean8    create an instance (pre-flighted, TTL-armed, provisioned on boot)
    ls                         what is live right now, with elapsed cost and TTL remaining
    status  <name>             provisioning phase, read from the bucket (works before ssh does)
    ssh     <name>             interactive shell
    run     <name> -- <cmd>    launch a detached job; survives disconnection
    logs    <name> [--job J]   tail a job's log
    down    <name>             DELETE an instance (the only thing that stops disk billing)
    reap                       delete every instance past its TTL, and every TERMINATED one
    cost                       spend to date against the budget
    push-repo / push-lean      stage the repo bundle / the frozen mathlib into the bucket

WHY `up` REFUSES MORE OFTEN THAN IT OBEYS. The credit is fixed, unrefillable and shared by
concurrent sessions that cannot see each other's shells. Every refusal in `gcp.preflight` is there
because the alternative is an instance nobody remembers creating, billing by the hour. Use
`--force` only when you have read `ls` and know whose instance you are about to sit beside.
"""

from __future__ import annotations

import argparse
import datetime as dt
import shlex
import sys
import time
from pathlib import Path

from scmd.cloud import gcp
from scmd.cloud.gcp import CloudError, CloudConfig, Profile, run_gcloud
from scmd.common.paths import repo_root


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _age_hours(created: str) -> float:
    try:
        t = dt.datetime.fromisoformat(created.replace("Z", "+00:00"))
    except ValueError:
        return 0.0
    return (_now() - t).total_seconds() / 3600.0


# ── read-only commands ───────────────────────────────────────────────────────────────────────────


def cmd_doctor(args: argparse.Namespace) -> int:
    cfg = gcp.load_cloud_config()
    print(f"config          {cfg.source}")
    print(f"gcloud          {gcp.sdk_bin()}")
    acct = gcp.active_account()
    print(f"account         {acct or '(NONE — run: gcloud auth login)'}")
    print(f"project         {cfg.project}")
    print(f"region/zone     {cfg.region} / {cfg.zone}")
    print(f"bucket          gs://{cfg.bucket}")
    print(f"vm identity     {cfg.vm_service_account}")
    if not acct:
        print("\nFAIL: no active credential. `gcloud auth login --no-launch-browser`")
        return 1

    print("\n── live quota ───────────────────────────────────────────")
    q = gcp.quota_snapshot(cfg)
    gpus = q.get("GPUS_ALL_REGIONS", 0.0)
    cpus = q.get("CPUS_ALL_REGIONS", 0.0)
    pre = q.get("PREEMPTIBLE_CPUS", 0.0)
    print(f"  CPUS_ALL_REGIONS   {cpus:>6.0f}  (used {q.get('CPUS_ALL_REGIONS_USED', 0):.0f})")
    print(f"  GPUS_ALL_REGIONS   {gpus:>6.0f}" + ("   <-- BLOCKS every GPU profile" if gpus < 1 else ""))
    print(f"  PREEMPTIBLE_CPUS   {pre:>6.0f}  ({cfg.region})" + ("   <-- BLOCKS spot" if pre < 1 else ""))
    print(f"  NVIDIA_L4_GPUS     {q.get('NVIDIA_L4_GPUS', 0.0):>6.0f}  ({cfg.region})")
    if gpus < 1:
        print("\n  The per-region L4 quota is NOT the binding limit — GPUS_ALL_REGIONS is, and it")
        print("  vetoes a GPU in every region at once. A trial billing account is not granted GPU")
        print("  quota; the account must be upgraded first. See doc/gcloud-ops.md.")

    print("\n── pending quota requests ───────────────────────────────")
    try:
        prefs = run_gcloud(["quotas", "preferences", "list"], cfg=cfg, json_out=True) or []
        for p in prefs:
            c = p.get("quotaConfig", {})
            state = "GRANTED" if c.get("grantedValue") == c.get("preferredValue") else "pending"
            print(f"  {p.get('quotaId','?'):<44} want={c.get('preferredValue','?'):>4} "
                  f"granted={c.get('grantedValue','?'):>4}  {state}")
        if not prefs:
            print("  (none)")
    except CloudError as exc:
        print(f"  (unavailable: {str(exc)[:120]})")

    print("\n── instances ────────────────────────────────────────────")
    _print_instances(cfg)
    print()
    cmd_cost(args)
    return 0


def _print_instances(cfg: CloudConfig) -> list[dict]:
    live = gcp.live_instances(cfg)
    if not live:
        print("  (none running — nothing is being billed for compute)")
        return live
    print(f"  {'NAME':<22} {'STATUS':<12} {'TYPE':<16} {'AGE':>7} {'TTL':>6} {'~USD':>7}")
    for i in live:
        labels = i.get("labels", {}) or {}
        mt = (i.get("machineType", "") or "").rsplit("/", 1)[-1]
        age = _age_hours(i.get("creationTimestamp", ""))
        ttl = labels.get(gcp.LABEL_TTL, "?")
        prof_name = labels.get(gcp.LABEL_PROFILE, "")
        cost = "?"
        if prof_name in cfg.profiles:
            spot = (i.get("scheduling", {}) or {}).get("provisioningModel") == "SPOT"
            cost = f"{gcp.hourly_usd(cfg, cfg.profiles[prof_name], spot=spot) * age:.2f}"
        print(f"  {i['name']:<22} {i.get('status',''):<12} {mt:<16} {age:>6.1f}h {ttl:>5}h {cost:>7}")
    return live


def cmd_ls(args: argparse.Namespace) -> int:
    _print_instances(gcp.load_cloud_config())
    return 0


def cmd_profiles(args: argparse.Namespace) -> int:
    cfg = gcp.load_cloud_config()
    print(f"prices are USD list estimates read {cfg.priced_on}; the account bills {cfg.billing_currency}\n")
    print(f"{'PROFILE':<10} {'MACHINE':<16} {'vCPU':>5} {'RAM':>6} {'DISK':>6} {'ON-DEM':>9} {'SPOT':>8}  STATE")
    for name, p in sorted(cfg.profiles.items()):
        od = gcp.hourly_usd(cfg, p, spot=False)
        sp = gcp.hourly_usd(cfg, p, spot=True)
        state = "usable" if p.usable_now else "BLOCKED (quota)"
        print(f"{name:<10} {p.machine_type:<16} {p.vcpu:>5} {p.ram_gb:>5.0f}G {p.disk_gb:>5}G "
              f"{od:>8.3f}/h {sp:>7.3f}/h  {state}")
    print("\nWhole-credit runtime at these rates (300 units, ignoring FX and storage):")
    for name, p in sorted(cfg.profiles.items()):
        od = gcp.hourly_usd(cfg, p, spot=False)
        if od:
            print(f"  {name:<10} {300/od:>7.0f} h on-demand   {300/max(gcp.hourly_usd(cfg,p,spot=True),1e-9):>7.0f} h spot")
    return 0


def cmd_cost(args: argparse.Namespace) -> int:
    cfg = gcp.load_cloud_config()
    try:
        b = run_gcloud(
            ["billing", "budgets", "describe",
             f"billingAccounts/{cfg.billing_account}/budgets/{cfg.budget_id}"],
            json_out=True,
        )
        amt = (b.get("amount", {}).get("specifiedAmount", {}) or {})
        print(f"budget          {b.get('displayName','?')}: "
              f"{amt.get('units','?')} {amt.get('currencyCode','?')} per "
              f"{(b.get('budgetFilter',{}) or {}).get('calendarPeriod','?').lower()}")
        print(f"alerts at       " + ", ".join(
            f"{float(r['thresholdPercent'])*100:.0f}%" for r in b.get("thresholdRules", [])))
    except CloudError as exc:
        print(f"budget          (unreadable: {str(exc)[:100]})")
    print("actual spend    console only — GCP exposes no free spend-to-date API.")
    print("                https://console.cloud.google.com/billing/"
          f"{cfg.billing_account}/reports?project={cfg.project}")
    return 0


# ── mutating commands ────────────────────────────────────────────────────────────────────────────


def cmd_up(args: argparse.Namespace) -> int:
    cfg = gcp.load_cloud_config()
    prof = cfg.profile(args.profile)
    ttl = args.ttl_hours or cfg.default_ttl_hours
    if ttl > cfg.max_ttl_hours:
        print(f"REFUSED: ttl {ttl}h exceeds max_ttl_hours {cfg.max_ttl_hours} in {cfg.source.name}")
        return 2
    name = args.name or f"scmd-{args.profile}-{int(time.time()) % 100000}"

    problems = gcp.preflight(cfg, prof, spot=args.spot)
    if problems:
        print(f"REFUSED — {len(problems)} precondition(s) failed:\n")
        for p in problems:
            print(f"  * {p}\n")
        if not args.force:
            print("Fix these, or pass --force if you have read `ls` and accept the cost.")
            return 2
        print("--force given; proceeding anyway.\n")

    rate = gcp.hourly_usd(cfg, prof, spot=args.spot)
    print(f"creating {name}")
    print(f"  profile     {prof.name} ({prof.machine_type}, {prof.vcpu} vCPU, {prof.ram_gb:.0f} GB)")
    print(f"  ttl         {ttl}h  -> halts itself at {(_now()+dt.timedelta(hours=ttl)):%Y-%m-%d %H:%M}Z")
    print(f"  est. cost   {rate:.3f}/h -> ~{rate*ttl:.2f} if it runs the full TTL")
    if args.dry_run:
        print("\n--dry-run: nothing created.")
        return 0

    startup = repo_root() / "tools" / "cloud" / "startup.sh"
    meta = [
        f"scmd-ttl-hours={ttl}",
        f"scmd-bucket={cfg.bucket}",
        f"scmd-host-config={prof.host_config}",
        f"scmd-needs-lean={'true' if prof.needs_lean else 'false'}",
        f"scmd-needs-torch={'true' if (prof.needs_torch or args.with_torch) else 'false'}",
    ]
    cmd = [
        "compute", "instances", "create", name,
        f"--zone={cfg.zone}",
        f"--machine-type={prof.machine_type}",
        f"--image-family={prof.image_family}",
        f"--image-project={prof.image_project}",
        f"--boot-disk-size={prof.disk_gb}GB",
        f"--boot-disk-type={prof.disk_type}",
        "--boot-disk-auto-delete",
        f"--service-account={cfg.vm_service_account}",
        "--scopes=https://www.googleapis.com/auth/cloud-platform",
        f"--metadata-from-file=startup-script={startup}",
        f"--metadata={','.join(meta)}",
        f"--labels={gcp.LABEL_TTL}={ttl},{gcp.LABEL_PROFILE}={prof.name},{gcp.LABEL_OWNER}=scmd",
    ]
    if prof.accelerator:
        cmd += [f"--accelerator={prof.accelerator}", "--maintenance-policy=TERMINATE"]
    if args.spot:
        cmd += ["--provisioning-model=SPOT", "--instance-termination-action=DELETE"]

    run_gcloud(cmd, cfg=cfg, timeout=600, capture=False)
    print(f"\ncreated. Provisioning runs on boot (conda, repo"
          f"{', mathlib ~8 GB' if prof.needs_lean else ''}"
          f"{', torch' if (prof.needs_torch or args.with_torch) else ''}).")
    print(f"  watch:  python -m scmd.cloud.cli status {name}")
    print(f"  shell:  python -m scmd.cloud.cli ssh {name}")
    print(f"  DELETE: python -m scmd.cloud.cli down {name}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    """Provisioning phase, read from the BUCKET rather than over ssh.

    Deliberately not an ssh call: while the startup script runs, ssh is exactly the thing that is
    not ready yet, so a status command built on it can only report failure during the one window
    where status is worth having.
    """
    cfg = gcp.load_cloud_config()
    out = run_gcloud(
        ["storage", "cat", f"gs://{cfg.bucket}/hosts/{args.name}/phase.log"],
        cfg=cfg, check=False,
    )
    if out and out.strip():
        print(out.strip())
        if "READY" in out:
            print("\n-> provisioned. `ssh` and `run` will work.")
    else:
        print(
            "no phase log yet. Either the VM is still booting (give it ~60 s), or the startup "
            "script died before its first checkpoint. To see the latter:\n"
            f"  gcloud compute instances get-serial-port-output {args.name} "
            f"--zone={cfg.zone} --project={cfg.project} | tail -40"
        )
    return 0


def cmd_ssh(args: argparse.Namespace) -> int:
    cfg = gcp.load_cloud_config()
    cmd = ["compute", "ssh", args.name, f"--zone={cfg.zone}"]
    if args.command:
        cmd += ["--command", args.command]
    return run_gcloud(cmd, cfg=cfg, capture=False, timeout=None)


def cmd_run(args: argparse.Namespace) -> int:
    """Launch a detached job. Survives ssh disconnection, which a multi-hour job must."""
    cfg = gcp.load_cloud_config()
    job = args.job or f"job-{int(time.time()) % 100000}"
    inner = " ".join(args.cmd)
    log = f"/opt/scmd/logs/{job}.log"
    remote = (
        f"mkdir -p /opt/scmd/logs 2>/dev/null; "
        f"cd /opt/scmd/LeanDLLM && "
        f". /etc/profile.d/scmd.sh && "
        f"setsid nohup bash -lc {shlex.quote(inner)} > {log} 2>&1 < /dev/null & "
        f"echo started {job} pid $!"
    )
    rc = run_gcloud(
        ["compute", "ssh", args.name, f"--zone={cfg.zone}", "--command", remote],
        cfg=cfg, capture=False, timeout=300,
    )
    print(f"\njob {job} -> {log}\n  logs: python -m scmd.cloud.cli logs {args.name} --job {job}")
    return rc


def cmd_logs(args: argparse.Namespace) -> int:
    cfg = gcp.load_cloud_config()
    target = f"/opt/scmd/logs/{args.job}.log" if args.job else "/var/log/scmd-startup.log"
    return run_gcloud(
        ["compute", "ssh", args.name, f"--zone={cfg.zone}", "--command",
         f"tail -n {args.lines} {'-f' if args.follow else ''} {target}"],
        cfg=cfg, capture=False, timeout=None,
    )


def cmd_down(args: argparse.Namespace) -> int:
    cfg = gcp.load_cloud_config()
    print(f"DELETING {args.name} (and its boot disk — this is what stops disk billing)")
    run_gcloud(["compute", "instances", "delete", args.name, f"--zone={cfg.zone}", "--quiet"],
               cfg=cfg, capture=False, timeout=600)
    return 0


def cmd_reap(args: argparse.Namespace) -> int:
    """Delete every instance past its TTL and every TERMINATED one.

    A TTL `shutdown -h` stops COMPUTE billing but leaves the disk billing, so the halt is only half
    the guard; this is the other half, and it is safe to run on a schedule.
    """
    cfg = gcp.load_cloud_config()
    killed = 0
    for i in gcp.live_instances(cfg):
        labels = i.get("labels", {}) or {}
        age = _age_hours(i.get("creationTimestamp", ""))
        ttl = float(labels.get(gcp.LABEL_TTL, 0) or 0)
        why = None
        if i.get("status") == "TERMINATED":
            why = "TERMINATED (TTL halt already fired); disk still billing"
        elif ttl and age > ttl:
            why = f"age {age:.1f}h > ttl {ttl:.0f}h"
        if not why:
            continue
        print(f"reaping {i['name']}: {why}")
        if not args.dry_run:
            run_gcloud(["compute", "instances", "delete", i["name"],
                        f"--zone={cfg.zone}", "--quiet"], cfg=cfg, capture=False, timeout=600)
        killed += 1
    print(f"{killed} reaped" + (" (dry run)" if args.dry_run else ""))
    return 0


# ── staging ──────────────────────────────────────────────────────────────────────────────────────


#: Tracked paths a COMPUTE host has no use for. `references/pdf` alone is 659 MB of the repo's
#: 687 MB and 721 MB of its git store — archived papers, which no job reads. Excluding it is the
#: difference between a 28 MB stage and a 700 MB one, per instance, per boot.
PUSH_EXCLUDE: tuple[str, ...] = ("references/pdf/",)


def cmd_push_repo(args: argparse.Namespace) -> int:
    """Stage the repo's TRACKED SOURCE into the bucket, with the revision it came from.

    NOT a git bundle and NOT a clone from node1, for two separate reasons.

    Not a clone: node1's `origin` is a bare repo on a home connection behind no inbound rule, and
    opening one so a VM can reach it is a worse idea than an object in a bucket the VM's own
    identity already reads.

    Not a bundle: `--all` is 721 MB here because `references/pdf` is 659 MB of archived papers, and
    a compute host reads none of it. What a job needs is the tree at one revision, so that is what
    ships — with `REVISION` beside it, because a checkout whose sha is unrecorded cannot be tied to
    the code that produced a result, which is the one property this project will not give up.
    """
    cfg = gcp.load_cloud_config()
    root = repo_root()
    import subprocess

    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True,
                              check=True).stdout.strip()

    sha = git("rev-parse", "HEAD")
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    dirty = bool(git("status", "--porcelain"))
    files = [f for f in git("ls-files").splitlines()
             if not any(f.startswith(x) for x in PUSH_EXCLUDE)]
    # UNTRACKED FILES DO NOT SHIP, and that is the failure this warning exists for.
    # `git ls-files` is the manifest, so a file that has been written but never `git add`-ed is
    # absent from the VM while being present in every local test — which is exactly how a brand new
    # `config/hosts/gcp-lean.toml` reached a running instance as `HostConfigMissing`, three minutes
    # and one instance after it was written. Config is called out by name because that class of
    # file is both the most likely to be new and the most fatal to omit.
    untracked = [f for f in git("ls-files", "--others", "--exclude-standard").splitlines()
                 if not any(f.startswith(x) for x in PUSH_EXCLUDE)]
    critical = [f for f in untracked if f.startswith(("config/", "scmd/", "tools/"))]
    if critical:
        print(f"WARNING: {len(critical)} untracked file(s) will NOT ship — `git ls-files` is the\n"
              "         manifest, so an un-added file is absent on the VM while present in every\n"
              "         local test. Commit them first:")
        for f in critical[:12]:
            print(f"           {f}")
        if len(critical) > 12:
            print(f"           ... and {len(critical) - 12} more")
    if dirty:
        print("WARNING: working tree is dirty. What ships is the tree on disk, INCLUDING those\n"
              "         edits, while REVISION records the sha they are not in. That is recorded\n"
              "         rather than refused, but a result from it is not attributable to a commit.")

    tarball = Path("/tmp/LeanDLLM-src.tar.gz")
    listing = Path("/tmp/scmd-push-files.txt")
    listing.write_text("\n".join(files) + "\n")
    subprocess.run(["tar", "-czf", str(tarball), "-C", str(root), "-T", str(listing)], check=True)

    rev = Path("/tmp/REVISION")
    rev.write_text(f"sha={sha}\nbranch={branch}\ndirty={int(dirty)}\nfiles={len(files)}\n")
    run_gcloud(["storage", "cp", str(tarball), f"gs://{cfg.bucket}/repo/LeanDLLM-src.tar.gz"],
               cfg=cfg, capture=False, timeout=1800)
    run_gcloud(["storage", "cp", str(rev), f"gs://{cfg.bucket}/repo/REVISION"],
               cfg=cfg, capture=False, timeout=300)
    print(f"pushed {len(files)} files, {tarball.stat().st_size/1e6:.1f} MB, "
          f"sha {sha[:12]}{' (DIRTY)' if dirty else ''}")
    return 0


def cmd_push_lean(args: argparse.Namespace) -> int:
    """Stage the FROZEN mathlib AND the pinned REPL into the bucket. ~8 GB, so: once.

    Shipped as an artifact rather than rebuilt on the VM for two reasons, and the second is the
    real one. A `lake build` there costs hours of billed CPU; worse, it would produce a DIFFERENT
    library than the one every committed corpus figure was measured against, and the whole point
    of node1's frozen `cp -a` copy is that nothing repoints mathlib underneath the corpus.

    Both trees go in ONE archive with paths relative to `data_root`, so the VM's extract reproduces
    the exact layout `config/hosts/gcp-lean.toml` names. Two archives would let a host end up with
    a library and no REPL, which fails much later and much less clearly.
    """
    cfg = gcp.load_cloud_config()
    from scmd.common.paths import load_host_config
    host = load_host_config(args.host or None)
    root = host.data_root
    members = []
    for path in (Path(host.lean.library_root), Path(host.lean.repl_dir)):
        if not path.is_dir():
            print(f"missing on this host: {path}")
            return 1
        try:
            members.append(str(path.relative_to(root)))
        except ValueError:
            print(f"{path} is not under data_root {root}; cannot build a relocatable archive")
            return 1
    tar = Path("/tmp/lean-bundle.tar.zst")
    print(f"packing {', '.join(members)} from {root}  (~8 GB; several minutes)")
    import subprocess
    subprocess.run(["tar", "--zstd", "-cf", str(tar), "-C", str(root), *members], check=True)
    print(f"packed {tar.stat().st_size/1e9:.2f} GB; uploading (ingress to GCS is free)")
    run_gcloud(["storage", "cp", str(tar), f"gs://{cfg.bucket}/lean/lean-bundle.tar.zst"],
               cfg=cfg, capture=False, timeout=14400)
    print(f"done -> gs://{cfg.bucket}/lean/lean-bundle.tar.zst")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m scmd.cloud.cli", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    sub.add_parser("profiles").set_defaults(fn=cmd_profiles)
    sub.add_parser("ls").set_defaults(fn=cmd_ls)
    sub.add_parser("cost").set_defaults(fn=cmd_cost)

    p = sub.add_parser("up"); p.set_defaults(fn=cmd_up)
    p.add_argument("--profile", required=True)
    p.add_argument("--name")
    p.add_argument("--ttl-hours", type=int)
    p.add_argument("--spot", action="store_true")
    p.add_argument("--with-torch", action="store_true",
                   help="install torch even on a CPU profile — the `unit` tier cannot COLLECT "
                        "without it (5 modules import torch at module scope)")
    p.add_argument("--force", action="store_true")
    p.add_argument("--dry-run", action="store_true")

    p = sub.add_parser("status"); p.set_defaults(fn=cmd_status); p.add_argument("name")
    p = sub.add_parser("ssh"); p.set_defaults(fn=cmd_ssh)
    p.add_argument("name"); p.add_argument("--command"); p.add_argument("--iap", action="store_true")

    p = sub.add_parser("run"); p.set_defaults(fn=cmd_run)
    p.add_argument("name"); p.add_argument("--job")
    p.add_argument("cmd", nargs="*", help="after a literal -- separator")

    p = sub.add_parser("logs"); p.set_defaults(fn=cmd_logs)
    p.add_argument("name"); p.add_argument("--job"); p.add_argument("--lines", type=int, default=80)
    p.add_argument("--follow", action="store_true")

    p = sub.add_parser("down"); p.set_defaults(fn=cmd_down); p.add_argument("name")
    p = sub.add_parser("reap"); p.set_defaults(fn=cmd_reap); p.add_argument("--dry-run", action="store_true")
    sub.add_parser("push-repo").set_defaults(fn=cmd_push_repo)
    p = sub.add_parser("push-lean"); p.set_defaults(fn=cmd_push_lean); p.add_argument("--host")

    # THE COMMAND IS SPLIT OFF BEFORE argparse SEES IT.
    # `nargs=REMAINDER` looks like it does this and does not: it captures from the first token after
    # the positional onwards, FLAGS INCLUDED, so `run NAME --job J -- pytest` silently put
    # "--job J --" inside the remote command and left args.job None. Found by running it, not by
    # reading it, which is why the smoke test creates a real instance.
    raw = list(sys.argv[1:] if argv is None else argv)
    tail: list[str] = []
    if "--" in raw:
        i = raw.index("--")
        raw, tail = raw[:i], raw[i + 1:]
    args = ap.parse_args(raw)
    if tail:
        args.cmd = tail
    try:
        return int(args.fn(args) or 0)
    except CloudError as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
