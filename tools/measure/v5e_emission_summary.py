"""Summarise `v5e_emission.py`'s JSON lines by epoch: the figures the emission question needs.

Per epoch (means over its steps, each step weighted by its own scored positions where a share is
a ratio of counts): the loss; the predicted and gold pointer shares over ALL scored positions and
over REAL (non-tail) ones, and R9's reading for each; the share of real positions whose argmax is
`<pad>`; the mean cross-entropy at content, pointer and tail positions; the pointer positions'
argmax accuracy, slot top-1 and softmax mass on the pointer block; how often the argmax is a
pointer AT a gold-pointer position (`ptr_at_pointer`) and at a content position (`ptr_at_content`);
the same for the pointer block's summed mass against the best single id (`cat_at_*`, when logged);
and the held-out scores logged at that epoch, if any.

    python tools/measure/v5e_emission_summary.py run.jsonl [--every 5] [--json]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

R9_LO, R9_HI = 0.2, 5.0
CLASSES = ("content", "pointer", "eos", "tail")


def load(path: str | Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    meta: dict[str, Any] = {}
    rows: list[dict[str, Any]] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        if "meta" in d:
            meta = d["meta"]
        elif "skipped" not in d:
            rows.append(d)
    return meta, rows


def by_epoch(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        groups[int(r["epoch"])].append(r)
    out = []
    for e in sorted(groups):
        rs = groups[e]
        n = {k: sum(r.get(k, {}).get("n", 0) for r in rs) for k in CLASSES}
        n_all = sum(n.values())
        n_real = n_all - n["tail"]
        pp = {k: sum(r.get(k, {}).get("pred_ptr", 0) for r in rs) for k in CLASSES}
        pad = {k: sum(r.get(k, {}).get("pred_pad", 0) for r in rs) for k in CLASSES}

        def wmean(cls: str, key: str) -> float | None:
            tot = sum(r[cls][key] * r[cls]["n"] for r in rs if cls in r and r[cls].get(key) is not None)
            den = sum(r[cls]["n"] for r in rs if cls in r and r[cls].get(key) is not None)
            return tot / den if den else None

        pred_all = sum(pp.values()) / n_all if n_all else None
        gold_all = n["pointer"] / n_all if n_all else None
        pred_real = (sum(pp.values()) - pp["tail"]) / n_real if n_real else None
        gold_real = n["pointer"] / n_real if n_real else None
        row = {"epoch": e, "steps": len(rs), "loss": sum(r["loss"] for r in rs) / len(rs),
               "pred_ptr_all": pred_all, "gold_ptr_all": gold_all,
               "pred_ptr_real": pred_real, "gold_ptr_real": gold_real,
               "r9_rel_all": (pred_all / gold_all) if gold_all else None,
               "r9_rel_real": (pred_real / gold_real) if gold_real else None,
               "pred_pad_real": (sum(pad.values()) - pad["tail"]) / n_real if n_real else None,
               "real_frac": n_real / n_all if n_all else None,
               "ce_content": wmean("content", "ce"), "ce_pointer": wmean("pointer", "ce"),
               "ce_tail": wmean("tail", "ce"), "acc_content": wmean("content", "acc"),
               "acc_pointer": wmean("pointer", "acc"),
               "slot_top1_pointer": wmean("pointer", "slot_top1"),
               "ptr_mass_at_pointer": wmean("pointer", "ptr_mass"),
               "ptr_mass_at_content": wmean("content", "ptr_mass"),
               "ptr_at_pointer": pp["pointer"] / n["pointer"] if n["pointer"] else None,
               "ptr_at_content": pp["content"] / n["content"] if n["content"] else None,
               "cat_at_pointer": (sum(r["pointer"].get("cat_ptr", 0) for r in rs if "pointer" in r)
                                  / n["pointer"]) if n["pointer"] and any(
                                      "cat_ptr" in r.get("pointer", {}) for r in rs) else None,
               "cat_at_content": (sum(r["content"].get("cat_ptr", 0) for r in rs if "content" in r)
                                  / n["content"]) if n["content"] and any(
                                      "cat_ptr" in r.get("content", {}) for r in rs) else None,
               "step_ms_median": sorted(r["step_ms"] for r in rs)[len(rs) // 2]}
        for scope in ("all", "real"):
            rel = row[f"r9_rel_{scope}"]
            row[f"r9_{scope}"] = None if rel is None else (
                "fires" if not R9_LO <= rel <= R9_HI else "clear")
        held = [r["heldout"] for r in rs if "heldout" in r]
        if held:
            row["heldout"] = held[-1]
        out.append(row)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("path")
    ap.add_argument("--every", type=int, default=1, help="print every n-th epoch (and the last)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    meta, rows = load(args.path)
    eps = by_epoch(rows)
    if args.json:
        print(json.dumps({"meta": meta, "epochs": eps}, indent=1, default=float))
        return 0
    print(f"# {meta.get('run_id')} tag={meta.get('tag')} ly_bucket={meta.get('ly_bucket')} "
          f"steps={len(rows)}")
    cols = ("epoch", "loss", "pred_ptr_all", "gold_ptr_all", "pred_ptr_real", "gold_ptr_real",
            "r9_real", "pred_pad_real", "ce_content", "ce_pointer", "ce_tail", "acc_content",
            "acc_pointer", "slot_top1_pointer", "ptr_mass_at_pointer", "ptr_at_pointer",
            "ptr_at_content", "cat_at_pointer", "cat_at_content")
    print("\t".join(cols))
    for i, r in enumerate(eps):
        if i % args.every and i != len(eps) - 1:
            continue
        vals = []
        for c in cols:
            v = r.get(c)
            vals.append(f"{v:.4f}" if isinstance(v, float) else str(v))
        print("\t".join(vals))
        if "heldout" in r:
            h = r["heldout"]
            print("   heldout " + " ".join(
                f"{w}: loss {h[w]['loss']:.3f} content {h[w].get('heldout_content_loss') or float('nan'):.3f} "
                f"ptr {h[w].get('heldout_ptr_loss') or float('nan'):.3f} "
                f"top1_t1 {h[w].get('heldout_ptr_top1_t1') or 0:.4f} "
                f"slot_top1_t1 {h[w].get('heldout_ptr_slot_top1_t1') or 0:.4f} "
                f"isgold_t1 {h[w].get('heldout_ptr_isgold_t1') or 0:.4f}" for w in ("raw", "ema")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
