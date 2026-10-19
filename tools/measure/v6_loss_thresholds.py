"""Consecutive-read noise of a held-out loss curve, per key — are the deck's 0.5% / 1% thresholds safe?

    python tools/measure/v6_loss_thresholds.py \\
        --heldout-json /data/scmd/data/s43f_v1/heldout/none.seed1.json \\
        --heldout-json /data/scmd/data/s43f_v1/heldout/none.seed2.json \\
        --heldout-json /data/scmd/data/s43f_v1/heldout/lean_core.seed1.json \\
        --inloop-json /data/scmd/data/v6_thresholds/none-s1.json \\
        --run-store s43f-none-s1 --window 0.5 --out /data/scmd/data/v6_thresholds/thresholds.json

WHAT IT ANSWERS (V6 generation 1, r4 change #15; review F8, ruling D7). `[curriculum]`'s advance
rule fires when the watched held-out loss improves by less than 0.5% over three consecutive reads;
the overfit rule fires when it sits >= 1% above its running minimum for three reads. Both are
written on `heldout_content_loss`. The only noise ever measured was on the UNION key (the 4-draw
offline curves in `s43f_v1/heldout/*.json`: sd 0.11-0.14% per read, max blip 0.27%), and content
is 13-15% of the union's denominator, so its noise is larger. A threshold STANDS on a key when it
is at least `--sd-multiple` (5) standard deviations above that key's consecutive-read relative
change over the last half of training; otherwise this prints the value that would.

THREE SOURCES, ONE STATISTIC. For every series it can find — a `scmd-v5e-heldout/1` file (union
loss per epoch, 1,000 rows, 4 draws, common random numbers), a `scmd-inloop-score/1` file (every
row `InLoopEval.rows()` emits per checkpoint; `python -m scmd.eval.cli inloop-score`), and a run's
`metrics.jsonl` (training `loss`, averaged per epoch, so a training-loss read is one epoch) — it
takes the reads inside the window, differences consecutive ones as a RELATIVE change in percent,
and reports n, sd (ddof = 1), mean, the largest upward blip and the largest drop.

NOT A GATED MEASUREMENT: nothing here satisfies a `required_measurement`; the artifact says so.
Reading the in-loop file: its union key is the same statistic as the offline file's at a different
population size (250 rows against 1,000), so the two union rows beside each other are the check
that the content-key figure was not measured on a population too small to carry it.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

NOT_AN_M_FIGURE = ("report-only: consecutive-read noise of held-out curves over existing artifacts; "
                   "nothing gated reads it")
DEFAULT_KEYS = ("heldout_loss", "heldout_content_loss", "heldout_contentonly_loss",
                "heldout_tail_loss", "heldout_ptr_loss")


# ══ the statistic, pure ══════════════════════════════════════════════════════════════════════════
def rel_changes(series: Sequence[tuple[int, float]]) -> tuple[list[float], int]:
    """Consecutive-read relative changes in PERCENT over `(step, value)` sorted by step, taken
    ONLY between reads one cadence apart — the smallest step gap in the series. The offline
    `s43f_v1/heldout` files carry epochs 1-16, 50 and 85-100, and the 50 -> 85 pair is a 35-epoch
    jump (-6.4%), not a read-to-read change; differencing it would report the curve's slope as
    noise. Returns the changes and the number of pairs dropped for not being one cadence apart."""
    pts = sorted((int(s), float(v)) for s, v in series)
    if len(pts) < 2:
        return [], 0
    gaps = [b - a for (a, _), (b, _) in zip(pts, pts[1:])]
    cadence = min(g for g in gaps if g > 0)
    out: list[float] = []
    dropped = 0
    for (sa, a), (sb, b) in zip(pts, pts[1:]):
        if abs((sb - sa) - cadence) > max(1, cadence // 100):
            dropped += 1
            continue
        if a == 0.0:
            raise ValueError("a read of exactly 0 has no relative change")
        out.append(100.0 * (b - a) / a)
    return out, dropped


def window_of(series: Sequence[tuple[int, float]], window: float,
              end_step: int | None = None) -> list[tuple[int, float]]:
    """The reads whose step is in the LAST `window` fraction of `[0, end_step]` (default: the
    series' own last step). `window = 1.0` keeps everything; 0.5 is "the last half of training"."""
    pts = sorted((int(s), float(v)) for s, v in series)
    if not pts:
        return []
    end = int(end_step) if end_step else pts[-1][0]
    lo = end * (1.0 - float(window))
    return [(s, v) for s, v in pts if s >= lo - 1e-9]


def stats_of(changes: Sequence[float]) -> dict[str, Any]:
    n = len(changes)
    if n == 0:
        return {"n_changes": 0}
    mean = sum(changes) / n
    sd = math.sqrt(sum((c - mean) ** 2 for c in changes) / (n - 1)) if n > 1 else float("nan")
    return {"n_changes": n, "mean_pct": mean, "sd_pct": sd,
            "max_up_pct": max(changes), "max_down_pct": min(changes),
            "abs_max_pct": max(abs(c) for c in changes)}


def verdicts(sd_pct: float, thresholds: Sequence[float], multiple: float) -> dict[str, Any]:
    """Each threshold (percent) against `multiple` x sd: stands, the ratio, and if not, the smallest
    multiple-of-0.05% that would."""
    out: dict[str, Any] = {}
    for t in thresholds:
        if not (sd_pct == sd_pct) or sd_pct <= 0:       # nan or zero: nothing to compare against
            out[f"{t:g}"] = {"stands": None, "ratio_sd": None, "would_need_pct": None}
            continue
        ratio = float(t) / sd_pct
        need = math.ceil(multiple * sd_pct / 0.05 - 1e-9) * 0.05
        out[f"{t:g}"] = {"stands": bool(ratio >= multiple), "ratio_sd": ratio,
                         "would_need_pct": need if ratio < multiple else None}
    return out


def analyse(series: Sequence[tuple[int, float]], *, window: float, thresholds: Sequence[float],
            multiple: float, end_step: int | None = None) -> dict[str, Any]:
    w = window_of(series, window, end_step)
    ch, dropped = rel_changes(w)
    st = stats_of(ch)
    return {"n_reads_total": len(series), "n_reads_in_window": len(w),
            "n_pairs_not_one_cadence_apart": dropped,
            "window_steps": [w[0][0], w[-1][0]] if w else None,
            "first_value": w[0][1] if w else None, "last_value": w[-1][1] if w else None,
            "changes_pct": ch, **st,
            "thresholds": verdicts(st.get("sd_pct", float("nan")), thresholds, multiple)}


# ══ the three readers ════════════════════════════════════════════════════════════════════════════
def read_heldout_file(path: Path) -> dict[str, list[tuple[int, float]]]:
    """`scmd-v5e-heldout/1`: `points[epoch] = {step, loss}` -> one union series."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc.get("format") != "scmd-v5e-heldout/1":
        raise SystemExit(f"{path}: not a scmd-v5e-heldout/1 file")
    pts = [(int(p["step"]), float(p["loss"])) for p in doc["points"].values()]
    return {"heldout_loss": sorted(pts)}


def read_inloop_file(path: Path, keys: Sequence[str]) -> dict[str, list[tuple[int, float]]]:
    """`scmd-inloop-score/1`: `checkpoints[step].rows[key]` -> one series per key present."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc.get("format") != "scmd-inloop-score/1":
        raise SystemExit(f"{path}: not a scmd-inloop-score/1 file")
    out: dict[str, list[tuple[int, float]]] = {}
    for step, entry in doc["checkpoints"].items():
        for k, v in entry["rows"].items():
            if keys and not any(k == kk or k.startswith(kk + "/") for kk in keys):
                continue
            out.setdefault(k, []).append((int(step), float(v)))
    return {k: sorted(v) for k, v in out.items()}


def read_store_jsonl(path: Path, steps_per_epoch: int | None = None,
                     keys: Sequence[str] = ("loss",)) -> dict[str, list[tuple[int, float]]]:
    """A run's `metrics.jsonl`: `kind == "step"` rows, each key averaged per epoch (the `epoch`
    column; or `step // steps_per_epoch` when given), keyed by the epoch's last step."""
    acc: dict[str, dict[int, list[float]]] = {k: {} for k in keys}
    last_step: dict[int, int] = {}
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue                                # a torn final line, as the store tolerates
            if rec.get("kind") != "step":
                continue
            step = int(rec["step"])
            ep = (step - 1) // int(steps_per_epoch) if steps_per_epoch else int(rec.get("epoch", 0))
            last_step[ep] = max(last_step.get(ep, 0), step)
            for k in keys:
                if k in rec and rec[k] is not None:
                    acc[k].setdefault(ep, []).append(float(rec[k]))
    out: dict[str, list[tuple[int, float]]] = {}
    for k, by_ep in acc.items():
        out[f"train_{k}_epoch_mean"] = sorted(
            (last_step[ep], sum(v) / len(v)) for ep, v in by_ep.items() if v)
    return out


# ══ the table ════════════════════════════════════════════════════════════════════════════════════
def markdown_table(rows: Sequence[Mapping[str, Any]], thresholds: Sequence[float],
                   multiple: float) -> str:
    head = ["source", "key", "reads (window)", "sd %", "mean %", "max up %", "max down %"]
    head += [f"{t:g}% = x sd" for t in thresholds] + [f"{multiple:g} sd would need"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        a = r["analysis"]
        if a.get("n_changes", 0) == 0:
            lines.append(f"| {r['source']} | `{r['key']}` | {a['n_reads_in_window']} | — | — | — | — |"
                         + " — |" * (len(thresholds) + 1))
            continue
        cells = [r["source"], f"`{r['key']}`",
                 f"{a['n_reads_in_window']} of {a['n_reads_total']} "
                 f"(steps {a['window_steps'][0]}–{a['window_steps'][1]}; {a['n_changes']} changes"
                 + (f", {a['n_pairs_not_one_cadence_apart']} gap skipped)"
                    if a['n_pairs_not_one_cadence_apart'] else ")"),
                 f"{a['sd_pct']:.4f}" if a["sd_pct"] == a["sd_pct"] else "n/a",
                 f"{a['mean_pct']:+.4f}", f"{a['max_up_pct']:+.4f}", f"{a['max_down_pct']:+.4f}"]
        need = None
        for t in thresholds:
            v = a["thresholds"][f"{t:g}"]
            if v["ratio_sd"] is None:
                cells.append("n/a")
            else:
                cells.append(f"{v['ratio_sd']:.1f} ({'stands' if v['stands'] else 'NO'})")
                if v["would_need_pct"] is not None:
                    need = max(need or 0.0, v["would_need_pct"])
        cells.append(f"{need:.2f}%" if need is not None else "—")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--heldout-json", action="append", default=[],
                    help="a scmd-v5e-heldout/1 file (union loss per epoch); repeatable")
    ap.add_argument("--inloop-json", action="append", default=[],
                    help="a scmd-inloop-score/1 file (inloop-score over checkpoints); repeatable")
    ap.add_argument("--run-store", action="append", default=[],
                    help="a run id under $data_root/runs whose metrics.jsonl gives the training "
                         "loss per epoch; repeatable")
    ap.add_argument("--keys", default=",".join(DEFAULT_KEYS),
                    help="in-loop keys to read (a key and its per-split rows); comma list")
    ap.add_argument("--window", type=float, default=0.5,
                    help="fraction of the run (by step) at the END to read: 0.5 = the last half")
    ap.add_argument("--thresholds", default="0.5,1.0", help="the rules' thresholds, in percent")
    ap.add_argument("--sd-multiple", type=float, default=5.0,
                    help="a threshold stands when it is >= this many sd above the noise")
    ap.add_argument("--out", default="", help="JSON artifact")
    ap.add_argument("--md", default="", help="write the markdown table here as well as stdout")
    args = ap.parse_args(argv)
    thresholds = [float(t) for t in args.thresholds.split(",") if t.strip()]
    keys = [k.strip() for k in args.keys.split(",") if k.strip()]
    kw = {"window": args.window, "thresholds": thresholds, "multiple": args.sd_multiple}

    rows: list[dict[str, Any]] = []
    for f in args.heldout_json:
        p = Path(f)
        for k, series in read_heldout_file(p).items():
            rows.append({"source": p.name, "kind": "heldout-offline", "key": k,
                         "analysis": analyse(series, **kw)})
    for f in args.inloop_json:
        p = Path(f)
        doc = json.loads(p.read_text(encoding="utf-8"))
        # the in-loop file is a chosen set of checkpoints, usually already inside the window; the
        # window is still applied against the RUN's end so the rule means the same thing everywhere
        end = None
        spe = int(doc.get("steps_per_epoch") or 0)
        for k, series in read_inloop_file(p, keys).items():
            rows.append({"source": p.name, "kind": "inloop-score", "key": k,
                         "analysis": analyse(series, end_step=end, **kw),
                         "steps_per_epoch": spe, "design_sha": doc.get("design_sha")})
    if args.run_store:
        from scmd.common.paths import load_host_config

        cfg = load_host_config()
        for rid in args.run_store:
            p = Path(cfg.run_dir(rid)) / "metrics.jsonl"
            for k, series in read_store_jsonl(p).items():
                rows.append({"source": rid, "kind": "store", "key": k, "analysis": analyse(series, **kw)})
    if not rows:
        raise SystemExit("nothing to read: pass --heldout-json / --inloop-json / --run-store")

    table = markdown_table(rows, thresholds, args.sd_multiple)
    print(table)
    if args.md:
        Path(args.md).write_text(table + "\n", encoding="utf-8")
    if args.out:
        doc = {"not_an_m_figure": NOT_AN_M_FIGURE, "window": args.window, "thresholds_pct": thresholds,
               "sd_multiple": args.sd_multiple, "keys": keys, "rows": rows}
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"wrote {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
