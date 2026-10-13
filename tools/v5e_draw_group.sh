#!/usr/bin/env bash
# [S43f] / [S43h] one DRAW GROUP: a stage's arms of one seed at one checkpoint epoch, on THIS card.
# `--stage S43h` draws the three [S43h] arms (none's draws are [S43f]'s, linked into the campaign, and
# are NOT redrawn) into $data_root/data/s43h_v1, from runs s43h-<cfg>-s<seed>, at batch 32 by default.
#
# THE GROUP IS THE UNIT (gates.toml [S43f] `draw_hosts`, amended 2026-10-07): the decision rule pairs
# each arm with `none` at the same seed, so a seed's three arms at an epoch are drawn on one card and
# every pairing is card-internal (GAP-M7-008). `v5e-score`'s `eval.s43f_draw_host` refuses a group
# whose draws span cards.
#
#   tools/v5e_draw_group.sh <epoch> <seed> [--n 160] [--campaign DIR] [--release DIR] [--python PY]
#                           [-- extra v5e-draw args, e.g. --limit 2]
#
# n defaults to [S43f]'s count for the epoch: 160 at the last epoch (pass@128), 64 at 16 and 50.
# Each job is write-once: an existing <campaign>/draws/<arm>/seed<s>/epoch<E>/draws.jsonl is skipped.
# The checkpoints must be on this host under $data_root/runs/s43f-<arm>-s<seed>/ckpt.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
E="$1"; S="$2"; shift 2
N=""; CAMP=""; REL=""; PY="${PYTHON:-python}"; EXTRA=(); STAGE="S43f"; BATCH="32"
while [ $# -gt 0 ]; do case "$1" in
  --n) N="$2"; shift 2;; --campaign) CAMP="$2"; shift 2;; --release) REL="$2"; shift 2;;
  --python) PY="$2"; shift 2;; --stage) STAGE="$2"; shift 2;; --batch) BATCH="$2"; shift 2;;
  --) shift; EXTRA=("$@"); break;; *) echo "unknown $1" >&2; exit 2;; esac; done
case "$STAGE" in
  S43f) ARMS=("none none" "leancore lean_core" "top100 top100"); PREFIX=s43f; DEFCAMP=s43f_v1;;
  S43h) ARMS=("leancore-shown lean_core_shown" "init-shown init_shown" "nonedeep none_deep"); PREFIX=s43h
        DEFCAMP=s43h_v1;;
  *) echo "--stage S43f or S43h" >&2; exit 2;;
esac
DATA=$(PYTHONNOUSERSITE=1 "$PY" -c "from scmd.common.paths import load_host_config as l; print(l().data_root)")
CAMP="${CAMP:-$DATA/data/$DEFCAMP}"
REL="${REL:-$DATA/scratch/v5e/ml/release-b5}"
[ -n "$N" ] || { [ "$E" = 100 ] && N=160 || N=64; }
STEP=$((E * 2523))
for spec in "${ARMS[@]}"; do
  set -- $spec; cfg=$1; arm=$2
  out="$CAMP/draws/$arm/seed$S/epoch$E"
  if [ -f "$out/draws.jsonl" ]; then echo "skip $out (exists)"; continue; fi
  echo "$(date -u +%FT%TZ) draw $arm seed $S epoch $E (step $STEP) n=$N -> $out"
  PYTHONNOUSERSITE=1 "$PY" -m scmd.eval.cli v5e-draw --config "configs/pilot40m-v5e-$cfg.toml" --set "seed=$S" \
      --population tests/fixtures/eval_populations_v5e.json --run "$PREFIX-$cfg-s$S" --step "$STEP" \
      --release "$REL" --n "$N" --batch "$BATCH" --stage "$STAGE" --device cuda --out "$out" "${EXTRA[@]}" \
      2>&1 | grep -v "W10\|_dynamo" | tail -3
done
