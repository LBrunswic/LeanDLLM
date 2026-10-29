import json
R = "/data/scmd/scratch/v5d/ml-review/release"
lines = open(f"{R}/names.jsonl").read().split("\n")
def comps(i):
    out = []
    while i:
        p, k, part = json.loads(lines[i - 1])
        out.append([k, part]); i = p
    return out[::-1]
picks = json.load(open(f"{R}/../q2-ladder/picks.json"))
for l, es in picks.items():
    for e in es:
        e["components"] = comps(e["name"])
        e["display"] = ".".join(str(p) for _, p in e["components"])
json.dump(picks, open(f"{R}/../q2-ladder/picks.json", "w"), ensure_ascii=False, indent=1)
for l, es in picks.items():
    print(f"L{l}: " + " | ".join(f"{e['display']} ({e['module']})" for e in es[:6]))
