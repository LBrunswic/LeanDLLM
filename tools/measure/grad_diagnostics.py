"""P17 Phase 0 — gradient and curvature diagnostics on trained checkpoints (`scmd.eval.graddiag`).

    python tools/measure/grad_diagnostics.py --run s17-pilot40m-scmd --config configs/pilot40m.toml \
        --steps 2638,10552,42208,263800

NOT A GATED MEASUREMENT: it writes no `measurements.json` and satisfies no `required_measurement`.
Its numbers feed the pre-registered rules in `tests/fixtures/p17_prereg.json` that choose the pad
weights, CART's `p`, the learning rate and which optimiser arms run.

WHAT IT MEASURES, per checkpoint (see `scmd/eval/graddiag.py` for every estimator):
  D1/D1b  scheme gradients on TRAIN rows (the gradient the optimiser saw): the base objective, its
          content / pointer / tail components, each pad weight under both denominators, each CART p —
          and their Adam-preconditioned cosines with the base, content-only and pointer-only steps;
          the class loss-mass split (reproduces `pad_share.py`'s 1.2% as a sanity check).
  D2/D3   noise scale per scheme and group (small = `--b-small`, big = small x `--smalls-per-big`),
          GSNR per group for the base objective.
  D4      λ_max(H) and λ_max(P^-1/2 H P^-1/2) on a fixed batch, against 38/η and 2/η. Autograd HVP
          needs eager fp32 + the MATH SDPA kernel (flex/compile/flash cannot double-backward);
          `--hvp fd` uses finite differences instead.
  D5      line probe along the checkpoint's own Adam update.
  D6      Adam-state readout.
  D7      SAM sharpness gap on train and held-out rows.

RAW weights, never EMA: the optimiser state belongs to the raw weights, and the step being diagnosed
is the one the raw weights take.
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


def main() -> int:
    import torch
    from torch.nn.attention import SDPBackend, sdpa_kernel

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
    ap.add_argument("--steps", default="", help="comma-separated checkpoint steps; '' = newest")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--b-small", type=int, default=8)
    ap.add_argument("--smalls-per-big", type=int, default=8)
    ap.add_argument("--n-big", type=int, default=32)
    ap.add_argument("--pad-weights", default="1,0.3,0.1,0.03,0.01")
    ap.add_argument("--cart-ps", default="0.05,0.1,0.2,0.5")
    ap.add_argument("--store", default="", help="device for the running sums ('' = model device, "
                                                "'cpu' for a 16 GB card)")
    ap.add_argument("--curv-rows", type=int, default=32)
    ap.add_argument("--curv-micro", type=int, default=4)
    ap.add_argument("--hvp", choices=("autograd", "fd", "both", "none"), default="autograd")
    ap.add_argument("--power-iters", type=int, default=20)
    ap.add_argument("--skip-grad-stats", action="store_true")
    ap.add_argument("--seed", type=int, default=20260916)
    ap.add_argument("--set", dest="sets", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--tag", default="", help="suffix for the output file (step_<n>.<tag>.json), so "
                                              "a second pass on one checkpoint cannot overwrite the "
                                              "first; tools/p17_rules.py merges them")
    args = ap.parse_args()

    cfg = load_host_config()
    spec = RunSpec.load(Path(args.config), tuple(args.sets))
    dev = torch.device(args.device)
    ckpt_dir = RunPaths(cfg.run_dir(args.run)).ckpt
    have = sorted(int(p.stem.split("_")[-1]) for p in ckpt_mod.list_checkpoints(ckpt_dir))
    if not have:
        raise SystemExit(f"no checkpoints under {ckpt_dir}")
    steps = [int(x) for x in args.steps.split(",") if x.strip()] or [have[-1]]
    missing = [s for s in steps if s not in have]
    if missing:
        raise SystemExit(f"steps {missing} not among {len(have)} checkpoints ({have[0]}…{have[-1]})")
    out_dir = Path(args.out_dir) if args.out_dir else Path(cfg.data_root) / "data" / "grad_diag" / args.run
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    src = ShardSource.from_host(cfg, spec, device=args.device, k_choices=spec.train_k_choices)
    train_rows = list(src.universe) if src.universe is not None else list(range(src.n_examples))
    tr = set(train_rows)
    n_all = len(src.base) if hasattr(src.base, "__len__") else len(src.ds)
    held_rows = [i for i in range(n_all) if i not in tr]
    rng = random.Random(args.seed)
    need = args.b_small * args.smalls_per_big * args.n_big
    grad_rows = rng.sample(train_rows, need)
    curv_train = rng.sample(train_rows, args.curv_rows)
    curv_held = rng.sample(held_rows, args.curv_rows) if held_rows else []
    print(f"source {time.time() - t0:.0f}s · train {len(train_rows)} · held-out {len(held_rows)}",
          file=sys.stderr)

    schemes = gd.default_schemes(tuple(float(x) for x in args.pad_weights.split(",")),
                                 tuple(float(x) for x in args.cart_ps.split(",")))
    for step in steps:
        rec = run_one(args, cfg, spec, src, step, schemes, grad_rows, curv_train, curv_held,
                      torch, gd, load_eval_model, ckpt_mod, RunPaths, MdlmObjective,
                      sdpa_kernel, SDPBackend, dev)
        dest = out_dir / (f"step_{step}.{args.tag}.json" if args.tag else f"step_{step}.json")
        dest.write_text(json.dumps(rec, indent=1, default=float), encoding="utf-8")
        print(f"-> {dest}", file=sys.stderr)
    return 0


def run_one(args: Any, cfg: Any, spec: Any, src: Any, step: int, schemes: Any, grad_rows: Any,
            curv_train: Any, curv_held: Any, torch: Any, gd: Any, load_eval_model: Any,
            ckpt_mod: Any, RunPaths: Any, MdlmObjective: Any, sdpa_kernel: Any, SDPBackend: Any,
            dev: Any) -> dict[str, Any]:
    t0 = time.time()
    model, _ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                        device=args.device, step=step)
    arm = str(meta.config_resolved.get("arm", "scmd"))
    if arm != "scmd":
        raise SystemExit(f"the diffusion arm's diagnostics; checkpoint arm is {arm!r}")
    model.eval()
    for p in model.parameters():
        p.requires_grad_(True)
    loaded = ckpt_mod.load(ckpt_mod.stem_for(RunPaths(cfg.run_dir(args.run)).ckpt, step),
                           map_location="cpu")
    adam = gd.adam_state_from_checkpoint(loaded, model, weight_decay=spec.weight_decay, device=dev)
    del loaded
    named = gd.named_trainable(model)
    names = [n for n, _ in named]
    params = [p for _, p in named]
    groups = [gd.group_of(n, p) for n, p in named]
    src.set_epoch(int(meta.epoch))
    rec: dict[str, Any] = {"run": args.run, "step": step, "epoch": int(meta.epoch),
                           "lr_at_step": adam.lr, "beta1": adam.beta1, "beta2": adam.beta2,
                           "eps": adam.eps, "peak_lr": spec.peak_lr, "config": args.config,
                           "host": __import__("socket").gethostname(),
                           "rows": {"grad": len(grad_rows), "curv": len(curv_train)},
                           "thresholds_at_step": gd.stability_thresholds(adam.lr, adam.beta1),
                           "thresholds_at_peak": gd.stability_thresholds(spec.peak_lr, adam.beta1)}
    def mark(phase: str) -> None:
        if dev.type == "cuda":
            rec.setdefault("cuda_peak_allocated_gb_by_phase", {})[phase] = round(
                torch.cuda.max_memory_allocated(dev) / 1e9, 3)
            print(f"  step {step} · {phase} · peak {rec['cuda_peak_allocated_gb_by_phase'][phase]} GB"
                  f" · {time.time() - t0:.0f}s", file=sys.stderr)

    obj = MdlmObjective(p_tac=spec.p_tac, seed=args.seed + step)
    ac = torch.autocast(device_type=dev.type, dtype=torch.bfloat16) if spec.autocast == "bf16" \
        and dev.type == "cuda" else None

    # ── D1–D3 ────────────────────────────────────────────────────────────────────────────────────
    if not args.skip_grad_stats:
        store = torch.device(args.store) if args.store else None
        acc = gd.Accumulator(names=names, params=params, schemes=schemes, store=store)
        stats: dict[str, float] = {}
        per_big = args.b_small * args.smalls_per_big
        for bi in range(args.n_big):
            rows = grad_rows[bi * per_big:(bi + 1) * per_big]
            # A GENERATOR, so one small batch's gradients exist at a time (see `add_big`).
            smalls = (gd.scheme_gradients(model, obj, src(rows[si * args.b_small:(si + 1) * args.b_small]),
                                          params, schemes, autocast=ac, stats=stats)
                      for si in range(args.smalls_per_big))
            acc.add_big(smalls)
            if bi % 4 == 0:
                print(f"  step {step} · big {bi + 1}/{args.n_big} · {time.time() - t0:.0f}s",
                      file=sys.stderr)
        tot_mass = sum(v for k, v in stats.items() if k.startswith("mass_"))
        tot_w = sum(v for k, v in stats.items() if k.startswith("weight_"))
        rec["class_split"] = {
            nm: {"mass_frac": stats[f"mass_{nm}"] / tot_mass, "weight_frac": stats[f"weight_{nm}"] / tot_w,
                 "loss": stats[f"mass_{nm}"] / stats[f"weight_{nm}"] if stats[f"weight_{nm}"] else None,
                 "n": stats[f"n_{nm}"]}
            for nm in ("content", "pointer", "eos", "tail")}
        rec["schemes"] = gd.predict_schemes(acc, adam)
        rec["noise_scale"] = {nm: gd.noise_scale(m, args.b_small, per_big)
                              for nm, m in acc.moments.items()}
        rec["gsnr"] = gd.gsnr(acc.moments["base"], groups)
        mark("grad_stats")
        if dev.type == "cuda":
            rec["cuda_peak_allocated_gb_grad_stats"] = round(torch.cuda.max_memory_allocated(dev) / 1e9, 3)
        del acc
        torch.cuda.empty_cache() if dev.type == "cuda" else None
    rec["adam"] = gd.adam_readout(adam, groups, tokens_per_step=float(spec.effective_batch))

    # ── D4, D5, D7 on fixed batches, fp32, MATH attention ───────────────────────────────────────
    def closure_over(rows: list[int], seed: int) -> Any:
        o = MdlmObjective(p_tac=spec.p_tac, seed=seed)
        micro = []
        for i in range(0, len(rows), args.curv_micro):
            b = src(rows[i:i + args.curv_micro])
            micro.append((b, o.draw(b)))
        denom = 0.0
        with torch.no_grad():
            for b, c in micro:
                denom += o.terms(model, b, corruption=c).denom
        return o, micro, denom

    def full_loss(o: Any, micro: Any, denom: float) -> Any:
        """Scalar loss over all micro-batches. NO-GRAD USE ONLY (the line probe): with grad it would
        hold every micro-batch's graph at once."""
        tot = 0.0
        for b, c in micro:
            tot += float(o.terms(model, b, corruption=c).loss_sum) / denom
        return torch.tensor(tot)

    def micro_losses(o: Any, micro: Any, denom: float) -> list[Any]:
        return [lambda b=b, c=c: o.terms(model, b, corruption=c).loss_sum / denom for b, c in micro]


    with sdpa_kernel(SDPBackend.MATH):
        o, micro, denom = closure_over(curv_train, args.seed + 1)
        if args.hvp != "none":
            def op_for(kind: str) -> Any:
                def op(v: list[Any]) -> list[Any]:
                    out = [torch.zeros_like(p) for p in params]
                    for b, c in micro:
                        f = lambda b=b, c=c: o.terms(model, b, corruption=c).loss_sum / denom  # noqa: E731
                        hv = gd.hvp_autograd(f, params, v) if kind == "autograd" else gd.hvp_fd(f, params, v)
                        for a, h in zip(out, hv, strict=True):
                            a.add_(h)
                    return out
                return op
            curv: dict[str, Any] = {}
            kinds = ("autograd", "fd") if args.hvp == "both" else (args.hvp,)
            for kind in kinds:
                tk = time.time()
                raw = gd.power_iteration(op_for(kind), params, iters=args.power_iters)
                pre = gd.power_iteration(gd.preconditioned(op_for(kind), adam.v_hat, adam.eps),
                                         params, iters=args.power_iters)
                curv[kind] = {"raw": raw, "preconditioned": pre, "wall_s": round(time.time() - tk, 1),
                              "S_over_adam_threshold_at_step": pre["lambda_max"] /
                              rec["thresholds_at_step"]["adam_threshold"],
                              "S_over_adam_threshold_at_peak": pre["lambda_max"] /
                              rec["thresholds_at_peak"]["adam_threshold"],
                              "raw_over_gd_threshold_at_step": raw["lambda_max"] /
                              rec["thresholds_at_step"]["gd_threshold"]}
                print(f"  step {step} · {kind} λ_H {raw['lambda_max']:.4g} · "
                      f"λ_P {pre['lambda_max']:.4g} · {curv[kind]['wall_s']}s", file=sys.stderr)
            rec["curvature"] = curv
            mark("curvature")
        # D5 — along the checkpoint's own Adam update
        direction = [(m / (1 - adam.beta1 ** adam.step)) / (v.sqrt() + adam.eps)
                     for m, v in zip(adam.exp_avg, adam.v_hat, strict=True)]
        with torch.no_grad():
            rec["line_probe"] = gd.line_probe(lambda: full_loss(o, micro, denom), params, direction,
                                              adam.lr if adam.lr > 0 else spec.peak_lr)
        # D7 — train and held-out
        mark("line_probe")
        rec["sam_gap"] = {"train": gd.sam_gap(micro_losses(o, micro, denom), params)}
        if curv_held:
            oh, mh, dh = closure_over(curv_held, args.seed + 2)
            rec["sam_gap"]["heldout"] = gd.sam_gap(micro_losses(oh, mh, dh), params)
        mark("sam_gap")
    rec["wall_s"] = round(time.time() - t0, 1)
    if dev.type == "cuda":
        rec["cuda_peak_allocated_gb"] = round(torch.cuda.max_memory_allocated(dev) / 1e9, 3)
        torch.cuda.reset_peak_memory_stats(dev)
    del model
    return rec


if __name__ == "__main__":
    raise SystemExit(main())
