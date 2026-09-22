#!/usr/bin/env bash
# GCE startup-script: turn a bare VM into a host that can run SCMD jobs. Runs as root at every boot.
#
# THE FIRST COMMAND THAT MATTERS IS THE SHUTDOWN TIMER, AND IT IS DELIBERATELY FIRST.
# ──────────────────────────────────────────────────────────────────────────────────
# Everything below it can fail: an apt mirror can be down, a conda solve can hang, the bucket can
# be empty. If provisioning fails on an instance with no TTL, the failure mode is not "the job did
# not run" — it is "an instance bills by the hour until a human notices", against a credit that
# does not refill. So the money guard is armed before the first thing that can go wrong, and it is
# armed by the kernel (`shutdown -h`) rather than by any process this script starts.
#
# IDEMPOTENT AND RE-RUNNABLE. GCE re-runs the startup script on every boot, including after a Spot
# preemption restart, so every step checks before acting.
#
# Progress is mirrored to gs://<bucket>/hosts/<instance>/startup.log, so `scmd.cloud.cli status`
# can tell "still installing" from "wedged" without ssh — which matters because ssh is exactly what
# is not available yet while this runs.
set -uo pipefail

LOG=/var/log/scmd-startup.log
exec > >(tee -a "$LOG") 2>&1
echo "=== scmd startup $(date -Is) (boot) ==="

meta() { curl -sf -H 'Metadata-Flavor: Google' \
  "http://metadata.google.internal/computeMetadata/v1/instance/attributes/$1" 2>/dev/null || echo ""; }

