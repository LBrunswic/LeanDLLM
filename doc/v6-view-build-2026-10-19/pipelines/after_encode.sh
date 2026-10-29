#!/bin/bash
# WP-A: the cst2k_v6 `measure` re-run after the encode pipeline (its first run was OOM-killed at the
# 40 GB scope cap with 8 workers at 1h47m, 02:15:53Z, in the proofs phase); 4 workers, a 48 GB cap (coordinator).
set -u
cd /home/maxbrain/LeanDLLM-v6-wp-a-view
W=/data/scmd/scratch/v6/view; L=$W/logs; R=/data/scmd-bench/releases/v6a-59a84fd0825ec6e1; E=/data/scmd/tok/cst2k_v6
ART=scmd/tok/artifacts/cst2k_v6; FT=$W/fit/fit_text.txt; VS=$W/v6a-ml-standin
S="systemd-run --user --scope -q -p MemoryMax=48G nice -n 10 ionice -c2 -n7 taskset -c 12-31 env OMP_NUM_THREADS=4 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
until grep -qE "chain2 done|chain2: encode failed" $L/pipeline.log; do sleep 120; done
mv $L/measure.log $L/measure-oom-8workers.log 2>/dev/null; mv $L/measure.time $L/measure-oom-8workers.time 2>/dev/null
echo "measure (4 workers) start $(date -u +%FT%TZ)" >> $L/pipeline.log
$S /usr/bin/time -v -o $L/measure.time $P tools/measure/cst2k_release.py measure --db $R --artifact $ART --census $E/census --fit-text $FT --out $E/measure --workers 4 --term-streams $E/term_streams.jsonl --view-splits $VS/splits.json > $L/measure.log 2>&1; rc=$?
echo "measure rc $rc $(date -u +%FT%TZ)" >> $L/pipeline.log
