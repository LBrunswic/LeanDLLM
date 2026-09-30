"""verify_pointers / agg: corpus-wide figures from out/*.jsonl."""
import glob, json, sys
from collections import Counter, defaultdict

HERE = "/data/scmd/scratch/v5c-review/tmp/verify_pointers"
N = 697393
res = {}

# ---------------- unbacked pointers (claims 1-2)
unb = []
for f in sorted(glob.glob(f"{HERE}/out/unbacked_[0-9][0-9].jsonl")):
    for line in open(f):
        unb.append(json.loads(line))
cls_occ = Counter(u["cls"] for u in unb)
cls_rows = defaultdict(set)
for u in unb:
    cls_rows[u["cls"]].add(u["row"])
rows_any = {u["row"] for u in unb}
res["unbacked_total_occ"] = len(unb)
res["unbacked_rows_any"] = len(rows_any)
res["unbacked_by_class"] = {c: {"occ": cls_occ[c], "rows": len(cls_rows[c])} for c in cls_occ}
dep_occ = Counter(u["dep"] for u in unb)
dep_rows = defaultdict(set)
for u in unb:
    dep_rows[u["dep"]].add(u["row"])
res["unbacked_top_deps"] = [(d, dep_occ[d], len(dep_rows[d])) for d, _ in dep_occ.most_common(40)]
bycls_dep = defaultdict(Counter)
for u in unb:
    bycls_dep[u["cls"]][u["dep"]] += 1
res["unbacked_top_deps_by_class"] = {c: bycls_dep[c].most_common(12) for c in bycls_dep}
# pattern rfl pointing to a dep other than `rfl`
res["pattern_rfl_dep_not_rfl"] = Counter(u["dep"] for u in unb if u["cls"] == "pattern_rfl" and u["dep"] != "rfl").most_common(10)
res["unbacked_with_other_ref_overlap"] = sum(1 for u in unb if u["other_ref"])

# ---------------- per-row
n = 0
ptr = backed = unbacked = 0
rows_ptr_rfl = 0
r04 = defaultdict(lambda: [0, 0, 0])          # dep -> [ptr, ref, rows_with_excess]
lib_rows = Counter()
role_rows = Counter()
c3 = Counter()
c3_rows = defaultdict(set)
only_field = []                               # rows whose proof's only constants are fp=0 refs not in deps
only_field_emptybase = []
c4 = Counter()
c4_rows = defaultdict(list)
c4_lib = defaultdict(Counter)
rowinfo = {}
for f in sorted(glob.glob(f"{HERE}/out/chunk_*.jsonl")):
    for line in open(f):
        r = json.loads(line)
        n += 1
        i = r["row"]
        lib_rows[r["lib"]] += 1
        rowinfo[i] = (r["lib"], r["role"], r["n_deps"], r["n_ptr"])
        ptr += r["n_ptr"]
        backed += r["n_backed"]
        unbacked += r["n_unbacked"]
        for d, (a, b) in r["r04"].items():
            x = r04[d]
            x[0] += a
            x[1] += b
            x[2] += int(a > b)
        # claim 3
        pf_notdeps_thm = 0
        pf_any_notdeps = 0
        pf_all = 0
        for key, v in r["c3"]:
            where, sub, kc, ind, fpn, isrow = key
            c3[tuple(key)] += v
            c3_rows[tuple(key)].add(i)
            if where == "proof":
                pf_all += v
                if not ind:
                    pf_any_notdeps += v
        # claim 3 "only content": no proof pointer, no first-piece proof ref, >=1 fp=0 proof ref not in deps
        if r["n_ptr"] == 0 and r["n_proof_fp1"] == 0 and pf_any_notdeps >= 1:
            only_field.append(i)
            if r["n_deps"] == 0:
                only_field_emptybase.append(i)
        # claim 4
        m = r["c4"]
        for k in ("assign", "where", "bar", "ends_arrow", "dangling", "gap032", "r03_dangle", "r03_where",
                  "r03_term"):
            if m[k]:
                c4[k] += 1
        value = m["assign"] or m["where"] or m["ends_arrow"] or (m["bar"] and m["ends_arrow"])
        r03u = m["r03_dangle"] or m["r03_where"] or m["r03_term"] or m["gap032"]
        c4_rows["mine"].append(i) if value else None
        if value and not m["gap032"]:
            c4_rows["mine_not032"].append(i)
            c4_lib["mine_not032"][r["lib"]] += 1
        if r03u:
            c4_rows["r03_union"].append(i)
            if not m["gap032"]:
                c4_rows["r03_not032"].append(i)
                c4_lib["r03_not032"][r["lib"]] += 1
        if m["gap032"]:
            c4_rows["gap032"].append(i)
            c4_lib["gap032"][r["lib"]] += 1
            if not value:
                c4_rows["gap032_not_mine"].append(i)
        for k in ("assign", "where", "ends_arrow"):
            if m[k] and not m["gap032"]:
                c4_rows[f"mine_{k}_not032"].append(i)
        if value and not r03u:
            c4_rows["mine_not_r03"].append(i)
        if r03u and not value:
            c4_rows["r03_not_mine"].append(i)
