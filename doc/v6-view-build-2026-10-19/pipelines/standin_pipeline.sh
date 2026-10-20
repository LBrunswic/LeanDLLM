#!/bin/bash
# WP-A: the v6a stand-in view (option C), then its five-slice split assignment. One heavy job at a time,
# capped at 40 GB, CPUs 12-31, no GPU. Record: doc/v6-view-build-2026-10-19.md §1-§2.
set -u
cd /home/maxbrain/LeanDLLM-v6-wp-a-view
W=/data/scmd/scratch/v6/view; L=$W/logs; R=/data/scmd-bench/releases/v6a-59a84fd0825ec6e1
CS=config/views/v6a-ml-standin.toml; VS=$W/v6a-ml-standin
S="systemd-run --user --scope -q -p MemoryMax=40G nice -n 10 ionice -c2 -n7 taskset -c 12-31 env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
git rev-parse HEAD > $L/standin.head; git status --short >> $L/standin.head
log() { echo "$1 rc $2 $(date -u +%FT%TZ)" >> $L/pipeline.log; }
step() { local n=$1; shift; echo "$n start $(date -u +%FT%TZ)" >> $L/pipeline.log; $S /usr/bin/time -v -o $L/$n.time $P -m scmd.data.view.cli2 "$@" > $L/$n.log 2>&1; local rc=$?; log $n $rc; return $rc; }
rm -rf $VS
step build-standin build --spec $CS --database $R --out $VS --every 20000 || exit 1
step splits-standin splits --spec $CS --view $VS --carry-view /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3 || exit 1
step term-symbols term-symbols --view $VS --out $W/o1/term_streams.jsonl || exit 1
echo "standin pipeline done $(date -u +%FT%TZ)" >> $L/pipeline.log
