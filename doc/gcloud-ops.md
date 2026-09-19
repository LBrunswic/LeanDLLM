# GCP compute offload — operations

Companion to `doc/node1-hardware-ops.md`. That file is for the machine this project owns; this one
is for the machine it rents. **Read "The GPU blocker" first** — it is the reason most of what you
probably came here to do does not work yet.

Set up 2026-09-12. Account `nightshiftbrunswic@gmail.com`, project `scmd-leandllm-2609`,
one $300-scale research credit, billed in **GBP**.

---

## The 60-second version

```bash
export PATH=$HOME/google-cloud-sdk/bin:$PATH        # or use `make cloud-doctor`, which does it

python -m scmd.cloud.cli doctor                     # auth, LIVE quota, what is running, what it costs
python -m scmd.cloud.cli profiles                   # the committed shapes and their hourly rate
python -m scmd.cloud.cli push-repo                  # stage the tracked tree (10 MB) — do this after every change
python -m scmd.cloud.cli up --profile lean8 --ttl-hours 8
python -m scmd.cloud.cli status <name>              # provisioning phase; works BEFORE ssh does
python -m scmd.cloud.cli run <name> --job deps -- python -m scmd.lean.cli deps-summary
python -m scmd.cloud.cli logs <name> --job deps --follow
python -m scmd.cloud.cli down <name>                # DELETE. The only thing that stops disk billing.
```

`reap` deletes everything past its TTL and everything already halted. It is safe to run on a timer
and is the second half of the money guard — see "Why an instance cannot outlive its TTL".

---

## The GPU blocker

**There is no GPU on this account and no amount of code changes that.** Measured 2026-09-12:

| quota | value | consequence |
|---|---|---|
| `GPUS_ALL_REGIONS` | **0** | no GPU attaches in **any** region |
| `PREEMPTIBLE_CPUS` (us-central1) | **0** | no Spot VMs, so no 60–80% discount |
| `CPUS_ALL_REGIONS` | **12** | at most 12 on-demand vCPUs in total |

The trap is that `gcloud compute regions describe us-central1` reports `NVIDIA_L4_GPUS = 1`, which
reads like "you have one L4". You do not. `GPUS_ALL_REGIONS` is a **separate global cap that is
checked as well**, and at 0 it vetoes every region at once. Anyone debugging a GPU creation failure
against the per-region number will not find the cause.

This is the standard free-trial posture, and it is a **billing-account** property rather than a
project one — creating a new project does not escape it. Two increase requests were submitted on
2026-09-12 and are pending (`doctor` prints their live state):

| quota preference | want | why |
|---|---|---|
| `scmd-gpus-all-regions` | 1 | one L4, the whole point |
| `scmd-preempt-cpus-usc1` | 32 | Spot, which is ~3.4× cheaper and the single biggest lever on a fixed credit |

**A trial account is generally not granted GPU quota at all.** The unblock is a human action in the
Console, in this order:

1. **Billing → upgrade to a paid account.** This does *not* spend the credit and does not start
   charging: the credit is still consumed first, and charges begin only once it is exhausted or it
   expires. It does require a payment method, and it is what makes a GPU quota request eligible.
2. Re-submit / wait on the quota requests. Grants are usually minutes to two business days.
3. `python -m scmd.cloud.cli doctor` will show `granted=1`, and `config/cloud/gcp.toml`'s
   `usable_now = false` on the `l4` profile flips to `true` in the same commit that records it.

Until then the usable profiles are `lean8` and `cpu8`, and they are genuinely useful — see below.

---

## What is actually worth buying with this credit

At the committed rates (`profiles`), on-demand, ignoring FX:

| profile | shape | /hour | whole credit |
|---|---|---|---|
| `cpu8` | n2-standard-8, 8 vCPU / 32 GB | ~0.40 | ~750 h |
| `lean8` | n2-highmem-8, 8 vCPU / 64 GB | ~0.54 | ~550 h |
| `l4` *(blocked)* | g2-standard-8 + 1×L4 | ~0.88 | ~340 h |
| `a100` *(blocked)* | a2-highgpu-1g + 1×A100-40 | ~3.70 | ~81 h |

**The best available use today is Track B, not training.** Lean/REPL work — corpus extraction,
dependency resolution, verification sweeps — is CPU-bound and is *exactly* what competes with a GPU
run for node1. Moving it here buys node1's GPU back at ~0.54/h with **no comparability cost**,
because a REPL result is a fact about Lean and mathlib rather than about the machine: same frozen
library at the same rev, same pinned REPL, same answer on any x86-64 box.

That is not true of anything with a wall clock in it, which is the next section.

---

## What a cloud host may not do

**No `[m]` figure, no MFU, no ms/step, no peak-VRAM row, and no committed stage report may come
from a cloud VM.** Those are pinned to node1's card at a pinned torch build by whitepaper §2.2/§5.4.
A run here is legitimate when its output is a **model or a verdict**; it is not when its output is a
**timing**.

