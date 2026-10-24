#!/usr/bin/env bash
# Pins of LeanPrince2 against what it depends on. Exit 1 on any drift.
set -u
here="$(cd "$(dirname "$0")/.." && pwd)"
ptx="$here/../LeanPTX"
fail=0
say() { echo "check-pins: $*"; }

# 1. LeanPTX revision
want="$(cat "$here/LEANPTX_REV")"
have="$(git -C "$ptx" rev-parse HEAD)"
if [ "$want" != "$have" ]; then say "LEANPTX_REV $want but ~/LeanPTX is at $have"; fail=1; fi

# 2. The Core mirror
if ! cmp -s "$here/Core/Core.lean" "$here/../lp-core-spike/Core/Core.lean"; then
  say "Core/Core.lean differs from ~/lp-core-spike/Core/Core.lean"; fail=1; fi

# 3. Vendored Rust modules
while read -r line; do
  case "$line" in \#*|"") continue;; esac
  path="${line%% *}"; sha="${line#*sha256=}"
  f="$here/tools/lp2-run/src/$(basename "$path")"
  got="$(sha256sum "$f" | cut -d' ' -f1)"
  up="$(sha256sum "$ptx/$path" | cut -d' ' -f1)"
  if [ "$got" != "$sha" ]; then say "$f sha $got, VENDORED says $sha"; fail=1; fi
  if [ "$up" != "$sha" ]; then say "upstream $path sha $up, VENDORED says $sha (LeanPTX changed it)"; fail=1; fi
done < "$here/tools/VENDORED"

# 4. Stem shas in Hashes.lean are the lines of certified/HASHES
for sha in $(grep -o '"[0-9a-f]\{64\}"' "$here/LP2/Ptx/Hashes.lean" | tr -d '"' | sort -u); do
  if ! grep -q "$sha" "$ptx/certified/HASHES"; then say "sha $sha in Stems.lean not in certified/HASHES"; fail=1; fi
done

[ "$fail" = 0 ] && say "ok"
exit "$fail"
