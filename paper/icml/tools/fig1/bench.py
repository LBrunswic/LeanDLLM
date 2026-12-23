"""Fig. 1 panel B data: pass@k against inference compute per target, A5 and every scored X-097 arm.

Population: X-097 round 1's stratified subset (200 held-out targets per slice). Every arm, including A5 and
DeepSeek-Prover-V2 (drawn on all targets at n=32), is restricted to the same targets.
pass@k: Codex estimator, mean over targets, k < n (the project's estimator refuses k >= n).
Compute per target: C(k) = 2*N*(tok_in + k*tok_out) FLOPs, the prompt counted once (shared prefix / encoder
pass) and the output per draw; N = parameter count, tokens = the arm's measured means (fig1_cost.json).
A5's N is the whole model (encoder + decoder), which overstates its decode cost.
Writes paper/icml/data/fig1_bench.json.
"""
import json
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
X = Path("/data/scmd/data/x097")
A5PT = Path("/data/scmd/data/s50_v1/score-s50b-postclose-a5")
A5_N, A5_COL = 47_744_513, "a5.seed1.e90"
SLICES = ("mathlib", "init", "std", "p2m", "ns_euler")
NAMES = {"DSP-nc": "DeepSeek-Prover-V2-7B", "Goe-8": "Goedel-Prover-V2-8B", "Kim-1.7": "Kimina-Prover-1.7B",
         "OPr-8": "OProver-8B", "Pyth-4": "Pythagoras-Prover-4B", "Qw3-8-fp8": "Qwen3-8B",
         "EPFL-8": "EPFL-Lean-8B", "Hil-8": "Hilbert-8B"}

def passk(n, c, k):
    return 1.0 if n - c < k else 1.0 - comb(n - c, k) / comb(n, k)

def read_nc(path, col=None):
    out = {}
    for line in open(path):
        r = json.loads(line)
        key = col or next(k for k in r if k != "target")
        if key in r:
            out[r["target"]] = r[key]
    return out

subset = {}
for sl in SLICES:  # the r1 subset = targets of any r1 arm's per_target on that slice
    for f in sorted(X.glob(f"score/r1/*/{sl}/*/per_target.jsonl")):
        subset[sl] = sorted(read_nc(f)); break

cost = json.load(open(HERE / "data" / "fig1_cost.json"))
def tok(arm, cond, sl):
    rs = [r for r in cost if r["arm"] == arm and r["cond"] == cond and r["slice"] == sl and r["tok_in"]]
    return (rs[0]["tok_in"], rs[0]["tok_out"], rs[0]["params"], rs[0]["s_per_draw"]) if rs else None

a5_tok = {}
for l in open(X / "token_cost" / "per_target.jsonl"):
    r = json.loads(l); a5_tok.setdefault(r["slice"], {})[r["target"]] = r["n_ours"]
A5_OUT = {"mathlib": 51.8, "init": 23.4, "std": 20.2, "p2m": 98.8, "ns_euler": 81.5}  # mean emitted ids, draws.jsonl
a5_spd = {r["slice"]: r["s_per_draw"] for r in cost if r["arm"] == "A5"}

def curve(nc_by_slice, tok_by_slice, slices):
    ns = {min(v[0] for v in nc_by_slice[s].values()) for s in slices}
    n = min(ns); ks = [k for k in (1, 2, 4, 8, 16, 32, 64, 128) if k < n]
    T = [(s, t) for s in slices for t in subset[s]]
    pts = []
    for k in ks:
        p = sum(passk(*nc_by_slice[s][t], k) for s, t in T) / len(T)
        N = tok_by_slice[slices[0]][2]
        flops = sum(2 * N * (tok_by_slice[s][0] + k * tok_by_slice[s][1]) for s in slices) / len(slices)
        secs = k * sum(tok_by_slice[s][3] for s in slices) / len(slices)
        pts.append({"k": k, "pass": round(p, 6), "flops": flops, "card_s": round(secs, 3)})
    return {"n_targets": len(T), "n": n, "points": pts}

res = {"population": "X-097 r1 subset, 200 targets per slice", "series": []}
groups = {"mathlib": ["mathlib"], "all5": list(SLICES)}
for gname, sls in groups.items():
    a5nc = {s: read_nc(A5PT / s / "per_target.jsonl", A5_COL) for s in sls}
    a5t = {s: (sum(a5_tok[s][t] for t in subset[s]) / len(subset[s]), A5_OUT[s], A5_N, a5_spd[s]) for s in sls}
    res["series"].append({"group": gname, "arm": "A5", "name": "A5 (ours, 47.7M)", "cond": "DB", "params": A5_N,
                          **curve(a5nc, a5t, sls)})
    for arm_dir in sorted({p.parent.parent.parent.name for p in X.glob("score/*/*/*/*/score.json")}):
        for cond in ("NAMED", "DB"):
            files = {s: next(iter(X.glob(f"score/*/{arm_dir}/{s}/{cond}/per_target.jsonl")), None) for s in sls}
            if not all(files.values()) or not all(tok(arm_dir, cond, s) for s in sls):
                continue
            nc = {s: read_nc(files[s]) for s in sls}
            if not all(set(subset[s]) <= set(nc[s]) for s in sls):
                continue
            tb = {s: tok(arm_dir, cond, s) for s in sls}
            res["series"].append({"group": gname, "arm": arm_dir, "name": NAMES.get(arm_dir, arm_dir), "cond": cond,
                                  "params": tb[sls[0]][2], **curve(nc, tb, sls)})
json.dump(res, open(HERE / "data" / "fig1_bench.json", "w"), indent=1)
for s in res["series"]:
    print(s["group"], s["name"], s["cond"], s["n_targets"], "n=%d" % s["n"],
          " ".join(f"k{p['k']}:{p['pass']:.3f}@{p['flops']:.1e}/{p['card_s']}s" for p in s["points"]))
