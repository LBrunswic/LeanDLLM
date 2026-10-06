"""Where a v5e training step spends its time: encoder forward, decoder forward + loss, backward,
on REAL batches of the run's view at each K bucket, eager (no compile) and compiled.

WHY. The 2026-10-06 throughput probe (`v5e_throughput.py`, RTX 5080) measured the ruled geometry
(2+9, slots packed to 256, length buckets) at ~0.95x the shipped step where the FLOP model of
`doc/v5e-review-2026-10-05.md` §5-§6 predicted ~0.37x. This splits the step so the gap has an
address: the packed encoder's per-width loop (one sync per width), graph breaks under compile, or
the decoder reading a memory larger than the model assumed.

Per bucket it records, over `--batches` micro-batches: the median ms of each phase (CUDA events),
the decoder memory length actually built (`Encoded.mem.shape[1]`, and its real-key count), the
encoder's real slot tokens, and the canvases. Read-only on the run: its source, objective and
model tier; no optimizer step is taken.

    python tools/measure/v5e_split_profile.py --config configs/pilot40m-v5e-none.toml \\
        --host <host> --set run.device=cuda --out split.json [--compile]
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

BUCKETS = (16, 32, 64, 128)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--host", required=True)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--batches", type=int, default=6)
    ap.add_argument("--rows", type=int, default=6000, help="rows sampled for the K pass")
    ap.add_argument("--compile", action="store_true", help="compile the model as the run would")
    args = ap.parse_args()

    import torch

    from scmd.common import config as config_mod
    from scmd.common.paths import load_host_config
    from scmd.model.objective import encode_batch
    from scmd.model.scmd import build, compile_model
    from scmd.train import run as R

    spec = R.RunSpec.from_resolved(config_mod.resolve(args.config, args.set))
    cfg = load_host_config(args.host)
    src = R.ShardSource.from_host(cfg, spec, device="cuda", v5e_ok=True)
    universe = list(src.universe if src.universe is not None else range(src.n_examples))
    rows = random.Random(0).sample(universe, min(args.rows, len(universe)))
    k_of = {r: src.final_k(0, r) for r in rows}
    model = build(spec.model_tier, dropout_dec=spec.dropout_dec).to("cuda")
    if spec.flex_cross_attention:
        model.use_flex_cross_attention(True)
    run_model = compile_model(model, mode="default") if args.compile else model
    obj = R._objective_for(spec)
    mb = spec.micro_batch

    def timed(fn):
        a, b = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
        a.record()
        out = fn()
        b.record()
        torch.cuda.synchronize()
        return out, a.elapsed_time(b)

    report = {"config": args.config, "sets": args.set, "model_tier": spec.model_tier,
              "compile": bool(args.compile), "flex": spec.flex_cross_attention,
              "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__,
              "cfg": {f: getattr(model.cfg, f) for f in ("d", "n_enc", "n_dec", "lt", "ly", "lp",
                                                        "slot_pack", "pool_own", "ptr_gate")},
              "per_k": {}}
    for k in BUCKETS:
        pool = [r for r, kk in k_of.items() if kk == k]
        random.Random(k).shuffle(pool)
        if len(pool) < mb:
            continue
        rec = {"enc_ms": [], "dec_ms": [], "bwd_ms": [], "total_ms": [], "mem_len": [],
               "mem_real": [], "slot_real_tokens": [], "lt": [], "ly": [], "lp": []}
        for i in range(args.batches + 2):                  # two warm-up batches, not recorded
            b = src(pool[(i * mb) % len(pool):][:mb] if len(pool) >= (i + 1) * mb
                    else pool[:mb])
            torch.cuda.synchronize()
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                enc, t_enc = timed(lambda: encode_batch(run_model, b))

                def dec():
                    c = obj.draw(b)
                    logits = run_model.decode(enc, c.y_noisy)
                    y0 = obj.target(b)
                    sel = c.masked
                    return torch.nn.functional.cross_entropy(
                        logits[sel].float(), y0[sel], reduction="sum")
                loss, t_dec = timed(dec)
            _, t_bwd = timed(lambda: loss.backward())
            run_model.zero_grad(set_to_none=True)
            if i < 2:
                continue
            rec["enc_ms"].append(t_enc)
            rec["dec_ms"].append(t_dec)
            rec["bwd_ms"].append(t_bwd)
            rec["total_ms"].append(t_enc + t_dec + t_bwd)
            rec["mem_len"].append(int(enc.mem.shape[1]))
            rec["mem_real"].append(float(enc.mem_mask.sum(1).float().mean()))
            rec["slot_real_tokens"].append(float(b["premise_len"].sum(1).float().mean()))
            rec["lt"].append(int(b["target"].shape[1]))
            rec["ly"].append(int(b["proof"].shape[1]))
            rec["lp"].append(int(b["premise"].shape[2]))
        report["per_k"][str(k)] = {key: (statistics.median(v) if v else None)
                                   for key, v in rec.items()}
        print(json.dumps({k: report["per_k"][str(k)]}), flush=True)
    Path(args.out).write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
