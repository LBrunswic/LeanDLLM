"""V-renders: test the hypothesis that a bare membership coercion `x ∈ ↑s` (no ascribed target) never
reads back as alpha: count accepted renders whose text contains `∈ ↑x…`/`∈ ↑(` by status and level,
and the same for `≤ ↑x` / `⊆ ↑x` and `(↑x : T)` (typed, L3)."""
import json, re, collections, pickle
REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
texts, slot_tid, rstat = R["texts"], R["slot_tid"], R["rstat"]
pats = {"mem_coe_bare": re.compile(r"∈ ↑[x(]"), "mem_coe_any": re.compile(r"∈ \(?↑"),
        "le_coe_both": re.compile(r"↑x[₀-₉]+ ≤ ↑x"), "subset_coe": re.compile(r"⊆ ↑x"),
        "coe_typed": re.compile(r"\(↑[^()]*? : ")}
cnt = collections.Counter()
ex = collections.defaultdict(list)
for (c, f), tid in slot_tid.items():
    t = texts[tid]
    lvl, st = rstat[(c, f)]
    for k, p in pats.items():
        if p.search(t):
            cnt[(k, f, st)] += 1
            if st in ("alpha", "exact") and len(ex[(k, f)]) < 6 and k in ("mem_coe_bare", "le_coe_both"):
                ex[(k, f)].append((c, lvl, t[:300]))
out = {"counts": {"|".join(k): v for k, v in sorted(cnt.items())}, "alpha_examples": {"|".join(k): v for k, v in ex.items()}}
json.dump(out, open(f"{OUT}/memcoe_test.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False)[:6000])
