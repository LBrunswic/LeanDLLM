"""V-refs REFS-11(d): the 5,927 constant occurrences the view classifies as case labels (inside a
`null` tactic span `| … =>`, source.case_label_spans). Are they all alternative NAMES (the first
identifier after `|`, optionally `@`, or after `case`), or do some sit later in the left-hand side
(a pattern constructor, which FORMAT calls a real reference)? Source coordinates, all ok rows.
Writes out/case_labels.json."""
import collections, json, re

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-refs/out"
by_mod = collections.defaultdict(list)
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for line in fh:
        t = json.loads(line)
        if t["status"] == "ok":
            by_mod[t["module"]].append((t["row"], t["c"]))
C = collections.Counter()
ex = collections.defaultdict(list)
match_rows = set()
match_kinds = collections.Counter()
for M in sorted(by_mod):
    src = open(f"{REL}/text/src/{M}.lean", encoding="utf-8").read()
    decls = collections.defaultdict(list)
    by_cmd = collections.defaultdict(list)
    for line in open(f"{REL}/text/modules/{M}.jsonl", encoding="utf-8"):
        o = json.loads(line)
        if o["t"] == "decl":
            for c in o["consts"]:
                decls[c].append(o)
        elif o["t"] in ("occ", "tactic") and "cmd" in o:
            by_cmd[(o["t"], o["cmd"])].append(o)
    for row, c in by_mod[M]:
        ds = [d for d in decls.get(c, ()) if "value" in d["regions"]]
        if len(ds) != 1:
            continue
        d = ds[0]
        s0, e0 = d["regions"]["value"][0], d["e"]
        alts = [(o["s"], o["e"]) for o in by_cmd.get(("tactic", d["cmd"]), ()) if s0 <= o["s"] and o["e"] <= e0
                and o.get("kind") == "null" and src[o["s"]:o["e"]].strip().startswith("|")
                and src[o["s"]:o["e"]].strip().endswith("=>")]
        if not alts:
            continue
        for o in by_cmd.get(("occ", d["cmd"]), ()):
            if not (s0 <= o["s"] and o["e"] <= e0) or "const" not in o or o.get("const") is None or o.get("binder"):
                continue
            if o.get("prov") not in ("term", "syntax") or not o.get("original"):
                continue
            inner = [(a, b) for a, b in alts if a <= o["s"] and o["e"] <= b]
            if not inner:
                continue
            a, b = min(inner, key=lambda x: x[1] - x[0])
            enc = [t for t in by_cmd.get(("tactic", d["cmd"]), ()) if t["s"] <= a and b <= t["e"] and (t["s"], t["e"]) != (a, b)
                   and t.get("kind") not in ("null", "Lean.Parser.Tactic.tacticSeq", "Lean.Parser.Tactic.tacticSeq1Indented")]
            ek = min(enc, key=lambda t: t["e"] - t["s"])["kind"] if enc else "NONE"
            C[f"enclosing={ek}"] += 1
            if ek.endswith("match"):
                match_rows.add(row)
                match_kinds[o.get("kind")] += 1
            lhs = src[a:o["s"]]
            text = src[o["s"]:o["e"]]
            # the alternative's own name: `|` then optional `@`, then the name; or a `|`-separated list of names
            is_name = re.fullmatch(r"\s*\|\s*@?\s*", lhs) is not None or re.fullmatch(r"\s*\|(?:\s*@?[\w.'₀-₉]+\s*\|)+\s*@?\s*", lhs) is not None
            k = "alt_name" if is_name else "IN_PATTERN"
            C[k] += 1
            C[f"{k}|enclosing={ek}"] += 1
            C[f"{k}|kind={o.get('kind')}"] += 1
            if len(ex[k]) < 25:
                ex[k].append({"row": row, "text": text, "lhs": src[a:b][:120], "enc": ek})
            if ek.endswith("match") and len(ex["match"]) < 25:
                ex["match"].append({"row": row, "text": text, "lhs": src[a:b][:120], "enc": ek})
json.dump({"counts": dict(sorted(C.items())), "match_rows": sorted(match_rows), "match_kinds": match_kinds, "examples": ex}, open(f"{OUT}/case_labels.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(dict(sorted(C.items()))))
print("match rows", len(match_rows), dict(match_kinds))
for k, v in ex.items():
    print("==", k)
    for x in v[:25]:
        print("  ", x["row"], repr(x["text"]), "|", repr(x["lhs"]), x.get("enc"))
