#!/bin/bash
# The rest of a Phase B release's pipeline, after the stand-in build, splits, cores and audit
# (measure_phaseb.sh's first four steps): the stand-in probes and term symbols, then cst2k's base
# build (companions opened by a line break), its split taken from the stand-in view, its fit text;
# then the measure-tier view tests and the unit+cpu suite. One heavy job at a time.
#   measure_phaseb_part2.sh <tag> <release dir> <stand-in spec> <cst2k spec>
set -u
TAG=$1; R=$2; C=$3; CC=$4
cd /home/maxbrain/LeanDLLM-v5e-view
W=/data/scmd/scratch/v5e/view
V=$W/v5e-ml-$TAG; VC=$W/v5e-ml-$TAG-cst2k; L=$W/logs/$TAG; CORES=$W/cores-$TAG
mkdir -p $L $W/fit-$TAG $W/o1-$TAG
S="systemd-run --user --scope -q -p MemoryMax=16G nice -n 10 ionice -c2 -n7 env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 RAYON_NUM_THREADS=4 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
M="-m scmd.data.view.cli2"
git rev-parse HEAD > $L/head-part2; git status --short >> $L/head-part2
step() {  # step <name> <args...>
  local n=$1; shift
  $S /usr/bin/time -v -o $L/$n.time $P $M "$@" > $L/$n.log 2>&1
  local rc=$?
  echo "$n rc $rc $(date -u +%FT%TZ)" >> $L/pipeline.log
  return $rc
}
step probes probes --spec $C --view $V --rows 20000 --h-rows 5000 --cores $CORES
step term-symbols term-symbols --view $V --out $W/o1-$TAG/term_streams.jsonl
rm -rf $VC
step build-cst2k build --spec $CC --database $R --out $VC && \
step splits-cst2k splits --spec $CC --view $VC --reuse $V/splits.json && \
step fit-text fit-text --spec $CC --view $VC --out $W/fit-$TAG/fit_text.txt
$S SCMD_TIERS=measure $P -m pytest -p no:cacheprovider -q tests/unit/test_view_build2_release.py \
   tests/unit/test_vendor_scmdb_reader.py > $L/measure_tier.log 2>&1
echo "measure-tier rc $? $(date -u +%FT%TZ)" >> $L/pipeline.log
$S SCMD_TIERS=unit,cpu $P -m pytest -p no:cacheprovider -q > $L/suite_unit_cpu.log 2>&1
echo "suite rc $? $(date -u +%FT%TZ)" >> $L/pipeline.log
echo "pipeline done $(date -u +%FT%TZ)" >> $L/pipeline.log
