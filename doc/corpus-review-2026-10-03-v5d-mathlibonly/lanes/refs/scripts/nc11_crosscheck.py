"""Cross-check the lead's NC-11 run (nc11/hits.jsonl, made on the remote with the reader's whole render
index) on a seeded sample, by a path of this lane's own that fits 8 GB.

Sample: random.Random(20261003).sample of 2,000 of the rows NC-11 scanned (rows whose statement render
has text), plus EVERY row with a hit. For those rows only:
- the statement render is kept while streaming text/renders.jsonl, and its reference spans are built
  here (head/head_abbrev -> term, notation -> notation, label -> label, const_id not null: the
  mapping `scmd.data.view.source._render_refs` / `span_kind` documents);
- an ok row's proof references come from the reader's `proof_records_of(t, ("occ", "tactic"))` (one
  module at a time) classified by the view's `ScmdbTextLayer._proof` (patched tree: an option with
  `const: null` is skipped);
- the name table slice is built as `compliance_bundle.database_bundle` builds it, from these rows'
  atoms; a second run uses the WHOLE name table, to show whether the slice matters.
Then `database_views` + `database_name_universe` + `unreferenced_occurrences`, exactly as
nc11_all.py calls them, and the hits are compared with the lead's, row by row.
Output: out/nc11_crosscheck.json.
"""
import collections, json, pickle, random, re, sys, time
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.compliance import database_views, database_name_universe, unreferenced_occurrences
from scmd.data.view.source import ScmdbTextLayer
from scmd.data.vendor import scmdb_reader as VR
from scmd.lean.deps import lean_atoms

REL = "/data/scmd/scratch/v5d/ml-review/release"
LANE = "/data/scmd/scratch/v5d/ml-review/lanes/refs"
NC = "/data/scmd/scratch/v5d/ml-review/nc11/hits.jsonl"
t0 = time.time()
T = pickle.load(open(f"{LANE}/out/consts.pkl", "rb"))
lead = collections.defaultdict(list)
for h in map(json.loads, open(NC, encoding="utf-8")):
    lead[h["row"]].append((h["part"], h["token"], h["constant"], h["start"], h["shape"]))

trow = {}
scanned = []
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t.get("stmt"):
            trow[t["row"]] = t
            scanned.append(t["row"])
rng = random.Random(20261003)
rand = sorted(rng.sample(scanned, 2000))
sample = sorted(set(rand) | set(lead))
want = {(trow[i]["c"], trow[i]["stmt"]): i for i in sample}
renders = {}
pre = re.compile(r'^\{"c":(\d+),"err":"[^"]*","form":"(\w+)"')
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        m = pre.match(line)
        if m and (int(m.group(1)), m.group(2)) not in want:
            continue
        r = json.loads(line)
        if (r["c"], r["form"]) in want:
            renders[(r["c"], r["form"])] = r
print("sample", len(sample), "random", len(rand), "hit rows", len(lead), "renders", len(renders),
      round(time.time() - t0), "s", file=sys.stderr)

layer = ScmdbTextLayer.__new__(ScmdbTextLayer)
layer.db = VR.Database(REL)
layer._names = dict(enumerate(T["name"]))
SPAN_KIND = {"head": "term", "head_abbrev": "term", "notation": "notation", "label": "label"}
rows, atoms = [], set()
by_mod = collections.defaultdict(list)
for i in sample:
    by_mod[trow[i]["module"]].append(i)
for mod in sorted(by_mod):
    for i in by_mod[mod]:
        t = trow[i]
        r = renders[(t["c"], t["stmt"])]
        target = r.get("text")
        trefs = None if target is None else sorted(
            ([s, e, c, SPAN_KIND[k]] for s, e, k, c, _ in r["spans"] if c is not None and k in SPAN_KIND),
            key=lambda x: (x[0], -x[1]))
        proof = prefs = None
        if t["status"] == "ok":
            recs = layer.db.proof_records_of(t, ("occ", "tactic"))
            p, _ = layer._proof(t, recs)
            proof, prefs = p.text, [[x.start, x.end, x.const_id, x.kind] for x in p.refs]
        rows.append({"row": i, "name": T["name"][t["c"]], "module": t["module"], "status": t["status"],
                     "target": target, "target_refs": trefs, "proof": proof, "proof_refs": prefs})
        for text in (target, proof):
            if text:
                atoms.update(a.text for a in lean_atoms(text))
table = {}
for n, mod in zip(T["name"], T["module"]):
    parts = n.split(".")
    if any(".".join(parts[k:]) in atoms for k in range(len(parts))):
        table[n] = mod
full_table = dict(zip(T["name"], T["module"]))
print("rows built", len(rows), "slice", len(table), round(time.time() - t0), "s", file=sys.stderr)


def run(name_table):
    b = {"kind": "database", "rows": rows, "name_table": name_table, "declared_ambient": []}
    uni = database_name_universe(b)
    got = collections.defaultdict(list)
    for v in database_views(b):
        for h in unreferenced_occurrences(v, uni, frozenset()):
            got[v.row].append((h.part, h.token, h.constant, h.start, h.shape))
    return got


res = {}
for label, tab in (("slice", table), ("full_table", full_table)):
    got = run(tab)
    same, diff = 0, []
    for i in sample:
        a, b = sorted(got.get(i, [])), sorted(lead.get(i, []))
        if a == b:
            same += 1
        else:
            diff.append({"row": i, "mine": a, "lead": b})
    res[label] = {"rows_compared": len(sample), "rows_identical": same, "rows_different": len(diff),
                  "hits_mine": sum(len(v) for v in got.values()), "hits_lead": sum(len(lead.get(i, [])) for i in sample),
                  "random_rows_with_hits": sum(1 for i in rand if got.get(i)),
                  "differences": diff[:50]}
    print(label, {k: v for k, v in res[label].items() if k != "differences"}, file=sys.stderr)
res["sample"] = {"seed": 20261003, "n_random": len(rand), "n_hit_rows": len(lead), "n_total": len(sample),
                 "by_status": dict(collections.Counter(trow[i]["status"] for i in sample)),
                 "random_by_status": dict(collections.Counter(trow[i]["status"] for i in rand))}
res["wall_s"] = round(time.time() - t0)
json.dump(res, open(f"{LANE}/out/nc11_crosscheck.json", "w"), ensure_ascii=False, indent=1)
