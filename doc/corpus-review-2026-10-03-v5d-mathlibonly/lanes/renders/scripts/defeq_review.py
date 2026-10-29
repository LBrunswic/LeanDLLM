"""For the seeded defeq_inst samples (out/samples_status.jsonl strata stmt|defeq_inst, sig|defeq_inst):
the render, the kernel type's constants the text does not show (non-instance), and for a stmt the
source header. Writes out/defeq_review.md for hand judgement."""
import json, re, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import OUT, REL, Names, constproj, renders
N = Names(); C = constproj()
want = {}
for line in open(OUT / "samples_status.jsonl"):
    r = json.loads(line)
    if r["stratum"] in ("stmt|defeq_inst", "sig|defeq_inst"):
        want[(r["c"], r["form"])] = r
recs = {}
for r in renders():
    if (r["c"], r["form"]) in want:
        recs[(r["c"], r["form"])] = r
def header(c):
    m = C["module"][c]
    p = REL / "text" / "modules" / f"{m}.jsonl"
    try:
        for line in open(p, encoding="utf-8"):
            if line.startswith('{"after_colon"'):
                o = json.loads(line)
                if c in o["consts"] and "declSig" in o["regions"]:
                    src = (REL / "text" / "src" / f"{m}.lean").read_text(encoding="utf-8")
                    a = o["regions"].get("declId", [o["s"]])[0]
                    b = o["regions"].get("value", o["regions"]["declSig"])[0]
                    return src[src.rfind("\n", 0, a) + 1:b].rstrip()
    except FileNotFoundError:
        return None
    return None
with open(OUT / "defeq_review.md", "w") as fh:
    for i, (k, r) in enumerate(sorted(recs.items(), key=lambda x: (x[0][1], x[0][0]))):
        c, form = k
        t = r["text"]
        sc = {sp[3] for sp in r["spans"] if sp[3] is not None}
        hid = [(N.user_joined(C["name"][x]), C["role"][x]) for x in C["type_refs"][c] if x not in sc and x != c and C["role"][x] != "instance"]
        fh.write(f"\n## [{i}] {form} c={c} `{N.user_joined(C['name'][c])}` L{r['level']} ({C['module'][c]})\n")
        fh.write(f"hidden non-instance: {hid}\n")
        h = header(c) if form == "stmt" else None
        if h:
            fh.write("source:\n```lean\n" + h[:1500] + "\n```\n")
        fh.write("render:\n```lean\n" + t[:2000] + "\n```\n")
print(len(recs))
