#!/usr/bin/env bash
# Provision `ws-rtx5080-third` as an SCMD training/scoring host. RUN THIS ON THE BOX ITSELF:
#
#     bash ~/LeanDLLM/tools/setup_ws5080_third.sh
#
# after node1 has staged the repo and the data with `tools/stage_ws5080_third.sh` (which prints
# this command as its last line). Idempotent: every step checks before acting, so re-running after a
# partial failure is safe. No sudo, and nothing is written outside ~/miniconda3, ~/LeanDLLM, ~/scmd.
#
# WHY THIS BOX, AND WHY NOW. The maintainer made it available on 2026-09-21, the day
# `ws-rtx5080-bottom` was retired from the schedule (seven reboots that day, two foreign GPU tenants)
# and handed to jiaming. It replaces that box. Measured by the orchestrator before this script was
# written: 2x RTX 5080 16 GB, both EMPTY (no foreign tenant), driver 580.126.09, 125 GB RAM, 24
# CPUs, 6.2 TB free, Ubuntu 24.04, uptime 31 days, no conda, no repo, no data_root.
#
# WHAT IT REPRODUCES. `ws-rtx5080-top`'s environment exactly, because that is the 5080 whose
# figures the fleet already carries (`doc/fleet.md` §5): python 3.12, torch 2.11.0+cu128, triton
# 3.6.0, numpy 2.5.3, plus `requirements.txt`. cu128 is not a preference — sm_120 is absent from
# older wheels and the failure arrives at KERNEL LAUNCH, minutes into a run, not at import.
#
# THE TWO THINGS `doc/fleet.md` §7b SAYS A FRESH HOST GETS WRONG, both handled below:
#   1. the PM layer cannot start until `$data_root/metrics.sqlite3` exists, and only a run that logs
#      a step creates it — so a 5-step CPU smoke run bootstraps it;
#   2. a training host with no `$data_root/lean/env_names_v1.tsv` kills every arm in ~15 s — so the
#      file is staged, checksum-verified, and `make doctor` must exit 0 for BOTH host ids.
#
# ITS HOSTNAME IS `ladmin-System-Product-Name`. There is no TOML under that name on purpose; every
# command on this box sets SCMD_HOST explicitly: `ws-rtx5080-third` (GPU 0) or
# `ws-rtx5080-third-gpu1` (GPU 1, with CUDA_VISIBLE_DEVICES=1).
set -euo pipefail

REPO="$HOME/LeanDLLM"
DATA="$HOME/scmd"
CONDA="$HOME/miniconda3"
ENV="$CONDA/envs/scmd"
PY="$ENV/bin/python"
TORCH_VERSION="2.11.0"
TORCH_INDEX="https://download.pytorch.org/whl/cu128"
MINICONDA_URL="https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh"
HOST_IDS=(ws-rtx5080-third ws-rtx5080-third-gpu1)
export PYTHONNOUSERSITE=1          # mandatory fleet-wide: a conda python puts user site FIRST

# WHERE THE HOST TOMLS COME FROM, AND WHY IT IS NOT config/hosts/ YET. `tests/unit/test_bench_fleet.py`
# requires the committed host files to be EXACTLY the provisioned cards, and this box is not
# provisioned until this script has run clean. So its two TOMLs ship in
# `tools/provision/ws-rtx5080-third/hosts/` and are selected through `SCMD_CONFIG_DIR` — the variable
# `scmd/common/paths.py` provides for precisely "choose which TOML" and nothing else. Once this
# script is green, ONE commit moves them into config/hosts/, flips `provisioned = true` in
# config/fleet.toml and updates that test; after it, a checkout here resolves them without the variable.
if [ -f "$REPO/config/hosts/ws-rtx5080-third.toml" ]; then
  unset SCMD_CONFIG_DIR
  PROVISIONED_IN_REPO=1
else
  export SCMD_CONFIG_DIR="$REPO/tools/provision/ws-rtx5080-third"
  PROVISIONED_IN_REPO=0
fi

mkdir -p "$DATA/logs"
LOG="$DATA/logs/setup-$(date -u +%Y%m%dT%H%M%SZ).log"
exec > >(tee -a "$LOG") 2>&1

say()  { printf '\n\033[1m── %s\033[0m\n' "$*"; }
ok()   { printf '   ok  %s\n' "$*"; }
die()  { printf '\n\033[31mFAILED: %s\033[0m\n   log: %s\n' "$*" "$LOG"; exit 1; }

