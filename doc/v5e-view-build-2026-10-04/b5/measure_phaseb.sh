#!/bin/bash
# The v5e view of a Phase B release, end to end; one heavy job at a time.
#   measure_phaseb.sh <tag> <release dir> <stand-in spec> <cst2k spec>
# stand-in: build -> splits -> cores (scratch) -> audit -> cst2k: build -> splits (reused) -> fit text
# -> stand-in: probes -> term symbols. Each step's rc goes to $L/pipeline.log.
set -u
TAG=$1; R=$2; C=$3; CC=$4
cd /home/maxbrain/LeanDLLM-v5e-view
W=/data/scmd/scratch/v5e/view
V=$W/v5e-ml-$TAG; VC=$W/v5e-ml-$TAG-cst2k; L=$W/logs/$TAG; CORES=$W/cores-$TAG
mkdir -p $L $CORES $W/fit-$TAG $W/o1-$TAG
S="systemd-run --user --scope -q -p MemoryMax=16G nice -n 10 ionice -c2 -n7 env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 RAYON_NUM_THREADS=4 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
M="-m scmd.data.view.cli2"
git rev-parse HEAD > $L/head; git status --short >> $L/head
step() {  # step <name> <args...>
  local n=$1; shift
  $S /usr/bin/time -v -o $L/$n.time $P $M "$@" > $L/$n.log 2>&1
  local rc=$?
  echo "$n rc $rc $(date -u +%FT%TZ)" >> $L/pipeline.log
  return $rc
}
rm -rf $V
step build build --spec $C --database $R --out $V || exit 1
step splits splits --spec $C --view $V || exit 1
step cores cores --view $V --out $CORES || exit 1
step audit audit --spec $C --view $V --database $R --rows 20000 --cores $CORES
rm -rf $VC
step build-cst2k build --spec $CC --database $R --out $VC && \
step splits-cst2k splits --spec $CC --view $VC --reuse $V/splits.json && \
step fit-text fit-text --spec $CC --view $VC --out $W/fit-$TAG/fit_text.txt
step probes probes --spec $C --view $V --rows 20000 --h-rows 5000 --cores $CORES
step term-symbols term-symbols --view $V --out $W/o1-$TAG/term_streams.jsonl
echo "pipeline done $(date -u +%FT%TZ)" >> $L/pipeline.log
