#!/bin/bash
# WP-A: cst2k_v6 — census -> floors -> base (scmd/tok/artifacts/cst2k_v6) -> base view -> splits --reuse
# -> fit-text -> fit -> measure. One heavy job at a time, capped at 40 GB, CPUs 12-31, no GPU.
# Record: doc/v6-view-build-2026-10-19.md §3-§4. Needs the stand-in view and its splits (standin_pipeline.sh).
set -u
cd /home/maxbrain/LeanDLLM-v6-wp-a-view
W=/data/scmd/scratch/v6/view; L=$W/logs; R=/data/scmd-bench/releases/v6a-59a84fd0825ec6e1; E=/data/scmd/tok/cst2k_v6
TOK=/data/scmd/scratch/lead-scmd/keywords/v6a/tokens.json
VS=$W/v6a-ml-standin; CB=config/views/v6a-ml-cst2k.toml; VB=$W/v6a-ml-cst2k-base
ART=scmd/tok/artifacts/cst2k_v6; FT=$W/fit/fit_text.txt
S="systemd-run --user --scope -q -p MemoryMax=40G nice -n 10 ionice -c2 -n7 taskset -c 12-31 env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 RAYON_NUM_THREADS=8 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
git rev-parse HEAD > $L/refit.head; git status --short >> $L/refit.head
log() { echo "$1 rc $2 $(date -u +%FT%TZ)" >> $L/pipeline.log; }
# any rc != 0 STOPS the chain here and says so (02:15Z: `measure` was OOM-killed, rc 143, and the
# pipeline read "done" because its measurement steps carried no `|| exit 1`)
run() { local n=$1; shift; echo "$n start $(date -u +%FT%TZ)" >> $L/pipeline.log; $S /usr/bin/time -v -o $L/$n.time "$@" > $L/$n.log 2>&1; local rc=$?; log $n $rc; if [ $rc -ne 0 ]; then echo "chain STOPPED at $n (rc $rc) $(date -u +%FT%TZ)" >> $L/pipeline.log; exit $rc; fi; return 0; }
mkdir -p $E $W/fit
# census (rc 0 16:26Z), floors (rc 0 16:27Z) and base are DONE: the base was rebuilt by hand at word
# floor 20 (maintainer ruling 2026-10-19, option (a): 2,257 rows / 303 merges within V = 2,560) at
# 16:43Z; this pipeline resumes at the base view. The floor-10 base view (16:27-16:42Z) was stopped.
# build-base rc 0 (16:43-20:11Z); the pipeline resumes at the base view's splits: rows the stand-in
# de-duplicated are admitted train-side after the twin check (20:11Z failure, `restrict` "no side")
run splits-base $P -m scmd.data.view.cli2 splits --spec $CB --view $VB --reuse $VS/splits.json --admit-missing-as-train || exit 1
run fit-text $P -m scmd.data.view.cli2 fit-text --spec $CB --view $VB --out $FT --split "$(python3 -c 'import json;print(",".join(json.load(open("'$VS'/splits.json"))["splits"]))')" || exit 1
rm -rf $E/fitted
run fit $P -m scmd.tok.cst.fit --fit-text $FT --base $ART --out $E/fitted || exit 1
for f in CARD.json symbols.json tokens.json tokenizer.json; do cp $E/fitted/$f $ART/$f; done
run term-symbols-base $P -m scmd.data.view.cli2 term-symbols --view $VB --out $E/term_streams.jsonl || exit 1
run measure $P tools/measure/cst2k_release.py measure --db $R --artifact $ART --census $E/census --fit-text $FT --out $E/measure --workers 8 --term-streams $E/term_streams.jsonl --view-splits $VS/splits.json
echo "refit pipeline done $(date -u +%FT%TZ)" >> $L/pipeline.log
