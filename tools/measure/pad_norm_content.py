"""`pad_norm = "content"` — the clip-rescale measurement A2 is pre-registered from (V6 generation 1).

    python tools/measure/pad_norm_content.py --run <trunk-or-control run> --config configs/<arm>.toml \
        [--step N] --pad-weight 0.1 --n-steps 32 --micro 16 --accum 4 --device cuda

It writes `$data_root/data/grad_diag/<run>/pad_norm_content.step_<n>.json` (or `--out`) and prints
the headline. It writes no stage report; its record carries ONE gate-shaped row, `A2_RATIO_KEY`
(`train.a2_clip_ratio_median`, the median `D_base / D_content` of the run checkpoint it read), which
the v6 draft block (`doc/v6-gates-draft-2026-10-19.toml`) requires under ruling R8: A2's `clip_norm`
is `1.0 x` that ratio, measured on an A0 trunk checkpoint BEFORE A2 launches.

WHAT IT MEASURES (`scmd.eval.graddiag.content_norm_report`). Under `pad_norm = "content"` the loss
is `Σ_all cw·(1/t)·CE / Σ_{content+pointer} (1/t)` — the numerator is `base`'s, the denominator
keeps only content and pointer positions (`scmd.model.objective.PAD_NORMS`). Per sampled STEP
(`--accum` micro-batches of `--micro` rows, the unit `Trainer.run_step` clips): `D_base`,
`D_content`, their ratio, and the pre-clip gradient norm `‖Σ_m ∇S_m‖ / Σ_m D_m` under both norms.
The headline is the MEDIAN ratio over steps and the two median norms.

**A2 MUST NOT LAUNCH BEFORE THIS HAS BEEN MEASURED ON ITS TRUNK / CONTROL CHECKPOINT.** Content is
~11-12% of the base denominator, so the norm `clip_norm` reads grows ~7x and `clip_norm = 1.0` fires
on most steps — a silent learning-rate change wearing a loss-normalisation's name (the same hazard
`weighted` carries at a 5x scale). The deck (`doc/v6beta-arms-2026-10-19.md` r3, decision 4 of
`doc/v6-gen1-implementation-2026-10-19.md`) pre-registers EITHER a `clip_norm` scaled by the median
`D_base / D_content` reported here OR a measured decision to keep 1.0 — before the arm's first step,
with this file's JSON as the evidence.

RAW weights, never EMA: the gradient the optimiser sees belongs to the raw weights. The objective is
the arm's DEFAULT weighting (`inv_t`, no class weight) with the config's `eos_terminator`, so the
classes are the arm's; the pad weight is the scheme's.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


#: Ruling R8 (2026-10-20): the measured ratio A2's clip is rescaled by, as a gate-shaped row.
A2_RATIO_KEY = "train.a2_clip_ratio_median"


def a2_ratio_row(rec: dict[str, Any]) -> dict[str, Any]:
    """The record's `train.a2_clip_ratio_median` row: the median `D_base / D_content` over the
    sampled steps (None when no step had content), `report` — the draft pre-registers what it is FOR
    (`a2_clip_norm_rule`), not a bound on it."""
    ratio = rec.get("median_ratio_d_base_over_d_content")
    return {"key": A2_RATIO_KEY, "measured": ratio, "verdict": "report" if ratio is not None else "fail",
            "source": (f"[m] tools/measure/pad_norm_content.py on run {rec.get('run')} step {rec.get('step')} "
                       f"({rec.get('host')}): median D_base/D_content over {rec.get('n_steps', '?')} sampled "
                       f"steps; A2's clip_norm = {rec.get('clip_norm')} x this = "
                       f"{rec.get('clip_norm_rescaled_by_median_ratio')} (ruling R8)")}


def main() -> int:
    import torch

    from scmd.common.paths import load_host_config
    from scmd.eval import graddiag as gd
    from scmd.eval.smoke import load_eval_model
    from scmd.model.objective import MdlmObjective
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.run import RunPaths, RunSpec, ShardSource

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--step", type=int, default=0, help="checkpoint step; 0 = newest valid")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--pad-weight", type=float, default=0.1,
                    help="the tail weight the A2 arm trains under (the scheme's numerator)")
    ap.add_argument("--n-steps", type=int, default=32, help="sampled optimizer steps")
    ap.add_argument("--micro", type=int, default=0, help="rows per micro-batch; 0 = the config's")
    ap.add_argument("--accum", type=int, default=0, help="micro-batches per step; 0 = the config's")
    ap.add_argument("--seed", type=int, default=20261019)
    ap.add_argument("--set", dest="sets", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    spec = RunSpec.load(Path(args.config), tuple(args.sets))
    dev = torch.device(args.device)
    micro = args.micro or spec.micro_batch
    accum = args.accum or spec.accum_steps
    t0 = time.time()
    src = ShardSource.from_host(cfg, spec, device=args.device, k_choices=spec.train_k_choices)
    train_rows = list(src.universe) if src.universe is not None else list(range(src.n_examples))
    rng = random.Random(args.seed)
    rows = rng.sample(train_rows, args.n_steps * accum * micro)
    model, _ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                        device=args.device, step=args.step or None)
    if str(meta.config_resolved.get("arm", "scmd")) != "scmd":
        raise SystemExit("the diffusion arm's measurement; checkpoint arm is "
                         f"{meta.config_resolved.get('arm')!r}")
    model.eval()
    for p in model.parameters():
        p.requires_grad_(True)
    params = [p for _, p in gd.named_trainable(model)]
    src.set_epoch(int(meta.epoch))
    obj = MdlmObjective(p_tac=spec.p_tac, seed=args.seed + int(meta.step),
                        eos_terminator=spec.eos_terminator)
    ac = (torch.autocast(device_type=dev.type, dtype=torch.bfloat16)
          if spec.autocast == "bf16" and dev.type == "cuda" else None)
    print(f"source {time.time() - t0:.0f}s · {args.n_steps} steps x {accum} x {micro} rows · "
          f"checkpoint step {meta.step}", file=sys.stderr)

    def steps():
        per_step = accum * micro
        for i in range(args.n_steps):
            chunk = rows[i * per_step:(i + 1) * per_step]
            yield [src(chunk[j * micro:(j + 1) * micro]) for j in range(accum)]

    rep = gd.content_norm_report(model, obj, steps(), params, pad_weight=args.pad_weight,
                                 autocast=ac)
    rec: dict[str, Any] = {
        "run": args.run, "step": int(meta.step), "epoch": int(meta.epoch), "config": args.config,
        "host": __import__("socket").gethostname(), "micro": micro, "accum": accum,
        "clip_norm": spec.clip_norm, "seed": args.seed, "wall_s": round(time.time() - t0, 1),
        "clip_norm_rescaled_by_median_ratio": (
            None if rep["median_ratio_d_base_over_d_content"] is None
            else spec.clip_norm * rep["median_ratio_d_base_over_d_content"]),
        **rep}
    rec["gate_row"] = a2_ratio_row(rec)
    ckpt_dir = RunPaths(cfg.run_dir(args.run)).ckpt
    out = Path(args.out) if args.out else (Path(cfg.data_root) / "data" / "grad_diag" / args.run
                                           / f"pad_norm_content.step_{meta.step}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, default=float), encoding="utf-8")
    print(f"median D_base/D_content = {rep['median_ratio_d_base_over_d_content']}  "
          f"pre-clip norm base {rep['median_grad_norm_preclip']['base']}  "
          f"content {rep['median_grad_norm_preclip']['content']}  "
          f"(clip {spec.clip_norm} -> {rec['clip_norm_rescaled_by_median_ratio']} if rescaled; "
          f"tail-only micro {rep['tail_only_micro']}; ckpt dir {ckpt_dir})", file=sys.stderr)
    print(f"-> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
