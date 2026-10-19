# corpus v6a — the v6 training view (option C): build record, 2026-10-19

Status: IN PROGRESS (WP-A of `doc/v6-gen1-implementation-2026-10-19.md`; branch `v6/wp-a-view`). Each
section is written by the commit that ran its step, with the command, its wall-clock and its peak RSS
from `/usr/bin/time -v`. Logs: `/data/scmd/scratch/v6/view/logs/`. Database: the v6a release
`/data/scmd-bench/releases/v6a-59a84fd0825ec6e1` (scmdb/5, `59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272`).
Specification: `doc/v6-gen1-briefs/M2-view-port.md`.

Every heavy step runs as
`systemd-run --user --scope -p MemoryMax=40G nice -n 10 ionice -c2 -n7 taskset -c 12-31 env
OMP_NUM_THREADS=4 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES= /usr/bin/time -v -o <step>.time
~/miniconda3/envs/scmd/bin/python -m scmd.data.view.cli2 …` from the worktree
`/home/maxbrain/LeanDLLM-v6-wp-a-view` (CPUs 0–11 are another build's).

## 0. The token table (`scmd-probe tokens`, v4.34.0)

Not re-run here: the lead session ran it at the v6a pin on 2026-10-07
(`/data/scmd/scratch/lead-scmd/keywords/v6a/tokens.json`; scmd-bench `docs/v5d-probes.md`, "Probe K at
the v6a pin"): Lean `293d5d0c…` (the release's `source.githash`), `import Mathlib` + every
NavierStokes/Euler module + the 42 FLT modules declaring a non-local parser, under `lake env` of
`/data/scmd/lean/library-v4.34.0/v6`; 4 min 44 s, 9.2 GB peak. 1,163 global tokens (v5e's table:
1,138), 4,012 scoped in 257 namespaces. Why the reduced import set leaves the token table complete is
argued in that note (FLT's other syntax declarations are `local`, and no FLT/NS module declares a
parser by hand). Its sha256 and the githash check go into the cst2k_v6 card (§4).

## 1. The stand-in view (`config/views/v6a-ml-standin.toml`)

(to be filled by the commit that runs it)

## 2. Splits — the five database-level slices

(to be filled)

## 3. Term symbols, census, floors, base (cst2k_v6)

(to be filled)

## 4. The base view, the fit text, the fit, the measure

(to be filled)

## 5. The encode view, splits --reuse, cores ambient500, audit / probes / shape

(to be filled)

## 6. Geometry: measured p99s and the recommendation

(to be filled; the pins are NOT moved by this record — see the implementation record's decisions)

## Resource log

| step | started (UTC) | wall | peak RSS | rc | log |
|---|---|---|---|---|---|
