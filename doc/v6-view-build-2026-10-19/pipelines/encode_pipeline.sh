#!/bin/bash
# WP-A: the encode-stage v6 view with the FITTED cst2k_v6, then its splits (--reuse), the ambient500 core,
# the population fixture, audit / probes / shape. One heavy job at a time, 40 GB, CPUs 12-31, no GPU.
# Record: doc/v6-view-build-2026-10-19.md §5-§6. Needs refit_pipeline.sh (the fitted artifact).
set -u
cd /home/maxbrain/LeanDLLM-v6-wp-a-view
W=/data/scmd/scratch/v6/view; L=$W/logs; R=/data/scmd-bench/releases/v6a-59a84fd0825ec6e1
VS=$W/v6a-ml-standin; CE=config/views/v6a-ml-cst2k-encode.toml; VE=$W/v6a-ml-cst2k-encode
CORES=$W/cores
S="systemd-run --user --scope -q -p MemoryMax=40G nice -n 10 ionice -c2 -n7 taskset -c 12-31 env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
git rev-parse HEAD > $L/encode.head; git status --short >> $L/encode.head
log() { echo "$1 rc $2 $(date -u +%FT%TZ)" >> $L/pipeline.log; }
# any rc != 0 STOPS the chain here and says so (02:15Z: `measure` was OOM-killed, rc 143, and the
# pipeline read "done" because its measurement steps carried no `|| exit 1`)
run() { local n=$1; shift; echo "$n start $(date -u +%FT%TZ)" >> $L/pipeline.log; $S /usr/bin/time -v -o $L/$n.time "$@" > $L/$n.log 2>&1; local rc=$?; log $n $rc; if [ $rc -ne 0 ]; then echo "chain STOPPED at $n (rc $rc) $(date -u +%FT%TZ)" >> $L/pipeline.log; exit $rc; fi; return 0; }
# MEMORY GUARD (coordinator, 16:34Z): the encode stage is estimated 25-35 GB under its 40 GB cap and
# another build has grown on node1; wait until >= 45 GB is available, and log how long that took.
t0=$(date -u +%s); echo "encode memory guard start $(date -u +%FT%TZ) available=$(free -g | awk '/^Mem:/{print $7}')G" >> $L/pipeline.log
until [ "$(free -g | awk '/^Mem:/{print $7}')" -ge 45 ]; do sleep 60; done
echo "encode memory guard passed $(date -u +%FT%TZ) available=$(free -g | awk '/^Mem:/{print $7}')G waited=$(( $(date -u +%s) - t0 ))s" >> $L/pipeline.log
rm -rf $VE
run build-encode $P -m scmd.data.view.cli2 build --spec $CE --database $R --out $VE --every 20000 || exit 1
run splits-encode $P -m scmd.data.view.cli2 splits --spec $CE --view $VE --reuse $VS/splits.json --admit-missing-as-train --population-fixture $W/eval_populations_v6.json || exit 1
mkdir -p $CORES; cp config/views/cores/none.json $CORES/ 2>/dev/null
run cores-encode $P -m scmd.data.view.cli2 cores --view $VE --recipe ambient500 --database $R --out $CORES || exit 1
cp $CORES/ambient500.json config/views/cores/ambient500.json
[ -e /data/scmd/shards/corpus_v6_ml_view ] || ln -s $VE /data/scmd/shards/corpus_v6_ml_view
run audit-encode $P -m scmd.data.view.cli2 audit --spec $CE --view $VE --database $R --rows 20000 --cores $CORES
run probes-encode $P -m scmd.data.view.cli2 probes --spec $CE --view $VE --rows 20000 --h-rows 5000 --cores $CORES
$S /usr/bin/time -v -o $L/shape-encode.time $P doc/v6-view-build-2026-10-19/shape_v6.py $VE $CE $CORES ambient500,none 2048 > $L/shape-encode.json 2> $L/shape-encode.log; log shape-encode $?
echo "encode pipeline done $(date -u +%FT%TZ)" >> $L/pipeline.log
