#!/usr/bin/env bash
# Stage the [S43f] v5e pilot on a fleet card's host, and pull its results back to node1.
#
# WHY A SEPARATE SCRIPT. `tools/ship-to-borrowed-host.sh` ships the S17/S29 working set (corpus_v2,
# records.jsonl, named checkpoints) and pulls only `ceiling_v1/` + `pm/`. The v5e pilot needs none of
# that: its whole data input is the 307 MB training view, and its results are the run directories
# (`runs/<run_id>/metrics.jsonl` — the RECORD; the SQLite index is disposable, `metrics.reindex` — and
# the `ckpt/` triples `.pt` + `.meta.json` + `.done`, which `ckpt.is_valid` reads together).
#
# CODE GOES AS A GIT BUNDLE INTO ITS OWN CHECKOUT (`~/LeanDLLM-v5e`), never into the host's
# `~/LeanDLLM`: those clones carry other sessions' branches and uncommitted edits. A bundle, not a
# copy, so every run records a real sha and `git_dirty = 0` (the 2026-10-06 probes ran from a copied
# tree and recorded "nogit").
#
#   tools/v5e_fleet_sync.sh push  <host_id> [<rev>]   # code at <rev> (default corpus/v5e) + view + cfg check
#   tools/v5e_fleet_sync.sh pull  <host_id>           # runs/s43f-* and runs/micro-v5e-* -> node1 /data/scmd/runs
#   tools/v5e_fleet_sync.sh check <host_id>           # what is there, moving nothing
#   tools/v5e_fleet_sync.sh ckpt  <host_id> <epoch>   # node1's s43f-* checkpoints at <epoch> -> that host,
#                                                     #   for a draw group run there (`v5e_draw_group.sh`)
#
# `pull` also brings back `data/s43f_v1/draws/` (draw groups run on that host) into node1's campaign.
#
# <host_id> is a `config/fleet.toml` card id; ssh alias, user, data_root and python come from there.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
CMD="${1:-}"; HOST_ID="${2:-}"; REV="${3:-corpus/v5e}"; EPOCH="${3:-}"
[ -n "$CMD" ] && [ -n "$HOST_ID" ] || { echo "usage: $0 {push|pull|check|ckpt} <host_id> [<rev>|<epoch>]" >&2; exit 2; }

# [S43h] arm 3 trains on a second view: V5E_VIEW=deep pushes it under its own shard name
# (`corpus_v5e_ml_view_deep`, which `configs/pilot40m-v5e-nonedeep.toml` reads). Default: [S43f]'s view.
case "${V5E_VIEW:-encode3}" in
  encode3) VIEW_LOCAL=/data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3; SHARD=corpus_v5e_ml_view;;
  deep)    VIEW_LOCAL=/data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-deep1; SHARD=corpus_v5e_ml_view_deep;;
  *) echo "V5E_VIEW must be encode3 or deep" >&2; exit 2;;
esac
LDATA=/data/scmd
RUN_GLOBS=("s43f-*" "s43h-*" "micro-v5e-*")

# Resolve the card from config/fleet.toml (one python, no guessing).
read -r SSH DATA PY < <(PYTHONNOUSERSITE=1 python3 - "$HOST_ID" <<'EOF'
import sys, tomllib, pathlib
host_id = sys.argv[1]
fleet = tomllib.loads(pathlib.Path("config/fleet.toml").read_text())
for m in fleet.get("machine", []):
    for c in m.get("card", []):
        if c.get("host_id") == host_id:
            h = tomllib.loads(pathlib.Path(f"config/hosts/{host_id}.toml").read_text())
            print(m.get("ssh_alias") or m["hostname"], h["paths"]["data_root"], m["remote_python"])
            sys.exit(0)
sys.exit(f"{host_id}: no card with that host_id in config/fleet.toml")
EOF
)
RREPO="${DATA%/scmd}/LeanDLLM-v5e"
if [ "$SSH" = "node1" ] && [ "$(hostname)" = "node1" ]; then LOCAL=1; else LOCAL=0; fi
rsh() { if [ $LOCAL = 1 ]; then bash -c "$1"; else ssh -o BatchMode=yes "$SSH" "$1"; fi; }

