import json, collections, runpy
ns = runpy.run_path("/data/scmd/scratch/v5d/ml-review/verify/V-refs/scripts/vr_nc11_classify.py")
classify = ns["classify"]; H = ns["H"]; FP = set(ns["FP"])
fixed = {(122586, "next"), (153153, "iterate"), (154776, "iterate"), (185034, "aux")}
mine = collections.defaultdict(list)
for h in H:
    if h["status"] == "ok":
        k = classify(h)
        if (h["row"], h["token"]) in fixed: k = "fp_fixed"
        mine[h["row"]].append(k)
F1 = FP | {"fp_fixed"}
m_pure = {r for r, v in mine.items() if all(k in F1 for k in v)}
m_kept = {r for r, v in mine.items() if all(k in F1 | {"kept_local"} for k in v)}
t = json.load(open("/data/scmd/scratch/v5d/ml-review/lanes/refs/out/target_hit_classes.json"))["hits"]
p = json.load(open("/data/scmd/scratch/v5d/ml-review/lanes/refs/out/proof_hit_classes.json"))["hits"]
lane = collections.defaultdict(list)
for h in t:
    if h["status"] == "ok": lane[h["row"]].append(h["class"])
for h in p: lane[h["row"]].append(h["class"])
LF = {"universe", "type_keyword", "name_literal", "case_tag", "tactic_word", "open_namespace", "where_aux", "local_fvar", "other"}
l_fp = {r for r, v in lane.items() if all(k in LF for k in v)}
l_fp2 = {r for r, v in lane.items() if all(k in LF - {"local_fvar"} for k in v)}
print("mine pure-FP", len(m_pure), "mine FP+kept", len(m_kept), "lane (with local_fvar)", len(l_fp), "lane (without)", len(l_fp2))
print("mine FP+kept == lane:", m_kept == l_fp, len(m_kept ^ l_fp), sorted(m_kept ^ l_fp)[:10])
print("kept-only rows:", sorted(m_kept - m_pure))
uni = {r for r, v in mine.items() if all(k == "universe" for k in v)}
print("universe-only", len(uni))
json.dump({"fp_only_rows_pure": sorted(m_pure), "fp_or_kept_rows": sorted(m_kept), "kept_only_rows": sorted(m_kept - m_pure),
           "universe_only_rows": sorted(uni)}, open("/data/scmd/scratch/v5d/ml-review/verify/V-refs/out/nc11_fp_rowsets.json", "w"))
