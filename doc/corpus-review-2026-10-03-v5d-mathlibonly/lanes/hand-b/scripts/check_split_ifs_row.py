"""For one text row: print the stored proof and every `local` and fvar `occ` record of its declaration
whose source text is the given name, to confirm a `split_ifs … with NAME` binder has no binder record.
Usage: check_split_ifs_row.py <row> <name>"""
import json, sys
REL = "/data/scmd/scratch/v5d/ml-review/release"
row, name = int(sys.argv[1]), sys.argv[2]
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if i == row:
            t = json.loads(line)
            break
print(t["module"], t["status"], "renamed:", t["renamed"])
print(t["proof"])
mod = t["module"]
src = open(f"{REL}/text/src/{mod}.lean", encoding="utf-8").read()
decl, recs = None, []
with open(f"{REL}/text/modules/{mod}.jsonl", encoding="utf-8") as fh:
    for line in fh:
        o = json.loads(line)
        if o["t"] == "decl" and t["c"] in o["consts"] and "value" in o["regions"]:
            decl = o
        elif o["t"] in ("local", "occ"):
            recs.append(o)
vs = decl["regions"]["value"][0]
print("decl", decl["s"], decl["e"], "value from", vs)
for o in recs:
    if o.get("cmd") == decl["cmd"] and vs <= o["s"] < decl["e"] and src[o["s"]:o["e"]] == name:
        print(o["t"], o["s"], o["e"], o.get("prov"), o.get("fvar"), o.get("binder"), "canon" , o.get("canon"))
