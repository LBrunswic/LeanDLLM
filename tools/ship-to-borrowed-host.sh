#!/usr/bin/env bash
# Ship the GPU-job working set to a BORROWED GPU host, and pull its results back.
#
# WHY THIS EXISTS. node1's 4090 left the bus for the third time on 2026-08-24 and went out for
# repair; jiaming lent us `ws-rtx4090`. The 12 GPU jobs of the owed queue are Lean-free — only
# `verify_pool.py` imports `scmd.lean` — so they can run on a borrowed card while the one Lean job
# stays on node1, where mathlib and the pinned REPL already are. This script is the transfer half
# of that split, written down rather than retyped, because the borrowed host may be reclaimed and
# re-provisioned more than once before the card comes back.
#
# WHAT IT DELIBERATELY DOES NOT DO. It does not sync `$data_root` wholesale. The working set is
# ~17 GB of a 8 TB tree, and an unbounded rsync onto someone else's disk is how a favour becomes a
# problem. Every path below is here because a job argv or a loader names it.
#
#   ./tools/ship-to-borrowed-host.sh push     # node1 -> borrowed host
#   ./tools/ship-to-borrowed-host.sh setup    # the empty metric store the supervisor needs
#   ./tools/ship-to-borrowed-host.sh pull     # borrowed host -> node1 (results only)
#   ./tools/ship-to-borrowed-host.sh check    # what is there, without moving anything
#
set -euo pipefail

REMOTE="${SCMD_BORROWED_HOST:-ws-rtx4090}"
RDATA="${SCMD_BORROWED_DATA:-/home/jiaming/scmd}"
LDATA="${SCMD_DATA_ROOT:-/data/scmd}"
RSYNC=(rsync -a --info=progress2 --partial)
# The remote interpreter and checkout, because the two borrowed hosts do not agree: `ws-rtx4090`
# has anaconda3 with an `scmd` env, `ws-rtx5080-bottom` needed its own (its `dial` env is python
# 3.11 and this codebase uses PEP 701 f-strings, which are 3.12+ — the failure is a collection-time
# SyntaxError, not a runtime one).
# ws-rtx4090's env is under ANACONDA3, not miniconda3 — the default below named a path that does
# not exist on the host this script's own header calls the primary one, and the failure is a bare
# "No such file or directory" with no hint that the env exists one directory over. Measured
# 2026-08-28. `ws-rtx5080-bottom` is the miniconda3 one; override with SCMD_REMOTE_PY for it.
REMOTE_PY="${SCMD_REMOTE_PY:-/home/jiaming/anaconda3/envs/scmd/bin/python}"
REPO_DIR="${SCMD_REMOTE_REPO:-/home/jiaming/LeanDLLM}"

# ── the working set ──────────────────────────────────────────────────────────────────────────────
# Checkpoints, as TRIPLES. `scmd.train.ckpt.is_valid` reads the `.done` and `.meta.json` sidecars,
# so shipping the `.pt` alone yields a checkpoint the loader refuses as torn.
#
# AND THE SET IS LOAD-BEARING BEYOND ITS MEMBERS: four jobs pass no `--at-step`, so
# `load_eval_model` calls `ckpt.latest_valid`, which returns the newest checkpoint PRESENT ON THAT
# DISK. A partial ckpt dir silently redefines "terminal". Both true terminals (263800, 264400) are
# in this list for that reason, and `check` re-asserts it after every push.
S17_STEPS=(232144 263800)
S29_STEPS=(174504 177148 182436 185080 264400)

# `ShardSource.from_host` -> `scmd.data.cli._corpus_inputs` resolves these two by name through
# `ARTIFACT_DIRS` (`scmd/lean/corpus.py:88-89`). Without them the pipeline build raises naming
# whichever is missing, several minutes into a job.
CORPUS_FILES=(
  corpus/extract_v2/records.jsonl
  corpus/deps_v3/deps.jsonl
)

# FOUND BY THE DRY RUN, NOT BY READING THE ARGVS — which is why the dry run exists. No job argv
# names this file and no loader mentions it in a docstring, but `scmd.data.cli._name_pool` refuses
# without it: "the name pool is checked against the whole public name table, and a pool built
# against nothing would collide silently". Slot names have been randomised since 2026-08-01, so
# this table is what stops a generated name colliding with a real one. 37 MB, and the pipeline
# raises seven seconds in without it.
#
# It is `lean/`-prefixed but it is NOT the Lean toolchain: a TSV of names, no oleans, no REPL. A
# Lean-disabled host still needs it.
LEAN_FILES=(
  lean/env_names_v1.tsv
)

