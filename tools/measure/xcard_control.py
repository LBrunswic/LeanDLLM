"""Does the same model score the same held-out loss on two different cards?

NO LONGER A PERMISSION, SINCE 2026-09-23. The maintainer scoped GAP-M7-008 to what it measured —
one model at one seed does not reproduce on another card — and ruled that a model's seeds may be
split across cards and that two models evaluated on two cards may be compared. R-4 below no longer
binds, so this decides nothing about placement. What it still measures is the SIZE of the host term
a cross-card delta carries, which is worth stating beside one. The rationale below is as written.

WHY IT DECIDES THE SHAPE OF THE FLEET. R-4 — every arm, twin and control of one contrast draws on
ONE card — is `GAP-M7-008` read literally, and it is what makes seven GPUs buy seven concurrent
CAMPAIGNS rather than one campaign seven times faster. A 7-arm x 4-seed screen at 25,000 steps is
28 sequential arms: 22.5 h on one 4090, 30.6 h on one 5080, against 7.7 h fanned across the four
5080s. That is the prize, and it is not available on an assumption.

WHY THE ANSWER IS GENUINELY UNKNOWN RATHER THAN OBVIOUSLY NO. GAP-M7-008 and `doc/xhost-control.md`
measured *sampled* numbers — pass@1 draws — and found them divergent (0.417 of `(decl, draw)` keys
identical across hosts) while **every distributional statistic agreed to ~1%**. Sampling amplifies a
kernel difference through an argmax over 16,384 logits and then through 32 sequential commitments;
a held-out loss is a mean over ~10^6 scored positions with no argmax anywhere in it. Those are
different sensitivities to the same perturbation. This measures the second one instead of assuming
it behaves like the first.

WHAT IT IS NOT. Not a gate, and structurally unable to become one: it lives under `tools/measure/`,
writes only its own artifact, and every row it emits carries `not_a_measurement`. Its output's only
consumer is a human deciding whether to add an entry to `config/fleet.toml`'s `[fanout] ok`.

THE ORDER OF THE ARMS MATTERS AND THE FIRST ONE IS NOT THE INTERESTING ONE.

  Arm 0, SAME CARD TWICE. If one card does not reproduce itself, nothing below means anything.
  `doc/xhost-control.md` ran this and found two identical runs on one card differing in exactly one
  scalar (`wall_s`), which is what licensed attributing everything else to the host. Run it here
  too, because that result was for a different program.

  Arm 1, TWO CARDS OF ONE PERF CLASS. The question. `ws-rtx5080-bottom` card 0 vs card 1 is the
  cheapest instance and the one that matters most — four of the six training cards are 5080s.

  Arm 2, TWO CARDS OF DIFFERENT CLASSES. Reported, never used to license anything: `perf_class` is
  a refusal in `config/fleet.toml` and this cannot lift it.

THERE IS NO DEFAULT FLOOR AND THE TOOL WILL NOT INVENT ONE. `--floor` is required for a verdict,
because "small enough" is a property of the campaign that would fan out, not of this measurement:
the cross-card difference has to be small against the effect a screen must RESOLVE. S30's
four-seed follow-up measured the between-seed sd of pointer MRR at 0.023204 against a within-seed
half-width of 0.006349 — a 3.7x ratio — and that is the shape of number a floor should come from.
Choosing it after seeing this artifact is the move WR-20 refuses.

    # on each card, same argv but for --out:
    SCMD_HOST=ws-rtx5080-bottom CUDA_VISIBLE_DEVICES=0 python tools/measure/xcard_control.py score \\
        --config configs/micro.toml --run <id> --at-step 25000 --limit 512 --out /tmp/gpu0.json
    SCMD_HOST=ws-rtx5080-gpu1  CUDA_VISIBLE_DEVICES=1 python tools/measure/xcard_control.py score \\
        --config configs/micro.toml --run <id> --at-step 25000 --limit 512 --out /tmp/gpu1.json
    python tools/measure/xcard_control.py compare --a /tmp/gpu0.json --b /tmp/gpu1.json --floor 0.0074
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

NOT_A_MEASUREMENT = (
    "a cross-card CONTROL. It ranks nothing and gates nothing; its only consumer is a human "
    "deciding whether `config/fleet.toml`'s `[fanout] ok` may gain an entry. No figure here can "
    "satisfy a `required_measurement`."
)


# ── the per-card half ───────────────────────────────────────────────────────────────────────────
def _card_identity(device: str) -> dict[str, Any]:
    """Everything that could make two runs of one program differ, recorded rather than assumed."""
    import torch

    out: dict[str, Any] = {
        "python": platform.python_version(),
        "torch": torch.__version__,
        "torch_cuda": getattr(torch.version, "cuda", ""),
        "device": device,
    }
    if device.startswith("cuda") and torch.cuda.is_available():
        i = torch.cuda.current_device()
        props = torch.cuda.get_device_properties(i)
        out |= {
            "gpu_name": torch.cuda.get_device_name(i),
            "capability": f"{props.major}.{props.minor}",
            "vram_gb": round(props.total_memory / 1e9, 3),
            # THE POWER COLUMN IS THE TELL. The GPU KB's finding 23: a benchmark sharing the card
            # reads exactly like a thermal curve, and more watts for less of your work means the
            # watts are someone else's. A control that did not attest this could attribute a
            # neighbour to the silicon.
            "foreign_compute_apps": _foreign_apps(i),
        }
    return out


def _foreign_apps(index: int) -> list[str]:
    import subprocess

    try:
        r = subprocess.run(  # noqa: S603 - fixed argv, no shell
            ["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader",
             f"--id={index}"],
            capture_output=True, text=True, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ["nvidia-smi unavailable"]
    return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]


def cmd_score(args: argparse.Namespace) -> int:
    from scmd.common.config import resolve
    from scmd.common.paths import load_host_config
    from scmd.model.scmd import build as build_model
    from scmd.train.run import RunSpec, ShardSource, _build_evaluator  # noqa: PLC2701

    cfg = load_host_config()
    raw = dict(resolve(Path(args.config)))
    raw["run"] = {**raw["run"], "device": args.device,
                  "require_cuda": args.device.startswith("cuda")}
    raw["eval"] = {"enabled": True, "every_steps": 1, "limit": args.limit,
                   "limit_seed": args.limit_seed, "draws": args.draws,
                   "micro_batch": args.micro_batch}
    spec = RunSpec.from_resolved(raw)

    src = ShardSource.from_host(cfg, spec, device=args.device)
    ev = _build_evaluator(spec, cfg, src, args.device)

    if args.run:
        from scmd.eval.smoke import load_eval_model

        model, ema, _meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                            device=args.device, step=args.at_step or None)
    else:
        # NO CHECKPOINT: a freshly initialised model at the config's own `init_seed`. Weaker as
        # evidence — an untrained model's logits sit near uniform, so numerical divergence has less
        # to bite on — and it is stated in the artifact rather than left for a reader to infer.
        model, ema = build_model(spec.model_tier).to(args.device), None

    scored = ev.score(model, step=args.at_step, ema=ema, with_per_chunk=True)
    doc = {
        "not_a_measurement": NOT_A_MEASUREMENT,
        "host": cfg.name,
        "checkpoint": {"run": args.run, "at_step": args.at_step,
                       "trained": bool(args.run), "ema": ema is not None},
        "config": args.config,
        "identity": _card_identity(args.device),
        "design": ev.design.as_dict(),
        "scored": scored,
    }
    dest = Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    union = scored["populations"]["union"]
    print(f"{cfg.name}: union loss {union['loss']!r} over {union['n_rows']} rows "
          f"({len(ev.built)} chunks) · design {scored['design_sha'][:16]} · "
          f"{scored['wall_s']}s", file=sys.stderr)
    print(f"wrote {dest}", file=sys.stderr)
    return 0


# ── the comparison half ─────────────────────────────────────────────────────────────────────────
def compare(a: dict[str, Any], b: dict[str, Any], *, floor: float | None) -> dict[str, Any]:
    """Join two per-card artifacts. Refuses a pair that is not the same measurement."""
    sa, sb = a["scored"], b["scored"]
    if sa["design_sha"] != sb["design_sha"]:
        raise SystemExit(
            f"the two artifacts have different design_sha ({sa['design_sha'][:16]} vs "
            f"{sb['design_sha'][:16]}). They are not two measurements of one thing — they are two "
            "different measurements, and their difference is not attributable to the card. Same "
            "--limit, --limit-seed, --draws, --micro-batch and shard on both sides."
        )
    if a["checkpoint"] != b["checkpoint"]:
        raise SystemExit(f"different checkpoints: {a['checkpoint']} vs {b['checkpoint']}")

    out: dict[str, Any] = {
        "not_a_measurement": NOT_A_MEASUREMENT,
        "design_sha": sa["design_sha"],
        "checkpoint": a["checkpoint"],
        "a": {"host": a["host"], **a["identity"]},
        "b": {"host": b["host"], **b["identity"]},
        "same_card": a["host"] == b["host"],
        "same_perf_class_by_gpu_name": (
            a["identity"].get("gpu_name") == b["identity"].get("gpu_name")),
        "populations": {},
    }
    for pop, agg_a in sa["populations"].items():
        agg_b = sb["populations"][pop]
        la, lb = agg_a.get("loss"), agg_b.get("loss")
        if la is None or lb is None:
            continue
        pca = sa.get("per_chunk", {}).get(pop, [])
        pcb = sb.get("per_chunk", {}).get(pop, [])
        deltas = [x - y for x, y in zip(pca, pcb, strict=False)]
        row: dict[str, Any] = {
            "a": la, "b": lb, "delta": la - lb,
            "rel_delta": (la - lb) / la if la else None,
            "bitwise_identical": la == lb,
            "n_rows": agg_a.get("n_rows"),
            "n_chunks": len(deltas),
            # THE PER-CHUNK MAX, because an aggregate can agree while the parts do not — two
            # vectors with opposite errors average to the same number, and it is the PAIRED
            # difference a fanned-out screen would actually rest on.
            "max_abs_chunk_delta": max((abs(d) for d in deltas), default=None),
            "n_chunks_bitwise_identical": sum(1 for d in deltas if d == 0.0),
        }
        if floor is not None:
            row["floor"] = floor
            row["within_floor"] = abs(la - lb) < floor
            row["ratio_to_floor"] = abs(la - lb) / floor if floor else None
        out["populations"][pop] = row

    union = out["populations"].get("union", {})
    if floor is None:
        out["verdict"] = "REPORTED — no --floor given, so no verdict. See the module docstring."
    elif union.get("within_floor"):
        out["verdict"] = (
            f"WITHIN FLOOR — |delta| {abs(union['delta']):.6g} < {floor:.6g} on the union. This is "
            "evidence FOR a `[fanout] ok` entry (a record of measured agreement) for this metric "
            "and perf class; it is not the entry, which a person commits naming this artifact.")
    else:
        out["verdict"] = (
            f"EXCEEDS FLOOR — |delta| {abs(union['delta']):.6g} >= {floor:.6g}. A delta of this "
            "metric across these cards carries a host term the size of the effects the floor was "
            "set from: state this artifact beside any such delta.")
    return out


def cmd_compare(args: argparse.Namespace) -> int:
    a = json.loads(Path(args.a).read_text(encoding="utf-8"))
    b = json.loads(Path(args.b).read_text(encoding="utf-8"))
    res = compare(a, b, floor=args.floor)
    if args.out:
        Path(args.out).write_text(json.dumps(res, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
    print(json.dumps(res, indent=2, sort_keys=True))
    if res["same_card"]:
        print("\nNOTE: both artifacts are from the SAME host — this is the determinism arm, the "
              "baseline the cross-card arm is read against, not the cross-card arm itself.",
              file=sys.stderr)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="xcard_control.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("score", help="score the held-out design on THIS card")
    s.add_argument("--config", default="configs/micro.toml")
    s.add_argument("--run", default="", help="run id to load a checkpoint from; omit for a fresh "
                                             "seeded model (weaker evidence, recorded as such)")
    s.add_argument("--at-step", type=int, default=0)
    s.add_argument("--device", default="cuda")
    s.add_argument("--limit", type=int, default=512, help="held-out rows; 0 = all")
    s.add_argument("--limit-seed", type=int, default=0)
    s.add_argument("--draws", type=int, default=2)
    s.add_argument("--micro-batch", type=int, default=32)
    s.add_argument("--out", required=True)
    s.set_defaults(fn=cmd_score)

    c = sub.add_parser("compare", help="join two per-card artifacts")
    c.add_argument("--a", required=True)
    c.add_argument("--b", required=True)
    c.add_argument("--floor", type=float, default=None,
                   help="the effect a fanned-out screen must resolve. REQUIRED for a verdict; "
                        "choosing it after seeing the artifact is the move WR-20 refuses")
    c.add_argument("--out", default="")
    c.set_defaults(fn=cmd_compare)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
