#!/usr/bin/env bash
# Regenerates LP2/Ptx/Hashes.lean from ~/LeanPTX/certified/HASHES (see the python in the session log; kept for provenance).
echo "see LP2/Ptx/Hashes.lean header; regenerate with the awk below" >&2
awk '/\.ptx ptx sha256=/{split($1,a,".ptx"); match($0,/ptx sha256=([0-9a-f]+)/,p); match($0,/cubin sha256=([0-9a-f]+)/,c); printf "  (\"%s\", \"%s\", \"%s\"),\n", a[1], p[1], c[1]}' ~/LeanPTX/certified/HASHES
