"""The v5e smoke ladder's throughput and VRAM probe: one model tier, per K bucket, on a real view.

`[S43f]` pre-registers a fallback: if one run would take more than 2.4 days on an RTX 5080, every
arm trains 60 epochs instead of 100. Deciding it needs three measured things and nothing else:
  1. the optimizer step's time and the card's peak VRAM AT EACH K BUCKET {16, 32, 64, 128}, at the
     config's micro-batch and accumulation, with its `[perf]` switches (compile, flex);
  2. the data side: assembling and collating a micro-batch on this host's CPU (the source runs
     inside the step: GAP-M5-011, no prefetcher), and the K-bucket pass at each epoch's start;
  3. the K mix of the view.
The step is the training step itself: the run's objective (`run._objective_for`), the run's
optimizer (`loop.build_optimizer`), its clip and its EMA update, on batches the run's own source
(`ShardSource.from_host`, the v5e path) assembles from rows whose K is the bucket being timed.

    python tools/measure/v5e_throughput.py --config configs/pilot40m-v5e-none.toml --host <host> \\
        --set data.shard=... --set data.view_id=... --set data.n_examples=... --out probe.json

A cross-host figure: a step time from this card is this card's (the host files' borrowed-host
paragraph); nothing here is an `[m] node1` number.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

BUCKETS = (16, 32, 64, 128)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--host", required=True)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--warmup", type=int, default=3, help="optimizer steps per K before timing")
    ap.add_argument("--steps", type=int, default=8, help="timed optimizer steps per K")
    ap.add_argument("--kpass-rows", type=int, default=4000,
                    help="rows the K-bucket pass is timed over (0 = the whole universe)")
    ap.add_argument("--buckets", default=",".join(map(str, BUCKETS)))
    args = ap.parse_args(argv)

    import torch

    from scmd.common import config as config_mod
    from scmd.common.paths import load_host_config
    from scmd.model.scmd import build, compile_model
    from scmd.train import run as R
    from scmd.train.loop import build_optimizer, clip_grads_
    from scmd.train.ema import Ema

    spec = R.RunSpec.from_resolved(config_mod.resolve(args.config, args.set))
    cfg = load_host_config(args.host)
    if not torch.cuda.is_available():
        raise SystemExit("a throughput probe needs the card")
    lease = R.daemon_mod.GpuLease.for_host(cfg, run_id="v5e-throughput-probe", arm="measure",
                                           tier="measure")
    lease.acquire()
    try:
        src = R.ShardSource.from_host(cfg, spec, device="cuda", v5e_ok=True)
        universe = list(src.universe if src.universe is not None else range(src.n_examples))

        # ── the K mix, and the K-bucket pass's cost per row ─────────────────────────────────────
        # A seeded sample, not the first rows: the view is in module order (see `batches_for`).
        rows_k = (universe if not args.kpass_rows else
                  random.Random(0).sample(universe, min(args.kpass_rows, len(universe))))
        t0 = time.perf_counter()
        k_of = {r: src.final_k(0, r) for r in rows_k}
        kpass_s = time.perf_counter() - t0
        mix = Counter(k_of.values())

        # ── the model, the objective, the optimizer: the run's own ──────────────────────────────
        # `causal` as `run.build_runner` passes it: the AR arm's objective refuses a bidirectional
        # model at its first step (WP-M V14-01), so without it the causal arm could not be priced.
        model = build(spec.model_tier, causal=(spec.arm == "ar"),
                      dropout_dec=spec.dropout_dec).to("cuda")
        if spec.flex_cross_attention:
            model.use_flex_cross_attention(True)
        if spec.compile_model:
            model = compile_model(model, mode="default")
        obj = R._objective_for(spec)
        tcfg = spec.train_config(tokens_per_example=model.cfg.mem_len + model.cfg.ly)
        opt = build_optimizer(model, tcfg)
        ema = Ema(model, decay=spec.ema_decay)
        params = [p for p in model.parameters() if p.requires_grad]
        mb, acc = spec.micro_batch, spec.accum_steps

        def batches_for(k: int, n: int) -> tuple[list[Any], list[float]]:
            rows = [r for r, kk in k_of.items() if kk == k]
            # Seeded shuffle: the view is in module order, and with length-bucketed canvases a run
            # of neighbouring rows would time one module's proof lengths, not the bucket's mix.
            random.Random(k).shuffle(rows)
            if len(rows) < mb:
                return [], []
            out, data_ms = [], []
            i = 0
            for _ in range(n):
                idx = [rows[(i + j) % len(rows)] for j in range(mb)]
                i += mb
                torch.cuda.synchronize()
                t = time.perf_counter()
                b = src(idx)
                torch.cuda.synchronize()
                data_ms.append((time.perf_counter() - t) * 1e3)
                out.append(b)
            src.drain_shapes()
            return out, data_ms

        def opt_step(micro: list[Any]) -> None:
            # `Trainer.run_step`'s arithmetic: backward each micro-batch's weighted SUM, scale the
            # gradients once by 1 / sum(denom), clip, step, EMA.
            opt.zero_grad(set_to_none=True)
            denom = 0.0
            for b in micro:
                with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                    terms = obj(model, b)
                terms.loss_sum.backward()
                denom += float(terms.denom)
            with torch.no_grad():
                for p in params:
                    if p.grad is not None:
                        p.grad.mul_(1.0 / max(denom, 1e-12))
            clip_grads_(params, spec.clip_norm)
            opt.step()
            ema.update(model)

        report: dict[str, Any] = {
            "config": args.config, "sets": args.set, "model_tier": spec.model_tier,
            "micro_batch": mb, "accum_steps": acc, "compile": spec.compile_model,
            "flex": spec.flex_cross_attention, "gpu": torch.cuda.get_device_name(0),
            "torch": torch.__version__, "host": cfg.name,
            "n_train_rows": len(universe), "kpass_rows": len(rows_k),
            "kpass_ms_per_row": 1e3 * kpass_s / max(1, len(rows_k)),
            "k_mix": {str(k): mix.get(k, 0) / max(1, len(rows_k)) for k in BUCKETS},
            "per_k": {}}
        for k in (int(x) for x in args.buckets.split(",")):
            micro, data_ms = batches_for(k, acc)
            if not micro:
                report["per_k"][str(k)] = {"skipped": f"fewer than {mb} rows at K = {k}"}
                continue
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            torch.cuda.synchronize()
            t = time.perf_counter()
            for _ in range(args.warmup):
                opt_step(micro)
            torch.cuda.synchronize()
            warm_s = time.perf_counter() - t
            times = []
            for _ in range(args.steps):
                torch.cuda.synchronize()
                t = time.perf_counter()
                opt_step(micro)
                torch.cuda.synchronize()
                times.append((time.perf_counter() - t) * 1e3)
            report["per_k"][str(k)] = {
                "step_ms_median": statistics.median(times), "step_ms_min": min(times),
                "step_ms_max": max(times), "micro_ms_median": statistics.median(times) / acc,
                "warmup_s": warm_s, "peak_alloc_gb": torch.cuda.max_memory_allocated() / 1e9,
                "peak_reserved_gb": torch.cuda.max_memory_reserved() / 1e9,
                "data_ms_per_micro_median": statistics.median(data_ms),
                "data_ms_per_example": statistics.median(data_ms) / mb,
                "batch_k": int(micro[0]["premise"].shape[1])}
            print(json.dumps({k: report["per_k"][str(k)]}), flush=True)
        report["card_total_gb"] = torch.cuda.get_device_properties(0).total_memory / 1e9
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({"wrote": args.out}))
    finally:
        lease.release()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
