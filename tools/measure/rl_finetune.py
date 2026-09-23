"""S24's driver: finetune the denoising POLICY against Lean's verified verdict, model frozen.

    python tools/measure/rl_finetune.py --run s17-pilot40m-scmd --config configs/pilot40m.toml \
        --at-step 263800 --trainer grpo --rounds 24 --targets-per-round 32 --group 8 \
        --out-dir /data/scmd/data/s24_v1 --device cuda

NOT A GATED MEASUREMENT ITSELF. It writes a policy checkpoint, a per-round trace and a summary;
`scmd.eval.cli s24-gate` is what turns those into `rl.policy_pass32_delta_pp` and
`run.rl_wall_hours`. The split is the one every campaign tool here follows — a driver in
`tools/measure/` is structurally incapable of writing into `_STAGE_DIR`.

WHERE THE PIECES ALREADY LIVE, AND WHY THIS FILE IS THIN
────────────────────────────────────────────────────────
M9 owns the environment (`DenoiseEnv.rollout` — the REAL `ConfidenceSampler` with a recording
policy in its seam, parity 1.0 at `[S23]`), the policy, both objectives and the optimizer loop
(`scmd.rl.train`). M7 owns target selection (`probe_targets`), rendering (`render_candidate`) and
the pooled verifier (`tools/measure/verify_pool.py`). This file is the composition — and the
composition is where Lean enters, which is exactly why it is HERE and not in `scmd/rl/`: M9 never
spawns `lake`/`lean`/`repl`, and `test_scmd_rl_never_imports_scmd_lean` asserts it over every file
in the module, function bodies included.

THE TRAINING TARGETS ARE NOT THE EVALUATION TARGETS, AND THAT IS PRE-REGISTERED
──────────────────────────────────────────────────────────────────────────────
`[S24.thresholds].rollout_targets_split = "file"` / `rollout_targets_disjoint = true`, added
2026-08-11 before this file existed. The rollouts draw from the file split's TRAIN side; the delta
is read on the 200 pinned held-out targets. A 2,529-parameter policy trained on the 200 targets it
is then scored on would learn the ORDER that solves them, and the delta would measure that. The
refusal is in `rollout_targets` below, and `test_rl_rollout_targets_are_disjoint_from_the_eval_set`
holds it.

REWARDS ARRIVE IN BATCHES, NEVER PER CANDIDATE
──────────────────────────────────────────────
One reward is one Lean verification. P12 caveat 2 and the S15 lesson: the pooled path groups by
TARGET so a header environment is elaborated once and amortised over that target's draws, and 8
workers is both the memory cliff's safe side and 2x faster than 16. So a round samples every draw
for every target in the round, writes ONE candidate JSONL, and calls `verify_pool.py` once. Per
chunk would pay the pool's `import Mathlib` startup tens of times per round — the cost that turns
up later as an unexplained constant.

WHAT THE TRACE RECORDS THAT A DELTA CANNOT SHOW
───────────────────────────────────────────────
`n_discordant` — only groups where some draw solved and some did not produce gradient — so a run
whose groups are never discordant is visibly not learning from Lean, at step granularity rather
than at the end. And `distinct_frac`, the within-group candidate diversity, which stands in for
P12 caveat 1's re-proposal instrument: caveat 1 is about REMASK, and this stage takes no remask
action (policy-only re-ordering inside one absorbing segment), so reporting a re-proposal rate here
would be reporting a number about an action the stage does not perform. The GFN arm exists for
diversity; `distinct_frac` is where its collapse would show.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO))

from scmd.common.paths import load_host_config          # noqa: E402


def _ids_sha(ids: Sequence[int]) -> str:
    return hashlib.sha256(",".join(map(str, ids)).encode()).hexdigest()[:16]


def read_eval_names(path: str | Path) -> list[str]:
    """The pinned evaluation set, from `stageA-names.jsonl` or a plain JSON list."""
    raw = Path(path).read_text(encoding="utf-8")
    if str(path).endswith(".jsonl"):
        return [json.loads(ln)["decl"] for ln in raw.splitlines() if ln.strip()]
    doc = json.loads(raw)
    return list(doc["targets"] if isinstance(doc, dict) else doc)


def rollout_targets(decls: Sequence[str], assignment: Mapping[str, Mapping[str, str]], *,
                    split: str, n: int, seed: int,
                    eval_names: Sequence[str]) -> list[int]:
    """Train-side rows to roll out on, REFUSING any overlap with the evaluation set.

    `[S24.thresholds]`'s `rollout_targets_split` / `rollout_targets_disjoint`, as code. The draw
    itself is `scmd.eval.smoke.probe_targets` with `side="train"` — the same seeded draw every
    other campaign uses, so "train side of the file split" means here exactly what it means there.

    The disjointness check is on NAMES and not on rows, deliberately: `decls.txt` repeats nine
    names over corpus_v2, so a name-to-row map is one-to-many and a row-level check would pass
    while the policy trained on a duplicate of an evaluation target under another row index.
    """
    from scmd.eval.smoke import probe_targets

    rows = probe_targets(decls, assignment, split=split, n=n, seed=seed, side="train")
    banned = set(eval_names)
    overlap = sorted({decls[i] for i in rows} & banned)
    if overlap:
        raise SystemExit(
            f"{len(overlap)} rollout target(s) are in the evaluation set, e.g. {overlap[:3]}. "
            "[S24.thresholds].rollout_targets_disjoint = true: a policy trained on the targets its "
            "delta is read on measures memorisation of a 200-row set, not a better denoising "
            "order. This is a refusal and not a filter — a silently shrunk draw is the shape the "
            "gold-oracle failure had.")
    return rows


def render_round(model: Any, env: Any, policy: Any, src: Any, ds: Any, rows: list[int], *,
                 group: int, chunk: int, seed: int, round_idx: int, device: str,
                 vocab_size: int, tokenizer: Any) -> tuple[list[dict[str, Any]], list[Any]]:
    """Sample `group` trajectories for every target in `rows`; return candidate rows and rollouts.

    Buffers are moved to CPU as each chunk closes. They are the training record and are held until
    Lean answers for the whole round, and holding a round's features on the card would spend VRAM
    the model is using — the same "never RETAIN the heavy object" rule that shaped the rollout
    format in the first place (P12 caveat 5).
    """
    import torch

    from scmd.eval.harness import TargetSpec, render_candidate
    from scmd.rl.env import Rollout, RolloutBuffer, RolloutStep
    from scmd.tok.render import PointerError

    def _to_cpu(buf: RolloutBuffer) -> RolloutBuffer:
        return RolloutBuffer(steps=tuple(
            RolloutStep(step=s.step, features=s.features.detach().cpu(),
                        support=s.support.detach().cpu(),
                        order=tuple(o.detach().cpu() for o in s.order))
            for s in buf.steps))

    cands: list[dict[str, Any]] = []
    chunks: list[Any] = []
    for lo in range(0, len(rows), chunk):
        sub = rows[lo:lo + chunk]
        batch = src(sub)
        gen = torch.Generator(device=torch.device(device))
        pgen = torch.Generator(device=torch.device(device))
        # (round, chunk) seeding: a resumed round redraws the same trajectories, and two rounds
        # never share a stream — the `--per-draw-seed` lesson from the screen, one tool along.
        gen.manual_seed(int(seed) * 1_000_003 + round_idx * 1_009 + lo)
        pgen.manual_seed(int(seed) * 7_919 + round_idx * 101 + lo)
        rollouts = env.rollout(model, batch, policy, n_draws=group, stochastic=True,
                               generator=gen, policy_generator=pgen)
        for d, ro in enumerate(rollouts):
            y = ro.sampled.y
            for j, i in enumerate(sub):
                row = ds[i]
                ids = [int(t) for t in y[j].tolist()]
                spec = TargetSpec(decl=row.decl, base_names=tuple(row.names))
                try:
                    source = render_candidate(ids, spec, vocab_size, tokenizer=tokenizer)
                except (PointerError, Exception):                 # noqa: BLE001
                    # A render failure is a reward of 0, not a crash: an unrenderable candidate is
                    # a real thing the policy produced and its verdict is `False`. `verify_pool`
                    # short-circuits an empty source without spending a round trip.
                    source = ""
                cands.append({"variant": "rl", "decl": row.decl, "draw": d, "source": source,
                              "base_names": list(row.names), "ids_sha": _ids_sha(ids),
                              "example": j, "chunk": lo, "row": i})
        chunks.append({"lo": lo, "sub": sub,
                       "buffers": [_to_cpu(ro.buffer) for ro in rollouts]})
    return cands, chunks


def verify(cands_path: Path, out_path: Path, *, workers: int, timeout_s: int) -> dict[str, bool]:
    """Run the pooled verifier as a subprocess and read back `(decl, draw) -> verified`.

    A subprocess and not an import: `verify_pool.py` owns a REPL pool whose workers must die with
    the round, and the driver holds a CUDA context. Two long-lived resources in one process is the
    arrangement that produced orphaned `repl` processes at 1.5 GB Pss each.
    """
    cmd = [sys.executable, str(_REPO / "tools" / "measure" / "verify_pool.py"),
           "--candidates", str(cands_path), "--out", str(out_path),
           "--workers", str(workers), "--timeout-s", str(timeout_s)]
    p = subprocess.run(cmd, cwd=_REPO, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"verify_pool failed (rc={p.returncode}):\n{p.stderr[-3000:]}")
    got: dict[str, bool] = {}
    for ln in out_path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            got[f"{r['decl']}#{int(r['draw'])}"] = bool(r.get("verified", False))
    return got


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--at-step", type=int, default=263800,
                    help="[S24]'s frozen substrate: the s17-pilot40m-scmd terminal checkpoint")
    ap.add_argument("--trainer", default="grpo", choices=("grpo", "gfn"))
    ap.add_argument("--rounds", type=int, default=24)
    ap.add_argument("--targets-per-round", type=int, default=32)
    ap.add_argument("--group", type=int, default=8, help="draws per target — GRPO's group")
    ap.add_argument("--chunk", type=int, default=8, help="targets per forward batch")
    ap.add_argument("--pool", type=int, default=0,
                    help="how many distinct train targets the run cycles through (0 = rounds x "
                         "targets-per-round, i.e. every round sees fresh targets)")
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--steps", type=int, default=32, help="denoising steps — the campaign anchor")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--split", default="file")
    ap.add_argument("--eval-names", required=True,
                    help="the pinned evaluation set the rollouts must NOT touch")
    ap.add_argument("--workers", type=int, default=8, help="[S24.thresholds].verify_workers")
    ap.add_argument("--verify-timeout-s", type=int, default=300)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--force-local-gpu", action="store_true")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--resume", action="store_true",
                    help="continue from policy-last.pt and skip rounds already in the trace")
    ap.add_argument("--measured-at", default="")
    args = ap.parse_args()

    import torch

    from scmd.data.splits import load_assignment
    from scmd.eval.variants import resolve as resolve_variant
    from scmd.eval.smoke import load_eval_model
    from scmd.rl.env import DenoiseEnv
    from scmd.rl.policy import CnnPolicy
    from scmd.rl.train import Group, PolicyTrainer, TrainConfig
    from scmd.tok.hf import LeanTokenizer
    from scmd.train.run import RunSpec, ShardSource

    cfg = load_host_config()
    if args.device.startswith("cuda") and not cfg.is_gpu_host() and not args.force_local_gpu:
        raise SystemExit(f"refusing --device {args.device} on host {cfg.name!r}: role "
                         f"{cfg.role!r} is not a GPU host. --device cpu runs here; "
                         "--force-local-gpu if you mean it.")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    spec = RunSpec.load(Path(args.config))
    src = ShardSource.from_host(cfg, spec, device=args.device)
    ds, reader = src.base.epoch(0), src.base.reader
    assignment = load_assignment(cfg.shard_root / spec.shard)
    tok = LeanTokenizer.from_artifact(spec.tokenizer)

    eval_names = read_eval_names(args.eval_names)
    pool_n = args.pool or (args.rounds * args.targets_per_round)
    pool_rows = rollout_targets(reader.decls, assignment, split=args.split, n=pool_n,
                                seed=spec.seed, eval_names=eval_names)
    print(f"{len(pool_rows)} train-side rollout targets ({args.split} split), disjoint from "
          f"{len(eval_names)} pinned evaluation targets", file=sys.stderr)

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       step=int(args.at_step), device=args.device)
    for p in model.parameters():            # the frozen-model constraint, as code
        p.requires_grad_(False)

    policy = CnnPolicy().to(args.device)
    trainer = PolicyTrainer(policy, TrainConfig(trainer=args.trainer, lr=args.lr))
    env = DenoiseEnv(resolve_variant("baseline", steps=args.steps, temperature=args.temperature))

    trace_path = out_dir / f"trace-{args.trainer}.jsonl"
    done_rounds: set[int] = set()
    if args.resume and trace_path.exists():
        for ln in trace_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                done_rounds.add(int(json.loads(ln)["round"]))
        ck = out_dir / f"policy-{args.trainer}-last.pt"
        if ck.exists():
            trainer.load_state_dict(torch.load(ck, map_location=args.device, weights_only=False))
            print(f"resumed from {ck} at round {max(done_rounds) + 1}", file=sys.stderr)

    t_start = time.time()
    fh = trace_path.open("a" if args.resume else "w", encoding="utf-8")
    with ema.average_parameters(model):
        for r in range(args.rounds):
            if r in done_rounds:
                continue
            t0 = time.time()
            lo = (r * args.targets_per_round) % len(pool_rows)
            rows = [pool_rows[(lo + k) % len(pool_rows)] for k in range(args.targets_per_round)]

            cands, chunks = render_round(
                model, env, policy, src, ds, rows, group=args.group, chunk=args.chunk,
                seed=spec.seed, round_idx=r, device=args.device,
                vocab_size=tok.vocab_size, tokenizer=tok)
            t_sample = time.time() - t0

            cpath = out_dir / f"round-{r:03d}-candidates.jsonl"
            vpath = out_dir / f"round-{r:03d}-verdicts.jsonl"
            cpath.write_text("".join(json.dumps(c, sort_keys=True) + "\n" for c in cands),
                             encoding="utf-8")
            t1 = time.time()
            verdicts = verify(cpath, vpath, workers=args.workers, timeout_s=args.verify_timeout_s)
            t_verify = time.time() - t1

            by_decl: dict[str, list[str]] = {}
            for c in cands:
                by_decl.setdefault(c["decl"], []).append(c["ids_sha"])
            groups: list[Group] = []
            for ch in chunks:
                for j, i in enumerate(ch["sub"]):
                    decl = ds[i].decl
                    rewards = torch.tensor(
                        [1.0 if verdicts.get(f"{decl}#{d}", False) else 0.0
                         for d in range(args.group)], dtype=torch.float32)
                    groups.append(Group(example=j, buffers=list(ch["buffers"]),
                                        rewards=rewards, ids_sha=tuple(by_decl.get(decl, ()))))
            stats = trainer.step(groups)

            row = dict(stats.as_dict(), round=r, n_targets=len(rows),
                       sample_s=round(t_sample, 1), verify_s=round(t_verify, 1),
                       wall_s=round(time.time() - t0, 1), trainer=args.trainer)
            fh.write(json.dumps(row, sort_keys=True) + "\n")
            fh.flush()
            torch.save(trainer.state_dict(), out_dir / f"policy-{args.trainer}-last.pt")
            print(f"round {r:>3}  loss {stats.loss:+.4f}  reward {stats.mean_reward:.4f}  "
                  f"discordant {stats.n_discordant}/{stats.n_groups}  "
                  f"distinct {stats.distinct_frac:.3f}  |g| {stats.grad_norm:.3f}  "
                  f"({t_sample:.0f}s sample + {t_verify:.0f}s Lean)", file=sys.stderr, flush=True)
    fh.close()

    summary = {
        "_doc": "S24's finetune run. NOT A GATED MEASUREMENT — `scmd.eval.cli s24-gate` emits.",
        "run": args.run, "at_step": args.at_step, "trainer": args.trainer,
        "host": cfg.name, "device": args.device,
        "rounds": args.rounds, "targets_per_round": args.targets_per_round,
        "group": args.group, "rollout_targets_pool": len(pool_rows),
        "rollout_targets_split": args.split, "rollout_targets_disjoint": True,
        "steps": args.steps, "temperature": args.temperature, "lr": args.lr,
        "verify_workers": args.workers,
        "eval_names": str(args.eval_names), "n_eval_names": len(eval_names),
        "policy_param_count": policy.param_count,
        "wall_hours": round((time.time() - t_start) / 3600.0, 4),
        "measured_at": args.measured_at,
        "trace": trace_path.name,
        "policy": f"policy-{args.trainer}-last.pt",
    }
    (out_dir / f"finetune-{args.trainer}-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"-> {out_dir}/finetune-{args.trainer}-summary.json", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
