import csv, json, collections
mine = {json.loads(l)["c"]: json.loads(l) for l in open("out/v3_authored_candidates.jsonl")}
lane = {}
by_row = {}
with open("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out/not_written.tsv") as fh:
    for r in csv.DictReader(fh, delimiter="\t"):
        lane[int(r["const"])] = r
miss = [r for c, r in lane.items() if r["class"].startswith("instance_decl/named_primary") and c not in mine]
# for each missed twin, find an own constant in the same module whose name ends with the same declId text
own_by_mod = collections.defaultdict(list)
for a in mine.values():
    own_by_mod[a["module"]].append(a)
paired = 0
pair_cls = collections.Counter()
for r in miss:
    cands = [a for a in own_by_mod[r["module"]] if a["pos"] == "declId" and a["name"].endswith(r["declId"]) and a["name"] != r["name"]]
    if cands:
        paired += 1
        pair_cls[lane[cands[0]["c"]]["class"]] += 1
print("234 twins with an own declId-bound original in the same module:", paired, pair_cls)
