#!/bin/bash
# WP-E2-data (X-083 phase 2; rulings R13-R15): A6's tokenizer `cst2k_v6dv` and A6's view, by the chain
# WP-A used for cst2k_v6 (refit_pipeline.sh, encode_pipeline.sh): census -> base -> base view -> splits
# -> fit text -> fit -> encode view -> splits -> |D| re-measure (R7) -> dv-dump. Every heavy step runs
# capped (40 GB, CPUs 12-31, nice 15, idle-class I/O, no GPU), one at a time, and STOPS the chain on any
# rc != 0. Outputs under /data/scmd/scratch/v6/dv/ (never under the WP-A view directory).
#
# GATE: nothing starts before WP-A's chain2 has finished on node1 ("chain2 done" in its pipeline.log)
# AND >= 45 GB are available. STEPS selects the steps to run (default: all), so the cheap head of the
# chain can run on its own:
#   REPO=<tree> STEPS="census base" doc/v6-view-build-2026-10-19/pipelines/dv_pipeline.sh  # ~25 min, ~13 GB
#   STEPS="build-base splits-base fit-text fit build-encode splits-encode capacity dump" …  # the rest
# Measured costs of the same steps for cst2k_v6 (doc/v6-view-build-2026-10-19.md): census 22:42 /
# 13.2 GB, base 0:22, base view 3:27 / 32.3 GB, fit text 3:53 / 50 GB on disk, fit 14:12 / 24.2 GB,
# encode view ~20 h (it is the step the integrator launches).
#
# REPO is REQUIRED and must contain b41c872, where `cst2k_release.py base` began stamping the
# release's corpus/format and `--tokens-made-by`; a tree without it (the original e2-data tree)
# stamps the artifact with v5e literals (WP-M V15-06).
set -u
REPO=${REPO:?"set REPO to the integrating tree (its HEAD must contain b41c872)"}
cd "$REPO" || exit 1
if ! git merge-base --is-ancestor b41c872 HEAD 2>/dev/null; then
  echo "dv_pipeline: REPO=$REPO does not contain b41c872: its cst2k_release.py stamps v5e provenance" >&2
  exit 1
fi
# the two scratch roots it writes or gates on; overridable only so its test can run hermetically
W=${DV_PIPELINE_VIEW_ROOT:-/data/scmd/scratch/v6/view}; DV=${DV_PIPELINE_DV_ROOT:-/data/scmd/scratch/v6/dv}; L=$DV/logs
R=/data/scmd-bench/releases/v6a-59a84fd0825ec6e1
TOK=/data/scmd/scratch/lead-scmd/keywords/v6a/tokens.json
# how $TOK was made (its run.log / run-min.sh beside it), stamped as the artifact's token_table.made_by
TOK_MADE_BY="scmd-probe tokens (scmd-bench v6a/builder 4ab6c3a), imports-min.txt (Mathlib + v6a FLT/NS modules), v4.34.0 293d5d0c"
VS=$W/v6a-ml-standin
ART=scmd/tok/artifacts/cst2k_v6dv; E=$DV/tok
CB=config/views/v6a-ml-cst2k-dv.toml; VB=$DV/v6a-ml-cst2k-dv-base
CE=config/views/v6a-ml-cst2k-dv-encode.toml; VE=$DV/v6a-ml-cst2k-dv-encode
FT=$DV/fit/fit_text.txt
STEPS=${STEPS:-"census base build-base splits-base fit-text fit build-encode splits-encode capacity dump"}
S="systemd-run --user --scope -q -p MemoryMax=40G nice -n 15 ionice -c2 -n7 taskset -c 12-31 env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 RAYON_NUM_THREADS=8 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P=/home/maxbrain/miniconda3/envs/scmd/bin/python
mkdir -p $L $E $DV/fit
git rev-parse HEAD > $L/dv-pipeline.head; git status --short >> $L/dv-pipeline.head
log() { echo "$1 rc $2 $(date -u +%FT%TZ)" >> $L/pipeline.log; }
want() { case " $STEPS " in *" $1 "*) return 0;; *) return 1;; esac; }
run() { local n=$1; shift; want $n || return 0; echo "$n start $(date -u +%FT%TZ)" >> $L/pipeline.log; $S /usr/bin/time -v -o $L/$n.time "$@" > $L/$n.log 2>&1; local rc=$?; log $n $rc; if [ $rc -ne 0 ]; then echo "dv chain STOPPED at $n (rc $rc) $(date -u +%FT%TZ)" >> $L/pipeline.log; exit $rc; fi; return 0; }
# ---- the gate ----
echo "dv gate start $(date -u +%FT%TZ) steps=[$STEPS] available=$(free -g | awk '/^Mem:/{print $7}')G" >> $L/pipeline.log
# only what the LAST chain2 run wrote counts (a failed first run was relaunched on 2026-10-19 20:15Z)
since_last() { awk '/chain2 start/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' $W/logs/pipeline.log 2>/dev/null; }
until since_last | grep -q "chain2 done"; do
  if since_last | grep -qE "chain2: (refit|encode) failed|chain STOPPED"; then
    echo "dv gate: WP-A's chain2 failed; not starting $(date -u +%FT%TZ)" >> $L/pipeline.log; exit 1; fi
  sleep 300