# The populations the job argvs name via `--names-from`.
DATA_FILES=(
  data/ceiling_v1/pop/train400.jsonl
  data/ceiling_v1/pop/train400.meta.json
  data/ceiling_v1/pop/heldout600.jsonl
  data/ceiling_v1/pop/heldout600.meta.json
  data/s17_v1/stageA-names.jsonl
)

# Whole, and small: the shard stores DISTINCT premise text plus offsets, not a K x Lp array per
# example — the encoder tensor is assembled at epoch time. 78 MB each, not the 2 GB the geometry
# implies.
#
# BOTH TIERS READ DIFFERENT SHARDS AND THIS COST A QUEUE FAILURE TO LEARN. `configs/pilot40m.toml`
# reads `corpus_v2` (vocab 16,384); `configs/main150m.toml` reads `corpus_v2_ms32k` (vocab 32,768),
# because the MAIN tier's model vocab is 32,768 and s18 trained 263,800 steps pointer-blind against
# the ms16k shard before anyone compared the two (GAP-RUNS-016). Shipping only `corpus_v2` made
# every main-tier job in the borrowed queue die in under a second.
#
# IT DIED LOUDLY, WHICH IS THE GUARD WORKING: `ShardSource.check_contract` -> `vocab_contract`
# refused with "no manifest.json under .../corpus_v2_ms32k" rather than reading the shard that was
# there. That refusal is GAP-RUNS-016's own fix catching a ship manifest instead of a training run.
#
# `corpus_v2_ms32k` declares `records_sha`/`deps_sha` in its manifest (corpus_v2 does not), so its
# inputs resolve BY DIGEST rather than by versioned directory. Both digests were checked against
# what is already in CORPUS_FILES and both match, so no extra corpus artifact is owed:
#   records eeabdb5e... == corpus/extract_v2/records.jsonl
#   deps    f6902cf1... == corpus/deps_v3/deps.jsonl
SHARDS=(corpus_v2 corpus_v2_ms32k)

# ── [S33]'s SET, selected by `SCMD_SHIP_SET=s33` ─────────────────────────────────────────────────
# The owed queue's set above is checkpoint-heavy because every one of its jobs SCORES a stored
# checkpoint. [S33]'s screen trains from scratch, so its 16.4 GB long pole is not owed at all, and
# what it needs instead is the channel: the content-depth bank the distractor slots are rendered
# from, and the sibling shards themselves.
#
# `ws-rtx5080-bottom` is the host this set was written for — a SECOND borrowed box, Blackwell, and
# a link measured at ~3.6 MB/s, which is why the set is enumerated rather than rsynced wholesale.
#
# THE SIGKEYS BANK IS NOT OPTIONAL AND ITS ABSENCE IS SILENT-ISH: `run.py` re-renders every
# DISTRACTOR slot's suffix from the same artifact the shard build used, refusing on a sha mismatch
# — but only if the file is there to hash. Without it the run raises several minutes in, naming the
# path.
# `corpus_v2_ms16ks_d8` IS IN THIS LIST BECAUSE THE SCREEN RE-RUNS THE INCUMBENT. [S30]'s screen
# has never emitted, and a d8 ranking from another host on another day is not a comparison —
# GAP-M7-008 measured 11 of 200 targets flipping on an identical checkpoint across hosts. One card,
# one screen, one ranking. It also needs `sigkeys_v1`, which is why that bank travels below.
S33_SHARDS=(corpus_v2 corpus_v2_ms16ks_d8 corpus_v2_ms16ks_cdepth corpus_v2_ms16ks_cdepthground
            corpus_v2_ms16ks_cdepthrand)
S33_FILES=(
  corpus/sigkeys_cdepth_v1/sigkeys.jsonl
  corpus/sigkeys_cdepth_v1/summary.json
  corpus/sigkeys_v1/sigkeys.jsonl
  corpus/sigkeys_v1/summary.json
  corpus/hypo_v1/hypo.jsonl
)
# The hard negatives. Without them `retrieval_hard` draws NOTHING and its pre-registered 65% share
# redistributes over `sibling` and `random` — a different corpus, training happily, saying nothing.
# That is GAP-RUNS-016's shape and it is why this directory is in the set rather than in a comment.
S33_DIRS=(data/assemble_v1)

