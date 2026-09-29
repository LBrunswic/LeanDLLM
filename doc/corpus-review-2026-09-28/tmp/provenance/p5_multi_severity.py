"""Severity of the name-keyed slot-type collision: for every gold slot whose premise name is declared
in more than one module, compare the pp_type the build rendered (first record carrying one) with the
row's own-module declaration, by exact text and by an identifier-blind skeleton."""
import json, pickle, re, sys
from collections import Counter
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader  # noqa: E402

REC = "/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"
DEPS = "/data/scmd/data/v5c/deps_ilean_v5c.jsonl"
D = pickle.load(open("/data/scmd/scratch/v5c-review/tmp/provenance/p1_records.pkl", "rb"))
multi = pickle.load(open("/data/scmd/scratch/v5c-review/tmp/provenance/p2_multi.pkl", "rb"))["multi"]
names, modules = D["names"], D["modules"]
N = len(names)
need = set()
for n, os_ in multi.items():
    need.update(os_)
pp_of = {}
o = 0
with open(REC, encoding="utf-8") as fh:
    for line in fh:
        ds = json.loads(line).get("decls") or ()
        for d in ds:
            if o in need:
                pp_of[o] = (d.get("pp_type") or "", bool(d.get("is_private")), d.get("keyword"))
            o += 1
first_pp = {}
for o2 in range(N):
    if D["has_pp"][o2] and names[o2] in multi and names[o2] not in first_pp:
        first_pp[names[o2]] = o2
ID = re.compile(r"[A-Za-z_Ͱ-Ͽἀ-῿𝕜𝔸][\w'.₀-₉Ͱ-Ͽ₀-₉]*")
def skel(s):
    return re.sub(r"\s+", "", ID.sub("x", s))
r = ShardReader("/data/scmd/shards/corpus_v5c", check_geometry=False)
ords = r.decl_ords()
row_key = {(modules[int(x)], names[int(x)]): i for i, x in enumerate(ords.tolist())}
decl_at = {(modules[x], n): x for n, os_ in multi.items() for x in os_}
c = Counter()
rows_sev = set(); rows_any = set()
priv = Counter()
ex = []
with open(DEPS, encoding="utf-8") as fh:
    for line in fh:
        for d in json.loads(line).get("decls") or ():
            i = row_key.get((d["module"], d["full_name"]))
            if i is None:
                continue
            for dep in d.get("deps") or ():
                if dep not in multi:
                    continue
                own = decl_at.get((d["module"], dep))
                fp = first_pp.get(dep)
                if own is None or fp is None or fp == own:
                    continue
                a, b = pp_of[fp][0], pp_of[own][0]
                if not b or a == b:
                    continue
                c["diff_text"] += 1
                rows_any.add(i)
                priv["own_private" if pp_of[own][1] else "own_public"] += 1
                if skel(a) != skel(b):
                    c["diff_skeleton"] += 1
                    rows_sev.add(i)
                    if len(ex) < 12:
                        ex.append({"row": i, "decl": d["full_name"], "module": d["module"], "dep": dep,
                                   "rendered_from": modules[fp], "rendered": a[:160], "own": b[:160]})
c["rows_diff_text"] = len(rows_any)
c["rows_diff_skeleton"] = len(rows_sev)
out = {"counts": dict(c), "own_privacy": dict(priv), "examples": ex}
json.dump(out, open("/data/scmd/scratch/v5c-review/tmp/provenance/p5_multi_severity.json", "w"), indent=1)
print(json.dumps(out, indent=1))