done
until [ "$(free -g | awk '/^Mem:/{print $7}')" -ge 45 ]; do sleep 60; done
echo "dv gate passed $(date -u +%FT%TZ) available=$(free -g | awk '/^Mem:/{print $7}')G" >> $L/pipeline.log
# ---- the tokenizer: census and base with dynamic locals (no per-text local cap, `where` helpers kept) ----
run census $P tools/measure/cst2k_release.py census --db $R --tokens $TOK --out $E/census --workers 8 --texts \
    --term-streams $W/o1/term_streams.jsonl --view-splits $VS/splits.json --dynamic-locals
# the ruled word floor (20, 2026-10-19); V by the pre-registered v_rule (expect 2,560: ~2,131 rows > 1,536)
run base $P tools/measure/cst2k_release.py base --census $E/census --db $R --tokens $TOK --out $ART \
    --word-floor 20 --dynamic-locals --tokens-made-by "$TOK_MADE_BY"
# ---- the base view (the fit text's substrate) ----
want build-base && rm -rf $VB
run build-base $P -m scmd.data.view.cli2 build --spec $CB --database $R --out $VB --every 20000
run splits-base $P -m scmd.data.view.cli2 splits --spec $CB --view $VB --reuse $VS/splits.json --admit-missing-as-train
run fit-text $P -m scmd.data.view.cli2 fit-text --spec $CB --view $VB --out $FT \
    --split "$(python3 -c 'import json;print(",".join(json.load(open("'$VS'/splits.json"))["splits"]))')"
want fit && rm -rf $E/fitted
run fit $P -m scmd.tok.cst.fit --fit-text $FT --base $ART --out $E/fitted
if want fit; then for f in CARD.json symbols.json tokens.json tokenizer.json; do cp $E/fitted/$f $ART/$f; done; fi
# ---- A6's training view (the integrator launches this one) ----
want build-encode && rm -rf $VE
run build-encode $P -m scmd.data.view.cli2 build --spec $CE --database $R --out $VE --every 20000
run splits-encode $P -m scmd.data.view.cli2 splits --spec $CE --view $VE --reuse $VS/splits.json --admit-missing-as-train
# ---- R7's |D| on the rebuilt view (the dynamic tokenizer numbers its FITTED ids exactly) ----
run capacity $P tools/measure/dv_capacity.py --view $VE --artifact $ART --out $DV/cap-dv-encode-100k \
    --rows 100000 --closure-rows 0 --variants refuse_cut,stub_cut --workers 12
run dump $P -m scmd.data.view.cli2 dv-dump --view $VE --artifact $ART --out $DV/dump-dv-256 --rows 256 --sample-seed 1 \
    --capacity 2048
echo "dv pipeline done steps=[$STEPS] $(date -u +%FT%TZ)" >> $L/pipeline.log
