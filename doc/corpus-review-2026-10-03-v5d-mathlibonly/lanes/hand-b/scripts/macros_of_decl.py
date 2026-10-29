"""Print the macro records (and their kinds) that lie in a row's declaration, for checking which local
notations the builder recognises as private macros (written out) vs not. Usage: macros_of_decl.py <row>"""
import json, sys
ROOT = "/data/scmd/scratch/v5d/ml-review"
r = int(sys.argv[1])
j = json.load(open(f"{ROOT}/dossiers/{r}.json"))
mod, c = j["module"], j["const"]
src = open(f"{ROOT}/release/text/src/{mod}.lean", encoding="utf-8").read()
decl = None
recs = []
with open(f"{ROOT}/release/text/modules/{mod}.jsonl", encoding="utf-8") as fh:
    for line in fh:
        o = json.loads(line)
        if o["t"] == "decl" and c in o["consts"] and "value" in o["regions"]:
            decl = o
        elif o["t"] in ("macro", "occ") :
            recs.append(o)
print("decl cmd", decl["cmd"], "span", decl["s"], decl["e"], "value", decl["regions"]["value"])
vs = decl["regions"]["value"][0]
for o in recs:
    if o.get("cmd") == decl["cmd"] and o["s"] >= decl["s"] and o["e"] <= decl["e"]:
        if o["t"] == "macro":
            print("MACRO", o["s"], o["e"], json.dumps(o["kind"], ensure_ascii=False), repr(src[o["s"]:o["e"]][:60]), "in value" if o["s"] >= vs else "in sig")
        elif o.get("prov") not in ("fvar",) and not o.get("original", True):
            print("SYNTH-OCC", o["s"], o["e"], o.get("const"), repr(src[o["s"]:o["e"]][:40]))