Three mechanisms enforce parts of this, and it is worth knowing which part each covers:

1. **The `Host:` commit trailer** is checked against `hostname`. A GCE hostname is the instance name
   (`scmd-lean8-48213`) and never `node1`, so a report generated here cannot be committed claiming
   node1 ran it. This is the strongest of the three.
2. **`conftest.py`'s attestation** records `device_name`, measured `matmul_tflops_4096_bf16`,
   torch version and hostname into every report. A cloud run is visible in its own evidence.
3. **The `gpu24` VRAM floor** (23.5 GB) refuses the **L4**, which reports 23.0 GB. This one is luck
   rather than design, and it does not generalise:

> **The `a100` profile is NOT protected.** An A100-40GB reports ~42.9 GB, which clears the 23.5 GB
> floor, so `SCMD_TIERS=...,gpu24` would *attest* on it and produce a report carrying node1's tier
> on a different device at a different torch build. Nothing stops this except the `Host:` trailer
> and whoever is reading. If the `a100` profile is ever unblocked, treat this as the live hazard.

`config/hosts/gcp-lean.toml`, `gcp-cpu.toml` and `gcp-l4.toml` all set `role = "dev"`, so
`HostConfig.is_train_host()` is False here and anything gated on it stays on node1.

---

## Why an instance cannot outlive its TTL

The observed failure mode on a fixed credit is not one expensive instance. It is **four cheap ones
left running over a weekend**, created by different sessions that could not see each other. So:

- **`tools/cloud/startup.sh` schedules `shutdown -h +TTL` as its first action**, before apt, before
  conda, before anything that can fail. If provisioning dies, the instance still halts. The guard is
  armed by the kernel, not by any process the script starts.
- **`gcp.preflight()` refuses** on `max_live_instances` (2), on `CPUS_ALL_REGIONS` headroom, on a
  GPU profile with no GPU quota, and on `--spot` with no preemptible quota. It reports *every*
  failure at once rather than one per attempt.
- **`live_instances()` reads the API, never a local file.** It is the only way a session learns that
  another session already created something, and a stale local cache would be worse than none.
- **`reap` is the other half.** `shutdown -h` stops *compute* billing but leaves the **disk**
  billing, so a halted instance is not a free instance. `reap` deletes anything past its TTL and
  anything already `TERMINATED`.

`down` deletes the instance *and* its boot disk. That is the only thing that stops all billing.

The $300 budget (`SCMD credit guard`, alerts at 25/50/75/90/100%) **only emails**. It cannot stop
spend. The TTL and `max_live_instances` are the controls that actually bind.

---

## How a VM is set up

`up` passes `tools/cloud/startup.sh` as the GCE startup-script, plus metadata naming the TTL,
bucket, host config and whether Lean/torch are needed. GCE re-runs it on **every** boot, so every
step checks before acting. Measured cold boot to `READY` on `cpu8`: **82 seconds**.

| phase | what |
|---|---|
| `ttl` | `shutdown -h +N` — first, deliberately |
| `apt` | git, curl, rsync, build-essential, jq, tmux |
| `conda` | Miniforge to `/opt/miniconda3`, env at `/opt/miniconda3/envs/scmd`, python 3.13 |
| `repo` | `gs://<bucket>/repo/LeanDLLM-src.tar.gz` + `REVISION` → `/opt/scmd/LeanDLLM` |
| `python deps` | `pip install -c constraints.txt -r requirements.txt` |
| `torch` | only if the profile says so; **cu128 wheel if a GPU is present, CPU wheel otherwise** |
| `lean bundle` | only if the profile says so; `gs://<bucket>/lean/lean-bundle.tar.zst` (~8 GB) |
| `READY` | writes `/etc/profile.d/scmd.sh` and `/var/run/scmd-ready` |

**Validated end to end 2026-09-12 on `lean8`**: `python -m scmd.lean.cli selfcheck --with-lean`
is **15/15 green** on a cloud VM — REPL at the pinned `0cc6026`, `import Mathlib` in 4.78 s,
`usedConstants`, the timeout classification and the session-poisoning check all behaving as on
node1. That is the evidence for the claim above that a REPL result is a fact about Lean rather than
about the machine.

Progress is mirrored to `gs://<bucket>/hosts/<instance>/phase.log`, which is why `status` reads the
**bucket** and not ssh: while the startup script runs, ssh is precisely the thing that is not ready,
so a status command built on ssh can only report failure during the one window status is worth
having.

**`SCMD_HOST` still only selects a committed TOML.** The project's path rule is unchanged here:
`/etc/profile.d/scmd.sh` exports `SCMD_HOST=gcp-lean` (or `gcp-cpu` / `gcp-l4`), all three of which
are committed files, so a cloud job resolves its paths exactly the way a node1 job does. Nothing is
generated into `config/hosts/`.

