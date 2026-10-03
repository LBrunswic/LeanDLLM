"""The hand-review sample for the v5d-mathlibonly review: 200 database rows, seeded.

180 `ok` rows, stratified by Mathlib area (the module's second component), each area getting a share
proportional to its rows with a floor of 2; and 20 `refused` rows, stratified by their `check`.
Split alternately into `hand-a` and `hand-b` (100 each), so both lanes see every stratum.

Streams `text/rows.jsonl` only (never `Database.row_text`, which holds every render in memory, ~13 GB
on this database). Host-agnostic: `python make_sample.py <reader dir> <release dir> <out json>`; the
same release gives the same sample on any host.
"""
import collections
import json
import random
import sys

READER, REL, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, READER)
import scmdb_reader as R  # noqa: E402

SEED = 20261003
db = R.Database(REL)
by_area, refused, check_of = collections.defaultdict(list), collections.defaultdict(list), {}
for t in db.text_rows():
    area = (t["module"] or "").split(".")[1] if (t.get("module") or "").count(".") else "?"
    if t["status"] == "ok":
        by_area[area].append(t["row"])
    elif t["status"] == "refused":
        refused[t.get("check")].append(t["row"])
        check_of[t["row"]] = t.get("check")
rng = random.Random(SEED)
n_ok = sum(len(v) for v in by_area.values())
quota = {a: max(2, round(180 * len(v) / n_ok)) for a, v in by_area.items()}
while sum(quota.values()) > 180:                      # trim the largest areas back to 180
    a = max(quota, key=lambda k: quota[k])
    quota[a] -= 1
ok_rows = []
for a in sorted(by_area):
    ok_rows += rng.sample(sorted(by_area[a]), min(quota[a], len(by_area[a])))
ref_rows = []
checks = sorted(refused, key=lambda c: -len(refused[c]))
i = 0
while len(ref_rows) < 20 and any(refused[c] for c in checks):
    c = checks[i % len(checks)]
    pool = sorted(set(refused[c]) - set(ref_rows))
    if pool:
        ref_rows.append(rng.choice(pool))
    i += 1
rows = ok_rows + ref_rows
rng.shuffle(rows)
out = {"seed": SEED, "database_id": db.database_id, "n_ok_rows": n_ok,
       "strata": {"ok_by_area": quota, "refused_by_check": collections.Counter(check_of[r] for r in ref_rows)},
       "hand-a": sorted(rows[0::2]), "hand-b": sorted(rows[1::2])}
json.dump(out, open(OUT, "w"), indent=1)
print(len(ok_rows), "ok +", len(ref_rows), "refused;", len(out["hand-a"]), len(out["hand-b"]))
