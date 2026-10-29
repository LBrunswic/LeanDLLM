import csv, json, collections, sys
sys.path.insert(0, ".")
mine = {json.loads(l)["c"]: json.loads(l) for l in open("out/v3_authored_candidates.jsonl")}
lane = {}
with open("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out/not_written.tsv") as fh:
    for r in csv.DictReader(fh, delimiter="\t"):
        lane[int(r["const"])] = r
miss = [r for c, r in lane.items() if r["class"].startswith("instance_decl/named_primary") and c not in mine]
print("lane named_primary not in my authored set:", len(miss))
for r in miss[:12]:
    print("  ", r["row"], r["name"], r["module"], r["decl_kind"], "| declId:", r["declId"], "| attrs:", r["attrs"][:60], "| inst", r["instance"])
c2 = collections.Counter((r["decl_kind"], r["instance"]) for r in miss)
print(c2)
# the anon instances with to_additive that I count as own: pair them with their twins in the same command
anon_ta = [a for a in mine.values() if a["pos"] == "instance_kw" and lane[a["c"]]["class"] in ("instance_decl/anon:to_additive", "instance_decl/anon:to_dual")]
print("anon own with twin (mine):", len(anon_ta))
for a in anon_ta[:3]:
    print("-----", a["row"], a["name"], a["module"], a["line"]); print(a["cmd_text"][:400])
