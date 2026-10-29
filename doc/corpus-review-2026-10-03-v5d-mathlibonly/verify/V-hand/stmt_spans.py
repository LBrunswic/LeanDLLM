"""All statement-render spans of the union sample's ok rows: distinct (span text, kind, constant) triples,
for reading by hand; plus a check that head/head_abbrev text is the constant's name or a dotted suffix."""
import json, collections
R = "/data/scmd/scratch/v5d/ml-review/release"
H = "/data/scmd/scratch/v5d/ml-review/verify/V-hand"
S = json.load(open("/data/scmd/scratch/v5d/ml-review/sample.json"))
sample = set(S["hand-a"]) | set(S["hand-b"])
cname = {}
with open(f"{H}/cnames.tsv") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        cname[int(p[0])] = p[1]
ok = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["row"] in sample and t["status"] == "ok":
            ok[t["c"]] = t["row"]
trip = collections.Counter()
rows_of = collections.defaultdict(set)
n = 0
bad_head = []
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        r = json.loads(line)
        if r["c"] not in ok or r["form"] != "stmt":
            continue
        for s, e, k, c, p in r["spans"]:
            if c is None:
                continue
            n += 1
            txt = r["text"][s:e]
            nm = cname[c]
            if k in ("head", "head_abbrev"):
                if not (txt == nm or nm.endswith("." + txt) or txt.replace("«", "").replace("»", "") == nm):
                    bad_head.append((ok[r["c"]], txt, nm))
                continue
            key = (txt if len(txt) <= 12 else txt[:12] + "…", k, nm)
            trip[key] += 1
            rows_of[key].add(ok[r["c"]])
print("const spans in", len(ok), "statements:", n, "head spans not name/suffix:", bad_head[:10])
for (t, k, nm), v in sorted(trip.items(), key=lambda kv: (kv[0][2], kv[0][0])):
    print(f"{v:4d} {k:9s} {t!r:16} -> {nm:50s} rows e.g. {sorted(rows_of[(t, k, nm)])[:3]}")