die() { echo "ship: $*" >&2; exit 1; }

cmd_push() {
  [[ -d "$LDATA" ]] || die "no local data_root at $LDATA (are you on node1?)"
  echo "== push -> $REMOTE:$RDATA"

  ssh "$REMOTE" "mkdir -p $RDATA/{corpus/extract_v2,corpus/deps_v3,shards,cache,runs,locks,pm,logs,lean} \
                          $RDATA/data/ceiling_v1/pop $RDATA/data/s17_v1"

  echo "-- corpus artifacts (~752 MB)"
  for f in "${CORPUS_FILES[@]}"; do
    "${RSYNC[@]}" "$LDATA/$f" "$REMOTE:$RDATA/$f"
  done

  echo "-- name table (~37 MB)"
  for f in "${LEAN_FILES[@]}"; do
    "${RSYNC[@]}" "$LDATA/$f" "$REMOTE:$RDATA/$f"
  done

  echo "-- populations"
  for f in "${DATA_FILES[@]}"; do
    [[ -f "$LDATA/$f" ]] || { echo "   SKIP $f (absent)"; continue; }
    "${RSYNC[@]}" "$LDATA/$f" "$REMOTE:$RDATA/$f"
  done

  if [[ "${SCMD_SHIP_SET:-}" != "s33" ]]; then
    echo "-- shards (~78 MB)"
    for s in "${SHARDS[@]}"; do
      "${RSYNC[@]}" "$LDATA/shards/$s/" "$REMOTE:$RDATA/shards/$s/"
    done
  fi

  if [[ "${SCMD_SHIP_SET:-}" == "s33" ]]; then
    echo "-- [S33] channel artifacts (~570 MB)"
    ssh "$REMOTE" "mkdir -p $RDATA/corpus/sigkeys_cdepth_v1 $RDATA/corpus/sigkeys_v1 $RDATA/corpus/hypo_v1 $RDATA/data"
    for f in "${S33_FILES[@]}"; do
      [[ -f "$LDATA/$f" ]] || die "missing $LDATA/$f — build the content-depth bank first"
      "${RSYNC[@]}" "$LDATA/$f" "$REMOTE:$RDATA/$f"
    done
    for d in "${S33_DIRS[@]}"; do
      "${RSYNC[@]}" "$LDATA/$d/" "$REMOTE:$RDATA/$d/"
    done
    echo "-- [S33] sibling shards"
    for s in "${S33_SHARDS[@]}"; do
      if [[ -d "$LDATA/shards/$s" ]]; then
        "${RSYNC[@]}" "$LDATA/shards/$s/" "$REMOTE:$RDATA/shards/$s/"
      else
        echo "   SKIP $s (not built yet)"
      fi
    done
  else
    echo "-- checkpoints (~16.4 GB) — the long pole"
    _push_ckpts s17-pilot40m-scmd "${S17_STEPS[@]}"
    _push_ckpts s29-main150m      "${S29_STEPS[@]}"
  fi

  cmd_check
}

_push_ckpts() {
  local run="$1"; shift
  ssh "$REMOTE" "mkdir -p $RDATA/runs/$run/ckpt"
  # `run_id` is what the run dir identifies itself by; cheap and the loader path expects the shape.
  [[ -f "$LDATA/runs/$run/run_id" ]] && \
    "${RSYNC[@]}" "$LDATA/runs/$run/run_id" "$REMOTE:$RDATA/runs/$run/run_id"
  for step in "$@"; do
    local stem; stem=$(printf "step_%08d" "$step")
    for ext in pt meta.json done; do
      local src="$LDATA/runs/$run/ckpt/$stem.$ext"
      [[ -f "$src" ]] || die "missing $src — refusing to ship a partial triple"
      "${RSYNC[@]}" "$src" "$REMOTE:$RDATA/runs/$run/ckpt/$stem.$ext"
    done
  done
}

