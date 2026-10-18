#!/usr/bin/env bash
# Driver for D5 (none_deep epoch-16 pointer re-read) and D1–D3 (loss probe) — review 2026-10-18. Sequential on
# node1's GPU beside x067-tree-s1; every output is write-once per (file, design). Log: run_probes.log.
set -u
EV=/home/maxbrain/LeanDLLM/.claude/worktrees/bridge-cse_01B7J6HHAbYwvZk5u9LiywnE/doc/v5e-training-review-2026-10-18
cd /home/maxbrain/LeanDLLM-s43h-draw || exit 1
export PYTHONNOUSERSITE=1 SCMD_HOST=node1 CUDA_VISIBLE_DEVICES=0 PYTHONPATH=$PWD PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
PY=/home/maxbrain/miniconda3/envs/scmd-t211/bin/python
PROBE=$EV/v5e_loss_probe.py
VAL=/data/scmd/data/s43h_v1/val/val1000.base.json
VALD=/data/scmd/data/s43h_v1/val/val1000.deep.json
TRN=/data/scmd/pm/orch-scratch/s43h-hl/train/train1000.base.json
TRND=/data/scmd/pm/orch-scratch/s43h-hl/train/train1000.deep.json
TEST=tests/fixtures/eval_populations_v5e.json
log(){ echo "$(date -u +%FT%TZ) $*"; }
flt(){ grep -v "W10\|_dynamo\|UserWarning\|warnings.warn"; }
# ── D5: the two none_deep epoch-16 checkpoints through the S43h pointer reader, checkpoint sha logged ──
for s in 1 2; do
  out=$EV/d5/none_deep.seed$s.ptr.json
  [ -f "$out" ] && continue
  log "D5 none_deep s$s ptr reread"
  sha=$(sha256sum /data/scmd/runs/s43h-nonedeep-s$s/ckpt-archive/step_00040368.pt | cut -c1-16)
  $PY -m scmd.eval.cli v5e-ptr --config configs/pilot40m-v5e-nonedeep.toml --set seed=$s --population $TEST \
      --run s43h-nonedeep-s$s --step 40368 --device cuda --out "$out.tmp" 2>&1 | flt | tail -3
  python3 - "$out.tmp" "$out" "$sha" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); d["ckpt_pt_sha256_16"] = sys.argv[3]; json.dump(d, open(sys.argv[2], "w"), indent=1, sort_keys=True)
print("ratio", d.get("ratio"), "n_pred", d.get("n_pred_pointer"), "n_gold", d.get("n_gold_pointer"), "sha", sys.argv[3])
PY
  rm -f "$out.tmp"
done
probe(){ # name config seed run population rows epochs draws extra...
  local name=$1 cfg=$2 seed=$3 run=$4 pop=$5 rows=$6 epochs=$7 draws=$8; shift 8
  log "D1 $name epochs $epochs ($*)"
  $PY $PROBE --config $cfg --set seed=$seed --run $run --population $pop --rows $rows --epochs $epochs --draws $draws \
      --out $EV/d1/$name.json "$@" 2>&1 | flt | tail -12
}
# ── D1 verification: reproduce the stored held-out numbers (design: micro 16, 4 draws, EMA) ──
probe none.s1.test1000.4draws configs/pilot40m-v5e-none.toml 1 s43f-none-s1 $TEST heldout 10,50,100 4
# ── D1/D2/D3 main: none s1 on unseen and seen rows, with ablations ──
probe none.s1.val1000.ablate configs/pilot40m-v5e-none.toml 1 s43f-none-s1 $VAL heldout 10,25,40,50,100 1 --ablate
probe none.s1.train1000.ablate configs/pilot40m-v5e-none.toml 1 s43f-none-s1 $TRN train 10,25,40,50,100 1 --ablate
probe none.s1.val1000.raw configs/pilot40m-v5e-none.toml 1 s43f-none-s1 $VAL heldout 10,100 1 --weights raw
# ── the other arms at epoch 100 (ablate) and the pointer-accuracy ladder 16/50 ──
probe none.s2.val1000.ablate configs/pilot40m-v5e-none.toml 2 s43f-none-s2 $VAL heldout 100 1 --ablate
probe leancore.s1.val1000.ablate configs/pilot40m-v5e-leancore.toml 1 s43f-leancore-s1 $VAL heldout 100 1 --ablate
probe top100.s2.val1000.ablate configs/pilot40m-v5e-top100.toml 2 s43f-top100-s2 $VAL heldout 100 1 --ablate
probe leancore-shown.s1.val1000.ablate configs/pilot40m-v5e-leancore-shown.toml 1 s43h-leancore-shown-s1 $VAL heldout 100 1 --ablate
probe init-shown.s1.val1000.ablate configs/pilot40m-v5e-init-shown.toml 1 s43h-init-shown-s1 $VAL heldout 100 1 --ablate
probe nonedeep.s1.val1000deep.ablate configs/pilot40m-v5e-nonedeep.toml 1 s43h-nonedeep-s1 $VALD heldout 10,40 1 --ablate
probe nonedeep.s1.train1000deep.ablate configs/pilot40m-v5e-nonedeep.toml 1 s43h-nonedeep-s1 $TRND train 10,40 1 --ablate
probe none.s1.val1000.ladder configs/pilot40m-v5e-none.toml 1 s43f-none-s1 $VAL heldout 1,16 1
probe none.s2.val1000.ladder configs/pilot40m-v5e-none.toml 2 s43f-none-s2 $VAL heldout 16,50 1
probe leancore.s1.val1000.ladder configs/pilot40m-v5e-leancore.toml 1 s43f-leancore-s1 $VAL heldout 16,50 1
probe leancore-shown.s1.val1000.ladder configs/pilot40m-v5e-leancore-shown.toml 1 s43h-leancore-shown-s1 $VAL heldout 16,50 1
probe init-shown.s1.val1000.ladder configs/pilot40m-v5e-init-shown.toml 1 s43h-init-shown-s1 $VAL heldout 16,50 1
log "DONE"
