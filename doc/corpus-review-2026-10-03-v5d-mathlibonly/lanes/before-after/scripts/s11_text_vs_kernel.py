"""s11 — cross-layer consistency on OK matched rows: depth-1 constants a row's TEXT denotes that its
kernel row's `references` (premise rule v2) do not contain, split by side (statement / proof) and by name
shape. Inputs: out/v5d_rows.jsonl (depth1 names with via, kernel_ref_ids), out/v5d_sigs.pkl (name->id).
Writes out/text_vs_kernel.json."""
import collections, json, pickle, re
from pathlib import Path
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
S = pickle.load(open(OUT / "v5d_sigs.pkl", "rb"))
n2c = {v: k for k, v in S["names"].items()}
AUX = re.compile(r"(^|\.)(match_\d+|proof_\d+|_proof_\d+|eq_\d+|_simp_\d+)$")
cnt, rows, eg = collections.Counter(), collections.Counter(), collections.defaultdict(list)
n = 0
for l in open(OUT / "v5d_rows.jsonl", encoding="utf-8"):
    o = json.loads(l)
    if o["status"] != "ok":
        continue
    n += 1
    K = set(o["kernel_ref_ids"])
    hit = set()
    for nm, via in o["depth1"].items():
        c = n2c.get(nm)
        if c is None or c in K:
            continue
        side = "statement_only" if all(v.startswith("S:") for v in via) else ("proof_only" if all(v.startswith("P:") for v in via) else "both")
        shape = "internal_aux" if AUX.search(nm) else "other"
        k = f"{side}|{shape}"
        cnt[k] += 1; hit.add(k)
        if len(eg[k]) < 10:
            eg[k].append([o["row"], nm, via])
    for k in hit:
        rows[k] += 1
res = {"ok_rows": n, "depth1_not_in_kernel_refs_(occ)": dict(cnt), "rows": dict(rows), "examples": dict(eg)}
json.dump(res, open(OUT / "text_vs_kernel.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in res.items() if k != "examples"}, indent=1))
for k, v in eg.items(): print(k, v[:6])
