"""#11 StepTokensClaim: re-derive, per step, the canvases a gen-1 run's source drained, and the run's own price.

The micro-v6 run `micro-v6-scmd-20261020T225301Z-ec9ba533-8a4e0c37` (WP-L's run1 A) priced each step row with
`Runner.step_row` -> `_per_example_cost` (`scmd/train/run.py:2475-2505` @ ec9ba53 = :2517-2549 @ 47b70ba): the
canvases `V5eSource.__call__` appended since the last drain (`scmd/train/v5e.py:564-567`), each example at its REAL
lengths `t + s1 + ly`, averaged, times the step's `n_examples`.

This script rebuilds THAT run's source with the run's own code (`~/LeanDLLM-v6-wp-l-repin` @ ec9ba53, the commit the
run row records), its own config (`run1/configs/smoke.toml` + the smoke's CPU `--set`s; `config_hash` checked
against the run row) and a throwaway host whose data root symlinks the same view: `build_runner` exactly as
`cmd_run` calls it (so the in-loop eval design is built through the same source, as in the run), then the
trainer's own stream, step by step — `stream.at_step`, `next_epoch` when exhausted, `take(micro_batch)` per
accumulation slot, `make_batch(idx)` (= the source) — WITHOUT a forward or a backward (the stream reads no
weights), and drains the canvases after each step as `_per_example_cost` does.

Writes one JSON document (sorted keys): the canvases drained before step 1 ("pre", what the source served while
the runner was built), and per step `n_examples` and the drained canvases `[ly, [[t, s1, s2, kr], ...]]`, plus
the Python price `tokens` (`n_examples * (tok / n)`, the run's float expression) for a cross-check.

    systemd-run --user --scope -p MemoryMax=16G nice -n 10 env PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES= \
        ~/miniconda3/envs/scmd/bin/python lean/scmd-lp/tools/evidence/step_canvases.py \
        --out /data/scmd/scratch/v6/lp-evidence/step_canvases.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path("/home/maxbrain/LeanDLLM-v6-wp-l-repin")
RUN1 = Path("/data/scmd/scratch/v6/wp-l-smoke/run1")
RUN_ID = "micro-v6-scmd-20261020T225301Z-ec9ba533-8a4e0c37"
CONFIG_HASH = "8a4e0c374c22e12b936f0b5f67a07f5a8c944273f607aea0c52c98e077faf1f8"
SETS = ["run.device=cpu", "perf.compile_model=false", "perf.flex_cross_attention=false",
        "precision.autocast=fp32", "optim.warmup_steps=10", "optim.micro_batch=4", "optim.accum_steps=2"]
HOST = "smokebox"


def make_box(out: Path) -> None:
    data = out / "box"
    d = out / "cfg" / "hosts"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{HOST}.toml").write_text(
        f'[host]\nname = "{HOST}"\nrole = "dev"\n'
        f'[paths]\ndata_root = "{data}"\n[lean]\nenabled = false\n'
        '[gpu]\nindex = 0\nname = "NVIDIA GeForce RTX 4090"\nvram_gb = 24\ntiers_allowed = []\n'
        f'lock_path = "{data / "locks" / "gpu0.lock"}"\n', encoding="utf-8")
    for rel in ("shards/corpus_v6_ml_view", "scratch/tree-train/sidecar"):
        src = RUN1 / "box" / rel
        link = data / rel
        link.parent.mkdir(parents=True, exist_ok=True)
        if src.is_symlink() and not link.is_symlink():
            link.symlink_to(src.resolve())
    os.environ.update({"SCMD_CONFIG_DIR": str(out / "cfg"), "SCMD_HOST": HOST, "PYTHONNOUSERSITE": "1",
                       "CUDA_VISIBLE_DEVICES": ""})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--steps", type=int, default=300)
    ap.add_argument("--work", default="/data/scmd/scratch/v6/lp-evidence/step_canvases_box")
    a = ap.parse_args()
    work = Path(a.work)
    if work.exists() and any((work / "box").glob("runs/*")):
        raise SystemExit(f"{work} already holds a run; remove it first (the store refuses a re-logged id)")
    make_box(work)
    sys.path.insert(0, str(REPO))
    os.chdir(REPO)
    from scmd.common.paths import load_host_config
    from scmd.train import metrics as metrics_mod
    from scmd.train.run import RunSpec, build_runner

    spec = RunSpec.load(str(RUN1 / "configs" / "smoke.toml"), SETS)
    if spec.config_hash() != CONFIG_HASH:
        raise SystemExit(f"config_hash {spec.config_hash()} != the run row's {CONFIG_HASH}")
    cfg = load_host_config(HOST)
    store = metrics_mod.MetricStore.for_host(cfg)
    runner = build_runner(spec, cfg, store=store, run_id="lp-evidence-step-canvases", gate=False)
    try:
        runner.refuse_stale_index()
        pre = runner._drain_canvases()
        runner._drain_shapes()
        tr = runner.trainer
        rows = []
        for s in range(a.steps):
            tr.stream.at_step(s)
            if tr.stream.exhausted:
                tr.stream.next_epoch()
            n = 0
            for _ in range(tr.cfg.accum_steps):
                idx = tr.stream.take(tr.cfg.micro_batch)
                if not idx:
                    break
                tr.make_batch(idx)
                n += len(idx)
            canv = runner._drain_canvases()
            runner._drain_shapes()
            allc = (pre if s == 0 else []) + canv
            tok, m = 0.0, 0
            for ly, ex in allc:
                for t, s1, _s2, _kr in ex:
                    tok += t + s1 + ly
                    m += 1
            rows.append({"step": s + 1, "n_examples": n, "canvases": [[int(ly), [list(map(int, e)) for e in ex]]
                                                                     for ly, ex in canv],
                         "tokens": n * (tok / max(m, 1))})
        doc = {"format": "scmd-lp-evidence/step-canvases/1", "run_id": RUN_ID, "config_hash": spec.config_hash(),
               "repo": str(REPO), "sets": SETS, "micro_batch": tr.cfg.micro_batch,
               "accum_steps": tr.cfg.accum_steps,
               "pre": [[int(ly), [list(map(int, e)) for e in ex]] for ly, ex in pre], "steps": rows}
        Path(a.out).write_text(json.dumps(doc, sort_keys=True) + "\n", encoding="utf-8")
        # the cross-check against the run's own journal
        logged = {}
        for ln in (RUN1 / "box" / "runs" / RUN_ID / "metrics.jsonl").read_text().splitlines():
            j = json.loads(ln)
            if j.get("kind") == "step":
                logged[int(j["step"])] = j["tokens"]
        same = sum(1 for r in rows if logged.get(r["step"]) == r["tokens"])
        print(json.dumps({"steps": len(rows), "pre_batches": len(pre),
                          "pre_examples": sum(len(ex) for _, ex in pre),
                          "python_price_equals_journal": same}))
    finally:
        runner.close()


if __name__ == "__main__":
    main()
