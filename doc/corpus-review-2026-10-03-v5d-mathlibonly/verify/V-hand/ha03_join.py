"""HA-03 / HB-07 re-derived on the UNION of both hand samples (ok rows only), by my own join:
module records (text/modules/<M>.jsonl) -> the row's `decl` record carrying its constant with a `value`
region -> every `occ` record with a `const` inside [value start, command end) of that command
(source positions; no ProofAlignment, no dossier) -> compared with the row's `references` (rows.jsonl).
Also: row_refs (written-out notation) if any.  Writes ha03_join.json."""
import json, collections, re
R = "/data/scmd/scratch/v5d/ml-review/release"
H = "/data/scmd/scratch/v5d/ml-review/verify/V-hand"
S = json.load(open("/data/scmd/scratch/v5d/ml-review/sample.json"))
sample = set(S["hand-a"]) | set(S["hand-b"])
lane = {r: "a" for r in S["hand-a"]}
lane.update({r: "b" for r in S["hand-b"]})
cname, ckind = {}, {}
with open(f"{H}/cnames.tsv") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        cname[int(p[0])] = p[1]
        ckind[int(p[0])] = p[2]
tr = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["row"] in sample:
            tr[t["row"]] = t
okrows = sorted(r for r, t in tr.items() if t["status"] == "ok")
refs, names = {}, {}
with open(f"{R}/rows.jsonl") as f:
    for i, line in enumerate(f):
        if i in tr:
            o = json.loads(line)
            refs[i] = {x[0]: (x[1], x[2]) for x in o["references"]}
            names[i] = o["name"]
            assert o["const"] == tr[i]["c"]
bymod = collections.defaultdict(list)
for r in okrows:
    bymod[tr[r]["module"]].append(r)
res = []
for mod, rs in bymod.items():
    recs = [json.loads(l) for l in open(f"{R}/text/modules/{mod}.jsonl")]
    for r in rs:
        c = tr[r]["c"]
        ds = [d for d in recs if d.get("t") == "decl" and c in d["consts"] and "value" in d["regions"]]
        if len(ds) != 1:
            res.append({"row": r, "error": f"{len(ds)} decls"})
            continue
        d = ds[0]
        vs, ve = d["regions"]["value"][0], d["e"]
        occ = [o for o in recs if o.get("t") == "occ" and "const" in o and o["cmd"] == d["cmd"] and vs <= o["s"] and o["e"] <= ve]
        # distinct (s, e, const, original)
        seen = set()
        items = []
        for o in occ:
            k = (o["s"], o["e"], o["const"], o["original"])
            if k in seen:
                continue
            seen.add(k)
            items.append(o)
        src = open(f"{R}/text/src/{mod}.lean").read()
        out_occ = []
        for o in items:
            if o["const"] not in refs[r]:
                out_occ.append({"const": cname[o["const"]], "kind_c": ckind[o["const"]], "original": o["original"],
                                "prov": o["prov"], "stxkind": o["kind"], "text": src[o["s"]:o["e"]][:80],
                                "tactic": o.get("tactic"), "macro": o.get("macro"),
                                "self": o["const"] == c})
        res.append({"row": r, "lane": lane[r], "module": mod, "name": names[r], "n_occ_records": len(occ),
                    "n_occ": len(items), "n_orig": sum(1 for o in items if o["original"]),
                    "n_synth": sum(1 for o in items if not o["original"]),
                    "outside": out_occ, "row_refs": len(tr[r].get("row_refs") or [])})
json.dump(res, open(f"{H}/ha03_join.json", "w"), ensure_ascii=False, indent=1)
tot = collections.Counter()
for x in res:
    if "error" in x:
        tot["error"] += 1
        continue
    L = x["lane"]
    tot[L + "_rows"] += 1
    tot[L + "_occ"] += x["n_occ"]
    tot[L + "_occ_records"] += x["n_occ_records"]
    tot[L + "_out"] += len(x["outside"])
    tot[L + "_out_orig"] += sum(1 for o in x["outside"] if o["original"])
    tot[L + "_out_synth"] += sum(1 for o in x["outside"] if not o["original"])
    tot[L + "_rows_out"] += 1 if x["outside"] else 0
    tot[L + "_rows_out_orig"] += 1 if any(o["original"] for o in x["outside"]) else 0
    tot[L + "_row_refs"] += x["row_refs"]
print(dict(tot))
