# P5 — train · M5 `scmd.train`

> **Objective.** A 100-epoch run is **resumable and honest**. Resume is bitwise across a real process
> boundary; grad accumulation is correct under *unequal* masked-token counts; and the metric store
> survives a `SIGKILL` while logging the one signal that can detect R8.
>
> **Stages:** S11, S12 · **Depends on:** S8b (Track A cut of P3), P4 · **State:** Track A.
> When this phase is green, **the pilot-40M and matched-AR pretraining runs start** — they do not
> wait for P7; see `../plan.md`'s 2026-08-02 reorganisation.

The whole phase is about a single failure mode: **a run that silently diverges after a crash
produces a loss curve describing a trajectory that never happened**, and nothing downstream can
detect it.

---

## Module contract — M5 `scmd.train`

`tomllib` plus frozen dataclasses. **No hydra.**

### The order that must be exactly right, each one a test

1. `set_epoch` **before** the epoch's iterator.
2. Clip on **unscaled** grads, **after** accumulation.
3. EMA once per **optimizer** step, not per micro-batch.
4. LR from a **step-indexed closed form**, so resume needs no scheduler state.

**Pin §8.1's omission:** no weight decay on LayerNorm, bias or embeddings — recorded as a deviation
from the paper, because §8.1 does not say it.

---

## S11 — loop, EMA, checkpoints

**Builds.** `loop.py`, `ema.py`, `ckpt.py`.

### Checkpoint format, and why each half exists

**Tensors-only `.pt`**, loadable with `weights_only=True`. Stuffing RNG state into the `.pt` forces
`weights_only=False`, which is a pickle-trust footgun on torch ≥ 2.6.

**A sibling `.meta.json`** carrying the RNG hex, **`data_position` including `epoch_seed` and
`sampler_index_sha256`**, and `config_resolved` **inline** so reproduction needs no checkout.

> Without `sampler_index_sha256`, a resume re-draws a *different* epoch composition — and the loss
> curve then describes a trajectory that never happened. This is the single most consequential field
> in the file.

**Atomic write:** `fsync` file → sha256 → `os.replace` → **`fsync` the directory** → `.done` marker.
Valid iff `.done` exists and equals `sha256(.pt)`.

**Sizes:** 16 B/param on disk → **752 MB** pilot, **2,317 MB** main; retained ~12.3 / 38.0 GB per
run. *(20 B/param resident independently corroborates §5.4's VRAM: 11.7 − 0.94 = 10.76 and
13.8 − 2.90 = 10.90 GB of activations at both tiers.)*

### Exit criteria

- **Resume is BITWISE**: 40 steps uninterrupted vs 20 + checkpoint + **new process** + 20 →
  `torch.equal` on every parameter, every optimizer tensor, the integer `step`, the EMA shadow, the
  RNG states, the dataloader cursor and the LR. **Not `allclose`.**
- **Grad accumulation with deliberately UNEQUAL masked-token counts** (10 vs 90) matches one batch
  of 64 to 1e-5 in fp32.
- EMA vs closed form to 1e-6.
- `lr(2000) = 3e-4`, floor 3e-5, `2848 == ceil(182250/64)`, `284800 == 2848 × 100`.
- Clip exact, and a no-op below threshold.
- Atomic write survives `kill -9`.
- A config-drift resume is a **hard error with a diff**.

---

## S12 — metric store, run entrypoint, supervision

**Builds.** `metrics.py`, `run.py`, `daemon.py`, the systemd units, the GPU lease and the intruder
watchdog.

### The store: JSONL as the record, SQLite as the index

**JSONL append-only is the durable record; SQLite (WAL) is the queryable index**, one global DB.

Not a write-contention argument — WAL has none. The reason is that a single-file DB can be corrupted
and lose **every run at once**. The index is rebuildable via `reindex`.

**Schema shape:** a wide `step_metric` (`WITHOUT ROWID`, `PRIMARY KEY(run_id, step)` → clustered on
the only access pattern, ~97 MB/run) and a narrow EAV `eval_metric`, because §9's diagnostic set is
open-ended.

**`loss_by_t` as 10 t-buckets.** A model that is fine at `t ≈ 0.5` but diverging at `t → 0.001`
(where `1/t` weights 1000×) shows a **flat aggregate loss and an exploding grad norm**. That is
R8's exact signature and it is invisible without the breakdown.

**The logged grad norm is pre-clip**, or R8 is capped at 1.0 by construction and undetectable.

**On resume:** `DELETE FROM step_metric WHERE step > S` plus a `resume` event. JSONL keeps the
forensic record.

**The `comparison` table pre-registers the R4 decision rule** with `declared_at` set before the runs
finish, and **`inconclusive` is a first-class verdict**.

### Supervision

`systemd --user` (node1 has `Linger=yes`; `cpu memory pids` are delegated but **not `cpuset`**, so
use `taskset` inside `ExecStart`, not `AllowedCPUs=`). `StartLimitBurst=3`, `Restart=on-failure`,
`ExecStopPost=finalize` — so `status='running'` on a dead unit is **always** a real anomaly.

**GPU held by `flock`** (kernel-released on `kill -9`) plus a human-readable lease plus a **60 s
intruder poll**. `ollama` listens on `127.0.0.1:11434` and is a lazy GPU consumer that `flock`
cannot stop; **detection is the achievable goal**, not prevention.

**CPU/RAM split** (i9-14900K: 0–15 = 8 P-cores HT, 16–31 = 16 E-cores): trainer `taskset 0-3`;
dataloader `4-11` (6 workers); next-epoch index builder `12-15`; **REPL pool `16-31`, 8 sessions,
`MemoryHigh=32G`** — so a REPL leak throttles its own cgroup instead of evicting the trainer.

### Exit criteria

- The store survives `SIGKILL` mid-write with no corrupt row, **both backends** — a truncated last
  JSONL line is detected and dropped.
- No duplicate `(run_id, step, name)` after resume; append-only enforced.
- Latest-per-metric query < 50 ms on 3M rows.
- **MFU vs a hand-written FLOP count**, and `MFU ≤ 1.0` at every step.
- **The logged grad norm is pre-clip.**
- A NaN loss aborts the step **without updating**.
- The provenance row is complete, and **a dirty tree is refused for gate runs**.
- `ckpt_tiny` and `metrics_sample.sqlite` fixtures committed.
