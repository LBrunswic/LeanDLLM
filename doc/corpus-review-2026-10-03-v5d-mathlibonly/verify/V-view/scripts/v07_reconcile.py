"""VIEW-07 vs V-refs REFS-06: reconcile the lane's 132 NC-11 false-positive-only rows with V-refs'
129 pure + 6 kept-local = 135, set by set, and say which class each differing row is in (with the
hits on it). Inputs: lanes/view/out/spelled_refined.json, verify/V-refs/out/nc11_fp_rowsets.json,
verify/V-refs/out/nc11_fp_rows.jsonl (if it carries per-row classes)."""
import collections
import json

L = json.load(open("/data/scmd/scratch/v5d/ml-review/lanes/view/out/spelled_refined.json", encoding="utf-8"))
VR = json.load(open("/data/scmd/scratch/v5d/ml-review/verify/V-refs/out/nc11_fp_rowsets.json", encoding="utf-8"))
O = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out"
lane_fp = {r["row"] for r in L["rows"] if r["outcome"] == "checker_false_positive_only"}
lane_all = {r["row"]: r for r in L["rows"]}
lane_local = {r["row"] for r in L["rows"] if r["outcome"] == "checker_false_positive_only" and "fp:local" in r["classes"]}
pure, kept = set(VR["fp_only_rows_pure"]), set(VR["kept_only_rows"])
vr_all = pure | kept
hits = collections.defaultdict(list)
for h in L["hits"]:
    hits[h["row"]].append((h["class"], h["token"], h["constant"], h["ctx"].replace("\n", "⏎")[:110]))
doc = {
    "lane_fp_only": len(lane_fp), "lane_fp_only_with_local_class": len(lane_local),
    "vrefs_pure": len(pure), "vrefs_kept_local": len(kept), "vrefs_union": len(vr_all),
    "lane_minus_vrefs": sorted(lane_fp - vr_all), "vrefs_minus_lane": sorted(vr_all - lane_fp),
    "kept_local_subset_of_lane": kept <= lane_fp, "kept_local_equal_lane_local_rows": kept == lane_local,
    "lane_local_rows": sorted(lane_local),
    "vrefs_minus_lane_detail": {str(r): {"lane_outcome": lane_all.get(r, {}).get("outcome"),
                                         "lane_classes": lane_all.get(r, {}).get("classes"),
                                         "hits": hits.get(r, [])} for r in sorted(vr_all - lane_fp)},
    "lane_minus_vrefs_detail": {str(r): {"lane_classes": lane_all[r]["classes"], "hits": hits.get(r, [])}
                                for r in sorted(lane_fp - vr_all)},
    "lane_local_detail": {str(r): {"lane_classes": lane_all[r]["classes"], "hits": hits.get(r, [])}
                          for r in sorted(lane_local)},
}
json.dump(doc, open(f"{O}/v07_reconcile.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(doc, indent=1, ensure_ascii=False)[:6000])
