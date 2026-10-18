#!/usr/bin/env bash
# D4 — the length-matched training-row population through the same probe; waits for run_probes.sh to finish.
set -u
EV=/home/maxbrain/LeanDLLM/.claude/worktrees/bridge-cse_01B7J6HHAbYwvZk5u9LiywnE/doc/v5e-training-review-2026-10-18
while pgrep -f "run_probes.sh" >/dev/null; do sleep 60; done
cd /home/maxbrain/LeanDLLM-s43h-draw || exit 1
export PYTHONNOUSERSITE=1 SCMD_HOST=node1 CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
PY=/home/maxbrain/miniconda3/envs/scmd-t211/bin/python
flt(){ grep -v "W10\|_dynamo\|UserWarning\|warnings.warn"; }
echo "$(date -u +%FT%TZ) D4 none s1 train1000lm"
$PY $EV/v5e_loss_probe.py --config configs/pilot40m-v5e-none.toml --set seed=1 --run s43f-none-s1 \
   --population $EV/d4/train1000lm.base.json --rows train --epochs 10,25,40,50,100 --draws 1 --ablate \
   --out $EV/d1/none.s1.train1000lm.ablate.json 2>&1 | flt | tail -8
echo "$(date -u +%FT%TZ) D4 nonedeep s1 train1000lm"
$PY $EV/v5e_loss_probe.py --config configs/pilot40m-v5e-nonedeep.toml --set seed=1 --run s43h-nonedeep-s1 \
   --population $EV/d4/train1000lm.deep.json --rows train --epochs 10,40 --draws 1 \
   --out $EV/d1/nonedeep.s1.train1000lmdeep.json 2>&1 | flt | tail -4
echo "$(date -u +%FT%TZ) DONE-D4"
