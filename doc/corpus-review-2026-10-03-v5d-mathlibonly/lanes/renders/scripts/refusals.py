"""Every render that is NOT accepted (no usable text), with the constant's kind, the error's first
line, and how many ok rows cite the constant (references, any role). Writes out/refusals.json/.md."""
import collections, json, re, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import ACCEPTED, OUT, REL, Names, constproj, jsonl, renders, text_rows, structures, ckind, rss_mb
N = Names(); C = constproj(); S = structures(C, N)
cite = collections.Counter()
for t, row in zip(text_rows(), jsonl(REL / "rows.jsonl")):
    if t["status"] == "ok":
        for x, role, side in row["references"]:
            cite[x] += 1
recs = []
for r in renders():
    if r["status"] in ACCEPTED:
        continue
    err = (r.get("err") or "").split("||")[0].strip()
    first = err.split("\n")[0][:160]
    recs.append({"c": r["c"], "name": N.user_joined(C["name"][r["c"]]), "kind": ckind(C, r["c"], S),
                 "form": r["form"], "level": r["level"], "status": r["status"], "err": first,
                 "err_class": re.sub(r"`[^`]*`|\d+", "_", first)[:70], "cited_by_ok_rows": cite[r["c"]],
                 "n": len(r.get("text") or ""), "text": (r.get("text") or "")[:300]})
recs.sort(key=lambda x: -x["cited_by_ok_rows"])
by = collections.Counter((x["form"], x["status"]) for x in recs)
cls = collections.Counter((x["status"], x["err_class"]) for x in recs)
cited = collections.Counter()
for x in recs:
    cited[(x["form"], x["status"])] += x["cited_by_ok_rows"]
json.dump({"n": len(recs), "by_form_status": {f"{a}|{b}": v for (a, b), v in by.items()},
           "citations_by_form_status": {f"{a}|{b}": v for (a, b), v in cited.items()},
           "err_classes": [(a, b, v) for (a, b), v in cls.most_common(40)],
           "constants_cited": sum(1 for x in recs if x["cited_by_ok_rows"]),
           "records": recs}, open(OUT / "refusals.json", "w"), ensure_ascii=False, indent=1)
with open(OUT / "refusals.md", "w") as fh:
    for x in recs[:80]:
        fh.write(f"- c={x['c']} `{x['name']}` [{x['kind']}] {x['form']} L{x['level']} {x['status']} cited={x['cited_by_ok_rows']} n={x['n']}: {x['err']}\n")
print(len(recs), by, "rss", rss_mb())
