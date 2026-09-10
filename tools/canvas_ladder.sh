#!/usr/bin/env bash
# THE DECODER-CANVAS LADDER — five arms at equal compute, ranked on CONTENT-ONLY held-out loss.
#
#     bash tools/canvas_ladder.sh [STEPS]        # default 5276, the fleet's `arch` batch budget
#
# NOT A GATED MEASUREMENT and structurally unable to become one: every arm is `--tier pilot40m` on
# corpus_v2 with a canvas no shipped config declares, and the scorer writes no `measurements.json`.
# A ladder RANKS canvases against each other. `doc/canvas-ladder-2026-09-10.md` pre-registers the
# arms, the metric and the reading rule; read it before reading any number this produces.
#
# WHY A SCRIPT AND NOT `tools/sweep.py`: that driver forces `--tier micro`, which node1's host file
# does not allow (the search tier is the fleet's, where `gpu24` is refused). This ladder has to run
# at the PILOT tier, on the card whose geometry the corpus_v5 decision is about.
#
# THE POPULATION IS IDENTICAL ACROSS ARMS AND THE CANVAS IS NOT. `data.max_proof_tokens = 96` on
# every arm — 160,038 rows of corpus_v2's three-way train-side intersection — because arms filtered
# by their own canvas would train on four different corpora and the ladder would measure the corpus.
# `c384s1` is the SEED CONTROL: the pilot tier's seed-noise floor has never been measured, and
# without it no ranking here is readable (the `arch` batch's lesson, bought at micro).
set -uo pipefail
cd "$(dirname "$0")/.."
STEPS="${1:-5276}"
CAP=96
N=160038
OUT=/data/scmd/data/canvas_ladder
LOGS=/data/scmd/logs/canvas-ladder
mkdir -p "$OUT" "$LOGS"

# arm:tier:seed
ARMS=(
  "c384:pilot:0"        # the control — today's geometry
  "c384s1:pilot:1"      # the seed floor, same geometry
  "c192:pilot_c192:0"
  "c128:pilot_c128:0"
  "c96:pilot_c96:0"
)

for spec in "${ARMS[@]}"; do
  IFS=: read -r arm tier seed <<< "$spec"
  idf="$OUT/$arm.runid"
  if [[ -s "$idf" ]] && [[ -s "$OUT/$arm.json" ]]; then
    echo "== $arm already scored, skipping"; continue
  fi
  echo "== $arm  tier=$tier seed=$seed steps=$STEPS  $(date -u +%FT%TZ)"
  python -m scmd.train.run --config configs/pilot40m-canvas.toml --steps "$STEPS" \
      --set "data.max_proof_tokens=$CAP" --set "data.n_examples=$N" \
      --set "run.model_tier=$tier" --set "optim.schedule_total_steps=$STEPS" \
      --set "seed=$seed" --run-id-file "$idf" >>"$LOGS/$arm.train.log" 2>&1
  rc=$?
  if (( rc != 0 )); then echo "!! $arm training exited $rc — see $LOGS/$arm.train.log"; continue; fi
  # SCORED ON THE SAME POPULATION AS IT TRAINED ON, and on CONTENT positions only: a canvas that
  # does not exist cannot be scored on, and the `<pad>` tail is 91% of the positions and 1.2% of
  # the loss mass, so ranking on the mixture would rank a task the model solved in epoch 1.
  python tools/measure/pad_share.py --run "$(cat "$idf")" \
      --config configs/pilot40m-canvas.toml \
      --set "data.max_proof_tokens=$CAP" --set "data.n_examples=$N" \
      --set "run.model_tier=$tier" --set "seed=$seed" \
      --draws 4 --limit 2000 --out "$OUT/$arm.json" >>"$LOGS/$arm.score.log" 2>&1
  rc=$?
  (( rc == 0 )) || echo "!! $arm scoring exited $rc — see $LOGS/$arm.score.log"
done

echo; echo "== ladder =="
python - <<'PY'
import json, pathlib
out = pathlib.Path("/data/scmd/data/canvas_ladder")
rows = []
for arm in ("c384", "c384s1", "c192", "c128", "c96"):
    p = out / f"{arm}.json"
    if p.is_file():
        d = json.loads(p.read_text())
        rows.append((arm, d["canvas_ly"], d["overall"]))
print(f"{'arm':8}{'ly':>5}{'content':>12}{'mixture':>12}{'tail':>11}{'pos_tail':>10}")
for arm, ly, o in rows:
    print(f"{arm:8}{ly:>5}{o['loss_content']:>12.6f}{o['loss']:>12.6f}"
          f"{o['loss_tail']:>11.6f}{100*o['pos_frac_tail']:>9.2f}%")
if len(rows) >= 2 and rows[0][0] == "c384" and rows[1][0] == "c384s1":
    floor = abs(rows[0][2]["loss_content"] - rows[1][2]["loss_content"])
    print(f"\nseed floor (c384 vs c384s1, content): {floor:.6f} — "
          "a difference below this is not read as a difference")
PY
