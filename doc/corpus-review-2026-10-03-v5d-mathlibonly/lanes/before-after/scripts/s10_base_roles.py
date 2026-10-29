"""s10 — BASE difference by role (OK population): for each matched row, the v5d-ml depth-1 constants
NOT among corpus_v5c's gold deps (by name), counted by (how reached, v5d-ml role); and the v5c gold
deps not in depth-1 are already classified in compare.json. Inputs: out/v5d_rows.jsonl (depth1 with
`via`), out/v5c_deps.pkl, out/v5d_sigs.pkl (role per constant). Writes out/base_roles.json."""
import collections, json, pickle
from pathlib import Path
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
S = pickle.load(open(OUT / "v5d_sigs.pkl", "rb"))
n2c = {v: k for k, v in S["names"].items()}
roles = S["roles"]
deps = pickle.load(open(OUT / "v5c_deps.pkl", "rb"))
cnt = collections.Counter(); per_row = collections.Counter(); n = 0
for l in open(OUT / "v5d_rows.jsonl", encoding="utf-8"):
    o = json.loads(l)
    if o["status"] != "ok":
        continue
    n += 1
    A = set(deps[o["v5c_row"]][0])
    for nm, v in o["depth1"].items():
        if nm in A:
            continue
        c = n2c.get(nm)
        r = roles.get(c, "no_render_record") if c is not None else "?"
        side = "S" if all(x.startswith("S:") for x in v) else ("P:" + "+".join(sorted({x[2:] for x in v if x.startswith('P:')})))
        cnt[(side, r)] += 1
res = {"rows": n, "v5d_only_by_(side,role)": {f"{a}|{b}": k for (a, b), k in cnt.most_common()}}
tot = sum(cnt.values())
res["v5d_only_total"] = tot
res["statement_side_by_role"] = {r: k for (a, r), k in cnt.most_common() if a == "S"}
json.dump(res, open(OUT / "base_roles.json", "w"), indent=1)
print(json.dumps(res, indent=1)[:3000])
