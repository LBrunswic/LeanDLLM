"""Fig. 1 panel B input: per-draw cost of every X-097 arm (and A5) from the generation records.

Reads /data/scmd/data/x097/gen/<round>/<arm>/<cond>/<slice>/shard-*.jsonl and A5's draw manifests; writes
paper/icml/data/fig1_cost.json: per (arm, cond, slice) the draws, card-seconds per draw (sum of the per-draw
amortised wall_s / draws, by GPU), mean prompt and output tokens, and parameter count.
"""
import glob, json, sys
from collections import defaultdict
from pathlib import Path

X = Path("/data/scmd/data/x097")
S50 = Path("/data/scmd/data/s50_v1/draws/a5/seed1/epoch90")
OUT = Path(__file__).resolve().parents[2] / "data" / "fig1_cost.json"
pins = json.load(open(X / "model_pins.json"))

agg = defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0, 0]))  # key -> gpu -> [n, wall, tok_in, tok_out]
repo_of = {}
for f in sorted(glob.glob(str(X / "gen" / "*" / "*" / "*" / "*" / "shard-*.jsonl"))):
    rnd, arm, cond, sl = f.split("/")[-5:-1]
    for line in open(f):
        r = json.loads(line)
        m = r.get("meta") or {}
        a = agg[(rnd, arm, cond, sl)][m.get("gpu", "?")]
        a[0] += 1; a[1] += float(r.get("wall_s") or 0); a[2] += int(m.get("prompt_tokens") or 0); a[3] += int(r.get("tokens_out") or 0)
        repo_of[arm] = m.get("repo")
rows = []
for (rnd, arm, cond, sl), by_gpu in sorted(agg.items()):
    repo = repo_of.get(arm)
    for gpu, (n, w, ti, to) in by_gpu.items():
        rows.append({"round": rnd, "arm": arm, "cond": cond, "slice": sl, "gpu": gpu, "repo": repo,
                     "params": (pins.get(repo) or {}).get("params"), "draws": n,
                     "s_per_draw": w / n if n else None, "tok_in": ti / n if n else None, "tok_out": to / n if n else None})
for d in sorted(S50.iterdir()):
    m = json.load(open(d / "manifest.json"))
    rows.append({"round": "a5", "arm": "A5", "cond": "DB", "slice": d.name, "gpu": m.get("draw_identity", "").split("|")[-1],
                 "repo": "A5.a5.seed1.e90", "params": None, "draws": m.get("n_candidates"),
                 "s_per_draw": m.get("s_per_candidate"), "wall_s": m.get("wall_s"), "tok_in": None, "tok_out": None})
OUT.parent.mkdir(parents=True, exist_ok=True)
json.dump(rows, open(OUT, "w"), indent=1)
for r in rows:
    print(r["round"], r["arm"], r["cond"], r["slice"], r["gpu"], r["draws"], r["s_per_draw"] and round(r["s_per_draw"], 3), r["tok_in"] and round(r["tok_in"]), r["tok_out"] and round(r["tok_out"]))
