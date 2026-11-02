#!/usr/bin/env bash
# D4 proper — the length-matched seen rows in SHUFFLED order (canvases like val1000's), 4-draw design; and the
# bin-ordered file at the same design for the order-dependence row. Waits for the other drivers.
set -u
EV=/home/maxbrain/LeanDLLM/.claude/worktrees/bridge-cse_01B7J6HHAbYwvZk5u9LiywnE/doc/v5e-training-review-2026-10-18
while pgrep -f "run_probes_4draws.sh|run_probes_d4.sh|run_probes.sh|run_probes_d5b.sh" >/dev/null; do sleep 60; done
cd /home/maxbrain/LeanDLLM-s43h-draw || exit 1
export PYTHONNOUSERSITE=1 SCMD_HOST=node1 CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
PY=/home/maxbrain/miniconda3/envs/scmd-t211/bin/python
flt(){ grep -v "W10\|_dynamo\|UserWarning\|warnings.warn"; }
echo "$(date -u +%FT%TZ) lmshuf none s1 4 draws"
$PY $EV/v5e_loss_probe.py --config configs/pilot40m-v5e-none.toml --set seed=1 --run s43f-none-s1 \
   --population $EV/d4/train1000lm.shuf.base.json --rows train --epochs 10,50,100 --draws 4 --out $EV/d1/none.s1.train1000lmshuf.4draws.json 2>&1 | flt | tail -3
echo "$(date -u +%FT%TZ) lmshuf none s1 1 draw ablate at 100"
$PY $EV/v5e_loss_probe.py --config configs/pilot40m-v5e-none.toml --set seed=1 --run s43f-none-s1 \
   --population $EV/d4/train1000lm.shuf.base.json --rows train --epochs 100 --draws 1 --ablate --out $EV/d1/none.s1.train1000lmshuf.ablate.json 2>&1 | flt | tail -1
echo "$(date -u +%FT%TZ) DONE-LMSHUF"
