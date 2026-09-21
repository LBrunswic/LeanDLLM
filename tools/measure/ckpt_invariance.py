"""Permutation invariance on a TRAINED checkpoint — GAP-M3-003's own named follow-up.

    python tools/measure/ckpt_invariance.py --run s29-main150m --config configs/main150m.toml \
        --dtypes bf16,fp32 --out /data/scmd/data/ceiling_v1/invariance-s29.json

NOT A GATED MEASUREMENT. `scmd.model.cli invariance` measures `build(tier)` — an untrained init —
and GAP-M3-003 (`reports/gaps/S9.json`) records bf16 `argmax_agree = 0.995469` at the MAIN tier
there, with its own `fix` field naming the measurement that matters and that S9 could not take:
the same statistic on a trained checkpoint, where the logit gaps are real rather than noise-floor.
This driver is that measurement: `load_eval_model` (the exact loader every eval campaign uses),
EMA weights, then `permutation_invariance` verbatim per seed with the worst case reported, exactly
as `invariance_over_seeds` reduces it.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config           # noqa: E402
from scmd.eval.smoke import load_eval_model              # noqa: E402
from scmd.model.cli import permutation_invariance        # noqa: E402
from scmd.train.run import RunSpec                       # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--step", type=int, default=0, help="0 = the newest valid checkpoint")
    ap.add_argument("--dtypes", default="bf16,fp32")
    ap.add_argument("--perms", type=int, default=200)
    ap.add_argument("--seeds", default="0,1,2", help="worst case is reported, never the first")
    ap.add_argument("--chunk", type=int, default=8)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    spec = RunSpec.load(Path(args.config))
    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       step=(int(args.step) or None), device=args.device)
    seeds = tuple(int(s) for s in args.seeds.split(",") if s.strip())
    out: dict = {"_doc": "permutation invariance on a TRAINED checkpoint (EMA weights) — "
                         "GAP-M3-003's follow-up. NOT A GATED MEASUREMENT.",
                 "run": args.run, "config": args.config, "tier": spec.model_tier,
                 "step": int(getattr(meta, "step", 0) or 0), "perms": args.perms, "seeds": list(seeds),
                 "host": cfg.name, "dtypes": {}}
    with ema.average_parameters(model):
        for dt in args.dtypes.split(","):
            runs = []
            for seed in seeds:
                t0 = time.perf_counter()
                r = permutation_invariance(model, perms=args.perms, dtype=dt,
                                           device=args.device, seed=seed, chunk=args.chunk)
                r["seed"], r["wall_s"] = seed, round(time.perf_counter() - t0, 2)
                runs.append(r)
            worst = dict(max(runs, key=lambda r: r["rel_err"]))
            worst["rel_err"] = max(r["rel_err"] for r in runs)
            worst["argmax_agree"] = min(r["argmax_agree"] for r in runs)
            worst["argmax_agree_modulo_ties"] = min(r["argmax_agree_modulo_ties"] for r in runs)
            worst["disagreements"] = sum(r["disagreements"] for r in runs)
            worst["per_seed"] = {r["seed"]: {"rel_err": r["rel_err"],
                                             "argmax_agree": r["argmax_agree"]} for r in runs}
            out["dtypes"][dt] = worst
            print(f"{dt:5s} rel_err={worst['rel_err']:.3e} "
                  f"argmax_agree={worst['argmax_agree']:.6f} "
                  f"(mod ties {worst['argmax_agree_modulo_ties']:.6f}, "
                  f"{worst['disagreements']} disagreeing)")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
        print(f"-> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