# ─────────────────────────────────────────────────────────────────────────────────────────────────
say "0. preflight — is this the box we measured?"
[ "$(id -un)" = "jiaming" ] || die "expected user jiaming, got $(id -un) — every path below assumes /home/jiaming"
[ -d "$REPO/.git" ]         || die "$REPO is not a git checkout — run tools/stage_ws5080_third.sh on node1 first"
[ -f "$DATA/STAGED.sha256" ] || die "$DATA/STAGED.sha256 missing — data was not staged from node1"
command -v nvidia-smi >/dev/null || die "nvidia-smi not found"
n_gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader | grep -c "RTX 5080" || true)
[ "$n_gpu" = "2" ] || die "expected 2x RTX 5080, found $n_gpu"
drv=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1)
[ "${drv%%.*}" -ge 570 ] || die "driver $drv < 570: cu128 kernels for sm_120 need >= 570"
ok "user jiaming · 2x RTX 5080 · driver $drv · host $(hostname)"
# A foreign tenant is not a failure, but it is the thing that made the last box unusable. Say so.
tenants=$(nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv,noheader || true)
if [ -n "$tenants" ]; then
  printf '   WARN GPU processes already present (not ours — leave them, and tell the orchestrator):\n%s\n' "$tenants"
else
  ok "no processes on either GPU"
fi
avail_gb=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "$avail_gb" -ge 200 ] || die "only ${avail_gb} GB free under \$HOME; a pilot run alone writes ~47 GB of checkpoints"
ok "${avail_gb} GB free under \$HOME"

# ─────────────────────────────────────────────────────────────────────────────────────────────────
say "1. miniconda at $CONDA"
if [ -x "$CONDA/bin/conda" ]; then
  ok "already installed: $("$CONDA/bin/conda" --version)"
else
  tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
  curl -fsSL "$MINICONDA_URL" -o "$tmp/miniconda.sh" || die "could not download miniconda"
  bash "$tmp/miniconda.sh" -b -p "$CONDA"            # -b: batch, touches no shell rc file
  ok "installed $("$CONDA/bin/conda" --version)"
fi

# ─────────────────────────────────────────────────────────────────────────────────────────────────
say "2. conda env 'scmd' (python 3.12, conda-forge)"
# conda-forge with --override-channels, as `ws-rtx5080-top`'s env was built (its `packaging` wheel
# is a conda-forge feedstock build). It also sidesteps the defaults-channel Terms-of-Service prompt,
# which a non-interactive script cannot answer.
if [ -x "$PY" ]; then
  ok "env exists: $("$PY" --version)"
else
  "$CONDA/bin/conda" create -y -p "$ENV" --override-channels -c conda-forge "python=3.12" pip
  ok "created: $("$PY" --version)"
fi
"$PY" -c 'import sys; assert sys.version_info[:2] == (3, 12), sys.version' || die "env python is not 3.12"

# ─────────────────────────────────────────────────────────────────────────────────────────────────
say "3. torch $TORCH_VERSION+cu128 and the project requirements"
have=$("$PY" -c 'import torch; print(torch.__version__)' 2>/dev/null || echo none)
if [ "$have" = "${TORCH_VERSION}+cu128" ]; then
  ok "torch $have already present"
else
  "$PY" -m pip install --no-user "torch==$TORCH_VERSION" --index-url "$TORCH_INDEX"
fi
"$PY" -m pip install --no-user -r "$REPO/requirements.txt" "numpy==2.5.3"
"$PY" -m pip check || die "pip check reports a broken dependency set"
ok "$("$PY" -c 'import torch, triton, numpy, tokenizers; print(f"torch {torch.__version__} · triton {triton.__version__} · numpy {numpy.__version__} · tokenizers {tokenizers.__version__}")')"

# ─────────────────────────────────────────────────────────────────────────────────────────────────
say "4. both cards: capability (12, 0) and a real bf16 kernel on each"
# A capability check alone is not enough: the documented sm_120 failure is at kernel LAUNCH.
for mask in 0 1; do
  CUDA_VISIBLE_DEVICES=$mask "$PY" - <<'PY' || die "GPU check failed under CUDA_VISIBLE_DEVICES=$mask"
import os, torch
assert torch.cuda.is_available(), "CUDA not available"
assert torch.cuda.device_count() == 1, f"mask should expose exactly one card, saw {torch.cuda.device_count()}"
cap = torch.cuda.get_device_capability(0)
assert cap == (12, 0), f"capability {cap}, expected (12, 0) (sm_120, Blackwell)"
assert "sm_120" in torch.cuda.get_arch_list(), f"sm_120 not in this wheel: {torch.cuda.get_arch_list()}"
a = torch.randn(4096, 4096, device="cuda", dtype=torch.bfloat16)
b = (a @ a.T).float()
torch.cuda.synchronize()
assert torch.isfinite(b).all(), "non-finite bf16 matmul"
free, total = torch.cuda.mem_get_info()
print(f"   ok  CUDA_VISIBLE_DEVICES={os.environ['CUDA_VISIBLE_DEVICES']}: {torch.cuda.get_device_name(0)} "
      f"cap {cap} · bf16 4096² matmul finite · {free/1e9:.1f}/{total/1e9:.1f} GB free")
