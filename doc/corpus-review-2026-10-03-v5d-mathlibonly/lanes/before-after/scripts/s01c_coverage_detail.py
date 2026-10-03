"""s01c — coverage detail: (1) distinct modules behind the v5d-only module-level gaps; (2) the kernel
kind of the 54 v5c-only instances (stream constants.jsonl + names.jsonl); (3) v5d-ml text status of
every row flagged `instance`; (4) whether the 521 'decl absent from v5c records' names occur in v5c's
records under ANY module."""
import collections, json, pickle, re, sys, time
from pathlib import Path
T0 = time.time()
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
m = json.load(open(OUT / "match.json"))
PRIV = re.compile(r"^_private\.(.+?)\.(\d+)\.(.+)$")
res = {}
# (3) + module sets for (1): re-derive v5d-only reasons per module from rows/text rows + p1
p1 = pickle.load(open("/data/scmd/scratch/v5c-review/tmp/provenance/p1_records.pkl", "rb"))
rec_mods = {ln["module"] for ln in p1["lines"] if ln["library"] == "mathlib"}
rec_names_any = collections.defaultdict(set)
for k in range(len(p1["names"])):
    if p1["libs"][p1["lib_idx"][k]] == "mathlib":
        rec_names_any[p1["names"][k]].add(p1["modules"][k])
pairs = [l.rstrip("\n").split("\t") for l in open(OUT / "pairs.tsv")][1:]
matched = {int(p[1]) for p in pairs}
import numpy as np
V5C = Path("/data/scmd/shards/corpus_v5c")
atlas = json.load(open(V5C / "atlas.json")); z = np.load(V5C / "atlas.npz")
lib = np.asarray(z["library"]); modc = np.asarray(z["module"])
MATH = atlas["tables"]["library"].index("mathlib")
c_mods = {atlas["tables"]["module"][int(modc[i])] for i in range(len(lib)) if lib[i] == MATH}
abs_mods, norow_mods = collections.Counter(), collections.Counter()
inst_status = collections.Counter(); all_status = collections.Counter()
absent_names = []
trows = (json.loads(l) for l in open(REL / "text" / "rows.jsonl", encoding="utf-8"))
for k, (r, t) in enumerate(zip((json.loads(l) for l in open(REL / "rows.jsonl", encoding="utf-8")), trows)):
    st = t["status"]
    all_status[st] += 1
    if r["flags"]["instance"]:
        inst_status[(st, k in matched)] += 1
    if k in matched or st == "not_written":
        continue
    mod = r["module"]
    mm = PRIV.match(r["name"]); un = mm.group(3) if mm else r["name"]
    if mod not in rec_mods:
        abs_mods[mod] += 1
    elif mod not in c_mods:
        norow_mods[mod] += 1
    else:
        hit = rec_names_any.get(un)
        if hit is None or mod not in hit:
            absent_names.append((k, mod, un, sorted(hit) if hit else None))
res["v5d_only_module_absent_from_v5c_records"] = {"rows": sum(abs_mods.values()), "modules": len(abs_mods),
                                                   "top": abs_mods.most_common(15)}
res["v5d_only_module_in_records_no_v5c_row"] = {"rows": sum(norow_mods.values()), "modules": len(norow_mods),
                                                 "all": norow_mods.most_common()}
res["instance_rows_text_status_(status,matched)"] = {f"{a}|{b}": n for (a, b), n in inst_status.most_common()}
res["all_text_status"] = dict(all_status)
# (4) of the v5d-only rows in modules v5c has rows for, but whose (module,name) has no v5c row:
# split into 'name not in v5c records anywhere' vs 'name in v5c records in another module'
c4 = collections.Counter("name_absent_everywhere" if h is None else "name_in_records_other_module"
                         for _, _, _, h in absent_names)
res["v5d_only_decl_absent"] = {"n": len(absent_names), "split": dict(c4),
                               "examples_other_module": [x for x in absent_names if x[3]][:10],
                               "examples_absent": [x for x in absent_names if not x[3]][:15]}
del p1, rec_names_any
# (2) kernel kind of v5c-only instance names
want = {e[2] for k, v in m["v5c_unmatched_examples"].items() for e in v}
want |= set(json.load(open(OUT / "v5c_unresolved_names.json")).keys())
parent, part = [0], [""]
for l in open(REL / "names.jsonl", encoding="utf-8"):
    p, kind, x = json.loads(l)[:3]
    parent.append(p); part.append(str(x))
memo = {}
def nm(i):
    if i == 0: return ""
    s = memo.get(i)
    if s is None:
        p = nm(parent[i]); s = (p + "." if p else "") + part[i]
    return s
kinds = {}
for c in (json.loads(l) for l in open(REL / "constants.jsonl", encoding="utf-8")):
    # only resolve names in mathlib modules (cheap filter on module first)
    if c.get("package") != "mathlib" and not str(c.get("module", "")).startswith("Mathlib"):
        continue
    s = nm(c["name"])
    if s in want:
        kinds[s] = {"kind": c["kind"], "zone": c["zone"], "module": c["module"], "is_instance": c["is_instance"],
                    "is_prop_type": c["is_prop_type"]}
res["v5c_only_kernel_kinds"] = {"found": len(kinds), "wanted": len(want),
                                "by_kind": dict(collections.Counter((v["kind"], v["is_prop_type"]) for v in kinds.values()).most_common()) if False else
                                {f"{a}|prop={b}": n for (a, b), n in collections.Counter((v["kind"], v["is_prop_type"]) for v in kinds.values()).most_common()},
                                "examples": dict(list(kinds.items())[:12])}
res["elapsed_s"] = round(time.time() - T0, 1)
json.dump(res, open(OUT / "coverage_detail.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False)[:6000])
