"""How much of the held-out loss is the `<pad>` TAIL, and how much is proof CONTENT.

    python tools/measure/pad_share.py --run s17-pilot40m-scmd --config configs/pilot40m.toml \
        --limit 2000 --draws 4

NOT A GATED MEASUREMENT. It writes no `measurements.json`, satisfies no `required_measurement` and
touches no threshold. It answers one question that no instrument in this repo asks.

WHY IT EXISTS
─────────────
`ArObjective` scores every one of the `Ly` positions, `<eos>` and the `<pad>` tail included, because
"the model learns to place `<eos>`" — and `MdlmObjective` masks uniformly over the same canvas, so
the tail is scored in proportion to its size. Over corpus_v2 the mean proof is **25.6 tokens in a
384-token canvas**: 93.3% of the decoder stream, and therefore ~93.3% of the scored positions, is
tail. Every loss figure this project has ever reported is a mixture of two tasks — predicting the
proof, and predicting that the proof has ended — with no instrument separating them.

That matters for three live decisions: whether packing/variable length is a throughput change or an
objective change (it deletes the tail), how to read a held-out ranking (a ranking on a 93%-tail
metric may be ranking termination), and what a corpus whose content share is 3x higher (FLT: 20.9%
against 6.66%) does to both.

WHAT IT DOES
────────────
It reproduces `MdlmObjective.terms` exactly — same `draw`, same `_gather_masked`, same
`_ce_from_gathered`, same `1/t` weights, imported rather than re-implemented — and then splits the
flat per-position vectors on `batch["proof_mask"]`, which `collate` already sets True on real proof
positions and False on the tail. The reported `loss` reproduces `heldout_loss.py`'s aggregate for
the same design; the split is the addition.

`weight_share` is the quantity that decides how a loss reads: the `1/t` weight is per EXAMPLE, so it
does not distinguish content from tail, and the tail's share of the weight is its share of the
masked positions. `mass_share` is what it actually contributes: `sum(loss x weight)` over the tail
against the total.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main() -> int:
    import torch

    from scmd.common.paths import load_host_config
    from scmd.data.shard import ShardReader
    from scmd.data.splits import load_assignment
    from scmd.eval.heldout import heldout_design
    from scmd.eval.smoke import load_eval_model
    from scmd.model.objective import MdlmObjective, _ce_from_gathered, _gather_masked
    from scmd.train.run import RunPaths, RunSpec, ShardSource, shard_identity

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", default="configs/pilot40m.toml")
    ap.add_argument("--draws", type=int, default=4)
    ap.add_argument("--limit", type=int, default=2000)
    ap.add_argument("--micro-batch", type=int, default=32)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--step", type=int, default=-1, help="-1 = the last checkpoint")
    ap.add_argument("--autocast", default="")
    ap.add_argument("--max-proof-tokens", type=int, default=-1,
                    help="restrict the held-out rows to proofs of at most this many tokens; -1 "
                         "reads the run's own `data.max_proof_tokens`. THE LADDER NEEDS THIS: two "
                         "arms with different canvases must be scored on rows in budget for the "
                         "smaller, or they are being asked different questions.")
    ap.add_argument("--set", dest="sets", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    spec = RunSpec.load(Path(args.config), tuple(args.sets))
    shard_dir = cfg.shard_root / spec.shard
    reader = ShardReader(shard_dir)
    ident = shard_identity(cfg, spec)

    from scmd.train import ckpt as ckpt_mod
    ckpt_dir = RunPaths(cfg.run_dir(args.run)).ckpt
    have = sorted(int(p.stem.split("_")[-1]) for p in ckpt_mod.list_checkpoints(ckpt_dir))
    if not have:
        raise SystemExit(f"no checkpoints under {ckpt_dir}")
    step = have[-1] if args.step < 0 else args.step

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       device=args.device, step=step)
    arm = str(meta.config_resolved.get("arm", "scmd"))
    if arm != "scmd":
        raise SystemExit(f"this tool is the diffusion arm's; the checkpoint's arm is {arm!r}")
    epoch = int(meta.config_resolved.get("epochs", spec.epochs)) - 1

    cap = int(spec.max_proof_tokens) if args.max_proof_tokens < 0 else args.max_proof_tokens
    keep = None
    if cap > 0:
        lens = reader.proof_lengths()
        keep = {int(i) for i in range(len(lens)) if int(lens[i]) <= cap}
    design = heldout_design(reader.decls, load_assignment(shard_dir), arm=arm, m=args.draws,
                            epoch=epoch, run_seed=spec.seed, limit=args.limit,
                            micro_batch=args.micro_batch, shard=spec.shard,
                            corpus_id=ident["corpus_id"], keep=keep)
    print(f"run {args.run} step {step} · design {design.design_sha[:16]} · "
          f"{len(design.rows)} rows x {design.m} draws · epoch {design.epoch}", file=sys.stderr)

    ac = (args.autocast or spec.autocast).lower()
    ctx = (torch.autocast(device_type=args.device.split(":")[0], dtype=torch.bfloat16)
           if ac == "bf16" else __import__("contextlib").nullcontext())

    src = ShardSource.from_host(cfg, spec, device=args.device)
    src.set_epoch(design.epoch)
    obj = MdlmObjective(p_tac=spec.p_tac, seed=spec.seed)

    tot = {k: 0.0 for k in ("w", "wc", "wt", "m", "mc", "mt", "n", "nc", "nt", "pos", "posc")}
    per_t: dict[float, dict[str, float]] = {}
    t0 = time.time()
    with torch.no_grad(), ema.average_parameters(model), ctx:
        for ci, ch in enumerate(design.chunks):
            batch = src(list(ch.rows))
            y0 = batch["proof"]
            content = batch["proof_mask"].reshape(-1)                 # True == real proof position
            tot["pos"] += float(content.numel())
            tot["posc"] += float(content.sum())
            for tval in design.t_grid:
                tv = torch.full((y0.shape[0],), float(tval), device=y0.device)
                c = obj.draw(batch, t=tv)
                flat, gold = _gather_masked(model.decode(obj_enc(model, batch), c.y_noisy),
                                            y0, c.masked)
                losses = _ce_from_gathered(flat, gold).double()
                sel = c.masked.reshape(-1)
                is_c = content[sel]
                t_pos = c.t.to(losses.device).unsqueeze(1).expand_as(c.masked).reshape(-1)[sel]
                w = obj.schedule.weight(t_pos).double()
                lw = losses * w
                b = per_t.setdefault(float(tval), {k: 0.0 for k in ("w", "wc", "m", "mc", "n", "nc")})
                for d in (tot, b):
                    d["w"] += float(w.sum()); d["wc"] += float(w[is_c].sum())
                    d["m"] += float(lw.sum()); d["mc"] += float(lw[is_c].sum())
                    d["n"] += float(losses.numel()); d["nc"] += float(is_c.sum())
                tot["wt"] = tot["w"] - tot["wc"]; tot["mt"] = tot["m"] - tot["mc"]
                tot["nt"] = tot["n"] - tot["nc"]
            if ci % 20 == 0:
                print(f"  chunk {ci}/{len(design.chunks)} · {time.time() - t0:.0f}s",
                      file=sys.stderr)

    def rows(d: dict[str, float]) -> dict[str, float]:
        w, wc = d["w"], d["wc"]; wt = w - wc
        m, mc = d["m"], d["mc"]; mt = m - mc
        n, nc = d["n"], d["nc"]; nt = n - nc
        return {"loss": m / w, "loss_content": mc / wc if wc else float("nan"),
                "loss_tail": mt / wt if wt else float("nan"),
                "pos_frac_tail": nt / n, "weight_frac_tail": wt / w, "mass_frac_tail": mt / m,
                "n_masked": n, "n_masked_content": nc}

    out = {"run": args.run, "step": step, "arm": arm, "autocast": ac,
           "model_tier": spec.model_tier, "canvas_ly": int(model.cfg.ly),
           "max_proof_tokens": cap,
           "design_sha": design.design_sha, "epoch": design.epoch,
           "rows": len(design.rows), "draws": design.m,
           "canvas_content_frac": tot["posc"] / tot["pos"],
           "overall": rows(tot),
           "by_t": {str(k): rows({**v, "wt": 0, "mt": 0, "nt": 0}) for k, v in sorted(per_t.items())},
           "wall_s": round(time.time() - t0, 1)}
    dest = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "pad_share" / f"{args.run}-{step}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1), encoding="utf-8")
    o = out["overall"]
    print(f"\ncanvas content {100*out['canvas_content_frac']:.2f}%  "
          f"masked positions on the tail {100*o['pos_frac_tail']:.2f}%")
    print(f"loss  overall {o['loss']:.6f}   content {o['loss_content']:.6f}   "
          f"tail {o['loss_tail']:.6f}")
    print(f"the tail carries {100*o['mass_frac_tail']:.2f}% of the loss MASS "
          f"({100*o['weight_frac_tail']:.2f}% of the weight)")
    print(f"-> {dest}")
    return 0


def obj_enc(model: Any, batch: Any) -> Any:
    from scmd.model.objective import encode_batch
    return encode_batch(model, batch)


if __name__ == "__main__":
    raise SystemExit(main())
