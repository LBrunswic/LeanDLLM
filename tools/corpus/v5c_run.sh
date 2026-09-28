#!/usr/bin/env bash
# corpus_v5c, post-rulings (2026-09-27; 2026-09-28: --deps-by-module, the mini_D pair). Replaces v5c_resume.sh, which predates rulings 1-6: it
# built from the lexer-patched deps (deps_v5c_r3) and passed no --ambient / --target-pointers.
# Arguments are arrays, never unquoted expansions (the zsh word-splitting trap).
set -euo pipefail
export PYTHONNOUSERSITE=1
PY=$HOME/miniconda3/envs/scmd/bin/python
WT=/home/maxbrain/LeanDLLM/.claude/worktrees/v5c
C=/data/scmd/corpus/v5_p2m_gcp/canon_v9
V=/data/scmd/data/v5c
OCC=$V/ilean_full2/occurrences.jsonl
AMB=$WT/config/sources/v5c-ambient.json
BANK=$V/bank_merged_v5c.jsonl
DEPS=$V/deps_ilean_v5c.jsonl
cd "$WT"

build_args() {   # $1 = out dir, rest = extra flags
  local out=$1; shift
  ARGS=(--records "$C/records.jsonl" --names-dir "$V/v5_names"
        --hypo-bank "$BANK" --stage S21
        --temporal-rule per_source --hold-out-names tests/fixtures/eval_populations.json
        --lt 8192 --ly 16384 --lp 256 --k-max 208
        --deps "$DEPS" --ambient "$AMB" --require-deps-record --refuse-unk
        --pointer-rules v3 --resolved-refs "$OCC" --target-pointers --deps-by-module
        --cross-source-method prefix --refuse-unrecorded-tactic-args
        --out "$out" "$@")
}

case "${1:-}" in
  merge-bank)   # later wins per name; load_bank reads only `rows` (successes), so order is safe
    cat /data/scmd/corpus/v5_bank/hypo.jsonl "$V/bank_v5c/hypo.jsonl" "$V/bank_v5c_ilean/hypo.jsonl" \
        "$V/bank_v5c_ilean2/hypo.jsonl" "$V/bank_v5c_ilean3/hypo.jsonl" > "$BANK" ;;
  deps)         # re-stamp against the 1-name ambient list (A0 was stamped against the empty list)
    NAMES=(); for t in "$V"/v5_names/env_names_v1.*.tsv; do NAMES+=(--names "$t"); done
    "$PY" tools/corpus/deps_from_ilean.py --occurrences "$OCC" --ambient "$AMB" --out "$DEPS" \
      --typed-index "$V/reresolve/index.json" --bank "$BANK" "${NAMES[@]}" ;;
  mini)         build_args "$V/mini_C" --only-names "$V/mini_keep.txt"
                exec nice -n 10 "$PY" -m scmd.data.cli --host node1-v5 build "${ARGS[@]}" ;;
  mini-d)       build_args "$V/mini_D" --only-names "$V/mini_keep.txt"
                exec nice -n 10 "$PY" -m scmd.data.cli --host node1-v5 build "${ARGS[@]}" ;;
  mini-e)       build_args "$V/mini_E" --only-names "$V/mini_keep.txt"
                exec nice -n 10 "$PY" -m scmd.data.cli --host node1-v5 build "${ARGS[@]}" ;;
  mini-e-cs)    build_args "$V/mini_E_cs" --only-names "$V/compliance_keep.txt"
                exec nice -n 10 "$PY" -m scmd.data.cli --host node1-v5 build "${ARGS[@]}" ;;
  mini-d-cs)    build_args "$V/mini_D_cs" --only-names "$V/compliance_keep.txt"
                exec nice -n 10 "$PY" -m scmd.data.cli --host node1-v5 build "${ARGS[@]}" ;;
  mini-cs)      build_args "$V/mini_C_cs" --only-names "$V/compliance_keep.txt"
                exec nice -n 10 "$PY" -m scmd.data.cli --host node1-v5 build "${ARGS[@]}" ;;
  full)         build_args /data/scmd/shards/corpus_v5c
                exec nice -n 10 "$PY" -m scmd.data.cli --host node1-v5 build "${ARGS[@]}" ;;
  *) echo "usage: $0 merge-bank | deps | mini | mini-cs | mini-d | mini-d-cs | mini-e | mini-e-cs | full"; exit 2 ;;
esac
