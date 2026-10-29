"""V-renders: the proof side of each ok row's depth-1 (GOLD) set, as the LeanDLLM v5d view defines it
(scmd/data/view/source.py: occurrence_kind / DENOTING), computed in SOURCE coordinates from the
module records (text/modules/*.jsonl), streamed one module at a time.

Denoting proof occurrence: an `occ` with a `const`, not a binder, prov term|syntax, `original`, not in a
case alternative's left-hand side (a `null` tactic record whose text is `| … =>`), not a configuration
option, and syntax kind ident / identProj / dotIdent. The span must lie in [value start, command end).
Writes out/proofocc.pkl: {row: tuple(const ids)} (target excepted), plus counters.
"""
import json, pickle, sys, collections, os

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-renders/out"
P = pickle.load(open(f"{OUT}/consts.pkl", "rb"))
DISP = P["disp"]
del P

ok = collections.defaultdict(dict)   # module -> {c: row}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            ok[t["module"]][t["c"]] = t["row"]


def is_config_option(text, cname, before, after):
    if not text or "." in text or not cname.endswith("." + text):
        return False
    if before[-1:] in ("+", "-") and (len(before) < 2 or before[-2] in " \n([⟨"):
        return True
    return before.rstrip().endswith("(") and after.lstrip().startswith(":=")


res = {}
cnt = collections.Counter()
for mi, (mod, rows) in enumerate(sorted(ok.items())):
    src = open(f"{REL}/text/src/{mod}.lean", encoding="utf-8").read()
    decls = collections.defaultdict(list)
    occ = collections.defaultdict(list)
    nulls = collections.defaultdict(list)
    with open(f"{REL}/text/modules/{mod}.jsonl", encoding="utf-8") as fh:
        for line in fh:
            o = json.loads(line)
            t = o["t"]
            if t == "decl":
                if "value" in o["regions"]:
                    for c in o["consts"]:
                        if c in rows:
                            decls[c].append(o)
            elif t == "occ":
                if "const" in o and not o.get("binder"):
                    occ[o["cmd"]].append(o)
            elif t == "tactic" and o.get("kind") == "null":
                seg = src[o["s"]:o["e"]].strip()
                if seg.startswith("|") and seg.endswith("=>"):
                    nulls[o["cmd"]].append((o["s"], o["e"]))
    for c, row in rows.items():
        ds = decls.get(c, [])
        if len(ds) != 1:
            cnt["no_unique_decl"] += 1
            continue
        d = ds[0]
        s0, e0 = d["regions"]["value"][0], d["e"]
        out = []
        for o in occ.get(d["cmd"], ()):
            if not (s0 <= o["s"] and o["e"] <= e0):
                continue
            k = o["const"]
            prov = o.get("prov")
            if prov not in ("term", "syntax"):
                cnt["occ_prov_" + str(prov)] += 1
                continue
            if not o.get("original"):
                cnt["occ_notation_nonoriginal"] += 1
                continue
            if any(a <= o["s"] and o["e"] <= b for a, b in nulls.get(d["cmd"], ())):
                cnt["occ_case_label"] += 1
                continue
            text = src[o["s"]:o["e"]]
            if is_config_option(text, DISP[k], src[max(0, o["s"] - 3):o["s"]], src[o["e"]:o["e"] + 4]):
                cnt["occ_config_option"] += 1
                continue
            kind = o.get("kind")
            if kind not in ("ident", "Lean.Parser.Term.identProj", "Lean.Parser.Term.dotIdent"):
                cnt["occ_notation_kind"] += 1
                continue
            cnt["occ_denoting"] += 1
            if k != c:
                out.append(k)
        res[row] = tuple(sorted(set(out)))
    if mi % 500 == 0:
        print(mi, mod, len(res), file=sys.stderr)

pickle.dump({"proof_gold": res, "counts": cnt}, open(f"{OUT}/proofocc.pkl", "wb"), protocol=5)
json.dump({"n_rows": len(res), "counts": cnt}, open(f"{OUT}/proofocc_summary.json", "w"), indent=1)
print(len(res), cnt, file=sys.stderr)
