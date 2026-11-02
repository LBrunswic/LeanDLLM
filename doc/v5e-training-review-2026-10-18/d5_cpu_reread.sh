#!/usr/bin/env bash
# D5 — the two none_deep epoch-16 checkpoints through the stop-clause reader on the CPU, all 1,000 rows.
cd /home/maxbrain/LeanDLLM-s43h-draw || exit 1
export PYTHONNOUSERSITE=1 SCMD_HOST=node1 PYTHONPATH=$PWD OMP_NUM_THREADS=8
EV=/home/maxbrain/LeanDLLM/.claude/worktrees/bridge-cse_01B7J6HHAbYwvZk5u9LiywnE/doc/v5e-training-review-2026-10-18
PY=/home/maxbrain/miniconda3/envs/scmd-t211/bin/python
for s in 1 2; do
  echo "$(date -u +%FT%TZ) cpu reread s$s"
  nice -n 10 $PY -m scmd.eval.cli v5e-ptr --config configs/pilot40m-v5e-nonedeep.toml --set seed=$s \
    --population tests/fixtures/eval_populations_v5e.json --run s43h-nonedeep-s$s --step 40368 --device cpu --threads 8 \
    --out $EV/d5/none_deep.seed$s.ptr.cpu.json 2>&1 | grep -v "W10\|_dynamo\|UserWarning\|warnings.warn\|detach" | tail -1
done
echo "$(date -u +%FT%TZ) DONE-D5CPU"
