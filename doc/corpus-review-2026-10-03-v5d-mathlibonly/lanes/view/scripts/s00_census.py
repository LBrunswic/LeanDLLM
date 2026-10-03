"""s00: stream text/rows.jsonl and text/renders.jsonl: statuses, module grouping, render sizes.
Never calls the reader's whole-table helpers."""
import collections, json, sys, time
REL = "/data/scmd/scratch/v5d/ml-review/release"
T0 = time.time()
st = collections.Counter(); switches = 0; prev = None; mods_seen = set(); regroup = 0
keys = None
for l in open(f"{REL}/text/rows.jsonl", encoding="utf-8"):
    t = json.loads(l)
    if keys is None:
        keys = sorted(t)
    st[t["status"]] += 1
    m = t["module"]
    if m != prev:
        switches += 1
        if m in mods_seen:
            regroup += 1
        mods_seen.add(m)
        prev = m
print("text row keys", keys)
print("text statuses", dict(st), "total", sum(st.values()))
print("module switches", switches, "modules", len(mods_seen), "re-entered modules", regroup)
n = 0; chars = 0; mx = 0; byform = collections.Counter(); nspans = 0; kinds = collections.Counter()
rkeys = None
for l in open(f"{REL}/text/renders.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if rkeys is None:
        rkeys = sorted(r)
    n += 1
    tx = r.get("text")
    byform[(r["form"], r["status"])] += 1
    if tx is not None:
        chars += len(tx); mx = max(mx, len(tx))
        nspans += len(r["spans"])
        for s in r["spans"]:
            kinds[(s[2], s[3] is not None)] += 1
print("render keys", rkeys)
print("renders", n, "text chars", chars, "max", mx, "spans", nspans)
print("by form/status", sorted(byform.items()))
print("span kinds (kind, has_cid)", sorted(kinds.items()))
print(f"{time.time()-T0:.0f}s")
