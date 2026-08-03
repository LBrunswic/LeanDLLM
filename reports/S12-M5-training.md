# S12 · M5 (training) — Metric store, run entrypoint, supervision

**Status: green** · evidence_id `252767dd994af569` · git `882f71960457` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: Metric store, run entrypoint, supervision

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 1479 | 0 | 0 | 0 | 14.6 |
| cpu | 193 | 0 | 0 | 0 | 33.8 |
| gpu24 | 6 | 0 | 0 | 0 | 229.1 |
| **total** | **1678** | **0** | 0 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'gpu24']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'gpu24']` (declared `['unit', 'cpu', 'gpu24']`)
- python 3.13.14 · Linux-7.0.0-28-generic-x86_64-with-glibc2.43
- pytest -q · 280.2s
- gpu: NVIDIA GeForce RTX 4090 · 25.28 GB · 158.9 TFLOPS bf16 4096² · torch 2.10.0+cu128+cu12.8
- cpu: 13 fixture(s) hashed

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- gpu/tier-not-selected: 11
- lean/tier-not-selected: 123
- measure/tier-not-selected: 24

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `metrics.write_overhead_frac` | 0.0001608519426769079 | 0.005 | <= | wall time inside the store as a fraction of a 135.7 ms step [node1], over 2016 step rows. The record is one `os.write` of one complete line to an O_APPEND fd and the index is one INSERT at `synchronous=NORMAL` under WAL; an fsync per step would be a real fraction of the 0.68 ms this budget allows, which is why `fsync` is a constructor flag defaulted off and priced rather than switched on by reflex | pass |
| `metrics.query_ms` | 0.0108 | 50.0 | <= | best of 5 `latest()` calls on a 200000-row store [node1]. A property of the SCHEMA rather than of the host: `step_metric` is `WITHOUT ROWID` with `PRIMARY KEY (run_id, step)`, so the rows are clustered on the only access pattern anyone has, and the EAV side is covered by `eval_latest`. Both halves are index seeks whose cost does not grow with the table, which is why the row count is a parameter | pass |
| `train.mfu_reported` | 0.36603223833183984 | 1.0 | <= | largest MFU over 10 logged steps [node1], from a HAND-WRITTEN FLOP count of 6.569e+11 FLOPs/example (six named terms in `flops_per_example`, checked against an independent recount in `test_train_run.py`) at 713.1 ms/step against a 161.4 TFLOPS peak. §2.2 takes the definition from `chowdhery2022palm` and EXCLUDES rematerialisation; a value above 1 means the FLOP count is wrong, not that the card exceeded its own peak, and `metrics.mfu` raises rather than returning it. The numerator is scaled by the examples each step actually carried, because the epoch's short final step carries 4 of 64 (GAP-M5-005) | pass |

## Open gaps

- **GAP-M5-005** (high) blocks [] — `scmd.train.loop.Trainer._log` computes MFU from a CONSTANT `flops_per_step`, and that constant is wrong on the last step of every epoch — fatally, not cosmetically. `IndexStream` stops at the epoch boundary, so with corpus_v2's 192,836 examples and an effective batch of 64 the final step of each epoch carries 192,836 mod 64 = 4 examples in roughly 4/64 of the wall time. A constant numerator over a short denominator reports mfu = 6.10 (6.569e11 FLOPs/example x 64 / 0.0427 s / 161.4e12), and `metrics.mfu` RAISES `MfuAboveOne` above 1.0 by design. A 100-epoch run wired through the sink therefore dies at step 3,014 — the end of epoch 1 — with an exception about the FLOP count, after ~34 minutes. The arithmetic needs no GPU to reproduce and is pinned in `test_train_run.py::test_a_constant_flops_per_step_reports_mfu_above_one_on_the_epochs_short_step`.
- **GAP-M5-006** (medium) blocks [] — §2.3's "VRAM — not binding" is FALSE at `Lp = 80`, and the correction is unmeasured on the host it is about. P4 measured pilot-40M on node1 at micro-batch 32: 21.95 GB peak of 24 (8.5% headroom) and 341.9 ms per MICRO-batch. The unit is per micro-batch, which is not an assumption but the only reading under which the other two published figures hold — 3,014 x 2 x 0.3419 = 2,060.9 s/epoch -> 41.92 epochs/day -> 2.385 days — and it is the unit §5.4's own table uses (2,848 x 4 x 0.1811 = 2,063 s = 41.9/day for main-150M at §8.1's 16x4; 2,848 x 2 x 0.1357 = 773 s = 111.8/day = 21.5 h for the pilot at §8.2's 32x2, both reproducing §5.4's published pairs exactly). 8.5% headroom is not headroom on a card whose known lazy consumer (`ollama`) takes several GB the instant anyone sends it a request, which `flock` cannot prevent and the intruder poll can only record.
- **GAP-M5-007** (medium) blocks [] — §6's tactic-granularity masking cannot be switched on, and the corpus is why. `MdlmObjective` masks whole tactics with probability `p_tac` and needs per-example `spans` in the batch; `scmd.data.dataset.collate` ships `target`, `target_mask`, `proof`, `proof_mask`, `premise`, `premise_len`, `premise_mask`, `k` and `decls` — no spans — so `p_tac > 0` raises `ObjectiveError` and every run trains token-wise. This is the feature S5 spent 3.40% of the token budget on: isolating a pre-token-final `)` bought boundary exactness (`span_align_frac` 0.9609 -> 0.9967) whose only consumer is tactic-granular masking, and `leang2026pythagoras` is the reference §6 takes it from. Both R4 arms are affected identically, so the comparison is not confounded — what is lost is a §6 mechanism the pretraining runs will not exercise at all.
- **GAP-M5-009** (medium) blocks [] — `scmd.train.run.ShardSource.from_host` — the only path that reaches corpus_v2 — has never run. It needs `$data_root/corpus/extract_v2/records.jsonl` (707 MB) and `deps_v3/deps.jsonl`, neither of which exists on the development laptop, and the universe walk it performs is minutes of work. Every test in `test_train_run.py` that exercises the loop uses `SyntheticSource`, so the entrypoint is proven end to end (provenance, refusals, lease, supervision, checkpoints, resume, finalize) against batches of the right SHAPE and never against a real one. The failure this leaves open is not subtle — a wrong keyword, a renamed helper, a missing artifact — but it surfaces at run launch on node1 rather than here.
- **GAP-M5-011** (low) blocks [] — `supervise.loader_cpus` and `supervise.loader_workers` are declared in every config, carried into `RunSpec`, and acted on by nothing. `scmd.train.run.Runner` calls the batch source synchronously inside the optimizer step, so there is no dataloader, no workers, and no CPU-side overlap: `ScmdDataset.__getitem__` runs the full §7 assembly — the K draw, the tier mixture, the randomised names, the pointer relabel — for all 64 examples on the critical path of a 683.8 ms step, with the GPU idle for however long that takes. `plan/P5-train/objective.md` specifies 6 workers on P-cores 4-11 for exactly this reason, and the cost of not having them is unmeasured on the host it matters on. The synthetic source makes the omission invisible here, because drawing random tensors is microseconds.

## Gaps closed at this stage

- **GAP-M5-008** (medium) — `[S12].required_measurements` names `metrics.write_overhead_frac`, `metrics.query_ms` and `train.mfu_reported`, and there is no command that emits them. `tools/scoreboard.py` refuses `green` when a stage's required measurements are absent from the JSON handed to `make report`, and the `Makefile`'s own comment says where they come from: "produced by a MEASUREMENT command, not by the test suite". This is GAP-M5-003 (which added `scmd/train/cli.py` for S11's three figures) recurring one stage later for the same structural reason. S12 is therefore suite-green and not emittable as a stage.
  - closed by: —
- **GAP-M5-010** (low) — The supervision design in `plan/P5-train/objective.md` ("a 60 s intruder poll", a heartbeat) collides with `MetricStore`'s threading contract, and the collision would first appear at the worst possible moment. The store holds ONE `sqlite3` connection created in the trainer's thread and says so — "single-writer per process by design: the trainer logs, the dataloader workers do not" — and `sqlite3.connect` enforces it with `check_same_thread=True`. A poll thread calling `record_intruder` therefore raises `ProgrammingError` not at start-up, when it would be noticed, but at the FIRST intruder: hour 40 of 57, the exact event the poll exists to record, and the exception lands inside a supervisor thread whose contract is to swallow it.
  - closed by: —
- **GAP-M5-012** (medium) — torch's default thread count makes small-model CPU tests pathologically slow, and S12's tests were the first to run enough optimizer steps to make it fatal. Measured on hyperlolipop at the `PERM` tier (d = 48, K = 16, Lp = 14): ONE forward+backward costs 5,530 ms at torch's default 24 threads and 21 ms at 1 — a 263x penalty — and building the model costs 2.17 s against 0.20 s. The work is genuinely tiny, so every op pays a full 24-thread fork-join barrier and gets nothing back, and on a contended box the barriers serialise against every other process. `test_train_run.py` runs ~55 optimizer steps across its cpu_int tests; at the default that is roughly ten minutes for the file and a suite that does not terminate inside 600 s against the `unit` tier's 90 s contract.
  - closed by: —

## Do not proceed if

> The store is not crash-safe under SIGKILL; or the LOGGED grad norm is the post-clip value
> (`grad_norm_is_preclip`) — R8's detection signal is "sustained high gradient norms well past
> warm-up", and a post-clip norm is capped at 1.0 by construction, which makes a kill criterion
> undetectable.

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
