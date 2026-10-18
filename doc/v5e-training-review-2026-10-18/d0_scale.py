"""D0 — the scale of the v5e loss: content share of the denominator under training's batching and under the
held-out script's batching, per run and per population; proof-length statistics per population; the
between-bucket range of the per-step content weight. Pure arithmetic over metrics.jsonl, the view's
examples/proof.off, splits.json and the population fixtures. Run from ~/LeanDLLM-s43h-draw (imports scmd).

    PYTHONNOUSERSITE=1 SCMD_HOST=node1 python d0_scale.py --out d0_scale.json
"""
from __future__ import annotations
import argparse, json, sys, statistics as st
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd()))

RUNS = {  # run -> metrics.jsonl with cumulative canvas counters in its checkpoint events
    "s43f-none-s1": "/data/scmd/runs/s43f-none-s1/metrics.jsonl",
    "s43f-none-s2": "/data/scmd/runs/s43f-none-s2/metrics.jsonl",
    "s43f-leancore-s1": "/data/scmd/runs/s43f-leancore-s1/metrics.jsonl",
    "s43f-leancore-s2": "/data/scmd/runs/s43f-leancore-s2/metrics.jsonl",
    "s43f-top100-s1": "/data/scmd/runs/s43f-top100-s1/metrics.jsonl",
    "s43f-top100-s2": "/data/scmd/runs/s43f-top100-s2/metrics.jsonl",
    "s43h-leancore-shown-s1 (partial copy, to ep98)": "/data/scmd/scratch/move/s43h-leancore-shown-s1/metrics.jsonl",
    "s43h-nonedeep-s1 (partial copy, to ep3)": "/data/scmd/scratch/move/s43h-nonedeep-s1/metrics.jsonl",
}
POPS = {
    "test1000": ("tests/fixtures/eval_populations_v5e.json", "configs/pilot40m-v5e-none.toml"),
    "val1000": ("/data/scmd/data/s43h_v1/val/val1000.base.json", "configs/pilot40m-v5e-none.toml"),
    "train1000": ("/data/scmd/pm/orch-scratch/s43h-hl/train/train1000.base.json", "configs/pilot40m-v5e-none.toml"),
}
HELD = {"test1000": "/data/scmd/data/s43f_v1/heldout/none.seed1.json",
        "val1000": "/data/scmd/data/s43h_v1/val/loss/none.seed1.json",
        "train1000": "/data/scmd/pm/orch-scratch/s43h-hl/train/out/none.seed1.json"}


def pow2(n, lo, hi):
    w = lo
    while w < n:
        w *= 2
    return min(w, hi)


