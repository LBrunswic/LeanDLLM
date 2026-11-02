"""D1/D2/D3 — class-decomposed loss, teacher-forced pointer accuracy and context ablations over a v5e run's
checkpoints. Review `doc/v5e-training-review-2026-10-18.md`; report-only, not an [m] figure.

Built from the same pieces as /data/scmd/pm/v5e_heldout_loss.py (same rows via `rows_for` or the train-row
selector, same `_checkpoint` loader, same `_objective_for(spec)`, same fixed assembly at LOAD_SEED/LOAD_EPOCH,
same corruption seed and generator walk). The one addition is that each micro-batch's corruption is drawn ONCE
(`obj.draw`) and re-used for every ablation, so the four conditions score identical masked positions.

Per checkpoint it records
  total       Σ loss_w·CE / Σ denom_w  — reproduces the held-out script's number when --micro 16 --draws N match;
  classes     per class (content / pointer / eos / tail): n, Σ base_w, Σ base_w·CE, Σ base_w·cw·CE  → CE per class
              and each class's share of the numerator and of the denominator;
  ptr         among masked gold-pointer positions: joint-argmax == gold (top-1), argmax within the pointer block ==
              gold (slot top-1), gold rank in the pointer block @1/@3/@16, mean 1/K chance;
  content     among masked content positions: joint-argmax == gold;
  ablate      the same class sums under (base) slots rolled by one row within the micro-batch, (target) target
              rolled, (all) both rolled — plus per-row content Σw·CE / Σw for a paired bootstrap of the ratio.

    python v5e_loss_probe.py --config configs/pilot40m-v5e-none.toml --set seed=1 --run s43f-none-s1 \
        --population tests/fixtures/eval_populations_v5e.json --epochs 10,50,100 --out d1/none.s1.test1000.json
Run from ~/LeanDLLM-s43h-draw (imports scmd from the cwd).
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

CLASSES = {0: "content", 1: "pointer", 2: "eos", 3: "tail"}


def train_rows(shard, splits_doc, keys):
    """The train-row selector of the orchestrator's trainrows variant, verbatim in behaviour."""
    from collections import Counter
    consts = shard.consts
    names = [str(consts[int(c)]["name"]) for c in shard.const.tolist()]
    dup = Counter(names)
    index = {}
    for i, (c, nm) in enumerate(zip(shard.const.tolist(), names)):
        index[nm if dup[nm] == 1 else f"{nm}@{consts[int(c)]['module']}"] = i
    side = splits_doc["assignment_by_id"]
    out = []
    for k in keys:
        i = index[k]
        if not all(v == "train" for v in side[str(int(shard.const[i]))].values()):
            raise SystemExit(f"{k} is not train-side in every split")
        out.append((k, i))
    return out


def roll_keys(b, keys, shift=1):
    import torch
    out = dict(b)
    for k in keys:
        if k in out and isinstance(out[k], torch.Tensor) and out[k].shape[0] > 1:
            out[k] = torch.roll(out[k], shifts=shift, dims=0)
    return out


BASE_KEYS = ("premise", "premise_len", "premise_mask", "slot_handle", "premise_role", "premise_own_len",
             "slot_adj", "slot_sig")