res["rows"] = n
res["rows_by_lib"] = dict(lib_rows)
res["proof_pointers"] = ptr
res["backed"] = backed
res["unbacked"] = unbacked
res["r04_short_suffix"] = sorted(([d, v[0], v[1], v[2]] for d, v in r04.items() if v[2]), key=lambda x: -x[3])[:25]

# claim 3 roll-ups
def roll(pred):
    occ = sum(v for k, v in c3.items() if pred(k))
    rows = set()
    for k, s in c3_rows.items():
        if pred(k):
            rows |= s
    return occ, len(rows)

THM = ("thm", "thm_proj")
res["c3"] = {
    "field_proof_thm_notdeps": roll(lambda k: k[0] == "proof" and k[1] == "field" and k[2] in THM and not k[3]),
    "field_proof_thm_notdeps_nonproj": roll(lambda k: k[0] == "proof" and k[1] == "field" and k[2] == "thm" and not k[3]),
    "field_proof_thmproj_notdeps": roll(lambda k: k[0] == "proof" and k[1] == "field" and k[2] == "thm_proj" and not k[3]),
    "field_stmt_thm_notdeps": roll(lambda k: k[0] == "stmt" and k[1] == "field" and k[2] in THM and not k[3]),
    "field_any_thm_notdeps": roll(lambda k: k[1] == "field" and k[2] in THM and not k[3]),
    "field_proof_thm_indeps": roll(lambda k: k[0] == "proof" and k[1] == "field" and k[2] in THM and k[3]),
    "field_proof_proj_notdeps": roll(lambda k: k[0] == "proof" and k[1] == "field" and k[2] == "proj" and not k[3]),
    "field_proof_def_notdeps": roll(lambda k: k[0] == "proof" and k[1] == "field" and k[2] in ("def", "def_prop", "instance") and not k[3]),
    "field_proof_other_notdeps": roll(lambda k: k[0] == "proof" and k[1] == "field" and k[2] not in THM + ("proj", "def", "def_prop", "instance") and not k[3]),
    "field_stmt_proj_notdeps": roll(lambda k: k[0] == "stmt" and k[1] == "field" and k[2] == "proj" and not k[3]),
    "field_stmt_def_notdeps": roll(lambda k: k[0] == "stmt" and k[1] == "field" and k[2] in ("def", "def_prop", "instance") and not k[3]),
    "leadingdot_proof_notdeps": roll(lambda k: k[0] == "proof" and k[1] == "leading_dot" and not k[3]),
    "leadingdot_stmt_notdeps": roll(lambda k: k[0] == "stmt" and k[1] == "leading_dot" and not k[3]),
    "leadingdot_any_thm_notdeps": roll(lambda k: k[1] == "leading_dot" and k[2] in THM and not k[3]),
    "label_or_nondot_any": roll(lambda k: k[1] == "label_or_nondot"),
    # reviewer 05's definition: proof, field (incl. leading dot? they said field-notation), thm, is a v5c row,
    # never first-piece-named in the same declaration
    "r05_def_field": roll(lambda k: k[0] == "proof" and k[1] == "field" and k[2] in THM and k[5] and not k[4]),
    "r05_def_field_or_lead": roll(lambda k: k[0] == "proof" and k[1] in ("field", "leading_dot") and k[2] in THM and k[5] and not k[4]),
    "r05_def_all_fp0": roll(lambda k: k[0] == "proof" and k[2] in THM and k[5] and not k[4]),
    "any_fp0_notdeps_all_kinds": roll(lambda k: not k[3]),
    "proof_field_or_lead_notdeps_all_kinds": roll(lambda k: k[0] == "proof" and k[1] in ("field", "leading_dot") and not k[3]),
    "stmt_field_or_lead_notdeps_all_kinds": roll(lambda k: k[0] == "stmt" and k[1] in ("field", "leading_dot") and not k[3]),
}
kind_break = Counter()
for k, v in c3.items():
    if k[1] in ("field", "leading_dot") and not k[3]:
        kind_break[(k[0], k[1], k[2])] += v
res["c3_kind_breakdown_notdeps"] = sorted(([list(k), v] for k, v in kind_break.items()), key=lambda x: -x[1])
res["c3_only_field_rows"] = len(only_field)
res["c3_only_field_rows_emptybase"] = len(only_field_emptybase)
res["c3_only_field_examples"] = only_field[:30]
res["c3_only_field_emptybase_examples"] = only_field_emptybase[:30]
res["c3_only_field_by_lib"] = dict(Counter(rowinfo[i][0] for i in only_field))
res["c3_contains_149912_30166"] = [149912 in set(only_field), 30166 in set(only_field),
                                   149912 in set(only_field_emptybase), 30166 in set(only_field_emptybase)]
# claim 4
res["c4_flags"] = dict(c4)
res["c4_counts"] = {k: len(v) for k, v in c4_rows.items()}
res["c4_by_lib"] = {k: dict(v) for k, v in c4_lib.items()}
json.dump(res, open(f"{HERE}/agg.json", "w"), indent=1, ensure_ascii=False)
json.dump({k: v for k, v in c4_rows.items()}, open(f"{HERE}/c4_rows.json", "w"))
json.dump({"only_field": only_field, "only_field_emptybase": only_field_emptybase}, open(f"{HERE}/c3_rows.json", "w"))
print(json.dumps(res, indent=1, ensure_ascii=False)[:12000])