### Staging, and why neither is a git clone

- **`push-repo`** ships the *tracked tree at one revision* plus a `REVISION` file, ~10 MB.
  Not a clone from node1 (its `origin` is a bare repo on a home connection behind no inbound rule,
  and opening one for a VM is worse than an object in a bucket). Not a `git bundle --all` either:
  that is **721 MB here**, of which 659 MB is `references/pdf` — archived papers no job reads.
  **Re-run it after every change you want a VM to see.**
- **`push-lean`** ships the frozen mathlib **and** the pinned REPL in one relocatable archive
  (~8 GB, paths relative to `data_root`). One archive rather than two, so a host cannot end up with
  a library and no REPL. Rebuilding mathlib on the VM would cost hours of billed CPU to produce a
  *different* library than every committed corpus figure was measured against — which is the whole
  reason node1's copy is a frozen `cp -a` in the first place.

---

## Credentials

**There is no service-account key file anywhere in this project, on purpose.** A key is a file that
can be committed by accident.

- **Sessions on node1** use gcloud's own user credential at `~/.config/gcloud`, written once by
  `gcloud auth login`. Every session runs as `maxbrain`, so they all inherit it with no extra setup.
  ADC was written too (`--update-adc`), so any library using Application Default Credentials works.
- **VMs** use the attached service account `scmd-vm@…`, which gets its token from the metadata
  server. It holds `storage.objectAdmin` + logging/monitoring writer and **nothing that can create
  or delete compute** — a runaway job on a VM must not be able to start more VMs.

If the credential ever expires: `gcloud auth login --no-launch-browser --update-adc`, open the URL
in any browser, paste the code back. On a headless box you can drive it through a FIFO if the tool
you are using cannot type into a prompt.

---

## Things that cost real time once

- **`--job` was silently swallowed by `argparse.REMAINDER`.** `REMAINDER` captures from the first
  token after the positional onward, *flags included*, so `run NAME --job J -- pytest` put
  `--job J --` inside the remote command and left `args.job` None. The CLI now splits `argv` on the
  first standalone `--` itself. Found by running it against a real instance, not by reading it.
- **`gcloud compute ssh` logs in as the operator's account, not as `scmd`.** A tree owned by
  `scmd:scmd` is read-only to every job, which surfaces as a `mkdir` failure three layers into a run
  rather than at login. `startup.sh` now makes `/opt/scmd` world-writable; the VM is ephemeral and
  single-purpose, so that is cheaper than inventing a shared group.
- **The `unit` tier cannot COLLECT without torch** — five test modules import it at module scope, so
  it is 5 collection errors rather than 5 skips. CPU profiles do not install torch (2.5 GB cu128 for
  a pool that never imports it); pass `up --with-torch` for the ~200 MB CPU wheel when you want the
  suite.
- **`tar` returned 0 and extracted 114 oleans of 8,663.** Observed on the first `lean8` boot. The
  same object, extracted by hand on the same VM minutes later, gave all 8,674 — so it is transient,
  silent, and reports *success*. What it leaves behind is the dangerous part: a Lean environment
  that starts, imports Mathlib in **0.22 s** instead of ~5 s, and answers `Unknown constant OfNat`.
  A corpus pass on that host would not crash; it would write wrong rows. `startup.sh` now checks the
  downloaded byte count against the object's `Content-Length`, **counts oleans after extraction**,
  retries once, and writes `LEAN LIBRARY INCOMPLETE` into the phase log if it still falls short.
  **If you ever see that phase, do not run a corpus pass on that host.**
- **Editing `tools/cloud/startup.sh` does NOT change a running instance.** The script is copied into
  instance *metadata* at creation time, so `google_metadata_script_runner startup` re-runs the
  version the instance was born with. A local edit reaches only instances created after it. To pick
  up a change: `down` and `up` again (cheapest), or update the metadata explicitly.
- **elan must not be installed under `~scmd`.** `/home/scmd` is mode 0700 and jobs log in as the
  *operator*, so a toolchain there fails as `PermissionError: /home/scmd/.elan/bin` from inside path
  validation. It is installed to `$ELAN_HOME=/opt/scmd/elan`, which the host configs name.
- **`git` refuses a repo owned by another user** ("dubious ownership"), which is why the pinned
  REPL's revision read `repl @ ?` — the checkout is owned by `scmd` and read by the operator.
  `startup.sh` sets `safe.directory '*'` system-wide; on an ephemeral single-purpose VM that check
  protects nothing.
- **`gcloud billing budgets create --budget-amount=300USD` fails with `INVALID_ARGUMENT`.** Drop the
  currency suffix: `--budget-amount=300`. The budget then takes the billing account's own currency,
  which here is **GBP**, not USD.
- **`budgets update` uses `--add-threshold-rule`, not `--threshold-rule`.** The create form takes
  `--threshold-rule`. They are not the same flag.
