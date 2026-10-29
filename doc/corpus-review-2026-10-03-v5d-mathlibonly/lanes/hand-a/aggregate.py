"""Aggregate the hand judgments (j/b*.py, JUDGED) with the lane's measurements (MEASURED) into
rows.jsonl (one line per hand-a row) and aggregate.json (verdict rates, class tables).

Judgment format (j/b*.py): J(row, stmt, proof, refs, row, classes), each verdict a tuple
(verdict in {ok, minor, defect}, why, exact text or None).
Measured flags per row come from refcheck.json, measures.json, localcheck.json, localnot.json.
"""
import collections
import glob
import json
from pathlib import Path

HERE = Path(__file__).parent
ROOT = Path("/data/scmd/scratch/v5d/ml-review")
sample = json.loads((ROOT / "sample.json").read_text())["hand-a"]

J = []
for f in sorted(glob.glob(str(HERE / "j" / "b*.py"))):
    exec(Path(f).read_text(), {"J": lambda *a: J.append(a)})
by_row = {a[0]: a for a in J}
assert sorted(by_row) == sorted(sample), "every hand-a row judged exactly once"

refc = json.loads((HERE / "refcheck.json").read_text())
meas = json.loads((HERE / "measures.json").read_text())
locn = json.loads((HERE / "localnot.json").read_text())
locc = json.loads((HERE / "localcheck.json").read_text())

occ_not_ref = collections.defaultdict(list)
for x in refc["occ_not_ref"]:
    occ_not_ref[x["row"]].append(x)
hidden = {x["row"]: x["hidden"] for x in refc["stmt_ref_no_span"]}
binder = collections.defaultdict(list)
for x in meas["binder_notation"]:
    if not x["const_span"]:
        binder[x["row"]].append(x["sym"])
ren_missing = {x["row"]: x["not_in_renamed"] for x in meas["renamed"] if x["not_in_renamed"]}
prem = {x["row"]: x for x in meas["premises"]}
rend = {x["row"]: x for x in meas["renders"]}

lines = []
for r in sorted(sample):
    d = json.loads((ROOT / "dossiers" / f"{r}.json").read_text())
    _, st, pf, rf, rw, classes = by_row[r]
    st_render = d["statement"] or {}
    mf = []
    if binder.get(r):
        mf.append({"flag": "STMT-BINDER-NOTATION-NO-SPAN", "symbols": binder[r]})
    if hidden.get(r):
        mf.append({"flag": "STMT-REFERENCE-WITHOUT-SPAN", "constants": [f"{n} ({role})" for n, role in hidden[r]]})
    if occ_not_ref.get(r):
        orig = [f"{x['text'][:40]}→{x['const']}" for x in occ_not_ref[r] if x["original"]]
        syn = [f"{x['text'][:40]}→{x['const']}" for x in occ_not_ref[r] if not x["original"]]
        mf.append({"flag": "PROOF-OCC-NOT-A-ROW-REFERENCE", "original": orig, "synthetic": syn})
    if ren_missing.get(r):
        mf.append({"flag": "RENAMED-FIELD-OMITS-HEADER-RENAMES", "pairs": ren_missing[r]})
    if str(r) in locn or r in locn:
        mf.append({"flag": "STMT-FILE-LOCAL-NOTATION", "uses": (locn.get(str(r)) or locn.get(r))["uses"]})
    if str(r) in locc or r in locc:
        mf.append({"flag": "PROOF-LOCAL-RECORD-TEXT-NOT-CANONICAL", "texts": locc.get(str(r)) or locc.get(r)})
    if r in prem:
        p = prem[r]
        mf.append({"flag": "PREMISES", "n": p["n"], "named_in_text": len(p["named_in_text"]),
                   "tactic_internal": len(p["internal"]), "plumbing_unnamed": len(p["plumbing"])})
    if r in rend:
        x = rend[r]
        mf.append({"flag": "RENDER", "level": x["level"], "status": x["render_status"], "universe_annotations": x["univ_annot"],
                   "at": x["at"], "named_args": x["named_args"], "x_scmdb_names": x["scmdb"],
                   "len": x["len"], "source_sig_len": x["src_sig_len"], "ratio": x["ratio"]})
    module = d["module"]
    area = module.split(".")[1] if module.count(".") else "?"

    def v(t):
        o = {"verdict": t[0], "why": t[1]}
        if t[2]:
            o["text"] = t[2]
        return o
    lines.append({"id": r, "name": d["name"], "module": module, "area": area, "status": d["status"],
                  "check": d["check"], "render_level": st_render.get("level"), "render_status": st_render.get("status"),
                  "statement": v(st), "proof": v(pf), "references": v(rf), "row": v(rw),
                  "classes": classes, "measured_flags": mf})

with open(HERE / "rows.jsonl", "w") as fh:
    for ln in lines:
        fh.write(json.dumps(ln, ensure_ascii=False) + "\n")

# rates
agg = {"n_rows": len(lines), "n_ok_status": sum(1 for x in lines if x["status"] == "ok"),
       "n_refused": sum(1 for x in lines if x["status"] == "refused")}
for scope, sel in (("all", lambda x: True), ("ok_status", lambda x: x["status"] == "ok"),
                   ("refused", lambda x: x["status"] == "refused")):
    rows = [x for x in lines if sel(x)]
    agg[f"rates_{scope}"] = {f: dict(collections.Counter(x[f]["verdict"] for x in rows)) for f in ("statement", "proof", "references", "row")}
    agg[f"rows_all_ok_{scope}"] = sum(1 for x in rows if all(x[f]["verdict"] == "ok" for f in ("statement", "proof", "references", "row")))
    agg[f"rows_any_defect_{scope}"] = sum(1 for x in rows if any(x[f]["verdict"] == "defect" for f in ("statement", "proof", "references", "row")))
cls = collections.defaultdict(list)
for x in lines:
    for c in x["classes"]:
        cls[c].append(x["id"])
agg["classes"] = {c: {"n_rows": len(v), "rows": v} for c, v in sorted(cls.items(), key=lambda kv: -len(kv[1]))}
flags = collections.defaultdict(list)
for x in lines:
    for f in x["measured_flags"]:
        if f["flag"] not in ("PREMISES", "RENDER"):
            flags[f["flag"]].append(x["id"])
agg["measured_flags"] = {c: {"n_rows": len(v), "rows": v} for c, v in sorted(flags.items(), key=lambda kv: -len(kv[1]))}
defects = collections.defaultdict(list)
for x in lines:
    for f in ("statement", "proof", "references", "row"):
        if x[f]["verdict"] == "defect":
            defects[f].append(x["id"])
agg["defect_rows_by_field"] = dict(defects)
by_area = collections.defaultdict(lambda: collections.Counter())
for x in lines:
    worst = max((x[f]["verdict"] for f in ("statement", "proof", "references", "row")), key=["ok", "minor", "defect"].index)
    by_area[x["area"]][worst] += 1
agg["worst_verdict_by_area"] = {a: dict(c) for a, c in sorted(by_area.items())}
(HERE / "aggregate.json").write_text(json.dumps(agg, ensure_ascii=False, indent=1))
print(json.dumps({k: v for k, v in agg.items() if k not in ("classes", "measured_flags", "worst_verdict_by_area")}, ensure_ascii=False, indent=1))
for c, v in agg["classes"].items():
    print(f"{c:36s} {v['n_rows']:3d}  {v['rows']}")
print("--- measured flags")
for c, v in agg["measured_flags"].items():
    print(f"{c:40s} {v['n_rows']:3d}  {v['rows']}")
print(agg["worst_verdict_by_area"])
