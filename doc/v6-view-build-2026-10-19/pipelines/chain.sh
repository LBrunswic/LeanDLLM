#!/bin/bash
# WP-A: run the whole build plan unattended after the stand-in pipeline (already running when this
# starts): stand-in geometry (base symbols) -> refit -> encode. Each stage's own log says why it stopped.
set -u
W=/data/scmd/scratch/v6/view; L=$W/logs; R=/data/scmd-bench/releases/v6a-59a84fd0825ec6e1
cd /home/maxbrain/LeanDLLM-v6-wp-a-view
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
S="systemd-run --user --scope -q -p MemoryMax=40G nice -n 10 ionice -c2 -n7 taskset -c 12-31 env OMP_NUM_THREADS=4 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
log() { echo "$1 rc $2 $(date -u +%FT%TZ)" >> $L/pipeline.log; }
until grep -q "standin pipeline done" $L/pipeline.log 2>/dev/null; do
  if grep -qE "^(build-standin|splits-standin|term-symbols) rc [1-9]" $L/pipeline.log 2>/dev/null; then echo "chain: stand-in stage failed" >> $L/pipeline.log; exit 1; fi
  sleep 60
done
# the stand-in's own measurements: the ambient500 list and the shape (base-symbol lengths) under the shown core
mkdir -p $W/cores-standin; cp config/views/cores/none.json $W/cores-standin/
$S /usr/bin/time -v -o $L/cores-standin.time $P -m scmd.data.view.cli2 cores --view $W/v6a-ml-standin --recipe ambient500 --database $R --out $W/cores-standin > $L/cores-standin.log 2>&1; log cores-standin $?
$S /usr/bin/time -v -o $L/shape-standin.time $P doc/v6-view-build-2026-10-19/shape_v6.py $W/v6a-ml-standin config/views/v6a-ml-standin.toml $W/cores-standin ambient500,none 2048 > $L/shape-standin.json 2> $L/shape-standin.log; log shape-standin $?
$S /usr/bin/time -v -o $L/tally-standin.time $P doc/v6-view-build-2026-10-19/tally.py $W/v6a-ml-standin > $L/tally-standin.json 2> $L/tally-standin.log; log tally-standin $?
$W/refit_pipeline.sh || { echo "chain: refit failed" >> $L/pipeline.log; exit 1; }
$W/encode_pipeline.sh || { echo "chain: encode failed" >> $L/pipeline.log; exit 1; }
echo "chain done $(date -u +%FT%TZ)" >> $L/pipeline.log