TARGET_KEYS = ("target", "target_mask")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="")
    ap.add_argument("--config", required=True)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--population", default="tests/fixtures/eval_populations_v5e.json")
    ap.add_argument("--rows", choices=["heldout", "train"], default="heldout",
                    help="heldout: rows_for (refuses train rows); train: every key must be train-side")
    ap.add_argument("--dev-n", type=int, default=0)
    ap.add_argument("--dev-seed", type=int, default=0)
    ap.add_argument("--run", required=True)
    ap.add_argument("--epochs", required=True)
    ap.add_argument("--draws", type=int, default=1)
    ap.add_argument("--micro", type=int, default=16)
    ap.add_argument("--corruption-seed", type=int, default=20261004)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--weights", choices=["ema", "raw"], default="ema")
    ap.add_argument("--ablate", action="store_true")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--release", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    import torch
    from scmd.eval import v5e_cli as C
    from scmd.eval import v5e_draw as D
    from scmd.model.objective import output_vocab
    from scmd.train.run import _objective_for

    cfg, spec, src = C._source(args)
    keys, pinfo = C._keys(args, src)
    sdoc = src.splits_doc or json.loads((src.shard.dir / "splits.json").read_text("utf-8"))
    pairs = train_rows(src.shard, sdoc, keys) if args.rows == "train" else list(D.rows_for(src.shard, sdoc, keys))
    rows = [r for _k, r in pairs]
    rkeys = [k for k, _r in pairs]
    if args.limit:
        rows, rkeys = rows[: args.limit], rkeys[: args.limit]
    spe = 2523
    epochs = [int(e) for e in args.epochs.split(",") if e.strip()]
    design = {"rows": len(rows), "row_set": args.rows, "population_sha": pinfo.get("population_sha"),
              "draws": int(args.draws), "micro": int(args.micro), "corruption_seed": int(args.corruption_seed),
              "load_seed": D.LOAD_SEED, "load_epoch": D.LOAD_EPOCH, "weights": args.weights,
              "objective": repr(_objective_for(spec).__dict__.get("t_weight")) + "|"
                           + f"eos={spec.eos_terminator}|pad={spec.pad_weight}|p_tac={spec.p_tac}|pad_norm={spec.pad_norm}",
              "ablate": bool(args.ablate)}
    dsha = hashlib.sha256(json.dumps(design, sort_keys=True).encode()).hexdigest()[:16]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = json.loads(out.read_text("utf-8")) if out.exists() else {}
    if doc and doc.get("design_sha") != dsha:
        raise SystemExit(f"{out} has design {doc.get('design_sha')}, this pass is {dsha}; refusing to mix")
    doc.update({"format": "scmd-v5e-loss-probe/1", "run": args.run, "arm": src.info.get("arm"),
                "seed": int(spec.seed), "design": design, "design_sha": dsha, "host": socket.gethostname(),
                "not_an_m_figure": "report-only review measurement; nothing gated reads it",
                "row_keys_sha": hashlib.sha256("\n".join(rkeys).encode()).hexdigest()[:16]})
    doc.setdefault("points", {})
    device = args.device
    conds = ["right"] + (["base", "target", "all"] if args.ablate else [])

    def fresh():
        return {"n": 0, "w": 0.0, "wce": 0.0, "wcwce": 0.0}

    for e in epochs:
        if str(e) in doc["points"]:
            continue
        args.step = e * spe
        t0 = time.time()
        model, ema, meta, ck = C._checkpoint(cfg, args, spec, device)
        obj = _objective_for(spec)
        if hasattr(obj, "generator"):
            obj.generator.manual_seed(int(args.corruption_seed))
        v_out = output_vocab(model.cfg)
        acc = {c: {"classes": {k: fresh() for k in CLASSES.values()}, "denom": 0.0, "loss_sum": 0.0, "n_masked": 0}
               for c in conds}
        per_row = {c: {} for c in conds}  # row -> [Σ w·CE content, Σ w content]
        ptr = {"n": 0, "top1_joint": 0, "top1_slot": 0, "rank_le3": 0, "rank_le16": 0, "chance_sum": 0.0,
               "pred_is_pointer": 0}
        cont = {"n": 0, "top1": 0, "pred_is_pointer": 0}
        ctx = ema.average_parameters(model) if args.weights == "ema" else contextlib.nullcontext()
        with ctx, torch.no_grad():
            for _d in range(int(args.draws)):
                for lo in range(0, len(rows), int(args.micro)):
                    batch_rows = rows[lo:lo + int(args.micro)]
                    assembled = [src.asm.assemble(int(r), seed=D.LOAD_SEED, epoch=D.LOAD_EPOCH) for r in batch_rows]
                    b = src.device_batch(src.collate(assembled), device)
                    c = obj.draw(b)
                    k_slots = int(b["premise"].shape[1])
                    for cond in conds:
                        bb = b
                        if cond in ("base", "all"):
                            bb = roll_keys(bb, BASE_KEYS)
                        if cond in ("target", "all"):
                            bb = roll_keys(bb, TARGET_KEYS)
                        s = obj.score_positions(model, bb, corruption=c)
                        cw = obj.class_weights(s.classes, s.losses.dtype)
                        loss_w = s.base_weights * cw
                        denom_w = s.base_weights if obj.pad_norm == "base" else loss_w
                        a = acc[cond]
                        a["denom"] += float(denom_w.double().sum()); a["loss_sum"] += float((s.losses * loss_w).double().sum())
                        a["n_masked"] += int(s.losses.numel())
                        ex = torch.arange(c.masked.shape[0], device=c.masked.device).unsqueeze(1).expand_as(c.masked).reshape(-1)[c.masked.reshape(-1)]
                        for ci, cname in CLASSES.items():
                            m = s.classes == ci
                            if not bool(m.any()):
                                continue
                            r = a["classes"][cname]
                            r["n"] += int(m.sum()); r["w"] += float(s.base_weights[m].double().sum())
                            r["wce"] += float((s.base_weights[m] * s.losses[m]).double().sum())
                            r["wcwce"] += float((loss_w[m] * s.losses[m]).double().sum())
                        mc = s.classes == 0
                        if bool(mc.any()):
                            ex_c = ex[mc].cpu().tolist(); wce_c = (s.base_weights[mc] * s.losses[mc]).double().cpu().tolist()
                            w_c = s.base_weights[mc].double().cpu().tolist()
                            for i, x, w in zip(ex_c, wce_c, w_c):
                                row = int(batch_rows[i]); pr = per_row[cond].setdefault(str(row), [0.0, 0.0])
                                pr[0] += x; pr[1] += w
                        if cond == "right":
                            flat, gold = s.flat.float(), s.gold
                            am = flat.argmax(dim=1)
                            mp = s.classes == 1
                            if bool(mp.any()):
                                fp, gp = flat[mp], gold[mp]
                                ptr["n"] += int(mp.sum()); ptr["top1_joint"] += int((am[mp] == gp).sum())
                                blk = fp[:, v_out:]
                                slot_am = blk.argmax(dim=1) + v_out
                                ptr["top1_slot"] += int((slot_am == gp).sum())
                                gl = fp.gather(1, gp.unsqueeze(1))
                                rank = (blk > gl).sum(dim=1) + 1  # 1 = best
                                ptr["rank_le3"] += int((rank <= 3).sum()); ptr["rank_le16"] += int((rank <= 16).sum())
                                ptr["chance_sum"] += float(mp.sum()) / max(1, k_slots)
                                ptr["pred_is_pointer"] += int((am[mp] >= v_out).sum())
                            if bool(mc.any()):
                                cont["n"] += int(mc.sum()); cont["top1"] += int((am[mc] == gold[mc]).sum())
                                cont["pred_is_pointer"] += int((am[mc] >= v_out).sum())
        rec = {"epoch": e, "step": int(meta.step), "wall_s": round(time.time() - t0, 1), "checkpoint": ck, "v_out": v_out}
        for cond in conds:
            a = acc[cond]
            tot = a["loss_sum"] / a["denom"] if a["denom"] else None
            cls = {}
            for cname, r in a["classes"].items():
                cls[cname] = {**r, "ce_mean_w": (r["wce"] / r["w"]) if r["w"] else None,
                              "denom_share": (r["w"] / a["denom"]) if a["denom"] else None,
                              "numerator_share": (r["wcwce"] / a["loss_sum"]) if a["loss_sum"] else None}
            rec[cond] = {"loss": tot, "denom": a["denom"], "n_masked": a["n_masked"], "classes": cls,
                         "content_loss_per_content_weight": cls["content"]["ce_mean_w"]}
            rec[cond]["per_row_content"] = per_row[cond]
        if ptr["n"]:
            rec["ptr"] = {**ptr, "top1_joint_frac": ptr["top1_joint"] / ptr["n"], "top1_slot_frac": ptr["top1_slot"] / ptr["n"],
                          "rank_le3_frac": ptr["rank_le3"] / ptr["n"], "rank_le16_frac": ptr["rank_le16"] / ptr["n"],
                          "chance_top1": ptr["chance_sum"] / ptr["n"], "pred_is_pointer_frac": ptr["pred_is_pointer"] / ptr["n"]}
        if cont["n"]:
            rec["content_top1"] = {**cont, "top1_frac": cont["top1"] / cont["n"], "pred_is_pointer_frac": cont["pred_is_pointer"] / cont["n"]}
        if args.ablate:
            import random
            rng = random.Random(0)
            rows_common = sorted(set(per_row["right"]))
            rec["ablation_ratios"] = {}
            for cond in ("base", "target", "all"):
                def ratio(sample):
                    num = sum(per_row[cond][r][0] for r in sample); den = sum(per_row["right"][r][0] for r in sample)
                    return num / den if den else None
                point = ratio(rows_common)
                boots = sorted(ratio([rng.choice(rows_common) for _ in rows_common]) for _ in range(1000))
                rec["ablation_ratios"][cond] = {"content_wce_ratio": point, "ci95": [boots[25], boots[974]],
                                                "rows": len(rows_common)}
        doc["points"][str(e)] = rec
        out.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", "utf-8")
        msg = f"{args.run} ep{e} [{args.rows}/{args.weights}] loss {rec['right']['loss']:.6f} content-CE/w {rec['right']['content_loss_per_content_weight']:.4f}"
        if "ptr" in rec:
            msg += f" ptr top1 {rec['ptr']['top1_joint_frac']:.3f} slot {rec['ptr']['top1_slot_frac']:.3f} chance {rec['ptr']['chance_top1']:.3f}"
        if args.ablate:
            msg += " ablate " + " ".join(f"{k}={v['content_wce_ratio']:.4f}" for k, v in rec["ablation_ratios"].items())
        print(msg + f" ({rec['wall_s']} s)", file=sys.stderr, flush=True)
        del model, ema
        if device.startswith("cuda"):
            torch.cuda.empty_cache()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