cmd_setup() {
  # THE SUPERVISOR CANNOT DRAIN A QUEUE ON A HOST THAT HAS NEVER TRAINED, and the reason is a
  # circular one worth stating. Every poll it calls `jobs_mod.job_views` to build the job board;
  # `scmd.pm.jobs.connect_readonly` refuses when `$data_root/metrics.sqlite3` is absent -- "It is
  # created by the first run that logs a step (`scmd.train`); this module never creates one." A
  # borrowed GPU host never trains (`tiers_allowed = []` refuses it structurally), so nothing there
  # will ever create one, and a queue of pure inference jobs cannot start.
  #
  # An EMPTY store is the honest artifact: no runs, no rows, `job_views` returns nothing and the
  # board correctly shows no local training. Copying node1's store would put node1's runs on a
  # machine that never ran them, which is the same class of error as `SCMD_HOST=node1`.
  echo "== setup $REMOTE:$RDATA"
  # THE LEGACY ARTIFACT'S READ-ONLY BIT DOES NOT SURVIVE A CLONE, and a test says so.
  # `tests/unit/test_tok_artifacts.py::test_the_legacy_artifact_is_read_only_on_disk` asserts the
  # vendored `lean_ws32k.json` is not writable — "the exhibit must not be writable; §4's 4.809 is
  # its only copy". git records the exec bit and nothing else, so every fresh checkout arrives at
  # 0644 and that test fails on a newly provisioned host. Restoring it here rather than in the test
  # keeps the exhibit's guarantee a property of the DISK, which is what the guard is about.
  ssh "$REMOTE" "chmod a-w $REPO_DIR/scmd/tok/artifacts/legacy/lean_ws32k.json 2>/dev/null || true"
  ssh "$REMOTE" "
    export PYTHONNOUSERSITE=1 && cd $REPO_DIR && PYTHONPATH=. $REMOTE_PY - <<'PY'
from scmd.common.paths import load_host_config
from scmd.train.metrics import MetricStore
from scmd.pm import jobs as jobs_mod

cfg = load_host_config()
if cfg.metrics_db.exists():
    print(f'already present: {cfg.metrics_db}')
else:
    MetricStore(cfg.metrics_db, runs_root=cfg.runs_root)
    print(f'created empty metric store: {cfg.metrics_db}')
with jobs_mod.store(cfg.metrics_db) as conn:
    n = len(jobs_mod.job_views(conn, same_host=True, host=cfg.name))
print(f'job_views on {cfg.name}: {n} run(s) -- expected 0 on a host that never trains')
PY
  "
}

cmd_pull() {
  echo "== pull <- $REMOTE:$RDATA (results only)"
  # Results, not inputs. `--ignore-existing` is WRONG here: `--resume` jobs grow their output
  # files, so a re-pull must update them. Checkpoints are never pulled — they went the other way.
  mkdir -p "$LDATA/data/ceiling_v1"
  "${RSYNC[@]}" "$REMOTE:$RDATA/data/ceiling_v1/" "$LDATA/data/ceiling_v1/" \
    --exclude 'pop/'
  mkdir -p "$LDATA/pm"
  "${RSYNC[@]}" "$REMOTE:$RDATA/pm/" "$LDATA/pm/" || true
}

cmd_check() {
  echo "== check $REMOTE:$RDATA"
  ssh "$REMOTE" "
    set -e
    echo '-- disk'; df -h $RDATA | tail -1
    echo '-- checkpoints present'
    for r in s17-pilot40m-scmd s29-main150m; do
      n=\$(ls $RDATA/runs/\$r/ckpt/*.pt 2>/dev/null | wc -l)
      newest=\$(ls $RDATA/runs/\$r/ckpt/*.pt 2>/dev/null | sort | tail -1 | xargs -r basename)
      echo \"   \$r: \$n checkpoints, newest=\$newest\"
    done
    echo '-- corpus'
    ls -la $RDATA/corpus/extract_v2/records.jsonl $RDATA/corpus/deps_v3/deps.jsonl 2>/dev/null \
      | awk '{print \"   \", \$5, \$9}'
    echo '-- shard'
    ls $RDATA/shards/ 2>/dev/null | sed 's/^/    /'
  "
  echo
  echo "NOTE: 'newest' above is what \`ckpt.latest_valid\` will resolve for any job that passes no"
  echo "      --at-step. Expect step_00263800.pt (s17) and step_00264400.pt (s29)."
}

case "${1:-}" in
  push)  cmd_push  ;;
  setup) cmd_setup ;;
  pull)  cmd_pull  ;;
  check) cmd_check ;;
  *) die "usage: $0 {push|setup|pull|check}" ;;
esac
