"""NEGATION RESTART, stages 0 and 1 — is `khalil2025not`'s perturbation even STRONG on this model?

    # stage 0, free, no corpus, no card: which arms are exact no-ops, and how far does each move
    # the logits? Run it against random init first, then against the real checkpoint.
    python tools/measure/negation_probe.py screen --tier pilot
    python tools/measure/negation_probe.py screen --run s17-pilot40m-scmd --device cpu

    # stage 1, ~1 GPU-hour: the held-out loss JUMP each surviving arm causes. This is C1, measured.
    python tools/measure/negation_probe.py c1 --run s17-pilot40m-scmd --limit 2000 --draws 4

NOT A GATED MEASUREMENT, and structurally unable to become one: nothing here can satisfy a
`required_measurement`, no threshold in `config/gates.toml` is read or written, and the artifact
carries `not_an_m_figure` saying so. It is a screen that decides whether a 1.4-day training run is
worth launching, which is the cheapest question in the sequence and the one nobody asks.

═══ WHAT THE TWO STAGES ARE FOR, AND WHY NEITHER IS THE OTHER ═══════════════════════════════════

**`screen` detects identities. It does NOT rank arms.** `scmd.model.negate`'s docstring lists three
exact cancellations in this architecture; `screen` confirms them on real tensors and reports the
relative logit movement of everything else. But at RANDOM INITIALISATION attention logits are
near-uniform, so negating `q` — which flips every logit's sign — barely moves the softmax and reads
as a weak arm. It is not weak on a trained model; it is weak on a model that is not attending to
anything yet. `screen --run` re-runs the same pass against the trained EMA weights, and the gap
between the two columns is itself informative.

**`c1` ranks them, on the quantity the hypothesis is about.** `khalil2025not`'s condition C1 is
"pushes the parameters far from the optimal set", and the operational form of that here is: how
much does held-out loss rise the instant the weights are flipped, before any recovery? An arm that
barely moves it is not a restart, it is a nudge; an arm that sends it above the epoch-1 value
(0.500067, `doc/heldout-curves.md`) has discarded more than the run's first epoch bought and its
recovery is a retrain wearing a warm-start's name. Both ends are readable BEFORE spending 1.4 days.

The design is `scmd.eval.heldout`'s, reused whole: the batches and the corruptions are built ONCE
and every arm is scored against the identical tensors, so the between-example variance cancels in
the paired delta. That is what makes a 2,000-row subsample enough to separate the arms.

WHAT THIS TOOL DELIBERATELY DOES NOT MEASURE. Recovery. An arm that clears both stages is a
candidate for `tools/measure/negate_ckpt.py`, which seeds a real run; recovery is a training
question and a training run is the only honest instrument for it.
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
    print(f"host {cfg.name} · device {device} · this pass measures an ALGEBRAIC property and a "
          "LOSS. It is not a throughput, MFU or peak-VRAM claim and carries no [m] obligation.",
          file=sys.stderr)


def _provenance(cfg: Any, device: str) -> dict[str, Any]:
    import torch

    return {
        "host": cfg.name, "device": device, "torch": torch.__version__,
        "not_an_m_figure":
            "a screen, not a gate. No `config/gates.toml` threshold is read or written by this "
            "tool and no `required_measurement` can be satisfied from it.",
        "paper": "khalil2025not (CVPR 2025), weight negation; C1 = strong, C2 = resilient",
    }


# ══ stage 0 ══════════════════════════════════════════════════════════════════════════════════════
def cmd_screen(args: argparse.Namespace) -> int:
    from scmd.common.paths import load_host_config
    from scmd.model import negate as N
    from scmd.model.scmd import build as build_model

    cfg = load_host_config(args.host or None)
    _banner(cfg, args.device)

    ema = None
    if args.run:
        from scmd.eval.smoke import load_eval_model
        from scmd.train.run import RunSpec

        spec = RunSpec.load(Path(args.config))
        model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                           device=args.device,
                                           step=args.step if args.step >= 0 else None)
        weights = {"kind": "checkpoint", "run": args.run, "step": int(meta.step),
                   "tier": spec.model_tier, "ema": True,
                   "note": "scored under the EMA weights, which is what §8.1 evaluates and what "
                           "any downstream eval of this checkpoint would use"}
    else:
        model = build_model(args.tier).to(args.device)
        weights = {"kind": "random-init", "tier": args.tier,
                   "note": "RANDOM INIT. Use this pass to detect exact identities, NOT to rank "
                           "arms: attention logits are near-uniform here, so a q-flip understates "
                           "its effect on a trained model by orders of magnitude."}
    model.eval()

    catalogue = N.catalogue_for(model)
    dropped = sorted(set(N.CATALOGUE) - set(catalogue))
    if dropped:
        print(f"arms this model cannot run: {dropped}", file=sys.stderr)

    batch = N.probe_batch(model.cfg, n=args.probe_rows, seed=args.seed, device=args.device)
    rows: list[dict[str, Any]] = []
    ctx = ema.average_parameters(model) if ema is not None else contextlib.nullcontext()
    with ctx:
        for name in sorted(catalogue):
            spec = catalogue[name]
            verdict = N.algebra(spec)
            delta = N.output_delta(model, spec, batch=batch)
            rep = N.apply_(model, spec)                 # for the parameter accounting only …
            N.apply_(model, spec)                       # … and straight back: an involution
            measured_identity = delta["rel_l2_all"] <= N.IDENTITY_TOL
            rows.append({
                "arm": name,
                "expect": spec.expect,
                "rationale": spec.rationale,
                "sites": [str(s) for s in spec.sites],
                "algebra": verdict.as_dict(),
                "delta": delta,
                "measured_identity": measured_identity,
                "algebra_agrees": measured_identity == verdict.exact_identity,
                "expect_honoured": (measured_identity if spec.expect == "identity"
                                    else not measured_identity),
                **{k: v for k, v in rep.as_dict().items() if k != "spec"},
            })

    hdr = (f"{'arm':<16} {'expect':<10} {'exactid':<8} {'thm3':<6} {'params%':>8} "
           f"{'rel_l2':>10} {'vocab':>10} {'pointer':>10}")
    print(hdr, file=sys.stderr)
    print("-" * len(hdr), file=sys.stderr)
    for r in rows:
        print(f"{r['arm']:<16} {r['expect']:<10} "
              f"{str(r['algebra']['exact_identity']):<8} "
              f"{str(r['algebra']['thm3_applicable']):<6} "
              f"{100 * r['fraction_of_parameters']:>7.3f}% "
              f"{r['delta']['rel_l2_all']:>10.3e} {r['delta']['rel_l2_vocab']:>10.3e} "
              f"{r['delta']['rel_l2_pointer']:>10.3e}", file=sys.stderr)

    classes = {str(sig): arms for sig, arms in N.equivalence_classes(catalogue).items()
               if len(arms) > 1}
    if classes:
        print("\nARMS THAT ARE ONE EXPERIMENT UNDER TWO NAMES (equal `negate.signature`):",
              file=sys.stderr)
        for sig, arms in sorted(classes.items()):
            print(f"  {', '.join(arms)}  ->  {sig}", file=sys.stderr)

    disagreed = [r["arm"] for r in rows if not r["algebra_agrees"]]
    doc = {"stage": "screen", "weights": weights, "dropped_arms": dropped, "arms": rows,
           "equivalence_classes": classes,
           "probe_rows": args.probe_rows, "seed": args.seed,
           "identity_tol": N.IDENTITY_TOL,
           "algebra_disagreements": disagreed,
           "provenance": _provenance(cfg, args.device)}
    _write(args.out or (Path(cfg.data_root) / "data" / "negation" /
                        f"screen-{weights['kind']}-{weights.get('run', weights['tier'])}.json"),
           doc)

    if disagreed:
        print("\nALGEBRA DISAGREES WITH THE FORWARD PASS on: " + ", ".join(disagreed) +
              "\nThat is a finding, not a nuisance: `scmd.model.negate.algebra` claims an exact "
              "arithmetic property and one of the two is wrong. Do not adjust either to match the "
              "other without recording which was corrected.", file=sys.stderr)
        return 1
    return 0


# ══ stage 1 ══════════════════════════════════════════════════════════════════════════════════════
def cmd_c1(args: argparse.Namespace) -> int:                # noqa: PLR0915 — one driver
    import torch

    from scmd.common.paths import load_host_config
    from scmd.data.shard import ShardReader
    from scmd.data.splits import load_assignment
    from scmd.eval.heldout import UNION, Scored, aggregate, heldout_design, paired
    from scmd.eval.smoke import load_eval_model
    from scmd.model import negate as N
    from scmd.model.objective import ArObjective, MdlmObjective
    from scmd.train.run import RunSpec, ShardSource, shard_identity

    cfg = load_host_config(args.host or None)
    _banner(cfg, args.device)
    spec = RunSpec.load(Path(args.config))
    shard_dir = cfg.shard_root / spec.shard
    reader = ShardReader(shard_dir)
    ident = shard_identity(cfg, spec)

    model, ema, meta = load_eval_model(cfg, args.run, model_tier=spec.model_tier,
                                       device=args.device,
                                       step=args.step if args.step >= 0 else None)
    arm = str(meta.config_resolved.get("arm", "scmd"))
    ckpt_corpus = str(meta.config_resolved.get("corpus_id", ""))
    if ckpt_corpus and ckpt_corpus != ident["corpus_id"]:
        raise SystemExit(
            f"the shard on this host is {ident['corpus_id']} and the checkpoint was trained on "
            f"{ckpt_corpus}. A loss across that boundary is measured on a corpus the model never "
            "saw, and nothing downstream would say so.")
    model.eval()

    catalogue = N.catalogue_for(model)
    wanted = [a.strip() for a in args.arms.split(",") if a.strip()] if args.arms else None
    if wanted:
        missing = [a for a in wanted if a not in catalogue]
        if missing:
            raise SystemExit(f"unknown arm(s) {missing}; known: {sorted(catalogue)}")
        catalogue = {a: catalogue[a] for a in wanted}
    # DEDUPLICATE BY SIGNATURE FIRST. `enc0-att-qv` and `enc0-att-kv` are the same perturbation —
    # only `(q XOR k)` and `(v XOR o)` reach the arithmetic — so scoring both costs a GPU pass to
    # produce a number that is equal by construction. The dropped names are recorded, not hidden.
    seen: dict[Any, str] = {}
    aliases: dict[str, list[str]] = {}
    deduped: dict[str, Any] = {}
    for name in sorted(catalogue):
        sig = N.signature(catalogue[name])
        if sig in seen:
            aliases.setdefault(seen[sig], []).append(name)
            continue
        seen[sig] = name
        deduped[name] = catalogue[name]
    if aliases:
        print("arms equal by signature to one already scored (not re-run): "
              + "; ".join(f"{k} == {', '.join(v)}" for k, v in sorted(aliases.items())),
              file=sys.stderr)
    catalogue = deduped

    if not args.include_identities:
        # An exact no-op measures a delta of exactly zero by arithmetic. Scoring it costs a full
        # pass to confirm something `screen` already proved and the unit suite pins; `--include-
        # identities` buys the confirmation anyway for whoever wants the row in the artifact.
        skipped = sorted(a for a, s in catalogue.items() if N.algebra(s).exact_identity)
        catalogue = {a: s for a, s in catalogue.items() if not N.algebra(s).exact_identity}
        if skipped:
            print(f"skipping exact-identity arms (they are 0 by arithmetic): {skipped}",
                  file=sys.stderr)

    last = int(meta.config_resolved.get("epochs", spec.epochs)) - 1
    epoch = last if args.epoch < 0 else args.epoch
    design = heldout_design(reader.decls, load_assignment(shard_dir), arm=arm, m=args.draws,
                            epoch=epoch, run_seed=spec.seed, limit=args.limit,
                            micro_batch=args.micro_batch, shard=spec.shard,
                            corpus_id=ident["corpus_id"])
    print(f"arm {arm} · design {design.design_sha[:16]} · {len(design.rows)} rows x {design.m} "
          f"draws · {len(catalogue) + 1} passes (baseline + {len(catalogue)} arms)",
          file=sys.stderr)

    ac = (args.autocast or spec.autocast).lower()
    if ac not in ("bf16", "fp32"):
        raise SystemExit(f"--autocast must be bf16 or fp32, got {ac!r}")
    ac_dtype = torch.bfloat16 if ac == "bf16" else None

    src = ShardSource.from_host(cfg, spec, device=args.device)
    src.set_epoch(design.epoch)
    obj = MdlmObjective(p_tac=spec.p_tac, seed=spec.seed) if arm == "scmd" else ArObjective()

    # COMMON RANDOM NUMBERS, made structural: built once, reused by every arm. The paired delta
    # below is `arm - baseline` on the same chunks and the same draws, so the between-example term
    # — this theorem is harder than that one — cancels exactly rather than approximately.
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
    print(f"assembled {len(built)} chunks in {time.time() - t0:.0f}s", file=sys.stderr)

    def score(label: str, idx: int) -> Scored:
        sc = Scored(step=idx)
        sc.ensure(len(design.chunks), design.m)
        ctx = (torch.autocast(device_type=args.device.split(":")[0], dtype=ac_dtype)
               if ac_dtype is not None else contextlib.nullcontext())
        tc = time.time()
        with torch.no_grad(), ctx:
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
        print(f"  {label:<18} {aggregate(sc, design, UNION)['loss']:.6f}  "
              f"({time.time() - tc:.0f}s)", file=sys.stderr)
        return sc

    rows: list[dict[str, Any]] = []
    # EVERYTHING HAPPENS INSIDE ONE `average_parameters` CONTEXT. `negate.apply_` is an involution,
    # so an arm is applied, scored and undone bitwise; re-entering the EMA context per arm would
    # restore and re-average 11 times for no change in any number.
    with ema.average_parameters(model):
        base = score("baseline", 0)
        base_loss = float(aggregate(base, design, UNION)["loss"])
        for i, name in enumerate(sorted(catalogue), start=1):
            nspec = catalogue[name]
            N.apply_(model, nspec)
            try:
                sc = score(name, i)
            finally:
                N.apply_(model, nspec)
            delta = paired(base, sc, design, UNION)
            loss = float(aggregate(sc, design, UNION)["loss"])
            rows.append({
                "arm": name,
                "expect": nspec.expect,
                "sites": [str(s) for s in nspec.sites],
                "algebra": N.algebra(nspec).as_dict(),
                "equal_by_signature_to": aliases.get(name, []),
                "loss": loss,
                "loss_baseline": base_loss,
                "delta_vs_baseline": delta,
                "rel_rise": (loss - base_loss) / base_loss if base_loss else float("nan"),
                "populations": {p or "union": aggregate(sc, design, p)
                                for p in (UNION, *_splits())},
            })

    rows.sort(key=lambda r: -r["delta_vs_baseline"]["delta"])
    print(f"\n{'arm':<16} {'loss':>10} {'delta':>10} {'z':>9} {'rel':>9}", file=sys.stderr)
    print(f"{'baseline':<16} {base_loss:>10.6f}", file=sys.stderr)
    for r in rows:
        print(f"{r['arm']:<16} {r['loss']:>10.6f} {r['delta_vs_baseline']['delta']:>+10.6f} "
              f"{r['delta_vs_baseline']['z']:>+9.1f} {r['rel_rise']:>+8.1%}", file=sys.stderr)

    doc = {
        "stage": "c1",
        "run_id": args.run, "step": int(meta.step), "arm": arm,
        "estimator": design.estimator,
        "estimator_note":
            "MDLM: loss_sum/denom over MASKED positions with 1/t weights, which cancel between "
            "numerator and denominator — so this is ~E_t[mean per-position CE], NOT a NELBO. Every "
            "number here is a WITHIN-checkpoint comparison of perturbed against unperturbed on "
            "identical tensors; nothing is compared across arms of §9.",
        "design": design.as_dict(), "micro_batch": args.micro_batch,
        "baseline_loss": base_loss,
        "signature_aliases": aliases,
        "reference_points": {
            "heldout_epoch_1": 0.500067, "heldout_best_epoch_88": 0.223555,
            "heldout_epoch_100": 0.225133,
            "note": "doc/heldout-curves.md, the SCMD arm, same estimator. An arm whose perturbed "
                    "loss exceeds the epoch-1 value has discarded more than the run's first epoch "
                    "bought, and its 'recovery' is a retrain under another name.",
        },
        "arms": rows,
        "provenance": {**_provenance(cfg, args.device), "autocast": ac,
                       "corpus_id": ident["corpus_id"]},
    }
    _write(args.out or (Path(cfg.data_root) / "data" / "negation" / f"c1-{args.run}.json"), doc)
    return 0


def _splits() -> tuple[str, ...]:
    from scmd.common.schemas import SPLITS

    return tuple(SPLITS)


def _write(dest: str | Path, doc: dict[str, Any]) -> None:
    p = Path(dest)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"wrote {p}", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="negation_probe", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)

    s = sub.add_parser("screen", help="stage 0: identities and logit movement. Free.")
    s.add_argument("--tier", default="pilot", help="model tier when no --run is given")
    s.add_argument("--run", default="", help="score the TRAINED weights of this run instead")
    s.add_argument("--config", default="configs/pilot40m.toml", help="the run's config")
    s.add_argument("--step", type=int, default=-1, help="checkpoint step; -1 = newest valid")
    s.add_argument("--device", default="cpu")
    s.add_argument("--host", default="")
    s.add_argument("--probe-rows", type=int, default=2)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--out", default="")
    s.set_defaults(func=cmd_screen)

    c = sub.add_parser("c1", help="stage 1: the held-out loss jump each arm causes.")
    c.add_argument("--run", required=True)
    c.add_argument("--config", default="configs/pilot40m.toml")
    c.add_argument("--step", type=int, default=-1)
    c.add_argument("--arms", default="", help="comma list; default = every runnable arm")
    c.add_argument("--include-identities", action="store_true",
                   help="score the exact no-ops too, to have the zero in the artifact")
    c.add_argument("--draws", type=int, default=4)
    c.add_argument("--limit", type=int, default=2000, help="held-out rows; 0 = all")
    c.add_argument("--micro-batch", type=int, default=32)
    c.add_argument("--epoch", type=int, default=-1)
    c.add_argument("--autocast", default="")
    c.add_argument("--device", default="cuda")
    c.add_argument("--host", default="")
    c.add_argument("--out", default="")
    c.set_defaults(func=cmd_c1)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
