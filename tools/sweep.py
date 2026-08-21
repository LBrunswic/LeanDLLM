"""SWEEP: run N configurations at equal compute and rank them on HELD-OUT loss.

    python tools/sweep.py --batch lr --steps 4000 --dry-run     # print the plan, run nothing
    python tools/sweep.py --batch lr --steps 4000
    python tools/sweep.py --batch depth --steps 4000 --resume

NOT A GATED MEASUREMENT AND STRUCTURALLY UNABLE TO BECOME ONE. Every run it launches is
`--tier micro`, which `config/hosts/*.toml` allows only where `gpu24` is refused, and the artifact
carries `not_a_measurement` saying so. A sweep RANKS configurations against each other; it does not
produce a number any `required_measurement` could consume.

WHY IT EXISTS. There is no multi-run driver in this project. `tools/measure/arch_bench.py` is a
forward+backward wall-clock bench — it measures ms/step and MFU and never trains — and
`make s16-smoke` runs exactly one arm. So "which architecture" has been answered from the literature
(Tier G, 206 entries) and never from this corpus.

**IT RANKS ON HELD-OUT LOSS, NOT TRAINING LOSS, AND THAT IS THE WHOLE POINT.** The corpus is seen
~100 times by a full run and `eval_metric` was empty across every run this project had ever made
until 2026-08-08 — so a sweep ranked on training loss would rank memorisation. Each arm's final
checkpoint is scored through `scmd.eval.heldout` over the complement of the train intersection, the
same 24,029 rows `tools/measure/heldout_loss.py` uses, which are measured 0.37% contaminated.

EQUAL COMPUTE, NOT EQUAL EPOCHS. `--steps` caps every arm at the same optimizer-step count, which is
the only budget under which two architectures are comparable — an arm that is 20% cheaper per step
would otherwise be handed 20% more data. The cost of that choice is stated rather than hidden: a
cheaper arm finishes sooner and its idle time is not returned to it.

WHAT A BATCH IS. A named list of `--set key=value` overrides, one per arm, in `BATCHES`. Adding a
batch is a code change on purpose: an arm list that could be typed at the shell is an arm list
nobody can reproduce from the repo.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REPO = Path(__file__).resolve().parents[1]

#: `name -> [(arm_name, {config key: value}), ...]`. The keys are `--set` paths into the resolved
#: config, so a typo is refused by `apply_overrides` rather than silently ignored.
#:
#: The architecture axes (`d`, `n_enc`, `n_dec`, `h`) are NOT here, because they live in
#: `scmd.model.scmd.TIERS` and not in the config — varying them needs either new `TIERS` entries or
#: the `Variant` mechanism `tools/measure/arch_bench.py` already has. That is deliberate for a first
#: batch: the two axes below are the ones `references/` says are inconsistent in this repo TODAY,
#: and they are settleable without touching the model registry.
BATCHES: dict[str, list[tuple[str, dict[str, str]]]] = {
    # `configs/pilot40m.toml` ships `warmup_steps = 2000` with Adam's default beta2, and
    # `ma2021warmup`'s own rule `2/(1 - beta2)` returns 40 at 0.95 and 2,000 at 0.999 — so the two
    # numbers come from different recipes and `[S9.thresholds]` records the inconsistency without
    # resolving it. This is the cheapest arm that can.
    "warmup": [
        ("warmup40", {"optim.warmup_steps": "40"}),
        ("warmup400", {"optim.warmup_steps": "400"}),
        ("warmup2000", {"optim.warmup_steps": "2000"}),
    ],
    # S16 measured lr3e4 beating lr6e4 by 8.96% at 20 epochs, with lr6e4 blowing up in epoch 1
    # (mean pre-clip grad norm 7.17, 44.5% of steps clipped) and never catching up. That was two
    # points at the pilot tier; this is the axis at four.
    "lr": [
        ("lr1e4", {"optim.peak_lr": "1e-4"}),
        ("lr3e4", {"optim.peak_lr": "3e-4"}),
        ("lr6e4", {"optim.peak_lr": "6e-4"}),
        ("lr1e3", {"optim.peak_lr": "1e-3"}),
    ],
    # `xu2026dataconstrained` contradicts §8.1's wd = 0.1 for both arms and names insufficient AR
    # regularisation as the reason a diffusion advantage shrinks. R4 cannot vary it per arm without
    # breaking `MATCHED_FIELDS`, so what it can do is know what the axis is worth.
    # S30's pre-registered screen — the WL-channel campaign's 7 arms at equal steps, micro tier
    # ([S30].thresholds: screen_arms = 7, screen_steps = 25000, ranked on held-out gold-premise
    # pointer MRR with pass@k floor-noise REPORTED BESIDE, never ranked on). The two token-suffix
    # arms name their sibling shards; `data.n_examples` for each is the sibling's own trainable
    # count (filled from the built manifests, refused by `shard_identity` on any drift). The
    # promotion rule lives in the [S30] block, not here: top-2 non-control arms by MRR,
    # sign-consistent across both seeds; `ptraux` is report-only and never promotable.
    "s30_screen": [
        ("s30-ctl", {}),
        ("s30-tele-tok", {"data.shard": "corpus_v2_ms16ks_tele", "data.tokenizer": "ms16ks",
                          "data.n_examples": "168806"}),
        ("s30-d8-tok", {"data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                        "data.n_examples": "168806"}),
        ("s30-tele-bag", {"run.model_tier": "micro_sig"}),
        ("s30-gnnlib", {"run.model_tier": "micro_gnn"}),
        ("s30-bag-gnn", {"run.model_tier": "micro_gnnsig"}),
        ("s30-ptraux", {"objective.ptr_aux_weight": "0.5"}),
    ],
    "wd": [
        ("wd0", {"optim.weight_decay": "0.0"}),
        ("wd0.1", {"optim.weight_decay": "0.1"}),
        ("wd0.3", {"optim.weight_decay": "0.3"}),
    ],
}


def _plan(batch: str, steps: int, config: str) -> list[dict[str, Any]]:
    if batch not in BATCHES:
        raise SystemExit(f"unknown batch {batch!r}; known: {sorted(BATCHES)}")
    return [{"arm": arm, "run_id": f"sweep-{batch}-{arm}", "sets": sets,
             "config": config, "steps": steps}
            for arm, sets in BATCHES[batch]]


def _train(job: dict[str, Any], *, extra: list[str]) -> int:
    cmd = [sys.executable, "-m", "scmd.train.run", "--config", job["config"],
           "--run-id", job["run_id"], "--steps", str(job["steps"]), *extra]
    for k, v in job["sets"].items():
        cmd += ["--set", f"{k}={v}"]
    print(f"  $ {' '.join(cmd)}", file=sys.stderr)
    return subprocess.run(cmd, cwd=REPO, check=False).returncode


def _score(job: dict[str, Any], *, draws: int, limit: int, out_dir: Path) -> dict[str, Any] | None:
    """The arm's final checkpoint, on the held-out complement. Ranking currency."""
    dest = out_dir / f"{job['run_id']}.json"
    cmd = [sys.executable, "tools/measure/heldout_loss.py", "--run", job["run_id"],
           "--config", job["config"], "--draws", str(draws), "--out", str(dest)]
    if limit:
        cmd += ["--limit", str(limit)]
    # The LAST checkpoint only: a sweep ranks finished arms, and scoring every checkpoint of every
    # arm is the full curve pass, which is a different (and much longer) job.
    from scmd.common.paths import load_host_config
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.run import RunPaths

    cfg = load_host_config()
    stems = ckpt_mod.list_checkpoints(RunPaths(cfg.run_dir(job["run_id"])).ckpt)
    if not stems:
        print(f"  {job['run_id']}: no checkpoint to score", file=sys.stderr)
        return None
    last = max(int(p.stem.split("_")[-1]) for p in stems)
    cmd += ["--steps", str(last)]
    print(f"  $ {' '.join(cmd)}", file=sys.stderr)
    if subprocess.run(cmd, cwd=REPO, check=False).returncode != 0:
        return None
    return json.loads(dest.read_text(encoding="utf-8"))


