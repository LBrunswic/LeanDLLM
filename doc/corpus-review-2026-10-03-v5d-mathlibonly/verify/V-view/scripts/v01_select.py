"""VIEW-01: is the lead's 102-row Lean re-check exactly the lane's class?

Re-derives the class from the lane's per-row replay output (out/replay_rows.jsonl `decode_kind`
entries with db_kind == field_notation and decoder_field == False), and compares the row set with
view/pins-view01.json and with the rows the lead's oracle run (view/oracle-view01.json) reports.
Also tallies the character before the dot and the benign entries."""
import collections
import json

L = "/data/scmd/scratch/v5d/ml-review/lanes/view/out/replay_rows.jsonl"
V = "/data/scmd/scratch/v5d/ml-review/view"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out/v01_select.json"

cls_rows, cls_ptrs, before, other = collections.Counter(), 0, collections.Counter(), collections.Counter()
row_c = {}
n_entries = 0
for line in open(L, encoding="utf-8"):
    if '"decode_kind"' not in line:
        continue
    r = json.loads(line)
    for d in r["decode_kind"]:
        n_entries += 1
        if "db_kind" not in d:
            other[("count_mismatch", r["row"], d["part"])] += 1
            continue
        if d["db_kind"] == "field_notation" and d["decoder_field"] is False:
            cls_ptrs += 1
            cls_rows[r["row"]] += 1
            row_c[r["row"]] = r["c"]
            before[d["prev"][-2] if len(d["prev"]) >= 2 else "?"] += 1
        else:
            other[(d["db_kind"], d["decoder_field"], d["prev"][-2:])] += 1

pins = json.load(open(f"{V}/pins-view01.json", encoding="utf-8"))
pin_rows = {p["row"] for p in pins["pairs"]}
orc = json.load(open(f"{V}/oracle-view01.json", encoding="utf-8"))
orc_names = {(p["module"], p["full_name"]) for p in orc["pairs"]}
pin_names = {(p["module"], p["full_name"]) for p in pins["pairs"]}
orc_c = {p["const_id"] for p in orc["pairs"]}
doc = {
    "decode_kind_entries": n_entries,
    "class_pointers": cls_ptrs, "class_rows": len(cls_rows),
    "class_rows_equal_pins": set(cls_rows) == pin_rows,
    "pins_minus_class": sorted(pin_rows - set(cls_rows)), "class_minus_pins": sorted(set(cls_rows) - pin_rows),
    "class_const_ids_equal_oracle_const_ids": set(row_c.values()) == orc_c,
    "oracle_pairs_equal_pin_pairs": orc_names == pin_names,
    "oracle_status": orc["lean"]["status"], "oracle_failures": orc["failures"], "oracle_n_ok": orc["n_ok"],
    "oracle_view_id": orc["view_id"], "oracle_database_id": orc["database_id"],
    "char_before_dot": dict(before.most_common()),
    "other_entries": {"|".join(str(x) for x in k): v for k, v in other.most_common()},
    "rows_by_pointer_count": dict(collections.Counter(cls_rows.values())),
}
# what Lean said, by message shape
det = collections.Counter()
for p in orc["pairs"]:
    d = p.get("detail", "")
    det["Invalid field `_root_`" if "Invalid field `_root_`" in d else d[:80]] += 1
doc["oracle_detail_shapes"] = dict(det.most_common())
json.dump(doc, open(OUT, "w"), indent=1, ensure_ascii=False)
print(json.dumps(doc, indent=1, ensure_ascii=False))