PY
done

# ─────────────────────────────────────────────────────────────────────────────────────────────────
say "5. data_root layout and the staged data"
mkdir -p "$DATA"/{locks,logs,pm/queues,runs,data,quarantine}
( cd "$DATA" && sha256sum --quiet -c STAGED.sha256 ) || die "staged data fails its checksums — re-run the stage step on node1"
ok "$(wc -l < "$DATA/STAGED.sha256") staged files verify against node1's manifest"
for need in shards/corpus_v2 shards/corpus_v2s shards/corpus_v3 lean/env_names_v1.tsv \
            corpus/extract_v2/records.jsonl corpus/deps_v3/deps.jsonl corpus/hypo_v1/hypo.jsonl \
            corpus/v3d/extract/records.jsonl corpus/v3d/deps/deps.jsonl corpus/v3d/hypo/hypo.jsonl; do
  [ -e "$DATA/$need" ] || die "missing $DATA/$need"
done
ok "shards, env_names_v1.tsv, and the corpus inputs every shard names (records, deps, hypo bank) present"

# ─────────────────────────────────────────────────────────────────────────────────────────────────
say "6. repo: hooks, and a bare-interpreter import"
git -C "$REPO" config core.hooksPath .githooks
ok "git hooks -> .githooks (commits from here must carry Host: $(hostname))"
( cd "$REPO" && SCMD_HOST=ws-rtx5080-third "$PY" -c 'import scmd; print("   ok  import scmd from", scmd.__file__)' )

# ─────────────────────────────────────────────────────────────────────────────────────────────────
say "7. bootstrap the metric store (doc/fleet.md §7b, trap 1)"
if [ -f "$DATA/metrics.sqlite3" ]; then
  ok "metrics.sqlite3 already exists"
else
  ( cd "$REPO" && SCMD_HOST=ws-rtx5080-third "$PY" -m scmd.train.run \
      --config configs/smoke.toml --steps 5 )
  [ -f "$DATA/metrics.sqlite3" ] || die "smoke run did not create $DATA/metrics.sqlite3"
  ok "created by a 5-step CPU smoke run — the exact bootstrap doc/fleet.md §7b gives"
fi

# ─────────────────────────────────────────────────────────────────────────────────────────────────
say "8. make doctor, once per host id — must exit 0 (doc/fleet.md §7b, trap 2)"
for id in "${HOST_IDS[@]}"; do
  mask=""; [ "$id" = "ws-rtx5080-third-gpu1" ] && mask=1
  ( cd "$REPO" && SCMD_HOST=$id CUDA_VISIBLE_DEVICES=${mask:-0} make doctor PY="$PY" ) \
    || die "make doctor failed for SCMD_HOST=$id"
  ok "doctor clean: SCMD_HOST=$id"
done

# ─────────────────────────────────────────────────────────────────────────────────────────────────
say "done — ws-rtx5080-third is provisioned"
cat <<EOF
   python     $PY
   repo       $REPO @ $(git -C "$REPO" rev-parse --short HEAD)
   data_root  $DATA
   log        $LOG

   Launch prefix, per card (copy it; do not retype it):
     GPU 0:  cd $REPO && PYTHONNOUSERSITE=1 SCMD_HOST=ws-rtx5080-third      CUDA_VISIBLE_DEVICES=0 $PY ...
     GPU 1:  cd $REPO && PYTHONNOUSERSITE=1 SCMD_HOST=ws-rtx5080-third-gpu1 CUDA_VISIBLE_DEVICES=1 $PY ...

   Not done here, deliberately: no Lean (lean = false, as on ws-rtx5080-top), and no job launched.
   The first job on each card should be a short real one (\`heldout_loss.py --pilot\`) before a long one.
EOF
if [ "$PROVISIONED_IN_REPO" = "0" ]; then
  cat <<EOF

   OWED, AND NOT OPTIONAL: this box resolved its host TOMLs through
     SCMD_CONFIG_DIR=$SCMD_CONFIG_DIR
   because the repo does not yet declare it provisioned. On node1, in ONE commit: git mv
   tools/provision/ws-rtx5080-third/hosts/*.toml config/hosts/, set provisioned = true for
   ws-rtx5080-third in config/fleet.toml, and update tests/unit/test_bench_fleet.py. Then re-run
   tools/stage_ws5080_third.sh so this checkout carries it. Until then, every launch here needs
   SCMD_CONFIG_DIR as well as SCMD_HOST.
EOF
fi
