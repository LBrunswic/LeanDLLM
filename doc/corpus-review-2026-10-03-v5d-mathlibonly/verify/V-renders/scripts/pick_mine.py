"""V-renders RND-14: my own picks — 12 seeded-uniform ok rows (seed 4242) + one each at L4, L5, L6."""
import json, pickle, random
REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
R = pickle.load(open(f"{OUT}/rscan.pkl", "rb"))
S = R["served_info"]
ok = []
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            ok.append((t["row"], t["c"], t["stmt"]))
rng = random.Random(4242)
items = [[f"mine-u{i}", c, f] for i, (row, c, f) in enumerate(rng.sample(ok, 12))]
for lv in (4, 5, 6):
    pool = [(row, c, f) for (row, c, f) in ok if S[row]["level"] == lv]
    row, c, f = rng.choice(pool)
    items.append([f"mine-L{lv}", c, f])
json.dump(items, open(f"{OUT}/items_mine.json", "w"))
print(items)
