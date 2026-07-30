#!/usr/bin/env bash
# S1 bootstrap, run ON node1: freeze the mathlib copy, build the pinned REPL.
#
#   ssh node1 'cd ~/LeanDLLM && bash tools/bootstrap_node1_lean.sh'
#
# Idempotent and resumable — each step checks before acting, because step 1 copies ~8 GB and a
# half-finished run must not have to start over.
#
# WHY FREEZE A COPY INSTEAD OF READING ~/LeanAI/library
# ────────────────────────────────────────────────────
# `~/LeanAI/library` is another project's LIVE working tree. A `lake update` over there silently
# repoints mathlib underneath our corpus — no error, no warning, and every dependency set we
# extracted becomes attributable to an unrecorded revision. Whitepaper Appendix A3 names
# `fabf563a` as the revision behind every §3.2 figure, so the corpus has to read something that
# cannot move. 9 GB against 52 TB free is not a cost worth thinking about.
#
# `cp -a` matters specifically: it preserves mtimes, so lake's build traces stay valid and the copy
# does not trigger a multi-hour rebuild of mathlib.
#
# WHY THE REPL IS PINNED TO 0cc6026
# ─────────────────────────────────
# `master` targets v4.33.0-rc1 and does NOT compile at our v4.31.0 pin — it fails with
# "REPL/Main.lean:430: cannot lift (<- ...) over a binder". That is a confusing Lean error to debug
# from scratch, which is why the commit is asserted here and in scmd/common/schemas.py rather than
# mentioned in a README.
set -euo pipefail

# elan/lake/lean are NOT on node1's non-interactive PATH.
export PATH="$HOME/.elan/bin:$PATH"

SRC=$HOME/LeanAI/library
LIB=/data/scmd/lean/library-v4.31.0
REPL=/data/scmd/tools/repl
REV=fabf563a7c95a166b8d7b6efca11c8b4dc9d911f
COMMIT=0cc6026
TOOLCHAIN=leanprover/lean4:v4.31.0

say() { printf '\n\033[1m── %s\033[0m  (%s)\n' "$*" "$(date -u +%H:%M:%SZ)"; }

say "0. preconditions"
command -v lake >/dev/null || { echo "lake not on PATH even with ~/.elan/bin"; exit 1; }
lean --version
test -d "$SRC" || { echo "source library $SRC absent"; exit 1; }
df -h /data | tail -1

say "1. freeze the mathlib copy -> $LIB"
if [ -d "$LIB/.lake/packages/mathlib" ]; then
  echo "already present, skipping the copy"
else
  mkdir -p "$(dirname "$LIB")"
  # Copy to a temp name and rename, so an interrupted copy never leaves a half-tree that looks
  # complete to the check above.
  rm -rf "$LIB.partial"
  echo "copying $(du -sh "$SRC" | cut -f1) ... this is the slow step"
  cp -a "$SRC" "$LIB.partial"
  mv "$LIB.partial" "$LIB"
fi

say "2. verify the frozen copy IS the pinned revision"
chmod -R u+w "$LIB"          # a re-run may find it already read-only from step 5
got_tc=$(cat "$LIB/lean-toolchain")
test "$got_tc" = "$TOOLCHAIN" || { echo "toolchain is $got_tc, expected $TOOLCHAIN"; exit 1; }
got_rev=$(git -C "$LIB/.lake/packages/mathlib" rev-parse HEAD)
test "$got_rev" = "$REV" || { echo "mathlib is $got_rev, expected $REV"; exit 1; }
n_lean=$(find "$LIB/.lake/packages/mathlib/Mathlib" -name '*.lean' | wc -l)
n_olean=$(find "$LIB/.lake/packages/mathlib/.lake/build/lib" -name '*.olean' | wc -l)
echo "toolchain $got_tc"
echo "mathlib   $got_rev"
echo ".lean     $n_lean   (whitepaper §3.2 [m]: 8169)"
echo ".olean    $n_olean  (expect ~8176)"
test "$n_lean" -eq 8169 || { echo "FAIL: .lean count does not match the [m] figure"; exit 1; }
test "$n_olean" -gt 8000 || { echo "FAIL: mathlib is not built in the copy"; exit 1; }

say "3. LEAN_PATH must resolve INTO the copy, with no rebuild triggered"
# Asked of lake itself, never hand-assembled. If this triggers a build the mtimes did not survive
# the copy and the whole point of `cp -a` was lost.
lp=$(cd "$LIB" && timeout 300 lake env printenv LEAN_PATH)
echo "$lp" | tr ':' '\n' | head -5
case "$lp" in
  *"$LIB"*) echo "OK: LEAN_PATH points into the frozen copy" ;;
  *) echo "FAIL: LEAN_PATH does not mention $LIB"; echo "$lp"; exit 1 ;;
esac

say "4. build the pinned REPL -> $REPL"
if [ -x "$REPL/.lake/build/bin/repl" ] \
   && [ "$(git -C "$REPL" rev-parse --short HEAD)" = "$COMMIT" ]; then
  echo "already built at $COMMIT"
else
  mkdir -p "$(dirname "$REPL")"
  if [ ! -d "$REPL/.git" ]; then
    git clone --quiet https://github.com/leanprover-community/repl "$REPL"
  fi
  git -C "$REPL" fetch --quiet --all
  git -C "$REPL" checkout --quiet "$COMMIT"
  repl_tc=$(cat "$REPL/lean-toolchain")
  echo "repl lean-toolchain: $repl_tc"
  test "$repl_tc" = "$TOOLCHAIN" \
    || { echo "FAIL: repl at $COMMIT wants $repl_tc, not $TOOLCHAIN"; exit 1; }
  (cd "$REPL" && lake build)
fi
test -x "$REPL/.lake/build/bin/repl" || { echo "FAIL: no repl binary"; exit 1; }
echo "repl @ $(git -C "$REPL" rev-parse --short HEAD)  $(ls -la "$REPL/.lake/build/bin/repl" | awk '{print $5" bytes"}')"

say "5. make the frozen library read-only"
# AFTER the lake env check in step 3, which needs to write lake's cache.
chmod -R a-w "$LIB"
echo "read-only: $(stat -c '%A' "$LIB")"

say "6. smoke: one REPL session against the frozen mathlib"
cd "$REPL"
LEAN_PATH="$lp" timeout 300 ./.lake/build/bin/repl <<'EOF' | head -20
{"cmd": "import Mathlib"}

{"cmd": "theorem _s1_true (x : Real) : 0 <= |x| := by positivity", "env": 0}

{"cmd": "theorem _s1_false (x : Real) : 0 < |x| := by positivity", "env": 0}

EOF

say "done — record these in the S1 report"
echo "  mathlib_rev  $got_rev"
echo "  lean_files   $n_lean"
echo "  olean_files  $n_olean"
echo "  repl_commit  $(git -C "$REPL" rev-parse --short HEAD)"
echo "  library_size $(du -sh "$LIB" 2>/dev/null | cut -f1)"
