#!/usr/bin/env bash
# X-094 WP-X4: the self-hosted LeanHammer premise selector (hanwenzhu/lean-premise-server, CPU mode), one per
# Hammer tag, up / down / health. NOT A GATED MEASUREMENT.
#
#   bash tools/x094/premise_server.sh up     v4.34.0   # docker compose up -d, then wait until /retrieve answers
#   bash tools/x094/premise_server.sh health v4.33.0   # one /retrieve round trip; exit 0 iff it answers a list
#   bash tools/x094/premise_server.sh down   v4.34.0   # docker compose down (the index stays in ./data)
#
# The compose projects live in /home/maxbrain/nvme/x094/premise-server/<tag>/ (both containers on CPUs 16-31,
# memory-capped, the app published on 127.0.0.1 only; see that directory's docker-compose.yaml). The URL is the
# one the hammer profiles pin in `premiseSelection.apiBaseUrl` (scmd-bench corpora/x094/hammer-*-arm.json):
# v4.34.0 -> 127.0.0.1:8771 (v6b), v4.33.0 -> 127.0.0.1:8772 (v5e). `up` refuses to return 0 before a real
# retrieval answered, so a verify never starts against a server that would make every H-OPEN call fail.
set -uo pipefail
cmd=${1:?up|down|health}; tag=${2:?v4.34.0|v4.33.0}
root=${X094_PREMISE_ROOT:-/home/maxbrain/nvme/x094/premise-server}
case "$tag" in
  v4.34.0) port=8771 ;;
  v4.33.0) port=8772 ;;
  *) echo "premise_server: unknown tag $tag" >&2; exit 2 ;;
esac
dir="$root/$tag"
[ -f "$dir/docker-compose.yaml" ] || { echo "premise_server: no $dir/docker-compose.yaml" >&2; exit 2; }

health() {
  local out
  out=$(curl -s -m 60 -X POST "http://127.0.0.1:$port/retrieve" -H 'Content-Type: application/json' \
        --data '{"state": "⊢ ∀ (n : Nat), n + 0 = n", "k": 4}' 2>/dev/null) || return 1
  [[ "$out" == \[* ]]
}

case "$cmd" in
  up)
    (cd "$dir" && docker compose up -d) || exit 1
    t0=$(date +%s)
    until health; do
      if (( $(date +%s) - t0 > ${X094_PREMISE_WAIT_S:-1200} )); then
        echo "premise_server: $tag not healthy after ${X094_PREMISE_WAIT_S:-1200} s" >&2
        exit 1
      fi
      sleep 10
    done
    echo "premise_server: $tag healthy on 127.0.0.1:$port after $(( $(date +%s) - t0 )) s"
    ;;
  down)
    (cd "$dir" && docker compose down) ;;
  health)
    if health; then echo "premise_server: $tag healthy"; else echo "premise_server: $tag NOT healthy" >&2; exit 1; fi ;;
  *) echo "premise_server: up|down|health" >&2; exit 2 ;;
esac
