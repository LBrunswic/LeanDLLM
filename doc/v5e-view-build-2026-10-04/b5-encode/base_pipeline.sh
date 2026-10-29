#!/bin/bash
# cst2k's base (with its term entry, O1) over build 5: build -> splits (the stand-in view's) -> fit text.
set -u
cd /home/maxbrain/LeanDLLM-v5e-view
W=/data/scmd/scratch/v5e/view; L=$W/logs/b5-o1; R=/data/scmd/scratch/v5e/ml/release-b5
CC=config/views/v5e-mathlibonly-b5-cst2k.toml; V=$W/v5e-ml-b5; VC=$W/v5e-ml-b5-cst2k-o1
S="systemd-run --user --scope -q -p MemoryMax=24G nice -n 10 ionice -c2 -n7 env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 RAYON_NUM_THREADS=4 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
git rev-parse HEAD > $L/base.head; git status --short >> $L/base.head
step() { local n=$1; shift; $S /usr/bin/time -v -o $L/$n.time $P -m scmd.data.view.cli2 "$@" > $L/$n.log 2>&1; local rc=$?; echo "$n rc $rc $(date -u +%FT%TZ)" >> $L/pipeline.log; return $rc; }
rm -rf $VC
step build-base build --spec $CC --database $R --out $VC && \
step splits-base splits --spec $CC --view $VC --reuse $V/splits.json && \
step fit-text fit-text --spec $CC --view $VC --out $W/fit-b5-o1/fit_text.txt
echo "base pipeline done $(date -u +%FT%TZ)" >> $L/pipeline.log
