#!/usr/bin/env bash
# D5b — is the equal 2,238 a coincidence? The same reader on the first 500 and 999 population rows, both seeds.
set -u
EV=/home/maxbrain/LeanDLLM/.claude/worktrees/bridge-cse_01B7J6HHAbYwvZk5u9LiywnE/doc/v5e-training-review-2026-10-18
while pgrep -f "run_probes_4draws.sh|run_probes_d4.sh|run_probes.sh" >/dev/null; do sleep 60; done
cd /home/maxbrain/LeanDLLM-s43h-draw || exit 1
export PYTHONNOUSERSITE=1 SCMD_HOST=node1 CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
PY=/home/maxbrain/miniconda3/envs/scmd-t211/bin/python
for n in 500 999; do for s in 1 2; do
  echo "$(date -u +%FT%TZ) D5b limit $n seed $s"
  $PY -m scmd.eval.cli v5e-ptr --config configs/pilot40m-v5e-nonedeep.toml --set seed=$s --population tests/fixtures/eval_populations_v5e.json \
     --run s43h-nonedeep-s$s --step 40368 --device cuda --limit $n --out $EV/d5/none_deep.seed$s.ptr.limit$n.json 2>&1 | grep -v "W10\|_dynamo\|UserWarning\|warnings.warn\|detach" | tail -1 | cut -c1-100
done; done
echo "$(date -u +%FT%TZ) DONE-D5B"
