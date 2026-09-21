"""AFP / effective-steps on a REAL checkpoint — `scmd/eval/diagnostics.py`'s first live run.

    python tools/measure/afp_probe.py --run s29-main150m --config configs/main150m.toml \
        --variants baseline,C1_quota_over_eligible --draws 8 --steps 32 \
        --out /data/scmd/data/ceiling_v1/afp-s29.json

NOT A GATED MEASUREMENT. `afp`, `effective_steps` and `kendall_tau_b` (Eq. (6)/(7) of
`zhong2026parallelism`, S14-verified against hand-derived orders) have never been computed on a
real model — `grep afp reports/*.md` returns only the hand fixture. `Sampled.resolved_at` carries
the finalisation step per position on every draw; `sampler_screen.py` computes it and then strips
it from the JSONL (`screen_one`, `if k != "resolved_at"`), so the quantity has always been produced
and never persisted. This driver draws a small number of trajectories through the SAME setup path
(`RunSpec` → `ShardSource` → `probe_targets` → `load_eval_model` → `sampler_for`) and reports the
diagnostics per variant, over all `Ly` positions and over the live prefix (positions before the
first `<pad>` of the final canvas — `structural_row`'s own definition of the live region).

What it answers (H11 of `doc/ceiling-review-2026-08.md`): whether the shipped 32 steps at Ly = 384
bind at all — `_quota`'s docstring predicts `effective_steps` far below `steps` for the baseline
`block` domain — and what a 64-step draw buys in finalisation order.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

from scmd.common.paths import load_host_config          # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--variants", default="baseline,C1_quota_over_eligible")
    ap.add_argument("--names-from", default="/data/scmd/data/s17_v1/stageA-names.jsonl")
    ap.add_argument("--split", default="file")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--draws", type=int, default=8)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--chunk", type=int, default=16)
    ap.add_argument("--at-step", type=int, default=0)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    import torch                                        # noqa: E402

    from scmd.common.schemas import PAD_ID              # noqa: E402
    from scmd.data.splits import load_assignment        # noqa: E402
    from scmd.eval.diagnostics import afp, effective_steps, kendall_tau_b  # noqa: E402
    from scmd.eval.smoke import load_eval_model, probe_targets            # noqa: E402
    from scmd.eval.variants import sampler_for          # noqa: E402
    from scmd.train.run import RunSpec, ShardSource     # noqa: E402

    cfg = load_host_config()
    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device=args.device)
    ds, reader = src.base.epoch(0), src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)
    names = [json.loads(ln)["decl"]
             for ln in Path(args.names_from).read_text(encoding="utf-8").splitlines() if ln.strip()]
    rows = probe_targets(reader.decls, assignment, split=args.split, n=args.n, seed=spec.seed,
                         side="test", names_from=names)
    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                      step=(int(args.at_step) or None), device=args.device)

    out: dict = {"_doc": "AFP/effective-steps on a real checkpoint (EMA), per variant. "
                         "NOT A GATED MEASUREMENT.",
                 "run": args.run, "config": args.config, "step": int(getattr(meta, "step", 0) or 0),
                 "n_targets": len(rows), "draws": args.draws, "temperature": args.temperature,
                 "steps": args.steps, "host": cfg.name, "variants": {}}
    gen = torch.Generator(device=args.device)
    with ema.average_parameters(model):
        for variant in [v.strip() for v in args.variants.split(",") if v.strip()]:
            sampler = sampler_for(variant, "scmd", steps=args.steps,
                                  temperature=args.temperature)
            gen.manual_seed(int(spec.seed))
            stats: dict[str, list[float]] = {k: [] for k in
                                             ("afp_all", "eff_steps_all", "afp_live",
                                              "eff_steps_live", "tau_b_live", "n_live")}
            for draw in range(args.draws):
                for lo in range(0, len(rows), args.chunk):
                    batch = src(rows[lo:lo + args.chunk])
                    sampled = sampler.sample(model, batch, generator=gen)
                    y, res = sampled.y, sampled.resolved_at
                    for j in range(y.shape[0]):
                        steps_all = [int(s) for s in res[j].tolist()]
                        ids = [int(t) for t in y[j].tolist()]
                        pads = [i for i, x in enumerate(ids) if x == PAD_ID]
                        first_pad = pads[0] if pads else len(ids)
                        live = steps_all[:first_pad]
                        stats["afp_all"].append(afp(steps_all))
                        stats["eff_steps_all"].append(effective_steps(steps_all))
                        stats["n_live"].append(len(live))
                        if live:
                            stats["afp_live"].append(afp(live))
                            stats["eff_steps_live"].append(effective_steps(live))
                            if len(live) > 1:
                                tb = kendall_tau_b(live)
                                if tb == tb:            # all-tied vectors return NaN; drop them
                                    stats["tau_b_live"].append(tb)
            out["variants"][variant] = {
                k: {"mean": round(statistics.fmean(v), 4),
                    "median": round(statistics.median(v), 4), "n": len(v)}
                for k, v in stats.items() if v}
            r = out["variants"][variant]
            print(f"{variant:28s} eff_steps_all {r['eff_steps_all']['mean']:.1f}/{args.steps} "
                  f"eff_steps_live {r.get('eff_steps_live', {}).get('mean', 0):.2f} "
                  f"afp_live {r.get('afp_live', {}).get('mean', 0):.2f} "
                  f"tau_b_live {r.get('tau_b_live', {}).get('mean', 0):+.3f} "
                  f"n_live {r['n_live']['mean']:.1f}")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
        print(f"-> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
