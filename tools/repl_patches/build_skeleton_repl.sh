#!/usr/bin/env bash
# Rebuild the lean-cost "skeleton" REPL from first principles — no dependency on any existing /data copy.
#   leanprover-community/repl @ bbeedf3  (the v4.33.0 commit [S40] pins as v5_repl_commit)
#   + lean-toolchain -> leanprover/lean4:v4.33.1   (the bump node1-v5.toml already records)
#   + repl-bbeedf3-skeleton.patch                   (adds the `skeleton` command option; default behaviour unchanged)
# Usage: build_skeleton_repl.sh <dest-dir>     Prints the patch digest and the built binary's sha256.
set -euo pipefail
DEST=${1:?dest dir}; HERE=$(cd "$(dirname "$0")" && pwd); PATCH="$HERE/repl-bbeedf3-skeleton.patch"
export PATH="$HOME/.elan/bin:$PATH"
[ -e "$DEST" ] && { echo "refusing: $DEST exists" >&2; exit 2; }
git clone -q https://github.com/leanprover-community/repl "$DEST"
cd "$DEST"; git checkout -q bbeedf3
echo "leanprover/lean4:v4.33.1" > lean-toolchain
git apply --check "$PATCH"; git apply "$PATCH"
lake build 2>&1 | tail -n 2
echo "repl_commit=bbeedf3 toolchain=v4.33.1"
echo "patch_sha256=$(sha256sum "$PATCH" | cut -d' ' -f1)"
echo "binary_sha256=$(sha256sum .lake/build/bin/repl | cut -d' ' -f1)"
