# compare V-acc's own-bound classification with the lane's per-row not_written classes (after own number)
import csv, json, collections
mine = [json.loads(l) for l in open("out/v3_authored_candidates.jsonl")]
lane = {}
with open("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out/not_written.tsv") as fh:
    for r in csv.DictReader(fh, delimiter="\t"):
        lane[int(r["const"])] = r
lane_cls = collections.Counter(r["class"] for r in lane.values())
print("lane classes:", lane_cls.most_common(60))
x = collections.Counter()
ex = collections.defaultdict(list)
for a in mine:
    lc = lane[a["c"]]["class"]
    k = (a["cmd_kind"], a["pos"], a["is_instance"], lc)
    x[k] += 1
    if len(ex[k]) < 6: ex[k].append((a["row"], a["name"], a["module"], a["line"]))
for k, v in x.most_common():
    print(v, k, ex[k][:4])
