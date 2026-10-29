#!/bin/bash
# cst2k's fit on the base view's fit text, its certification, then the encode-stage view of build 5 and
# its [S43e] measurements. One heavy job at a time, each capped at 24 GB, no GPU.
set -u
cd /home/maxbrain/LeanDLLM-v5e-view
W=/data/scmd/scratch/v5e/view; L=$W/logs/b5-o1; R=/data/scmd/scratch/v5e/ml/release-b5; E=/data/scmd/tok/cst2k_v2
CE=config/views/v5e-mathlibonly-b5-cst2k-encode.toml; V=$W/v5e-ml-b5; VB=$W/v5e-ml-b5-cst2k-o1; VE=$W/v5e-ml-b5-cst2k-encode
FT=$W/fit-b5-o1/fit_text.txt
S="systemd-run --user --scope -q -p MemoryMax=24G nice -n 10 ionice -c2 -n7 env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 RAYON_NUM_THREADS=8 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
git rev-parse HEAD > $L/final.head; git status --short >> $L/final.head
log() { echo "$1 rc $2 $(date -u +%FT%TZ)" >> $L/pipeline.log; }
step() { local n=$1; shift; $S /usr/bin/time -v -o $L/$n.time $P -m scmd.data.view.cli2 "$@" > $L/$n.log 2>&1; local rc=$?; log $n $rc; return $rc; }
# 1. the term streams of the base view (the measure's term texts), then the fit
step term-symbols-base term-symbols --view $VB --out $E/term_streams.jsonl || exit 1
rm -rf $E/fitted
$S /usr/bin/time -v -o $L/fit.time $P -m scmd.tok.cst.fit --fit-text $FT --base scmd/tok/artifacts/cst2k --out $E/fitted > $L/fit.log 2>&1; rc=$?; log fit $rc; [ $rc = 0 ] || exit 1
for f in CARD.json symbols.json tokens.json tokenizer.json; do cp $E/fitted/$f scmd/tok/artifacts/cst2k/$f; done
# 2. the certification over every text of the release and every term stream
$S /usr/bin/time -v -o $L/measure.time $P tools/measure/cst2k_release.py measure --db $R --artifact scmd/tok/artifacts/cst2k --census $E/census --fit-text $FT --out $E/measure --workers 8 --term-streams $E/term_streams.jsonl --view-splits $V/splits.json > $L/measure.log 2>&1; log measure $?
# 3. the encode-stage view
rm -rf $VE
step build-encode build --spec $CE --database $R --out $VE || exit 1
step splits-encode splits --spec $CE --view $VE --reuse $V/splits.json || exit 1
step cores-encode cores --view $VE --out config/views/cores || exit 1
step audit-encode audit --spec $CE --view $VE --database $R --rows 20000
step probes-encode probes --spec $CE --view $VE --rows 20000 --h-rows 5000
$S /usr/bin/time -v -o $L/shape.time $P doc/v5e-view-build-2026-10-04/b5-encode/shape.py $VE $CE > $L/shape.json 2> $L/shape.log; log shape $?
echo "final pipeline done $(date -u +%FT%TZ)" >> $L/pipeline.log
