#!/bin/bash
# A6 (X-083; rulings R5-R7, R13-R15, R21): the tokenizer `cst2k_v6dv` and A6's view, RE-TARGETED AT v6b
# (WP-P4, 2026-10-25): the v6b release (`/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da`), the specs
# `config/views/v6b-ml-cst2k-dv{,-encode}.toml`, and A0's design-A held-out. The chain:
#   links-check -> census -> base -> base view -> splits (A0's) -> fit text -> fit -> term symbols ->
#   measure ([S43e] rows for cst2k_v6dv) -> encode view -> splits (A0's) -> population check ->
#   |D| re-measure (R7) -> dv-dump.
# Every heavy step runs capped (40 GB, swap 0, CPUs 16-31 — never 12-15, the 6.0 GHz P-cores with
# node1's native-crash record, WP-O r2 — nice 15, idle-class I/O, no GPU, `python -X faulthandler`),
# one at a time, and STOPS the chain on any rc != 0. Outputs under /data/scmd/scratch/v6/dv-v6b/ (the
# 2026-10-21 v6a runs stay under dv/). The census and base of 2026-10-21 are STALE (the symboliser
# moved at eab0174 / b41c872), so the chain starts there again.
#
# A6's HELD-OUT IS A0's: both splits steps `--reuse` A0's DATABASE-LEVEL design-A document
# (`$A0/splits.database.json`, written by WP-O's v6b build), restricted to A6's rows with no newcomer
# admitted (design A's module draws count a view's rows, so a fresh run over A6's view could draw other
# modules). The census reads the same document as `--view-splits`, so the base, the fit text and the
# fitted card are on its TRAIN side: no evaluated row is in cst2k_v6dv's fit text (A0's
# `tokenizer_fit_exception` is cst2k_v6's and is not carried).
#
# GATE: nothing starts before WP-O's v6b pipeline has written A0's split ("splits-encode rc 0" in its
# log, $A0_LOG) AND >= 45 GB are available; it refuses if that pipeline STOPPED. STEPS selects the steps
# (default: all), so the cheap head can run on its own (CENSUS_LIMIT=N limits the census to N render
# chunks and N module groups, for a wiring check; `base` refuses a limited census):
#   REPO=<frozen tree> STEPS="links-check census base" doc/v6-view-build-2026-10-19/pipelines/dv_pipeline.sh
#   REPO=<frozen tree> STEPS="build-base splits-base fit-text fit term-symbols-base measure build-encode \
#        splits-encode population-check capacity dump" …                     # the rest
# Measured costs of the same steps on v6a (doc/v6-view-build-2026-10-19.md, WP-O): census 22:42 /
# 13.2 GB, base 0:22, base view 3:27 / 32.3 GB, fit text 3:53 / 50 GB on disk, fit 14:12 / 24.2 GB,
# encode view ~18-21 h (the step the integrator launches). links-check reads both releases'
# text/rows.jsonl (2 x 2.4 GB) once.
#
# REPO is REQUIRED — a FROZEN checkout, the tree whose view code is the view's code_sha — and must
# contain b41c872, where `cst2k_release.py base` began stamping the release's corpus/format and
# `--tokens-made-by`; a tree without it (the original e2-data tree) stamps the artifact with v5e
# literals (WP-M V15-06).
set -u
REPO=${REPO:?"set REPO to a frozen checkout of the integrating tree (its HEAD must contain b41c872)"}
cd "$REPO" || exit 1
if ! git merge-base --is-ancestor b41c872 HEAD 2>/dev/null; then
  echo "dv_pipeline: REPO=$REPO does not contain b41c872: its cst2k_release.py stamps v5e provenance" >&2
  exit 1
