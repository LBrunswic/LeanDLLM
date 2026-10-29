# V-acc v3b: not_written instance constants that NO decl record binds: where do they come from?
# For a seeded sample, find the constant's source range line in its module's source and print it.
import json, pickle, random, collections, re
R = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
P = pickle.load(open(f"{OUT}/proj.pkl", "rb")); proj = P["proj"]
NAMES = [json.loads(l) for l in open(f"{R}/names.jsonl")]
def disp(nid):
    out = []
    while nid:
        p, k, part = NAMES[nid - 1][:3]; out.append(str(part)); nid = p
    return ".".join(reversed(out))
own = {json.loads(l)["c"] for l in open(f"{OUT}/v3_authored_candidates.jsonl")}
nw = []
for line in open(f"{R}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "not_written" and proj[t["c"]][4]:
        nw.append(t)
by_mod = collections.defaultdict(list)
for t in nw: by_mod[t["module"]].append(t["c"])
nodecl = []
for M, cs in by_mod.items():
    s = set(cs); bound = set()
    for line in open(f"{R}/text/modules/{M}.jsonl"):
        if '"t":"decl"' in line:
            bound |= set(json.loads(line)["consts"]) & s
    nodecl += [(c, M) for c in s - bound]
print("not_written instances:", len(nw), "| bound by no decl:", len(nodecl))
kinds = collections.Counter()
rng = random.Random(20261004)
for c, M in rng.sample(nodecl, min(12, len(nodecl))):
    rgn = proj[c][8]
    src = open(f"{R}/text/src/{M}.lean").read().split("\n")
    l0 = rgn[0] if rgn else None
    txt = src[l0 - 1][:150] if l0 else None
    print(disp(proj[c][0]), "| proj:", proj[c][7], "| range", rgn, "|", M, "|", repr(txt))
for c, M in nodecl:
    rgn = proj[c][8]
    if rgn is None: kinds["no range"] += 1; continue
    line = open(f"{R}/text/src/{M}.lean").read().split("\n")[rgn[0] - 1]
    k = re.match(r"\s*(@\[[^\]]*\]\s*)?(\w+)", line)
    kinds[("projection " if proj[c][7] else "") + (k.group(2) if k else line[:20])] += 1
print(kinds.most_common(20))
