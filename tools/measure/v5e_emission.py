"""Pointer emission on a v5e view, step by step: a training run through the real entrypoint, logged.

WHY THIS EXISTS. The v5e CPU smoke (`doc/v5e-pipeline-2026-10-04.md` §6) trained the tiny and micro
tiers on a build-5 view and both showed the share of scored positions where the model's argmax is a
pointer (`ptr_frac_pred`) falling to ~0 against a gold share of ~0.007: R9's low-end failure. The
step rows carry those two shares and nothing else, so they cannot say WHERE the pointers went.

WHAT IT DOES. `scmd.train.run.build_runner` builds the run exactly as `python -m scmd.train.run`
would; the run is stepped by `Trainer.run_step` and logged by `Runner.step_row`, as `Runner.fit`
does. The one addition is a READ-ONLY wrapper around the run's objective: it calls
`MdlmObjective.score_positions` then `MdlmObjective.fold` — which IS `MdlmObjective.terms` when
`ptr_aux_weight == 0`, refused otherwise — and, under `no_grad`, counts what the scored positions
were and what the model put first at each, by position class (`objective.position_classes`):
content, pointer, eos, and the `<pad>` TAIL past the proof's end. Nothing it computes reaches the
loss, the gradient or any RNG, so the run is the run the config describes.

Per step, one JSON line: the loss, `ptr_frac_pred` / `ptr_frac_gold` and R9's monitor reading
(`scmd.report.queries`: fires outside a factor of five either side of the gold rate), and per class
the count, the mean cross-entropy, the objective's weighted loss, the argmax-is-a-pointer and
argmax-is-`<pad>` counts, the argmax accuracy, the softmax mass on the pointer block, and how often
that block's summed mass beats the best single written id (`cat_ptr`: the first choice of KIND is a
pointer, whichever slot). From those: the shares over ALL scored positions and over the REAL
(non-tail) ones.

`--ly-bucket` IS AN EXPERIMENT, NOT THE CONFIG. It cuts each training batch's proof canvas to the
batch's longest real proof rounded up to a power of two (at least 16), so the `<pad>` tail the model
is trained to fill shrinks from `Ly - len` to `Lb - len`. That changes what is trained; every line
of such a run says so (`ly_bucket: true`) and the run id carries the tag.

    python tools/measure/v5e_emission.py --config configs/tiny-v5e.toml --host <host> \\
        --set data.shard=... --set data.view_id=... --set data.n_examples=... \\
        --set run.epochs=60 --out emission.jsonl [--ly-bucket] [--eval-every N]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

#: R9's band, a factor of five either side of the gold rate (`scmd.report.queries.R9_REL_LO/HI`).
R9_LO, R9_HI = 0.2, 5.0


class EmissionTap:
    """`MdlmObjective.terms`, unchanged, with a read-only per-class tally of the scored positions."""

    def __init__(self, objective: Any) -> None:
        if float(getattr(objective, "ptr_aux_weight", 0.0)) != 0.0:
            raise ValueError("the tap reproduces `terms` only at ptr_aux_weight == 0")
        self.obj = objective
        self.rows: list[Counter] = []

    @property
    def generator(self) -> Any:
        return self.obj.generator

    def __call__(self, model: Any, batch: Mapping[str, Any]) -> Any:
        s = self.obj.score_positions(model, batch)
        out = self.obj.fold(s)
        self.rows.append(tally(s, model))
        return out

    def drain(self) -> Counter:
        tot: Counter = Counter()
        for r in self.rows:
            tot.update(r)
        self.rows = []
        return tot


def tally(s: Any, model: Any) -> Counter:
    """Counts and sums over one micro-batch's scored positions, per position class."""
    import torch

    from scmd.common.schemas import PAD_ID
    from scmd.model.heads import output_vocab
    from scmd.model.objective import CLASS_NAMES

    v_out = output_vocab(model.cfg)
    c: Counter = Counter()
    with torch.no_grad():
        flat = s.flat.detach()
        if flat.numel() == 0:
            return c
        pred = flat.argmax(-1)
        gold = s.gold
        probs = torch.softmax(flat.float(), dim=-1)
        ptr_mass = probs[:, v_out:].sum(-1)
        # The pointer BLOCK against the best single written id: where the summed slot mass beats it,
        # the model's first choice of KIND is "a pointer", whichever slot its argmax then lands on.
        cat_ptr = ptr_mass > probs[:, :v_out].max(-1).values
        loss = s.losses.detach().float()
        w = s.base_weights.detach().float()
        for k, name in enumerate(CLASS_NAMES):
            m = s.classes == k
            n = int(m.sum())
            if not n:
                continue
            c[f"{name}_n"] += n
            c[f"{name}_ce"] += float(loss[m].sum())
            c[f"{name}_wl"] += float((loss[m] * w[m]).sum())
            c[f"{name}_w"] += float(w[m].sum())
            c[f"{name}_pred_ptr"] += int((pred[m] >= v_out).sum())
            c[f"{name}_pred_pad"] += int((pred[m] == PAD_ID).sum())
            c[f"{name}_correct"] += int((pred[m] == gold[m]).sum())
            c[f"{name}_ptr_mass"] += float(ptr_mass[m].sum())
            c[f"{name}_cat_ptr"] += int(cat_ptr[m].sum())
        mp = s.classes == CLASS_NAMES.index("pointer")
        if int(mp.sum()):
            slot = flat[mp][:, v_out:].argmax(-1)
            c["pointer_slot_top1"] += int((slot == (gold[mp] - v_out)).sum())
    return c