fi
# the scratch roots it writes or gates on; overridable only so its test can run hermetically
W=${DV_PIPELINE_VIEW_ROOT:-/data/scmd/scratch/v6/view}; DV=${DV_PIPELINE_DV_ROOT:-/data/scmd/scratch/v6/dv-v6b}; L=$DV/logs
R=/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da
# A0's v6b view (WP-O, design A) and its pipeline log: the split A6 reuses, and the gate
A0=$W/v6b-ml-cst2k-encode; A0_SPLITS=$A0/splits.database.json
A0_LOG=${DV_PIPELINE_A0_LOG:-$W/logs-v6b/pipeline.log}
# the populations A6 is read on: the committed fixture the S50 scorer reads, re-derived from A0's v6b view by
# WP-O's post-build commit (before that commit it is v6a's, and the check refuses: run it after)
FIXTURE=${POPULATION_FIXTURE:-$REPO/tests/fixtures/eval_populations_v6.json}
# the V-3/V-4 sidecar the specs name (released over v6a only): `links-check` proves it holds for $R
# 2026-11-05: v6b's own sidecar (the v6a one refused at links-check; config/views/v6b-ml-cst2k-dv*.toml say why)
LINKS=/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da-links
TOK=/data/scmd/scratch/lead-scmd/keywords/v6a/tokens.json
# how $TOK was made (its run.log / run-min.sh beside it), stamped as the artifact's token_table.made_by
TOK_MADE_BY="scmd-probe tokens (scmd-bench v6a/builder 4ab6c3a), imports-min.txt (Mathlib + v6a FLT/NS modules), v4.34.0 293d5d0c"
# the census's term-family streams: the v6a stand-in's O1 file (standin_pipeline.sh). A term target's
# stream is its constant's kernel type, and the v6b release's constants.jsonl IS v6a's byte for byte
# (the sha below, checked before the census); TERM_STREAMS overrides it with a v6b file
O1=/data/scmd/scratch/v6/view/o1/term_streams.jsonl
TERM_STREAMS=${TERM_STREAMS:-$O1}
CONSTANTS_SHA=27554f2a464f36c45273a26641fc4e4b69fa8cede42c84b7a5410cb62f5a39fa
ART=scmd/tok/artifacts/cst2k_v6dv; E=$DV/tok
CB=config/views/v6b-ml-cst2k-dv.toml; VB=$DV/v6b-ml-cst2k-dv-base
CE=config/views/v6b-ml-cst2k-dv-encode.toml; VE=$DV/v6b-ml-cst2k-dv-encode
FT=$DV/fit/fit_text.txt
STEPS=${STEPS:-"links-check census base build-base splits-base fit-text fit term-symbols-base measure build-encode splits-encode population-check capacity dump"}
CENSUS_LIMIT=${CENSUS_LIMIT:-0}
CPUS=${CPUS:-16-31}
python3 -c 'import sys
s=set()
for p in sys.argv[1].split(","):
 a,_,b=p.partition("-"); s|=set(range(int(a),int(b or a)+1))
sys.exit(1 if s&{12,13,14,15} else 0)' "$CPUS" \
  || { echo "dv_pipeline: CPUS=$CPUS touches 12-15 (the 6.0 GHz P-cores with the crash record): refused" >&2; exit 2; }
S="systemd-run --user --scope -q -p MemoryMax=40G -p MemorySwapMax=0 nice -n 15 ionice -c2 -n7 taskset -c $CPUS env OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 RAYON_NUM_THREADS=8 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="
P="/home/maxbrain/miniconda3/envs/scmd/bin/python -X faulthandler"
mkdir -p $L $E $DV/fit
git rev-parse HEAD > $L/dv-pipeline.head; git status --short >> $L/dv-pipeline.head
log() { echo "$1 rc $2 $(date -u +%FT%TZ)" >> $L/pipeline.log; }
want() { case " $STEPS " in *" $1 "*) return 0;; *) return 1;; esac; }
stop() { echo "dv chain STOPPED at $1: $2 $(date -u +%FT%TZ)" >> $L/pipeline.log; echo "dv_pipeline: $1: $2" >&2; exit 1; }
run() { local n=$1; shift; want $n || return 0; echo "$n start $(date -u +%FT%TZ)" >> $L/pipeline.log; $S /usr/bin/time -v -o $L/$n.time "$@" > $L/$n.log 2>&1; local rc=$?; log $n $rc; if [ $rc -ne 0 ]; then echo "dv chain STOPPED at $n (rc $rc) $(date -u +%FT%TZ)" >> $L/pipeline.log; exit $rc; fi; return 0; }
# ---- the gate: A0's design-A split exists ----
echo "dv gate start $(date -u +%FT%TZ) steps=[$STEPS] available=$(free -g | awk '/^Mem:/{print $7}')G" >> $L/pipeline.log
until grep -q "splits-encode rc 0" $A0_LOG 2>/dev/null && [ -s $A0_SPLITS ]; do
  if grep -qE "chain STOPPED|splits-encode rc [1-9]" $A0_LOG 2>/dev/null; then
    stop gate "WP-O's v6b pipeline STOPPED ($A0_LOG): A0's split $A0_SPLITS does not exist; not starting"; fi
  sleep 300
