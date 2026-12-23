"""Render Fig. 1 (page 1): (a) public Lean source by quarter and the largest model it can pretrain under a
tokens-per-parameter rule; (b) pass@k against inference cost, A5 and the open provers, same targets and verifier.

    PYTHONNOUSERSITE=1 ~/miniconda3/envs/croco/bin/python paper/icml/tools/fig1/render.py [--group mathlib|all5]

Inputs (generated, never hand-edited): data/lean_growth.json, data/tpp_rules.json, data/fig1_bench.json.
Output: figures/fig1.pdf (+ .png preview).
"""
import argparse, json, math
from pathlib import Path

import matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

P = Path(__file__).resolve().parents[2]
INK, INK2, GRID, NEUTRAL = "#0b0b0b", "#52514e", "#e4e3df", "#9a9993"
BLUE, ORANGE = "#2a78d6", "#eb6834"
#: arms whose generations ran on an RTX 5080 (16 GB), not a 4090: their seconds are not 4090 seconds
SLOWER_CARD = {"Kim-1.7", "Pyth-4"}

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Nimbus Roman", "TeX Gyre Termes", "STIX Two Text"],
    "mathtext.fontset": "stix", "font.size": 7.5, "axes.labelsize": 7.5, "axes.titlesize": 8,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "axes.edgecolor": INK2, "axes.linewidth": 0.6,
    "xtick.color": INK2, "ytick.color": INK2, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "axes.labelcolor": INK2, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42,
})


def si(x, unit="", big="G"):
    for f, s in ((1e12, "T"), (1e9, big), (1e6, "M"), (1e3, "k")):
        if x >= f:
            v = x / f
            return f"{v:.0f}{s}{unit}" if v >= 10 else f"{v:.1f}{s}{unit}".replace(".0", "")
    return f"{x:.0f}{unit}"


def panel_growth(ax, g, rules):
    rules = rules["rules"] if isinstance(rules, dict) else rules
    q = g["quarters"]
    xs = list(range(len(q)))
    tok = [r["tokens_qwen3"] for r in q]
    lo = [r["tokens_qwen3_low"] for r in q]
    hi = [r["tokens_qwen3_high"] for r in q]
    curated = g["bytes_per_token"]["curated_per_source"]["leanprover-community/mathlib4@master"]["qwen3"]
    ml = [r["bytes_mathlib"] / curated for r in q]
    ax.set_yscale("log")
    ax.fill_between(xs, lo, hi, color=INK2, alpha=0.15, lw=0)
    ax.plot(xs, tok, color=INK, lw=1.6, marker="o", ms=3, zorder=3)
    ax.plot(xs, ml, color=NEUTRAL, lw=1.0, ls=(0, (3, 2)), zorder=2)
    head = next(r for r in rules if r["recommended_role"] == "headline")
    band = sorted((r for r in rules if r["recommended_role"] in ("band_low", "band_high")), key=lambda r: r["recommended_role"])
    f = lambda r: [eval(r["N_of_U"], {"math": math}, {"U": u}) for u in tok]
    if len(band) == 2:
        ax.fill_between(xs, f(band[1]), f(band[0]), color=BLUE, alpha=0.14, lw=0)
    nh = f(head)
    ax.plot(xs, nh, color=BLUE, lw=1.6, marker="o", ms=3, zorder=3)
    ax.set_xticks(xs)
    ax.set_xticklabels([("Q%s\n%s" % (r["label"][6], r["label"][:4])) if r["label"][6] in "24" or i == 0 else ""
                        for i, r in enumerate(q)], fontsize=6)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: si(v, big="B")))
    ax.set_ylim(2e7, 2e12)
    ax.grid(axis="y", color=GRID, lw=0.5)
    ax.set_ylabel("tokens  /  parameters")
    ax.set_title("(a) Public Lean, and the model it can pretrain", loc="left")
    i25 = next(i for i, r in enumerate(q) if r["label"].startswith("2025-Q4"))
    lab = dict(fontsize=6.2, color=INK2)
    ax.annotate(f"{si(tok[-1], big='B')}\ntokens", (xs[-1], tok[-1]), xytext=(4, 0), textcoords="offset points", ha="left", va="center", **lab)
    ax.annotate(f"{si(nh[-1], big='B')}\nparams", (xs[-1], nh[-1]), xytext=(4, 0), textcoords="offset points", ha="left", va="center", **lab)
    ax.set_xlim(-0.4, xs[-1] + 1.1)
    ax.annotate(si(tok[i25], big="B"), (xs[i25], tok[i25]), xytext=(0, 5), textcoords="offset points", ha="center", **lab)
    ax.annotate(si(nh[i25], big="B"), (xs[i25], nh[i25]), xytext=(0, 5), textcoords="offset points", ha="center", **lab)
    ax.text(0.03, 0.97, "distinct .lean source (Qwen3 tokens)", transform=ax.transAxes, va="top", fontsize=6.3, color=INK)
    ax.text(0.03, 0.89, f"largest model it can pretrain, $N = U/5$", transform=ax.transAxes, va="top", fontsize=6.3, color=BLUE)
    ax.text(0.03, 0.81, "mathlib alone", transform=ax.transAxes, va="top", fontsize=6.3, color=NEUTRAL)