def summarise(c: Counter) -> dict[str, Any]:
    """The step's per-class figures and the shares over all and over real (non-tail) positions."""
    from scmd.model.objective import CLASS_NAMES

    out: dict[str, Any] = {}
    n_all = sum(c[f"{k}_n"] for k in CLASS_NAMES)
    real = [k for k in CLASS_NAMES if k != "tail"]
    n_real = sum(c[f"{k}_n"] for k in real)
    for k in CLASS_NAMES:
        n = c[f"{k}_n"]
        if not n:
            continue
        out[k] = {"n": n, "ce": c[f"{k}_ce"] / n,
                  "loss_w": (c[f"{k}_wl"] / c[f"{k}_w"]) if c[f"{k}_w"] else None,
                  "pred_ptr": c[f"{k}_pred_ptr"], "pred_pad": c[f"{k}_pred_pad"],
                  "acc": c[f"{k}_correct"] / n, "ptr_mass": c[f"{k}_ptr_mass"] / n,
                  "cat_ptr": c[f"{k}_cat_ptr"]}
    if c["pointer_n"]:
        out["pointer"]["slot_top1"] = c["pointer_slot_top1"] / c["pointer_n"]
    pred_all = sum(c[f"{k}_pred_ptr"] for k in CLASS_NAMES)
    pred_real = sum(c[f"{k}_pred_ptr"] for k in real)
    out["n_all"], out["n_real"] = n_all, n_real
    out["real_frac"] = n_real / n_all if n_all else None
    out["pred_ptr_share_all"] = pred_all / n_all if n_all else None
    out["gold_ptr_share_all"] = c["pointer_n"] / n_all if n_all else None
    out["pred_ptr_share_real"] = pred_real / n_real if n_real else None
    out["gold_ptr_share_real"] = c["pointer_n"] / n_real if n_real else None
    out["pred_pad_share_real"] = (sum(c[f"{k}_pred_pad"] for k in real) / n_real) if n_real else None
    for scope in ("all", "real"):
        p, g = out[f"pred_ptr_share_{scope}"], out[f"gold_ptr_share_{scope}"]
        rel = (p / g) if (p is not None and g) else None
        out[f"r9_rel_{scope}"] = rel
        out[f"r9_{scope}"] = None if rel is None else ("fires" if not R9_LO <= rel <= R9_HI else "clear")
    return out