def last_ckpt_counters(path):
    last = None; epoch_losses = {}
    with open(path) as fh:
        for line in fh:
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("kind") == "event" and o.get("event") == "checkpoint":
                last = o["payload"]
            elif o.get("kind") == "step":
                epoch_losses.setdefault(o["epoch"], {})[o["step"]] = o["loss"]  # last row per step wins
    return last, epoch_losses


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); args = ap.parse_args()
    out = {"_doc": __doc__.strip().splitlines()[0], "runs": {}, "populations": {}, "buckets": {}}
    # ── the view's proof lengths and split sides ──
    view = Path("/data/scmd/shards/corpus_v5e_ml_view/examples")
    off = np.fromfile(view / "proof.off", dtype=np.int64)
    plen = np.diff(off)  # tokens per proof, no eos
    const = np.fromfile(view / "const.i64", dtype=np.int64)
    splits = json.load(open("/data/scmd/shards/corpus_v5e_ml_view/splits.json"))["assignment_by_id"]
    train_side = np.array([all(v == "train" for v in splits[str(int(c))].values()) for c in const])
    tr = plen[train_side]
    out["view"] = {"rows": int(len(plen)), "train_rows": int(train_side.sum()),
                   "proof_len_mean_train": float(tr.mean()), "proof_len_median_train": float(np.median(tr)),
                   "proof_len_p90_train": float(np.percentile(tr, 90)), "proof_len_max": int(plen.max()),
                   "content_tokens_per_train_epoch_incl_eos": int((tr + 1).sum())}
    # ── training content share from each run's cumulative canvas counters ──
    for run, path in RUNS.items():
        if not Path(path).exists():
            out["runs"][run] = {"missing": path}; continue
        cnt, el = last_ckpt_counters(path)
        d = cnt["data"]; ex = d["examples"]
        canvas = {int(k[len("canvas_ly"):]): v for k, v in d.items() if k.startswith("canvas_ly")}
        micro = 8
        positions = sum(ly * n * micro for ly, n in canvas.items())  # upper bound: last micro-batch may be short
        epochs = ex / out["view"]["train_rows"]
        content = out["view"]["content_tokens_per_train_epoch_incl_eos"] * epochs
        mean_canvas = positions / ex
        share = content / positions
        # metrics.jsonl's `epoch` is 0-based; a held-out point "epoch e" is the checkpoint after e epochs, i.e. the
        # end of metrics epoch e-1. Keyed here as 1-based so the two tables line up (the curves artifact's convention).
        ep_mean = {e + 1: st.mean(v.values()) for e, v in el.items()}
        out["runs"][run] = {"examples": ex, "epochs_covered": round(epochs, 3), "canvas_ly_hist": dict(sorted(canvas.items())),
                            "canvas_ly_frac": {ly: round(n / sum(canvas.values()), 4) for ly, n in sorted(canvas.items())},
                            "mean_canvas_per_example": round(mean_canvas, 2), "content_share_train": round(share, 4),
                            "logged_train_loss_epoch_mean": {e: round(v, 5) for e, v in ep_mean.items() if e in (1, 2, 5, 10, 16, 25, 40, 50, 85, 100)},
                            "logged_train_loss_per_content_position_if_tail_ce_0": {
                                e: round(v / share, 4) for e, v in ep_mean.items() if e in (1, 10, 25, 40, 50, 100)}}
    # ── populations: proof lengths and the held-out script's batching ──
    from scmd.eval import v5e_cli as C
    from scmd.eval import v5e_draw as D
    import argparse as A
    for name, (fx, cfgp) in POPS.items():
        _c, _s, src = C._source(A.Namespace(host="", config=cfgp, set=[]))
        ns = A.Namespace(population=fx, dev_n=0, dev_seed=0, host="", config=cfgp, set=[], limit=0)
        keys, pinfo = C._keys(ns, src)
        if name == "train1000":
            sys.path.insert(0, "/data/scmd/pm/orch-scratch/s43h-hl")
            from v5e_heldout_loss_trainrows import train_rows
            rows = [r for _k, r in train_rows(src.shard, src.splits_doc or json.loads((src.shard.dir / "splits.json").read_text()), keys)]
        else:
            rows = [r for _k, r in D.rows_for(src.shard, src.splits_doc or json.loads((src.shard.dir / "splits.json").read_text()), keys)]
        L = plen[np.array(rows)]
        micro = 16
        canv = [pow2(min(int(L[i:i + micro].max()) + 1, 512), 16, 512) for i in range(0, len(rows), micro)]
        positions = sum(c * len(L[i:i + micro]) for c, i in zip(canv, range(0, len(rows), micro)))
        content = int((L + 1).sum())
        rec = {"rows": len(rows), "population_sha": pinfo.get("population_sha"), "proof_len_mean": float(L.mean()),
               "proof_len_median": float(np.median(L)), "proof_len_p90": float(np.percentile(L, 90)),
               "frac_len_gt_128": float((L > 128).mean()), "frac_len_gt_256": float((L > 256).mean()),
               "heldout_script_canvas_per_row_simulated": round(positions / len(rows), 2),
               "content_share_heldout": round(content / positions, 4),
               "per_row_canvas_if_each_row_alone": round(float(np.mean([pow2(min(int(l) + 1, 512), 16, 512) for l in L])), 2)}
        if Path(HELD[name]).exists():
            h = json.load(open(HELD[name])); p = h["points"]; any_pt = next(iter(p.values()))
            rec["heldout_denominator_per_row_draw_stored"] = round(any_pt["denom"] / (h["design"]["rows"] * h["design"]["draws"]), 2)
            rec["heldout_loss_none_s1"] = {e: round(p[e]["loss"], 5) for e in ("1", "10", "25", "40", "50", "100") if e in p}
            rec["heldout_loss_none_s1_per_content_position_if_tail_ce_0"] = {
                e: round(p[e]["loss"] / rec["content_share_heldout"], 4) for e in ("1", "10", "25", "40", "50", "100") if e in p}
        out["populations"][name] = rec
    # ── between-bucket range of the per-step content weight ──
    # Under the fold, a step's gradient weights every scored position by (1/t)/Σ(1/t); in expectation Σ(1/t) over a
    # micro-batch = micro × canvas. The content tokens of a step therefore share a total weight equal to the step's
    # content share. Per canvas bucket: the longest proof in the batch is in (ly/2 − 1, ly − 1]; an upper bound on the
    # batch's content share takes every proof at that bucket's mean length, a lower bound takes the other 7 at the
    # train mean. Both bounds are reported.
    for ly in (16, 32, 64, 128, 256, 512):
        lo, hi = (ly // 2 - 1 if ly > 16 else 0), ly - 1
        sel = tr[(tr > lo) & (tr <= hi)]
        if ly == 512:
            sel = tr[tr > 255]
        m = float((sel + 1).mean()) if len(sel) else None
        fit = tr[tr <= hi]  # the other 7 proofs of the batch must also fit the canvas
        m_fit = float((fit + 1).mean()) if len(fit) else None
        out["buckets"][ly] = {"n_train_rows_whose_proof_lands_here": int(len(sel)), "mean_len_incl_eos": m,
                              "content_share_upper": round(m / ly, 4) if m else None,
                              "content_share_lower": round(((m + 7 * m_fit) / 8) / ly, 4) if m else None}
    Path(args.out).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "runs"}, indent=1)[:4000])
    for r, v in out["runs"].items():
        print(r, {k: v.get(k) for k in ("mean_canvas_per_example", "content_share_train", "logged_train_loss_per_content_position_if_tail_ce_0")})


if __name__ == "__main__":
    main()
