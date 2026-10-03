"""HB-08 re-counted from Lean's own records, not from a regex over proof text: for every text row refused
`uses_local_notation`, take the module's `macro` records whose syntax kind is PRIVATE (a file-local notation
use, the builder's own `privMacros` criterion) inside the declaration's value region; keep the outermost ones;
read each use's source text; and match it to the file's `local` declarations found by my scanner
(localdecls.json), latest declaration before the theorem first. Classify each row by the kinds of the
notations it uses."""
import json, collections
R = "/data/scmd/scratch/v5d/ml-review/release"
H = "/data/scmd/scratch/v5d/ml-review/verify/V-hand"
LD = json.load(open(f"{H}/localdecls.json"))["decls"]
rows = []
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t.get("check") == "uses_local_notation":
            rows.append(t)
bymod = collections.defaultdict(list)
for t in rows:
    bymod[t["module"]].append(t)
out = []
for mod, ts in bymod.items():
    src = open(f"{R}/text/src/{mod}.lean").read()
    recs = [json.loads(l) for l in open(f"{R}/text/modules/{mod}.jsonl")]
    decls = LD.get(mod, [])
    for t in ts:
        ds = [d for d in recs if d.get("t") == "decl" and t["c"] in d["consts"] and "value" in d["regions"]]
        if len(ds) != 1:
            out.append({"row": t["row"], "module": mod, "class": f"no_decl({len(ds)})"})
            continue
        d = ds[0]
        vs, ve = d["regions"]["value"][0], d["e"]
        thm_line = src.count("\n", 0, d["s"]) + 1
        uses = [(m["s"], m["e"], tuple(tuple(x) for x in m["kind"])) for m in recs
                if m.get("t") == "macro" and m["cmd"] == d["cmd"] and vs <= m["s"] and m["e"] <= ve
                and m["kind"] and m["kind"][0] == ["s", "_private"]]
        uses = sorted(set(uses))
        outer = [u for u in uses if not any(v[0] <= u[0] and u[1] <= v[1] and v[:2] != u[:2] for v in uses)]
        kinds = []
        for s, e, k in outer:
            txt = src[s:e].strip()
            cands = [x for x in decls if x["line"] < thm_line and x["kind"] in
                     ("notation", "notation3", "infix", "infixl", "infixr", "prefix", "postfix", "macro", "syntax")]
            match = None
            for x in reversed(cands):              # latest declaration first
                atoms = [a for a in x["atoms"] if a]
                if not atoms:
                    continue
                if x["arity"] == 0 and len(atoms) == 1 and txt == atoms[0]:
                    match = x
                    break
                if x["arity"] > 0 and (txt.startswith(atoms[0]) or (x["kind"].startswith("infix") and atoms[0] in txt)
                                       or (x["kind"] == "postfix" and txt.endswith(atoms[0]))
                                       or (len(atoms) > 0 and all(a in txt for a in atoms) and x["kind"] == "notation")):
                    match = x
                    break
            kinds.append({"text": txt[:60], "kind_name": ".".join(str(p[1]) for p in k)[-60:],
                          "decl": None if match is None else {"kind": match["kind"], "arity": match["arity"],
                                                              "line": match["line"], "head": match["head"][:80]}})
        cls = set()
        for u in kinds:
            if u["decl"] is None:
                cls.add("unmatched")
            elif u["decl"]["arity"] == 0:
                cls.add("nullary_" + ("notation3" if u["decl"]["kind"] == "notation3" else u["decl"]["kind"]))
            else:
                cls.add("args_" + u["decl"]["kind"])
        if not outer:
            c = "no_private_macro_in_value"
        elif cls == {"nullary_notation3"}:
            c = "only_nullary_notation3"
        elif all(x.startswith("nullary_") for x in cls):
            c = "only_nullary:" + "+".join(sorted(cls))
        elif any(x.startswith("args_") for x in cls):
            c = "uses_notation_with_args"
        else:
            c = "unmatched"
        out.append({"row": t["row"], "module": mod, "class": c, "uses": kinds})
json.dump(out, open(f"{H}/hb08_check.json", "w"), ensure_ascii=False, indent=1)
cnt = collections.Counter(o["class"] for o in out)
print(len(out), dict(cnt))
print("modules with only_nullary_notation3 rows:", len({o["module"] for o in out if o["class"] == "only_nullary_notation3"}))
for o in out:
    if o["row"] in (108636, 221272, 251758, 235969):
        print(o["row"], o["class"], [(u["text"], u["decl"]) for u in o["uses"]][:4])
for o in out:
    if o["class"] in ("unmatched", "no_private_macro_in_value") or o["class"].startswith("only_nullary:"):
        print("  ", o["row"], o["module"], o["class"], [(u["text"], u["kind_name"], u["decl"] and u["decl"]["kind"]) for u in o.get("uses", [])][:3])
