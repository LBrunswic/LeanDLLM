"""HB-01: served statements that name an internal auxiliary (`._proof_N`, `._simp_N`, any isInternalDetail
name) — re-derived from the render SPANS (const ids, constants.jsonl is_internal flag), not from text.
Checks: is the auxiliary the row's own (name prefix = the row's theorem name)? Is it ever in any row's
`references` (rows.jsonl, all rows)? Does any render exist for it (renders.jsonl, all renders)? What does
exclusions.jsonl say about it?"""
import json, re, collections
R = "/data/scmd/scratch/v5d/ml-review/release"
H = "/data/scmd/scratch/v5d/ml-review/verify/V-hand"
cname, internal = {}, set()
with open(f"{H}/cnames.tsv") as f:
    for line in f:
        p = line.rstrip("\n").split("\t")
        i = int(p[0])
        cname[i] = p[1]
        if p[4] == "1":
            internal.add(i)
ok = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["status"] == "ok":
            ok[t["c"]] = (t["row"], t["stmt"])
AUXTXT = re.compile(r"\._(proof|simp)_\d+")
hits = {}            # row -> {aux ids}
txt_rows = set()
span_kinds = collections.Counter()
rendered = set()
render_of_internal = []
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        r = json.loads(line)
        rendered.add(r["c"])
        if r["c"] in internal:
            render_of_internal.append((r["c"], cname[r["c"]], r["form"]))
        if r["c"] not in ok or r["form"] != ok[r["c"]][1]:
            continue
        row = ok[r["c"]][0]
        if AUXTXT.search(r.get("text") or ""):
            txt_rows.add(row)
        aux = set()
        for s, e, k, cid, p in r.get("spans") or []:
            if cid is not None and cid in internal:
                aux.add(cid)
                span_kinds[k] += 1
        if aux:
            hits[row] = (r["c"], aux)
print("rows with an internal-constant span in the served statement:", len(hits))
print("rows whose statement TEXT matches ._proof_N/._simp_N:", len(txt_rows))
print("span rows not text rows:", len(set(hits) - txt_rows), "text rows not span rows:", len(txt_rows - set(hits)))
print("span kinds on internal consts:", dict(span_kinds))
kinds = collections.Counter()
for row, (c, aux) in hits.items():
    for a in aux:
        m = re.search(r"\.(_proof_\d+|_simp_\d+|match_\d+|eq_\d+|_[a-zA-Z]+_\d+)$", cname[a])
        kinds[m.group(1).rstrip("0123456789") if m else cname[a].rsplit(".", 1)[-1]] += 1
print("aux kinds:", dict(kinds))
# rows.jsonl pass: names, references; and is ANY internal constant a reference anywhere?
own = collections.Counter()
in_refs = 0
any_internal_ref = 0
any_internal_ref_rows = 0
examples_internal_ref = []
row_i = -1
with open(f"{R}/rows.jsonl") as f:
    for row_i, line in enumerate(f):
        o = json.loads(line)
        refs = {x[0] for x in o["references"]}
        ir = refs & internal
        if ir:
            any_internal_ref += len(ir)
            any_internal_ref_rows += 1
            if len(examples_internal_ref) < 5:
                examples_internal_ref.append((row_i, o["name"], [cname[i] for i in ir]))
        if row_i in hits:
            c, aux = hits[row_i]
            assert o["const"] == c, (row_i, o["const"], c)
            for a in aux:
                own["own" if cname[a].startswith(o["name"] + ".") else "foreign"] += 1
                if a in refs:
                    in_refs += 1
print("aux owner:", dict(own), "aux in the row's references:", in_refs)
print("rows (all", row_i + 1, ") with ANY internal constant among references:", any_internal_ref_rows, examples_internal_ref)
print("renders of internal constants (any form):", len(render_of_internal), render_of_internal[:5])
aux_all = set().union(*[a for _, a in hits.values()]) if hits else set()
print("distinct aux consts in served statements:", len(aux_all), "with a render:", len(aux_all & rendered))
excl = collections.Counter()
with open(f"{R}/exclusions.jsonl") as f:
    for line in f:
        o = json.loads(line)
        if o["const"] in aux_all:
            excl[o["reason"]] += 1
print("exclusions of those aux consts:", dict(excl), "of", len(aux_all))
json.dump({"rows": sorted(hits), "text_rows": sorted(txt_rows)}, open(f"{H}/hb01_rows.json", "w"))
