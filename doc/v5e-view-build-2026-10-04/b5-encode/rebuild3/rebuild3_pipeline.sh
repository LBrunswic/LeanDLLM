#!/bin/bash
# The encode-stage view of build 5 rebuilt on the rulings of 2026-10-05 (per-scope binders, bare names, served after_colon, definitional_share) (Lt 1,024, Ly 512, Lp 256,
# proof_eos), then its [S43e] measurements. cst2k's fitted artifact is unchanged. One heavy job at a time.
set -u
cd /home/maxbrain/LeanDLLM-v5e-view
W=/data/scmd/scratch/v5e/view; L=$W/logs/b5-o1/rebuild3; R=/data/scmd/scratch/v5e/ml/release-b5
CE=config/views/v5e-mathlibonly-b5-cst2k-encode.toml; V=$W/v5e-ml-b5; VE=$W/v5e-ml-b5-cst2k-encode3
mkdir -p $L
S="systemd-run --user --scope -q -p MemoryMax=24G nice -n 10 ionice -c2 -n7 env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
git rev-parse HEAD > $L/head; git status --short >> $L/head
log() { echo "$1 rc $2 $(date -u +%FT%TZ)" >> $L/pipeline.log; }
step() { local n=$1; shift; $S /usr/bin/time -v -o $L/$n.time $P -m scmd.data.view.cli2 "$@" > $L/$n.log 2>&1; local rc=$?; log $n $rc; return $rc; }
rm -rf $VE
step build-encode build --spec $CE --database $R --out $VE || exit 1
step splits-encode splits --spec $CE --view $VE --reuse $V/splits.json || exit 1
step cores-encode cores --view $VE --out config/views/cores || exit 1
step audit-encode audit --spec $CE --view $VE --database $R --rows 20000 --opaque /data/scmd/scratch/v5e/ml/opaque-b5/OPAQUE.jsonl
step probes-encode probes --spec $CE --view $VE --rows 20000 --h-rows 5000
$S /usr/bin/time -v -o $L/shape.time $P doc/v5e-view-build-2026-10-04/b5-encode/shape.py $VE $CE > $L/shape.json 2> $L/shape.log; log shape $?
step oracle oracle --spec $CE --view $VE --database $R --jobs 2 --cap-gb 8 --heavy-cap-gb 12 --slice-cap-gb 20
echo "rebuild pipeline done $(date -u +%FT%TZ)" >> $L/pipeline.log