done
until [ "$(free -g | awk '/^Mem:/{print $7}')" -ge 45 ]; do sleep 60; done
echo "dv gate passed $(date -u +%FT%TZ) available=$(free -g | awk '/^Mem:/{print $7}')G" >> $L/pipeline.log
# ---- the links sidecar (V-3/V-4) holds for this release, or no view is built ----
run links-check $P tools/measure/dv_links_check.py --links $LINKS --release $R --out $DV/links_check.json
# ---- the tokenizer: census and base with dynamic locals (no per-text local cap, `where` helpers kept),
# on the TRAIN side of A0's design-A assignment ----
if want census && [ "$TERM_STREAMS" = "$O1" ]; then
  got=$(sha256sum $R/constants.jsonl | cut -d' ' -f1)
  [ "$got" = "$CONSTANTS_SHA" ] || stop census "$R/constants.jsonl is $got, not v6a's $CONSTANTS_SHA: the v6a O1 term streams are not this release's (set TERM_STREAMS)"
fi
LIM=""; [ "$CENSUS_LIMIT" -gt 0 ] && LIM="--limit-renders $CENSUS_LIMIT --limit-modules $CENSUS_LIMIT"
run census $P tools/measure/cst2k_release.py census --db $R --tokens $TOK --out $E/census --workers 8 --texts \
    --term-streams $TERM_STREAMS --view-splits $A0_SPLITS --dynamic-locals $LIM
# the ruled word floor (20, 2026-10-19); V by the pre-registered v_rule (expect 2,560: ~2,131 rows > 1,536)
if want base && [ "$CENSUS_LIMIT" -gt 0 ]; then
  stop base "CENSUS_LIMIT=$CENSUS_LIMIT is a wiring census, never the artifact's"; fi
run base $P tools/measure/cst2k_release.py base --census $E/census --db $R --tokens $TOK --out $ART \
    --word-floor 20 --dynamic-locals --tokens-made-by "$TOK_MADE_BY"
# ---- the base view (the fit text's substrate), on A0's split ----
want build-base && rm -rf $VB
run build-base $P -m scmd.data.view.cli2 build --spec $CB --database $R --out $VB --every 20000
run splits-base $P -m scmd.data.view.cli2 splits --spec $CB --view $VB --reuse $A0_SPLITS
run fit-text $P -m scmd.data.view.cli2 fit-text --spec $CB --view $VB --out $FT \
    --split "$(python3 -c 'import json;print(",".join(json.load(open("'$A0_SPLITS'"))["splits"]))')"
want fit && rm -rf $E/fitted
run fit $P -m scmd.tok.cst.fit --fit-text $FT --base $ART --out $E/fitted
if want fit; then for f in CARD.json symbols.json tokens.json tokenizer.json; do cp $E/fitted/$f $ART/$f; done; fi
# ---- [S43e]'s tokenizer rows for cst2k_v6dv (`measure` reads the artifact's dynamic locals; it streams) ----
run term-symbols-base $P -m scmd.data.view.cli2 term-symbols --view $VB --out $E/term_streams.jsonl
run measure $P tools/measure/cst2k_release.py measure --db $R --artifact $ART --census $E/census --fit-text $FT \
    --out $E/measure --workers 4 --term-streams $E/term_streams.jsonl --view-splits $VB/splits.json
# ---- A6's training view (the integrator launches this one), on A0's split ----
want build-encode && rm -rf $VE
run build-encode $P -m scmd.data.view.cli2 build --spec $CE --database $R --out $VE --every 20000
run splits-encode $P -m scmd.data.view.cli2 splits --spec $CE --view $VE --reuse $A0_SPLITS
# every population key A6 is read on is a row of its view, test-side in its slice (else a named refusal) —
# but the keys the committed known-refusal record names for THIS view (the maintainer's ruling of 2026-11-09,
# (A): scored as A6 failures; config/measurements/a6_population_refusals.json), which must be ABSENT from it
KNOWN=$REPO/config/measurements/a6_population_refusals.json
run population-check $P tools/measure/dv_population_check.py --view $VE --fixture $FIXTURE \
    --out $DV/population_check.json $( [ -f $KNOWN ] && echo --known-refusals $KNOWN )
# ---- R7's |D| on the rebuilt view (the dynamic tokenizer numbers its FITTED ids exactly) ----
run capacity $P tools/measure/dv_capacity.py --view $VE --artifact $ART --out $DV/cap-dv-encode-100k \
    --rows 100000 --closure-rows 0 --variants refuse_cut,stub_cut --workers 12
run dump $P -m scmd.data.view.cli2 dv-dump --view $VE --artifact $ART --out $DV/dump-dv-256 --rows 256 --sample-seed 1 \
    --capacity 2048
echo "dv pipeline done steps=[$STEPS] $(date -u +%FT%TZ)" >> $L/pipeline.log
