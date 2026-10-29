"""Print the render(s) of the given const ids, with every span's text, kind and constant name.
Streams renders.jsonl (sorted by c) and stops past the largest id asked for."""
import json, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import Names, constproj, renders, REL
want = sorted(int(x) for x in sys.argv[1:] if x.isdigit())
full = "--full" in sys.argv
N = Names(); C = constproj()
def nm(c): return N.joined(C["name"][c]) if c is not None else None
for r in renders():
    if r["c"] > want[-1]:
        break
    if r["c"] not in want:
        continue
    c = r["c"]; t = r.get("text") or ""
    print(f"=== c={c} {nm(c)} kind={C['kind'][c]} internal={C['is_internal'][c]} module={C['module'][c]} form={r['form']} L{r['level']} {r['status']} n={len(t)}")
    print("tries:", r["tries"], "err:", (r.get("err") or "")[:300])
    print(t if full else t[:3000])
    print("-- spans [s,e,kind,const,pos] text / name / internal")
    for s, e, k, cc, p in r["spans"]:
        if cc is None and not full: continue
        print(f"  [{s},{e}) {k:12s} {t[s:e]!r:40.40s} -> {nm(cc)} int={C['is_internal'][cc] if cc is not None else ''}")
    print("-- locals", [(a, b, i, ".".join(str(p) for _, p in n), isp) for a, b, i, n, isp in r["locals"]][:40])
    tr = C["type_refs"][c]
    span_c = {sp[3] for sp in r["spans"] if sp[3] is not None}
    hidden = [x for x in tr if x not in span_c]
    print("-- type_refs", len(tr), "with span", len(set(tr) & span_c), "hidden:", [(nm(x), C['role'][x]) for x in hidden][:40])