def _score_mrr(job: dict[str, Any], *, limit: int, out_dir: Path) -> dict[str, Any] | None:
    """Held-out gold-premise pointer MRR — the S30 screen's RANKING key (2026-08-09's held-out
    discipline plus `doc/graph-tokenizer-wl.md`'s currency; held-out NELBO stays reported beside,
    because `tay2022scale`'s inversion is why loss alone stopped being the key)."""
    dest = out_dir / f"{job['run_id']}-mrr.json"
    cmd = [sys.executable, "tools/measure/pointer_mrr.py", "--run", job["run_id"],
           "--config", job["config"], "--out", str(dest)]
    if limit:
        cmd += ["--limit", str(limit)]
    print(f"  $ {' '.join(cmd)}", file=sys.stderr)
    if subprocess.run(cmd, cwd=REPO, check=False).returncode != 0:
        return None
    return json.loads(dest.read_text(encoding="utf-8"))


def main() -> int:
    from scmd.common.paths import load_host_config

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--batch", required=True, help=f"one of {sorted(BATCHES)}")
    ap.add_argument("--config", default="configs/micro.toml")
    ap.add_argument("--steps", type=int, required=True, help="EQUAL optimizer steps per arm")
    ap.add_argument("--draws", type=int, default=2, help="`t` midpoints per row when scoring")
    ap.add_argument("--limit", type=int, default=4096,
                    help="held-out rows to score (0 = all 24,029). 4096 is ~6x cheaper and enough "
                         "to RANK; the full set is for a published curve, not for a sweep")
    ap.add_argument("--resume", action="store_true", help="skip arms already in the artifact")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and exit")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cfg = load_host_config()
    plan = _plan(args.batch, args.steps, args.config)
    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / "sweeps"
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{args.batch}.json"

    print(f"sweep {args.batch!r}: {len(plan)} arms x {args.steps} steps on {args.config} "
          f"(host {cfg.name})", file=sys.stderr)
    print("A SWEEP RANKS; IT MEASURES NOTHING GATED. Every arm is --tier micro, which this host "
          "allows only where gpu24 is refused.", file=sys.stderr)
    for j in plan:
        print(f"  {j['arm']:12s} {j['sets']}", file=sys.stderr)
    if args.dry_run:
        return 0

    done: dict[str, Any] = {}
    if args.resume and dest.is_file():
        prev = json.loads(dest.read_text(encoding="utf-8"))
        if prev.get("steps") == args.steps and prev.get("batch") == args.batch:
            done = {a["arm"]: a for a in prev.get("arms", [])}
            print(f"resuming: {len(done)} arms already run at this step budget", file=sys.stderr)

    t0 = time.time()
    arms: list[dict[str, Any]] = list(done.values())
    for i, job in enumerate(plan, start=1):
        if job["arm"] in done:
            continue
        print(f"[{i}/{len(plan)}] {job['arm']}", file=sys.stderr)
        ta = time.time()
        rc = _train(job, extra=[])
        row: dict[str, Any] = {"arm": job["arm"], "run_id": job["run_id"], "sets": job["sets"],
                               "train_rc": rc, "train_s": round(time.time() - ta, 1)}
        if rc == 0:
            scored = _score(job, draws=args.draws, limit=args.limit, out_dir=out_dir)
            if scored and scored.get("checkpoints"):
                c = scored["checkpoints"][-1]
                row["step"] = c["step"]
                row["heldout"] = {k: v["loss"] for k, v in c["populations"].items()}
                row["design_sha"] = scored["design"]["design_sha"]
                row["autocast"] = scored["provenance"].get("autocast", "")
            mrr = _score_mrr(job, limit=args.limit, out_dir=out_dir)
            if mrr:
                row["mrr"] = mrr["mrr"]
                row["mrr_pairs"] = mrr["n_pairs"]
                row["zero_gold_frac"] = mrr["zero_gold_frac"]
        arms.append(row)
        _write(dest, args, cfg, arms, t0)
        h = row.get("heldout", {}).get("union")
        print(f"  {job['arm']}: held-out union {h if h is None else round(h, 6)} "
              f"({row['train_s']:.0f}s train)", file=sys.stderr)

    _write(dest, args, cfg, arms, t0)
    with_mrr = [a for a in arms if a.get("mrr") is not None]
    if with_mrr:
        ranked = sorted(with_mrr, key=lambda a: -a["mrr"])
        print("\nRANKING (held-out pointer MRR, higher is better — the S30 key; "
              "held-out loss beside):", file=sys.stderr)
        for r, a in enumerate(ranked, start=1):
            h = a.get("heldout", {}).get("union")
            print(f"  {r}. {a['arm']:14s} mrr {a['mrr']:.6f}  "
                  f"heldout {h if h is None else round(h, 6)}  {a['sets']}", file=sys.stderr)
    else:
        ranked = sorted((a for a in arms if a.get("heldout")),
                        key=lambda a: a["heldout"]["union"])
        print("\nRANKING (held-out union, lower is better):", file=sys.stderr)
        for r, a in enumerate(ranked, start=1):
            print(f"  {r}. {a['arm']:12s} {a['heldout']['union']:.6f}  {a['sets']}",
                  file=sys.stderr)
    if len({a["design_sha"] for a in ranked if a.get("design_sha")}) > 1:
        print("  WARNING: arms were scored under DIFFERENT held-out designs; the ranking is not "
              "a comparison.", file=sys.stderr)
    print(f"wrote {dest}", file=sys.stderr)
    return 0


def _write(dest: Path, args: Any, cfg: Any, arms: list[dict[str, Any]], t0: float) -> None:
    dest.write_text(json.dumps({
        "batch": args.batch,
        "config": args.config,
        "steps": args.steps,
        "heldout_draws": args.draws,
        "heldout_limit": args.limit,
        "host": cfg.name,
        "ranked_on": "held-out loss over the complement of the train intersection — NEVER training "
                     "loss, because the corpus is seen ~100 times and a training-loss ranking would "
                     "rank memorisation",
        "not_a_measurement":
            "a sweep RANKS configurations against each other. Every arm is --tier micro, which this "
            "host allows only where gpu24 is refused, and no figure here can satisfy a "
            "`required_measurement`.",
        "arms": arms,
        "wall_s": round(time.time() - t0, 1),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
