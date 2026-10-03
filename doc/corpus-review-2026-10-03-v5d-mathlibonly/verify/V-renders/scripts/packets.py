"""V-renders: hand-review packets built from the release alone (not from the lane's packets).
For each constant: name, module, level/status, the source declaration header with the scope lines
above it (variable/open/namespace/section/universe/end), the stored render, and an explicit print of
the kernel type from the DAG.

argv[1] = a JSON list of [tag, const_id, form] ; argv[2] = output .md path
"""
import json, pickle, re, sys, collections
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/verify/V-renders/scripts")
from dag import Dag  # noqa: E402

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
items = json.load(open(sys.argv[1]))
P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
DISP, TYPE, MOD, MODS = P["disp"], P["type"], P["module"], P["modules"]
del P
want = {(c, f) for _, c, f in items}
cs = {c for _, c, _ in items}
rend = {}
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        j = line.find(',', 5)
        c = int(line[5:j])
        if c in cs:
            r = json.loads(line)
            if (c, r["form"]) in want:
                rend[(c, r["form"])] = r
D = Dag()
SCOPE = re.compile(r"^\s*(variable|open|namespace|section|end|universe|noncomputable section|local notation|notation|scoped)\b")
with open(sys.argv[2], "w") as out:
    for tag, c, form in items:
        m = MODS[MOD[c]]
        src = open(f"{REL}/text/src/{m}.lean", encoding="utf-8").read()
        dec = None
        with open(f"{REL}/text/modules/{m}.jsonl", encoding="utf-8") as fh:
            for line in fh:
                if '"t":"decl"' in line:
                    o = json.loads(line)
                    if c in o["consts"]:
                        dec = o
                        break
        r = rend.get((c, form), {})
        out.write(f"\n## {tag} c={c} `{DISP[c]}` {form} L{r.get('level')} {r.get('status')} ({m})\n")
        if dec:
            a = dec["regions"].get("declId", [dec["s"]])[0]
            b = dec["regions"].get("value", [dec["e"]])[0]
            above = [ln for ln in src[:dec["s"]].split("\n") if SCOPE.match(ln)]
            out.write("scope lines above (last 25):\n```\n" + "\n".join(above[-25:]) + "\n```\n")
            kw = src[dec["s"]:a].strip().split("\n")[-1][-80:]
            out.write("source header:\n```lean\n" + kw + " " + src[a:b].strip()[:2500] + "\n```\n")
        else:
            out.write("(no decl record)\n")
        out.write("render:\n```lean\n" + (r.get("text") or "")[:3000] + "\n```\n")
        out.write("kernel type (DAG, explicit):\n```\n" + D.pp(TYPE[c], budget=900)[:3500] + "\n```\n")
print("ok", len(items), file=sys.stderr)
