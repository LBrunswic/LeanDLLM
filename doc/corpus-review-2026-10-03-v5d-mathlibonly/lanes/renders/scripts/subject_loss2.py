"""Second heuristic for 'subject loss': a type T (inductive/class/structure or a def) the kernel
statement is about — witnessed by a hidden INSTANCE declared in T's namespace (`T.instTop`,
`T.instSetLike`, ...) — that the text never shows (no span to T). Rate per (form, status); the
`alpha`/`exact` rate is the control (there the text read back to the same term, so T was recovered
from the binders' types). Seeded examples per status for hand checking."""
import collections, json, random, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, Names, constproj, renders
N = Names(); C = constproj(); rng = random.Random(20261003)
by_name = {n: i for i, n in enumerate(C["name"])}
cnt = collections.Counter(); tot = collections.Counter(); ex = collections.defaultdict(list)
for r in renders():
    if r["status"] not in ACCEPTED:
        continue
    k = (r["form"], r["status"]); tot[k] += 1
    c = r["c"]
    sc = {sp[3] for sp in r["spans"] if sp[3] is not None}
    tr = set(C["type_refs"][c])
    flagged = []
    for x in tr:
        if x in sc or C["role"][x] != "instance":
            continue
        # the namespace of the instance: its name's parent
        p = N.parent[C["name"][x]]
        t = by_name.get(p)
        if t is None or t == c or C["role"][t] == "instance":
            continue
        if C["kind"][t] not in ("induct", "def"):
            continue
        if t in tr and t not in sc:
            flagged.append(t)
    if flagged:
        cnt[k] += 1
        if len(ex[k]) < 15 and rng.random() < 0.3:
            ex[k].append((c, N.user_joined(C["name"][c]), r["level"], sorted({N.user_joined(C["name"][t]) for t in flagged})[:4], r["text"][-300:].replace("\n", " ")))
out = {"renders_flagged": {f"{a}|{b}": v for (a, b), v in cnt.items()}, "renders": {f"{a}|{b}": v for (a, b), v in tot.items()},
       "examples": {f"{a}|{b}": v for (a, b), v in ex.items()}}
json.dump(out, open(OUT / "subject_loss2.json", "w"), ensure_ascii=False, indent=1)
for k in sorted(tot):
    print(k, cnt[k], tot[k], round(cnt[k] / tot[k], 4))
