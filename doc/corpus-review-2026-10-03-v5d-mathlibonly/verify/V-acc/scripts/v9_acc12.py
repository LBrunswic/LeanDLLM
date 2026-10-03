# V-acc v9: ACC-12 figures from V-acc's own copies of the remote elab/render _RUNINFO.json
# (fetched read-only; byte-identical to the lane's remote/ copies).
import json
O = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
e = json.load(open(f"{O}/remote_elab_RUNINFO.json"))
m = e["elab_modules"]["Mathlib.CategoryTheory.Bicategory.Product"]
res = {"elab_retried": e["elab_retried"]}
for tag, a in (("first_attempt", m["first_attempt"]), ("retry", m)):
    res[tag] = {k: a[k] for k in ("cap_gb", "maxrss_mb", "rc", "timeout_s", "wall_s")}
    res[tag]["slow_jobs"] = [(j["name"].split(".")[-1], j["status"], round(j["ms"] / 1000, 1), [(r[0], round(r[1] / 1000, 1), r[2]) for r in j["rungs"]]) for j in a["slow_jobs"]]
r = json.load(open(f"{O}/remote_render_RUNINFO.json"))
jobs = [j for b in r["render_batches"].values() for j in b.get("slow_jobs", [])]
bp = [j for j in jobs if "Bicategory.Prod" in j["name"]]
res["render_stage"] = {"batches": {k: {x: v[x] for x in ("cap_gb", "maxrss_mb", "rc", "wall_s")} for k, v in r["render_batches"].items()},
                       "render_wall_s": r["render_wall_s"], "n_bicategory_prod_slow_jobs": len(bp),
                       "bicategory_prod_total_s": round(sum(j["ms"] for j in bp) / 1000, 1),
                       "swap_mapId": [(j["name"].split(".")[-1], round(j["ms"] / 1000, 1)) for j in bp if "swap_mapId" in j["name"]]}
json.dump(res, open(f"{O}/v9_acc12.json", "w"), indent=1)
print(json.dumps(res, indent=1)[:3000])
