"""Run NC-11 (unreferenced_occurrences) on one row, built from the release by this lane's path, printing
the sentinel'd target and every hit; used to explain individual NC-11 results."""
import json, pickle, re, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.compliance import (RowView, Ref, unreferenced_occurrences, _sentinel, binder_names, _scopes)
from scmd.lean.ambient import NameUniverse
REL = "/data/scmd/scratch/v5d/ml-review/release"
T = pickle.load(open("/data/scmd/scratch/v5d/ml-review/lanes/refs/out/consts.pkl", "rb"))
rows = [int(x) for x in sys.argv[1:]]
tr = {}
with open(f"{REL}/text/rows.jsonl") as fh:
    for i, l in enumerate(fh):
        if i in rows:
            tr[i] = json.loads(l)
want = {(tr[i]["c"], tr[i]["stmt"]): i for i in rows}
rend = {}
with open(f"{REL}/text/renders.jsonl") as fh:
    for l in fh:
        m = re.match(r'^\{"c":(\d+),', l)
        if any((int(m.group(1)), f) in want for f in ("stmt", "sig")):
            r = json.loads(l)
            if (r["c"], r["form"]) in want:
                rend[(r["c"], r["form"])] = r
uni = NameUniverse(modules=dict(zip(T["name"], T["module"])), protected=frozenset(), private_modules={})
K = {"head": "term", "head_abbrev": "term", "notation": "notation", "label": "label"}
for i in rows:
    t = tr[i]; r = rend[(t["c"], t["stmt"])]
    refs = tuple(Ref(s, e, c, K[k]) for s, e, k, c, _ in r["spans"] if c is not None and k in K)
    name = T["name"][t["c"]]
    v = RowView(row=i, name=name, module=t["module"], source_name=name.rpartition(".")[2], target=r["text"],
                proof="", n_pointers=0, target_refs=refs, proof_refs=())
    print("row", i, name, "scopes", _scopes(v))
    st, _ = _sentinel(v.target, refs)
    print("blocked", sorted(binder_names(st)))
    print(repr(st[:900]))
    for h in unreferenced_occurrences(v, uni):
        print("  HIT", h)
