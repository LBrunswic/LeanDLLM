"""SEED A RECOVERY RUN from a negated checkpoint — stage 2's launcher, and nothing else.

    # write the seed, print the launch command, allocate no GPU
    python tools/measure/negate_ckpt.py --from-run s17-pilot40m-scmd --spec enc0-ff-f1 \
        --config configs/pilot40m.toml --run-id s-neg-enc0ff1 --dry-run

    # for real
    python tools/measure/negate_ckpt.py --from-run s17-pilot40m-scmd --spec enc0-ff-f1 \
        --config configs/pilot40m.toml --run-id s-neg-enc0ff1

    # then, on node1, the ordinary trainer — this tool launches nothing
    python -m scmd.train.run --config configs/pilot40m.toml --run-id s-neg-enc0ff1 --resume

TWO MODES, AND THE SECOND IS THE ONE AN OVERFITTING EXPERIMENT NEEDS.

**RESTART (default).** A seed at step 0: the LR schedule restarts, warmup included, and the run is a
fresh 100 epochs from perturbed weights. That is the warm-start question.

**BRANCH (`--preserve-step`).** A seed at the SOURCE's step, carrying its `data_position` and its
`RngSnapshot` verbatim. The LR schedule is a closed form of the step counter, so it simply
continues; the data order is the one the source would have seen; the corruption draws are the ones
it would have drawn. **The only changed variable is the sign of one tensor** — which is what makes
the source's own remaining trajectory a PAIRED control rather than a similar run.

    # branch the AR arm at its measured held-out minimum (epoch 8) with no perturbation at all:
    # the control-of-the-control, and the gate that proves --preserve-step preserved everything
    python tools/measure/negate_ckpt.py --from-run s17-pilot40m-ar --from-step 21104 \
        --preserve-step --no-negate --from raw --keep-optimizer \
        --config configs/ar40m-neg-branch.toml --run-id ar-e8-ctl

Branch mode FORCES `--from raw` and `--keep-optimizer` and refuses anything else: `--from ema`
overwrites the parameters with the shadow, which ends the trajectory rather than continuing it, and
dropping Adam's moments at 99% of peak LR mid-run is a second intervention that would confound the
first. It also asserts that this config's schedule returns the source checkpoint's own recorded
`lr` at that step — exact equality, both sides being `LrSchedule.lr(step)` — so a branch under a
config whose schedule differs is refused rather than silently re-annealed.

WHAT IT WRITES. One valid checkpoint in a fresh run directory, carrying the source run's weights
with `--spec`'s negation applied. `--resume` then finds it, `require_same_config`
passes because the config saved here IS the config the launch reads, and the run trains forward
from the seed's step with the negated weights. No config-schema change, no new entrypoint, no
branch in the training loop — the trainer cannot tell this from an ordinary restart, which is the
property that makes the recovery curve comparable to the original run's.

═══ THREE DECISIONS THIS TOOL TAKES, EACH OF WHICH IS A FORK ════════════════════════════════════

**1. It seeds from the EMA WEIGHTS by default (`--from ema`).** §8.1 evaluates the EMA weights and
`doc/heldout-curves.md`'s 0.223555 is an EMA number, so the raw parameters are a point no published
measurement of this run describes. `--from raw` takes the other branch; it is a different
experiment and the artifact records which was taken.

**2. It DROPS the optimizer state by default.** Adam's second moment is a per-coordinate scale
fitted to the pre-negation basin and its first moment is a direction that, after a sign flip,
points into the perturbation rather than out of it. Keeping them is a third arm, not a default —
`--keep-optimizer` runs it, and the reason to want it is that `khalil2025not` fine-tunes rather
than restarts, so the paper's own recovery is closer to the kept-state branch than to this one.

  **BRANCH MODE OVERRIDES THIS DEFAULT, AND THE TWO REASONS WERE NEVER READ AGAINST EACH OTHER.**
  `--preserve-step` *forces* `--keep-optimizer` (see the refusal below), argued from a different
  consideration: dropping Adam's moments mid-run at ~99% of peak LR is a second intervention that
  would confound the arm. That argument is sound and it does not answer this one. So a branch
  carries, across a sign flip, exactly the first moment this paragraph calls wrong-facing.

  What is and is not symmetric, since the fix is not obvious. `exp_avg_sq` is a running mean of
  SQUARED gradients, invariant under a sign flip, and carrying it is unambiguously right.
  `exp_avg` is a running mean of gradients and is not — but **negating it is not the fix either**,
  for the same reason stated for the EMA shadow below: the mirror argument needs
  `grad(-w) = -grad(w)`, which holds only if the loss is odd in those coordinates, and GELU is not
  odd. Neither frame is principled. The honest description is a transient of known shape and
  unknown size — the first ~1/(1-beta1) updates after the flip are dominated by a direction
  accumulated at a point the perturbation was chosen to be maximally far from — present in the arm
  and absent from its control.

  It is measurable rather than merely admitted: read the arm's per-step update norm across the
  flip against the control's at the same step. And nothing in this repo WRITES a moment tensor
  today; the granularity available here is whole-state carry-or-drop. The one existing reader is
  `scmd.eval.graddiag.adam_state_from_checkpoint`, which loads `opt/<idx>/exp_avg` and
  `opt/<idx>/exp_avg_sq` and maps them onto parameters through `loop.param_groups`' ordering — any
  future selective writer must reuse that mapping rather than re-derive it, because the groups are
  built by module type and tensor rank and an empty group is dropped, so an index is not a name.
  The record below carries this as `optimizer_frame` so an artifact discloses it without this page.

**3. The LR schedule restarts from step 0**, warmup included, because the schedule is a closed form
of the step counter (`loop.py`) and step 0 is what a seed checkpoint means. The recovery therefore
gets the full peak LR rather than the floor the source run ended at. That is the intended
experiment — a restart at the floor LR cannot leave the basin — but it is the single largest
difference from "fine-tuning" as the paper means it, and any comparison must say so.
**Under `--preserve-step` this decision does not arise** — the schedule continues, and the LR
assert is what guarantees that rather than assuming it. Decisions 1 and 2 also do not arise there:
branch mode forces `raw` weights and a carried optimizer, for the reasons above.

WHAT IT REFUSES. A destination that already has a checkpoint; a source whose corpus id differs from
this host's shard; a tier mismatch between the source checkpoint and the destination config; an
arm whose algebra says it is an exact identity, because seeding a 1.4-day run with a no-op is the
single most expensive way to learn something `screen` prints in 25 seconds; and, in branch mode, an
LR discontinuity, an `ema_n_updates` that disagrees with the step (which would trip `run_step`'s
own assertion on the first step), `--from ema`, or a dropped optimizer.

NOT A GATED MEASUREMENT. It writes no `[m]` figure, reads no threshold, and produces a checkpoint
plus a JSON record of how it was made.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main(argv: list[str] | None = None) -> int:             # noqa: PLR0915 — one driver
    import torch

    from scmd.common.paths import load_host_config
    from scmd.model import negate as N
    from scmd.model.scmd import TIERS, build as build_model
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.ema import Ema
    from scmd.train.loop import IndexStream, build_optimizer
    from scmd.train.run import RunPaths, RunSpec, ShardSource, shard_identity

    ap = argparse.ArgumentParser(prog="negate_ckpt", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-run", required=True, help="the run whose checkpoint is negated")
    ap.add_argument("--from-step", type=int, default=-1, help="source step; -1 = newest valid")
    ap.add_argument("--spec", default="", help="a `scmd.model.negate.CATALOGUE` arm")
    ap.add_argument("--no-negate", action="store_true",
                    help="write the copy with NO arm applied — the control branch. The point of "
                         "producing it with this tool rather than by hand is that it goes through "
                         "the identical code path, so a difference between control and arm cannot "
                         "be an artifact of how the seed was made")
    ap.add_argument("--preserve-step", action="store_true",
                    help="BRANCH mode: keep the source's step, epoch, data position and RNG, so "
                         "the LR schedule continues and the data order is the control's")
    ap.add_argument("--config", required=True, help="the RECOVERY run's config, under configs/")
    ap.add_argument("--set", action="append", default=[], metavar="a.b=v",
                    help="override a resolved key — MUST match the --set the launch uses, because "
                         "the saved config is what `require_same_config` compares against")
    ap.add_argument("--run-id", required=True, help="the recovery run's id; must not exist yet")
    ap.add_argument("--from", dest="source_weights", default="ema", choices=("ema", "raw"))
    ap.add_argument("--keep-optimizer", action="store_true",
                    help="carry Adam's moments across the sign flip (see decision 2)")
    ap.add_argument("--host", default="")
    ap.add_argument("--dry-run", action="store_true", help="resolve, print, write nothing")
    args = ap.parse_args(argv)

    cfg = load_host_config(args.host or None)
    spec = RunSpec.load(Path(args.config), args.set or ())
    branch = bool(args.preserve_step)
    if args.no_negate and args.spec:
        raise SystemExit("--no-negate and --spec are contradictory: one writes a control, the "
                         "other writes an arm. Pick.")
    if not args.no_negate and not args.spec:
        raise SystemExit("--spec is required unless --no-negate is given")
    if not args.no_negate and args.spec not in N.CATALOGUE:
        raise SystemExit(f"unknown arm {args.spec!r}; known: {sorted(N.CATALOGUE)}")
    if branch:
        # Both refusals are about keeping the number of manipulated variables at one. Neither is a
        # safety rail around a mistake: each names a SECOND intervention that would ride along
        # invisibly and that nothing downstream could separate from the perturbation.
        if args.source_weights != "raw":
            raise SystemExit(
                "--preserve-step requires --from raw. `--from ema` overwrites the parameters with "
                "the EMA shadow, which ENDS the trajectory rather than continuing it: the weights "
                "the next step would train are not the weights the source was training. That is "
                "restart semantics, and restart mode is what this flag exists to be different "
                "from.")
        if not args.keep_optimizer:
            raise SystemExit(
                "--preserve-step requires --keep-optimizer. Dropping Adam's moments mid-run at "
                "99% of peak LR is a second intervention of its own — the preconditioner needs "
                "1/(1-beta2) steps to rebuild — and a branch that changed both the weights' sign "
                "and the optimizer state could not attribute its result to either.")

    # ── refusals, before anything is built ───────────────────────────────────────────────────────
    dest = RunPaths(cfg.run_dir(args.run_id))
    existing = ckpt_mod.list_checkpoints(dest.ckpt)
    if existing:
        raise SystemExit(
            f"{dest.ckpt} already has {len(existing)} checkpoint(s), newest "
            f"{existing[-1].name}. Seeding into a live run would overwrite a trajectory; pick a "
            "fresh --run-id.")
    if spec.model_tier not in TIERS:
        raise SystemExit(f"run.model_tier {spec.model_tier!r} is not one of {sorted(TIERS)}")

    src_dir = RunPaths(cfg.run_dir(args.from_run)).ckpt
    src_stem = (ckpt_mod.latest_valid(src_dir) if args.from_step < 0
                else ckpt_mod.stem_for(src_dir, args.from_step))
    if src_stem is None:
        raise SystemExit(f"no valid checkpoint under {src_dir}")
    ckpt_mod.validate(src_stem)
    loaded = ckpt_mod.load(src_stem, map_location="cpu")

    src_tier = str(loaded.meta.config_resolved.get("model_tier", "")) or spec.model_tier
    if src_tier != spec.model_tier:
        raise SystemExit(
            f"the source checkpoint was written at tier {src_tier!r} and this config trains "
            f"{spec.model_tier!r}. A seed across that boundary would not even load.")
    ident = shard_identity(cfg, spec)
    src_corpus = str(loaded.meta.config_resolved.get("corpus_id", ""))
    if src_corpus and src_corpus != ident["corpus_id"]:
        raise SystemExit(
            f"the source checkpoint was trained on corpus {src_corpus} and this host's shard is "
            f"{ident['corpus_id']}. The recovery would run on data the weights never saw, and the "
            "curve would not be comparable to the source run's.")

    nspec = None if args.no_negate else N.CATALOGUE[args.spec]
    verdict = None if nspec is None else N.algebra(nspec)
    if verdict is not None and verdict.exact_identity:
        raise SystemExit(
            f"arm {args.spec!r} is an EXACT IDENTITY on this architecture "
            f"({'; '.join(verdict.cancelling)}). Seeding a multi-day run with a no-op is the most "
            "expensive way to learn what `negation_probe.py screen` prints in 25 seconds.")

    # ── build the destination state ──────────────────────────────────────────────────────────────
    model = build_model(spec.model_tier, causal=(spec.arm == "ar"))
    src_ema = Ema(model, decay=float(loaded.meta.ema_decay or spec.ema_decay))
    tcfg = spec.train_config(tokens_per_example=model.cfg.mem_len + model.cfg.ly,
                             corpus_id=ident["corpus_id"])
    opt = build_optimizer(model, tcfg)
    ckpt_mod.restore(loaded, model=model, optimizer=(opt if args.keep_optimizer else None),
                     ema=src_ema, rng=False)
    if args.source_weights == "ema":
        # `copy_to` overwrites the parameters with the shadow. Done BEFORE negation so the arm is
        # applied to the weights the published curve describes, not to the raw ones.
        src_ema.copy_to(model)

    # ── where the seed lands, and the two refusals that make branch mode honest ──────────────────
    if branch:
        step, epoch = int(loaded.meta.step), int(loaded.meta.epoch)
        want_lr = tcfg.schedule().lr(step)
        if want_lr != float(loaded.meta.lr):
            raise SystemExit(
                f"--preserve-step: this config's schedule gives lr={want_lr!r} at step {step} and "
                f"the source checkpoint recorded lr={loaded.meta.lr!r}. The schedule would NOT "
                "continue — the branch would be re-annealed onto a different curve, and every "
                "difference from the control would be confounded with that. Both sides are "
                "`LrSchedule.lr(step)`, so this is exact arithmetic and a mismatch means the "
                "destination config's optim block or `epochs` differs from the source's.")
        if int(loaded.meta.ema_n_updates or -1) != step:
            raise SystemExit(
                f"--preserve-step: ema_n_updates is {loaded.meta.ema_n_updates} against step "
                f"{step}. `Trainer.run_step` asserts these are equal, so the branch would die on "
                "its first step. A source checkpoint where they disagree was not written by a "
                "clean training step.")
    else:
        step = epoch = 0

    report = None
    if nspec is not None:
        slices = N.resolve(model, nspec)
        report = N.apply_(model, nspec)
        if branch:
            # THE SHADOW MOVES WITH THE PARAMETERS, and this is the subtlest line in the tool.
            # In RESTART mode the shadow is rebuilt from the negated weights below, so there is
            # nothing to keep in frame. In BRANCH mode the shadow IS the control's running average
            # and must continue as one: EMA is affine and negation on a coordinate subset is
            # linear, so `EMA(-w) = -EMA(w)` exactly there. Flip both and the average stays one
            # average in one sign frame. Flip only the parameters and the shadow's block becomes
            # `d^n*(+w_old) + (1-d^n)*(-w_new)`, which at decay 0.999 passes through approximately
            # zero around step 693 — and §8.1 evaluates the EMA, so that does not degrade the
            # measurement, it deletes it for ~1,000 steps either side of every fire.
            N.apply_to_tensors_(src_ema.shadow, slices)

    if branch:
        ema = src_ema                           # the continuation of the control's own average
        data_position = loaded.meta.data_position
        rng = loaded.meta.rng
        lr = float(loaded.meta.lr)
    else:
        ema = Ema(model, decay=spec.ema_decay)  # the shadow starts AT the negated weights
        source = ShardSource.from_host(cfg, spec, device="cpu")
        stream = IndexStream(source.n_examples, run_seed=spec.seed, epoch=0,
                             universe=getattr(source, "universe", None))
        data_position = stream.position()
        rng = None                              # `ckpt.save` captures a fresh snapshot
        lr = tcfg.schedule().lr(0)

    record: dict[str, Any] = {
        "tool": "tools/measure/negate_ckpt.py",
        "mode": "branch" if branch else "restart",
        "arm": args.spec or None,
        "rationale": None if nspec is None else nspec.rationale,
        "algebra": None if verdict is None else verdict.as_dict(),
        "negation": None if report is None else report.as_dict(),
        "source": {"run": args.from_run, "stem": src_stem.name, "step": int(loaded.meta.step),
                   "epoch": int(loaded.meta.epoch), "pt_sha256": loaded.meta.pt_sha256,
                   "weights": args.source_weights,
                   "ema_n_updates": loaded.meta.ema_n_updates, "lr": float(loaded.meta.lr)},
        "destination": {"run_id": args.run_id, "config": str(args.config), "set": list(args.set),
                        "step": step, "epoch": epoch, "lr": lr,
                        "model_tier": spec.model_tier, "arm": spec.arm},
        "preserved": None if not branch else {
            "step": step, "epoch": epoch, "lr": lr,
            "data_position": data_position.as_dict(),
            "rng": "carried verbatim from the source checkpoint",
        },
        "decisions": {
            "seeded_from": args.source_weights,
            "optimizer_state": "carried" if args.keep_optimizer else "dropped",
            # The sibling of `ema_shadow` below, and it exists because the two halves of a flip are
            # NOT treated alike: the EMA slices are negated so the average stays in one sign frame,
            # and Adam's moments are not. `exp_avg_sq` is sign-invariant, so carrying it is right;
            # `exp_avg` is not, and negating it is not the fix either (the mirror argument needs an
            # odd loss and GELU is not odd). A reader of this artifact should not have to find that
            # out from a design document. See decision 2 above.
            "optimizer_frame": (
                "moments carried UNFLIPPED across the sign flip; `exp_avg_sq` is sign-invariant so "
                "this is exact for it, while `exp_avg` is a gradient mean accumulated at the "
                "pre-flip point and is a disclosed, unmeasured transient of ~1/(1-beta1) steps. "
                "Negating it is not a fix: the mirror argument needs a loss odd in those "
                "coordinates and GELU is not odd. Price it with the per-step update norm against "
                "the matched control."
            ) if args.keep_optimizer else (
                "moments dropped, so no sign-frame question arises; the LR schedule and Adam's "
                "per-coordinate scale both restart."
            ),
            "lr_schedule": ("continued — the schedule is a closed form of the step counter and "
                            f"lr({step}) matches the source's recorded value exactly"
                            if branch else "restarted at step 0, warmup included"),
            "ema_shadow": ("carried, with the negated slices flipped so the average stays in one "
                           "sign frame" if branch else "rebuilt at the seeded weights"),
        },
        "launch": (f"python -m scmd.train.run --config {args.config} "
                   + "".join(f"--set {s} " for s in (args.set or ()))
                   + f"--run-id {args.run_id} --resume"),
        "host": cfg.name, "torch": torch.__version__, "corpus_id": ident["corpus_id"],
        "n_params": int(sum(p.numel() for p in model.parameters())),
    }

    print(json.dumps(record, indent=2, sort_keys=True), file=sys.stderr)
    if args.dry_run:
        print("--dry-run: nothing written", file=sys.stderr)
        return 0

    dest.ensure()
    arm_note = ("NO arm applied (control branch)" if report is None else
                f"negation arm {args.spec!r} applied to {report.n_elements} parameters "
                f"({report.fraction:.3%})")
    stem = ckpt_mod.save(
        ckpt_mod.stem_for(dest.ckpt, step), model=model, optimizer=opt, ema=ema, step=step,
        epoch=epoch, lr=lr, data_position=data_position, rng=rng,
        config_resolved=tcfg.resolved(), run_id=args.run_id, host=cfg.name,
        notes=(f"SEED ({'branch' if branch else 'restart'}): "
               f"{args.from_run}@{loaded.meta.step} ({args.source_weights} weights) with "
               f"{arm_note}; optimizer "
               f"{'carried' if args.keep_optimizer else 'dropped'}. Written by "
               "tools/measure/negate_ckpt.py, not by a trainer."))
    (dest.root / "negation_seed.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"\nwrote {stem}.pt and {dest.root / 'negation_seed.json'}\n\nlaunch with:\n  "
          f"{record['launch']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
