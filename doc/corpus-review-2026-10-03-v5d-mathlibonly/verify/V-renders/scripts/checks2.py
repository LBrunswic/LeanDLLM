"""V-renders: RND-01 exhibits, RND-05 cited refused constants, RND-03 new-shape citations and pattern counts."""
import json, pickle, re, collections
REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
ACC = {"exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"}
P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
FULL, KIND, ROLE = P["full"], P["kind"], P["role"]
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
texts, slot_tid, rstat = R["texts"], R["slot_tid"], R["rstat"]
byname = {}
for c, n in enumerate(FULL):
    byname.setdefault(n, c)
out = {}
def sig(n):
    c = byname.get(n)
    t = slot_tid.get((c, "sig"))
    return texts[t] if t is not None else None
names = ["Group", "CommGroup", "AddCommGroup", "Ring", "CommRing", "Field", "Monoid", "AddMonoid",
         "Function.Injective", "Function.Surjective", "Antivary", "Monovary", "Real.sin", "Real.cos", "Nat.Prime"]
out["rnd01_exhibits"] = {n: sig(n) for n in names}
groups = collections.defaultdict(list)
for (c, f), t in slot_tid.items():
    if f == "sig":
        groups[t].append(c)
for n in ["Real.sin", "Nat.Prime", "Function.Injective", "Antivary", "Group"]:
    c = byname[n]
    g = groups[slot_tid[(c, "sig")]]
    out[f"rnd01_group_of_{n}"] = {"size": len(g), "kinds": collections.Counter(ROLE[x] for x in g),
                                  "sample": [FULL[x] for x in g[:12]]}
# refused slots cited, new subject-loss citations
newsl = [22919, 169554, 169609, 176774, 193455, 195683, 196117, 196787, 198369, 204406, 206171, 206463, 217667,
         311982, 312235, 312617, 317679, 553945, 562611, 715930, 731326, 350653, 526850]
tstat = []
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        tstat.append(json.loads(line)["status"])
def slot(c):
    for f in ("sig", "stmt"):
        if (c, f) in rstat:
            return slot_tid.get((c, f))
    return None
refused_c = {c for (c, f), (l, s) in rstat.items() if s not in ACC}
cited_refused = collections.Counter()
newcite = collections.Counter()
rows_new = 0
with open(f"{REL}/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if tstat[i] != "ok":
            continue
        row = json.loads(line)
        refs = {c for c, _, _ in row["references"]}
        for c in refs:
            if c in refused_c and slot(c) is None:
                cited_refused[c] += 1
        hit = refs & set(newsl)
        for c in hit:
            newcite[c] += 1
        rows_new += bool(hit)
out["rnd05_cited_refused_constants"] = len(cited_refused)
out["rnd05_top_cited_refused"] = [(FULL[c], n) for c, n in cited_refused.most_common(8)]
out["rnd03_new_shape_citations"] = {"ok_rows_citing_any": rows_new,
                                    "per_constant": [(FULL[c], newcite[c]) for c in newsl]}
pat = {"double_coe": re.compile(r"↑↑x"), "mem_bare": re.compile(r"∈ ↑[x(]")}
cnt = collections.Counter()
for (c, f), t in slot_tid.items():
    s = rstat[(c, f)][1]
    for k, p in pat.items():
        if p.search(texts[t]):
            cnt[(k, f, s)] += 1
out["rnd03_shape_counts"] = {"|".join(k): v for k, v in sorted(cnt.items())}
json.dump(out, open(f"{OUT}/checks2.json", "w"), indent=1, ensure_ascii=False, default=list)
print(json.dumps(out, indent=1, ensure_ascii=False, default=list)[:9000])
