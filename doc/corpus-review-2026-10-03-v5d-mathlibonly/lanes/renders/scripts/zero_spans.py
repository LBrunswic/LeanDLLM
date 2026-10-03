"""Accepted renders with ZERO constant spans: is the kernel type really constant-free (type_refs
empty), or does the text hide every constant? Kinds and examples."""
import collections, json, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, Names, constproj, renders, structures, ckind
N = Names(); C = constproj(); S = structures(C, N)
cnt = collections.Counter(); ex = collections.defaultdict(list)
for r in renders():
    if r["status"] not in ACCEPTED:
        continue
    if any(sp[3] is not None for sp in r["spans"]):
        continue
    c = r["c"]; tr = list(C["type_refs"][c])
    k = (r["form"], "type_has_constants" if tr else "constant_free_type", ckind(C, c, S))
    cnt[k] += 1
    if len(ex[k]) < 5:
        ex[k].append((c, N.user_joined(C["name"][c]), r["level"], r["text"][:160], [N.user_joined(C["name"][x]) for x in tr][:5]))
out = {"counts": {"|".join(k): v for k, v in sorted(cnt.items())}, "examples": {"|".join(k): v for k, v in ex.items()}}
json.dump(out, open(OUT / "zero_spans.json", "w"), ensure_ascii=False, indent=1)
for k, v in sorted(cnt.items(), key=lambda x: -x[1]): print(k, v)
for k, v in ex.items():
    if k[1] == "type_has_constants":
        for e in v[:3]: print("  ", k, e)
