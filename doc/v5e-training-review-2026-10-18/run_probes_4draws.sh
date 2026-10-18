#!/usr/bin/env bash
# Third driver — the seen/unseen comparison at the held-out script's own 4-draw design (the 1-draw passes carry
# ~5-7% draw-to-draw noise on the level). Waits for run_probes_d4.sh.
set -u
EV=/home/maxbrain/LeanDLLM/.claude/worktrees/bridge-cse_01B7J6HHAbYwvZk5u9LiywnE/doc/v5e-training-review-2026-10-18
while pgrep -f "run_probes_d4.sh|run_probes.sh" >/dev/null; do sleep 60; done
cd /home/maxbrain/LeanDLLM-s43h-draw || exit 1
export PYTHONNOUSERSITE=1 SCMD_HOST=node1 CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
PY=/home/maxbrain/miniconda3/envs/scmd-t211/bin/python
flt(){ grep -v "W10\|_dynamo\|UserWarning\|warnings.warn"; }
for spec in "val1000 /data/scmd/data/s43h_v1/val/val1000.base.json heldout" "train1000lm $EV/d4/train1000lm.base.json train" "train1000 /data/scmd/pm/orch-scratch/s43h-hl/train/train1000.base.json train"; do
  set -- $spec
  echo "$(date -u +%FT%TZ) 4draws none s1 $1"
  $PY $EV/v5e_loss_probe.py --config configs/pilot40m-v5e-none.toml --set seed=1 --run s43f-none-s1 \
     --population $2 --rows $3 --epochs 10,50,100 --draws 4 --out $EV/d1/none.s1.$1.4draws.json 2>&1 | flt | tail -4
done
echo "$(date -u +%FT%TZ) DONE-4DRAWS"
