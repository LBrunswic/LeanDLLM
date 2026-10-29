import json, re, sys
R = "/data/scmd/scratch/v5d/ml-review/release"
sys.path.insert(0, ".")
from lexlean import strip_comments
rows = [int(x) for x in sys.argv[1:]]
tr = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["row"] in rows:
            tr[t["row"]] = t
byc = {t["c"]: t for t in tr.values()}
rng, txt = {}, {}
with open(f"{R}/constants.jsonl") as f:
    for i, line in enumerate(f):
        if i in byc:
            rng[i] = json.loads(line)["range"]
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        r = json.loads(line)
        if r["c"] in byc and r["form"] == "stmt":
            txt[r["c"]] = r["text"]
for w in rows:
    t = tr[w]
    src = strip_comments(open(f"{R}/text/src/{t['module']}.lean").read()).split("\n")
    L = rng[t["c"]][0]
    print("=" * 80)
    print(w, t["module"], "theorem at line", L, "of", len(src))
    for i, ln in enumerate(src):
        if re.match(r"^(open|namespace|end\b|(@\[[^\]]*\]\s*)?((public|noncomputable)\s+)*section)", ln) and ("CategoryTheory" in ln or not ln.startswith("open")):
            mark = "  <== THEOREM HERE" if i + 1 <= L and (i + 1 == len(src) or True) else ""
            print("   %5d %s %s" % (i + 1, ">" if i + 1 > L else "<", ln[:110]))
    s = txt.get(t["c"], "")
    k = s.find("≫"); k2 = s.find("CategoryTheory.CategoryStruct.comp")
    print("   STMT:", repr(s[max(0, (k if k >= 0 else k2) - 60):(k if k >= 0 else k2) + 60]))
