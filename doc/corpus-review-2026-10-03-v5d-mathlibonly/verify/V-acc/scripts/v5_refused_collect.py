# V-acc v5: collect, for every `refused` text row, its check record (status/raw/err), its stmt render
# (module render records: text/status/err/spans), its declaration's source text and regions, and its
# text-row tags. Streams only the modules that hold refused rows. Output: out/v5_refused.jsonl
import collections, json, pickle

R = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
P = pickle.load(open(f"{OUT}/proj.pkl", "rb"))
proj = P["proj"]
NAMES = [json.loads(l) for l in open(f"{R}/names.jsonl")]


def disp(nid):
    out = []
    while nid:
        p, k, part = NAMES[nid - 1][:3]
        out.append(str(part))
        nid = p
    return ".".join(reversed(out))


ref = {}
by_mod = collections.defaultdict(set)
for line in open(f"{R}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "refused":
        ref[t["c"]] = t
        by_mod[t["module"]].add(t["c"])
print("refused", len(ref), "modules", len(by_mod))
out = []
for M, cs in sorted(by_mod.items()):
    src = open(f"{R}/text/src/{M}.lean").read()
    checks, renders, decls = {}, {}, collections.defaultdict(list)
    with open(f"{R}/text/modules/{M}.jsonl") as fh:
        for line in fh:
            if '"t":"check"' in line:
                o = json.loads(line)
                if o["const"] in cs:
                    checks[o["const"]] = o
            elif '"t":"render"' in line:
                o = json.loads(line)
                if o["const"] in cs and o["form"] == "stmt":
                    renders[o["const"]] = o
            elif '"t":"decl"' in line:
                o = json.loads(line)
                for c in o["consts"]:
                    if c in cs:
                        decls[c].append(o)
    for c in cs:
        t = ref[c]
        k = checks.get(c)
        r = renders.get(c)
        ds = [d for d in decls.get(c, []) if d["kind"].endswith("theorem") or d["kind"].endswith("lemma")]
        d = ds[0] if ds else None
        heads = []
        if r and r.get("text"):
            for s, e, kind, cid, pos in r["spans"]:
                if kind == "head" and cid is not None:
                    heads.append([r["text"][s:e], disp(proj[cid][0])])
        out.append({
            "row": t["row"], "c": c, "name": disp(proj[c][0]), "module": M,
            "check": t["check"], "raw": t.get("raw"), "tags": t.get("tags"),
            "check_rec": k, "stmt_render": None if r is None else {x: r[x] for x in ("status", "err", "text", "level", "tries")},
            "heads": heads,
            "decl": None if d is None else {"kind": d["kind"], "regions": d["regions"], "s": d["s"], "e": d["e"],
                                            "line": src.count("\n", 0, d["s"]) + 1,
                                            "text": src[d["s"]:d["e"]]},
            "n_decls": len(ds),
        })
with open(f"{OUT}/v5_refused.jsonl", "w") as fh:
    for o in sorted(out, key=lambda o: o["row"]):
        fh.write(json.dumps(o, ensure_ascii=False) + "\n")
print("written", len(out))
