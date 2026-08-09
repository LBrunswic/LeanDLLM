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
import math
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
    "wd": [
        ("wd0", {"optim.weight_decay": "0.0"}),
        ("wd0.1", {"optim.weight_decay": "0.1"}),
        ("wd0.3", {"optim.weight_decay": "0.3"}),
    ],
}


def _plan(batch: str, steps: int, config: str, *, tag: str = "") -> list[dict[str, Any]]:
    """One job per arm. `sets` gains `optim.schedule_total_steps = steps` — see GAP-RUNS-019.

    WITHOUT THAT LINE A SWEEP RANKS AN EARLY TRANSIENT. `--steps` caps how many optimizer steps run
    and never touched `LrSchedule`, whose `total_steps` comes from `epochs x steps_per_epoch` =
    263,800. So every arm of the 2026-08-09 `lr` and `warmup` batches finished at >= 99.98% of its
    peak LR: the `lr` ranking measured descent speed at constant near-peak LR over 1.5 epochs (real,
    but not an answer about a completed schedule, and its winner sat at the grid edge), and the
    `warmup` ranking compared warmup FRACTIONS of 1%/10%/50% of the budget against 0.015%/0.15%/0.76%
    in the real run. Both are retired as inputs to any decision;
    `doc/training-retrospective.md` section 5 is the reading.

    An arm may still override it — `BATCHES` entries are applied AFTER, so a batch that deliberately
    varies the schedule length can.
    """
    if batch not in BATCHES:
        raise SystemExit(f"unknown batch {batch!r}; known: {sorted(BATCHES)}")
    return [{"arm": arm, "run_id": f"sweep{tag}-{batch}-{arm}",
             "sets": {"optim.schedule_total_steps": str(steps), **sets},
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
    ap.add_argument("--tag", default="",
                    help="suffix the run ids: `sweep<tag>-<batch>-<arm>`. NEEDED WHENEVER "
                         "`configs/micro.toml` HAS MOVED — the id is the store's key, so reopening "
                         "`sweep-lr-lr3e4` under a changed `config_hash` raises ProvenanceDrift. "
                         "The 2026-08-09 batches are un-tagged and are kept as GAP-RUNS-019's "
                         "evidence; do not overwrite them.")
    ap.add_argument("--out", default="",
                    help="artifact directory, or a path ending .json (its parent is used)")
    args = ap.parse_args()

    cfg = load_host_config()
    plan = _plan(args.batch, args.steps, args.config, tag=args.tag)
    # `--out` naming a FILE is how `$data_root/data/sweeps/warmup.json/` became a directory
    # containing `warmup.json` on 2026-08-09. Accept either spelling rather than mkdir the file.
    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / "sweeps"
    if out_dir.suffix == ".json":
        out_dir = out_dir.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{args.batch}{args.tag}.json"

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
                row["se_unpaired"] = {k: v.get("se_unpaired") for k, v in c["populations"].items()}
                # Kept so the ranking below can be PAIRED. Two arms score the same chunks under the
                # same corruptions (common random numbers by design), so the between-example term —
                # this theorem is harder than that one — cancels exactly in the difference.
                row["per_chunk"] = c.get("per_chunk", {})
                row["design_sha"] = scored["design"]["design_sha"]
                row["autocast"] = scored["provenance"].get("autocast", "")
        arms.append(row)
        _write(dest, args, cfg, arms, t0)
        h = row.get("heldout", {}).get("union")
        print(f"  {job['arm']}: held-out union {h if h is None else round(h, 6)} "
              f"({row['train_s']:.0f}s train)", file=sys.stderr)

    ranked = sorted((a for a in arms if a.get("heldout")),
                    key=lambda a: a["heldout"]["union"])
    _pair_against_best(ranked)
    _write(dest, args, cfg, arms, t0)

    print("\nRANKING (held-out union, lower is better). Deltas are PAIRED against the best arm:",
          file=sys.stderr)
    for r, a in enumerate(ranked, start=1):
        p = a.get("paired_vs_best") or {}
        tail = ""
        if r > 1 and p.get("se_delta"):
            tail = (f"  Δ {p['delta']:+.6f} ± {p['se_delta']:.6f}  z {p['z']:+.2f}"
                    f"  gain {p['pairing_gain']:.2f}x")
        elif r == 1:
            tail = "  (reference)"
        print(f"  {r}. {a['arm']:12s} {a['heldout']['union']:.6f}{tail}  {a['sets']}",
              file=sys.stderr)

    unresolved = [a["arm"] for a in ranked[1:]
                  if (a.get("paired_vs_best") or {}).get("z") is not None
                  and abs(a["paired_vs_best"]["z"]) < 2.0]
    if unresolved:
        print(f"  UNRESOLVED AT THIS BUDGET (|z| < 2 against the best arm): {unresolved}. "
              f"`plan/P10-tuning/objective.md` clause 2: a delta below the noise floor is not a "
              f"ranking. Grow seeds or abandon the batch — do not read the order.", file=sys.stderr)
    if len({a["design_sha"] for a in ranked if a.get("design_sha")}) > 1:
        print("  WARNING: arms were scored under DIFFERENT held-out designs; the ranking is not "
              "a comparison.", file=sys.stderr)
    print(f"wrote {dest}", file=sys.stderr)
    return 0


def _pair_against_best(ranked: list[dict[str, Any]]) -> None:
    """Paired `arm - best` on the union, in place. THE POINT OF COMMON RANDOM NUMBERS.

    Every arm scores the same chunks under the same corruptions, so the between-example term is
    common and cancels exactly in the per-chunk difference. What survives is the sd of that
    difference, which is what actually bounds how small a change this budget can resolve — and it is
    typically far smaller than either arm's marginal `se_unpaired`.

    Reported rather than assumed: `pairing_gain` is `se_unpaired / se_delta`, so a batch where
    pairing bought nothing says so instead of looking precise.
    """
    if len(ranked) < 2:
        return
    best = ranked[0]
    ref = (best.get("per_chunk") or {}).get("union")
    for a in ranked[1:]:
        cur = (a.get("per_chunk") or {}).get("union")
        if not ref or not cur or len(cur) != len(ref):
            a["paired_vs_best"] = {"note": "per-chunk vectors absent or misaligned — this arm was "
                                           "scored by a heldout_loss.py that did not persist them"}
            continue
        d = [y - x for x, y in zip(ref, cur)]
        n = len(d)
        mean = sum(d) / n
        sd = math.sqrt(sum((x - mean) ** 2 for x in d) / (n - 1)) if n > 1 else 0.0
        se = sd / math.sqrt(n) if n else float("nan")
        se_unpaired = (a.get("se_unpaired") or {}).get("union")
        a["paired_vs_best"] = {
            "reference_arm": best["arm"], "n_chunks": n, "delta": mean, "sd_delta": sd,
            "se_delta": se, "z": (mean / se if se else float("nan")),
            "se_unpaired_for_scale": se_unpaired,
            "pairing_gain": (se_unpaired / se) if (se and se_unpaired) else None,
        }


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
