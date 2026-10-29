"""For the stmt `mismatch` refusals whose err is '(no structural difference found)': does the kernel
type carry `mdata` nodes (which Render.firstDiff skips but Expr.eqv compares)? Reads the DAG only."""
import collections, json, sys
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import OUT, REL, jsonl, constproj, Names
from scmdb_reader import Database
C = constproj(); N = Names()
db = Database(REL)
ref = json.load(open(OUT / "refusals.json"))["records"]
targets = [r for r in ref if r["status"] == "mismatch"]
out = []
ctl = collections.Counter()
for r in targets:
    t = C["type"][r["c"]]
    nodes = db.reachable(t)
    md = [db.node(v) for v in nodes if db.tag[v] == 9]
    keys = sorted({json.dumps(k, ensure_ascii=False) for m in md for k, *_ in m[1]})
    out.append((r["c"], r["name"], r["form"], r["err"][:40], len(md), keys))
for x in out:
    print(x)
# control: 300 accepted stmt renders' types — how often do they carry mdata at all?
import random
rng = random.Random(20261003)
acc = []
for line in open(OUT / "render_index2.tsv"):
    p = line.split("\t")
    if p[1] == "stmt" and p[3] in ("alpha", "exact"):
        acc.append(int(p[0]))
for c in rng.sample(acc, 300):
    nodes = db.reachable(C["type"][c])
    ctl["with_mdata"] += any(db.tag[v] == 9 for v in nodes)
    ctl["n"] += 1
print("control accepted stmt types with mdata:", dict(ctl))
json.dump({"mismatch": out, "control": dict(ctl)}, open(OUT / "mdata_probe.json", "w"), ensure_ascii=False, indent=1)
