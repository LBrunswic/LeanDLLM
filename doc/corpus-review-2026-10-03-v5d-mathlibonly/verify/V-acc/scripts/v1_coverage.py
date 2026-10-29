# V-acc v1: ACC-G1 (rows ∪ exclusions = target theorems) re-derived from constants.jsonl, plus a compact
# constants projection (pickle) that the later scripts reuse. Streams every file; keeps projections only.
import collections, json, pickle, sys

R = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"

proj = {}          # const id -> compact tuple
name2c = {}        # name id -> const id
target_thm = set()
n = 0
keys_seen = None
with open(f"{R}/constants.jsonl") as fh:
    for line in fh:
        c = json.loads(line)
        if keys_seen is None:
            keys_seen = sorted(c)
        i = c["id"]
        assert i == n, (i, n)
        n += 1
        if c["name"] in name2c:
            raise SystemExit(f"duplicate name id {c['name']}")
        name2c[c["name"]] = i
        proj[i] = (c["name"], c["kind"], c["zone"], c["module"], c["is_instance"], c["is_internal"],
                   c["is_prop_type"], c["is_projection"], tuple(c["range"]) if c["range"] else None,
                   c["value"] is not None, c["private"], c["is_reserved"],
                   tuple(c["refs"]) if c["is_internal"] else None)
        if c["zone"] == "target" and c["kind"] == "thm":
            target_thm.add(i)

rows_c, row_mod, row_name = [], {}, {}
sum_proof_nodes = 0
sum_premises = 0
with open(f"{R}/rows.jsonl") as fh:
    for k, line in enumerate(fh):
        r = json.loads(line)
        assert r["row"] == k
        rows_c.append(r["const"])
        row_mod[r["const"]] = r["module"]
        row_name[r["const"]] = r["name"]
        sum_proof_nodes += r["sizes"]["proof_nodes"]
        sum_premises += len(r["premises"])
excl_c, reasons = [], collections.Counter()
excl_reason = {}
with open(f"{R}/exclusions.jsonl") as fh:
    for line in fh:
        e = json.loads(line)
        excl_c.append(e["const"])
        reasons[e["reason"]] += 1
        excl_reason[e["const"]] = e["reason"]

rs, es = set(rows_c), set(excl_c)
res = {
    "constants_keys": keys_seen,
    "n_constants": n,
    "n_target_thm_from_constants": len(target_thm),
    "n_rows": len(rows_c), "n_rows_distinct": len(rs),
    "n_excl": len(excl_c), "n_excl_distinct": len(es),
    "rows_and_excl_intersection": len(rs & es),
    "union_minus_target": len((rs | es) - target_thm),
    "target_minus_union": len(target_thm - (rs | es)),
    "identity_holds": (rs | es) == target_thm and not (rs & es) and len(rs) == len(rows_c) and len(es) == len(excl_c),
    "exclusion_reasons": dict(reasons),
    "sum_proof_nodes": sum_proof_nodes,
    "sum_premises": sum_premises,
}
# re-derive the exclusion reason from the constant's own flags (first two reasons of examples.py)
mis = collections.Counter()
for c in excl_c:
    p = proj[c]
    want = "AUX_OF_PARENT" if p[5] else ("GENERATED" if p[8] is None else "OTHER")
    if want != excl_reason[c]:
        mis[(excl_reason[c], want)] += 1
res["exclusion_reason_rederived_mismatch"] = {f"{a}->{b}": v for (a, b), v in mis.items()}
# every row must be non-internal, with a range and a value
bad_rows = [c for c in rows_c if proj[c][5] or proj[c][8] is None or not proj[c][9]]
res["rows_internal_or_rangeless_or_valueless"] = len(bad_rows)
# per module identity
per_mod_t = collections.Counter(proj[c][3] for c in target_thm)
per_mod_u = collections.Counter(proj[c][3] for c in rs | es)
res["modules_with_target_thm"] = len(per_mod_t)
res["modules_disagreeing"] = sum(1 for m in per_mod_t if per_mod_t[m] != per_mod_u.get(m, 0))
target_modules = {p[3] for p in proj.values() if p[2] == "target"}
res["target_zone_modules"] = len(target_modules)

# text rows: order, status counts
st = collections.Counter()
with open(f"{R}/text/rows.jsonl") as fh:
    for k, line in enumerate(fh):
        t = json.loads(line)
        assert t["row"] == k and t["c"] == rows_c[k]
        st[t["status"]] += 1
res["text_status"] = dict(st)

json.dump(res, open(f"{OUT}/v1_coverage.json", "w"), indent=1)
with open(f"{OUT}/proj.pkl", "wb") as fh:
    pickle.dump({"proj": proj, "name2c": name2c, "rows_c": rows_c, "row_name": row_name}, fh, protocol=5)
print(json.dumps(res, indent=1))
