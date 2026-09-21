#!/usr/bin/env bash
# Unshallow every acquired source workspace, so the temporal split has real file dates.
#
# WHY THIS EXISTS. `tools/corpus/source_audit.py fetch` clones with `--depth 1`, which is right for
# an audit — it only ever reads the pinned tree. It is wrong for the corpus, and wrong SILENTLY.
# `scmd.data.splits.file_creation_dates` reads `git log --diff-filter=A --name-only`; on a grafted
# single commit that reports EVERY file as added at the pin's author date. The dates are non-empty,
# so `SplitError` never fires. All 57 pins fall in 2026-06-15…08-05 while mathlib's newest file add
# is 2026-06-15, so every acquired file would sort newer than every mathlib file and the newest-5%
# temporal hold-out would be drawn almost entirely from the new libraries, with no mathlib in it.
#
# Cheap and non-destructive: `--unshallow` fetches history only. No rebuild, no `lake update`, and
# the checked-out revision does not move — which is asserted below rather than assumed, because a
# fetch that moved HEAD would void the pin every record carries.
set -uo pipefail

ROOT="${1:-/data/scmd/lean/sources-v4.31}"
ok=0; skip=0; fail=0

for d in "$ROOT"/*/; do
  name="$(basename "$d")"
  [ -d "$d/.git" ] || { printf '  SKIP  %-46s (no .git)\n' "$name"; skip=$((skip+1)); continue; }

  if [ "$(git -C "$d" rev-parse --is-shallow-repository 2>/dev/null)" != "true" ]; then
    printf '  have  %-46s %s commits\n' "$name" "$(git -C "$d" rev-list --count HEAD 2>/dev/null)"
    skip=$((skip+1)); continue
  fi

  before="$(git -C "$d" rev-parse HEAD)"
  if git -C "$d" fetch --unshallow --quiet 2>/dev/null || git -C "$d" fetch --quiet 2>/dev/null; then
    after="$(git -C "$d" rev-parse HEAD)"
    if [ "$before" != "$after" ]; then
      # Never let a fetch move the pin: every extracted record carries this rev.
      printf '  MOVED %-46s %s -> %s  RESETTING\n' "$name" "${before:0:9}" "${after:0:9}"
      git -C "$d" checkout --quiet "$before"
    fi
    n="$(git -C "$d" rev-list --count HEAD 2>/dev/null)"
    if [ "${n:-1}" -gt 1 ]; then
      printf '  ok    %-46s %s commits\n' "$name" "$n"; ok=$((ok+1))
    else
      printf '  FLAT  %-46s still 1 commit (upstream has no history?)\n' "$name"; fail=$((fail+1))
    fi
  else
    printf '  FAIL  %-46s fetch failed\n' "$name"; fail=$((fail+1))
  fi
done

echo
echo "unshallowed $ok  ·  already-deep/skipped $skip  ·  failed $fail"
[ "$fail" -eq 0 ]
