"""s01d — the 54 corpus_v5c Mathlib rows with no v5d-ml row or exclusion: for each, its v5c record's
source position (verify_pointers' per-row join, rows/chunk_*.pkl: char_start) mapped to a line of the
same Mathlib file (v5d-ml text/src, same pin db584cd6), and the v5d-ml kernel constant whose
`range` starts on that line. Shows whether v5c's row name is the kernel's name."""
import json, pickle, collections
import numpy as np
from pathlib import Path
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
VP = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers/rows")
un = json.load(open(OUT / "v5c_unresolved_names.json"))
rows = {v[0]: (k, v[1]) for k, v in un.items()}
bounds = json.load(open(VP / "prep_meta.json"))["bounds"]
need = collections.defaultdict(set)
for r in rows:
    need[int(np.searchsorted(bounds, r, side="right") - 1)].add(r)
recs = {}
for c, s in need.items():
    for x in pickle.load(open(VP / f"chunk_{c:02d}.pkl", "rb")):
        if x["row"] in s:
            recs[x["row"]] = x
want = {}
for r, (nm, mod) in rows.items():
    x = recs[r]
    src = (REL / "text" / "src" / f"{mod}.lean").read_text()
    line = src.count("\n", 0, x["char_start"]) + 1
    want[(mod, line)] = (r, nm, x["stmt_source"][:90].replace("\n", " "))
mods = {m for m, _ in want}
parent, part = [0], [""]
for l in open(REL / "names.jsonl", encoding="utf-8"):
    p, kind, v = json.loads(l)[:3]
    parent.append(p); part.append(str(v))
def nm(i):
    out = []
    while i:
        out.append(part[i]); i = parent[i]
    return ".".join(reversed(out))
hits = collections.defaultdict(list)
for l in open(REL / "constants.jsonl", encoding="utf-8"):
    if '"module":"' not in l: continue
    c = json.loads(l)
    if c["module"] in mods and c["range"]:
        k = (c["module"], c["range"][0])
        if k in want:
            hits[k].append((nm(c["name"]), c["kind"], c["is_instance"]))
out, same = [], 0
for k, (r, n, st) in sorted(want.items(), key=lambda kv: kv[1][0]):
    h = hits.get(k, [])
    kern = [x for x in h if x[2]] or h
    out.append({"v5c_row": r, "module": k[0], "line": k[1], "v5c_name": n, "kernel": kern, "stmt": st})
    same += any(x[0] == n for x in kern)
c = collections.Counter("kernel_name_differs" if o["kernel"] and not any(x[0] == o["v5c_name"] for x in o["kernel"])
                        else ("no_kernel_constant_on_line" if not o["kernel"] else "same") for o in out)
json.dump({"n": len(out), "classes": dict(c), "rows": out}, open(OUT / "v5c_only_names.json", "w"), indent=1, ensure_ascii=False)
print(dict(c))
for o in out[:60]:
    print(o["v5c_row"], o["v5c_name"], "->", [x[0] for x in o["kernel"]][:3])