cmd_push() {
  local sha; sha=$(git rev-parse --verify "$REV^{commit}")
  echo "== push $HOST_ID ($SSH): code $REV = ${sha:0:12}, view -> $DATA/shards/$SHARD"
  [ $LOCAL = 1 ] && { echo "node1 runs from its own worktree; nothing to ship"; return; }
  local b=/tmp/v5e-fleet-${sha:0:12}.bundle
  git bundle create "$b" "$REV" >/dev/null 2>&1
  scp -q "$b" "$SSH:/tmp/"
  rsh "set -e
    if [ ! -d $RREPO/.git ]; then git clone -q /tmp/$(basename "$b") $RREPO; fi
    cd $RREPO && git fetch -q /tmp/$(basename "$b") '+refs/heads/*:refs/remotes/bundle/*'
    test -z \"\$(git status --porcelain)\" || { echo 'dirty checkout, refusing' >&2; exit 1; }
    git checkout -q --detach $sha
    chmod 444 scmd/tok/artifacts/legacy/lean_ws32k.json
    git log --oneline -1"
  rsh "mkdir -p $DATA/shards $DATA/runs"
  rsync -a --delete "$VIEW_LOCAL/" "$SSH:$DATA/shards/$SHARD/"
  local want got
  want=$(sha256sum "$VIEW_LOCAL/manifest.json" | cut -c1-64)
  got=$(rsh "sha256sum $DATA/shards/$SHARD/manifest.json" | cut -c1-64)
  [ "$want" = "$got" ] || { echo "view manifest sha mismatch: $got != $want" >&2; exit 1; }
  echo "view manifest sha256 ok ${want:0:16}"
  rsh "cd $RREPO && PYTHONNOUSERSITE=1 SCMD_HOST=$HOST_ID $PY -c 'from scmd.common.paths import load_host_config as l; c=l(); print(\"host\", c.name, c.data_root)'"
}

cmd_pull() {
  echo "== pull $HOST_ID ($SSH): runs/{${RUN_GLOBS[*]}} -> $LDATA/runs/"
  [ $LOCAL = 1 ] && { echo "node1 writes $LDATA/runs directly"; return; }
  local inc=(); for g in "${RUN_GLOBS[@]}"; do inc+=(--include "/$g/" --include "/$g/**"); done
  # Records and checkpoint triples. `--partial` but NOT `--inplace`: a .pt is renamed into place by
  # the writer, and the .done sidecar is written last, so a pull mid-write copies a torn .pt with no
  # .done, which `ckpt.is_valid` refuses — and the next pull completes it.
  rsync -a --partial "${inc[@]}" --exclude '*' "$SSH:$DATA/runs/" "$LDATA/runs/"
  # Draw groups run on that host. Write-once job dirs: never --delete, never overwrite a file node1
  # already has (`--ignore-existing`), so a group drawn twice cannot silently replace the first.
  for camp in s43f_v1 s43h_v1; do
    if rsh "test -d $DATA/data/$camp/draws"; then
      mkdir -p "$LDATA/data/$camp/draws"
      rsync -a --partial --ignore-existing "$SSH:$DATA/data/$camp/draws/" "$LDATA/data/$camp/draws/"
    fi
  done
  echo "pulled; the node1 index lags these records until \`metrics.reindex\` (records are the truth)"
}

cmd_ckpt() {
  [ -n "$EPOCH" ] || { echo "usage: $0 ckpt <host_id> <epoch>" >&2; exit 2; }
  [ $LOCAL = 1 ] && { echo "node1 reads $LDATA/runs directly"; return; }
  local step; step=$(printf 'step_%08d' $((EPOCH * 2523)))
  echo "== ckpt $HOST_ID ($SSH): s43f-*/ckpt/$step -> $DATA/runs/"
  for r in "$LDATA"/runs/s43f-*; do
    local id; id=$(basename "$r")
    [ -f "$r/ckpt/$step.done" ] || { echo "   $id: no valid $step on node1 (not yet pulled?)"; continue; }
    rsh "mkdir -p $DATA/runs/$id/ckpt"
    # the .done sidecar LAST, so a torn copy is never read as valid (`ckpt.is_valid`)
    rsync -a --partial "$r/ckpt/$step.pt" "$r/ckpt/$step.meta.json" "$SSH:$DATA/runs/$id/ckpt/"
    rsync -a "$r/ckpt/$step.done" "$SSH:$DATA/runs/$id/ckpt/"
    echo "   $id: $step"
  done
}

cmd_check() {
  rsh "set -e; echo '-- disk'; df -h $DATA | tail -1
    echo '-- code'; (cd $RREPO 2>/dev/null && git log --oneline -1 && git status --porcelain | wc -l) || echo '   no $RREPO'
    echo '-- view'; sha256sum $DATA/shards/$SHARD/manifest.json 2>/dev/null || echo '   no view'
    echo '-- runs'; ls -d $DATA/runs/s43f-* $DATA/runs/micro-v5e-* 2>/dev/null || echo '   none'
    nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader"
  sha256sum "$VIEW_LOCAL/manifest.json" | sed 's/^/   node1 view: /'
}

case "$CMD" in
  push) cmd_push ;; pull) cmd_pull ;; check) cmd_check ;; ckpt) cmd_ckpt ;;
  *) echo "usage: $0 {push|pull|check} <host_id> [<rev>]" >&2; exit 2 ;;
esac
