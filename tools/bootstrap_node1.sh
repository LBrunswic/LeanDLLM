#!/usr/bin/env bash
# One-time node1 bootstrap: bare origin, working clone, /data layout, project venv.
#
# Run from the LAPTOP: bash tools/bootstrap_node1.sh
# Idempotent — every step checks before acting, so it is safe to re-run after a partial failure.
#
# WHY THE ORIGIN IS A BARE REPO *ON NODE1*
# ────────────────────────────────────────
# From node1's perspective `origin` is a LOCAL PATH, so node1 can commit and push its own results
# with no network at all. A 57-hour run therefore records its results through laptop sleep, a VPN
# drop or an ISP outage. That property is the reason for this topology, and it is why GitHub is at
# most a later push mirror and never `origin`.
#
# WHY THE VENV INHERITS TORCH INSTEAD OF INSTALLING IT
# ───────────────────────────────────────────────────
# node1's torch 2.10.0+cu128 lives in ~/.local/lib/python3.13/site-packages (user site), and
# whitepaper §2.2's MFU table plus §5.4's ms/step, epochs/day and the "2.39 days" headline were all
# measured against that exact build. A different build moves ms/step by 5-20%, which would make
# every downstream [m]/[d] figure unfalsifiable. So `--system-site-packages` inherits it and the
# script ASSERTS the inheritance actually happened rather than hoping.
#
# What this script does NOT do: build the pinned REPL or freeze the mathlib copy. Those are S1,
# because they are ~1-2 h of `lake build` and belong to the module that owns them.
set -euo pipefail

HOST=${SCMD_NODE:-node1}
BARE=/data/git/LeanDLLM.git
CLONE=/home/maxbrain/LeanDLLM
DATA=/data/scmd
REPO=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)

say() { printf '\n\033[1m── %s\033[0m\n' "$*"; }
on()  { ssh -o BatchMode=yes "$HOST" "$@"; }

say "0. reachability"
on 'hostname && echo "uptime: $(uptime -p)"'

say "1. git defaults on $HOST"
# init.defaultBranch is unset on both machines, so `git init` would otherwise yield `master`.
on 'git config --global init.defaultBranch main && git config --global --get init.defaultBranch'

say "2. bare origin at $BARE"
on "set -e
  if [ -d $BARE ]; then
    echo 'already exists'
  else
    mkdir -p /data/git
    git init --bare --initial-branch=main $BARE
    # Explicit, because a bare repo created by an older git would default HEAD to master and the
    # first clone would then check out nothing.
    git -C $BARE symbolic-ref HEAD refs/heads/main
    git -C $BARE config core.sharedRepository group
  fi
  git -C $BARE symbolic-ref HEAD"

say "3. laptop remote + push"
if git -C "$REPO" remote get-url origin >/dev/null 2>&1; then
  echo "origin: $(git -C "$REPO" remote get-url origin)"
else
  git -C "$REPO" remote add origin "$HOST:$BARE"
  echo "added origin -> $HOST:$BARE"
fi
git -C "$REPO" push -u origin main

say "4. working clone at $CLONE"
on "set -e
  if [ -d $CLONE/.git ]; then
    cd $CLONE && git pull --ff-only
  else
    git clone $BARE $CLONE
  fi
  cd $CLONE
  git config user.name  'leo.brunswic'
  git config user.email 'poker@brunswic.fr'
  # Committed hooks: node1 commits its own gpu/lean/measure results, so it needs the same
  # honesty controls the laptop has — in particular the Host: trailer check.
  git config core.hooksPath .githooks
  chmod +x .githooks/pre-commit .githooks/commit-msg
  git log --oneline -1"

say "5. /data layout"
# OUTSIDE the repo tree, on the RAID volume. Structural isolation: a .gitignore entry can be
# bypassed with `git add -f`; a path that is not under the repo root cannot be committed at all.
on "mkdir -p $DATA/{corpus,shards,cache,runs,locks,tools,lean,dashboard,eval,scratch} &&
    df -h $DATA | tail -1 && ls $DATA"

say "6. project venv (inherits torch from user site)"
on "set -e
  cd $CLONE
  if [ ! -x .venv/bin/python ]; then
    /usr/bin/python3 -m venv --system-site-packages .venv
  fi
  .venv/bin/python -m pip install --quiet --upgrade pip
  .venv/bin/pip install --quiet -c constraints.txt -r requirements.txt
  echo 'installed:' \$(.venv/bin/python -V)"

say "7. ASSERT the inheritance — the whole point of step 6"
on "cd $CLONE && .venv/bin/python - <<'EOF'
import site, sys, importlib.metadata as md
import torch
# Version AND provenance. An in-place reinstall of the same version string is invisible to a
# version check alone, which is why env_guard also records libtorch_cuda.so's size.
assert torch.__version__ == '2.10.0+cu128', f'torch is {torch.__version__}, not the measured build'
assert torch.version.cuda == '12.8', torch.version.cuda
assert '.local/lib/python3.13' in torch.__file__, f'unexpected torch location: {torch.__file__}'
# If anything ever sets PYTHONNOUSERSITE, torch VANISHES from this venv.
assert site.ENABLE_USER_SITE is True, 'user site is disabled — torch would be invisible'
assert torch.cuda.is_available(), 'cuda unavailable'
assert torch.cuda.get_device_capability() == (8, 9), torch.cuda.get_device_capability()
p = torch.cuda.get_device_properties(0)
assert p.total_memory / 1e9 > 23, f'{p.name} has only {p.total_memory/1e9:.1f} GB'
print('OK  torch', torch.__version__, '|', p.name, f'{p.total_memory/1e9:.1f} GB',
      '| tokenizers', md.version('tokenizers'), '| python', sys.version.split()[0])
EOF"

say "8. doctor"
# Expected to report the missing REPL and frozen mathlib copy — those are S1. Everything else
# must be clean.
on "cd $CLONE && SCMD_HOST=node1 .venv/bin/python -m scmd.common.doctor" || true

say "9. unit tier on node1"
on "cd $CLONE && SCMD_TIERS=unit .venv/bin/python -m pytest -q 2>&1 | tail -5"

say "done"
cat <<'NEXT'
Next (S1, ~1-2 h, mostly lake build):
  - freeze the mathlib copy:  cp -a ~/LeanAI/library /data/scmd/lean/library-v4.31.0 && chmod -R a-w
  - build the pinned REPL:    git clone .../repl /data/scmd/tools/repl && git checkout 0cc6026 && lake build
  Both need PATH=$HOME/.elan/bin:$PATH — elan is not on node1's non-interactive PATH.
NEXT
