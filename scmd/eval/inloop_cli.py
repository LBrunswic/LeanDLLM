"""`inloop-score`: WP-C's in-loop held-out evaluator (`scmd.eval.inloop.InLoopEval`) run OFFLINE over
a run's checkpoints, with common random numbers across every checkpoint.

    python -m scmd.eval.cli inloop-score --config configs/pilot40m-v5e-none.toml \\
        --run s43f-none-s1 --steps 239685-252300 --device cpu --limit 250 --draws 4 \\
        --micro-batch 16 --out /data/scmd/data/v6_thresholds/none-s1.json

WHY IT EXISTS (V6 generation 1, the deck's r4 change #15 / review F8 + ruling D7). The `[curriculum]`
advance rule and the overfit rule are written on `heldout_content_loss`, and the only consecutive-read
noise ever measured was on the UNION key, from `s43f_v1/heldout/*.json` — files that carry the union
loss alone. The s43f runs had no `[eval]` table, so their stores carry no `heldout_*` rows either.
Re-measuring on the content key therefore needs the in-loop evaluator applied to checkpoints that
already exist, which is what this does: ONE design, ONE set of frozen batches and corruptions
(`InLoopEval.build`), every checkpoint scored against the identical tensors, every row `rows()`
emits — `heldout_loss`, `heldout_content_loss`, `heldout_contentonly_loss`, the pointer rows — per
population, written per step. `tools/measure/v6_loss_thresholds.py` reads the artifact.

NOT A GATED MEASUREMENT. Nothing here can satisfy a `required_measurement`; the artifact says so
(`not_an_m_figure`). A loss is a property of the weights and the data, not of the card, so a CPU pass
is a legitimate pass — and the one this was written for ran on node1's CPUs beside a GPU campaign.

RESUMABLE BY CONSTRUCTION, as `tools/measure/heldout_loss.py` is: the artifact is rewritten after
every checkpoint and a re-run skips any step already present under the same `design_sha`. A step
scored under a different design is never silently mixed in: the artifact's design wins and the
mismatch is refused.
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
import time
from pathlib import Path
from typing import Any

FORMAT = "scmd-inloop-score/1"
NOT_AN_M_FIGURE = ("report-only: the in-loop held-out evaluator run offline over existing checkpoints; "
                   "nothing gated reads it and no row here satisfies a required_measurement")


def steps_for(have: list[int], want: str) -> list[int]:
    """`all`, a `lo-hi` range, or a comma list — resolved against the checkpoints that EXIST."""
    if not have:
        raise SystemExit("no checkpoints to score")
    want = (want or "all").strip()
    if want == "all":
        return list(have)
    if "-" in want and "," not in want:
        lo, hi = (int(x) for x in want.split("-", 1))
        out = [s for s in have if lo <= s <= hi]
    else:
        asked = [int(x) for x in want.split(",") if x.strip()]
        missing = [s for s in asked if s not in have]
        if missing:
            raise SystemExit(f"no checkpoint at step(s) {missing}; have {have[0]}..{have[-1]}")
        out = asked
    if not out:
        raise SystemExit(f"--steps {want!r} selects no checkpoint of {have[0]}..{have[-1]}")
    return out


def _epoch_of(step: int, steps_per_epoch: int) -> float | None:
    return (step / steps_per_epoch) if steps_per_epoch > 0 else None


def cmd_inloop_score(args: argparse.Namespace) -> int:
    import torch

    from scmd.common.config import resolve
    from scmd.common.paths import load_host_config
    from scmd.eval.smoke import load_eval_model
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.run import RunPaths, RunSpec, ShardSource, _build_evaluator  # noqa: PLC2701

    if args.threads > 0:
        torch.set_num_threads(int(args.threads))
    cfg = load_host_config(args.host or None)
    raw = dict(resolve(Path(args.config), tuple(args.set)))
    device = str(args.device)
    raw["run"] = {**raw["run"], "device": device, "require_cuda": device.startswith("cuda")}
    if not device.startswith("cuda"):
        # flex is reached through Inductor and refuses a non-CUDA device; compile buys nothing for a
        # handful of forward passes and would make the first checkpoint's wall time unreadable.
        raw["perf"] = {**raw["perf"], "compile_model": False, "flex_cross_attention": False}
    eval_table: dict[str, Any] = {"enabled": True, "every_steps": 1, "limit": int(args.limit),
                                  "limit_seed": int(args.limit_seed), "draws": int(args.draws),
                                  "micro_batch": int(args.micro_batch)}
    if args.splits:
        eval_table["splits"] = args.splits
    if args.stratified:
        eval_table["stratified"] = True
    raw["eval"] = eval_table
    spec = RunSpec.from_resolved(raw)

    ckpt_dir = RunPaths(cfg.run_dir(args.run)).ckpt
    # By `.done` marker only: `validate` sha256s the whole `.pt`, and 100 x 570 MB off a spinning
    # RAID is the pass's budget spent before it starts. `load_eval_model` validates each chosen
    # step on load, which is the one hash per checkpoint the pass needs.
    have = sorted(int(p.stem.split("_")[-1]) for p in ckpt_mod.list_checkpoints(ckpt_dir)
                  if p.with_suffix(ckpt_mod.DONE_SUFFIX).is_file())
    steps = steps_for(have, args.steps)

    dest = Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    doc: dict[str, Any] = {}
    if dest.is_file():
        doc = json.loads(dest.read_text(encoding="utf-8"))
        if doc.get("format") != FORMAT:
            raise SystemExit(f"{dest} is not a {FORMAT} artifact (format {doc.get('format')!r})")

    print(f"host {cfg.name} · device {device} · run {args.run} · {len(steps)} checkpoint(s) "
          f"{steps[0]}..{steps[-1]} · limit {args.limit} · draws {args.draws} · micro "
          f"{args.micro_batch} · this pass measures a LOSS and carries no [m] obligation",
          file=sys.stderr)
    t0 = time.time()
    src = ShardSource.from_host(cfg, spec, device=device, v5e_ok=True)
    ev = _build_evaluator(spec, cfg, src, device)
    if ev is None:
        raise SystemExit("the evaluator did not build ([eval] disabled?)")
    design_sha = str(ev.design.design_sha)
    print(f"design {design_sha[:16]} · {len(ev.design.rows)} rows x {ev.design.m} draws · "
          f"{len(ev.built)} chunks · built in {time.time() - t0:.0f}s", file=sys.stderr)

    if doc:
        if doc.get("design_sha") != design_sha:
            raise SystemExit(
                f"{dest} was scored under design {doc.get('design_sha', '')[:16]} and this pass "
                f"would use {design_sha[:16]}: same --limit, --limit-seed, --draws, --micro-batch, "
                "--splits and shard, or a new --out. Two designs are two measurements.")
        done = {int(k): v for k, v in doc.get("checkpoints", {}).items()}
    else:
        done = {}
        doc = {
            "format": FORMAT, "not_an_m_figure": NOT_AN_M_FIGURE,
            "run": args.run, "config": str(args.config), "sets": list(args.set),
            "host": cfg.name, "hostname": socket.gethostname(), "device": device,
            "arm": spec.arm, "model_tier": spec.model_tier, "tier": spec.tier,
            "steps_per_epoch": int(spec.steps_per_epoch),
            "threads": int(torch.get_num_threads()),
            "design_sha": design_sha, "design": ev.design.as_dict(),
            "evaluator": ev.as_dict(), "checkpoints": {},
        }
    todo = [s for s in steps if s not in done]
    print(f"{len(done)} already scored, {len(todo)} to go", file=sys.stderr)
    for i, step in enumerate(todo, start=1):
        tc = time.time()
        model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                           device=device, step=step)
        scored = ev.score(model, step=step, ema=ema, with_per_chunk=True)
        rows = ev.rows(scored)
        entry = {
            "step": int(step), "epoch": _epoch_of(step, spec.steps_per_epoch),
            "ckpt_epoch": int(getattr(meta, "epoch", -1)), "ema": ema is not None,
            "wall_s": round(time.time() - tc, 1),
            "rows": {name: value for name, value, _n in rows},
            "n_rows": {name: n for name, _v, n in rows},
            "populations": scored["populations"],
            "classes_by_population": scored.get("classes_by_population"),
            "per_chunk": scored.get("per_chunk"),
        }
        del model, ema
        done[int(step)] = entry
        doc["checkpoints"] = {str(k): done[k] for k in sorted(done)}
        doc["written_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        dest.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        r = entry["rows"]
        print(f"  [{i}/{len(todo)}] step {step}: union {r.get('heldout_loss', float('nan')):.6f} "
              f"content {r.get('heldout_content_loss', float('nan')):.6f} "
              f"contentonly {r.get('heldout_contentonly_loss', float('nan')):.6f} "
              f"({entry['wall_s']:.0f}s)", file=sys.stderr)
    print(f"wrote {dest}", file=sys.stderr)
    return 0


def register(sub: Any) -> None:
    p = sub.add_parser("inloop-score",
                       help="WP-C's in-loop held-out evaluator run offline over a run's checkpoints "
                            "(common random numbers; every row rows() emits, per population)")
    p.add_argument("--config", required=True, help="the run's config (configs/<tier>.toml)")
    p.add_argument("--set", action="append", default=[], help="config override k=v, as `scmd.train.run`")
    p.add_argument("--run", required=True, help="run id under $data_root/runs")
    p.add_argument("--steps", default="all", help="all | lo-hi | a comma list of checkpoint steps")
    p.add_argument("--device", default="cpu")
    p.add_argument("--threads", type=int, default=0, help="torch CPU threads (0 = torch's default)")
    p.add_argument("--limit", type=int, default=250, help="held-out rows (0 = every held-out row)")
    p.add_argument("--limit-seed", type=int, default=0)
    p.add_argument("--draws", type=int, default=4, help="`m`, the stratified t midpoints")
    p.add_argument("--micro-batch", type=int, default=16)
    p.add_argument("--splits", default="", help="[eval].splits (a,b); default: every training split")
    p.add_argument("--stratified", action="store_true", help="[eval].stratified")
    p.add_argument("--out", required=True, help="the artifact (rewritten after every checkpoint)")
    p.set_defaults(func=cmd_inloop_score)
