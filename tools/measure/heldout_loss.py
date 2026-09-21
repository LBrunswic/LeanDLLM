"""HELD-OUT LOSS over a run's checkpoints — the measurement this project has never had.

    # size the design first: 4 checkpoints, a 2,000-row subsample, ~minutes
    python tools/measure/heldout_loss.py --run s17-pilot40m-scmd --pilot

    # the full pass
    python tools/measure/heldout_loss.py --run s17-pilot40m-scmd --draws 8 --micro-batch 32

NOT A GATED MEASUREMENT and structurally unable to become one: nothing here can satisfy a
`required_measurement`, and the artifact carries `not_an_m_figure` saying why. **It is also not a
throughput, MFU or peak-VRAM claim** — those are `gpu24`, node1-only, and refused from this card by
`scmd.model.cli throughput`. A LOSS is a property of the weights and the data, not of the card, so
this pass is legitimately a laptop pass and the banner says so on every run.

WHY IT EXISTS. `eval_metric` has zero rows across every run this project has made, and
`Runner.fit` has no eval branch — so the S17 pilot arm's 100-epoch curve, still falling at
−6.02e-04/epoch at its LR floor, is TRAINING loss on 168,807 examples seen 100 times. That cannot
distinguish continued generalisation from memorisation, and R4 is decided downstream of it.

WHAT MAKES THE NUMBERS COMPARABLE. `scmd.eval.heldout`'s docstring has the argument; the mechanism
here is that **the batches and the corruptions are built ONCE** and every checkpoint is scored
against the identical tensors. Not re-derived per checkpoint from a seed — reused. Common random
numbers is the only design that resolves a 1% change at this population size; the naive one has a
between-example floor of 0.88% of L that no number of draws touches.

THE PASS IS RESUMABLE BY CONSTRUCTION. The artifact is rewritten after every checkpoint, so a
six-hour job killed at hour four has kept what it scored. Re-running skips any step already in the
artifact whose `design_sha` matches.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def _banner(cfg: Any, device: str) -> None:
    print(f"host {cfg.name} · device {device} · this pass measures a LOSS. It is not a throughput, "
          "MFU or peak-VRAM claim and carries no [m] obligation on a gpu24 row.", file=sys.stderr)


def _steps_for(ckpt_dir: Path, want: str) -> list[int]:
    """`all`, a `lo-hi` range, or a comma list — resolved against the checkpoints that EXIST."""
    from scmd.train import ckpt as ckpt_mod

    have = sorted(int(p.stem.split("_")[-1]) for p in ckpt_mod.list_checkpoints(ckpt_dir))
    if not have:
        raise SystemExit(f"no checkpoints under {ckpt_dir}")
    if want in ("", "all"):
        return have
    if "-" in want and "," not in want:
        lo, hi = (int(x) for x in want.split("-", 1))
        return [s for s in have if lo <= s <= hi]
    asked = [int(x) for x in want.split(",") if x.strip()]
    missing = [s for s in asked if s not in have]
    if missing:
        raise SystemExit(f"asked for steps with no valid checkpoint: {missing}")
    return asked


def main() -> int:                                          # noqa: PLR0912, PLR0915 — one driver
    import torch

    from scmd.common.paths import load_host_config
    from scmd.data.shard import ShardReader
    from scmd.data.splits import load_assignment
    from scmd.eval.heldout import UNION, aggregate, heldout_design, paired, trend
    from scmd.eval.smoke import load_eval_model
    from scmd.model.objective import ArObjective, MdlmObjective
    from scmd.train.run import RunPaths, RunSpec, ShardSource, shard_identity

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True, help="run id under $data_root/runs")
    ap.add_argument("--config", default="configs/pilot40m.toml",
                    help="the run's config — read for the shard, tokenizer, seed and model tier")
    ap.add_argument("--draws", type=int, default=8,
                    help="stratified `t` midpoints per row; FORCED to 1 on the AR arm")
    ap.add_argument("--micro-batch", type=int, default=32)
    ap.add_argument("--autocast", default="",
                    help="bf16 | fp32; default = the run's own `precision.autocast`. THE TRAINING "
                         "CURVE THIS IS COMPARED AGAINST WAS COMPUTED UNDER THE RUN'S SETTING, so "
                         "matching it is the honest default and fp32 would be a second program")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--steps", default="all", help="all | lo-hi | a comma list of steps")
    ap.add_argument("--epoch", type=int, default=-1,
                    help="the EpochSpec epoch the eval slate is drawn at; default = the run's last")
    ap.add_argument("--pilot", action="store_true",
                    help="2,000 rows, 4 draws, 4 checkpoints — sizes the full pass, ~minutes")
    ap.add_argument("--limit", type=int, default=0, help="subsample the held-out rows (0 = all)")
    ap.add_argument("--decode-contract", default="", choices=("", "shard-vocab", "run-config"),
                    help="GAP-RUNS-016: acknowledge a deliberate model/shard vocabulary mismatch. "
                         "The s18 held-out forensic reads a pointer-blind run under its own broken "
                         "config on purpose — that invocation now says `run-config` in its argv "
                         "instead of passing silently. Everything else refuses.")
    ap.add_argument("--out", default="")
    # THE ARM'S OWN OVERRIDES, AND THEIR ABSENCE WAS A DEFECT THAT OUTLIVED A WHOLE CAMPAIGN.
    # `tools/sweep.py` trains each arm with `--set data.shard=... data.tokenizer=... run.model_tier=...`
    # and then scored it with the BATCH config alone, so every `[S34]` arm was measured on
    # `configs/micro.toml`'s corpus_v2/ms16k whatever it had trained on — one `design_sha` across
    # twelve arms and four shards, which is the proof rather than a coincidence. For a `dual_key`
    # arm that is fatal rather than merely untidy: corpus_v2 carries no `<sig>`, and 15848 is an
    # unrelated ordinary token under ms16k, so the readout under test was switched off during the
    # measurement of it. `run.py` refuses that pairing at TRAINING time; this path never reaches
    # that guard, so the flag is what makes the refusal reachable here too.
    ap.add_argument("--set", dest="sets", action="append", default=[],
                    metavar="KEY=VALUE", help="config override, repeatable — the arm's own\n"
                         "`data.shard` / `data.tokenizer` / `run.model_tier`, exactly as `--set`\n"
                         "means to `scmd.train.run`")
    args = ap.parse_args()

    cfg = load_host_config()
    _banner(cfg, args.device)
    spec = RunSpec.load(Path(args.config), tuple(args.sets))
    shard_dir = cfg.shard_root / spec.shard
    reader = ShardReader(shard_dir)
    ident = shard_identity(cfg, spec)

    ckpt_dir = RunPaths(cfg.run_dir(args.run)).ckpt
    steps = _steps_for(ckpt_dir, args.steps)
    draws, limit = args.draws, args.limit
    if args.pilot:
        draws, limit = 4, 2000
        steps = [steps[0], *steps[-3:]] if len(steps) > 3 else steps
        print(f"PILOT: {len(steps)} checkpoints x {limit} rows x {draws} draws. The output is "
              "stamped `pilot` and its `design_sha` differs from a full pass's.", file=sys.stderr)

    # The arm comes from the CHECKPOINT, never from a flag: `require_arm` then makes a mismatch a
    # hard error instead of a plausible number, which is the property §9's whole comparison needs.
    _m0, _e0, meta0 = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                      device="cpu", step=steps[-1])
    arm = str(meta0.config_resolved.get("arm", "scmd"))
    ckpt_corpus = str(meta0.config_resolved.get("corpus_id", ""))
    if ckpt_corpus and ckpt_corpus != ident["corpus_id"]:
        raise SystemExit(
            f"the shard on this host is {ident['corpus_id']} and the checkpoint was trained on "
            f"{ckpt_corpus}. Scoring across that boundary produces a held-out loss on a corpus the "
            "model never saw, and nothing downstream would say so.")
    del _m0, _e0

    epoch = int(meta0.config_resolved.get("epochs", spec.epochs)) - 1 if args.epoch < 0 \
        else args.epoch
    design = heldout_design(reader.decls, load_assignment(shard_dir), arm=arm, m=draws,
                            epoch=epoch, run_seed=spec.seed, limit=limit,
                            micro_batch=args.micro_batch,
                            shard=spec.shard, corpus_id=ident["corpus_id"])
    print(f"arm {arm} · design {design.design_sha[:16]} · epoch {design.epoch} · "
          f"populations {design.populations} · {len(design.rows)} rows x {design.m} draws = "
          f"{len(design.rows) * design.m} evaluations x {len(steps)} checkpoints", file=sys.stderr)

    ac = (args.autocast or spec.autocast).lower()
    if ac not in ("bf16", "fp32"):
        raise SystemExit(f"--autocast must be bf16 or fp32, got {ac!r}")
    ac_dtype = torch.bfloat16 if ac == "bf16" else None
    print(f"autocast {ac} (the run trained under {spec.autocast})", file=sys.stderr)

    dest = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / "heldout_loss" / f"{args.run}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    done: dict[int, dict[str, Any]] = {}
    if dest.is_file():
        prev = json.loads(dest.read_text(encoding="utf-8"))
        if prev.get("design", {}).get("design_sha") == design.design_sha:
            was = str(prev.get("provenance", {}).get("autocast", ""))
            if was and was != ac:
                raise SystemExit(
                    f"the artifact was scored under autocast {was!r} and this pass would use "
                    f"{ac!r}. The design is the same; the PROGRAM is not, and a curve whose points "
                    "were computed in two precisions is not one curve. Re-run whole, or pass "
                    f"--autocast {was}.")
            done = {int(c["step"]): c for c in prev.get("checkpoints", [])}
            print(f"resuming: {len(done)} checkpoints already scored under this design",
                  file=sys.stderr)

    src = ShardSource.from_host(cfg, spec, device=args.device,
                                decode_contract=args.decode_contract)
    src.set_epoch(design.epoch)
    obj = MdlmObjective(p_tac=spec.p_tac, seed=spec.seed) if arm == "scmd" else ArObjective()

    # ── build the batches and the corruptions ONCE. This is the CRN, made structural: every
    # checkpoint below is handed the identical tensors rather than a promise that a seed would
    # reproduce them.
    t0 = time.time()
    built: list[tuple[dict[str, Any], list[Any]]] = []
    for ci, ch in enumerate(design.chunks):
        batch = src(list(ch.rows))
        corr = []
        if arm == "scmd":
            for tval in design.t_grid:
                tv = torch.full((len(ch.rows),), float(tval), device=batch["proof"].device)
                corr.append(obj.draw(batch, t=tv))
        built.append((batch, corr))
        if ci % 50 == 0:
            print(f"  assembling chunk {ci}/{len(design.chunks)} · {time.time() - t0:.0f}s",
                  file=sys.stderr)
    print(f"assembled {len(built)} chunks in {time.time() - t0:.0f}s", file=sys.stderr)

    scored_by_step: dict[int, Any] = {}
    for si, step in enumerate(steps):
        if step in done:
            continue
        from scmd.eval.heldout import Scored

        tc = time.time()
        model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                           device=args.device, step=step)
        sc = Scored(step=step)
        sc.ensure(len(design.chunks), design.m)
        ctx = (torch.autocast(device_type=args.device.split(":")[0], dtype=ac_dtype)
               if ac_dtype is not None else contextlib.nullcontext())
        with torch.no_grad(), ema.average_parameters(model), ctx:
            for ci, (batch, corr) in enumerate(built):
                if arm == "scmd":
                    for j, c in enumerate(corr):
                        lt = obj.terms(model, batch, corruption=c)
                        sc.add(ci, j, loss_sum=float(lt.loss_sum), denom=float(lt.denom),
                               n_masked=int(lt.n_masked))
                else:
                    lt = obj.terms(model, batch)
                    sc.add(ci, 0, loss_sum=float(lt.loss_sum), denom=float(lt.denom),
                           n_masked=int(lt.n_masked))
        del model, ema
        if args.device.startswith("cuda"):
            torch.cuda.empty_cache()
        scored_by_step[step] = sc
        row: dict[str, Any] = {"step": step, "wall_s": round(time.time() - tc, 1),
                               "ema": True, "populations": {}}
        from scmd.common.schemas import SPLITS

        for pop in (UNION, *SPLITS):
            row["populations"][pop or "union"] = aggregate(sc, design, pop)
        # THE PER-CHUNK VECTOR, so a comparison ACROSS runs is recoverable after the fact.
        # `paired()` below differences two `Scored` objects, which exist only inside this process —
        # so a sweep, whose arms are separate invocations, could not pair them at all: it read the
        # aggregate `loss` and ranked on an UNPAIRED number. `sd_per_chunk`/`se_unpaired` were
        # persisted but the vector was not, and the sd of a difference is not recoverable from two
        # marginal sds. That is why the 2026-08-09 `warmup` batch reported a spread (0.0169) inside
        # its own se_unpaired (0.0210) with no way to tighten it. 132 floats per population.
        row["per_chunk"] = {
            (pop or "union"): sc.per_chunk(design.chunks_in(pop)) for pop in (UNION, *SPLITS)
        }
        done[step] = row
        _write(dest, args, cfg, design, done, arm, ident, meta, autocast=ac)
        print(f"  [{si + 1}/{len(steps)}] step {step}: "
              f"union {row['populations']['union']['loss']:.6f} "
              f"({row['wall_s']:.0f}s)", file=sys.stderr)

    # ── paired deltas against the newest scored checkpoint, and the slope that answers the question
    ref = max(scored_by_step) if scored_by_step else None
    extra: dict[str, Any] = {}
    if ref is not None and len(scored_by_step) > 1:
        extra["paired"] = {"reference_step": ref, "note":
                           "computed only over checkpoints scored in THIS invocation; a resumed "
                           "run keeps the per-checkpoint rows and re-derives these on a full pass",
                           UNION or "union": [
                               {"step": s, **paired(scored_by_step[s], scored_by_step[ref], design)}
                               for s in sorted(scored_by_step) if s != ref]}
    pts = sorted((float(s), float(r["populations"]["union"]["loss"])) for s, r in done.items())
    if len(pts) >= 3:
        spe = _steps_per_epoch(meta0)
        extra["trend"] = {"union_all": trend(pts)}
        late = [(x, y) for x, y in pts if x >= pts[-1][0] - 16 * spe]
        if len(late) >= 3:
            extra["trend"]["union_late"] = trend([(x / spe, y) for x, y in late])
            extra["trend"]["union_late"]["window_steps"] = [late[0][0], late[-1][0]]
            extra["trend"]["union_late"]["x_unit"] = "epoch"
    _write(dest, args, cfg, design, done, arm, ident, meta0, autocast=ac, extra=extra)
    print(f"wrote {dest}", file=sys.stderr)
    if "trend" in extra and "union_late" in extra["trend"]:
        u = extra["trend"]["union_late"]
        print(f"LATE-WINDOW HELD-OUT SLOPE: {u['slope']:+.6e}/epoch  se {u['se']:.3e}  "
              f"t {u['t']:+.2f}  R2 {u['r2']:.4f}  ({u['rel_pct_per_x']:+.3f} %/epoch)",
              file=sys.stderr)
    return 0


def _steps_per_epoch(meta: Any) -> float:
    n = float(meta.config_resolved.get("n_examples", 0) or 0)
    mb = float(meta.config_resolved.get("micro_batch", 0) or 0)
    ac = float(meta.config_resolved.get("accum_steps", 0) or 0)
    return max(1.0, -(-n // (mb * ac))) if n and mb and ac else 1.0


def _write(dest: Path, args: Any, cfg: Any, design: Any, done: dict[int, Any], arm: str,
           ident: Any, meta: Any, *, autocast: str = "", extra: dict[str, Any] | None = None) -> None:
    import torch

    doc = {
        "run_id": args.run,
        "arm": arm,
        "estimator": design.estimator,
        "estimator_note":
            "MDLM: loss_sum/denom over MASKED positions with 1/t weights, which cancel between "
            "numerator and denominator — so this is ~E_t[mean per-position CE], NOT a NELBO. AR: "
            "unweighted mean over all Ly positions including the <pad> tail. The two are different "
            "estimands and must never share an axis.",
        "design": design.as_dict(),
        "micro_batch": args.micro_batch,
        "pilot": bool(args.pilot),
        "provenance": {
            "host": cfg.name, "device": args.device, "torch": torch.__version__,
            "corpus_id": ident["corpus_id"],
            # THE RESOLVED VALUE, not the flag. `--autocast` is normally empty and the run's own
            # `precision.autocast` is what applies; recording the flag would have written "" beside
            # numbers computed in bf16, which is a provenance defect in a measurement artifact and
            # is exactly what a reader would later have to guess at.
            "autocast": autocast,
            "not_an_m_figure":
                "a LOSS measured on this host's card. No throughput, MFU or peak-VRAM claim is "
                "made and none could be: those rows are gpu24 and node1-only by design.",
        },
        "checkpoints": [done[s] for s in sorted(done)],
        **(extra or {}),
    }
    dest.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
