"""The RV-07 2x2's reading: the pointer-emission ratio over REAL proof positions, by step window.

`v5e_emission.py` writes one JSON line per optimizer step with per-class counts (content, pointer,
eos, tail). The ratio the rule reads is

    pred_ptr_real / gold_ptr_real
        = (argmax-is-a-pointer at content + pointer + eos positions) / (pointer positions),

summed over a window of steps (a rate over a rare class is read off a window, never a step row —
the S16 lesson). The 2x2 runs each arm for 2,520 optimizer steps, the step count of the earlier
60-epoch baseline on the smoke view, so a 168-step window stands for one of that baseline's epochs
and the rule's two checkpoints are the windows ENDING at step 672 ("epoch 16") and step 2,520
("epoch 60") — `configs/micro-v5e-emit-*.toml`.

    python tools/measure/v5e_emission_windows.py emit-base.jsonl emit-eos.jsonl ... [--window 168]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REAL = ("content", "pointer", "eos")
CHECKS = (672, 2520)
RULE = {672: 0.5, 2520: 0.7}


def windows(path: str, w: int) -> list[dict]:
    rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if "step" in r and "content" in r]
    out, acc = [], None
    for r in rows:
        s = int(r["step"])
        if acc is None or s >= acc["end"]:
            if acc is not None:
                out.append(acc)
            start = (s // w) * w
            acc = {"start": start, "end": start + w, "pred": 0, "gold": 0, "real": 0,
                   "pred_pad_real": 0, "slot_top1_n": 0.0, "slot_top1_w": 0, "loss": 0.0, "n": 0}
        for c in REAL:
            d = r.get(c) or {}
            acc["pred"] += int(d.get("pred_ptr", 0))
            acc["real"] += int(d.get("n", 0))
            acc["pred_pad_real"] += int(d.get("pred_pad", 0))
        p = r.get("pointer") or {}
        acc["gold"] += int(p.get("n", 0))
        if p.get("slot_top1") is not None and p.get("n"):
            acc["slot_top1_n"] += float(p["slot_top1"]) * int(p["n"])
            acc["slot_top1_w"] += int(p["n"])
        acc["loss"] += float(r.get("loss", 0.0))
        acc["n"] += 1
    if acc is not None:
        out.append(acc)
    for a in out:
        a["ratio"] = a["pred"] / a["gold"] if a["gold"] else None
        a["gold_share_real"] = a["gold"] / a["real"] if a["real"] else None
        a["pad_at_real"] = a["pred_pad_real"] / a["real"] if a["real"] else None
        a["slot_top1"] = a["slot_top1_n"] / a["slot_top1_w"] if a["slot_top1_w"] else None
        a["loss"] = a["loss"] / a["n"] if a["n"] else None
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--window", type=int, default=168)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = {}
    for p in args.paths:
        ws = windows(p, args.window)
        at = {c: next((w for w in ws if w["end"] == c), None) for c in CHECKS}
        report[Path(p).stem] = {
            "steps": ws[-1]["end"] if ws else 0,
            "checks": {str(c): (None if w is None else
                                {"ratio": w["ratio"], "gold_share_real": w["gold_share_real"],
                                 "pad_at_real": w["pad_at_real"], "slot_top1": w["slot_top1"],
                                 "loss": w["loss"], "pass": (w["ratio"] or 0) >= RULE[c]})
                       for c, w in at.items()},
            "series": [(w["end"], None if w["ratio"] is None else round(w["ratio"], 4)) for w in ws]}
    if args.json:
        print(json.dumps(report, indent=1))
        return 0
    for name, r in report.items():
        print(f"{name}: {r['steps']} steps")
        for c, v in r["checks"].items():
            if v is None:
                print(f"  window ending {c}: not reached")
            else:
                print(f"  window ending {c}: ratio {v['ratio']:.3f} (rule >= {RULE[int(c)]}: "
                      f"{'PASS' if v['pass'] else 'fail'}), gold share of real {v['gold_share_real']:.4f}, "
                      f"<pad> argmax at real {v['pad_at_real']:.3f}, slot top-1 {v['slot_top1']}, "
                      f"loss {v['loss']:.3f}")
        print("  series:", r["series"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