INSTANCE=$(curl -sf -H 'Metadata-Flavor: Google' \
  http://metadata.google.internal/computeMetadata/v1/instance/name || echo unknown)
TTL_HOURS=$(meta scmd-ttl-hours);   TTL_HOURS=${TTL_HOURS:-6}
BUCKET=$(meta scmd-bucket)
HOST_CONFIG=$(meta scmd-host-config); HOST_CONFIG=${HOST_CONFIG:-gcp-cpu}
NEEDS_LEAN=$(meta scmd-needs-lean);  NEEDS_LEAN=${NEEDS_LEAN:-false}
NEEDS_TORCH=$(meta scmd-needs-torch); NEEDS_TORCH=${NEEDS_TORCH:-false}

# ── 0. the money guard, before anything that can fail ────────────────────────────────────────────
MINUTES=$(( TTL_HOURS * 60 ))
shutdown -c >/dev/null 2>&1 || true
shutdown -h "+${MINUTES}" "scmd TTL ${TTL_HOURS}h reached" &
echo "[ttl] halt scheduled in ${MINUTES} min (${TTL_HOURS}h)"

SCMD_USER=scmd
SCMD_HOME=/opt/scmd
REPO=$SCMD_HOME/LeanDLLM
DATA=$SCMD_HOME/data
CONDA=/opt/miniconda3
ELAN_HOME=/opt/scmd/elan
export ELAN_HOME
ENVDIR=$CONDA/envs/scmd

status() {  # status <phase>  -- mirrored to the bucket so `cli status` can read it without ssh
  echo "[phase] $1"
  if [ -n "$BUCKET" ]; then
    printf '%s %s\n' "$(date -Is)" "$1" >> /var/log/scmd-phase.log
    gsutil -q cp /var/log/scmd-phase.log "gs://$BUCKET/hosts/$INSTANCE/phase.log" 2>/dev/null || true
    gsutil -q cp "$LOG" "gs://$BUCKET/hosts/$INSTANCE/startup.log" 2>/dev/null || true
  fi
}
status "starting ttl=${TTL_HOURS}h host_config=${HOST_CONFIG} lean=${NEEDS_LEAN} torch=${NEEDS_TORCH}"

# ── 1. base packages ─────────────────────────────────────────────────────────────────────────────
if [ ! -f /opt/scmd/.apt-done ]; then
  status "apt"
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq git curl rsync build-essential ca-certificates jq tmux >/dev/null
  mkdir -p /opt/scmd && touch /opt/scmd/.apt-done
fi

id -u $SCMD_USER >/dev/null 2>&1 || useradd -m -s /bin/bash $SCMD_USER
mkdir -p "$SCMD_HOME" "$DATA"
chown -R $SCMD_USER:$SCMD_USER "$SCMD_HOME"

# ── 2. conda + the project's pinned interpreter ──────────────────────────────────────────────────
# The SAME reasoning as node1's: a venv does not own its python, a conda env does, and this project
# pins the interpreter rather than inheriting whatever the image ships. See requirements.txt.
if [ ! -x "$CONDA/bin/conda" ]; then
  status "conda"
  curl -sSLo /tmp/mf.sh https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh
  bash /tmp/mf.sh -b -p "$CONDA" >/dev/null
fi
export PATH="$CONDA/bin:$PATH"
if [ ! -d "$ENVDIR" ]; then
  status "conda env (python 3.13)"
  "$CONDA/bin/conda" create -y -q -p "$ENVDIR" python=3.13 >/dev/null
fi
export PYTHONNOUSERSITE=1   # mandatory; see requirements.txt

# ── 3. the repo, from the bucket ─────────────────────────────────────────────────────────────────
# The TRACKED TREE at one revision, not a git clone: node1's origin is a bare repo on a home
# connection behind no inbound rule, and `references/pdf` makes a full-history bundle 721 MB of
# archived papers no job reads. REVISION lands beside it so a result can be tied to a sha.
if [ -n "$BUCKET" ]; then
  status "repo"
  if gsutil -q stat "gs://$BUCKET/repo/LeanDLLM-src.tar.gz" 2>/dev/null; then
    mkdir -p "$REPO"
    gsutil -q cp "gs://$BUCKET/repo/LeanDLLM-src.tar.gz" /tmp/src.tar.gz
    tar -xzf /tmp/src.tar.gz -C "$REPO" && rm -f /tmp/src.tar.gz
    gsutil -q cp "gs://$BUCKET/repo/REVISION" "$REPO/REVISION" 2>/dev/null || true
    chown -R $SCMD_USER:$SCMD_USER "$REPO"
    echo "[repo] $(cat "$REPO/REVISION" 2>/dev/null | tr '\n' ' ')"
  else
    echo "[repo] nothing at gs://$BUCKET/repo/ — run 'cli push-repo' on node1 first"
  fi
fi

if [ -d "$REPO" ]; then
  status "python deps"
  "$ENVDIR/bin/pip" install -q -c "$REPO/constraints.txt" -r "$REPO/requirements.txt" 2>&1 | tail -3
fi

# ── 4. torch, only where something justifies it ──────────────────────────────────────────────────
# The wheel INDEX is chosen by whether a GPU is present, not by a flag: the cu128 build is 2.5 GB
# and is useless without a device, while the CPU build is ~200 MB and is what makes the `unit` tier
# collectable on a CPU box. The version pin is constraints.txt's either way.
if [ "$NEEDS_TORCH" = "true" ] && ! "$ENVDIR/bin/python" -c "import torch" >/dev/null 2>&1; then
  if [ -n "$(command -v nvidia-smi)" ] && nvidia-smi -L >/dev/null 2>&1; then
    status "torch 2.10.0 (cu128)"
    IDX=https://download.pytorch.org/whl/cu128
  else
    status "torch 2.10.0 (cpu wheel)"
    IDX=https://download.pytorch.org/whl/cpu
  fi
  "$ENVDIR/bin/pip" install -q torch==2.10.0 --index-url "$IDX" 2>&1 | tail -3
  "$ENVDIR/bin/pip" install -q -c "$REPO/constraints.txt" numpy pandas 2>&1 | tail -2
fi

# ── 5. Lean: elan + the FROZEN mathlib, never a `lake build` ─────────────────────────────────────
# Rebuilding mathlib here would cost hours of billed CPU to produce a DIFFERENT library than the
# one every committed corpus figure was measured against. The frozen copy is an artifact, so it is
# shipped as one.
if [ "$NEEDS_LEAN" = "true" ] && [ -n "$BUCKET" ]; then
  if [ ! -d "$DATA/lean/library-v4.31.0" ] || [ ! -d "$DATA/tools/repl" ]; then
    status "lean bundle (~8 GB from bucket)"
    apt-get install -y -qq zstd >/dev/null
    if gsutil -q stat "gs://$BUCKET/lean/lean-bundle.tar.zst" 2>/dev/null; then
      # THE EXTRACTION IS VERIFIED, NOT TRUSTED, AND THAT IS NOT DEFENSIVE PROGRAMMING.
      # Observed 2026-09-12 on the first lean8 boot: `tar` exited 0 and left 114 oleans of 8,663
      # (1.2 GB of 7.8). The same object extracted by hand on the same VM minutes later produced
      # all 8,674. So the failure is transient, silent, and returns SUCCESS — and what it produces
      # is a Lean environment that starts, imports Mathlib in 0.22 s instead of ~14 s, and answers
      # `Unknown constant OfNat`. A corpus pass on that host would not crash; it would produce
      # wrong rows. Counting the oleans is the cheapest thing that distinguishes the two.
      OLEAN_MIN=8000
      for attempt in 1 2; do
        gsutil -q cp "gs://$BUCKET/lean/lean-bundle.tar.zst" /tmp/lean.tar.zst
        LOCAL_SZ=$(stat -c %s /tmp/lean.tar.zst 2>/dev/null || echo 0)
        REMOTE_SZ=$(gsutil stat "gs://$BUCKET/lean/lean-bundle.tar.zst" 2>/dev/null \
                    | awk '/Content-Length/ {print $2}')
        if [ -n "$REMOTE_SZ" ] && [ "$LOCAL_SZ" != "$REMOTE_SZ" ]; then
          echo "[lean] attempt $attempt: download truncated ($LOCAL_SZ != $REMOTE_SZ), retrying"
          rm -f /tmp/lean.tar.zst; continue
        fi
        tar --zstd -xf /tmp/lean.tar.zst -C "$DATA"
        N=$(find "$DATA/lean/library-v4.31.0" -name '*.olean' 2>/dev/null | wc -l)
        if [ "$N" -ge "$OLEAN_MIN" ]; then
          echo "[lean] extracted $N oleans (>= $OLEAN_MIN)"
          rm -f /tmp/lean.tar.zst
          break
        fi
        echo "[lean] attempt $attempt: only $N oleans (< $OLEAN_MIN) — tar returned 0 but the tree"
        echo "[lean] is incomplete. Discarding and retrying."
        rm -rf "$DATA/lean/library-v4.31.0" /tmp/lean.tar.zst
      done
      N=$(find "$DATA/lean/library-v4.31.0" -name '*.olean' 2>/dev/null | wc -l)
      if [ "$N" -lt "$OLEAN_MIN" ]; then
        status "LEAN LIBRARY INCOMPLETE ($N oleans) — DO NOT RUN A CORPUS PASS ON THIS HOST"
      fi
      chown -R $SCMD_USER:$SCMD_USER "$DATA"
    else
      echo "[lean] no bundle at gs://$BUCKET/lean/lean-bundle.tar.zst — run 'cli push-lean' on node1"
    fi
  fi
  # ELAN GOES IN THE SHARED TREE, NOT IN A HOME DIRECTORY.
  # `gcloud compute ssh` logs in as the OPERATOR's account, and /home/scmd is mode 0700, so a
  # toolchain under ~scmd is unreadable to every job that actually runs — which surfaces as
  # `PermissionError: /home/scmd/.elan/bin` from inside path validation, not as a login failure.
  # $ELAN_HOME is the supported way to relocate it.
  if [ ! -x "$ELAN_HOME/bin/lean" ]; then
    status "elan"
    mkdir -p "$ELAN_HOME"
    curl -sSf https://elan.lean-lang.org/elan-init.sh -o /tmp/elan-init.sh
    ELAN_HOME="$ELAN_HOME" sh /tmp/elan-init.sh -y --default-toolchain leanprover/lean4:v4.31.0 >/dev/null 2>&1 || true
    chmod -R a+rX "$ELAN_HOME" 2>/dev/null || true
  fi
fi

# ── 6. the environment every job inherits ────────────────────────────────────────────────────────
# SCMD_HOST only SELECTS a committed TOML — the project's rule, unchanged here. `gcp-lean`/`gcp-cpu`
# are committed files, so a cloud run resolves its paths exactly the way a node1 run does.
cat > /etc/profile.d/scmd.sh <<EOF
export PATH="$ENVDIR/bin:\$PATH:$ELAN_HOME/bin"
export ELAN_HOME=$ELAN_HOME
export PYTHONNOUSERSITE=1
export SCMD_HOST=$HOST_CONFIG
export SCMD_DATA_ROOT=$DATA
export SCMD_BUCKET=$BUCKET
export PYTHONPATH=$REPO
EOF
chmod 0644 /etc/profile.d/scmd.sh
chown -R $SCMD_USER:$SCMD_USER "$SCMD_HOME" 2>/dev/null || true

# Jobs arrive over `gcloud compute ssh`, which logs in as the OPERATOR's account, not as `scmd`.
# A tree owned by scmd:scmd is therefore read-only to every job, which surfaces as a mkdir failure
# three layers into a run rather than at login. This VM is ephemeral and single-purpose, so the
# whole tree is made group/other writable rather than inventing a shared group for two accounts.
git config --system --add safe.directory '*' 2>/dev/null || true

mkdir -p "$SCMD_HOME/logs"
chmod 1777 "$SCMD_HOME/logs"
chmod -R a+rwX "$SCMD_HOME" 2>/dev/null || true

status "READY"
touch /var/run/scmd-ready
echo "=== scmd startup complete $(date -Is) ==="
