#!/usr/bin/env bash
# Mutation runs on the SCRATCH copy only (never the worktree). Each mutation: patch one expression,
# run the named tests, restore the file from the pristine worktree, report pass/fail counts.
set -u
S=/data/scmd/scratch/v5c-review/tmp/provenance/mut
W=/home/maxbrain/LeanDLLM/.claude/worktrees/v5c
PY=$HOME/miniconda3/envs/scmd/bin/python
cd "$S"
run() {  # $1 label, $2 file, $3 python-replace-old, $4 new, rest: pytest args
  local label=$1 f=$2 old=$3 new=$4; shift 4
  "$PY" - "$f" "$old" "$new" <<'EOF'
import sys
p, old, new = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(p, encoding="utf-8").read()
n = s.count(old)
assert n == 1, f"expected exactly one match in {p}, found {n}"
open(p, "w", encoding="utf-8").write(s.replace(old, new))
EOF
  find "$S" -name __pycache__ -type d -prune -exec rm -rf {} +
  out=$(PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 SCMD_TIERS=unit "$PY" -m pytest -q -p no:cacheprovider "$@" 2>&1 | grep -E "^FAILED|passed|failed" | cut -c1-200 | tr "\n" " ")
  cp "$W/$f" "$S/$f"
  echo "[$label] $out"
}
# M1: the old prefix boundary reads the module constant instead of the table's own prefixes
run M1 scmd/lean/ambient.py "return m is not None and m.startswith(self.premise_prefixes)" \
  "return m is not None and m.startswith(DEFAULT_PREMISE_PREFIXES)" \
  tests/unit/test_corpus_sources.py -k undeclared_library
# M2: v5c's boundary silently re-admits core as ambient (by name, the only thing decl_deps sees)
run M2 scmd/data/ilean_deps.py "elif c in ambient:" \
  "elif c in ambient or c.split('.')[0] in ('Nat', 'rfl', 'Eq'):" \
  tests/unit/test_ilean_deps.py
# M3: v5c's boundary silently drops private premises (the class v5c added)
run M3 scmd/data/ilean_deps.py "elif c in ambient:" \
  "elif c in ambient or c.startswith('_private.'):" \
  tests/unit/test_ilean_deps.py tests/unit/test_data_deps_by_module.py
# M4: the slot-type record flips from FIRST-with-pp_type to LAST-with-pp_type (name-keyed either way)
run M4 scmd/data/cli.py "if name in cited and name not in types and d.get(\"pp_type\"):" \
  "if name in cited and d.get(\"pp_type\"):" \
  tests/unit/test_data_assemble_measure.py tests/unit/test_data_deps_by_module.py tests/unit/test_data_dataset.py tests/unit/test_data_measure.py
# M5: the stamp probe reads one line instead of 4096
run M5 scmd/data/ilean_deps.py "probe: int = 4096" "probe: int = 1" tests/unit/test_ilean_deps.py
# M6: mathlib_wins' tiebreak between two NON-mathlib sources reversed (configured order inverted)
run M6 scmd/data/splits.py "return (0 if name == PRIMARY_SOURCE else 1, pos.get(name, len(pos)), name)" \
  "return (0 if name == PRIMARY_SOURCE else 1, -pos.get(name, len(pos)), name)" \
  tests/unit/test_data_splits.py tests/unit/test_corpus_sources.py tests/unit/test_data_build_cmd_seam.py
# M7: ambient_version_of returns 3 for any widening (the [S43] branch (c)-style edit)
run M7 scmd/lean/ambient.py "return 1 if tuple(premise_prefixes) == DEFAULT_PREMISE_PREFIXES else 2" \
  "return 1 if tuple(premise_prefixes) == DEFAULT_PREMISE_PREFIXES else 3" \
  tests/unit/test_corpus_sources.py tests/unit/test_lean_ambient.py tests/unit/test_data_corpus_identity.py
