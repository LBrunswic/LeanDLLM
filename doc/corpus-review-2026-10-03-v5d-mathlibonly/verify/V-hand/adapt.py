"""#adaptation_note refusals: reconcile hand-a (66 rows / 56 modules) and hand-b (67 rows).

Two independent sources:
  A. text/rows.jsonl: every text row whose stored proof contains `#adaptation_note`;
  B. text/modules/<M>.jsonl `check` records whose err/raw carries Lean's error
     "Adaptation notes must be followed by a /-- comment -/" (every module file scanned, no grep).
Joined on (module, const_id). Also lists every source declaration containing `#adaptation_note` in
its value span (text/src + decl regions), to see rows the text layer does not hold.
"""
import json, os, collections, sys
R = "/data/scmd/scratch/v5d/ml-review/release"
MSG = "Adaptation notes must be followed"
out = {}

# A: text rows
A = {}
status_ctr = collections.Counter()
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        if "#adaptation_note" not in line:
            continue
        t = json.loads(line)
        if "#adaptation_note" not in (t.get("proof") or ""):
            continue
        A[(t["module"], t["c"])] = {"row": t["row"], "status": t["status"], "check": t.get("check"),
                                     "raw": t.get("raw"), "tags": t.get("tags")}
        status_ctr[(t["status"], t.get("check"), t.get("raw"))] += 1
out["A_text_rows_with_note_in_proof"] = len(A)
out["A_status_check_raw"] = {repr(k): v for k, v in status_ctr.items()}

# B: check records (all module files, parsed)
B = {}
checks_by_status = collections.Counter()
mods = sorted(os.listdir(f"{R}/text/modules"))
for m in mods:
    mod = m[:-len(".jsonl")]
    with open(f"{R}/text/modules/{m}") as f:
        for line in f:
            if '"t": "check"' not in line and '"t":"check"' not in line:
                continue
            o = json.loads(line)
            if o.get("t") != "check":
                continue
            checks_by_status[o.get("status")] += 1
            err = (o.get("err") or "")
            raw = (o.get("raw") or "")
            if MSG in err or MSG in raw:
                B[(mod, o.get("const"))] = {"status": o.get("status"), "err_has": MSG in err,
                                            "raw_has": MSG in raw, "raw": raw[:120] if MSG not in raw else "<msg>"}
out["check_records_by_status"] = dict(checks_by_status)
out["B_check_records_with_msg"] = len(B)
out["B_modules"] = len({k[0] for k in B})

# map B to text rows (need row ids): stream text rows again for keys in B
rowid = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        k = (t["module"], t["c"])
        if k in B or k in A:
            rowid[k] = (t["row"], t["status"], t.get("check"), t.get("raw"), "#adaptation_note" in (t.get("proof") or ""))
onlyA = sorted(set(A) - set(B))
onlyB = sorted(set(B) - set(A))
both = sorted(set(A) & set(B))
out["both"] = len(both)
out["only_text_note_no_msg"] = [{"module": k[0], "c": k[1], **A[k]} for k in onlyA]
out["only_msg_no_text_note"] = [{"module": k[0], "c": k[1], "row": rowid.get(k), **B[k]} for k in onlyB]
out["A_modules"] = len({k[0] for k in A})
out["rows_A"] = sorted(A[k]["row"] for k in A)
out["rows_B"] = sorted(rowid[k][0] for k in B if k in rowid)
out["B_status"] = dict(collections.Counter(v["status"] for v in B.values()))
out["B_err_raw"] = {repr(k): n for k, n in collections.Counter((v["err_has"], v["raw_has"]) for v in B.values()).items()}

# C: source declarations whose text contains #adaptation_note (all modules with it), by decl record
C = []
for m in mods:
    mod = m[:-len(".jsonl")]
    src_path = f"{R}/text/src/{mod}.lean"
    with open(src_path) as f:
        src = f.read()
    if "#adaptation_note" not in src:
        continue
    pos = []
    i = src.find("#adaptation_note")
    while i >= 0:
        pos.append(i)
        i = src.find("#adaptation_note", i + 1)
    decls = []
    with open(f"{R}/text/modules/{m}") as f:
        for line in f:
            if '"decl"' not in line:
                continue
            o = json.loads(line)
            if o.get("t") == "decl":
                decls.append(o)
    for p in pos:
        hit = [d for d in decls if d["s"] <= p < d["e"]]
        inval = [d for d in hit if "value" in d["regions"] and d["regions"]["value"][0] <= p]
        C.append({"module": mod, "pos": p, "in_decl": len(hit) > 0,
                  "in_value": [(d["consts"], d["kind"]) for d in inval],
                  "decl_kinds": [d["kind"] for d in hit]})
out["C_source_occurrences"] = len(C)
out["C_in_value_of_a_decl"] = sum(1 for c in C if c["in_value"])
out["C_not_in_any_decl"] = sum(1 for c in C if not c["in_decl"])
out["C_modules"] = len({c["module"] for c in C})
out["C_value_kinds"] = dict(collections.Counter(k for c in C for (_, k) in c["in_value"]))
out["C_detail"] = C
json.dump(out, open("/data/scmd/scratch/v5d/ml-review/verify/V-hand/adapt.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in out.items() if k not in ("C_detail", "rows_A", "rows_B")}, indent=1, ensure_ascii=False)[:6000])
