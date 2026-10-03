"""MEASURED cross-checks over the 100 hand-a dossiers (reads only dossiers/<row>.json).

1. proof occurrences whose constant is NOT one of the row's kernel references (any role/side), split by
   original vs synthetic and by provenance;
2. statement render spans whose constant is not a kernel reference of side 1/3;
3. kernel references of side 1/3 (statement), excluding role `instance`, with NO span in the render
   (constants the statement uses but hides: coercion functions, numerals' OfNat, `⇑`'s DFunLike.coe, …).
Writes refcheck.json and prints a summary.
"""
import collections
import json
from pathlib import Path

ROOT = Path("/data/scmd/scratch/v5d/ml-review")
rows = json.loads((ROOT / "sample.json").read_text())["hand-a"]
out = {"occ_not_ref": [], "span_not_ref": [], "stmt_ref_no_span": []}
cnt = collections.Counter()
for r in rows:
    d = json.loads((ROOT / "dossiers" / f"{r}.json").read_text())
    if d["status"] != "ok":
        continue
    cnt["ok_rows"] += 1
    refs = {c: (role, side) for c, role, side, _ in d["kernel"]["references"]}
    names = {c: n for c, _, _, n in d["kernel"]["references"]}
    proof = d["proof"] or ""
    rows_with = set()
    for o in d["proof_records"] or []:
        if o["t"] != "occ" or o.get("const") is None:
            continue
        cnt["proof_const_occ"] += 1
        cnt["proof_const_occ_" + ("orig" if o.get("original") else "synth")] += 1
        if o["const"] not in refs:
            cnt["occ_not_ref"] += 1
            cnt["occ_not_ref_" + ("orig" if o.get("original") else "synth")] += 1
            rows_with.add(r)
            out["occ_not_ref"].append({"row": r, "text": proof[o["s"]:o["e"]][:60], "const": o["const_name"],
                                       "prov": o.get("prov"), "kind": o.get("kind"), "original": o.get("original"),
                                       "macro": o.get("macro")})
    if rows_with:
        cnt["rows_with_occ_not_ref"] += 1
    st = d["statement"]
    spanned = set()
    for s, e, kind, cid, nm, txt in st["spans"]:
        if cid is None:
            continue
        spanned.add(cid)
        cnt["stmt_spans"] += 1
        if cid not in refs or refs[cid][1] not in (1, 3):
            cnt["span_not_ref"] += 1
            out["span_not_ref"].append({"row": r, "text": txt, "const": nm, "kind": kind,
                                        "ref": refs.get(cid)})
    hidden = []
    for c, (role, side) in refs.items():
        if side in (1, 3) and role != "instance" and c not in spanned:
            hidden.append((names[c], role))
    cnt["stmt_refs_noninst"] += sum(1 for c, (role, side) in refs.items() if side in (1, 3) and role != "instance")
    cnt["stmt_refs_hidden"] += len(hidden)
    if hidden:
        cnt["rows_with_hidden_stmt_ref"] += 1
        out["stmt_ref_no_span"].append({"row": r, "hidden": hidden})
roles = collections.Counter(role for x in out["stmt_ref_no_span"] for _, role in x["hidden"])
hid_names = collections.Counter(n for x in out["stmt_ref_no_span"] for n, _ in x["hidden"])
out["summary"] = dict(cnt)
out["hidden_by_role"] = dict(roles)
out["hidden_by_name"] = hid_names.most_common(40)
out["occ_not_ref_by_const"] = collections.Counter(x["const"] for x in out["occ_not_ref"]).most_common(40)
(Path(__file__).parent / "refcheck.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps(out["summary"], indent=1))
print("hidden by role", dict(roles))
print("hidden by name", hid_names.most_common(40))
print("occ_not_ref by const", out["occ_not_ref_by_const"])
for x in out["occ_not_ref"]:
    print("  OCC-NOT-REF", x)
for x in out["span_not_ref"]:
    print("  SPAN-NOT-REF", x)
