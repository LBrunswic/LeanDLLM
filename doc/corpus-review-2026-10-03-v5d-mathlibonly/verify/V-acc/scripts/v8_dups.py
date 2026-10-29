# V-acc v8: ACC-G6 duplicates, re-derived. Kernel side: rows grouped by the STORED alpha digests
# (dag/alpha.b16) of their statement and proof roots; exact node-id pairs; statement-only alpha groups.
# Text side: `ok` rows grouped by (stmt render text, canonical proof text), and how many of those
# text groups are not kernel alpha-identical.
import collections, json, sys
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
from scmdb_reader import Database

R = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
db = Database(R)
rows = []
with open(f"{R}/rows.jsonl") as fh:
    for line in fh:
        r = json.loads(line)
        rows.append((r["statement"], r["proof"], r["name"], r["const"]))
status, proof_txt, stmt_kind = {}, {}, {}
for line in open(f"{R}/text/rows.jsonl"):
    t = json.loads(line)
    status[t["row"]] = t["status"]
    if t["status"] == "ok":
        proof_txt[t["row"]] = t["proof"]
        stmt_kind[t["c"]] = t["stmt"]
need = {c for c, f in stmt_kind.items()}
stmt_txt = {}
with open(f"{R}/text/renders.jsonl") as fh:
    for line in fh:
        if '"form":"stmt"' not in line:
            continue
        o = json.loads(line)
        if o["c"] in need and o["form"] == stmt_kind.get(o["c"]):
            stmt_txt[o["c"]] = o["text"]

A = [(db.alpha_of(s), db.alpha_of(p)) for s, p, _, _ in rows]
res = {}
g = collections.defaultdict(list)
for k, key in enumerate(A):
    g[key].append(k)
dup = [v for v in g.values() if len(v) > 1]
res["kernel_alpha_stmt_proof_groups"] = len(dup)
res["kernel_alpha_stmt_proof_rows"] = sum(len(v) for v in dup)
res["kernel_alpha_stmt_proof_excess"] = sum(len(v) - 1 for v in dup)
res["kernel_alpha_dup_rows_by_status"] = dict(collections.Counter(status[k] for v in dup for k in v))
ids = collections.Counter((s, p) for s, p, _, _ in rows)
res["rows_sharing_both_node_ids"] = sum(n for n in ids.values() if n > 1)
res["rows_sharing_both_node_ids_not_written"] = sum(1 for k, (s, p, _, _) in enumerate(rows) if ids[(s, p)] > 1 and status[k] == "not_written")
gs = collections.defaultdict(list)
for k, key in enumerate(A):
    gs[key[0]].append(k)
sd = [v for v in gs.values() if len(v) > 1]
res["stmt_only_alpha_groups"] = len(sd)
res["stmt_only_alpha_rows"] = sum(len(v) for v in sd)
big = sorted(dup, key=len, reverse=True)[:6]
res["largest_kernel_groups"] = [[rows[k][2] for k in v][:6] + [f"... {len(v)} rows"] for v in big]
# text side
gt = collections.defaultdict(list)
for k, (s, p, nm, c) in enumerate(rows):
    if status[k] == "ok":
        gt[(stmt_txt.get(c), proof_txt[k])].append(k)
td = [v for key, v in gt.items() if len(v) > 1 and key[0] is not None]
res["ok_rows_missing_stmt_text"] = sum(1 for k in range(len(rows)) if status[k] == "ok" and stmt_txt.get(rows[k][3]) is None)
res["text_identical_ok_groups"] = len(td)
res["text_identical_ok_rows"] = sum(len(v) for v in td)
res["text_identical_ok_excess"] = sum(len(v) - 1 for v in td)
res["text_groups_not_kernel_alpha_identical"] = sum(1 for v in td if len({A[k] for k in v}) > 1)
res["text_groups_examples"] = [[rows[k][2] for k in v] for v in td if any("convex" in rows[k][2] or "rpow_le_of_le_log" in rows[k][2] or "add_pf" in rows[k][2] or "coe_bot" in rows[k][2] for k in v)]
mono = [k for k, r in enumerate(rows) if r[2] in ("Monotone.convex_lt", "Monotone.convex_gt", "Monotone.convex_le", "Monotone.convex_ge",
                                                    "Antitone.convex_lt", "Antitone.convex_gt")]
res["monotone_convex_rows"] = [{"row": k, "name": rows[k][2], "status": status[k], "stmt": stmt_txt.get(rows[k][3]),
                                "proof": proof_txt.get(k), "stmt_alpha": A[k][0].hex(), "proof_alpha": A[k][1].hex()} for k in mono]
json.dump(res, open(f"{OUT}/v8_dups.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False)[:7000])
