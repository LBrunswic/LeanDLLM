"""Row-weighted noise flags of the SERVED statements (ok text rows -> their stmt render), and the
local-name reuse split: is a name shared by two distinct locals ever a canonical xᵢ/hᵢ (two binders
printed under one canonical name) or only a machine `_scmdb` name?"""
import collections, json, re, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, renders, text_rows
I2 = {}
with open(OUT / "render_index2.tsv") as fh:
    h = fh.readline().rstrip("\n").split("\t")
    for line in fh:
        d = dict(zip(h, line.rstrip("\n").split("\t")))
        if d["form"] == "stmt":
            I2[int(d["c"])] = d
fl = collections.Counter(); n = 0
for t in text_rows():
    if t["status"] != "ok":
        continue
    d = I2[t["c"]]; n += 1
    for k in ("univ", "named", "at", "scmdb", "nothead", "auxname", "internal_spans"):
        if int(d[k]):
            fl[k] += 1
    if any(int(d[k]) for k in ("univ", "named", "at", "scmdb", "nothead", "auxname", "internal_spans")):
        fl["any"] += 1
    if int(d["level"]) == 0 and not any(int(d[k]) for k in ("univ", "named", "at", "scmdb", "nothead", "auxname", "internal_spans")) and int(d["n"]) <= 2000:
        fl["L0_clean_short"] += 1
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
reuse = collections.Counter(); ex = []
for r in renders():
    if r["status"] not in ACCEPTED:
        continue
    by_local = {}
    for a, b, li, nm, isp in r.get("locals") or []:
        by_local.setdefault(li, "".join(str(p) for _, p in nm))
    cnt = collections.Counter(by_local.values())
    shared = [k for k, v in cnt.items() if v > 1]
    if shared:
        canon = [k for k in shared if CANON.match(k)]
        reuse[(r["form"], "canonical" if canon else "scmdb_only")] += 1
        if canon and len(ex) < 15:
            ex.append((r["c"], r["form"], r["level"], canon[:3], r["text"][:400]))
out = {"ok_rows": n, "served_flags": dict(fl), "served_flag_share": {k: round(v / n, 4) for k, v in fl.items()},
       "local_name_reuse": {f"{a}|{b}": v for (a, b), v in reuse.items()}, "canonical_reuse_examples": ex}
json.dump(out, open(OUT / "served_flags.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "canonical_reuse_examples"}, indent=1, ensure_ascii=False))
for e in ex[:6]: print(e)
