#!/usr/bin/env bash
# Stage the repo and the data onto `ws-rtx5080-third`, FROM NODE1. Then run the box's own setup:
#
#     bash tools/stage_ws5080_third.sh            # on node1, from a checkout carrying this file
#     ssh ws-rtx5080-third 'bash ~/LeanDLLM/tools/setup_ws5080_third.sh'
#
# WHY TWO SCRIPTS. The new box has no key that node1 accepts (`~/.ssh` holds only
# `authorized_keys`), so it cannot pull. node1 pushes instead: the code as a git BUNDLE (history
# intact, no remote to authenticate against) and the data by rsync. Everything the box then does to
# itself is in `setup_ws5080_third.sh`, which refuses to start unless this script's manifest is there.
#
# WHAT IS STAGED — the set `ws-rtx5080-top` trains and scores from, sized from node1 on 2026-09-21:
#   shards/corpus_v2 (78 MB), shards/corpus_v2s (81 MB), shards/corpus_v3 (116 MB)
#   tok/ (48 KB), lean/env_names_v1.tsv (37 MB — a Lean-DISABLED host still needs it, doc/fleet.md §7b)
#   data/ceiling_v1 (1.1 GB — the heldout600 populations every sampler screen draws from)
#   corpus/{extract_v2,deps_v3,hypo_v1,v3d} (5.2 GB) — REQUIRED, and the first version of this script
#     said otherwise. A training run AND a held-out pass both resolve the shard's corpus inputs
#     (`records.jsonl`, `deps.jsonl`, the hypothesis bank) and refuse unless their sha256 matches
#     what the shard recorded: both first launches here died in seconds on
#     `cannot resolve the corpus inputs this shard names` (2026-09-21 23:05Z). ws-rtx5080-top carries
#     exactly these four directories.
# NOT staged: any checkpoint. A run's checkpoints move only as complete `.pt` + `.meta.json` +
# `.done` triples (the `.done` holds the `.pt`'s sha256), and only when a design says which run goes where.
#
# Idempotent: rsync skips what is already there, and the bundle is re-fetched rather than re-cloned.
set -euo pipefail

HOST=ws-rtx5080-third
SRC=/data/scmd
REMOTE_REPO=/home/jiaming/LeanDLLM
REMOTE_DATA=/home/jiaming/scmd
ITEMS=(shards/corpus_v2 shards/corpus_v2s shards/corpus_v3 tok lean/env_names_v1.tsv data/ceiling_v1
       corpus/extract_v2 corpus/deps_v3 corpus/hypo_v1 corpus/v3d)

REPO=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
BRANCH=$(git -C "$REPO" symbolic-ref --short HEAD)
[ "$(hostname)" = "node1" ] || { echo "run this on node1 (it reads $SRC)"; exit 1; }
[ -z "$(git -C "$REPO" status --porcelain)" ] || { echo "commit first: the bundle carries HEAD, not the working tree"; exit 1; }
[ -f "$REPO/tools/setup_ws5080_third.sh" ] || { echo "this checkout does not carry the setup script"; exit 1; }

say() { printf '\n\033[1m── %s\033[0m\n' "$*"; }
on()  { ssh -o BatchMode=yes -o ConnectTimeout=10 "$HOST" "$@"; }

say "0. reachability"
on 'echo "$(hostname) · $(whoami) · up $(uptime -p)"'

say "1. code: bundle $BRANCH @ $(git -C "$REPO" rev-parse --short HEAD)"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
git -C "$REPO" bundle create "$tmp/leandllm.bundle" "$BRANCH"
git bundle verify "$tmp/leandllm.bundle" >/dev/null
scp -q "$tmp/leandllm.bundle" "$HOST:/tmp/leandllm.bundle"
on "set -e
  if [ -d $REMOTE_REPO/.git ]; then
    git -C $REMOTE_REPO fetch /tmp/leandllm.bundle $BRANCH:refs/remotes/node1/$BRANCH
    [ -z \"\$(git -C $REMOTE_REPO status --porcelain)\" ] || { echo 'remote checkout is dirty — not moving it'; exit 1; }
    git -C $REMOTE_REPO checkout --detach refs/remotes/node1/$BRANCH
  else
    git clone -q -b $BRANCH /tmp/leandllm.bundle $REMOTE_REPO
    git -C $REMOTE_REPO remote rename origin node1-bundle
  fi
  rm -f /tmp/leandllm.bundle
  echo \"remote HEAD: \$(git -C $REMOTE_REPO rev-parse --short HEAD)\""

say "2. data: ${ITEMS[*]}"
on "mkdir -p $REMOTE_DATA/shards $REMOTE_DATA/lean $REMOTE_DATA/data"
for it in "${ITEMS[@]}"; do
  [ -e "$SRC/$it" ] || { echo "missing on node1: $SRC/$it"; exit 1; }
  rsync -a --partial --info=stats1 "$SRC/$it" "$HOST:$REMOTE_DATA/$(dirname "$it")/" | grep -E 'Total transferred|Number of regular' || true
done

say "3. manifest — the setup script verifies every staged file against it"
( cd "$SRC" && find "${ITEMS[@]}" -type f -print0 | sort -z | xargs -0 sha256sum ) > "$tmp/STAGED.sha256"
scp -q "$tmp/STAGED.sha256" "$HOST:$REMOTE_DATA/STAGED.sha256"
echo "$(wc -l < "$tmp/STAGED.sha256") files in the manifest"

say "staged. Now run the box's own setup:"
echo "   ssh $HOST 'bash $REMOTE_REPO/tools/setup_ws5080_third.sh'"