def panel_bench(ax, b, group):
    ser = [s for s in b["series"] if s["group"] == group]
    a5 = next(s for s in ser if s["arm"] == "A5")
    best = {}
    for s in ser:
        if s["arm"] == "A5":
            continue
        p8 = next((p["pass"] for p in s["points"] if p["k"] == 8), 0)
        if s["arm"] not in best or p8 > best[s["arm"]][0]:
            best[s["arm"]] = (p8, s)
    ax.set_xscale("log")
    labels = []
    for _, s in sorted(best.values(), key=lambda t: -t[0]):
        x = [p["card_s"] for p in s["points"]]; y = [p["pass"] for p in s["points"]]
        ax.plot(x, y, color=NEUTRAL, lw=1.0, marker="o", ms=2.2, zorder=2)
        dag = "$^\\dagger$" if s["arm"] in SLOWER_CARD else ""
        labels.append((x[-1], y[-1], f"{s['name']} ({si(s['params'], big='B')}){dag}"))
    x = [p["card_s"] for p in a5["points"]]; y = [p["pass"] for p in a5["points"]]
    ax.plot(x, y, color=BLUE, lw=1.8, marker="o", ms=3.2, zorder=3, mec="white", mew=0.5)
    for p in a5["points"]:
        if p["k"] in (1, 8, 128):
            ax.annotate(f"k={p['k']}", (p["card_s"], p["pass"]), xytext=(0, 5), textcoords="offset points",
                        fontsize=6, color=INK2, ha="center")
    ax.annotate("A5 (ours, 48M)", (x[3], y[3]), xytext=(-6, 9), textcoords="offset points",
                fontsize=7, color=INK, ha="right", fontweight="bold")
    # direct labels for baselines, de-collided vertically
    labels.sort(key=lambda t: t[1])
    ys, last = [], -1
    for _, yv, _ in labels:
        yv = max(yv, last + 0.026); ys.append(yv); last = yv
    for (xv, yv0, txt), yv in zip(labels, ys):
        ax.annotate(txt, (xv, yv0), xytext=(xv * 1.15, yv), textcoords="data", fontsize=5.8, color=INK2, va="center",
                    arrowprops=dict(arrowstyle="-", color=GRID, lw=0.5) if abs(yv - yv0) > 0.01 else None)
    ax.set_xlim(0.15, 600)
    ax.set_ylim(0, 0.68)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.grid(axis="y", color=GRID, lw=0.5)
    ax.set_xlabel("RTX 4090 GPU-seconds per target  ($k$ attempts)")
    ax.set_ylabel("pass@$k$ (kernel-checked, premises shown)")
    where = "held-out mathlib" if group == "mathlib" else "5 held-out libraries"
    ax.set_title(f"(b) Proving from premises: {where}, {a5['n_targets']} targets", loc="left")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default="mathlib")
    a = ap.parse_args()
    b = json.load(open(P / "data" / "fig1_bench.json"))
    fig, (axa, axb) = plt.subplots(1, 2, figsize=(6.75, 2.35), gridspec_kw={"width_ratios": [1, 1.15], "wspace": 0.32})
    gpath, rpath = P / "data" / "lean_growth.json", P / "data" / "tpp_rules.json"
    if gpath.exists() and rpath.exists():
        panel_growth(axa, json.load(open(gpath)), json.load(open(rpath)))
    else:
        axa.text(0.5, 0.5, "(a) pending: lean_growth.json / tpp_rules.json", ha="center", transform=axa.transAxes)
    panel_bench(axb, b, a.group)
    out = P / "figures" / "fig1.pdf"; out.parent.mkdir(exist_ok=True)
    fig.savefig(out, bbox_inches="tight", pad_inches=0.02)
    fig.savefig(out.with_suffix(".png"), bbox_inches="tight", pad_inches=0.02, dpi=200)
    print(out)


if __name__ == "__main__":
    main()