def ly_bucket(batch: dict[str, Any], ly: int) -> dict[str, Any]:
    """The experiment's cut: the proof canvas to the batch's longest real proof, rounded up to a
    power of two of at least 16 (never past the model's `Ly`)."""
    longest = int(batch["proof_mask"].sum(1).max())
    lb = min(int(ly), max(16, 1 << max(0, longest - 1).bit_length()))
    out = dict(batch)
    out["proof"] = batch["proof"][:, :lb].contiguous()
    out["proof_mask"] = batch["proof_mask"][:, :lb].contiguous()
    if "spans" in batch:
        out["spans"] = [[(a, e) for a, e in row if e <= lb] for row in batch["spans"]]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--host", required=True)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--out", required=True, help="JSON lines, one per optimizer step")
    ap.add_argument("--ly-bucket", action="store_true", help="the labelled experiment (see above)")
    ap.add_argument("--eval-every", type=int, default=0,
                    help="score the held-out rows (raw and EMA weights) every N steps; 0 = off")
    ap.add_argument("--eval-limit", type=int, default=0)
    ap.add_argument("--steps", type=int, default=0, help="cap; 0 = the config's whole schedule")
    ap.add_argument("--no-lease", action="store_true")
    ap.add_argument("--tag", default="")
    args = ap.parse_args(argv)

    import torch

    from scmd.common import config as config_mod
    from scmd.common.paths import load_host_config
    from scmd.train import metrics as M
    from scmd.train import run as R

    res = config_mod.resolve(args.config, args.set)
    if args.eval_every:
        res["eval"] = {"enabled": True, "every_steps": int(args.eval_every),
                       "limit": int(args.eval_limit), "draws": 2, "micro_batch": 16}
    spec = R.RunSpec.from_resolved(res)
    cfg = load_host_config(args.host)
    store = M.MetricStore.for_host(cfg)
    runner = R.build_runner(spec, cfg, store=store, take_lease=not args.no_lease, supervise=False)
    tap = EmissionTap(runner.trainer.loss_fn)
    runner.trainer.loss_fn = tap
    if args.ly_bucket:
        src = runner.trainer.make_batch
        ly = int(runner.trainer.model.cfg.ly)
        runner.trainer.make_batch = lambda idx: ly_bucket(src(idx), ly)
    evaluator, runner.evaluator = runner.evaluator, None
    total = int(args.steps) or spec.total_steps
    meta = {"run_id": runner.run_id, "config": args.config, "sets": args.set, "tag": args.tag,
            "ly_bucket": bool(args.ly_bucket), "total_steps": total,
            "steps_per_epoch": spec.steps_per_epoch, "model_tier": spec.model_tier,
            "device": runner.device, "torch": torch.__version__,
            "gpu": torch.cuda.get_device_name(0) if runner.device == "cuda" else None,
            "data": runner.source.describe() if hasattr(runner.source, "describe") else {}}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    try:
        with out.open("a", encoding="utf-8") as fh, runner.handle:
            fh.write(json.dumps({"meta": meta}, default=str) + "\n")
            fh.flush()
            while runner.trainer.step < total:
                st = runner.trainer.run_step()
                c = tap.drain()
                if st.skipped:
                    fh.write(json.dumps({"step": st.step, "skipped": st.reason}) + "\n")
                    continue
                if args.ly_bucket:
                    # The store's MFU prices the config's full canvas; a cut canvas would read as a
                    # higher MFU than the card ran. The JSON line is this experiment's record.
                    runner._drain_shapes()
                else:
                    runner.handle.log_step(runner.step_row(st))
                rec = {"step": st.step, "epoch": st.epoch, "loss": st.loss, "lr": st.lr,
                       "step_ms": st.step_ms, "wall_s": round(time.time() - t0, 2),
                       "vram_peak_gb": (torch.cuda.max_memory_allocated() / 1e9
                                        if runner.device == "cuda" else None),
                       "ptr_frac_pred": st.ptr_frac_pred, "ptr_frac_gold": st.ptr_frac_gold,
                       "ly_bucket": bool(args.ly_bucket), **summarise(c)}
                if evaluator is not None and spec.eval_spec.due(runner.trainer.step):
                    raw = evaluator.score(runner.trainer.model, step=st.step)
                    ema = evaluator.score(runner.trainer.model, step=st.step,
                                          ema=runner.trainer.ema)
                    rec["heldout"] = {
                        w: {"loss": sc["populations"]["union"]["loss"], **sc["classes"]}
                        for w, sc in (("raw", raw), ("ema", ema))}
                fh.write(json.dumps(rec, default=float) + "\n")
                fh.flush()
                if runner.trainer.step % spec.ckpt_interval == 0:
                    runner.checkpoint()
            runner.checkpoint()
    finally:
        # After the handle has recorded any exception: closing the store first would turn a
        # training failure into "cannot operate on a closed database".
        runner.close()
        store.close()
    print(json.dumps({"run_id": meta["run_id"], "steps": runner.trainer.step,
                      "wall_s": round(time.time() - t0, 1)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
